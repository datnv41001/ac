"""Run 96: third lab debug: the change of assignee through the ORM exactly as the route does it, as the owner and as an
editor, and the membership lookup of another user as an editor. Rolled back; no secrets printed.
Usage (cwd = repo, lab environment loaded, AMC_TEST_PG=1): python r96_debug_pg3.py"""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.getcwd())
os.environ["AMC_TEST_PG"] = "1"
import psycopg  # noqa: E402
from sqlalchemy import select, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.access import set_context  # noqa: E402
from app.database import engine  # noqa: E402
from app.influence import clock  # noqa: E402
from app.influence_execution_models import InfluenceEventTask  # noqa: E402
from app.models import Membership  # noqa: E402
from app.security import sign_actor  # noqa: E402

DSN = os.environ["AMC_MIGRATION_DSN"]
with psycopg.connect(DSN) as monitor:
    assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
    task = monitor.execute("SELECT t.tenant_id, t.assignee_id, t.id, t.version FROM influence_event_tasks t WHERE t.status='todo' ORDER BY t.created_at DESC LIMIT 1").fetchone()
    staff = monitor.execute("SELECT m.user_id, m.role FROM memberships m WHERE m.tenant_id=%s ORDER BY m.role, m.user_id", (task[0],)).fetchall()
    print("memberships readable by the migration owner:", [(s[1], s[0][:8]) for s in staff])
owner = next(s[0] for s in staff if s[1] == "owner")
editor = next(s[0] for s in staff if s[1] == "editor" and s[0] != task[1])
tenant, task_id = task[0], task[2]
for label, who, new_assignee in (("as the owner, to the owner", owner, owner), ("as the owner, to the editor", owner, task[1]), ("as another editor, to the owner", editor, owner)):
    with Session(engine) as db:
        set_context(db, actor=who, tenant=tenant)
        sign_actor(db, who)
        row = db.scalar(select(InfluenceEventTask).where(InfluenceEventTask.tenant_id == tenant, InfluenceEventTask.id == task_id))
        seen = db.get(Membership, {"tenant_id": tenant, "user_id": new_assignee})
        print(label, "| version on record:", row.version, "| membership of the new assignee read by the actor:", seen.role if seen else None)
        if seen is None:
            db.rollback()
            continue
        now = clock(db)
        row.assignee_id, row.version, row.updated_at = new_assignee, row.version + 1, now
        try:
            db.flush()
            print("   flush -> ACCEPTED")
        except Exception as error:  # noqa: BLE001
            origin = getattr(error, "orig", error)
            message = origin.diag.message_primary if getattr(origin, "diag", None) is not None else str(origin)
            print("   flush -> REFUSED", getattr(origin, "sqlstate", None), "|", str(message)[:260])
        db.rollback()
engine.dispose()
