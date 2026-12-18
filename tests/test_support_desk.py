"""Module SAA-09 (AD-06): a reported incident gets an owner, SLA due times and recovery conditions that must be confirmed
before the incident is resolved.

Staff of a tenant see every incident of the tenant; a client contact sees and reports incidents of their own client only.
Reading, reporting, naming the owner, acknowledging, confirming and resolving outside one's scope is refused and nothing is
recorded; on PostgreSQL the same writes are refused by the row policy and by the transition trigger too. The SLA state is a
pure function of the incident and the clock, so it is measured with a clock the test sets."""

from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import os
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account, create
from agency_fixtures import invite_member
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.access import set_context
from app.database import engine, get_db, prepare_database
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor
from app.support_desk import POLICY, SLA, policy_for, sla_view
from app.support_models import SupportIncident
from migrations.support_contract import support_installed

PATH = "/support/incidents"
RAW = """INSERT INTO support_incidents (id, tenant_id, client_id, reporter_id, request_key, request_digest, kind, severity, status,
            title, detail, sla, created_at)
            VALUES (:id, :tenant, :client, :reporter, :key, :digest, 'quality', 'p2', 'open', 'Raw report', 'Written outside the API',
                    cast(:sla AS jsonb), clock_timestamp())"""


def bind_of():
    """The database the API of this test arm writes to."""
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    from app.database import engine
    return engine


def staff(api, base, owner, label, role):
    """An account that accepted an invitation of the owner's tenant with an internal role."""
    member = account(api, label)
    invite_member(api, base, owner["headers"], member["headers"], email=member["email"], role=role)
    return member


def report(**changes):
    body = {"request_key": uuid4().hex, "title": "Landing page shows last year's price", "detail": "Since nine the price block shows the old list.",
            "kind": "quality", "severity": "p2"}
    return body | changes


def at(value):
    return datetime.fromisoformat(value)


def test_the_sla_state_follows_the_clock_and_the_severity():
    """Pure function: the same incident is within both limits, late to acknowledge, late to recover, resolved in time and resolved late."""
    assert POLICY == "sandbox-sla/1" and sorted(SLA) == ["p1", "p2", "p3"]
    assert SLA["p1"][0] < SLA["p2"][0] < SLA["p3"][0] and all(acknowledge < recover for acknowledge, recover in SLA.values())
    opened = datetime(2026, 12, 13, 2, 0, tzinfo=timezone.utc)

    def incident(severity, acknowledged=None, resolved=None):
        return SupportIncident(severity=severity, created_at=opened, acknowledged_at=acknowledged, resolved_at=resolved, sla=policy_for(severity),
                               status="open" if acknowledged is None else "resolved" if resolved else "acknowledged")

    row = incident("p2")
    sla = sla_view(row, opened)
    assert (sla["policy"], sla["acknowledge_minutes"], sla["recover_minutes"], sla["state"]) == (POLICY, 240, 1440, "within")
    assert (sla["acknowledge_due_at"], sla["recover_due_at"]) == ("2026-12-13T06:00:00+00:00", "2026-12-14T02:00:00+00:00")
    assert (sla_view(row, opened + timedelta(minutes=239))["state"], sla_view(row, opened + timedelta(minutes=241))["state"]) == ("within", "acknowledgement_overdue")
    assert sla_view(row, opened + timedelta(days=2))["state"] == "recovery_overdue"
    assert sla_view(incident("p1"), opened + timedelta(minutes=31))["state"] == "acknowledgement_overdue"
    assert sla_view(incident("p3"), opened + timedelta(minutes=31))["state"] == "within"
    # Acknowledged inside its limit: what remains is the recovery limit, even after the acknowledgement limit has passed.
    acknowledged = incident("p2", opened + timedelta(minutes=30))
    assert (sla_view(acknowledged, opened + timedelta(hours=5))["state"], sla_view(acknowledged, opened + timedelta(hours=25))["state"]) == ("within", "recovery_overdue")
    on_time = incident("p2", opened + timedelta(hours=1), opened + timedelta(hours=23))
    late = incident("p2", opened + timedelta(hours=1), opened + timedelta(hours=25))
    assert (sla_view(on_time, opened + timedelta(days=9))["state"], sla_view(late, opened + timedelta(days=9))["state"]) == ("resolved_within", "resolved_late")
    # SQLite hands back datetimes without a zone: they read as UTC.
    naive = SupportIncident(severity="p2", created_at=datetime(2026, 12, 13, 2, 0), acknowledged_at=None, resolved_at=None, status="open", sla=policy_for("p2"))
    assert (sla_view(naive, opened)["state"], sla_view(naive, opened + timedelta(days=2))["state"]) == ("within", "recovery_overdue")


def test_an_incident_gets_an_owner_sla_and_confirmed_recovery_before_it_is_resolved(api, agency):
    owner, base, ((alice, a), (_, _)) = agency
    fixer = staff(api, base, owner, "Fixer", "editor")
    stranger = account(api, "Elsewhere")
    path, client_a, brand_a = base + PATH, next(iter(a["clients"])), sorted(a["brands"])[0]
    # 1. The client contact reports an incident of their own client (they read no brand row, so they name none); the same
    #    request sent again gives the same incident.
    assert api.post(path, headers=alice["headers"], json=report(brand_id=brand_a)).status_code == 404
    body = report()
    created = api.post(path, headers=alice["headers"], json=body)
    assert created.status_code == 201, created.text
    incident = created.json()
    assert (incident["status"], incident["owner_id"], incident["client_id"], incident["brand_id"], incident["reporter_id"]) == ("open", None, client_a, None, alice["id"])
    assert (incident["title"], incident["kind"], incident["severity"]) == (body["title"], "quality", "p2")
    due = incident["sla"]
    assert (due["policy"], due["acknowledge_minutes"], due["recover_minutes"], due["state"]) == (POLICY, 240, 1440, "within")
    assert (at(due["acknowledge_due_at"]), at(due["recover_due_at"])) == (at(incident["created_at"]) + timedelta(minutes=240), at(incident["created_at"]) + timedelta(minutes=1440))
    assert [event["kind"] for event in incident["events"]] == ["reported"] and incident["conditions"] == []
    again = api.post(path, headers=alice["headers"], json=body)
    assert again.status_code == 201 and again.json()["id"] == incident["id"]
    assert api.post(path, headers=alice["headers"], json=body | {"title": "A different report"}).status_code == 409
    assert [item["id"] for item in api.get(path, headers=owner["headers"]).json()] == [incident["id"]]
    url = path + "/" + incident["id"]
    # 2. Only an administrator of the tenant names the owner, and the owner is staff of this tenant.
    for refused in (stranger["id"], alice["id"], str(uuid4())):
        assert api.post(url + "/owner", headers=owner["headers"], json={"owner_id": refused}).status_code == 404, refused
    assert api.post(url + "/owner", headers=alice["headers"], json={"owner_id": fixer["id"]}).status_code == 404
    assigned = api.post(url + "/owner", headers=owner["headers"], json={"owner_id": fixer["id"]})
    assert assigned.status_code == 200 and assigned.json()["owner_id"] == fixer["id"]
    assert [event["kind"] for event in assigned.json()["events"]] == ["reported", "owner_assigned"]
    # 3. Only the owner acknowledges; resolving waits for the acknowledgement and for a confirmed condition.
    assert api.post(url + "/acknowledge", headers=alice["headers"]).status_code == 404
    assert api.post(url + "/resolution", headers=fixer["headers"]).status_code == 409
    acknowledged = api.post(url + "/acknowledge", headers=fixer["headers"])
    assert acknowledged.status_code == 200, acknowledged.text
    assert acknowledged.json()["status"] == "acknowledged" and at(acknowledged.json()["acknowledged_at"]) >= at(incident["created_at"])
    assert api.post(url + "/acknowledge", headers=fixer["headers"]).status_code == 409
    waiting = api.post(url + "/resolution", headers=fixer["headers"])
    assert waiting.status_code == 409 and "condition" in waiting.json()["detail"]
    # 4. The owner states what recovery means; the fixer, neither the reporter nor an administrator, cannot confirm it.
    stated = api.post(url + "/conditions", headers=fixer["headers"], json={"requirement": "The landing page shows the approved price"})
    assert stated.status_code == 201, stated.text
    condition = stated.json()["conditions"][0]
    assert (condition["seq"], condition["requirement"], condition["author_id"], condition["confirmed_by"]) == (1, "The landing page shows the approved price", fixer["id"], None)
    confirm = url + "/conditions/" + condition["id"] + "/confirmation"
    note = {"note": "Checked the page at ten: the approved price is shown"}
    assert api.post(confirm, headers=fixer["headers"], json=note).status_code == 403
    assert api.post(confirm, headers=stranger["headers"], json=note).status_code == 404
    assert api.post(url + "/conditions/" + str(uuid4()) + "/confirmation", headers=alice["headers"], json=note).status_code == 404
    confirmed = api.post(confirm, headers=alice["headers"], json=note)
    assert confirmed.status_code == 200, confirmed.text
    proven = confirmed.json()["conditions"][0]
    assert proven["confirmed_by"] == alice["id"] and proven["confirmed_at"] and proven["note"] == note["note"]
    assert api.post(confirm, headers=alice["headers"], json=note).status_code == 409
    second = api.post(url + "/conditions", headers=owner["headers"], json={"requirement": "The order confirmation mail arrives"}).json()["conditions"][1]
    assert second["seq"] == 2 and second["confirmed_by"] is None
    still = api.post(url + "/resolution", headers=fixer["headers"])
    assert still.status_code == 409 and "condition" in still.json()["detail"]
    # 5. The reporter confirms the second condition too; the owner resolves; the reporter sees the resolved incident; it is final.
    assert api.post(url + "/resolution", headers=alice["headers"]).status_code == 404
    assert api.post(url + "/conditions/" + second["id"] + "/confirmation", headers=alice["headers"], json={"note": "The mail arrived at ten past"}).status_code == 200
    resolved = api.post(url + "/resolution", headers=fixer["headers"])
    assert resolved.status_code == 200, resolved.text
    final = resolved.json()
    assert final["status"] == "resolved" and final["sla"]["state"] == "resolved_within" and at(final["resolved_at"]) >= at(final["acknowledged_at"])
    # The history follows the numbered order of the entries, not the names of the kinds.
    assert [(event["seq"], event["kind"]) for event in final["events"]] == list(enumerate(
        ["reported", "owner_assigned", "acknowledged", "condition_added", "condition_confirmed", "condition_added", "condition_confirmed", "resolved"], start=1)), final["events"]
    assert [(item["seq"], item["confirmed_by"]) for item in final["conditions"]] == [(1, alice["id"]), (2, alice["id"])]
    seen = api.get(url, headers=alice["headers"])
    assert seen.status_code == 200 and seen.json()["status"] == "resolved" and seen.json()["events"] == final["events"]
    assert api.post(url + "/resolution", headers=fixer["headers"]).status_code == 409
    assert api.post(url + "/owner", headers=owner["headers"], json={"owner_id": owner["id"]}).status_code == 409
    assert api.post(url + "/conditions", headers=owner["headers"], json={"requirement": "Late condition"}).status_code == 409


def test_only_this_tenant_and_this_client_see_or_change_an_incident(api, agency):
    owner, base, ((alice, a), (bob, b)) = agency
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH
    path = base + PATH
    client_a, client_b, brand_a = next(iter(a["clients"])), next(iter(b["clients"])), sorted(a["brands"])[0]
    mine = create(api, path, owner, report(client_id=client_a))
    url = path + "/" + mine["id"]
    # Another tenant: every read and write is refused twice, as for an id that exists nowhere, and nothing is recorded.
    for _ in range(2):
        assert api.get(url, headers=stranger["headers"]).status_code == 404
        assert api.post(url + "/owner", headers=stranger["headers"], json={"owner_id": stranger["id"]}).status_code == 404
        assert api.post(url + "/acknowledge", headers=stranger["headers"]).status_code == 404
        assert api.post(url + "/resolution", headers=stranger["headers"]).status_code == 404
        assert api.post(url + "/conditions", headers=stranger["headers"], json={"requirement": "Anything"}).status_code == 404
        assert api.post(other, headers=stranger["headers"], json=report(client_id=client_a, brand_id=brand_a)).status_code == 404
    assert api.get(other, headers=stranger["headers"]).json() == []
    # The contact of the other client in the same tenant: not in the list, not readable, and ids of the first client are refused.
    assert api.get(url, headers=bob["headers"]).status_code == 404
    assert api.get(path, headers=bob["headers"]).json() == []
    for body in ({"client_id": client_a}, {"brand_id": brand_a}, {"client_id": client_b, "brand_id": brand_a}):
        assert api.post(path, headers=bob["headers"], json=report(**body)).status_code == 404, body
    assert api.post(url + "/conditions/" + str(uuid4()) + "/confirmation", headers=bob["headers"], json={"note": "Not mine"}).status_code == 404
    # Nothing was recorded; the tenant owner and the first client's contact still read the incident as reported.
    assert [item["id"] for item in api.get(path, headers=owner["headers"]).json()] == [mine["id"]]
    assert (api.get(url, headers=owner["headers"]).json()["owner_id"], api.get(url, headers=alice["headers"]).status_code) == (None, 200)
    # A report that names a brand without its client takes the brand's client; a pair that does not match is refused.
    by_brand = create(api, path, owner, report(brand_id=brand_a))
    assert (by_brand["client_id"], by_brand["brand_id"]) == (client_a, brand_a)
    assert api.post(path, headers=owner["headers"], json=report(client_id=client_b, brand_id=brand_a)).status_code == 404
    if bind_of().dialect.name != "postgresql":
        return
    # Outside the API (row policies exist on PostgreSQL only): a raw report by the stranger and by the other client's contact
    # is refused for this client, while the same statement inside their own scope is accepted.
    bind = bind_of()
    assert raw_report(bind, stranger, owner["tenant"], client_a) == "42501"
    assert raw_report(bind, bob, owner["tenant"], client_a) == "42501"
    assert raw_report(bind, alice, owner["tenant"], client_a) is None
    assert raw_report(bind, stranger, stranger["tenant"], None) is None
    with Session(bind) as db:
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        sign_actor(db, owner["id"])
        rows = db.execute(text("SELECT client_id, reporter_id FROM support_incidents ORDER BY created_at")).all()
        assert sorted(rows) == sorted([(client_a, owner["id"]), (client_a, owner["id"]), (client_a, alice["id"])])
        assert db.scalar(text("SELECT count(*) FROM support_incident_events WHERE incident_id=:id"), {"id": mine["id"]}) == 1
    # A raw acknowledgement by a staff member who is not the owner is refused by the transition trigger.
    editor = staff(api, base, owner, "Editor", "editor")
    with pytest.raises(DBAPIError) as refused:
        with Session(bind) as db, db.begin():
            set_context(db, actor=editor["id"], tenant=owner["tenant"])
            sign_actor(db, editor["id"])
            db.execute(text("UPDATE support_incidents SET status='acknowledged', acknowledged_at=clock_timestamp() WHERE id=:id"), {"id": mine["id"]})
    assert refused.value.orig.sqlstate == "42501"
    assert api.get(url, headers=owner["headers"]).json()["status"] == "open"


def raw_report(bind, who, tenant, client):
    """One row written as `who` outside the API; the SQLSTATE of a refusal, or None when it was accepted."""
    try:
        with Session(bind) as db, db.begin():
            set_context(db, actor=who["id"], tenant=tenant)
            sign_actor(db, who["id"])
            db.execute(text(RAW), {"id": str(uuid4()), "tenant": tenant, "client": client, "reporter": who["id"], "key": uuid4().hex,
                                   "digest": uuid4().hex + uuid4().hex, "sla": '{"policy": "sandbox-sla/1"}'})
    except DBAPIError as error:
        return error.orig.sqlstate
    return None


def audit_of(incident_id):
    """Every audit event about one incident as (event, actor), sorted. On PostgreSQL it is read through the migration owner,
    whose read is not narrowed by a row policy; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id FROM audit_events WHERE subject_id=%s", (incident_id,)).fetchall())
    with Session(bind) as db:
        return sorted((event, actor) for event, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == incident_id)))


def raw_transition(bind, who, tenant, incident, column):
    """One raw UPDATE of the status of one incident and of its time, run as `who` outside the API and committed; the time
    that was set is 2030-01-01. Returns the clock of the database read just before the statement and read just after it, so
    the time that was stored can be kept inside that window; both are None when the database refused the statement."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        before = db.scalar(text("SELECT clock_timestamp()"))
        try:
            db.execute(text(f"UPDATE support_incidents SET status = :status, {column} = '2030-01-01 00:00:00+00' WHERE id = :id"),
                       {"status": "acknowledged" if column == "acknowledged_at" else "resolved", "id": incident})
            db.commit()
        except DBAPIError:
            db.rollback()
            return None, None
    with Session(bind) as db:
        after = db.scalar(text("SELECT clock_timestamp()"))
    return before, after


def test_the_database_clock_writes_the_acknowledgement_and_resolution_times_not_the_caller(api, agency):
    """The clock overwrite of the trigger `support_incident_transition` (migrations/support_desk/001_incidents.sql lines 86
    and 91, threat T-03 of `docs/AMC-THREAT-MODEL-STAGE3.md`, part one of AD-61): with the role of the person in charge, a
    raw UPDATE that sets `status='acknowledged'`, `acknowledged_at='2030-01-01 00:00:00+00'` — and the same for
    `status='resolved'` and `resolved_at`, once every recovery condition is confirmed — is ACCEPTED, and the time that is
    stored is not the one the statement set, because the trigger overwrites it from `clock_timestamp()`. The stored time is
    proved to be the clock of the database by reading `clock_timestamp()` on both sides of the raw statement and keeping the
    stored time inside that window. The control: the acknowledgement through the API returns a time derived from the clock.
    SQLite arm: API level only — no route accepts a time field (the body models have extra="forbid"), and this branch has no
    trigger, so there is nothing raw to assert: the application itself writes the clock time."""
    owner, base, ((alice, a), (_, _)) = agency
    fixer = staff(api, base, owner, "Fixer", "editor")
    path = base + PATH
    raw_one = create(api, path, alice, report())
    through_api = create(api, path, alice, report(title="The acknowledgement through the API"))
    for incident in (raw_one, through_api):
        named = api.post(path + "/" + incident["id"] + "/owner", headers=owner["headers"], json={"owner_id": fixer["id"]})
        assert named.status_code == 200, named.text
    # The control: the acknowledgement through the API records a time derived from the clock, not one the caller chose.
    acknowledged = api.post(path + "/" + through_api["id"] + "/acknowledge", headers=fixer["headers"])
    assert acknowledged.status_code == 200, acknowledged.text
    read = acknowledged.json()
    assert read["status"] == "acknowledged" and at(read["acknowledged_at"]) >= at(read["created_at"])
    assert at(read["acknowledged_at"]) <= at(read["created_at"]) + timedelta(days=1)
    if bind_of().dialect.name != "postgresql":
        # No route accepts a time field: a report that carries `acknowledged_at` in its body is not a request.
        assert api.post(path, headers=alice["headers"], json=report(**{"acknowledged_at": "2030-01-01T00:00:00+00:00"})).status_code == 422
        return
    bind = bind_of()
    # The raw acknowledgement as the person in charge: accepted, and the stored time sits between the two reads of the
    # clock of the database, not at the 2030 time the statement set.
    before, after = raw_transition(bind, fixer, owner["tenant"], raw_one["id"], "acknowledged_at")
    assert before is not None
    stored = at(api.get(path + "/" + raw_one["id"], headers=owner["headers"]).json()["acknowledged_at"])
    assert before <= stored <= after, (stored, before, after)
    # The same for the resolution: the owner of the incident states what recovery means, the reporter confirms it, and the
    # raw UPDATE of the resolution as the person in charge is accepted with the clock of the database as the stored time.
    stated = api.post(path + "/" + through_api["id"] + "/conditions", headers=fixer["headers"], json={"requirement": "The landing page shows the approved price"})
    assert stated.status_code == 201, stated.text
    condition = stated.json()["conditions"][0]
    confirmed = api.post(path + "/" + through_api["id"] + "/conditions/" + condition["id"] + "/confirmation", headers=alice["headers"],
                         json={"note": "Checked the page at ten: the approved price is shown"})
    assert confirmed.status_code == 200, confirmed.text
    before, after = raw_transition(bind, fixer, owner["tenant"], through_api["id"], "resolved_at")
    final = api.get(path + "/" + through_api["id"], headers=owner["headers"]).json()
    assert final["status"] == "resolved" and before <= at(final["resolved_at"]) <= after, (final["resolved_at"], before, after)
    assert at(final["acknowledged_at"]) <= at(final["resolved_at"])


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
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_support_desk_line():
    """With the support desk line installed whole the API starts; without its version table, or with another version, the
    same startup check refuses. Each partial state exists only inside one transaction of the migration owner, which is
    rolled back, and the check runs there as the unprivileged login the API uses."""
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert support_installed(owner)
            for statement in ("DROP TABLE amc_acl.support_versions", "DELETE FROM amc_acl.support_versions WHERE version = 3",
                              "INSERT INTO amc_acl.support_versions VALUES (4)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not support_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the support desk"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert support_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()


# AD-61 part two (threat T-06 of `docs/AMC-THREAT-MODEL-STAGE3.md`): the audit events of the four modules of stage 3 stay inside
# their tenant. Two layers keep them apart: the filter of the listing route (`GET /api/tenants/{tenant_id}/audit`, `app/main.py`)
# and, on PostgreSQL, the row policy `audit_read` of `audit_events` (`migrations/002_client_isolation.sql`), which takes the admins
# and owners of the tenant of the row. On SQLite there are no roles and no row policies, so the SQLite arm pins the route alone;
# on PostgreSQL the first test pins the route and the second one the policy, by a raw SELECT under the other tenant's owner. Each
# refusal stands next to its positive control in the same run: the listing of each owner holds the four events of their own tenant.
# The tests stand in the file of the first module of the stage because the reader of the negative-test matrix
# (`tests/test_threat_model_stage3.py`) ties every row of the section of AD-19 to a test in the four module files.
AUDIT_EVENTS = ("support.incident_reported", "commercial.sow_created", "billing.subscribed", "influence.brief_created")


def four_module_events(api, owner, label):
    """One staff action in each of the four modules of the owner's tenant, over one client: four audit events.
    Returns the base path of the tenant and the ids of the four subjects the events name."""
    base = "/api/tenants/" + owner["tenant"]
    editor = staff(api, base, owner, label + "Editor", "editor")
    client = create(api, base + "/clients", owner, {"name": "Client " + label})["id"]
    incident = create(api, base + "/support/incidents", editor, {
        "request_key": uuid4().hex, "title": "The landing page shows last year's price",
        "detail": "Since nine the price block shows the old list.", "kind": "quality", "severity": "p2", "client_id": client})
    sow = create(api, base + "/commercial/sows", editor, {
        "client_id": client, "title": "Spring launch landing page", "scope": "Landing page and two variants for the spring launch",
        "price_amount": "12000000", "currency": "VND", "request_key": uuid4().hex})
    subscription = create(api, base + "/billing/subscription", owner, {"plan_code": "sandbox-starter"})
    brief = create(api, base + "/influence/briefs", editor, {"client_id": client, "title": "Spring launch", "request_key": label + "-" + uuid4().hex})
    return base, {"support.incident_reported": incident["id"], "commercial.sow_created": sow["id"],
                  "billing.subscribed": subscription["id"], "influence.brief_created": brief["id"]}


def module_events(rows, subjects):
    """event: subject of the four module actions, as the listing shows them."""
    return sorted((row["event"], row["subject_id"]) for row in rows if row["subject_id"] in subjects.values())


def audit_listing(api, base, who):
    response = api.get(base + "/audit", headers=who["headers"])
    assert response.status_code == 200, response.text
    return response.json()


def test_the_audit_listing_of_a_tenant_holds_the_events_of_that_tenant_only(api):
    """The route `GET /api/tenants/{tenant_id}/audit` keeps the events of one tenant out of the listing of another: two tenants
    each perform the four module actions, and the listing of each owner names the four events of their own tenant (the
    control) and no event of the other — no row of the other tenant and no id shared with the other listing. The proof of the
    filter on a weakened copy (its WHERE on the tenant removed) is made outside this test, on the SQLite arm, where no row
    policy could hide the rows instead. On PostgreSQL the row policy would hide the other tenant's rows even without the
    filter, which is why the second test pins the policy by itself."""
    mine, theirs = account(api, "Agency"), account(api, "OtherTenant")
    base_a, subjects_a = four_module_events(api, mine, "A")
    base_b, subjects_b = four_module_events(api, theirs, "B")
    own, other = audit_listing(api, base_a, mine), audit_listing(api, base_b, theirs)
    # The control: each owner's listing holds the four events of the four modules of their own tenant.
    assert module_events(own, subjects_a) == sorted(subjects_a.items())
    assert module_events(other, subjects_b) == sorted(subjects_b.items())
    # Every row of a listing belongs to the tenant it was read from, and the two listings share no event.
    assert {row["tenant_id"] for row in own} == {mine["tenant"]}, own
    assert {row["tenant_id"] for row in other} == {theirs["tenant"]}, other
    assert not {row["id"] for row in own} & {row["id"] for row in other}
    assert not set(subjects_a.values()) & {row["subject_id"] for row in other}
    assert not set(subjects_b.values()) & {row["subject_id"] for row in own}


def test_at_the_database_the_owner_of_another_tenant_reads_no_audit_event_of_this_tenant(api):
    """The row policy `audit_read` of `audit_events` (`migrations/002_client_isolation.sql`) keeps the audit events of one
    tenant from the owner of another at the database: a raw SELECT under the other tenant's owner, in their own scope, counts
    no row of this tenant, while the same statement under the owner of this tenant counts at least the four events of the four
    modules (the control). The proofs on weakened copies of the policy (it accepts every row; it is dropped) are made outside
    this test. SQLite has no roles and no row policies, so nothing can be checked at the database there: that arm states the
    rule of the route once more and returns."""
    mine, theirs = account(api, "Agency"), account(api, "OtherTenant")
    base_a, subjects_a = four_module_events(api, mine, "A")
    base_b, _ = four_module_events(api, theirs, "B")
    assert all(row["tenant_id"] != mine["tenant"] for row in audit_listing(api, base_b, theirs))
    if bind_of().dialect.name == "sqlite":
        return

    def counted(who, target):
        """Rows of the audit trail of `target`, read outside the API under `who` in the scope of their own tenant."""
        with Session(bind_of()) as db:
            set_context(db, actor=who["id"], tenant=who["tenant"])
            return db.scalar(text("SELECT count(*) FROM audit_events WHERE tenant_id = :tenant"), {"tenant": target})

    assert counted(theirs, mine["tenant"]) == 0
    assert counted(mine, mine["tenant"]) >= len(AUDIT_EVENTS)
    assert counted(theirs, theirs["tenant"]) >= len(AUDIT_EVENTS)
