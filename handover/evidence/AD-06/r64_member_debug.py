"""Run the support desk journey once and write what surrounds a failed session read (debug only)."""
import json
import sys
import threading
import traceback

sys.path.insert(0, "tests")
import pytest  # noqa: E402
from sqlalchemy import event, text  # noqa: E402

import app.session_state as state  # noqa: E402

original_now, original_active = state.now, state.active
LIVE, SEEN, OVERLAP = {}, set(), []


def watch(engine):
    if id(engine) in SEEN:
        return
    SEEN.add(id(engine))

    @event.listens_for(engine, "checkout")
    def out(dbapi, record, proxy):
        if LIVE:
            OVERLAP.append(len(LIVE) + 1)
        LIVE[id(dbapi)] = threading.get_ident()

    @event.listens_for(engine, "checkin")
    def back(dbapi, record):
        LIVE.pop(id(dbapi), None)


def describe(db, where):
    watch(db.get_bind())
    connection = db.connection()
    driver = connection.connection.driver_connection
    frames = [f"{frame.filename.replace(chr(92), '/').split('/')[-1]}:{frame.lineno}:{frame.name}" for frame in traceback.extract_stack()[-9:-1]]
    return {"where": where, "thread": threading.get_ident(), "dbapi": id(driver), "in_transaction": driver.in_transaction,
            "pool": type(db.get_bind().pool).__name__, "live": sorted((key, value) for key, value in LIVE.items()), "max_overlap": max(OVERLAP, default=1), "stack": frames}


def loud_now(db):
    value = original_now(db)
    if value is None:
        with open(sys.argv[1], "a", encoding="utf8") as handle:
            handle.write(json.dumps(describe(db, "now returned None")) + "\n")
    return value


def loud_active(db, *args):
    try:
        return original_active(db, *args)
    except Exception as error:
        with open(sys.argv[1], "a", encoding="utf8") as handle:
            handle.write(json.dumps(describe(db, f"active raised {type(error).__name__}: {error}"[:160])) + "\n")
        raise


state.now, state.active = loud_now, loud_active
raise SystemExit(pytest.main(["-q", "-p", "no:cacheprovider", "--tb=line", "tests/browser_support_desk.py"]))
