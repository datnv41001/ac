"""AGY-06 · Account Operations — «Đổi account owner. Người mới truy được lần hẹn và việc còn mở.» (AD-11, part two).

A customer account has one current owner, recorded in an append-only history that only an approver of the tenant writes. The owner is a
staff member who needs no campaign role: the ownership alone opens one read-only view of the customer, with the latest appointment and
the open appointments and leads of every campaign. A change closes that view for the previous owner in the same moment. An ownership
also ends when the owner's membership changes, until an approver records it again. Both parametrized databases walk the whole flow; the
rules a SQL writer meets are repeated by the database and are checked on PostgreSQL.
"""
import os
from contextlib import closing
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import psycopg
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from agency_fixtures import account
from app import account_owner
from app.access import set_context
from app.database import engine, get_db, prepare_database
from app.main import app
from app.security import sign_actor
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_service_finance import _approved


class SharedProfile:
    """The API for the inputs of several campaigns of one customer: the shared fixture writes the company profile for each campaign,
    and a new revision of it would retire the brief of the campaign before. The first answer stands for the later writes."""

    def __init__(self, api):
        self.api, self.profile = api, None

    def __getattr__(self, name):
        return getattr(self.api, name)

    def post(self, path, **sent):
        if not path.endswith("/business-profile"):
            return self.api.post(path, **sent)
        self.profile = self.profile or self.api.post(path, **sent)
        return self.profile


class Desk:
    """One customer with the first `plans` of its campaigns under an approved service plan, and the calls of the account routes."""

    def __init__(self, api, agency, plans=0):
        self.api, (self.owner, self.base, ((self.customer, scope), (self.other_customer, other))) = api, agency
        self.client, self.other_client = next(iter(scope["clients"])), next(iter(other["clients"]))
        campaigns = sorted((c for c in accepted(api.get(self.base + "/campaigns", headers=self.owner["headers"]))
                            if c["id"] in scope["campaigns"]), key=lambda c: c["id"])
        shared = SharedProfile(api)
        self.plans = [(c["id"], *_approved(shared, self.owner, self.customer, self.client, c)) for c in campaigns[:plans]]
        self.then = datetime.now(timezone.utc) - timedelta(days=1)

    def at(self, hour):
        return (self.then + timedelta(hours=hour)).isoformat()

    def assign(self, subject, revision, *, by=None, client=None, key=None, note="Shift of the account"):
        return self.api.post(f"{self.base}/clients/{client or self.client}/account-owner", headers=(by or self.owner)["headers"],
                             json={"key": key or uuid4().hex, "owner_id": subject["id"], "expected_revision": revision, "note": note})

    def view(self, actor, client=None):
        return self.api.get(f"{self.base}/clients/{client or self.client}/account", headers=actor["headers"])

    def history(self, actor):
        return self.api.get(f"{self.base}/clients/{self.client}/account-owner", headers=actor["headers"])

    def command(self, n, kind, **fields):
        _, root, plan = self.plans[n]
        return accepted(self.api.post(root + "/sandbox/commands", headers=self.owner["headers"],
                                      json={"kind": kind, "request_id": uuid4().hex, "plan_id": plan["id"], **fields}))

    def appointment(self, n, ident, hour):
        self.command(n, "appointment", contract="service-appointment/1", appointment_id=ident, product_id=self.plans[n][2]["product_id"],
                     unit="machine", quantity="1", service_scope="Inspect a synthetic pump", location="Synthetic only",
                     requested_for=self.at(hour + 1), contact_purpose="appointment_request", occurred_at=self.at(hour))

    def decide(self, n, ident, step, revision, hour, **fields):
        self.command(n, "appointment_decision", appointment_id=ident, step=step, expected_revision=revision, occurred_at=self.at(hour), **fields)


def test_the_new_account_owner_reads_the_latest_appointment_and_the_open_work(api, agency):
    desk = Desk(api, agency, plans=2)
    first, second = reader(api, desk.owner, "viewer"), reader(api, desk.owner, "editor")
    here, there = desk.plans[0][0], desk.plans[1][0]
    # nobody owns the account yet: staff read nothing, an approver reads an account without an owner
    assert desk.view(first).status_code == 404
    empty = accepted(desk.view(desk.owner))
    assert (empty["owner"], empty["latest_appointment"], empty["open"]) == (None, None, {"appointments": [], "leads": []})
    # the same appointment id lives in both campaigns of the customer: they stay two appointments; the newest event is recorded first
    desk.appointment(1, "visit-1", 3)
    desk.appointment(0, "visit-1", 1)
    desk.appointment(0, "visit-2", 2)
    desk.decide(0, "visit-2", "cancel", 1, 6, feedback="The buyer moved the inspection to another month")
    granted = accepted(desk.assign(first, 0))
    assert (granted["revision"], granted["owner_id"], granted["assigned_by"], granted["effective"]) == (1, first["id"], desk.owner["id"], True)
    seen = accepted(desk.view(first))
    assert (seen["synthetic"], seen["client_id"], seen["owner"]["owner_id"], seen["owner"]["revision"]) == (True, desk.client, first["id"], 1)
    # the latest appointment is the one with the newest event, open or not; the open work leaves the cancelled one out
    assert (seen["latest_appointment"]["campaign_id"], seen["latest_appointment"]["value"]["id"], seen["latest_appointment"]["value"]["state"]) == (
        here, "visit-2", "cancelled")
    assert seen["latest_appointment"]["value"]["history"][-1]["feedback"] == "The buyer moved the inspection to another month"
    assert [(i["campaign_id"], i["value"]["id"], i["value"]["state"]) for i in seen["open"]["appointments"]] == [
        (there, "visit-1", "requested"), (here, "visit-1", "requested")]
    # the ownership is not a campaign role: it opens no desk, no sandbox and no other customer
    assert api.get(desk.plans[0][1] + "/sandbox", headers=first["headers"]).status_code == 404
    assert api.get(desk.plans[0][1] + "/business-desk/business_owner/inbox", headers=first["headers"]).status_code == 404
    assert desk.view(first, desk.other_client).status_code == 404
    elsewhere = accepted(desk.view(desk.owner, desk.other_client))
    assert (elsewhere["owner"], elsewhere["latest_appointment"], elsewhere["open"]["appointments"]) == (None, None, [])
    assert desk.view(second).status_code == 404
    # the owner changes: the new one reads the same work with its newest state, the previous one reads nothing any more
    desk.decide(1, "visit-1", "confirm", 1, 7, confirmed_for=desk.at(9))
    changed = accepted(desk.assign(second, 1, note="First owner moves to another customer"))
    assert (changed["revision"], changed["owner_id"]) == (2, second["id"])
    now = accepted(desk.view(second))
    assert (now["owner"]["owner_id"], now["owner"]["revision"], now["owner"]["note"]) == (second["id"], 2, "First owner moves to another customer")
    assert (now["latest_appointment"]["campaign_id"], now["latest_appointment"]["value"]["state"]) == (there, "confirmed")
    assert [(i["campaign_id"], i["value"]["id"], i["value"]["state"], i["value"]["revision"]) for i in now["open"]["appointments"]] == [
        (there, "visit-1", "confirmed", 2), (here, "visit-1", "requested", 1)]
    assert desk.view(first).status_code == 404
    past = accepted(desk.history(desk.owner))
    assert [(r["revision"], r["owner_id"], r["effective"]) for r in past] == [(1, first["id"], False), (2, second["id"], True)]


def test_an_open_lead_reaches_the_owner_and_a_closed_one_leaves_the_open_work(api, agency):
    desk = Desk(api, agency, plans=1)
    cid, root, plan = desk.plans[0]
    # a plan whose approved second conversion is a quote request, so the campaign takes leads next to appointments
    revised = accepted(api.post(root + "/engine/plans", headers=desk.owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 1, "manifest_ids": [m["id"] for m in plan["manifests"].values()], "duration_days": 14, "budget_vnd": 50000, "secondary_rfq": True}))
    accepted(api.post(root + "/engine/plans/" + revised["id"] + "/approve", headers=desk.owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": revised["digest"]}))
    desk.plans[0] = (cid, root, revised)
    for n in (1, 2):
        desk.command(0, "rfq", rfq_id=f"quote-{n}", product_id=revised["product_id"], unit="machine", quantity="2", location="Synthetic site",
                     required_date=desk.then.date().isoformat(), contact_purpose="quote_request", occurred_at=desk.at(n))
    desk.command(0, "sales", rfq_id="quote-1", step="reject", expected_revision=1, occurred_at=desk.at(3), reason="Outside the service area")
    staff = reader(api, desk.owner, "viewer")
    accepted(desk.assign(staff, 0))
    seen = accepted(desk.view(staff))
    assert [(i["campaign_id"], i["value"]["id"], i["value"]["state"]) for i in seen["open"]["leads"]] == [(cid, "quote-2", "qualified")]
    assert (seen["latest_appointment"], seen["open"]["appointments"]) == (None, [])


def test_only_an_approver_changes_the_owner_and_an_ownership_ends_with_the_membership(api, agency, monkeypatch):
    desk = Desk(api, agency)
    staff, editor, stranger = reader(api, desk.owner, "viewer"), reader(api, desk.owner, "editor"), account(api, "Elsewhere")
    for actor in (staff, editor, desk.customer, desk.other_customer, stranger):
        assert desk.assign(staff, 0, by=actor).status_code == 404
        assert desk.history(actor).status_code == 404 and desk.view(actor).status_code == 404
    # a customer contact, a stranger and an unknown customer cannot be named; a blank reason is refused
    assert desk.assign(desk.customer, 0).status_code == 404
    assert desk.assign(stranger, 0).status_code == 404
    assert desk.assign(staff, 0, client=uuid4().hex).status_code == 404
    assert desk.assign(staff, 0, note="  ").status_code == 422
    assert accepted(desk.history(desk.owner)) == []
    key = uuid4().hex
    granted = accepted(desk.assign(staff, 0, key=key))
    assert accepted(desk.assign(staff, 0, key=key)) == granted
    assert desk.assign(editor, 0, key=key).status_code == 409
    assert desk.assign(staff, 0, key=key, note="Another reason").status_code == 409
    # a stale revision and the owner who already holds the account change nothing
    assert desk.assign(editor, 0).status_code == 409
    assert desk.assign(staff, 1).status_code == 409
    assert len(accepted(desk.history(desk.owner))) == 1
    events = [e for e in accepted(api.get(desk.base + "/audit", headers=desk.owner["headers"])) if e["event"] == "account_owner_assigned"]
    assert [(e["subject_id"], e["user_id"], e["details"]) for e in events] == [
        (desk.client, desk.owner["id"], {"revision": 1, "owner_id": staff["id"]})]
    # two approvers decide at the same time: the one whose reading is a moment old changes nothing and leaves no audit event
    rows = account_owner._rows
    with monkeypatch.context() as moment:
        moment.setattr(account_owner, "_rows", lambda *where: rows(*where)[:-1])
        assert desk.assign(editor, 0).status_code == 409
    assert [r["owner_id"] for r in accepted(desk.history(desk.owner))] == [staff["id"]]
    assert len([e for e in accepted(api.get(desk.base + "/audit", headers=desk.owner["headers"])) if e["event"] == "account_owner_assigned"]) == 1
    # the staff member leaves the role and comes back: the old ownership does not come back with it
    change_fixture_membership(api, desk.owner["tenant"], staff["id"], "editor")
    change_fixture_membership(api, desk.owner["tenant"], staff["id"], "viewer")
    assert desk.view(staff).status_code == 404
    assert accepted(desk.view(desk.owner))["owner"]["effective"] is False
    renewed = accepted(desk.assign(staff, 1, note="Back on the account"))
    assert (renewed["revision"], renewed["effective"]) == (2, True)
    assert accepted(desk.view(staff))["owner"]["revision"] == 2


RAW = """INSERT INTO client_account_owners (id,tenant_id,client_id,revision,owner_id,membership_epoch,note,request_key,assigned_by,assigned_at)
         VALUES (:id,:tenant,:client,:revision,:owner,:epoch,'Raw SQL writer',:key,:by,CURRENT_TIMESTAMP)"""


def bind_of():
    """The database the API of this test arm writes to."""
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    return engine


def raw(bind, statement, values, *, actor=None, tenant=None, sign=True):
    """The SQLSTATE that refuses one statement sent outside the API ('refused' on SQLite), or None when it is accepted."""
    with Session(bind) as db:
        if bind.dialect.name == "postgresql":
            set_context(db, actor=actor["id"], tenant=tenant)
            if sign:
                sign_actor(db, actor["id"])
        try:
            db.execute(text(statement), values)
            db.commit()
        except DBAPIError as refusal:
            db.rollback()
            return getattr(refusal.orig, "sqlstate", None) or "refused"
    return None


def test_the_history_of_owners_is_append_only_and_the_database_repeats_the_rules(api, agency):
    desk = Desk(api, agency)
    staff, editor, other = reader(api, desk.owner, "viewer"), reader(api, desk.owner, "editor"), account(api, "Rival")
    accepted(desk.assign(staff, 0))
    bind, tenant = bind_of(), desk.owner["tenant"]
    owner = dict(actor=desk.owner, tenant=tenant)
    for statement in ("UPDATE client_account_owners SET owner_id=:x WHERE client_id=:client", "DELETE FROM client_account_owners WHERE client_id=:client"):
        assert raw(bind, statement, {"client": desk.client, **({"x": editor["id"]} if ":x" in statement else {})}, **owner) in ("refused", "42501")
    assert [r["owner_id"] for r in accepted(desk.history(desk.owner))] == [staff["id"]]
    if bind.dialect.name != "postgresql":
        pytest.skip("Row policies, the signed actor and the account function exist on PostgreSQL only")

    def row(subject, revision=2, by=None, **changes):
        return {"id": str(uuid4()), "tenant": tenant, "client": desk.client, "revision": revision, "owner": subject["id"], "epoch": 77,
                "key": uuid4().hex, "by": (by or desk.owner)["id"]} | changes

    # who may write: the signed approver of the tenant, as themselves, for a staff member and the next revision of the account
    assert raw(bind, RAW, row(editor, by=editor), actor=editor, tenant=tenant) == "42501"
    assert raw(bind, RAW, row(staff, by=staff), actor=staff, tenant=tenant) == "42501"
    assert raw(bind, RAW, row(editor), **owner, sign=False) == "42501"
    assert raw(bind, RAW, row(editor, by=editor), **owner) == "42501"
    assert raw(bind, RAW, row(editor), actor=other, tenant=other["tenant"]) == "42501"
    assert raw(bind, RAW, row(desk.customer), **owner) == "42501"
    assert raw(bind, RAW, row(other), **owner) == "42501"
    assert raw(bind, RAW, row(editor, 1), **owner) == "55000"
    assert raw(bind, RAW, row(editor, 3), **owner) == "55000"
    # control: the same statement of the approver is accepted, and the epoch and the clock are the database's, not the writer's
    assert raw(bind, RAW, row(editor), **owner) is None
    assert accepted(desk.history(desk.owner))[-1]["effective"] is True
    assert accepted(desk.view(editor))["owner"]["revision"] == 2 and desk.view(staff).status_code == 404

    def desk_of(actor, *, tenant=tenant, client=desk.client, sign=True):
        with Session(bind) as db:
            set_context(db, actor=actor["id"], tenant=tenant)
            if sign:
                sign_actor(db, actor["id"])
            rows = db.scalar(text("SELECT count(*) FROM client_account_owners WHERE client_id=:c"), {"c": client})
            return db.scalar(text("SELECT amc_acl.account_desk(:t,:c)"), {"t": desk.owner["tenant"], "c": client}) is not None, rows

    # who may read: the current owner through the function only, an approver both ways, everyone else nothing
    assert desk_of(editor) == (True, 0) and desk_of(desk.owner) == (True, 2)
    assert desk_of(staff) == desk_of(desk.customer) == desk_of(editor, sign=False) == (False, 0)
    assert desk_of(other, tenant=other["tenant"]) == desk_of(other) == desk_of(editor, client=desk.other_client) == (False, 0)


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_account_line():
    """With the account line installed whole the API starts; without its version table, or with another version, the same startup
    check refuses. Each partial state exists only inside one transaction of the migration owner, which is rolled back."""
    from migrations.accounts_contract import accounts_installed
    from test_webhooks import SameConnection

    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert accounts_installed(owner)
            for statement in ("DROP TABLE amc_acl.account_versions", "UPDATE amc_acl.account_versions SET version = 2", "INSERT INTO amc_acl.account_versions VALUES (2)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not accounts_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the customer accounts"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert accounts_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()
