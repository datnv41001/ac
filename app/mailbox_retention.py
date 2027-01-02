"""Clears expired worker mail when the dispatcher does not.

A model job keeps its envelope (`body`) and the raw answer (`result`) in `amc_ops.attempts` until the
dispatcher closes the attempt. A stopped or blocked dispatcher never does, so this separate process
sets the limit: GRACE + EVERY seconds after the lease ended, both texts are gone from the table. A row
that another session keeps locked costs 5 s of waiting per pass and is taken in the first pass after it is free.

It only blanks those two columns. State, lease, hold and ledger stay for the dispatcher, which closes
the attempt as usual when it is back. Backups, WAL, dead rows and the memory of a worker are outside
this limit: docs/evaluation/bounded-operations/RETENTION.md.

  python -m app.mailbox_retention          every EVERY seconds, until stopped
  python -m app.mailbox_retention --once   one pass, prints the counts
"""

import argparse
import json
import os
import time
from types import SimpleNamespace

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from . import redaction
from .workforce_gateway import GatewayError, measured_cost

GRACE, EVERY = 60, 30
OPEN = "status<>'closed' and body->>'cleared_at' is null"
# The deadline is checked besides live(): a right that comes back within the lease makes the attempt live again.
EXPIRED = OPEN + " and deadline < clock_timestamp()-make_interval(secs=>:grace) and not amc_ops.live(id)"


def remainder(body, result):
    """What the dispatcher still needs to settle the cost: two counts, checked against the envelope while it exists."""
    kept = {key: body[key] for key in ("local_adapter", "max_tokens") if key in body}
    if not isinstance(result, list) or len(result) != 3:
        return kept, None
    if "local_adapter" not in kept:
        try:
            measured_cost(SimpleNamespace(price=lambda *_: 0), body, *result[1:])
        except (GatewayError, KeyError):
            return kept, None
    elif any(type(count) is not int for count in result[1:]):
        return kept, None
    return kept, [None, *result[1:]]


def sweep(bind, grace=GRACE):
    """Returns how many attempts were cleared and how many were skipped because somebody held the row."""
    with bind.connect() as db:
        due = list(db.scalars(text("select id from amc_ops.attempts where " + EXPIRED + " order by deadline,id"), {"grace": grace}))
    cleared = busy = 0
    for attempt in due:
        try:
            with bind.begin() as db:
                db.execute(text("set local lock_timeout='5s'"))
                row = db.execute(text("select body,result from amc_ops.attempts where id=:id and " + EXPIRED + " for update"),
                                 {"id": attempt, "grace": grace}).first()
                if row is None:
                    continue  # the dispatcher closed it in the meantime
                kept, counts = remainder(*row)
                db.execute(text("""update amc_ops.attempts set result=cast(:counts as jsonb),
                    body=cast(:kept as jsonb)||jsonb_build_object('cleared_at',clock_timestamp()) where id=:id"""),
                           {"id": attempt, "kept": json.dumps(kept), "counts": json.dumps(counts) if counts else None})
            cleared += 1
        except OperationalError as exc:
            if getattr(exc.orig, "sqlstate", None) != "55P03":
                raise
            busy += 1
    return {"cleared": cleared, "busy": busy}


def remaining(bind):
    with bind.connect() as db:
        count, oldest = db.execute(text(
            "select count(*),coalesce(max(extract(epoch from clock_timestamp()-deadline)),0)::float from amc_ops.attempts where " + OPEN)).one()
    return {"with_text": count, "longest_past_lease_seconds": max(0, round(oldest, 1))}


def watch(bind, grace=GRACE, every=EVERY, stopped=lambda: False):
    while not stopped():
        began = time.monotonic()
        try:
            outcome = sweep(bind, grace)
            if any(outcome.values()):
                print("mailbox_retention", json.dumps(outcome), flush=True)
        except OperationalError as exc:
            # No driver text: it can name the host and the login.
            print("mailbox_retention database_error", getattr(exc.orig, "sqlstate", None), flush=True)
        while not stopped() and time.monotonic() - began < every:
            time.sleep(min(0.5, every))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--once", action="store_true")
    once = parser.parse_args().once
    # No idle connection: the wait diagnostics count every open dispatch session as a dispatcher.
    bind = create_engine(os.environ["AMC_DISPATCH_URL"], poolclass=NullPool, hide_parameters=True)
    if once:
        print(json.dumps(sweep(bind) | remaining(bind)))
    else:
        watch(bind)


if __name__ == "__main__":
    redaction.watch_process()
    main()
