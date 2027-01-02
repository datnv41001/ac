"""Billing balance (part two of AD-59): the proration arithmetic by hand, the preview of a plan change that writes nothing,
the trial period that grants work and gets no invoice, and the credit ledger of the tenant with its order, its balance and
its request key. On PostgreSQL the tests run against the lab database of the migration publisher (AMC_TEST_PG=1). A period
lasts days, so the tests set the clock the module reads; the new module reads the clock through app.billing, so the two
patch sites of the invoicing tests are enough."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import os
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account
from agency_fixtures import create
from agency_fixtures import invite_member
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app import billing
from app import billing_invoicing as invoicing
from app.access import set_context
from app.billing_balance import prorated
from app.database import get_db
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor

PATH = "/billing"
START = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)
FAR = "2100-01-01T00:00:00Z"  # PostgreSQL compares it with its own clock, which the test cannot set
RAW_CREDIT = """INSERT INTO billing_credits (id, tenant_id, kind, amount_minor, invoice_id, credit_id, note, request_key, request_digest, created_by, created_at)
            VALUES (:id, :tenant, 'use', 1, :invoice, NULL, 'Written outside the API', :key, :digest, :actor, CURRENT_TIMESTAMP)"""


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
    monkeypatch.setattr(invoicing, "clock", held)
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


def drafts(api, base, actor):
    """The invoice list of the tenant, which opens the draft of every period first."""
    response = api.get(base + PATH + "/invoices", headers=actor["headers"])
    assert response.status_code == 200, response.text
    return response.json()


def audit_of(subject):
    """Every audit event about one subject as (event, actor), sorted. On PostgreSQL it is read through the migration owner,
    whose read is not narrowed by a row policy; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id FROM audit_events WHERE subject_id=%s", (subject,)).fetchall())
    with Session(bind) as db:
        return sorted((event, actor) for event, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == subject)))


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


def owner_sqlstate(statement, values):
    """The SQLSTATE of one raw statement run by the migration owner, who holds every privilege the runtime role lacks, in a
    transaction of its own, or None when the database accepted it."""
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
        assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
        try:
            monitor.execute(statement, values)
            monitor.rollback()
        except psycopg.Error as error:
            monitor.rollback()
            return error.sqlstate
    return None


def test_prorated_rounds_half_up_and_away_from_zero_and_clamps_the_remaining_time():
    """Pure arithmetic, by hand: the remaining time of the period carries its share of the price difference, half up, a
    negative difference rounds away from zero, and time beyond the period counts as the whole period."""
    period = 30 * DAY
    assert prorated(199000, 799000, 10 * DAY, period) == 200000
    assert prorated(199000, 799000, 7 * DAY, period) == 140000
    assert prorated(199000, 799000, period, period) == 600000
    assert prorated(199000, 799000, timedelta(0), period) == 0
    assert prorated(799000, 199000, 10 * DAY, period) == -200000
    # A remainder of exactly one half rounds up on the line, and away from zero for a negative difference.
    assert prorated(0, 100, DAY, 8 * DAY) == 13
    assert prorated(100, 0, DAY, 8 * DAY) == -13
    # Time beyond the period is clamped to the period, and the amounts are integers.
    assert prorated(199000, 799000, 45 * DAY, period) == 600000
    assert isinstance(prorated(0, 100, DAY, 8 * DAY), int)


def test_the_preview_of_a_plan_change_calculates_and_writes_nothing(api, clock, agency):
    """The preview mirrors the refusals of a plan change and answers the two lines by hand; nothing is locked, written or
    audited: the version still changes the plan, the periods stand, and no request key row appears anywhere."""
    owner, base, ((alice, _), (bob, _)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    url = base + PATH + "/subscription"
    preview_path = url + "/change/preview"
    started = create(api, url, owner, {"plan_code": "sandbox-starter"})
    assert started["trial_end"] is None
    clock.forward(10)
    # Ten days into the period: the twenty days that remain carry 400000 of the difference, and the next period 600000.
    preview = api.post(preview_path, headers=owner["headers"], json={"plan_code": "sandbox-team", "version": started["version"]})
    assert preview.status_code == 200, preview.text
    held = preview.json()
    assert (held["plan_from"], held["plan_to"], held["period"], held["period_days"], held["written"], held["applies"], held["priced"],
            held["in_trial"]) == ("sandbox-starter", "sandbox-team", 1, 30, False, "next_period", True, False)
    assert (held["lines"], held["total_minor"]) == ([{"kind": "remaining", "amount_minor": 400000},
                                                     {"kind": "next_period", "amount_minor": 600000}], 1000000)
    assert (held["remaining_seconds"], held["effective_from"], held["now"]) == (20 * 24 * 3600, (START + 30 * DAY).isoformat(), clock.now.isoformat())
    assert held["note"].startswith("Chỉ là phép tính xem trước")
    # Twenty days in, with ten days left: 200000 of the difference, by the hand numbers of the amendment.
    clock.forward(10)
    later = api.post(preview_path, headers=owner["headers"], json={"plan_code": "sandbox-team", "version": started["version"]}).json()
    assert ([line["amount_minor"] for line in later["lines"]], later["total_minor"], later["remaining_seconds"]) == ([200000, 600000], 800000, 10 * 24 * 3600)
    # Nothing is written: the same request gives the same answer, the version still changes the plan, and the periods stand.
    assert api.post(preview_path, headers=owner["headers"], json={"plan_code": "sandbox-team", "version": started["version"]}).json() == later
    read = api.get(url, headers=viewer["headers"]).json()
    assert (read["version"], read["plan"], read["pending_plan"], read["periods"]) == (started["version"], "sandbox-starter", None, started["periods"])
    assert audit_of(started["id"]) == [("billing.subscribed", owner["id"])]
    with Session(bind_of()) as db:
        for table in ("work_grants", "billing_tax_rates", "billing_credits"):
            assert db.execute(text(f"SELECT count(*) FROM {table} WHERE tenant_id=:t"), {"t": owner["tenant"]}).scalar() == 0
    # The refusals mirror the plan change: a plan that exists nowhere, a stale version, the plan in force; a reader, an
    # editor and a client contact are refused as for an id that exists nowhere.
    refused(api.post(preview_path, headers=owner["headers"], json={"plan_code": "nowhere", "version": started["version"]}), 404, "not found")
    refused(api.post(preview_path, headers=owner["headers"], json={"plan_code": "sandbox-team", "version": 9}), 409, "changed since")
    refused(api.post(preview_path, headers=owner["headers"], json={"plan_code": "sandbox-starter", "version": started["version"]}), 422, "on this plan")
    for actor in (viewer, editor, alice, bob):
        assert api.post(preview_path, headers=actor["headers"], json={"plan_code": "sandbox-team", "version": started["version"]}).status_code == 404
    # The plan that waits is not a change, and a cancelled subscription, in force or not, changes nothing.
    changed = api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": started["version"]})
    assert changed.status_code == 200, changed.text
    refused(api.post(preview_path, headers=owner["headers"], json={"plan_code": "sandbox-team", "version": changed.json()["version"]}), 422, "waits")
    cancelled = api.post(url + "/cancel", headers=owner["headers"], json={"version": changed.json()["version"]})
    assert cancelled.status_code == 200, cancelled.text
    refused(api.post(preview_path, headers=owner["headers"], json={"plan_code": "sandbox-scale", "version": cancelled.json()["version"]}), 409, "cancelled")
    clock.forward(31)
    refused(api.post(preview_path, headers=owner["headers"], json={"plan_code": "sandbox-scale", "version": cancelled.json()["version"]}), 409, "cancelled")
    # The previews decided nothing: the audit trail holds only what the plan change and the cancellation wrote.
    assert audit_of(started["id"]) == sorted([("billing.subscribed", owner["id"]), ("billing.plan_changed", owner["id"]),
                                              ("billing.canceled", owner["id"])])


def test_a_trial_period_runs_on_the_plan_without_an_invoice(api, clock):
    """Period 1 of a subscription with trial days is the trial: it lasts trial_days, grants work under the limit of the plan,
    gets no invoice and reads trial_end; sent again, the subscribe request returns the subscription as it stands; the next
    period opens on the plan, with its draft invoice, and a plan changed during the trial takes over there."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    started = create(api, url, owner, {"plan_code": "sandbox-team", "trial_days": 7})
    assert (started["status"], started["plan"], started["version"], started["trial_end"]) == ("active", "sandbox-team", 1, (START + 7 * DAY).isoformat())
    assert started["periods"] == [{"period": 1, "plan": "sandbox-team", "starts_at": START.isoformat(), "ends_at": (START + 7 * DAY).isoformat(),
                                   "closed_at": None, "grants": 0, "state": "open"}]
    # Work is granted in the trial, under the limit of the plan, and the trial period gets no invoice.
    granted = create(api, path + "/grants", owner, {"request_key": key("trial"), "work": "A campaign run in the trial"})
    assert (granted["entitlement"]["state"], granted["entitlement"]["period"], granted["entitlement"]["grants_used"], granted["granted"]) == (
        "active", 1, 1, 1)
    assert api.get(path + "/invoices", headers=owner["headers"]).json() == []
    # The preview in the trial prices nothing: the remaining line is 0 and the next period carries the whole difference.
    preview = api.post(url + "/change/preview", headers=owner["headers"], json={"plan_code": "sandbox-starter", "version": started["version"]}).json()
    assert (preview["in_trial"], preview["priced"], [line["amount_minor"] for line in preview["lines"]], preview["total_minor"]) == (
        True, False, [0, -600000], -600000)
    # Trial days outside 0..30 are not a request; sent again, the subscribe request returns the subscription as it stands.
    assert api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-team", "trial_days": 31}).status_code == 422
    assert api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-team", "trial_days": -1}).status_code == 422
    assert create(api, url, owner, {"plan_code": "sandbox-team", "trial_days": 7})["id"] == started["id"]
    assert create(api, url, owner, {"plan_code": "sandbox-team"})["id"] == started["id"]
    # A plan changed during the trial waits for the period after the trial.
    changed = api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-starter", "version": started["version"]})
    assert changed.status_code == 200, changed.text
    assert (changed.json()["plan"], changed.json()["pending_plan"], changed.json()["version"]) == ("sandbox-team", "sandbox-starter", 2)
    # The clock passes trial_end: the next grant settles the ledger, the plan takes over there, and period 2 is invoiced on it.
    clock.forward(8)
    after = create(api, path + "/grants", owner, {"request_key": key("after"), "work": "A campaign run after the trial"})
    assert (after["plan"], after["pending_plan"], after["version"], after["grant"]["period"]) == ("sandbox-starter", None, 3, 2)
    assert (after["entitlement"]["period"], after["entitlement"]["plan"], after["entitlement"]["grants_limit"]) == (2, "sandbox-starter", 20)
    assert after["trial_end"] == (START + 7 * DAY).isoformat()
    assert [(period["period"], period["plan"], period["grants"], period["state"]) for period in after["periods"]] == [
        (1, "sandbox-team", 1, "closed"), (2, "sandbox-starter", 1, "open")]
    invoices = api.get(path + "/invoices", headers=owner["headers"]).json()
    assert [(invoice["number"], invoice["subtotal_minor"]) for invoice in invoices] == [(1, 199000)]
    assert invoices[0]["lines"][0]["label"].endswith("kỳ 2")


def test_a_credit_pays_the_open_invoices_in_order_and_within_the_balance(api, clock):
    """A grant raises the balance and a use pays one open invoice, credited and due by hand; every refusal of the ledger
    writes nothing: a use above the amount of the invoice, above the balance, on a draft or a void invoice, and on a later
    invoice while an earlier one is not covered in full."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    create(api, url, owner, {"plan_code": "sandbox-starter"})
    (first,) = drafts(api, base, owner)
    issued = api.post(path + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1})
    assert issued.status_code == 200 and issued.json()["total_minor"] == 199000, issued.text
    grant_body = {"kind": "grant", "amount_minor": 150000, "expires_at": FAR, "note": "Quà tặng", "request_key": key("grant")}
    granted = create(api, path + "/credits", owner, grant_body)
    assert (granted["kind"], granted["amount_minor"], granted["invoice_id"], granted["credit_id"], granted["expires_at"], granted["note"]) == (
        "grant", 150000, None, None, "2100-01-01T00:00:00+00:00", "Quà tặng")
    clock.forward(1)
    use_body = {"kind": "use", "amount_minor": 100000, "invoice_id": first["id"], "note": "Trả trước", "request_key": key("use")}
    used = create(api, path + "/credits", owner, use_body)
    assert (used["kind"], used["amount_minor"], used["invoice_id"], used["credit_id"], used["expires_at"]) == ("use", 100000, first["id"], None, None)
    held = api.get(path + "/credits", headers=owner["headers"]).json()
    assert (held["balance_minor"], held["expired_minor"]) == (50000, 0)
    assert [(invoice["number"], invoice["total_minor"], invoice["credited_minor"], invoice["due_minor"]) for invoice in held["invoices"]] == [
        (1, 199000, 100000, 99000)]
    assert [entry["id"] for entry in held["entries"]] == [used["id"], granted["id"]]
    # A use above the balance of the ledger is refused, and so is a use above the amount of the invoice; neither writes.
    refused(api.post(path + "/credits", headers=owner["headers"], json=use_body | {"amount_minor": 99000, "request_key": key("over-balance")}),
            409, "số dư tín dụng không đủ")
    refused(api.post(path + "/credits", headers=owner["headers"], json=use_body | {"amount_minor": 100000, "request_key": key("over-invoice")}),
            409, "tín dụng không vượt số tiền của hóa đơn")
    # A draft is not paid: the invoice of the next period is opened by the read, and refused as a use until it is issued.
    clock.forward(31)
    assert api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work"), "work": "A campaign run"}).status_code == 201
    (second,) = [invoice for invoice in drafts(api, base, owner) if invoice["id"] != first["id"]]
    assert (second["number"], second["status"]) == (2, "draft")
    refused(api.post(path + "/credits", headers=owner["headers"], json=use_body | {"invoice_id": second["id"], "request_key": key("draft")}),
            409, "đã phát hành")
    assert api.post(path + f"/invoices/{second['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    # The second invoice is paid only after the first one is covered in full.
    refused(api.post(path + "/credits", headers=owner["headers"], json=use_body | {"invoice_id": second["id"], "request_key": key("order")}),
            409, "trước đó")
    assert api.post(path + f"/invoices/{second['id']}/void", headers=owner["headers"], json={"expected_version": 2, "reason": "Sai kỳ"}).status_code == 200
    refused(api.post(path + "/credits", headers=owner["headers"], json=use_body | {"invoice_id": second["id"], "request_key": key("void")}),
            409, "đã phát hành")
    # The ledger is unchanged: every refusal wrote nothing.
    held = api.get(path + "/credits", headers=owner["headers"]).json()
    assert (held["balance_minor"], held["expired_minor"], [entry["id"] for entry in held["entries"]], held["invoices"]) == (
        50000, 0, [used["id"], granted["id"]], [{"invoice_id": first["id"], "number": 1, "total_minor": 199000, "credited_minor": 100000,
                                                 "due_minor": 99000}])


def test_an_expire_writes_off_part_of_a_grant_and_the_request_key_replays_once(api, clock, agency):
    """An expire writes off part of one grant of the tenant and never more than the grant still carries; the balance falls
    and expired_minor rises. The same key with the same content is the same row and writes nothing again; the same key with
    other content is a conflict. A reader reads the ledger; a viewer, an editor and a client contact write nothing. Every
    written entry leaves one audit event, a replay and a refusal leave none, and a request that is not a request is refused."""
    owner, base, ((alice, _), (bob, _)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    path, url = base + PATH, base + PATH + "/subscription"
    create(api, url, owner, {"plan_code": "sandbox-starter"})
    (first,) = drafts(api, base, owner)
    assert api.post(path + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    grant_body = {"kind": "grant", "amount_minor": 150000, "expires_at": FAR, "request_key": key("grant")}
    granted = create(api, path + "/credits", owner, grant_body)
    clock.forward(1)
    use_body = {"kind": "use", "amount_minor": 100000, "invoice_id": first["id"], "request_key": key("use")}
    used = create(api, path + "/credits", owner, use_body)
    # The same key with the same content is the same row; with other content it is a conflict. Neither writes again.
    assert api.post(path + "/credits", headers=owner["headers"], json=grant_body).status_code == 200
    assert [entry["id"] for entry in api.get(path + "/credits", headers=owner["headers"]).json()["entries"]] == [used["id"], granted["id"]]
    refused(api.post(path + "/credits", headers=owner["headers"], json=grant_body | {"amount_minor": 1}), 409, "nội dung khác")
    assert [entry["id"] for entry in api.get(path + "/credits", headers=owner["headers"]).json()["entries"]] == [used["id"], granted["id"]]
    # An expire writes off the rest of the balance, and never more than the grant still carries.
    clock.forward(1)
    expire_body = {"kind": "expire", "amount_minor": 50000, "credit_id": granted["id"], "request_key": key("expire")}
    expired = create(api, path + "/credits", owner, expire_body)
    assert (expired["kind"], expired["credit_id"], expired["invoice_id"]) == ("expire", granted["id"], None)
    held = api.get(path + "/credits", headers=owner["headers"]).json()
    assert (held["balance_minor"], held["expired_minor"]) == (0, 50000)
    refused(api.post(path + "/credits", headers=owner["headers"], json=expire_body | {"amount_minor": 100001, "request_key": key("expire-more")}),
            409, "phần còn lại")
    # A reader reads the ledger; a viewer, an editor and a client contact of either client write nothing.
    assert api.get(path + "/credits", headers=viewer["headers"]).status_code == 200
    for actor in (viewer, editor, alice, bob):
        assert api.post(path + "/credits", headers=actor["headers"],
                        json=grant_body | {"request_key": key(f"refused-{actor['id']}")}).status_code == 404
    # A row that does not carry the shape of its kind, and a grant that expires in the past or without its zone, are not a
    # request; a key that is too short and an unknown field are not one either.
    for change in ({"kind": "other"}, {"kind": "use"}, {"kind": "expire"}, {"amount_minor": 0}, {"amount_minor": -5},
                   {"invoice_id": first["id"]}, {"credit_id": granted["id"]}, {"expires_at": "2020-01-01T00:00:00Z"},
                   {"expires_at": "2020-01-01T00:00:00"}, {"request_key": "short"}, {"extra": True}):
        assert api.post(path + "/credits", headers=owner["headers"],
                        json=grant_body | {"request_key": key("invalid")} | change).status_code == 422, change
    # One audit event per written entry, and none for a replay or a refusal.
    for written in (granted, used, expired):
        assert audit_of(written["id"]) == [("billing.credit_recorded", owner["id"])]


def test_an_invoice_that_carries_credit_is_not_voided(api, clock):
    """A use of the credit ledger holds on an open invoice: voiding it would take that credit away, so the move is refused
    and the invoice stays open at its version, with no new audit event; an invoice without credit is still voided."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    create(api, url, owner, {"plan_code": "sandbox-starter"})
    (only,) = drafts(api, base, owner)
    clock.forward(31)
    assert api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work"), "work": "A campaign run"}).status_code == 201
    held = drafts(api, base, owner)
    paid = next(invoice for invoice in held if invoice["id"] == only["id"])
    clean = next(invoice for invoice in held if invoice["id"] != only["id"])
    assert api.post(path + f"/invoices/{paid['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    assert api.post(path + f"/invoices/{clean['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    create(api, path + "/credits", owner, {"kind": "grant", "amount_minor": 100000, "request_key": key("grant")})
    create(api, path + "/credits", owner, {"kind": "use", "amount_minor": 50000, "invoice_id": paid["id"], "request_key": key("use")})
    refused(api.post(path + f"/invoices/{paid['id']}/void", headers=owner["headers"], json={"expected_version": 2, "reason": "Sai kỳ"}),
            409, "tín dụng")
    after = api.get(path + f"/invoices/{paid['id']}", headers=owner["headers"]).json()
    assert (after["status"], after["version"]) == ("open", 2)
    assert audit_of(paid["id"]) == [("billing.invoice_issued", owner["id"])]
    voided = api.post(path + f"/invoices/{clean['id']}/void", headers=owner["headers"], json={"expected_version": 2, "reason": "Sai kỳ"})
    assert voided.status_code == 200 and voided.json()["status"] == "void", voided.text


def test_only_staff_of_this_tenant_read_or_write_the_credits(api, clock, agency):
    """The ledger of a tenant is read by its staff and written only by its administrators: a client contact and the
    administrator of another tenant are refused as for an id that exists nowhere, at the API and in raw SQL. No raw
    statement of the runtime role writes a row, a reference is a row of the same tenant, and the ledger is append-only."""
    owner, base, ((alice, _), (bob, _)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH
    path, url = base + PATH, base + PATH + "/subscription"
    create(api, url, owner, {"plan_code": "sandbox-starter"})
    (first,) = drafts(api, base, owner)
    assert api.post(path + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    granted = create(api, path + "/credits", owner, {"kind": "grant", "amount_minor": 150000, "request_key": key("grant")})
    # Another tenant: every read and write here is refused twice, as for an id that exists nowhere.
    for _ in range(2):
        for response in (api.get(path + "/credits", headers=stranger["headers"]),
                         api.post(path + "/credits", headers=stranger["headers"],
                                  json={"kind": "grant", "amount_minor": 1, "request_key": key("stranger")})):
            assert response.status_code == 404, response.text
    # The stranger reads their own tenant: no credits of their own.
    assert api.get(other + "/credits", headers=stranger["headers"]).json()["entries"] == []
    # A client contact of this tenant, of either client: no read and no write.
    for contact in (alice, bob):
        for response in (api.get(path + "/credits", headers=contact["headers"]),
                         api.post(path + "/credits", headers=contact["headers"],
                                  json={"kind": "grant", "amount_minor": 1, "request_key": key("contact")})):
            assert response.status_code == 404, response.text
    # Staff below the role: a reader reads the ledger and writes nothing; an editor decides nothing.
    assert api.get(path + "/credits", headers=viewer["headers"]).status_code == 200
    for actor in (viewer, editor):
        assert api.post(path + "/credits", headers=actor["headers"],
                        json={"kind": "grant", "amount_minor": 1, "request_key": key("staff")}).status_code == 404
    names = {"t": owner["tenant"], "tenant": owner["tenant"], "id": str(uuid4()), "key": uuid4().hex, "digest": uuid4().hex + uuid4().hex,
             "actor": owner["id"], "invoice": first["id"], "credit": granted["id"]}
    if bind_of().dialect.name == "sqlite":
        # SQLite has no row policies and no actor: its triggers keep the rules that need neither. A credit takes inserts
        # only, and a reference is a row of the same tenant.
        with Session(bind_of()) as db:
            for statement, given, message in ((RAW_CREDIT, names | {"tenant": stranger["tenant"]}, "references of its own tenant"),
                                              ("UPDATE billing_credits SET amount_minor = 1 WHERE tenant_id=:t", names, "append-only"),
                                              ("DELETE FROM billing_credits WHERE tenant_id=:t", names, "append-only")):
                with pytest.raises(DBAPIError, match=message):
                    db.execute(text(statement), given)
                db.rollback()
            assert db.execute(text("SELECT count(*) FROM billing_credits WHERE tenant_id=:t"), names).scalar() == 1
    else:
        bind = bind_of()
        # The runtime role reads the ledger and holds no write on it at all: every write goes through the function of the
        # migration, and the append-only trigger stands behind that privilege.
        assert raw_sqlstate(bind, owner, owner["tenant"], RAW_CREDIT, names) == "42501"
        assert raw_sqlstate(bind, owner, owner["tenant"], "UPDATE billing_credits SET amount_minor = 1 WHERE tenant_id=:t", names) == "42501"
        assert raw_sqlstate(bind, owner, owner["tenant"], "DELETE FROM billing_credits WHERE tenant_id=:t", names) == "42501"
        # A reference is a row of the same tenant: a use naming the invoice of another tenant is refused by the trigger,
        # which runs before the row policy speaks.
        assert raw_sqlstate(bind, stranger, stranger["tenant"], RAW_CREDIT, names | {"tenant": stranger["tenant"]}) == "42501"
        # A user of another scope matches no row and says nothing about it: the counts read as zero are the proof.
        for who, tenant in ((stranger, stranger["tenant"]), (alice, owner["tenant"])):
            with Session(bind) as db:
                set_context(db, actor=who["id"], tenant=tenant)
                sign_actor(db, who["id"])
                assert db.execute(text("SELECT count(*) FROM billing_credits WHERE tenant_id=:t"), names).scalar() == 0
                assert db.execute(text("SELECT count(*) FROM billing_credits")).scalar() == 0
                db.rollback()
        # The ledger is append-only for whoever holds the privilege too: the migration owner is stopped by the trigger.
        assert owner_sqlstate("UPDATE billing_credits SET amount_minor = 1 WHERE tenant_id = %s", (owner["tenant"],)) == "55000"
        assert owner_sqlstate("DELETE FROM billing_credits WHERE tenant_id = %s", (owner["tenant"],)) == "55000"
    held = api.get(path + "/credits", headers=viewer["headers"]).json()
    assert (held["balance_minor"], held["expired_minor"], [entry["id"] for entry in held["entries"]]) == (150000, 0, [granted["id"]])


def test_a_credit_row_carries_the_shape_of_its_kind_and_a_grant_expires_after_now(api, clock):
    """A row that does not carry the shape of its kind is not a request, and a grant that expires at or before the clock
    is not one either: each refusal carries its own text, on both arms alike, before any write is sent."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    create(api, url, owner, {"plan_code": "sandbox-starter"})
    grant_body = {"kind": "grant", "amount_minor": 1000, "expires_at": FAR, "request_key": key("shape")}
    refused(api.post(path + "/credits", headers=owner["headers"], json=grant_body | {"invoice_id": "x"}), 422, "hình dạng")
    refused(api.post(path + "/credits", headers=owner["headers"], json=grant_body | {"credit_id": "x"}), 422, "hình dạng")
    refused(api.post(path + "/credits", headers=owner["headers"], json=grant_body | {"kind": "use"}), 422, "hình dạng")
    refused(api.post(path + "/credits", headers=owner["headers"], json=grant_body | {"kind": "expire"}), 422, "hình dạng")
    refused(api.post(path + "/credits", headers=owner["headers"], json=grant_body | {"expires_at": clock.now.isoformat()}), 422, "hiện tại")
    refused(api.post(path + "/credits", headers=owner["headers"], json=grant_body | {"expires_at": "2020-01-01T00:00:00Z"}), 422, "hiện tại")
    assert api.get(path + "/credits", headers=owner["headers"]).json()["entries"] == []


def test_two_arrivals_with_one_request_key_collide_in_the_record(client, clock):
    """Two arrivals with one request key at once: the record's guard turns the duplicate key at the flush into the replay
    refusal and the loser records nothing. The route never lets this happen — it looks the key up first — so the test
    calls the record the way the route calls it on the SQLite arm."""
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app.billing_balance import Credit, record
    owner = account(client, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    create(client, base + PATH + "/subscription", owner, {"plan_code": "sandbox-starter"})
    body = Credit(kind="grant", amount_minor=50000, request_key=key("twice"))
    actor = SimpleNamespace(id=owner["id"])
    with Session(bind_of()) as db:
        assert record(db, owner["tenant"], body, actor, clock.now) is True
        db.commit()
    with Session(bind_of()) as db:
        with pytest.raises(HTTPException) as collided:
            record(db, owner["tenant"], body, actor, clock.now)
    assert collided.value.status_code == 409 and "lần nữa" in str(collided.value.detail), collided.value.detail
    with Session(bind_of()) as db:
        assert db.execute(text("SELECT count(*) FROM billing_credits WHERE tenant_id=:t"),
                          {"t": owner["tenant"]}).scalar() == 1


CREDIT_WRITE = "SELECT amc_acl.credit_add("
RIVAL_CREDIT = """INSERT INTO billing_credits (id, tenant_id, kind, amount_minor, invoice_id, credit_id, note, expires_at, request_key, request_digest, created_by, created_at)
             VALUES (%s, %s, 'grant', 50000, NULL, NULL, 'Written outside the API', NULL, %s, %s, %s, CURRENT_TIMESTAMP)"""


@pytest.fixture
def lab():
    """The PostgreSQL arm alone. The race for a request key is decided by the unique index behind the database function and
    a failure of another kind surfaces from the function call, so a test that takes this fixture has no SQLite variant: it
    is skipped there like the PostgreSQL variant of `api`."""
    if os.environ.get("AMC_TEST_PG") != "1":
        pytest.skip("Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests")
    from agency_fixtures import postgres_api

    with postgres_api() as real:
        yield real


def before_the_write(monkeypatch, call, what):
    """The next time the API is about to send `call` to the database, `what` happens first: the write of a rival that
    reached the database between the API's read and the API's write, or a failure of another kind. Hooked where the driver
    sends the statement: the credit route reads its function through `Session.scalar`, which does not pass through
    `Session.execute`."""
    import psycopg

    original, done = psycopg.Cursor.execute, []

    def execute(self, query, *args, **kwargs):
        if not done and str(query).lstrip().startswith(call):
            done.append(True)
            what()
        return original(self, query, *args, **kwargs)

    monkeypatch.setattr(psycopg.Cursor, "execute", execute)


def test_a_credit_that_lost_the_race_for_its_request_key_is_refused_and_records_nothing(lab, monkeypatch):
    """Between the database function's read of the request key and its insert, a rival's row with the same key reaches the
    database outside the function: the API's insert waits on the unique index of the request key until the rival commits
    and then fails with that index's unique violation, so the API answers 409 «Khoá yêu cầu đã được dùng, hãy gửi yêu cầu
    lần nữa», the ledger keeps the rival's row as the credit, and the loser leaves no audit event."""
    import hmac
    import threading
    import time
    from uuid import uuid4

    import psycopg

    from app.session_keys import key as proof_key

    owner = account(lab, "Agency")
    base, tenant = "/api/tenants/" + owner["tenant"], owner["tenant"]
    path = base + PATH
    body = {"kind": "grant", "amount_minor": 50000, "request_key": key("twice")}
    digest = uuid4().hex + uuid4().hex
    held = []

    def rival_writes_first():
        """The row of a rival request that reached the database before the API's insert and has not committed: its key
        holds the unique index until it commits. The row is written by the migration owner, outside the function, the
        way no client writes — the one arrival the function's own read cannot see."""
        monitor = psycopg.connect(os.environ["AMC_MIGRATION_DSN"])
        held.append(monitor)
        assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
        monitor.execute("SELECT set_config('amc.tenant_id', %s, true)", (tenant,))
        monitor.execute("SELECT set_config('amc.user_id', %s, true)", (owner["id"],))
        tx = monitor.execute("SELECT txid_current()").fetchone()[0]
        proof = hmac.new(proof_key("AMC_DB_PROOF_KEY"), f"{owner['id']}:{tx}".encode(), "sha256").hexdigest()
        monitor.execute("SELECT set_config('amc.identity_proof', %s, true)", (proof,))
        monitor.execute(RIVAL_CREDIT, (str(uuid4()), tenant, body["request_key"], digest, owner["id"]))  # a raw psycopg connection takes %s

        def settles():
            time.sleep(0.5)
            monitor.commit()
            monitor.close()

        threading.Thread(target=settles, daemon=True).start()

    before_the_write(monkeypatch, CREDIT_WRITE, rival_writes_first)
    refused(lab.post(path + "/credits", headers=owner["headers"], json=body), 409, "lần nữa")
    # The loser recorded nothing: the ledger holds the rival's row alone, with no audit event, and the API says so too.
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
        assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
        rows = monitor.execute("SELECT id, note, request_digest FROM billing_credits WHERE tenant_id=%s", (tenant,)).fetchall()
    assert len(rows) == 1, rows
    assert (rows[0][1], rows[0][2]) == ("Written outside the API", digest), rows
    assert audit_of(rows[0][0]) == []
    view = lab.get(path + "/credits", headers=owner["headers"]).json()
    assert (view["balance_minor"], [entry["id"] for entry in view["entries"]]) == (50000, [rows[0][0]]), view
    # The positive side: without a rival the same route writes a credit of its own and leaves its event.
    done = create(lab, path + "/credits", owner, body | {"request_key": key("alone")})
    assert audit_of(done["id"]) == [("billing.credit_recorded", owner["id"])]


def test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_credit(lab, monkeypatch):
    """One writing request meets a database failure of another kind where the API sends its write: the request fails
    (500), the ledger stays exactly as before, and the client gets no 409. Sent again without the failure, the same
    request is done."""
    import psycopg


    class ConnectionLost(psycopg.OperationalError):
        """A database failure of another kind, one the API does not know and must not dress up as a refusal."""
        sqlstate = "08006"

    owner = account(lab, "Owner")
    path = "/api/tenants/" + owner["tenant"] + PATH
    assert lab.post(path + "/subscription", headers=owner["headers"], json={"plan_code": "sandbox-starter"}).status_code == 201
    body = {"kind": "grant", "amount_minor": 50000, "request_key": key("lost")}

    def seen():
        """Everything a lost request could have changed: the ledger of the tenant."""
        return lab.get(path + "/credits", headers=owner["headers"]).json()

    before = seen()

    def lose():
        raise ConnectionLost("the write the API is about to send")

    before_the_write(monkeypatch, CREDIT_WRITE, lose)
    # The failed request keeps no connection: the server closes it after the failure, and a later request sent on a closed
    # connection would fail for that reason alone.
    failed = lab.post(path + "/credits", headers={**owner["headers"], "Connection": "close"}, json=body)
    assert failed.status_code == 500, (failed.status_code, failed.text)
    assert seen() == before
    # Sent again without the failure, the same request is done: the failure above was the database's, not the request's.
    done = lab.post(path + "/credits", headers=owner["headers"], json=body)
    assert done.status_code == 201, done.text
    assert audit_of(done.json()["id"]) == [("billing.credit_recorded", owner["id"])]

