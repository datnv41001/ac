"""r65: add the audit test of the support desk (criterion 3 of the sandbox stage) before the startup fence section."""
import sys
from pathlib import Path

path = Path(sys.argv[1]); raw = path.read_bytes().decode("utf-8")
assert "\r" not in raw, "the file was LF at run 64"
text = raw


def swap(old, new):
    global text
    assert text.count(old) == 1, (old[:50], text.count(old))
    text = text.replace(old, new)


swap("from sqlalchemy import create_engine, text\n", "from sqlalchemy import create_engine, select, text\n")
swap("from app.main import app\n", "from app.main import app\nfrom app.models import AuditEvent\n")
TEST = '''def audit_of(incident_id):
    """Every audit event about one incident as (event, actor), sorted. On PostgreSQL it is read through the migration owner,
    whose read is not narrowed by a row policy; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id FROM audit_events WHERE subject_id=%s", (incident_id,)).fetchall())
    with Session(bind) as db:
        return sorted((event, actor) for event, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == incident_id)))


def test_every_staff_write_leaves_one_audit_event_and_a_client_write_leaves_none(api, agency):
    """Criterion 3 of the sandbox stage: each write by a staff member leaves one audit event that names the incident and the
    actor. A report and a confirmation by a client contact leave none, because the audit trail takes staff roles only. The
    report made by a staff member is the control that shows the lookup reads what was written."""
    owner, base, ((alice, a), (bob, _)) = agency
    fixer, admin = staff(api, base, owner, "Fixer", "editor"), staff(api, base, owner, "Admin", "admin")
    note = {"note": "Checked the page at ten: the approved price is shown"}
    first = create(api, base + PATH, alice, report())
    assert audit_of(first["id"]) == []
    url = base + PATH + "/" + first["id"]
    assert api.post(url + "/owner", headers=owner["headers"], json={"owner_id": fixer["id"]}).status_code == 200
    assert api.post(url + "/acknowledge", headers=fixer["headers"]).status_code == 200
    stated = api.post(url + "/conditions", headers=fixer["headers"], json={"requirement": "The landing page shows the approved price"})
    assert stated.status_code == 201, stated.text
    confirmed = api.post(url + "/conditions/" + stated.json()["conditions"][0]["id"] + "/confirmation", headers=alice["headers"], json=note)
    assert confirmed.status_code == 200, confirmed.text
    assert api.post(url + "/resolution", headers=fixer["headers"]).status_code == 200
    assert audit_of(first["id"]) == sorted([("support.incident_owner_assigned", owner["id"]), ("support.incident_acknowledged", fixer["id"]),
                                           ("support.incident_condition_added", fixer["id"]), ("support.incident_resolved", fixer["id"])])
    second = create(api, base + PATH, fixer, report(title="Reported by a staff member"))
    assert audit_of(second["id"]) == [("support.incident_reported", fixer["id"])]
    url = base + PATH + "/" + second["id"]
    assert api.post(url + "/owner", headers=owner["headers"], json={"owner_id": fixer["id"]}).status_code == 200
    stated = api.post(url + "/conditions", headers=admin["headers"], json={"requirement": "The mail arrives within a minute"})
    assert stated.status_code == 201, stated.text
    confirmed = api.post(url + "/conditions/" + stated.json()["conditions"][0]["id"] + "/confirmation", headers=admin["headers"], json=note)
    assert confirmed.status_code == 200, confirmed.text
    assert audit_of(second["id"]) == sorted([("support.incident_reported", fixer["id"]), ("support.incident_owner_assigned", owner["id"]),
                                            ("support.incident_condition_added", admin["id"]), ("support.incident_condition_confirmed", admin["id"])])


class SameConnection:
'''
swap("class SameConnection:\n", TEST)
path.write_bytes(text.encode("utf-8"))
print("patched: helper, test, imports")
