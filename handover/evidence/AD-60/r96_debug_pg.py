"""Run 96: debug on the PostgreSQL lab (read-only apart from rolled-back statements): why does the lab refuse a task born
finished with 42601 and a change of assignee? Prints SQLSTATEs, messages and the installed trigger sources; no secrets.
Usage (cwd = repo, lab environment loaded, AMC_TEST_PG=1): python r96_debug_pg.py"""
import os
import sys
from uuid import uuid4

sys.path.insert(0, os.getcwd())
os.environ["AMC_TEST_PG"] = "1"
import psycopg  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.access import set_context  # noqa: E402
from app.database import engine  # noqa: E402
from app.security import sign_actor  # noqa: E402

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
    assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
    task = monitor.execute("SELECT tenant_id, assignee_id, id, version FROM influence_event_tasks WHERE status='todo' ORDER BY created_at DESC LIMIT 1").fetchone()
    staff = monitor.execute("SELECT user_id, role FROM memberships WHERE tenant_id=%s AND role IN ('editor','admin','owner') ORDER BY role LIMIT 3", (task[0],)).fetchall()
    sources = monitor.execute("SELECT proname, prosrc FROM pg_proc WHERE proname LIKE 'influence\\_event\\_task%' ORDER BY proname").fetchall()
    policies = monitor.execute("SELECT policyname, qual, with_check FROM pg_policies WHERE tablename='influence_event_tasks' ORDER BY policyname").fetchall()
print("task", task[2][:8], "version", task[3], "| staff", [(s[0][:8], s[1]) for s in staff])
for name, src in sources:
    print("=====", name, len(src), "chars"); print(src)
for name, qual, check in policies:
    print("----- policy", name, "| USING:", (qual or "-")[:300], "| WITH CHECK:", (check or "-")[:300])
assert len(staff) >= 1
tenant, actor = task[0], task[1]
other = next((s[0] for s in staff if s[0] != actor), actor)
ins = """INSERT INTO influence_event_tasks (id, tenant_id, brief_id, title, assignee_id, deadline, status, done_at, done_by, author_id, version, request_key, request_digest, created_at, updated_at)
         VALUES (:id, :t, :b, 'Debug task', :a, '2027-03-01 03:00:00+00', 'todo', NULL, NULL, :u, 1, :k, :d, clock_timestamp(), clock_timestamp())"""
brief = None
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
    brief = monitor.execute("SELECT b.id FROM influence_briefs b JOIN influence_event_tasks t ON t.brief_id=b.id WHERE t.id=%s", (task[2],)).fetchone()[0]
names = {"id": str(uuid4()), "t": tenant, "b": brief, "a": actor, "u": actor, "k": f"dbg-{uuid4().hex}", "d": uuid4().hex + uuid4().hex}
cases = [
    ("born todo", ins, names),
    ("born done", ins.replace("'todo', NULL, NULL, :u, 1", "'done', clock_timestamp(), :u, 1"), names | {"id": str(uuid4())}),
    ("reassign", "UPDATE influence_event_tasks SET assignee_id=:a2, version=version+1, updated_at=clock_timestamp() WHERE id=:id", {"id": task[2], "a2": other}),
    ("finish", "UPDATE influence_event_tasks SET status='done', done_at=clock_timestamp(), done_by=:u, version=version+1, updated_at=clock_timestamp() WHERE id=:id", {"id": task[2], "u": actor}),
    ("nothing changed", "UPDATE influence_event_tasks SET updated_at=clock_timestamp() WHERE id=:id", {"id": task[2]}),
]
with Session(engine) as db:
    set_context(db, actor=actor, tenant=tenant)
    sign_actor(db, actor)
    for label, statement, values in cases:
        try:
            db.execute(text(statement), values)
            db.rollback()
            print(label, "-> ACCEPTED (rolled back)")
        except Exception as error:  # noqa: BLE001
            db.rollback()
            origin = getattr(error, "orig", error)
            print(label, "-> REFUSED", getattr(origin, "sqlstate", None), "|", str(getattr(origin, "diag", None) and origin.diag.message_primary or origin)[:260])
engine.dispose()
