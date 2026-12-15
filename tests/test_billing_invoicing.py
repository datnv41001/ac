"""Billing invoicing (part one of AD-59): the assumed prices of the sandbox plans, one draft invoice per period with one line
at the price of the period, tax rates as tenant data, issuing with the tax in force and the totals by hand, voiding with a
reason, the request key of a rate, isolation between tenants and client contacts, the audit trail and the guards. On
PostgreSQL the tests run against the lab database of the migration publisher (AMC_TEST_PG=1). A period lasts days, so the
tests set the clock the module reads; the rate in force is chosen by dates far from the clock of either arm."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import os
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account
from agency_fixtures import invite_member
from agency_fixtures import postgres_api
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app import billing
from app import billing_invoicing as invoicing
from app.access import set_context
from app.billing_invoicing import tax_half_up
from app.billing_models import PLANS
from app.database import get_db
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor

PATH = "/billing"
START = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)
PAST, MID = "2020-01-01T00:00:00Z", "2021-06-01T00:00:00Z"
RAW_RATE = """INSERT INTO billing_tax_rates (id, tenant_id, name, rate_per_mille, effective_from, request_key, request_digest, created_at, created_by)
          VALUES (:id, :tenant, 'Written outside the API', 5, '2020-01-01', :key, :digest, CURRENT_TIMESTAMP, :actor)"""
RAW_LINE = """INSERT INTO billing_invoice_lines (id, tenant_id, invoice_id, kind, label, quantity, unit_amount_minor, amount_minor, period_start, period_end, created_at)
          VALUES (:id, :tenant, :invoice, 'period_price', 'Written outside the API', 1, 199000, 199000, '2026-01-05', '2026-02-04', CURRENT_TIMESTAMP)"""
RAW_INVOICE = """INSERT INTO billing_invoices (id, tenant_id, period_id, number, status, version, subtotal_minor, created_at)
              VALUES (:id, :tenant, :period, 9, :status, 1, 199000, CURRENT_TIMESTAMP)"""
FORGED_ISSUE = """UPDATE billing_invoices SET status = 'open', version = version + 1, issued_at = CURRENT_TIMESTAMP, issued_by = :actor,
                tax_name = 'VAT forged', tax_rate_per_mille = 7, tax_minor = 13930, total_minor = 212930 WHERE id = :inv"""
OTHER_ISSUER = """UPDATE billing_invoices SET status = 'open', version = version + 1, issued_at = CURRENT_TIMESTAMP, issued_by = :other,
                tax_name = 'VAT sandbox', tax_rate_per_mille = 100, tax_minor = 19900, total_minor = 218900 WHERE id = :inv"""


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


RATE_WRITE, ISSUE_WRITE, VOID_WRITE = ("SELECT amc_acl.billing_tax_rate_add(", "SELECT amc_acl.invoice_issue(", "SELECT amc_acl.invoice_void(")


@pytest.fixture
def lab():
    """The PostgreSQL arm alone. A race is decided by the database function and a failure of another kind surfaces from it, so
    a test that takes this fixture has no SQLite variant: it is skipped there like the PostgreSQL variant of `api`."""
    if os.environ.get("AMC_TEST_PG") != "1":
        pytest.skip("Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests")
    with postgres_api() as real:
        yield real


def before_the_write(monkeypatch, call, what):
    """The next time the API is about to send `call` to the database, `what` happens first: the write of a rival that reached
    the database between the API's read and the API's write, or a failure of another kind. Hooked where the driver sends the
    statement: the tax-rate route reads its function through `Session.scalar`, which does not pass through `Session.execute`."""
    original, done = psycopg.Cursor.execute, []

    def execute(self, query, *args, **kwargs):
        if not done and str(query).lstrip().startswith(call):
            done.append(True)
            what()
        return original(self, query, *args, **kwargs)

    monkeypatch.setattr(psycopg.Cursor, "execute", execute)


def write_first(bind, who, tenant, call, names):
    """The write of a rival the way the API sends it: the same database function, in a transaction of its own that commits
    before the API's write is sent."""
    with Session(bind) as rival:
        set_context(rival, actor=who["id"], tenant=tenant)
        sign_actor(rival, who["id"])
        rival.execute(text(call + ", ".join(f":{name}" for name in names) + ")"), names)
        rival.commit()


class ConnectionLost(psycopg.OperationalError):
    """A database failure of another kind, one the API does not know and must not dress up as a refusal."""
    sqlstate = "08006"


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


def rate_of(api, base, actor, name="VAT sandbox", per_mille=100, when=PAST, label="rate"):
    """One tax rate of the tenant, entered once; the body is returned with it, so a test can send the same request again."""
    body = {"name": name, "rate_per_mille": per_mille, "effective_from": when, "request_key": key(label)}
    response = api.post(base + PATH + "/tax-rates", headers=actor["headers"], json=body)
    assert response.status_code == 201, response.text
    return response.json(), body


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


def test_the_tax_and_the_totals_are_integer_arithmetic_that_rounds_half_up():
    """Pure functions: the tax of a subtotal at a per mille rate is half up, in integers; no float ever touches money, so a
    half remainder rounds away from zero instead of being cut off."""
    assert tax_half_up(199000, 100) == 19900
    assert tax_half_up(199000, 0) == 0
    assert tax_half_up(799000, 1000) == 799000
    assert tax_half_up(2990000, 1000) == 2990000
    # A remainder of exactly one half rounds up: cutting it off would give 184 and 12346 below.
    assert tax_half_up(1500, 123) == 185
    assert tax_half_up(123456, 100) == 12346
    # A whole remainder stays whole, and a smaller remainder rounds down.
    assert tax_half_up(1500, 122) == 183
    assert tax_half_up(123456, 99) == 12222
    assert isinstance(tax_half_up(199000, 100), int)


def test_each_period_gets_exactly_one_draft_invoice_with_one_line_at_the_assumed_price(api, clock):
    """Every period of the subscription holds one draft invoice, numbered from 1, with one line at the assumed price of the
    plan the period runs on; reading the list again opens nothing new, and a reader opens the drafts as well."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    viewer = staff(api, base, owner, "Viewer", "viewer")
    started = api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-starter"})
    assert started.status_code == 201, started.text
    # The catalogue the database holds carries the assumed prices of the migration, and the page reads them through the catalogue
    # route (run 117): every price is named assumed, whatever the amount.
    assert [(plan["code"], plan["period_days"], plan["grants_per_period"], plan["price_minor"], plan["price_kind"])
            for plan in api.get(path + "/plans", headers=owner["headers"]).json()] == [
        (code, days, grants, price, "assumed") for code, (_, days, grants, price) in sorted(PLANS.items(), key=lambda item: item[1][2])]
    first = drafts(api, base, owner)
    assert [(invoice["number"], invoice["status"], invoice["version"], invoice["subtotal_minor"]) for invoice in first] == [(1, "draft", 1, 199000)]
    assert first[0]["tax_name"] is None and first[0]["tax_minor"] is None and first[0]["total_minor"] is None
    assert [(line["kind"], line["quantity"], line["unit_amount_minor"], line["amount_minor"]) for line in first[0]["lines"]] == [
        ("period_price", 1, 199000, 199000)]
    assert isinstance(first[0]["subtotal_minor"], int) and isinstance(first[0]["lines"][0]["amount_minor"], int)
    # The next period runs on the plan that waited, so its draft is priced on that one; the numbers increase per tenant.
    changed = api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": 1})
    assert changed.status_code == 200, changed.text
    created = api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work"), "work": "A campaign run"})
    assert created.status_code == 201, created.text
    clock.forward(31)
    closed = api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work-two"), "work": "Another campaign run"})
    assert closed.status_code == 201, closed.text
    # A reader of the list opens the drafts too: the read happens in the tenant of the reader, nothing else is written.
    held = drafts(api, base, viewer)
    assert [(invoice["number"], invoice["status"], invoice["subtotal_minor"]) for invoice in held] == [(2, "draft", 799000), (1, "draft", 199000)]
    assert [(line["unit_amount_minor"], line["amount_minor"], line["period_start"], line["period_end"]) for line in held[0]["lines"]] == [
        (799000, 799000, closed.json()["periods"][1]["starts_at"], closed.json()["periods"][1]["ends_at"])]
    # The same list read again opens nothing new: the ids and the count stay.
    again = drafts(api, base, owner)
    assert [invoice["id"] for invoice in again] == [invoice["id"] for invoice in held]
    seen = api.get(base + PATH + f"/invoices/{held[1]['id']}", headers=viewer["headers"])
    assert seen.status_code == 200 and seen.json() == held[1]
    missing = api.get(base + PATH + f"/invoices/{uuid4()}", headers=viewer["headers"])
    assert missing.status_code == 404, missing.text


def test_issuing_records_the_tax_in_force_and_the_totals_by_hand(api, clock):
    """Issuing moves a draft to open, records the name and the per mille of the rate in force at that moment and the three
    totals by hand; the numbers increase per tenant; a draft that is gone and a version that is stale are refused and
    nothing is written."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    viewer = staff(api, base, owner, "Viewer", "viewer")
    rate, _body = rate_of(api, base, owner, per_mille=100)
    started = api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-starter"}).json()
    (first,) = drafts(api, base, owner)
    issued = api.post(base + PATH + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1})
    assert issued.status_code == 200, issued.text
    issued = issued.json()
    assert (issued["status"], issued["version"], issued["issued_by"]) == ("open", 2, owner["id"])
    assert (issued["tax_name"], issued["tax_rate_per_mille"], issued["tax_minor"], issued["total_minor"]) == (
        "VAT sandbox", 100, 19900, 218900)
    assert all(isinstance(issued[name], int) for name in ("subtotal_minor", "tax_rate_per_mille", "tax_minor", "total_minor"))
    assert issued["lines"] == first["lines"] and issued["voided_at"] is None and issued["void_reason"] is None
    # The same draft is never issued twice, and a stale version writes nothing.
    refused(api.post(base + PATH + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1}), 409, "nháp")
    refused(api.post(base + PATH + f"/invoices/{first['id']}/void", headers=owner["headers"], json={"expected_version": 7, "reason": "Sai kỳ"}), 409, "thay đổi")
    assert api.get(base + PATH + f"/invoices/{first['id']}", headers=viewer["headers"]).json() == issued
    # The next period gets its own invoice, priced on the plan that waited, at the next number.
    changed = api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": started["version"]})
    assert changed.status_code == 200, changed.text
    assert api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work"), "work": "A campaign run"}).status_code == 201
    clock.forward(31)
    assert api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work-two"), "work": "Another run"}).status_code == 201
    held = drafts(api, base, owner)
    assert [invoice["number"] for invoice in held] == [2, 1]
    second = api.post(base + PATH + f"/invoices/{held[0]['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).json()
    assert (second["number"], second["status"], second["tax_name"], second["tax_minor"], second["total_minor"]) == (
        2, "open", "VAT sandbox", 79900, 878900)
    assert audit_of(rate["id"]) == [("billing.tax_rate_added", owner["id"])]
    assert audit_of(first["id"]) == [("billing.invoice_issued", owner["id"])]
    assert audit_of(held[0]["id"]) == [("billing.invoice_issued", owner["id"])]


def test_a_tax_rate_added_after_issuing_does_not_alter_an_issued_invoice(api, clock):
    """The snapshot of the tax is taken when the invoice is issued: a rate entered afterwards leaves the issued invoice
    alone and is in force only for the invoices issued from then on."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    first_rate, _body = rate_of(api, base, owner, per_mille=100)
    started = api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-starter"}).json()
    (first,) = drafts(api, base, owner)
    issued = api.post(path + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).json()
    assert (issued["tax_name"], issued["tax_rate_per_mille"], issued["tax_minor"], issued["total_minor"]) == ("VAT sandbox", 100, 19900, 218900)
    # A second rate, entered after the issuing, becomes the rate in force for the next invoice only.
    later, _later_body = rate_of(api, base, owner, name="VAT reduced", per_mille=50, when=MID, label="reduced")
    assert api.get(path + f"/invoices/{first['id']}", headers=owner["headers"]).json() == issued
    assert [rate["id"] for rate in api.get(path + "/tax-rates", headers=owner["headers"]).json()] == [later["id"], first_rate["id"]]
    # The next period gets its invoice on the plan that waited, issued under the rate in force from then on.
    assert api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": started["version"]}).status_code == 200
    assert api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work"), "work": "A campaign run"}).status_code == 201
    clock.forward(31)
    assert api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work-two"), "work": "Another run"}).status_code == 201
    (second,) = [invoice for invoice in drafts(api, base, owner) if invoice["id"] != first["id"]]
    issued_later = api.post(path + f"/invoices/{second['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).json()
    assert (issued_later["tax_name"], issued_later["tax_rate_per_mille"], issued_later["tax_minor"], issued_later["total_minor"]) == (
        "VAT reduced", 50, 39950, 838950)


def test_void_names_a_reason_and_only_an_open_invoice_is_voided(api, clock):
    """Voiding is decided once, on an open invoice, with a reason that is recorded; a draft is refused, a void invoice stays
    void, a blank reason is no reason and a stale version writes nothing."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    url = base + PATH + "/subscription"
    rate_of(api, base, owner, per_mille=100)
    api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-starter"})
    (first,) = drafts(api, base, owner)
    path = base + PATH + f"/invoices/{first['id']}"
    refused(api.post(path + "/void", headers=owner["headers"], json={"expected_version": 1, "reason": "Sai kỳ"}), 409, "phát hành")
    assert api.post(path + "/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    assert api.post(path + "/void", headers=owner["headers"], json={"expected_version": 1, "reason": "   "}).status_code == 422
    assert api.post(path + "/void", headers=owner["headers"], json={"expected_version": 1, "reason": "x" * 201}).status_code == 422
    refused(api.post(path + "/void", headers=owner["headers"], json={"expected_version": 5, "reason": "Sai kỳ"}), 409, "thay đổi")
    voided = api.post(path + "/void", headers=owner["headers"], json={"expected_version": 2, "reason": "Sai kỳ hóa đơn"})
    assert voided.status_code == 200, voided.text
    voided = voided.json()
    assert (voided["status"], voided["version"], voided["void_reason"]) == ("void", 3, "Sai kỳ hóa đơn")
    assert voided["voided_at"] is not None and voided["issued_at"] is not None
    assert (voided["tax_name"], voided["tax_minor"], voided["total_minor"]) == ("VAT sandbox", 19900, 218900)
    refused(api.post(path + "/issue", headers=owner["headers"], json={"expected_version": 3}), 409, "nháp")
    refused(api.post(path + "/void", headers=owner["headers"], json={"expected_version": 3, "reason": "Lần nữa"}), 409, "vô hiệu")
    assert api.get(path, headers=owner["headers"]).json() == voided
    assert audit_of(first["id"]) == sorted([("billing.invoice_issued", owner["id"]), ("billing.invoice_voided", owner["id"])])


def test_the_tax_rate_request_key_replays_without_a_second_write(api, clock):
    """A rate entered again with the same key and the same content is the same rate and writes nothing; the same key with
    other content is a conflict; a rate that is not named, outside 0..1000 per mille or from an unparsable moment is not a
    request; only an administrator or the owner enters a rate, every reader reads them."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH + "/tax-rates"
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    body = {"name": "VAT sandbox", "rate_per_mille": 100, "effective_from": PAST, "request_key": key("rate")}
    created = api.post(path, headers=owner["headers"], json=body)
    assert created.status_code == 201, created.text
    created = created.json()
    assert (created["name"], created["rate_per_mille"], created["created_by"]) == ("VAT sandbox", 100, owner["id"])
    replay = api.post(path, headers=owner["headers"], json=body)
    assert replay.status_code == 200, replay.text
    assert replay.json() == created
    assert audit_of(created["id"]) == [("billing.tax_rate_added", owner["id"])]
    refused(api.post(path, headers=owner["headers"], json=body | {"rate_per_mille": 50}), 409, "nội dung khác")
    assert audit_of(created["id"]) == [("billing.tax_rate_added", owner["id"])]
    # A different key at the same moment is one rate in force too many.
    other = api.post(path, headers=owner["headers"], json=body | {"request_key": key("other"), "name": "Other"})
    refused(other, 409, "hiệu lực")
    # Staff below the role enter nothing; the reader reads the rates, newest first.
    assert api.post(path, headers=viewer["headers"], json=body | {"request_key": key("viewer")}).status_code == 404
    assert api.post(path, headers=editor["headers"], json=body | {"request_key": key("editor")}).status_code == 404
    assert api.post(path, headers=owner["headers"], json=body | {"request_key": key("future"), "rate_per_mille": 0,
                                                                "effective_from": "2030-01-01T00:00:00Z"}).status_code == 201
    rates = api.get(path, headers=viewer["headers"]).json()
    assert [rate["effective_from"] for rate in rates] == sorted((rate["effective_from"] for rate in rates), reverse=True)
    # A rate that is not named, outside the range, or from an unparsable moment, is not a request.
    for change in ({"name": ""}, {"name": "  "}, {"rate_per_mille": 1001}, {"rate_per_mille": -1},
                   {"effective_from": "không phải ngày"}, {"request_key": "short"}, {"extra": True}):
        assert api.post(path, headers=owner["headers"], json=body | {"request_key": key("invalid")} | change).status_code == 422, change
    # A moment without its zone is refused and writes nothing; a moment in +07:00 is stored as the same UTC instant.
    before = api.get(path, headers=viewer["headers"]).json()
    assert api.post(path, headers=owner["headers"], json=body | {"request_key": key("naive"),
                                                                 "effective_from": "2020-03-01T00:00:00"}).status_code == 422
    assert api.get(path, headers=viewer["headers"]).json() == before
    assert audit_of(created["id"]) == [("billing.tax_rate_added", owner["id"])]
    zoned = api.post(path, headers=owner["headers"], json={"name": "VAT khác", "rate_per_mille": 10,
                                                           "effective_from": "2020-02-01T07:00:00+07:00", "request_key": key("zoned")})
    assert zoned.status_code == 201, zoned.text
    assert zoned.json()["effective_from"] == "2020-02-01T00:00:00+00:00"


def test_only_staff_of_this_tenant_read_or_write_the_invoices(api, clock, agency):
    """The invoices and the rates of a tenant are read by its staff and written only by its administrators: a client
    contact and a user of another tenant are refused as for an id that exists nowhere, at the API and in raw SQL, and no raw
    statement of the runtime role writes a rate, a line, or moves an issued invoice off its machine."""
    owner, base, ((alice, _), (bob, _)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH
    path, url = base + PATH, base + PATH + "/subscription"
    rate_of(api, base, owner)
    assert api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-starter"}).status_code == 201
    (first,) = drafts(api, base, owner)
    invoice_path = path + f"/invoices/{first['id']}"
    issue, void = {"expected_version": 1}, {"expected_version": 2, "reason": "Sai kỳ"}
    # Another tenant: every read and write here is refused twice, as for an id that exists nowhere.
    for _ in range(2):
        for response in (api.get(path + "/invoices", headers=stranger["headers"]), api.get(path + "/tax-rates", headers=stranger["headers"]),
                         api.get(invoice_path, headers=stranger["headers"]), api.post(invoice_path + "/issue", headers=stranger["headers"], json=issue),
                         api.post(invoice_path + "/void", headers=stranger["headers"], json=void), api.get(other + "/invoices", headers=stranger["headers"])):
            assert response.status_code == 404, response.text
    # The stranger reads their own tenant: no rates and no subscription of their own, so no invoices either.
    assert api.get(other + "/tax-rates", headers=stranger["headers"]).json() == []
    # A client contact of this tenant, of either client: no read of the invoices, the rates, and no write.
    for contact in (alice, bob):
        for response in (api.get(path + "/invoices", headers=contact["headers"]), api.get(path + "/tax-rates", headers=contact["headers"]),
                         api.get(invoice_path, headers=contact["headers"]), api.post(invoice_path + "/issue", headers=contact["headers"], json=issue),
                         api.post(path + "/tax-rates", headers=contact["headers"], json={"name": "VAT", "rate_per_mille": 10,
                                                                                         "effective_from": PAST, "request_key": key("contact")})):
            assert response.status_code == 404, response.text
    # Staff below the role: a reader writes nothing, an editor decides nothing; the reader reads everything.
    assert api.post(invoice_path + "/issue", headers=viewer["headers"], json=issue).status_code == 404
    assert api.post(invoice_path + "/void", headers=viewer["headers"], json=void).status_code == 404
    assert api.post(path + "/tax-rates", headers=viewer["headers"], json={"name": "VAT", "rate_per_mille": 10,
                                                                          "effective_from": PAST, "request_key": key("viewer")}).status_code == 404
    for response in (api.post(invoice_path + "/issue", headers=editor["headers"], json=issue),
                     api.post(invoice_path + "/void", headers=editor["headers"], json=void),
                     api.post(path + "/tax-rates", headers=editor["headers"], json={"name": "VAT", "rate_per_mille": 10,
                                                                                    "effective_from": PAST, "request_key": key("editor")})):
        assert response.status_code == 404, response.text
    assert len(api.get(path + "/tax-rates", headers=viewer["headers"]).json()) == 1
    assert len(drafts(api, base, viewer)) == 1
    # The law holds outside the API too: an issuing by raw SQL must record the tax in force at its own moment, and, where
    # the session has a user, must be written by that user. A refused statement leaves the draft a draft, at version 1.
    names = {"t": owner["tenant"], "tenant": owner["tenant"], "inv": first["id"], "invoice": first["id"], "period": first["period_id"],
             "id": str(uuid4()), "key": uuid4().hex, "digest": uuid4().hex + uuid4().hex, "actor": owner["id"], "other": viewer["id"]}
    if bind_of().dialect.name == "sqlite":
        # SQLite has no actor in its session, so only the law of the tax in force is mirrored in its guard.
        with Session(bind_of()) as db:
            with pytest.raises(DBAPIError, match="nothing else moves"):
                db.execute(text(FORGED_ISSUE), names)
            db.rollback()
    else:
        bind = bind_of()
        assert raw_sqlstate(bind, owner, owner["tenant"], FORGED_ISSUE, names) == "42501"
        assert raw_sqlstate(bind, owner, owner["tenant"], OTHER_ISSUER, names) == "42501"
    held = api.get(invoice_path, headers=viewer["headers"]).json()
    assert (held["status"], held["version"]) == ("draft", 1)
    # The control: the administrator issues, and the reader sees the result.
    assert api.post(invoice_path + "/issue", headers=owner["headers"], json=issue).status_code == 200
    assert api.get(invoice_path, headers=viewer["headers"]).json()["status"] == "open"
    if bind_of().dialect.name == "sqlite":
        # SQLite has no row policies and no actor: its triggers keep the rules that need neither. Rates and lines are
        # append-only, an invoice starts as a draft of a period of its own tenant, and nothing moves off its machine.
        with Session(bind_of()) as db:
            for statement, given, message in (("UPDATE billing_tax_rates SET name = 'Changed' WHERE tenant_id=:t", names, "append-only"),
                                              ("DELETE FROM billing_tax_rates WHERE tenant_id=:t", names, "append-only"),
                                              ("UPDATE billing_invoice_lines SET amount_minor = 1 WHERE tenant_id=:t", names, "append-only"),
                                              ("DELETE FROM billing_invoice_lines WHERE tenant_id=:t", names, "append-only"),
                                              (RAW_INVOICE, names | {"status": "open"}, "draft"),
                                              (RAW_INVOICE, names | {"status": "draft", "period": "nowhere"}, "period of its own tenant"),
                                                  (RAW_LINE, names | {"amount_minor": 1, "unit_amount_minor": 1}, "subtotal"),
                                                  (RAW_LINE, names, "draft"),
                                                  ("UPDATE billing_invoices SET tax_minor = 0 WHERE id=:inv", names, "nothing else moves"),
                                                  ("UPDATE billing_invoices SET status = 'void', version = version + 1, voided_at = CURRENT_TIMESTAMP,"
                                                   " void_reason = '  ' WHERE id=:inv", names, "nothing else moves"),
                                                  ("UPDATE billing_invoices SET number = 99 WHERE id=:inv", names, "nothing else moves")):
                with pytest.raises(DBAPIError, match=message):
                    db.execute(text(statement), given)
                db.rollback()
            assert db.execute(text("SELECT count(*) FROM billing_tax_rates WHERE tenant_id=:t"), names).scalar() == 1
            assert db.execute(text("SELECT count(*) FROM billing_invoice_lines WHERE tenant_id=:t"), names).scalar() == 1
        # The issued invoice of the control stays exactly as the API left it.
        after = api.get(invoice_path, headers=viewer["headers"]).json()
        assert (after["status"], after["tax_minor"], after["total_minor"], after["number"]) == ("open", 19900, 218900, 1)
    else:
        # Row policies exist on PostgreSQL only: the runtime role holds no write on the rates and the lines at all, the
        # machine of an invoice is kept by its trigger behind the update the role holds, and a user of another tenant
        # matches no row and says nothing about it.
        bind = bind_of()
        assert raw_sqlstate(bind, editor, owner["tenant"], RAW_RATE, names) == "42501"
        assert raw_sqlstate(bind, editor, owner["tenant"], RAW_LINE, names) == "42501"
        assert raw_sqlstate(bind, editor, owner["tenant"], RAW_INVOICE, names | {"status": "draft"}) == "42501"
        assert raw_sqlstate(bind, owner, owner["tenant"], "UPDATE billing_tax_rates SET rate_per_mille = 5 WHERE tenant_id=:t", names) == "42501"
        assert raw_sqlstate(bind, owner, owner["tenant"], "UPDATE billing_invoice_lines SET amount_minor = 1 WHERE tenant_id=:t", names) == "42501"
        # Not a move (the version does not step): the first check of the trigger refuses it, before the state machine speaks.
        assert raw_sqlstate(bind, owner, owner["tenant"], "UPDATE billing_invoices SET tax_minor = 0 WHERE id=:inv", names) == "55000"
        assert raw_sqlstate(bind, owner, owner["tenant"], "DELETE FROM billing_tax_rates WHERE tenant_id=:t", names) == "42501"
        for who, tenant in ((stranger, stranger["tenant"]), (alice, owner["tenant"])):
            with Session(bind) as db:
                set_context(db, actor=who["id"], tenant=tenant)
                sign_actor(db, who["id"])
                assert db.execute(text("SELECT count(*) FROM billing_tax_rates WHERE tenant_id=:t"), names).scalar() == 0
                assert db.execute(text("SELECT count(*) FROM billing_invoices WHERE tenant_id=:t"), names).scalar() == 0
                assert db.execute(text("SELECT count(*) FROM billing_invoice_lines WHERE tenant_id=:t"), names).scalar() == 0
                assert db.execute(text("UPDATE billing_invoices SET tax_minor = 0 WHERE tenant_id=:t"), names).rowcount == 0
                assert db.execute(text("SELECT count(*) FROM billing_tax_rates")).scalar() == 0
                db.rollback()
        after = api.get(invoice_path, headers=viewer["headers"]).json()
        assert (after["status"], after["tax_minor"], after["total_minor"], after["number"]) == ("open", 19900, 218900, 1)


def test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none(api, clock):
    """Each write by a staff member leaves one audit event that names the subject and the actor; opening a draft is not a
    decision of anyone and leaves none; a request sent again, and a refused request, leave none."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    api.post(url, headers=owner["headers"], json={"plan_code": "sandbox-starter"})
    rate, rate_body = rate_of(api, base, owner, per_mille=100)
    assert audit_of(rate["id"]) == [("billing.tax_rate_added", owner["id"])]
    assert api.post(path + "/tax-rates", headers=owner["headers"], json=rate_body).status_code == 200
    assert audit_of(rate["id"]) == [("billing.tax_rate_added", owner["id"])]
    (first,) = drafts(api, base, owner)
    assert audit_of(first["id"]) == []
    assert audit_of(rate["id"]) == [("billing.tax_rate_added", owner["id"])]
    issued = api.post(path + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1})
    assert issued.status_code == 200 and issued.json()["status"] == "open"
    assert audit_of(first["id"]) == [("billing.invoice_issued", owner["id"])]
    refused(api.post(path + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1}), 409, "nháp")
    assert api.post(path + f"/invoices/{first['id']}/void", headers=owner["headers"], json={"expected_version": 2, "reason": "   "}).status_code == 422
    assert audit_of(first["id"]) == [("billing.invoice_issued", owner["id"])]
    voided = api.post(path + f"/invoices/{first['id']}/void", headers=owner["headers"], json={"expected_version": 2, "reason": "Sai kỳ"})
    assert voided.status_code == 200 and voided.json()["status"] == "void"
    assert audit_of(first["id"]) == sorted([("billing.invoice_issued", owner["id"]), ("billing.invoice_voided", owner["id"])])
    # Reading the list again opens nothing and audits nothing.
    drafts(api, base, owner)
    assert audit_of(first["id"]) == sorted([("billing.invoice_issued", owner["id"]), ("billing.invoice_voided", owner["id"])])
    assert audit_of(rate["id"]) == [("billing.tax_rate_added", owner["id"])]


def test_a_write_that_lost_the_race_is_refused_and_the_loser_records_nothing(lab, clock, monkeypatch):
    """Between the API's read of an invoice and its write, a rival's write reaches the database first. The database function
    refuses the API's write (SQLSTATE 55000), the API answers 409 instead of failing, the invoice keeps what the rival wrote,
    and the loser leaves no audit event. Without a rival the same writes are done and leave their events."""
    owner = account(lab, "Owner")
    base, tenant = "/api/tenants/" + owner["tenant"], owner["tenant"]
    path = base + PATH
    rival = staff(lab, base, owner, "Rival", "admin")
    assert lab.post(path + "/subscription", headers=owner["headers"], json={"plan_code": "sandbox-starter"}).status_code == 201
    (first,) = drafts(lab, base, owner)
    assert (first["number"], first["status"], first["version"]) == (1, "draft", 1)

    def rival_issues():
        write_first(bind_of(), rival, tenant, ISSUE_WRITE, {"tenant": tenant, "invoice": first["id"], "version": 1, "actor": rival["id"]})

    before_the_write(monkeypatch, ISSUE_WRITE, rival_issues)
    refused(lab.post(path + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1}), 409, "cơ sở dữ liệu")
    held = lab.get(path + f"/invoices/{first['id']}", headers=owner["headers"]).json()
    assert (held["status"], held["version"], held["issued_by"]) == ("open", 2, rival["id"])
    assert audit_of(first["id"]) == []

    def rival_voids():
        write_first(bind_of(), rival, tenant, VOID_WRITE, {"tenant": tenant, "invoice": first["id"], "version": 2, "reason": "The rival voided first", "actor": rival["id"]})

    before_the_write(monkeypatch, VOID_WRITE, rival_voids)
    refused(lab.post(path + f"/invoices/{first['id']}/void", headers=owner["headers"], json={"expected_version": 2, "reason": "The owner voids second"}), 409, "cơ sở dữ liệu")
    held = lab.get(path + f"/invoices/{first['id']}", headers=owner["headers"]).json()
    assert (held["status"], held["version"], held["void_reason"]) == ("void", 3, "The rival voided first")
    assert audit_of(first["id"]) == []
    # The positive side of the control: without a rival the next period's invoice is issued by the owner and leaves its event.
    editor = staff(lab, base, owner, "Editor", "editor")
    clock.forward(31)
    granted = lab.post(path + "/grants", headers=editor["headers"], json={"request_key": key("grant"), "work": "One unit of work"})
    assert granted.status_code == 201, granted.text
    (second,) = [invoice for invoice in drafts(lab, base, owner) if invoice["number"] == 2]
    done = lab.post(path + f"/invoices/{second['id']}/issue", headers=owner["headers"], json={"expected_version": 1})
    assert done.status_code == 200 and done.json()["status"] == "open", done.text
    assert audit_of(second["id"]) == [("billing.invoice_issued", owner["id"])]


def losing_the_connection(lab, clock, monkeypatch, step):
    """One writing request meets a database failure of another kind where the API sends its write: the request fails (500), and
    the invoices, the rates and the audit trail are exactly as before. Sent again without the failure, the same request is done."""
    owner = account(lab, "Owner")
    base, path = "/api/tenants/" + owner["tenant"], "/api/tenants/" + owner["tenant"] + PATH
    assert lab.post(path + "/subscription", headers=owner["headers"], json={"plan_code": "sandbox-starter"}).status_code == 201
    (first,) = drafts(lab, base, owner)
    if step == "void":
        assert lab.post(path + f"/invoices/{first['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    def seen():
        """Everything a lost request could have changed: the invoices, the rates, the audit trail of the first invoice."""
        return drafts(lab, base, owner), lab.get(path + "/tax-rates", headers=owner["headers"]).json(), audit_of(first["id"])

    before = seen()
    call, url, body = {
        "rate": (RATE_WRITE, path + "/tax-rates", {"name": "VAT sandbox", "rate_per_mille": 100, "effective_from": PAST, "request_key": key("lost")}),
        "issue": (ISSUE_WRITE, path + f"/invoices/{first['id']}/issue", {"expected_version": 1}),
        "void": (VOID_WRITE, path + f"/invoices/{first['id']}/void", {"expected_version": 2, "reason": "Never written"}),
    }[step]

    def lose():
        raise ConnectionLost("the write the API is about to send")

    before_the_write(monkeypatch, call, lose)
    # The failed request keeps no connection: the server closes it after the failure, and a later request sent on a closed
    # connection would fail for that reason alone.
    failed = lab.post(url, headers={**owner["headers"], "Connection": "close"}, json=body)
    assert failed.status_code == 500, (failed.status_code, failed.text)
    assert seen() == before
    # Sent again without the failure, the same request is done: the failure above was the database's, not the request's.
    done = lab.post(url, headers=owner["headers"], json=body)
    assert done.status_code in (200, 201), done.text


def test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_rate(lab, clock, monkeypatch):
    losing_the_connection(lab, clock, monkeypatch, "rate")


def test_a_database_failure_of_another_kind_is_not_a_refusal_on_an_issue(lab, clock, monkeypatch):
    losing_the_connection(lab, clock, monkeypatch, "issue")


def test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_void(lab, clock, monkeypatch):
    losing_the_connection(lab, clock, monkeypatch, "void")
