"""Billing payments (part three of AD-59): the assumed gateway that answers from the request alone, the payments of an open
invoice with their refunds, the dunning schedule of a failed payment and the policy that spaces it, the unpaid freeze and
the void that is refused once the invoice is covered, all by hand on both arms. On PostgreSQL the tests run against the lab
database of the migration publisher (AMC_TEST_PG=1); the moved rules, the race for a request key and a failure of another
kind are the lab's alone, since the database keeps those rules there. A period lasts days, so the tests set the clock the
modules read; part three reads the clock through app.billing_payments too."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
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
from app import billing_payments as payments
from app.access import set_context
from app.billing_payments import digest_of
from app.database import get_db
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor

PATH = "/billing"
START = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)


class Clock:
    """The clock of the modules, set by the test: a period lasts days."""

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
    monkeypatch.setattr(payments, "clock", held)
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


def issued_invoice(api, base, owner):
    """One open invoice of 199000: the starter plan on the clock, no rate in force, the draft issued."""
    create(api, base + PATH + "/subscription", owner, {"plan_code": "sandbox-starter"})
    (invoice,) = drafts(api, base, owner)
    issued = api.post(base + PATH + f"/invoices/{invoice['id']}/issue", headers=owner["headers"], json={"expected_version": 1})
    assert issued.status_code == 200 and issued.json()["total_minor"] == 199000, issued.text
    return issued.json()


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


def audit_details_of(subject, event):
    """The details of one audit event about one subject. On PostgreSQL it is read through the migration owner, as audit_of
    does; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return monitor.execute("SELECT details FROM audit_events WHERE subject_id=%s AND event=%s", (subject, event)).fetchone()[0]
    with Session(bind) as db:
        return db.scalar(select(AuditEvent.details).where(AuditEvent.subject_id == subject, AuditEvent.event == event))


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


def raw_error(bind, who, tenant, statement, names):
    """The SQLSTATE and the message of one raw statement outside the API, run in a transaction of its own."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(statement), names)
            db.rollback()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate, (getattr(getattr(error.orig, "diag", None), "message_primary", "") or "")
    return None, ""


def test_the_assumed_gateway_answers_from_the_request_alone_and_opens_no_connection():
    """The one gateway of the sandbox answers from the request alone: the same request gives the same answer, another key
    another reference, a failure is a refusal word; its module imports nothing that opens a connection."""
    gateway = payments.AssumedGateway()
    charge = {"tenant_id": "t-one", "invoice_id": "i-one", "amount_minor": 199000}
    first = gateway.charge(payments.Charge(request_key="k-one", simulated_outcome="succeeded", **charge))
    again = gateway.charge(payments.Charge(request_key="k-one", simulated_outcome="succeeded", **charge))
    other = gateway.charge(payments.Charge(request_key="k-two", simulated_outcome="succeeded", **charge))
    failed = gateway.charge(payments.Charge(request_key="k-one", simulated_outcome="failed", **charge))
    assert (first.outcome, first.failure, first.reference.startswith("assumed-")) == ("succeeded", "", True)
    assert first == again and first.reference != other.reference
    assert failed == payments.Answer("failed", "", "declined")
    source = Path(payments.__file__).read_text(encoding="utf-8")
    for opener in ("socket", "http", "urllib", "requests"):
        assert f"import {opener}" not in source and f"from {opener}" not in source, opener


def test_a_payment_that_succeeds_pays_the_invoice(api, clock):
    """One payment of the whole total: the row written pending is decided in the same transaction, the invoice is paid with
    its paid_at, the subscription stays active, and the write leaves exactly one audit event."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    written = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                     {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("pay"), "note": "Trả đủ"})
    held = written["payment"]
    assert (held["status"], held["gateway"], held["failure"], held["note"], held["refunds"]) == ("succeeded", "assumed", "", "Trả đủ", [])
    assert held["reference"].startswith("assumed-") and held["decided_at"] == held["created_at"]
    assert (written["invoice_status"], written["due_minor"], written["subscription_status"]) == ("paid", 0, "active")
    read = api.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json()
    assert (read["status"], read["paid_at"] is not None, read["version"]) == ("paid", True, invoice["version"] + 1)
    assert audit_of(held["id"]) == [("billing.payment_recorded", owner["id"])]


def test_two_payments_reach_the_total_and_a_third_is_refused(api, clock):
    """Two payments of 100000 and 99000 cover the invoice of 199000 exactly; a third is refused above what is due and
    writes nothing."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    body = {"simulated_outcome": "succeeded", "note": ""}
    first = create(api, path + f"/invoices/{invoice['id']}/payments", owner, body | {"amount_minor": 100000, "request_key": key("one")})
    assert (first["invoice_status"], first["due_minor"]) == ("open", 99000)
    second = create(api, path + f"/invoices/{invoice['id']}/payments", owner, body | {"amount_minor": 99000, "request_key": key("two")})
    assert (second["invoice_status"], second["due_minor"]) == ("paid", 0)
    refused(api.post(path + f"/invoices/{invoice['id']}/payments", headers=owner["headers"],
                     json=body | {"amount_minor": 1, "request_key": key("three")}), 409, "trả đủ")
    held = api.get(path + "/payments", headers=owner["headers"]).json()
    assert sorted(payment["amount_minor"] for payment in held["payments"]) == [99000, 100000]
    assert audit_of(first["payment"]["id"]) == [("billing.payment_recorded", owner["id"])]
    assert audit_of(second["payment"]["id"]) == [("billing.payment_recorded", owner["id"])]


def test_a_payment_above_what_the_invoice_still_owes_is_refused_and_writes_nothing(api, clock):
    """A payment above what the invoice still owes is refused — above the total of an open invoice, and above what is left
    after a first payment, succeeded or failed alike — and writes nothing: no row, no audit event, no attempt, no move of
    the invoice or of the subscription."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    body = {"simulated_outcome": "succeeded", "note": ""}
    url = path + f"/invoices/{invoice['id']}/payments"
    refused(api.post(url, headers=owner["headers"], json=body | {"amount_minor": 199001, "request_key": key("over")}),
            409, "không vượt")
    first = create(api, url, owner, body | {"amount_minor": 100000, "request_key": key("first")})
    assert (first["invoice_status"], first["due_minor"]) == ("open", 99000)
    refused(api.post(url, headers=owner["headers"], json=body | {"amount_minor": 99001, "request_key": key("over-again")}),
            409, "không vượt")
    refused(api.post(url, headers=owner["headers"],
                     json=body | {"amount_minor": 99001, "simulated_outcome": "failed", "request_key": key("over-failed")}),
            409, "không vượt")
    held = api.get(path + "/payments", headers=owner["headers"]).json()["payments"]
    assert [payment["id"] for payment in held] == [first["payment"]["id"]]
    assert audit_of(invoice["id"]) == [("billing.invoice_issued", owner["id"])]
    read = api.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json()
    assert (read["status"], read["version"]) == ("open", invoice["version"])
    assert api.get(path + "/dunning", headers=owner["headers"]).json()["attempts"] == []
    assert api.get(base + PATH + "/subscription", headers=owner["headers"]).json()["status"] == "active"


def test_a_draft_invoice_is_not_paid_until_it_is_issued(api, clock):
    """A draft invoice is not paid yet: the payment is refused with the refusal of the invoice that is not open and nothing
    is written; issued, the same invoice is paid by the same request."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    create(api, base + PATH + "/subscription", owner, {"plan_code": "sandbox-starter"})
    (draft,) = drafts(api, base, owner)
    assert draft["status"] == "draft"
    body = {"amount_minor": 199000, "simulated_outcome": "succeeded", "note": ""}
    url = path + f"/invoices/{draft['id']}/payments"
    refused(api.post(url, headers=owner["headers"], json=body | {"request_key": key("too-early")}), 409, "đã phát hành")
    assert api.get(path + "/payments", headers=owner["headers"]).json()["payments"] == []
    issued = api.post(path + f"/invoices/{draft['id']}/issue", headers=owner["headers"], json={"expected_version": 1})
    assert issued.status_code == 200, issued.text
    paid = create(api, url, owner, body | {"request_key": key("in-time")})
    assert (paid["invoice_status"], paid["due_minor"]) == ("paid", 0)
    assert [payment["id"] for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"]] == [paid["payment"]["id"]]


def test_the_same_request_key_writes_once_and_other_content_is_a_conflict(api, clock):
    """The same key with the same content is the same payment and the same request for a refund, written once and audited
    once; the same key with other content is a conflict, on payments and on refunds alike."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    pay_body = {"amount_minor": 100000, "simulated_outcome": "succeeded", "request_key": key("pay"), "note": "Đợt một"}
    written = create(api, path + f"/invoices/{invoice['id']}/payments", owner, pay_body)
    again = api.post(path + f"/invoices/{invoice['id']}/payments", headers=owner["headers"], json=pay_body)
    assert again.status_code == 200 and again.json()["payment"] == written["payment"], again.text
    refused(api.post(path + f"/invoices/{invoice['id']}/payments", headers=owner["headers"], json=pay_body | {"amount_minor": 1}),
            409, "nội dung khác")
    assert audit_of(written["payment"]["id"]) == [("billing.payment_recorded", owner["id"])]
    refund_body = {"amount_minor": 10000, "reason": "Trả lại một phần", "request_key": key("refund")}
    asked = create(api, path + f"/payments/{written['payment']['id']}/refunds", owner, refund_body)
    replay = api.post(path + f"/payments/{written['payment']['id']}/refunds", headers=owner["headers"], json=refund_body)
    assert replay.status_code == 200 and replay.json() == asked, replay.text
    refused(api.post(path + f"/payments/{written['payment']['id']}/refunds", headers=owner["headers"],
                     json=refund_body | {"reason": "Lý do khác"}), 409, "nội dung khác")
    assert audit_of(asked["id"]) == [("billing.refund_requested", owner["id"])]
    assert [payment["refunds"] for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"]] == [[asked]]


def test_a_failed_payment_makes_the_subscription_past_due_and_opens_three_attempts(api, clock):
    """A failed payment moves the active subscription to past_due at once and opens the schedule of three tries at +3, +7
    and +14 days, the policy of a tenant without one; work is still granted while past due."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    failed = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                    {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    assert (failed["payment"]["status"], failed["payment"]["reference"], failed["payment"]["failure"]) == ("failed", "", "declined")
    assert (failed["invoice_status"], failed["due_minor"], failed["subscription_status"]) == ("open", 199000, "past_due")
    assert api.get(base + PATH + "/subscription", headers=owner["headers"]).json()["status"] == "past_due"
    granted = create(api, path + "/grants", owner, {"request_key": key("work"), "work": "A campaign run in debt"})
    assert (granted["status"], granted["grant"]["period"]) == ("past_due", 1)
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert dunning["policy"] == {"retry_days": [3, 7, 14], "version": 0}
    assert [(attempt["attempt_no"], attempt["scheduled_for"], attempt["state"], attempt["outcome"]) for attempt in dunning["attempts"]] == [
        (1, (START + 3 * DAY).isoformat(), "scheduled", None),
        (2, (START + 7 * DAY).isoformat(), "scheduled", None),
        (3, (START + 14 * DAY).isoformat(), "scheduled", None)]
    assert all(attempt["invoice_id"] == invoice["id"] and attempt["payment_id"] == failed["payment"]["id"] for attempt in dunning["attempts"])


def test_the_note_of_a_refund_decision_is_kept_with_the_refund(api, clock):
    """The note the person who decides writes is kept with the refund: it comes back with the decision and with the
    payments, it rides the audit event of the decision, a decision without a note keeps an empty one, and the note of a
    decided refund is still the same after a second decision is refused. On SQLite the mirror of the trigger of the table
    refuses a record step that changes the note and takes the step itself."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    paid = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    refund_path = path + f"/payments/{paid['payment']['id']}/refunds"
    with_note = create(api, refund_path, owner, {"amount_minor": 50000, "reason": "Trả lại một phần", "request_key": key("note")})
    blank = create(api, refund_path, owner, {"amount_minor": 20000, "reason": "Trả lại phần khác", "request_key": key("blank")})
    assert (with_note["decision_note"], blank["decision_note"]) == ("", "")  # nothing is decided yet
    decided = api.post(path + f"/refunds/{with_note['id']}/decide", headers=owner["headers"],
                       json={"decision": "approve", "note": "Đúng quy trình hoàn của sandbox", "expected_version": 1})
    assert decided.status_code == 200, decided.text
    assert decided.json()["decision_note"] == "Đúng quy trình hoàn của sandbox", decided.text
    silent = api.post(path + f"/refunds/{blank['id']}/decide", headers=owner["headers"], json={"decision": "reject", "expected_version": 1})
    assert (silent.status_code, silent.json()["decision_note"]) == (200, ""), silent.text

    def refunds():
        return {held["id"]: held for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"] for held in payment["refunds"]}

    assert (refunds()[with_note["id"]]["decision_note"], refunds()[blank["id"]]["decision_note"]) == ("Đúng quy trình hoàn của sandbox", "")
    assert audit_details_of(with_note["id"], "billing.refund_decided")["note"] == "Đúng quy trình hoàn của sandbox"
    assert audit_details_of(blank["id"], "billing.refund_decided")["note"] == ""
    refused(api.post(path + f"/refunds/{with_note['id']}/decide", headers=owner["headers"],
                     json={"decision": "reject", "note": "Đổi ý", "expected_version": 2}), 409, "không còn ở trạng thái này")
    if bind_of().dialect.name == "sqlite":  # the mirror of the trigger of the table, read by raw writes outside the API
        record = "UPDATE billing_refunds SET status = 'recorded', version = version + 1, record_reference = 'raw', recorded_at = CURRENT_TIMESTAMP"
        with bind_of().connect() as raw:
            for statement, blocked in ((record + ", decision_note = 'Changed' WHERE id = :id", True), (record + " WHERE id = :id", False)):
                try:
                    raw.execute(text(statement), {"id": with_note["id"]})
                    raw.rollback()
                    assert not blocked, statement
                except DBAPIError as error:
                    raw.rollback()
                    assert blocked and "refund_state" in str(error.orig), str(error.orig)
    assert (refunds()[with_note["id"]]["status"], refunds()[with_note["id"]]["decision_note"]) == ("approved", "Đúng quy trình hoàn của sandbox")


def test_the_run_spends_the_schedule_and_an_unpaid_subscription_is_frozen(api, clock):
    """The run does nothing before the first due time; a failure at +3 and at +7 keeps the subscription past due; the failure
    at +14 spends the schedule and makes it unpaid: no work, no new period after the period ends, no plan change — and one
    audit event per run that ran something, none for a run that ran nothing."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    run = path + "/dunning/run"
    idle = api.post(run, headers=owner["headers"], json={"simulated_outcome": "failed"})
    assert (idle.status_code, idle.json()["ran"]) == (200, 0), idle.text
    subscription_id = api.get(url, headers=owner["headers"]).json()["id"]
    assert all(event != "billing.dunning_run" for event, _ in audit_of(subscription_id))
    clock.forward(3)
    assert api.post(run, headers=owner["headers"], json={"simulated_outcome": "failed"}).json()["ran"] == 1
    assert api.get(url, headers=owner["headers"]).json()["status"] == "past_due"
    clock.forward(4)
    assert api.post(run, headers=owner["headers"], json={"simulated_outcome": "failed"}).json()["ran"] == 1
    assert api.get(url, headers=owner["headers"]).json()["status"] == "past_due"
    clock.forward(7)
    last = api.post(run, headers=owner["headers"], json={"simulated_outcome": "failed"})
    assert (last.json()["ran"], last.json()["subscription_status"]) == (1, "unpaid"), last.text
    refused(api.post(path + "/grants", headers=owner["headers"],
                     json={"request_key": key("frozen"), "work": "No work while unpaid"}), 403, "chưa thanh toán")
    clock.forward(31)
    read = api.get(url, headers=owner["headers"]).json()
    assert (read["status"], read["entitlement"]["state"], [period["state"] for period in read["periods"]]) == ("unpaid", "none", ["past"])
    refused(api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": read["version"]}),
            409, "đang nợ hoặc chưa thanh toán")
    events = audit_of(subscription_id)
    assert events.count(("billing.dunning_run", owner["id"])) == 3
    assert audit_of(invoice["id"]) == [("billing.invoice_issued", owner["id"])]


def test_a_retry_that_succeeds_pays_the_invoice_and_stops_the_other_attempts(api, clock):
    """The run at the first due time with a success: one payment of what the invoice still owes is recorded, the invoice is
    paid, the two attempts that wait are stopped, and the subscription is active again."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    clock.forward(3)
    ran = api.post(path + "/dunning/run", headers=owner["headers"], json={"simulated_outcome": "succeeded"})
    assert (ran.json()["ran"], ran.json()["subscription_status"]) == (1, "active"), ran.text
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert [(attempt["attempt_no"], attempt["state"], attempt["outcome"]) for attempt in dunning["attempts"]] == [
        (1, "done", "paid"), (2, "stopped", None), (3, "stopped", None)]
    retry = next(payment for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"]
                 if payment["note"] == "dunning")
    assert (retry["amount_minor"], retry["status"], retry["reference"].endswith(":1")) == (199000, "succeeded", True)
    read = api.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json()
    assert (read["status"], read["paid_at"] is not None) == ("paid", True)
    subscription_id = api.get(url, headers=owner["headers"]).json()["id"]
    assert audit_of(subscription_id) == sorted([("billing.subscribed", owner["id"]), ("billing.dunning_run", owner["id"])])
    assert audit_of(retry["id"]) == []


def test_an_unpaid_subscription_pays_again_and_can_be_cancelled(api, clock):
    """A subscription left unpaid by its spent schedule pays its invoice again through the payment route and is active at
    once; the attempts are stopped with the invoice and the tenant can then cancel the subscription."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    run = path + "/dunning/run"
    for step in (3, 4, 7):
        clock.forward(step)
        api.post(run, headers=owner["headers"], json={"simulated_outcome": "failed"})
    assert api.get(url, headers=owner["headers"]).json()["status"] == "unpaid"
    paid = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("catch-up")})
    assert (paid["invoice_status"], paid["subscription_status"]) == ("paid", "active")
    version = api.get(url, headers=owner["headers"]).json()["version"]
    cancelled = api.post(url + "/cancel", headers=owner["headers"], json={"version": version})
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "canceled", cancelled.text
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert [(attempt["attempt_no"], attempt["state"], attempt["outcome"]) for attempt in dunning["attempts"]] == [
        (1, "done", "failed"), (2, "done", "failed"), (3, "done", "failed")]


def test_the_policy_of_the_tenant_decides_the_schedule(api, clock):
    """The policy is created with expected_version 0 and changed by its next version; the next failure is scheduled at the
    spaces of the policy, an invoice whose schedule waits gains nothing from another failure, a stale version is a conflict
    and a triple that does not grow is not a request."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    created = create(api, path + "/dunning/policy", owner, {"retry_days": [1, 2, 5], "expected_version": 0})
    assert created == {"retry_days": [1, 2, 5], "version": 1}
    refused(api.post(path + "/dunning/policy", headers=owner["headers"], json={"retry_days": [3, 7, 14], "expected_version": 0}),
            409, "từ lúc được đọc")
    refused(api.post(path + "/dunning/policy", headers=owner["headers"], json={"retry_days": [5, 2, 1], "expected_version": 1}),
            422, "tăng dần")
    changed = api.post(path + "/dunning/policy", headers=owner["headers"], json={"retry_days": [2, 4, 9], "expected_version": 1})
    assert changed.status_code == 200 and changed.json() == {"retry_days": [2, 4, 9], "version": 2}, changed.text
    # A tenant without a policy starts at version 0: any other version is a conflict (run 125).
    elsewhere = account(api, "Elsewhere")
    refused(api.post("/api/tenants/" + elsewhere["tenant"] + PATH + "/dunning/policy", headers=elsewhere["headers"],
                     json={"retry_days": [3, 7, 14], "expected_version": 1}), 409, "từ lúc được đọc")
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert [(attempt["attempt_no"], attempt["scheduled_for"]) for attempt in dunning["attempts"]] == [
        (1, (START + 2 * DAY).isoformat()), (2, (START + 4 * DAY).isoformat()), (3, (START + 9 * DAY).isoformat())]
    assert dunning["policy"] == {"retry_days": [2, 4, 9], "version": 2}
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 1, "simulated_outcome": "failed", "request_key": key("fail-again")})
    assert len(api.get(path + "/dunning", headers=owner["headers"]).json()["attempts"]) == 3


def test_a_refund_never_passes_what_was_recorded_as_success(api, clock):
    """A refund is asked only for a succeeded payment and never for more than what is still recorded as success of it:
    above that the request is refused, two requests approved together are refused at the decide, a stale version is a
    conflict, a rejected request is not recorded, and a failed payment is never refunded."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    failed = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                    {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    paid = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 100000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    refund_path = path + f"/payments/{paid['payment']['id']}/refunds"
    refused(api.post(refund_path, headers=owner["headers"],
                     json={"amount_minor": 100001, "reason": "Quá số đã ghi", "request_key": key("over")}), 409, "không vượt")
    body = {"amount_minor": 60000, "reason": "Trả lại", "request_key": key("first")}
    first = create(api, refund_path, owner, body)
    second = create(api, refund_path, owner, body | {"request_key": key("second")})
    ok = api.post(path + f"/refunds/{first['id']}/decide", headers=owner["headers"], json={"decision": "approve", "expected_version": 1})
    assert (ok.status_code, ok.json()["status"], ok.json()["version"]) == (200, "approved", 2), ok.text
    # The record of a decision reads the version too: the version of before the decision is a conflict (run 125).
    refused(api.post(path + f"/refunds/{first['id']}/record", headers=owner["headers"],
                     json={"reference": "refunded-too-early", "expected_version": 1}), 409, "từ lúc được đọc")
    refused(api.post(path + f"/refunds/{second['id']}/decide", headers=owner["headers"], json={"decision": "approve", "expected_version": 1}),
            409, "không vượt")
    refused(api.post(path + f"/refunds/{first['id']}/decide", headers=owner["headers"], json={"decision": "approve", "expected_version": 1}),
            409, "từ lúc được đọc")
    third = create(api, refund_path, owner, {"amount_minor": 30000, "reason": "Phần còn", "request_key": key("third")})
    rejected = api.post(path + f"/refunds/{third['id']}/decide", headers=owner["headers"],
                        json={"decision": "reject", "note": "Không rõ lý do", "expected_version": 1})
    assert (rejected.status_code, rejected.json()["status"]) == (200, "rejected"), rejected.text
    assert rejected.json()["decision_note"] == "Không rõ lý do", rejected.text  # the note of the decision is kept (run 124)
    refused(api.post(path + f"/refunds/{third['id']}/record", headers=owner["headers"],
                     json={"reference": "refunded-1", "expected_version": 2}), 409, "trạng thái này")
    refused(api.post(path + f"/payments/{failed['payment']['id']}/refunds", headers=owner["headers"],
                     json={"amount_minor": 1, "reason": "Trả lại lần thất bại", "request_key": key("on-failed")}), 409, "chỉ hoàn tiền cho")
    # The two refusals of a refund share the word «thành công»: the words looked for are the ones of the first alone (run 125).


def test_a_recorded_refund_reopens_the_invoice_it_leaves_short(api, clock):
    """A refund recorded on the payment that paid the invoice in full leaves it short: the invoice is open again, its
    paid_at is gone, the subscription stays active and no attempt exists — the reopening opens no schedule."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    paid = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    refund = create(api, path + f"/payments/{paid['payment']['id']}/refunds", owner,
                    {"amount_minor": 50000, "reason": "Trả lại một phần", "request_key": key("refund")})
    assert api.post(path + f"/refunds/{refund['id']}/decide", headers=owner["headers"],
                    json={"decision": "approve", "expected_version": 1}).status_code == 200
    recorded = api.post(path + f"/refunds/{refund['id']}/record", headers=owner["headers"],
                        json={"reference": "refunded-50000", "expected_version": 2})
    assert (recorded.status_code, recorded.json()["invoice_status"], recorded.json()["status"]) == (200, "open", "recorded"), recorded.text
    read = api.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json()
    assert (read["status"], read["paid_at"]) == ("open", None)
    assert api.get(base + PATH + "/subscription", headers=owner["headers"]).json()["status"] == "active"
    assert api.get(path + "/dunning", headers=owner["headers"]).json()["attempts"] == []
    credits = api.get(path + "/credits", headers=owner["headers"]).json()
    assert credits["invoices"] == [{"invoice_id": invoice["id"], "number": invoice["number"], "total_minor": 199000,
                                    "credited_minor": 0, "due_minor": 50000}]


def test_only_an_administrator_or_the_owner_writes_and_only_the_staff_of_this_tenant_reads(api, clock, agency):
    """A viewer and an editor read the payments and the dunning of the tenant and are refused on every write; a client
    contact of either client and the administrator of another tenant read and write nothing; every write of the owner
    leaves exactly one audit event, and a run that ran nothing leaves none."""
    owner, base, ((alice, _), (bob, _)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    stranger = account(api, "Elsewhere")
    path = base + PATH
    invoice = issued_invoice(api, base, owner)
    payment = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                     {"amount_minor": 100000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    refund = create(api, path + f"/payments/{payment['payment']['id']}/refunds", owner,
                    {"amount_minor": 10000, "reason": "Trả lại", "request_key": key("refund")})
    assert api.get(path + "/payments", headers=viewer["headers"]).status_code == 200
    assert api.get(path + "/dunning", headers=viewer["headers"]).status_code == 200
    for actor in (alice, bob, stranger):
        for url in (path + "/payments", path + "/dunning"):
            assert api.get(url, headers=actor["headers"]).status_code == 404, url
    writes = [(path + f"/invoices/{invoice['id']}/payments",
               {"amount_minor": 1, "simulated_outcome": "failed", "request_key": key("w1")}),
              (path + f"/payments/{payment['payment']['id']}/refunds",
               {"amount_minor": 1, "reason": "Lý do", "request_key": key("w2")}),
              (path + f"/refunds/{refund['id']}/decide", {"decision": "approve", "expected_version": 1}),
              (path + f"/refunds/{refund['id']}/record", {"reference": "r1", "expected_version": 1}),
              (path + "/dunning/run", {"simulated_outcome": "failed"}),
              (path + "/dunning/policy", {"retry_days": [1, 2, 5], "expected_version": 0})]
    for actor in (viewer, editor):
        # Staff below the role are refused as for an id that exists nowhere, like every write of the line that needs the role.
        for url, body in writes:
            assert api.post(url, headers=actor["headers"], json=body).status_code == 404, (actor["id"], url)
    for actor in (alice, bob, stranger):
        for url, body in writes:
            assert api.post(url, headers=actor["headers"], json=body).status_code == 404, (actor["id"], url)
    decided = api.post(path + f"/refunds/{refund['id']}/decide", headers=owner["headers"], json={"decision": "approve", "expected_version": 1})
    assert decided.status_code == 200, decided.text
    recorded = api.post(path + f"/refunds/{refund['id']}/record", headers=owner["headers"],
                        json={"reference": "refunded-10000", "expected_version": 2})
    assert recorded.status_code == 200, recorded.text
    create(api, path + "/dunning/policy", owner, {"retry_days": [1, 2, 5], "expected_version": 0})
    ran = api.post(path + "/dunning/run", headers=owner["headers"], json={"simulated_outcome": "failed"})
    assert (ran.status_code, ran.json()["ran"]) == (200, 0), ran.text
    assert audit_of(payment["payment"]["id"]) == [("billing.payment_recorded", owner["id"])]
    assert audit_of(refund["id"]) == sorted([("billing.refund_requested", owner["id"]), ("billing.refund_decided", owner["id"]),
                                             ("billing.refund_recorded", owner["id"])])
    subscription_id = api.get(base + PATH + "/subscription", headers=owner["headers"]).json()["id"]
    subscription_events = audit_of(subscription_id)
    assert ("billing.dunning_policy_set", owner["id"]) in subscription_events
    assert ("billing.dunning_run", owner["id"]) not in subscription_events


def test_a_paid_invoice_is_not_voided_and_a_void_of_failed_only_stops_the_schedule(api, clock):
    """A void of an invoice that was paid is refused before any write; an invoice that carries only failed payments is
    voided, its schedule stops with it and the subscription is active again."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    refused(api.post(path + f"/invoices/{invoice['id']}/void", headers=owner["headers"], json={"expected_version": 3, "reason": "Sai kỳ"}),
            409, "phát hành")
    read = api.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json()
    assert (read["status"], read["version"]) == ("paid", 3)
    assert audit_of(invoice["id"]) == [("billing.invoice_issued", owner["id"])]
    # The invoice of the next period is touched by a failed payment alone: voiding it ends its schedule.
    clock.forward(31)
    assert api.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work"), "work": "A campaign run"}).status_code == 201
    (second,) = [held for held in drafts(api, base, owner) if held["id"] != invoice["id"]]
    assert api.post(path + f"/invoices/{second['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    create(api, path + f"/invoices/{second['id']}/payments", owner,
           {"amount_minor": 1, "simulated_outcome": "failed", "request_key": key("fail")})
    assert api.get(url, headers=owner["headers"]).json()["status"] == "past_due"
    voided = api.post(path + f"/invoices/{second['id']}/void", headers=owner["headers"], json={"expected_version": 2, "reason": "Sai kỳ"})
    assert voided.status_code == 200 and voided.json()["status"] == "void", voided.text
    stopped = api.get(path + "/dunning", headers=owner["headers"]).json()["attempts"]
    assert stopped and all(attempt["state"] == "stopped" for attempt in stopped)
    assert api.get(url, headers=owner["headers"]).json()["status"] == "active"


PAYMENT_CALL = "SELECT amc_acl.payment_add(:tenant, :invoice, :amount, :outcome, :reference, :failure, :key, :note, :now, :actor)"
POLICY_CALL = "SELECT amc_acl.dunning_policy_set(:tenant, :day1, :day2, :day3, :version, :now, :actor)"
VOID_CALL = "SELECT amc_acl.invoice_void(:tenant, :invoice, :version, :reason, :actor)"
RAW_PAYMENT = """INSERT INTO billing_payments (id, tenant_id, invoice_id, amount_minor, status, simulated_outcome, gateway, reference, failure, note, request_key, request_digest, created_by, created_at)
             VALUES (:id, :tenant, :invoice, 50000, 'succeeded', 'succeeded', 'assumed', 'written outside', '', 'Written outside the API', :key, :digest, :actor, CURRENT_TIMESTAMP)"""
RAW_REFUND = """INSERT INTO billing_refunds (id, tenant_id, payment_id, amount_minor, status, reason, version, request_key, request_digest, record_reference, created_by, created_at, decided_at, recorded_at)
             VALUES (:id, :tenant, :payment, 1, 'requested', 'Written outside the API', 1, :key, :digest, '', :actor, CURRENT_TIMESTAMP, NULL, NULL)"""
RAW_ATTEMPT = """INSERT INTO billing_dunning_attempts (id, tenant_id, invoice_id, payment_id, attempt_no, scheduled_for, state, outcome, created_at, decided_at)
             VALUES (:id, :tenant, :invoice, :payment, 1, CURRENT_TIMESTAMP + interval '1 day', 'scheduled', NULL, CURRENT_TIMESTAMP, NULL)"""
RAW_POLICY = """INSERT INTO billing_dunning_policies (tenant_id, day_1, day_2, day_3, version, updated_by, updated_at)
             VALUES (:tenant, 1, 2, 5, 1, :actor, CURRENT_TIMESTAMP)"""
FREEZE = "UPDATE subscriptions SET status='unpaid', version=version+1 WHERE tenant_id=:t"
END = "UPDATE subscriptions SET status='ended', ended_at=CURRENT_TIMESTAMP, version=version+1 WHERE tenant_id=:t"


@pytest.fixture
def lab():
    """The PostgreSQL arm alone. The moved rules, the race for a request key and a failure of another kind are decided by
    the database, so a test that takes this fixture has no SQLite variant: it is skipped there like the PostgreSQL variant
    of `api`."""
    if os.environ.get("AMC_TEST_PG") != "1":
        pytest.skip("Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests")
    from agency_fixtures import postgres_api

    with postgres_api() as real:
        yield real


def before_the_write(monkeypatch, call, what):
    """The next time the API is about to send `call` to the database, `what` happens first: the write of a rival that
    reached the database between the API's read and the API's write, or a failure of another kind. Hooked where the driver
    sends the statement: the payment route reads its function through `Session.scalar`, which does not pass through
    `Session.execute`."""
    original, done = psycopg.Cursor.execute, []

    def execute(self, query, *args, **kwargs):
        if not done and str(query).lstrip().startswith(call):
            done.append(True)
            what()
        return original(self, query, *args, **kwargs)

    monkeypatch.setattr(psycopg.Cursor, "execute", execute)


def test_the_moved_rules_live_in_the_database(lab, clock):
    """As the runtime role, a raw INSERT, UPDATE and DELETE on each of the four tables of part three is refused (42501) and
    the functions refuse a viewer (42501); a direct update of an open invoice to paid without coverage is refused by the
    trigger of the invoice (invoice_uncovered), a direct update of an active subscription to unpaid, or of one past due to
    ended, by the trigger of the subscription (42501), and invoice_void refuses an invoice that carries a credit use or a
    succeeded payment (invoice_void_covered): the rule part two left to part three now lives in the database."""
    owner = account(lab, "Agency")
    base, tenant = "/api/tenants/" + owner["tenant"], owner["tenant"]
    path = base + PATH
    viewer = staff(lab, base, owner, "Viewer", "viewer")
    invoice = issued_invoice(lab, base, owner)
    create(lab, path + "/credits", owner, {"kind": "grant", "amount_minor": 100000, "request_key": key("grant")})
    create(lab, path + "/credits", owner, {"kind": "use", "amount_minor": 50000, "invoice_id": invoice["id"], "request_key": key("use")})
    clock.forward(31)
    assert lab.post(path + "/grants", headers=owner["headers"], json={"request_key": key("work"), "work": "A campaign run"}).status_code == 201
    (second,) = [held for held in drafts(lab, base, owner) if held["id"] != invoice["id"]]
    assert lab.post(path + f"/invoices/{second['id']}/issue", headers=owner["headers"], json={"expected_version": 1}).status_code == 200
    paid = create(lab, path + f"/invoices/{second['id']}/payments", owner,
                  {"amount_minor": 50000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    bind = bind_of()
    assert bind.dialect.name == "postgresql"
    names = {"t": tenant, "tenant": tenant, "id": str(uuid4()), "key": uuid4().hex, "digest": uuid4().hex + uuid4().hex,
             "actor": owner["id"], "invoice": invoice["id"], "payment": paid["payment"]["id"]}
    # The moves the routes make are not made by hand. While the subscription is active, the trigger of the subscription refuses
    # the freeze and the subscription stays as it was; the failed payment then moves it to past_due at once (field 10 of the
    # sheet), from where the trigger refuses a move the states of a debt do not have. past_due to unpaid is a move the
    # functions make, so it is read while the subscription is active, not after.
    assert lab.get(path + "/subscription", headers=owner["headers"]).json()["status"] == "active"
    assert raw_error(bind, owner, tenant, FREEZE, names) == (
        "42501", "A plan waits for the next period before it takes over; an active subscription is cancelled before it ends")
    assert lab.get(path + "/subscription", headers=owner["headers"]).json()["status"] == "active"
    create(lab, path + f"/invoices/{second['id']}/payments", owner,
           {"amount_minor": 1, "simulated_outcome": "failed", "request_key": key("fail")})
    assert lab.get(path + "/subscription", headers=owner["headers"]).json()["status"] == "past_due"
    assert raw_error(bind, owner, tenant, END, names) == ("42501", "A subscription that owes goes active or unpaid, or is cancelled")
    create(lab, path + f"/payments/{paid['payment']['id']}/refunds", owner,
           {"amount_minor": 1, "reason": "Một chút", "request_key": key("refund")})
    create(lab, path + "/dunning/policy", owner, {"retry_days": [1, 2, 5], "expected_version": 0})
    # The runtime role reads the four tables of part three and holds no write on any of them.
    for table, insert, update in (("billing_payments", RAW_PAYMENT, "UPDATE billing_payments SET note = 'Changed' WHERE tenant_id=:t"),
                                  ("billing_refunds", RAW_REFUND, "UPDATE billing_refunds SET reason = 'Changed' WHERE tenant_id=:t"),
                                  ("billing_dunning_attempts", RAW_ATTEMPT, "UPDATE billing_dunning_attempts SET state = 'done' WHERE tenant_id=:t"),
                                  ("billing_dunning_policies", RAW_POLICY, "UPDATE billing_dunning_policies SET day_1 = 9 WHERE tenant_id=:t")):
        assert raw_sqlstate(bind, owner, tenant, insert, names) == "42501", table
        assert raw_sqlstate(bind, owner, tenant, update, names) == "42501", table
        assert raw_sqlstate(bind, owner, tenant, f"DELETE FROM {table} WHERE tenant_id=:t", names) == "42501", table
    # The functions of the migration refuse a viewer session.
    assert raw_sqlstate(bind, viewer, tenant, PAYMENT_CALL, names | {"amount": 199000, "outcome": "succeeded", "reference": "assumed-x",
                                                                    "failure": "", "note": "", "now": clock.now}) == "42501"
    assert raw_sqlstate(bind, viewer, tenant, POLICY_CALL, names | {"day1": 1, "day2": 2, "day3": 5, "version": 0, "now": clock.now}) == "42501"
    # The trigger of the invoice keeps the coverage, and invoice_void keeps the rule it took over from the route of part two
    # (the trigger of the subscription was read above: while the subscription was active and once it owed).
    assert raw_sqlstate(bind, owner, tenant,
                        "UPDATE billing_invoices SET status='paid', version=version+1, paid_at=CURRENT_TIMESTAMP WHERE id=:invoice",
                        names) == "55000"
    assert raw_error(bind, owner, tenant, VOID_CALL, names | {"version": 2, "reason": "Sai kỳ"}) == ("55000", "invoice_void_covered")
    assert raw_error(bind, owner, tenant, VOID_CALL, names | {"invoice": second["id"], "version": 2, "reason": "Sai kỳ"}) == (
        "55000", "invoice_void_covered")


PAYMENT_WRITE = "SELECT amc_acl.payment_add("
RIVAL_PAYMENT = """INSERT INTO billing_payments (id, tenant_id, invoice_id, amount_minor, status, simulated_outcome, gateway, reference, failure, note, request_key, request_digest, created_by, created_at)
             VALUES (%s, %s, %s, 50000, 'pending', 'succeeded', 'assumed', '', '', 'Written outside the API', %s, %s, %s, CURRENT_TIMESTAMP)"""


def test_a_payment_that_lost_the_race_for_its_request_key_is_refused_and_records_nothing(lab, monkeypatch):
    """Between the database function's read of the request key and its insert, a rival's row with the same key reaches the
    database outside the function: the API's insert waits on the unique index of the request key until the rival commits
    and then fails with that index's unique violation, so the API answers 409 «Khoá yêu cầu đã được dùng, hãy gửi yêu cầu
    lần nữa», the table keeps the rival's row as the payment, and the loser leaves no audit event."""
    import hmac
    import threading
    import time

    from app.session_keys import key as proof_key

    owner = account(lab, "Agency")
    base, tenant = "/api/tenants/" + owner["tenant"], owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(lab, base, owner)
    body = {"amount_minor": 100000, "simulated_outcome": "succeeded", "request_key": key("twice"), "note": ""}
    digest = digest_of(invoice["id"], 100000, "succeeded", "")
    held = []

    def rival_writes_first():
        """The row of a rival payment that reached the database before the API's insert and has not committed: its key
        holds the unique index of the request key until it commits. The row is written by the migration owner, outside
        the function, the way no client writes — the one arrival the function's own read cannot see."""
        monitor = psycopg.connect(os.environ["AMC_MIGRATION_DSN"])
        held.append(monitor)
        assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
        monitor.execute("SELECT set_config('amc.tenant_id', %s, true)", (tenant,))
        monitor.execute("SELECT set_config('amc.user_id', %s, true)", (owner["id"],))
        tx = monitor.execute("SELECT txid_current()").fetchone()[0]
        proof = hmac.new(proof_key("AMC_DB_PROOF_KEY"), f"{owner['id']}:{tx}".encode(), "sha256").hexdigest()
        monitor.execute("SELECT set_config('amc.identity_proof', %s, true)", (proof,))
        monitor.execute(RIVAL_PAYMENT, (str(uuid4()), tenant, invoice["id"], body["request_key"], digest, owner["id"]))

        def settles():
            time.sleep(0.5)
            monitor.commit()
            monitor.close()

        threading.Thread(target=settles, daemon=True).start()

    before_the_write(monkeypatch, PAYMENT_WRITE, rival_writes_first)
    refused(lab.post(path + f"/invoices/{invoice['id']}/payments", headers=owner["headers"], json=body), 409, "lần nữa")
    # The loser recorded nothing: the table holds the rival's row alone, with no audit event, and the API says so too.
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
        assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
        rows = monitor.execute("SELECT id, note, status FROM billing_payments WHERE tenant_id=%s", (tenant,)).fetchall()
    assert len(rows) == 1, rows
    assert (rows[0][1], rows[0][2]) == ("Written outside the API", "pending"), rows
    assert audit_of(rows[0][0]) == []
    view = lab.get(path + "/payments", headers=owner["headers"]).json()
    assert [payment["id"] for payment in view["payments"]] == [rows[0][0]], view
    # The positive side: without a rival the same route writes a payment of its own and leaves its event.
    done = create(lab, path + f"/invoices/{invoice['id']}/payments", owner, body | {"request_key": key("alone")})
    assert audit_of(done["payment"]["id"]) == [("billing.payment_recorded", owner["id"])]


def test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_payment(lab, monkeypatch):
    """One writing request meets a database failure of another kind where the API sends its write: the request fails
    (500), the payments and the invoice stay exactly as before, and the client gets no 409. Sent again without the
    failure, the same request is done."""

    class ConnectionLost(psycopg.OperationalError):
        """A database failure of another kind, one the API does not know and must not dress up as a refusal."""
        sqlstate = "08006"

    owner = account(lab, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(lab, base, owner)
    body = {"amount_minor": 50000, "simulated_outcome": "succeeded", "request_key": key("lost"), "note": ""}

    def seen():
        """Everything a lost request could have changed: the payments of the tenant and the invoice."""
        return (lab.get(path + "/payments", headers=owner["headers"]).json(),
                lab.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json())

    before = seen()

    def lose():
        raise ConnectionLost("the write the API is about to send")

    before_the_write(monkeypatch, PAYMENT_WRITE, lose)
    # The failed request keeps no connection: the server closes it after the failure, and a later request sent on a closed
    # connection would fail for that reason alone.
    failed = lab.post(path + f"/invoices/{invoice['id']}/payments", headers={**owner["headers"], "Connection": "close"}, json=body)
    assert failed.status_code == 500, (failed.status_code, failed.text)
    assert seen() == before
    # Sent again without the failure, the same request is done: the failure above was the database's, not the request's.
    done = lab.post(path + f"/invoices/{invoice['id']}/payments", headers=owner["headers"], json=body)
    assert done.status_code == 201, done.text
    assert audit_of(done.json()["payment"]["id"]) == [("billing.payment_recorded", owner["id"])]


def test_a_late_run_that_succeeds_pays_once_and_stops_the_rest(api, clock):
    """The run comes after every attempt is due and the answer is a success: the first attempt pays the invoice with one
    payment, the two others are stopped by that payment and are not run again, so the run counts one attempt, the invoice
    is paid and the subscription is active."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    clock.forward(14)
    ran = api.post(path + "/dunning/run", headers=owner["headers"], json={"simulated_outcome": "succeeded"})
    assert (ran.status_code, ran.json()["ran"], ran.json()["subscription_status"]) == (200, 1, "active"), ran.text
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert [(attempt["attempt_no"], attempt["state"], attempt["outcome"]) for attempt in dunning["attempts"]] == [
        (1, "done", "paid"), (2, "stopped", None), (3, "stopped", None)]
    retries = [payment for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"] if payment["note"] == "dunning"]
    assert [(retry["amount_minor"], retry["status"], retry["reference"][-2:]) for retry in retries] == [(199000, "succeeded", ":1")]
    assert api.get(path + f"/invoices/{invoice['id']}", headers=owner["headers"]).json()["status"] == "paid"
    assert api.get(url, headers=owner["headers"]).json()["status"] == "active"


def test_a_new_failure_on_an_invoice_that_owed_before_opens_a_new_schedule(api, clock):
    """After the schedule ran out and the subscription is unpaid, a new failed payment on the same invoice is recorded and
    opens a second schedule, numbered after the first; a success at its first due time pays the invoice and the
    subscription is active again. An invoice that a recorded refund opened again gets its new schedule numbered the same
    way, and its failure makes the subscription past due."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    run = path + "/dunning/run"
    for step in (3, 4, 7):
        clock.forward(step)
        api.post(run, headers=owner["headers"], json={"simulated_outcome": "failed"})
    assert api.get(url, headers=owner["headers"]).json()["status"] == "unpaid"
    again = START + 14 * DAY
    second = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                    {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail again")})
    assert (second["payment"]["status"], second["payment"]["failure"], second["subscription_status"]) == ("failed", "declined", "unpaid")
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    assert [(attempt["attempt_no"], attempt["state"]) for attempt in dunning["attempts"][:3]] == [(1, "done"), (2, "done"), (3, "done")]
    assert [(attempt["attempt_no"], attempt["state"], attempt["scheduled_for"]) for attempt in dunning["attempts"][3:]] == [
        (4, "scheduled", (again + 3 * DAY).isoformat()), (5, "scheduled", (again + 7 * DAY).isoformat()),
        (6, "scheduled", (again + 14 * DAY).isoformat())]
    clock.forward(3)
    ran = api.post(run, headers=owner["headers"], json={"simulated_outcome": "succeeded"})
    assert (ran.json()["ran"], ran.json()["subscription_status"]) == (1, "active"), ran.text
    retry = next(payment for payment in api.get(path + "/payments", headers=owner["headers"]).json()["payments"] if payment["note"] == "dunning")
    refund = create(api, path + f"/payments/{retry['id']}/refunds", owner,
                    {"amount_minor": 199000, "reason": "Trả lại tất cả", "request_key": key("refund")})
    assert api.post(path + f"/refunds/{refund['id']}/decide", headers=owner["headers"],
                    json={"decision": "approve", "expected_version": 1}).status_code == 200
    reopened = api.post(path + f"/refunds/{refund['id']}/record", headers=owner["headers"],
                        json={"reference": "refunded-all", "expected_version": 2})
    assert (reopened.status_code, reopened.json()["invoice_status"]) == (200, "open"), reopened.text
    third = create(api, path + f"/invoices/{invoice['id']}/payments", owner,
                   {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail a third time")})
    assert third["subscription_status"] == "past_due"
    once_more = START + 17 * DAY
    dunning = api.get(path + "/dunning", headers=owner["headers"]).json()
    # The API lists the attempts by their scheduled time, and the two schedules of the invoice interleave: read by number.
    by_number = {attempt["attempt_no"]: attempt for attempt in dunning["attempts"]}
    assert [by_number[number]["state"] for number in (4, 5, 6)] == ["done", "stopped", "stopped"]
    assert [by_number[number]["scheduled_for"] for number in (7, 8, 9)] == [
        (once_more + 3 * DAY).isoformat(), (once_more + 7 * DAY).isoformat(), (once_more + 14 * DAY).isoformat()]
    assert sorted(by_number) == list(range(1, 10))


def test_a_subscription_past_due_runs_through_the_end_of_its_period(api, clock):
    """While past due nothing stops: the period that ends is closed, the next one opens and the plan that waited takes
    over as for an active subscription, its draft invoice opens, and work is granted in it."""
    owner = account(api, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(api, base, owner)
    read = api.get(url, headers=owner["headers"]).json()
    changed = api.post(url + "/change", headers=owner["headers"], json={"plan_code": "sandbox-team", "version": read["version"]})
    assert (changed.status_code, changed.json()["pending_plan"]) == (200, "sandbox-team"), changed.text
    create(api, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    clock.forward(31)
    # The ledger of periods is brought up to the clock by the writes that need it: the grant comes first.
    granted = create(api, path + "/grants", owner, {"request_key": key("work"), "work": "A campaign run in the second period"})
    assert (granted["status"], granted["grant"]["period"]) == ("past_due", 2)
    read = api.get(url, headers=owner["headers"]).json()
    assert (read["status"], read["plan"], read["pending_plan"]) == ("past_due", "sandbox-team", None)
    assert [(period["period"], period["plan"], period["state"]) for period in read["periods"]] == [
        (1, "sandbox-starter", "closed"), (2, "sandbox-team", "open")]
    # The invoice list is newest first: the draft of period 2, then the open invoice of period 1.
    assert [(one["number"], one["status"]) for one in drafts(api, base, owner)] == [(2, "draft"), (1, "open")]


RAW_GRANT = """INSERT INTO work_grants (id, tenant_id, subscription_id, period, request_key, request_digest, work, actor_id, created_at)
             VALUES (:id, :tenant, :subscription, 1, :key, :digest, 'Written outside the API', :actor, CURRENT_TIMESTAMP)"""


def test_the_database_refuses_work_for_an_unpaid_subscription_as_well(lab, clock):
    """The route refuses a grant to an unpaid subscription first; the database keeps the rule too. The positive side comes
    first: the same raw INSERT by the same owner is accepted while the subscription is past due, and it is refused once the
    schedule has spent and made the subscription unpaid."""
    owner = account(lab, "Agency")
    base, tenant = "/api/tenants/" + owner["tenant"], owner["tenant"]
    path, url = base + PATH, base + PATH + "/subscription"
    invoice = issued_invoice(lab, base, owner)
    create(lab, path + f"/invoices/{invoice['id']}/payments", owner,
           {"amount_minor": 50000, "simulated_outcome": "failed", "request_key": key("fail")})
    bind = bind_of()
    assert bind.dialect.name == "postgresql"
    names = {"id": str(uuid4()), "tenant": tenant, "subscription": lab.get(url, headers=owner["headers"]).json()["id"],
             "key": uuid4().hex, "digest": uuid4().hex + uuid4().hex, "actor": owner["id"]}
    assert raw_sqlstate(bind, owner, tenant, RAW_GRANT, names) is None
    for step in (3, 4, 7):
        clock.forward(step)
        lab.post(path + "/dunning/run", headers=owner["headers"], json={"simulated_outcome": "failed"})
    assert lab.get(url, headers=owner["headers"]).json()["status"] == "unpaid"
    assert raw_sqlstate(bind, owner, tenant, RAW_GRANT, names) == "42501"


def test_the_note_of_a_refund_decision_is_kept_by_the_database(lab, clock):
    """The lab alone: the billing line reads [1, 2, 3, 4, 5]; the note is a column of the table that the trigger of the
    refund lets move in the decision step alone. The runtime role writes nothing on this table, so the law is read through
    its owner: a note set on a decided refund is refused, the record step — a move the owner may make — is refused when it
    also changes the note and passes without that change, and the decision step passes with a note. Every write that
    passes names its row; nothing of them stays committed."""
    owner = account(lab, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(lab, base, owner)
    paid = create(lab, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("pay")})
    refund_path = path + f"/payments/{paid['payment']['id']}/refunds"
    waiting = create(lab, refund_path, owner, {"amount_minor": 10000, "reason": "Chờ duyệt", "request_key": key("waiting")})
    approved = create(lab, refund_path, owner, {"amount_minor": 50000, "reason": "Được duyệt", "request_key": key("approved")})
    decided = lab.post(path + f"/refunds/{approved['id']}/decide", headers=owner["headers"],
                       json={"decision": "approve", "note": "Ghi chú của người duyệt", "expected_version": 1})
    assert (decided.status_code, decided.json()["decision_note"]) == (200, "Ghi chú của người duyệt"), decided.text
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
        assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
        assert monitor.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,), (5,)]

        def owner_writes(statement, *params):
            """The SQLSTATE of one refused write of the table owner, or the number of rows a write that passed touched; nothing
            stays committed."""
            try:
                touched = monitor.execute(statement, params).rowcount
                monitor.rollback()
                return touched
            except psycopg.errors.Error as error:
                monitor.rollback()
                return error.sqlstate

        def row(refund):
            return monitor.execute("SELECT status, version, decision_note FROM public.billing_refunds WHERE id = %s", (refund,)).fetchone()

        record = "UPDATE public.billing_refunds SET status = 'recorded', version = version + 1, record_reference = 'raw', recorded_at = now()"
        decision = "UPDATE public.billing_refunds SET status = 'approved', version = version + 1, decided_by = %s, decided_at = now()"
        # The law of the steps that 004 already kept: the version did not move, and a request still waiting did not move.
        assert owner_writes("UPDATE public.billing_refunds SET decision_note = 'Changed' WHERE id = %s", approved["id"]) == "55000"
        assert owner_writes("UPDATE public.billing_refunds SET decision_note = 'Changed', version = version + 1 WHERE id = %s", waiting["id"]) == "55000"
        # The line of version 5 alone refuses this one: the record step is a move the owner may make, as the next write shows.
        assert owner_writes(record + ", decision_note = 'Changed' WHERE id = %s", approved["id"]) == "55000"
        assert owner_writes(record + " WHERE id = %s", approved["id"]) == 1
        # The note arrives with the decision step: that move passes the trigger of the table when it carries a note.
        assert owner_writes(decision + ", decision_note = 'Changed' WHERE id = %s", owner["id"], waiting["id"]) == 1
        assert (row(approved["id"]), row(waiting["id"])) == (("approved", 2, "Ghi chú của người duyệt"), ("requested", 1, ""))


REFUND_WRITE = "SELECT amc_acl.refund_add("
DECIDE_WRITE = "SELECT amc_acl.refund_decide("
RECORD_WRITE = "SELECT amc_acl.refund_record("
RUN_WRITE = "SELECT amc_acl.dunning_run("
POLICY_WRITE = "SELECT amc_acl.dunning_policy_set("


def test_two_arrivals_with_one_request_key_collide_in_the_write_of_a_payment_and_of_a_refund(client, clock):
    """Two arrivals with one request key at once: on the SQLite arm the guard of each write turns the duplicate key at the
    flush into the replay refusal — for a payment and for a refund alike — and the loser records nothing. The route never
    lets this happen (it looks the key up first), so the test calls the two writes the way the route calls them there."""
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app.billing_models import BillingInvoice, BillingPayment
    from app.billing_payments import Payment, Refund, refund_digest_of, write_payment, write_refund
    owner = account(client, "Agency")
    base, tenant = "/api/tenants/" + owner["tenant"], owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(client, base, owner)
    actor = SimpleNamespace(id=owner["id"])
    body = Payment(amount_minor=50000, simulated_outcome="succeeded", request_key=key("twice"))
    answer = payments.Answer("succeeded", "assumed-twice", "")
    digest = digest_of(invoice["id"], body.amount_minor, body.simulated_outcome, body.note)
    with Session(bind_of()) as db:
        held = db.scalar(select(BillingInvoice).where(BillingInvoice.id == invoice["id"]))
        assert write_payment(db, tenant, held, body, answer, actor, clock.now, digest) is True
        db.commit()
    with Session(bind_of()) as db:
        held = db.scalar(select(BillingInvoice).where(BillingInvoice.id == invoice["id"]))
        with pytest.raises(HTTPException) as collided:
            write_payment(db, tenant, held, body, answer, actor, clock.now, digest)
    assert collided.value.status_code == 409 and "lần nữa" in str(collided.value.detail), collided.value.detail
    with Session(bind_of()) as db:
        assert db.execute(text("SELECT count(*) FROM billing_payments WHERE tenant_id=:t"), {"t": tenant}).scalar() == 1
        assert db.scalar(select(BillingInvoice.status).where(BillingInvoice.id == invoice["id"])) == "open"
    # The same collide on a refund: the invoice is paid first, so the payment carries a refund.
    paid = create(client, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 149000, "simulated_outcome": "succeeded", "request_key": key("the-rest")})
    assert paid["invoice_status"] == "paid"
    ask = Refund(amount_minor=10000, reason="Trả lại một phần", request_key=key("twice-refund"))
    refund_digest = refund_digest_of(paid["payment"]["id"], ask.amount_minor, ask.reason)
    with Session(bind_of()) as db:
        held = db.scalar(select(BillingPayment).where(BillingPayment.id == paid["payment"]["id"]))
        assert write_refund(db, tenant, held, ask, actor, clock.now, refund_digest) is True
        db.commit()
    with Session(bind_of()) as db:
        held = db.scalar(select(BillingPayment).where(BillingPayment.id == paid["payment"]["id"]))
        with pytest.raises(HTTPException) as collided:
            write_refund(db, tenant, held, ask, actor, clock.now, refund_digest)
    assert collided.value.status_code == 409 and "lần nữa" in str(collided.value.detail), collided.value.detail
    with Session(bind_of()) as db:
        assert db.execute(text("SELECT count(*) FROM billing_refunds WHERE tenant_id=:t"), {"t": tenant}).scalar() == 1


def test_a_database_failure_of_another_kind_is_not_a_refusal_on_the_other_writes(lab, monkeypatch):
    """The five other writing routes of part three meet a database failure of another kind where each sends its write:
    the request fails (500), the client gets no 409, and nothing of the tenant moves — no refund asked, decided or recorded,
    no policy written, no attempt run, no audit event. Sent again without the failure, each same request is done."""

    class ConnectionLost(psycopg.OperationalError):
        """A database failure of another kind, one the API does not know and must not dress up as a refusal."""
        sqlstate = "08006"

    owner = account(lab, "Agency")
    base = "/api/tenants/" + owner["tenant"]
    path = base + PATH
    invoice = issued_invoice(lab, base, owner)
    paid = create(lab, path + f"/invoices/{invoice['id']}/payments", owner,
                  {"amount_minor": 199000, "simulated_outcome": "succeeded", "request_key": key("paid")})
    refund_path = path + f"/payments/{paid['payment']['id']}/refunds"
    subscription_id = lab.get(base + PATH + "/subscription", headers=owner["headers"]).json()["id"]

    def seen():
        """Everything the five writes could change: the payments with their refunds, the attempts and the policy."""
        return (lab.get(path + "/payments", headers=owner["headers"]).json(), lab.get(path + "/dunning", headers=owner["headers"]).json())

    def lose():
        raise ConnectionLost("the write the API is about to send")

    def loses(call, url, body):
        """One writing request fails with the failure of another kind and changes nothing."""
        before = seen()
        before_the_write(monkeypatch, call, lose)
        failed = lab.post(url, headers={**owner["headers"], "Connection": "close"}, json=body)
        assert failed.status_code == 500, (call, failed.status_code, failed.text)
        assert seen() == before, call

    ask = {"amount_minor": 50000, "reason": "Trả lại một phần", "request_key": key("refund")}
    loses(REFUND_WRITE, refund_path, ask)
    asked = create(lab, refund_path, owner, ask)
    decide_url = path + f"/refunds/{asked['id']}/decide"
    decide = {"decision": "approve", "note": "Đúng quy trình hoàn của sandbox", "expected_version": 1}
    loses(DECIDE_WRITE, decide_url, decide)
    assert lab.post(decide_url, headers=owner["headers"], json=decide).status_code == 200
    record_url = path + f"/refunds/{asked['id']}/record"
    record = {"reference": "refunded-50000", "expected_version": 2}
    loses(RECORD_WRITE, record_url, record)
    recorded = lab.post(record_url, headers=owner["headers"], json=record)
    assert (recorded.status_code, recorded.json()["status"]) == (200, "recorded"), recorded.text
    policy = {"retry_days": [1, 2, 5], "expected_version": 0}
    loses(POLICY_WRITE, path + "/dunning/policy", policy)
    assert create(lab, path + "/dunning/policy", owner, policy) == {"retry_days": [1, 2, 5], "version": 1}
    run = {"simulated_outcome": "failed"}
    loses(RUN_WRITE, path + "/dunning/run", run)
    idle = lab.post(path + "/dunning/run", headers=owner["headers"], json=run)
    assert (idle.status_code, idle.json()["ran"], idle.json()["subscription_status"]) == (200, 0, "active"), idle.text
    # Each write happened once: the audit trail of the refund and the subscription holds no event twice and none of a run.
    assert audit_of(asked["id"]) == sorted([("billing.refund_requested", owner["id"]), ("billing.refund_decided", owner["id"]),
                                            ("billing.refund_recorded", owner["id"])])
    assert ("billing.dunning_run", owner["id"]) not in audit_of(subscription_id)
