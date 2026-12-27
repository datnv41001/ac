"""WF-22 synthetic interruption drill. Run with python -m scripts.restore_rehearsal.

No caller-supplied files, application DB or live writer in the CLI. A checkpoint is
a comparison aid inside the lab, never authority to restore or grant access.
"""
import argparse
import json
import multiprocessing
import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.restore_authority import check, checksum, example


class Blocked(Exception):
    """A fixed reason only. Avoid echoing paths, exceptions or fixture inputs."""


@dataclass(frozen=True)
class Point:
    binding: str
    receipts: tuple[str, ...]


def expected_point(case):
    report = check(**case)
    if report["reason"] not in ("WITHDRAWN", "PROVEN_SILENCE"):
        raise Blocked(report["reason"])
    return Point(checksum(["wf22-replay-v1", report["anchor"], report["manifest"]]), tuple(report["receipts"]))


def _projection(case, receipts):
    """The expected state is derived independently of the SQLite updates."""
    events = {event["receipt"]: event for event in case["events"]}
    revoked = {(checksum(e["scope"]), e["kind"], e["object_id"]): e["after"]
               for e in (events[r] for r in receipts)}
    rows = []
    for slot, point in enumerate(case["snapshot"]["points"]):
        for item in point["decisions"]:
            key = (checksum(point["scope"]), item["kind"], item["object_id"])
            rows.append((slot, item["kind"], checksum(key), revoked.get(key, item["sequence"]), int(key in revoked)))
    return sorted(rows)


def _open(path):
    # mode=rw never recreates a missing checkpoint on resume.
    return sqlite3.connect(path.absolute().as_uri() + "?mode=rw", uri=True, isolation_level=None, timeout=1)


def begin(path, case):
    expected = expected_point(case)
    try:
        with path.open("xb"):
            pass
        with closing(_open(path)) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE checkpoint (binding TEXT NOT NULL, applied INTEGER NOT NULL) STRICT")
            db.execute("CREATE TABLE withdrawals (ordinal INTEGER PRIMARY KEY, receipt TEXT UNIQUE NOT NULL) STRICT")
            db.execute("""CREATE TABLE decisions (
                slot INTEGER NOT NULL, kind TEXT NOT NULL, object_key TEXT PRIMARY KEY,
                sequence INTEGER NOT NULL, withdrawn INTEGER NOT NULL
            ) STRICT""")
            db.executemany("INSERT INTO decisions VALUES (?,?,?,?,?)", _projection(case, ()))
            db.execute("INSERT INTO checkpoint VALUES (?,0)", (expected.binding,))
            db.commit()
    except (OSError, sqlite3.Error):
        raise Blocked("STORAGE") from None
    return Point(expected.binding, ())


def _read(db, case, expected, confirmed):
    rows = db.execute("SELECT binding, applied FROM checkpoint").fetchall()
    if len(rows) != 1 or rows[0][0] != expected.binding:
        raise Blocked("CHECKPOINT")
    count = rows[0][1]
    # The child was allowed one transaction. It may have committed without
    # returning an acknowledgement. Never accept an arbitrary jump or rollback.
    if count not in (len(confirmed.receipts), len(confirmed.receipts) + 1) or count > len(expected.receipts):
        raise Blocked("CHECKPOINT")
    prefix = expected.receipts[:count]
    saved = db.execute("SELECT ordinal, receipt FROM withdrawals ORDER BY ordinal").fetchall()
    if saved != list(enumerate(prefix, 1)):
        raise Blocked("CHECKPOINT")
    projection = db.execute("SELECT slot, kind, object_key, sequence, withdrawn FROM decisions ORDER BY slot, kind, object_key").fetchall()
    if projection != _projection(case, prefix):
        raise Blocked("PROJECTION")
    return Point(expected.binding, prefix)


def advance(path, case, confirmed, *, observe_only=False, boundary=None):
    """Return a recovered acknowledgement or perform one step. Recheck even at EOF."""
    expected = expected_point(case)
    if confirmed.binding != expected.binding:
        raise Blocked("BINDING")
    if confirmed.receipts != expected.receipts[:len(confirmed.receipts)]:
        raise Blocked("CHECKPOINT")
    try:
        with closing(_open(path)) as db:
            db.execute("BEGIN IMMEDIATE")
            current = _read(db, case, expected, confirmed)
            if observe_only or current != confirmed or current == expected:
                db.rollback()
                return current
            n = len(current.receipts) + 1
            receipt = expected.receipts[n - 1]
            event = next(e for e in case["events"] if e["receipt"] == receipt)
            key = checksum([checksum(event["scope"]), event["kind"], event["object_id"]])
            changed = db.execute("""UPDATE decisions SET sequence=?, withdrawn=1
                                     WHERE object_key=? AND sequence=? AND withdrawn=0""", (event["after"], key, event["before"]))
            if changed.rowcount != 1:
                raise Blocked("PROJECTION")
            db.execute("INSERT INTO withdrawals VALUES (?,?)", (n, receipt))
            db.execute("UPDATE checkpoint SET applied=?", (n,))
            committed = _read(db, case, expected, current)
            if boundary:
                boundary("before")
            db.commit()
            if boundary:
                boundary("after")
            return committed
    except (OSError, sqlite3.Error):
        raise Blocked("STORAGE") from None


def _interrupt(path, case, confirmed, side):
    """Only the disposable process exits abruptly, bypassing Python cleanup."""
    if multiprocessing.parent_process() is None:
        raise Blocked("CHILD_REQUIRED")

    def stop(phase):
        if phase == side:
            os._exit(71 if phase == "before" else 72)

    try:
        advance(path, case, confirmed, boundary=stop)
    except Blocked:
        raise SystemExit(73) from None


def _finish(path, case, point):
    total = len(expected_point(case).receipts)
    for _ in range(total - len(point.receipts)):
        point = advance(path, case, point)
    return advance(path, case, point, observe_only=True)


def _trial(path, case, ordinal, side, reference):
    point = begin(path, case)
    for _ in range(ordinal - 1):
        point = advance(path, case, point)
    worker = multiprocessing.get_context("spawn").Process(target=_interrupt, args=(path, case, point, side))
    try:
        worker.start()
        worker.join(30)
        if worker.is_alive():
            worker.terminate()
            worker.join()
            raise Blocked("CHILD_TIMEOUT")
        if worker.exitcode != (71 if side == "before" else 72):
            raise Blocked("CHILD_EXIT")
    finally:
        worker.close()
    # A new connection in the surviving process sees the durable prefix, not child memory.
    replayed = case | {"events": case["events"] * 2}
    recovered = advance(path, replayed, point, observe_only=True)
    if len(recovered.receipts) != ordinal - (side == "before"):
        raise Blocked("BOUNDARY")
    final = _finish(path, replayed, recovered)
    if final != reference:
        raise Blocked("DIVERGENCE")
    return dict(ordinal=ordinal, side=side, on_reopen=len(recovered.receipts), receipts=list(final.receipts))


def rehearse():
    result = dict(synthetic=True, restore="BLOCKED", isolation_required=True, isolation_verified=False)
    try:
        with TemporaryDirectory(prefix="wf22-") as folder:
            case = example()
            path = Path(folder) / "control.sqlite"
            reference = _finish(path, case, begin(path, case))
            if reference != expected_point(case) or len(reference.receipts) != 3:
                raise Blocked("CONTROL")
            trials = [
                _trial(Path(folder) / f"{n}-{side}.sqlite", case, n, side, reference)
                for n in range(1, len(reference.receipts) + 1) for side in ("before", "after")
            ]
    except Blocked as error:
        return result | dict(replay="BLOCKED", reason=str(error))
    except OSError:
        return result | dict(replay="BLOCKED", reason="LAB_UNAVAILABLE")
    states = _projection(case, reference.receipts)
    return result | dict(replay="VERIFIED", binding=reference.binding, reference=list(reference.receipts),
                         decisions=[dict(scope_index=i, kind=k, sequence=s, withdrawn=bool(w)) for i, k, _, s, w in states],
                         interruptions=trials)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    report = rehearse()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["replay"] == "VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
