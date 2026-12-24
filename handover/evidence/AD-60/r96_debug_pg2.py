"""Run 96: second lab debug (read-only apart from rolled-back statements): the triggers attached to the task table, the rows
each UPDATE changes, and the memberships of one tenant that holds tasks. No secrets are printed.
Usage (cwd = repo, lab environment loaded, AMC_TEST_PG=1): python r96_debug_pg2.py"""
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

DSN = os.environ["AMC_MIGRATION_DSN"]
with psycopg.connect(DSN) as monitor:
    assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
    print("triggers:", monitor.execute("SELECT tgname, tgenabled FROM pg_trigger WHERE tgrelid='public.influence_event_tasks'::regclass ORDER BY tgname").fetchall())
    task = monitor.execute("SELECT t.tenant_id, t.assignee_id, t.id, t.version FROM influence_event_tasks t WHERE t.status='todo' ORDER BY t.created_at DESC LIMIT 1").fetchone()
    staff = monitor.execute("SELECT m.user_id, m.role, m.client_id IS NOT NULL FROM memberships m WHERE m.tenant_id=%s ORDER BY m.role, m.user_id", (task[0],)).fetchall()
    accounts = monitor.execute("SELECT m.user_id, m.role, left(u.email, 14) FROM memberships m JOIN users u ON u.id=m.user_id WHERE m.tenant_id=%s ORDER BY m.role, m.user_id", (task[0],)).fetchall()
    brief = monitor.execute("SELECT brief_id FROM influence_event_tasks WHERE id=%s", (task[2],)).fetchone()[0]
print("task", task[2][:8], "version", task[3], "| memberships of its tenant:", [(a[1], a[2]) for a in accounts])
actor = task[1]
print("actor is the assignee:", any(a[0] == actor for a in staff), "| role:", next((a[1] for a in staff if a[0] == actor), None))
owner = next((a[0] for a in staff if a[1] == "owner"), None)
other = next((a[0] for a in staff if a[0] != actor and a[1] in ("editor", "admin", "owner")), actor)
cases = [
    ("as assignee: nothing changed", "UPDATE influence_event_tasks SET updated_at=clock_timestamp() WHERE id=:id", {"id": task[2]}),
    ("as assignee: reassign to another staff member", "UPDATE influence_event_tasks SET assignee_id=:a2, version=version+1, updated_at=clock_timestamp() WHERE id=:id", {"id": task[2], "a2": other}),
    ("as assignee: reassign to the owner", "UPDATE influence_event_tasks SET assignee_id=:a2, version=version+1, updated_at=clock_timestamp() WHERE id=:id", {"id": task[2], "a2": owner}),
]


def attempt(label, statement, values, who):
    with Session(engine) as db:
        set_context(db, actor=who, tenant=task[0])
        sign_actor(db, who)
        try:
            result = db.execute(text(statement), values)
            db.rollback()
            print(label, "-> ACCEPTED, rows changed:", result.rowcount)
        except Exception as error:  # noqa: BLE001
            db.rollback()
            origin = getattr(error, "orig", error)
            message = origin.diag.message_primary if getattr(origin, "diag", None) is not None else str(origin)
            print(label, "-> REFUSED", getattr(origin, "sqlstate", None), "|", str(message)[:240])


for label, statement, values in cases:
    attempt(label, statement, values, actor)
attempt("as owner: reassign to the owner", cases[2][1], cases[2][2], owner)
attempt("as owner: reassign to the assignee", "UPDATE influence_event_tasks SET assignee_id=:a2, version=version+1, updated_at=clock_timestamp() WHERE id=:id", {"id": task[2], "a2": actor}, owner)
ins = """INSERT INTO influence_event_tasks (id, tenant_id, brief_id, title, assignee_id, deadline, status, done_at, done_by, author_id, version, request_key, request_digest, created_at, updated_at)
         VALUES (:id, :t, :b, 'Debug task', :a, '2027-03-01 03:00:00+00', {values}, :u, 1, :k, :d, clock_timestamp(), clock_timestamp())"""
names = {"id": str(uuid4()), "t": task[0], "b": brief, "a": actor, "u": actor, "k": f"dbg-{uuid4().hex}", "d": uuid4().hex + uuid4().hex}
attempt("as assignee: born done (three expressions)", ins.format(values="'done', clock_timestamp(), :u"), names | {"id": str(uuid4())}, actor)
attempt("as assignee: born done without author", ins.format(values="'done', clock_timestamp(), NULL"), names | {"id": str(uuid4())}, actor)
engine.dispose()
