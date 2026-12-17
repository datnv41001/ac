"""Billing (module SAA-05, sandbox without a payment provider): the acceptance signal, isolation between tenants and client
contacts, the audit trail, the period arithmetic and the startup check. On PostgreSQL the tests run against the lab database
of the migration publisher (AMC_TEST_PG=1). A period lasts days, so the tests set the clock the module reads."""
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

from app import billing
from app.access import set_context
from app.billing import POLICY, entitlement, window
from app.billing_models import PLANS
from app.database import engine, get_db, prepare_database
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor
from migrations.billing_contract import billing_installed

PATH = "/billing"
START = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)
TWO_PLANS = {"sandbox-starter": (30, 20), "sandbox-team": (30, 100)}
RAW_GRANT = """INSERT INTO work_grants (id, tenant_id, subscription_id, period, request_key, request_digest, work, actor_id, created_at)
            VALUES (:id, :tenant, :sub, :period, :key, :digest, 'Written outside the API', :actor, CURRENT_TIMESTAMP)"""
RAW_PERIOD = """INSERT INTO subscription_periods (id, tenant_id, subscription_id, period, plan_code, starts_at, ends_at, created_at)
            VALUES (:id, :tenant, :sub, 2, 'sandbox-starter', '2026-02-04', '2026-03-06', '2026-02-04')"""


class Clock:
    """The clock of the module, set by the test: a period lasts days."""

    def __init__(self):
        self.now = START

    def __call__(self, db):
        return self.now

    def forward(self, days):
        self.now += days * DAY


@pytest.fixture
def clock(monkeypatch):
    held = Clock()
    monkeypatch.setattr(billing, "clock", held)
    return held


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


def key(label):
    return f"{label}-{uuid4().hex}"


def refused(response, status, word):
    assert response.status_code == status, (response.status_code, response.text)
    assert word in response.json()["detail"].lower(), response.json()["detail"]


def audit_of(subscription):
    """Every audit event about one subscription as (event, actor), sorted. On PostgreSQL it is read through the migration
    owner, whose read is not narrowed by a row policy; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id FROM audit_events WHERE subject_id=%s", (subscription,)).fetchall())
    with Session(bind) as db:
        return sorted((event, actor) for event, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == subscription)))


def ledger(who, tenant, subscription):
    """What stands outside the view, read as the owner of the tenant: (rows of work granted, sum of the counts of the periods)."""
    with Session(bind_of()) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        names = {"t": tenant, "s": subscription}
        grants = db.execute(text("SELECT count(*) FROM work_grants WHERE tenant_id=:t AND subscription_id=:s"), names).scalar()
        counted = db.execute(text("SELECT coalesce(sum(granted),0) FROM subscription_periods WHERE tenant_id=:t AND subscription_id=:s"), names).scalar()
    return grants, counted


def raw_sqlstate(bind, who, tenant, statement, names):
    """The SQLSTATE of one raw statement outside the API, run in a transaction of its own, or None when the database
    accepted it."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(statement), names)
            db.rollback()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate
    return None


def raw_grant(bind, who, tenant, subscription, period, digest, actor):
    """The SQLSTATE of a raw grant outside the API, or None when the database accepted it."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(RAW_GRANT), {"id": str(uuid4()), "tenant": tenant, "sub": subscription, "period": period, "key": uuid4().hex, "digest": digest, "actor": actor})
            db.commit()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate
    return None


def test_the_period_in_force_is_derived_from_the_plan_and_the_clock():
    """Pure functions: the period that holds a moment comes from the last period written and the plan in force; a plan that
    waits takes over from the next period and stays; a cancelled subscription has nothing in force once its period is over."""
    start = START
    end = start + 30 * DAY
    last = type("Row", (), {"period": 1, "plan_code": "sandbox-starter", "starts_at": start, "ends_at": end, "granted": 3})()
    active = type("Row", (), {"status": "active", "pending_plan": None})()
    assert window(active, last, start, TWO_PLANS) == (1, "sandbox-starter", start, end)
    assert window(active, last, end - DAY, TWO_PLANS) == (1, "sandbox-starter", start, end)
    # The first moment after the end is already the next period; in the third period it is the third one.
    assert window(active, last, end, TWO_PLANS) == (2, "sandbox-starter", end, end + 30 * DAY)
    assert window(active, last, start + 75 * DAY, TWO_PLANS) == (3, "sandbox-starter", start + 60 * DAY, start + 90 * DAY)
    waiting = type("Row", (), {"status": "active", "pending_plan": "sandbox-team"})()
    assert window(waiting, last, start + 5 * DAY, TWO_PLANS) == (1, "sandbox-starter", start, end)
    assert window(waiting, last, start + 65 * DAY, TWO_PLANS) == (3, "sandbox-team", start + 60 * DAY, start + 90 * DAY)
    cancelled = type("Row", (), {"status": "canceled", "pending_plan": None})()
    assert window(cancelled, last, start + 5 * DAY, TWO_PLANS) == (1, "sandbox-starter", start, end)
    assert window(cancelled, last, end, TWO_PLANS) is None
    assert window(type("Row", (), {"status": "ended", "pending_plan": None})(), last, start, TWO_PLANS) is None
    # The entitlement names the limit of the plan and the work already counted in the written period, and nothing in a derived one.
    none = entitlement(cancelled, last, end, TWO_PLANS)
    assert (none["state"], none["period"], none["grants_limit"]) == ("none", None, None)
    inside = entitlement(active, last, start, TWO_PLANS)
    assert (inside["state"], inside["period"], inside["grants_limit"], inside["grants_used"]) == ("active", 1, 20, 3)
    full = entitlement(active, type("Row", (), dict(vars(last.__class__), granted=20))(), start, TWO_PLANS)
    assert (full["state"], full["grants_used"]) == ("limited", 20)
    later = entitlement(waiting, last, start + 35 * DAY, TWO_PLANS)
    assert (later["state"], later["period"], later["plan"], later["grants_limit"], later["grants_used"]) == ("active", 2, "sandbox-team", 100, 0)


def test_a_plan_change_and_a_cancellation_reconcile_the_entitlement_before_work_is_granted(api, clock):
    """The acceptance signal of SAA-05: the plan changes and the subscription is cancelled; before work is granted, the
    entitlement is reconciled with the period that holds the moment."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    editor = staff(api, base, owner, "Editor", "editor")
    # The catalogue the database holds is the one the code names.
    assert [(plan["code"], plan["period_days"], plan["grants_per_period"]) for plan in api.get(path + "/plans", headers=owner["headers"]).json()] == [
        (code, days, grants) for code, (_, days, grants, _) in sorted(PLANS.items(), key=lambda item: item[1][2])]
    # 1. The tenant subscribes: period 1 runs on the first plan, nothing is granted yet.
    started = create(api, url, owner, {"plan_code": "sandbox-starter"})
    assert (started["status"], started["plan"], started["pending_plan"], started["version"], started["author_id"], started["policy"]) == (
        "active", "sandbox-starter", None, 1, owner["id"], POLICY)
    assert (started["entitlement"]["state"], started["entitlement"]["period"], started["entitlement"]["plan"]) == ("active", 1, "sandbox-starter")
    assert started["periods"] == [{"period": 1, "plan": "sandbox-starter", "starts_at": START.isoformat(), "ends_at": (START + 30 * DAY).isoformat(),
                                   "closed_at": None, "grants": 0, "state": "open"}]
    # The same request sent again gives the same subscription; the tenant has one subscription.
    assert create(api, url, owner, {"plan_code": "sandbox-starter"})["id"] == started["id"]
    refused(api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-team"}), 409, "already")
    # 2. Work is granted up to the limit of the plan; one unit more is refused and nothing is recorded.
    keys = [key("work") for _ in range(20)]
    granted = [create(api, path + "/grants", editor, {"request_key": request, "work": f"Campaign run {n}"}) for n, request in enumerate(keys)]
    assert [view["entitlement"]["grants_used"] for view in granted] == list(range(1, 21))
    last = granted[-1]
    assert (last["entitlement"]["state"], last["entitlement"]["grants_limit"], last["granted"], last["grant"]["period"], last["grant"]["actor_id"]) == (
        "limited", 20, 20, 1, editor["id"])
    refused(api.post(path + "/grants", headers=editor["headers"], json={"request_key": key("overflow"), "work": "One run too many"}), 403, "no more work")
    assert api.get(url, headers=owner["headers"]).json()["granted"] == 20
    # 3. A request sent again is the same grant and is not counted twice; the same key for other work is a conflict.
    replay = create(api, path + "/grants", editor, {"request_key": keys[0], "work": "Campaign run 0"})
    assert (replay["grant"], replay["granted"], replay["entitlement"]["grants_used"]) == (granted[0]["grant"], 20, 20)
    refused(api.post(path + "/grants", headers=editor["headers"], json={"request_key": keys[0], "work": "Other work"}), 409, "request key")
    # 4. The plan changes: the new plan waits for the next period; the plan in force and the limit do not move yet.
    changed = api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": started["version"]})
    assert changed.status_code == 200, changed.text
    assert (changed.json()["plan"], changed.json()["pending_plan"], changed.json()["version"], changed.json()["entitlement"]["grants_limit"]) == (
        "sandbox-starter", "sandbox-team", 2, 20)
    # A change built on a version read before this one is refused, and so is the plan in force or the one already waiting.
    refused(api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-scale", "version": started["version"]}), 409, "changed since")
    refused(api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": 2}), 422, "waits")
    refused(api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-starter", "version": 2}), 422, "on this plan")
    refused(api.post(url + "/change", headers=owner["headers"], json={"plan_code": "nowhere", "version": 2}), 404, "not found")
    # 5. The clock passes the end of period 1. A read derives period 2 on the new plan and writes nothing.
    clock.forward(31)
    read = api.get(url, headers=owner["headers"]).json()
    assert (read["status"], read["plan"], read["pending_plan"], read["version"]) == ("active", "sandbox-starter", "sandbox-team", 2)
    assert (read["entitlement"]["state"], read["entitlement"]["period"], read["entitlement"]["plan"], read["entitlement"]["grants_limit"]) == (
        "active", 2, "sandbox-team", 100)
    assert (read["entitlement"]["grants_used"], [period["state"] for period in read["periods"]]) == (0, ["past"])
    assert ledger(owner, owner["tenant"], started["id"]) == (20, 20)
    # 6. The next grant reconciles first: period 1 closes, period 2 opens on the new plan, and the work is counted there.
    after = create(api, path + "/grants", editor, {"request_key": key("period-two"), "work": "Spring campaign run"})
    assert (after["status"], after["plan"], after["pending_plan"], after["version"]) == ("active", "sandbox-team", None, 3)
    assert (after["entitlement"]["state"], after["entitlement"]["period"], after["entitlement"]["grants_used"], after["entitlement"]["grants_limit"]) == (
        "active", 2, 1, 100)
    assert (after["granted"], after["grant"]["period"], ledger(owner, owner["tenant"], started["id"])) == (21, 2, (21, 21))
    assert [(period["period"], period["plan"], period["state"], period["grants"]) for period in after["periods"]] == [
        (1, "sandbox-starter", "closed", 20), (2, "sandbox-team", "open", 1)]
    # The new period starts where the old one ended; the old one closed at the first moment the clock was read past its end.
    assert (after["periods"][1]["starts_at"], after["periods"][0]["closed_at"]) == (started["periods"][0]["ends_at"], clock.now.isoformat())
    # 7. The subscription is cancelled: the entitlement lasts until the end of period 2 (it says so), and nothing is deleted.
    cancelled = api.post(url + "/cancel", headers=owner["headers"], json={"version": after["version"]})
    assert cancelled.status_code == 200, cancelled.text
    assert (cancelled.json()["status"], cancelled.json()["plan"], cancelled.json()["pending_plan"], cancelled.json()["version"], cancelled.json()["ended_at"]) == (
        "canceled", "sandbox-team", None, 4, None)
    ending = cancelled.json()["entitlement"]["ends_at"]
    assert ending == after["periods"][1]["ends_at"]
    still = create(api, path + "/grants", editor, {"request_key": key("before-the-end"), "work": "Autumn campaign run"})
    assert (still["status"], still["granted"], still["entitlement"]["state"], still["entitlement"]["grants_used"]) == ("canceled", 22, "active", 2)
    # 8. The clock passes the end of period 2: the subscription has ended. No work is granted, nothing is recorded, everything stays.
    clock.forward(31)
    over = api.get(url, headers=owner["headers"]).json()
    assert (over["status"], over["entitlement"]["state"], [period["state"] for period in over["periods"]]) == ("ended", "none", ["closed", "past"])
    refused(api.post(path + "/grants", headers=editor["headers"], json={"request_key": key("after-the-end"), "work": "Winter campaign run"}), 403, "has ended")
    ended = api.get(url, headers=owner["headers"]).json()
    assert (ended["status"], ended["ended_at"], ended["granted"], ledger(owner, owner["tenant"], started["id"])) == ("ended", ending, 22, (22, 22))
    assert [(period["period"], period["state"], period["grants"]) for period in ended["periods"]] == [(1, "closed", 20), (2, "closed", 2)]
    # An ended subscription neither changes its plan nor is cancelled a second time.
    refused(api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-scale", "version": 4}), 409, "cancelled")
    refused(api.post(url + "/cancel", headers=owner["headers"], json={"version": 4}), 409, "already")


def test_only_staff_of_this_tenant_read_change_cancel_or_grant_work(api, clock, agency):
    """Criterion 2 of the sandbox stage, with real records of another scope: the owner of another tenant and a client contact
    of this tenant (of either client) read nothing, change nothing, cancel nothing and grant nothing, twice over; a reader
    grants nothing and an editor does not decide the plan. The same requests by staff who may are accepted."""
    owner, base, ((alice, _), (bob, _)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH
    path, url = base + PATH, base + PATH + "/subscription"
    mine = create(api, url, owner, {"plan_code": "sandbox-starter"})
    work = {"request_key": key("work"), "work": "A campaign run"}
    change, cancel = {"plan_code": "sandbox-team", "version": mine["version"]}, {"version": mine["version"]}
    # Another tenant: every read and write is refused twice, as for an id that exists nowhere, and nothing is recorded.
    for _ in range(2):
        for response in (api.get(url, headers=stranger["headers"]), api.get(path + "/plans", headers=stranger["headers"]),
                         api.post(url + "/change", headers=stranger["headers"], json=change), api.post(url + "/cancel", headers=stranger["headers"], json=cancel),
                         api.post(path + "/grants", headers=stranger["headers"], json=work)):
            assert response.status_code == 404, response.text
    # A client contact of this tenant, of either client: no read, no change, no cancellation, no grant.
    for contact in (alice, bob):
        for response in (api.get(url, headers=contact["headers"]), api.get(path + "/plans", headers=contact["headers"]),
                         api.post(url + "/change", headers=contact["headers"], json=change), api.post(url + "/cancel", headers=contact["headers"], json=cancel),
                         api.post(path + "/grants", headers=contact["headers"], json=work)):
            assert response.status_code == 404, response.text
    # Staff below the role: a reader grants nothing; an editor does not start, change or cancel a subscription.
    assert api.post(path + "/grants", headers=viewer["headers"], json=work).status_code == 404
    for response in (api.post(url, headers=editor["headers"], json={"plan_code": "sandbox-team"}),
                     api.post(url + "/change", headers=editor["headers"], json=change), api.post(url + "/cancel", headers=editor["headers"], json=cancel)):
        assert response.status_code == 404, response.text
    # A plan that exists nowhere is not found; empty work is not a request.
    assert api.post(url, headers=owner["headers"], json={"plan_code": "nowhere"}).status_code == 404
    assert api.post(url + "/change", headers=owner["headers"], json={"plan_code": "nowhere", "version": 1}).status_code == 404
    assert api.post(path + "/grants", headers=owner["headers"], json=work | {"work": "  "}).status_code == 422
    # Nothing was recorded: the subscription is untouched and no work is granted.
    read = api.get(url, headers=viewer["headers"]).json()
    assert (read["status"], read["plan"], read["pending_plan"], read["version"], read["granted"]) == ("active", "sandbox-starter", None, 1, 0)
    assert audit_of(mine["id"]) == [("billing.subscribed", owner["id"])]
    names = {"t": owner["tenant"], "sub": mine["id"]}
    if bind_of().dialect.name == "sqlite":
        # SQLite has no row policies and no actor: its triggers keep the rules that need neither. A grant and a count written
        # by hand inside the open period are the control; the catalogue, the count, the status and the order of periods are guarded.
        with Session(bind_of()) as db:
            digest = uuid4().hex + uuid4().hex
            values = {"id": str(uuid4()), "tenant": owner["tenant"], "sub": mine["id"], "key": uuid4().hex, "digest": digest, "actor": editor["id"]}
            for statement, given, message in (("UPDATE billing_plans SET grants_per_period = 999", {}, "catalogue"),
                                              ("INSERT INTO billing_plans VALUES ('extra','Extra',30,1,0,'assumed')", {}, "catalogue"),
                                              ("DELETE FROM billing_plans", {}, "catalogue"),
                                              (RAW_GRANT, values | {"period": 7}, "open period"),
                                              ("UPDATE subscription_periods SET granted = granted + 5 WHERE subscription_id=:sub", names, "one unit"),
                                              ("UPDATE subscriptions SET status = 'ended', version = version + 1 WHERE id=:sub", names, "cancelled before it ends"),
                                              (RAW_PERIOD, values, "starts where it ended")):
                with pytest.raises(DBAPIError, match=message):
                    db.execute(text(statement), given)
                db.rollback()
            db.execute(text(RAW_GRANT), values | {"period": 1})
            db.execute(text("UPDATE subscription_periods SET granted = granted + 1 WHERE subscription_id=:sub"), names)
            db.commit()
            # A grant row takes no change and no deletion; a closed period counts no work.
            for statement, given, message in (("UPDATE work_grants SET work = 'Changed' WHERE subscription_id=:sub", names, "append-only"),
                                              ("DELETE FROM work_grants WHERE subscription_id=:sub", names, "append-only"),
                                              ("UPDATE subscription_periods SET granted = granted + 1, closed_at = ends_at WHERE subscription_id=:sub", names, "one unit")):
                with pytest.raises(DBAPIError, match=message):
                    db.execute(text(statement), given)
                db.rollback()
            assert db.execute(text("SELECT count(*) FROM billing_plans")).scalar() == len(PLANS)
            assert db.execute(text("SELECT count(*) FROM work_grants WHERE subscription_id=:sub"), names).scalar() == 1
        outside = 1
    else:
        # Row policies exist on PostgreSQL only: a raw grant by the stranger, by a client contact and by a reader is refused
        # for this subscription, and so is one for a period that does not stand; staff writing inside their scope is accepted.
        bind = bind_of()
        digest = uuid4().hex + uuid4().hex
        assert raw_grant(bind, stranger, owner["tenant"], mine["id"], 1, digest, stranger["id"]) == "42501"
        assert raw_grant(bind, alice, owner["tenant"], mine["id"], 1, digest, alice["id"]) == "42501"
        assert raw_grant(bind, bob, owner["tenant"], mine["id"], 1, digest, bob["id"]) == "42501"
        assert raw_grant(bind, viewer, owner["tenant"], mine["id"], 1, digest, viewer["id"]) == "42501"
        assert raw_grant(bind, editor, owner["tenant"], mine["id"], 4, digest, editor["id"]) == "42501"
        assert raw_grant(bind, editor, owner["tenant"], mine["id"], 1, digest, editor["id"]) is None
        assert raw_grant(bind, stranger, stranger["tenant"], mine["id"], 1, digest, stranger["id"]) == "42501"
        # A write from another scope matches no row and says nothing about it: the counts read as zero are the proof.
        for who, tenant in ((stranger, stranger["tenant"]), (alice, owner["tenant"])):
            with Session(bind) as db:
                set_context(db, actor=who["id"], tenant=tenant)
                sign_actor(db, who["id"])
                assert db.execute(text("SELECT count(*) FROM subscriptions WHERE tenant_id=:t"), names).scalar() == 0
                assert db.execute(text("SELECT count(*) FROM subscription_periods WHERE tenant_id=:t"), names).scalar() == 0
                assert db.execute(text("SELECT count(*) FROM work_grants WHERE tenant_id=:t"), names).scalar() == 0
                assert db.execute(text("UPDATE subscription_periods SET granted = granted + 1 WHERE tenant_id=:t"), names).rowcount == 0
                assert db.execute(text("UPDATE subscriptions SET pending_plan = 'sandbox-scale' WHERE tenant_id=:t"), names).rowcount == 0
                db.rollback()
        # An editor moves a subscription only as the clock makes it move: deciding the plan or cancelling it by hand is refused.
        # The catalogue takes no write from the runtime role; the count of a period moves one unit at a time. The runtime role
        # holds no update on grants at all, so the append-only trigger of that table stands behind the privilege.
        # Each statement runs in a transaction of its own: a proof of identity lasts one transaction.
        for statement, sqlstate in (("UPDATE subscriptions SET status = 'canceled', pending_plan = NULL, version = version + 1 WHERE id=:sub", "42501"),
                                    ("UPDATE subscriptions SET pending_plan = 'sandbox-team', version = version + 1 WHERE id=:sub", "42501"),
                                    ("UPDATE billing_plans SET grants_per_period = 999 WHERE code = 'sandbox-starter'", "42501"),
                                    ("INSERT INTO billing_plans VALUES ('extra','Extra',30,1,0,'assumed')", "42501"),
                                    ("DELETE FROM billing_plans WHERE code = 'sandbox-starter'", "42501"),
                                    ("UPDATE subscription_periods SET granted = granted + 5 WHERE subscription_id=:sub", "42501"),
                                    ("UPDATE work_grants SET work = 'Changed' WHERE subscription_id=:sub", "42501")):
            assert raw_sqlstate(bind, editor, owner["tenant"], statement, names) == sqlstate, statement
        # A period closes once, after its end: the first closing is accepted (and rolled back), the second is refused.
        with Session(bind) as db:
            set_context(db, actor=editor["id"], tenant=owner["tenant"])
            sign_actor(db, editor["id"])
            db.execute(text("UPDATE subscription_periods SET closed_at = ends_at WHERE subscription_id=:sub"), names)
            with pytest.raises(DBAPIError) as twice:
                db.execute(text("UPDATE subscription_periods SET closed_at = now() WHERE subscription_id=:sub"), names)
            assert twice.value.orig.sqlstate == "42501"
        with Session(bind) as db:
            set_context(db, actor=editor["id"], tenant=owner["tenant"])
            sign_actor(db, editor["id"])
            # Every table of the module has its row policies: four tables, twelve policies (the owner read of the periods comes
            # with the invoicing of version 2; the owner read and change of the subscriptions come with the payments of version 4,
            # by which its functions move a subscription that owes). The staff policies are the ten of before: the two owner
            # policies name the migration role alone. Staff read the whole catalogue; the count of the period still agrees
            # with its one grant, and the period is still open.
            assert db.execute(text("SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relnamespace='public'::regnamespace "
                                   "AND relname IN ('billing_plans','subscriptions','subscription_periods','work_grants') ORDER BY relname")).all() == [
                ("billing_plans", True, False), ("subscription_periods", True, True), ("subscriptions", True, True), ("work_grants", True, True)]
            assert db.execute(text("SELECT count(*) FROM pg_policies WHERE schemaname='public' AND tablename IN ('billing_plans','subscriptions',"
                                   "'subscription_periods','work_grants')")).scalar() == 12
            table_owner = db.execute(text("SELECT tableowner FROM pg_tables WHERE schemaname='public' AND tablename='subscriptions'")).scalar()
            assert db.execute(text("SELECT policyname, cmd, roles::text FROM pg_policies WHERE schemaname='public' AND tablename='subscriptions' "
                                   "ORDER BY 1")).all() == [
                ("subscription_add", "INSERT", "{amc_runtime}"), ("subscription_change", "UPDATE", "{amc_runtime}"),
                ("subscription_owner_change", "UPDATE", "{" + table_owner + "}"), ("subscription_owner_read", "SELECT", "{" + table_owner + "}"),
                ("subscription_read", "SELECT", "{amc_runtime}")]
            assert db.execute(text("SELECT count(*) FROM billing_plans")).scalar() == len(PLANS)
            assert db.execute(text("SELECT granted, closed_at FROM subscription_periods WHERE subscription_id=:sub"), names).one() == (0, None)
        with Session(bind) as db:
            set_context(db, actor=alice["id"], tenant=owner["tenant"])
            sign_actor(db, alice["id"])
            # A client contact does not read the plan catalogue either.
            assert db.execute(text("SELECT count(*) FROM billing_plans")).scalar() == 0
        outside = 0
    assert ledger(editor, owner["tenant"], mine["id"]) == (1, outside)
    # The control: the same requests by staff who may are accepted, and the reader sees the result.
    granted = create(api, path + "/grants", editor, work)
    assert granted["granted"] == outside + 1
    changed = api.post(url + "/change", headers=owner["headers"], json=change)
    assert changed.status_code == 200 and (changed.json()["plan"], changed.json()["pending_plan"]) == ("sandbox-starter", "sandbox-team")
    cancelled = api.post(url + "/cancel", headers=owner["headers"], json={"version": changed.json()["version"]})
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "canceled"
    seen = api.get(url, headers=viewer["headers"]).json()
    assert (seen["status"], seen["granted"], len(seen["periods"])) == ("canceled", outside + 1, 1)
    assert audit_of(mine["id"]) == sorted([("billing.subscribed", owner["id"]), ("billing.work_granted", editor["id"]),
                                           ("billing.plan_changed", owner["id"]), ("billing.canceled", owner["id"])])
    # The catalogue is common: the stranger reads it in their own tenant.
    assert len(api.get(other + "/plans", headers=stranger["headers"]).json()) == len(PLANS)


def test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none(api, clock):
    """Criterion 3 of the sandbox stage: each write by a staff member leaves one audit event that names the subscription and
    the actor. A request sent again, and a refused request, leave none. The grant written by an editor is the control that
    shows the lookup reads what was written."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    started = create(api, url, owner, {"plan_code": "sandbox-starter"})
    subscribed = [("billing.subscribed", owner["id"])]
    assert audit_of(started["id"]) == subscribed
    assert create(api, url, owner, {"plan_code": "sandbox-starter"})["id"] == started["id"]
    assert audit_of(started["id"]) == subscribed
    work = {"request_key": key("work"), "work": "Spring campaign run"}
    granted = create(api, path + "/grants", editor, work)
    twice = subscribed + [("billing.work_granted", editor["id"])]
    assert (granted["granted"], granted["grant"]["actor_id"], audit_of(started["id"])) == (1, editor["id"], sorted(twice))
    assert create(api, path + "/grants", editor, work)["grant"] == granted["grant"]
    assert api.post(path + "/grants", headers=viewer["headers"], json=work | {"request_key": key("other")}).status_code == 404
    assert api.post(path + "/grants", headers=editor["headers"], json=work | {"work": "Autumn campaign run"}).status_code == 409
    assert audit_of(started["id"]) == sorted(twice)
    changed = api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": started["version"]})
    assert changed.status_code == 200, changed.text
    three = twice + [("billing.plan_changed", owner["id"])]
    assert audit_of(started["id"]) == sorted(three)
    cancelled = api.post(url + "/cancel", headers=owner["headers"], json={"version": changed.json()["version"]})
    assert (cancelled.status_code, cancelled.json()["status"]) == (200, "canceled")
    four = three + [("billing.canceled", owner["id"])]
    assert audit_of(started["id"]) == sorted(four)
    # The period of the cancelled subscription ends: refusing further work is not a write of the staff member.
    clock.forward(31)
    assert api.post(path + "/grants", headers=editor["headers"], json={"request_key": key("late"), "work": "Winter campaign run"}).status_code == 403
    assert audit_of(started["id"]) == sorted(four)
    assert api.get(url, headers=viewer["headers"]).json()["status"] == "ended"


class SameConnection:
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_billing_line():
    """With the billing line installed whole the API starts; without its version table, or with another version, the same
    startup check refuses. Each partial state exists only inside one transaction of the migration owner, which is rolled
    back, and the check runs there as the unprivileged login the API uses."""
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert billing_installed(owner)
            assert owner.scalars(text("SELECT version FROM amc_acl.billing_versions ORDER BY version")).all() == [1, 2, 3, 4, 5]
            for statement in ("DROP TABLE amc_acl.billing_versions", "UPDATE amc_acl.billing_versions SET version = 6 WHERE version = 1",
                              "DELETE FROM amc_acl.billing_versions WHERE version = 2", "INSERT INTO amc_acl.billing_versions VALUES (7)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not billing_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the billing module"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert billing_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()
