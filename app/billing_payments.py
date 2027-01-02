"""Billing payments (part three of AD-59): one assumed gateway in process, the payments of an open invoice, the refunds of a
succeeded payment, and the dunning schedule of a failed one. A payment is written pending and decided in the same
transaction, so no row rests pending; a failed payment moves an active subscription to past_due at once and opens the
schedule of three tries that the policy of the tenant spaces, and a subscription past due still runs and is granted work,
while one unpaid is frozen until it pays again or is cancelled. An invoice is paid exactly when what the credits used and
the succeeded payments less their recorded refunds cover its total, and a recorded refund that leaves it short opens it
again: the rule lives in the database (the trigger of the invoice and the advisory lock of invoice_void), and SQLite repeats
it in the guards of billing_models and here. On PostgreSQL the writes go through the SECURITY DEFINER functions of migration
004, whose triggers keep the invariants for raw SQL too. Refusals are in Vietnamese; a client contact and a user of another
tenant are refused as for an id that exists nowhere."""

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal, Protocol

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .billing import audit, clock, fetch, staff, stamp
from .billing_models import BillingCredit, BillingDunningAttempt, BillingDunningPolicy
from .billing_models import BillingInvoice, BillingPayment, BillingRefund, Subscription
from .database import children, get_db
from .input_rules import INTEGER
from .models import User, new_id
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/billing", tags=["Billing"])
DEFAULT_RETRY_DAYS = (3, 7, 14)

# The database function refuses with a marker at the start of its message; each marker is one refusal of the route, and
# the SQLite arm raises the same texts from the same checks in Python.
REFUSALS = {"payment_invoice_open": "Chỉ hóa đơn đã phát hành mới được thanh toán",
            "payment_paid": "Hóa đơn đã được trả đủ",
            "payment_amount": "Số tiền không vượt số còn phải trả của hóa đơn",
            "refund_payment": "Chỉ hoàn tiền cho lần thanh toán thành công",
            "refund_amount": "Số hoàn tiền không vượt số đã ghi là thành công của lần thanh toán",
            "refund_version": "Yêu cầu hoàn tiền đã thay đổi từ lúc được đọc",
            "refund_state": "Yêu cầu hoàn tiền không còn ở trạng thái này",
            "policy_version": "Chính sách nhắc nợ đã thay đổi từ lúc được đọc",
            "invoice_void_covered": "Hóa đơn đã dùng tín dụng hoặc đã có lần thanh toán thành công nên không vô hiệu được"}


@dataclass(frozen=True)
class Charge:
    """What the gateway is asked: one charge of one invoice of the tenant, named by the request key of the call, with the
    outcome the request carries."""

    tenant_id: str
    invoice_id: str
    amount_minor: int
    request_key: str
    simulated_outcome: str


@dataclass(frozen=True)
class Answer:
    """What the gateway answered: the outcome, a reference for a success, a failure word for a refusal."""

    outcome: str
    reference: str
    failure: str


class Gateway(Protocol):
    """The one thing part three asks of a payment provider: decide a charge, in process, without a connection."""

    def charge(self, charge: Charge) -> Answer:
        ...


class AssumedGateway:
    """The ONE gateway of the sandbox, running in process: it answers deterministically from the request alone, opens no
    connection and holds no secret; the reference of a success is the hash of the tenant, the invoice and the request key."""

    def charge(self, charge: Charge) -> Answer:
        seed = hashlib.sha256(f"{charge.tenant_id}:{charge.invoice_id}:{charge.request_key}".encode()).hexdigest()[:16]
        if charge.simulated_outcome == "succeeded":
            return Answer("succeeded", f"assumed-{seed}", "")
        return Answer("failed", "", "declined")


# The gateway is looked up through this module attribute at call time, so a test can swap it.
GATEWAY = AssumedGateway()


class Payment(BaseModel):
    """One assumed payment of the invoice; the request key makes a request sent again return the same payment."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    amount_minor: int = Field(gt=0, le=INTEGER)
    simulated_outcome: Literal["succeeded", "failed"]
    request_key: str = Field(min_length=1, max_length=96)
    note: str = Field(default="", max_length=160)


class Refund(BaseModel):
    """One refund of a succeeded payment; the request key makes a request sent again return the same request for a refund."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    amount_minor: int = Field(gt=0, le=INTEGER)
    reason: str = Field(min_length=1, max_length=200)
    request_key: str = Field(min_length=1, max_length=96)


class Decision(BaseModel):
    """The decision on a request for a refund, and the version of the request the caller read."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    decision: Literal["approve", "reject"]
    note: str = Field(default="", max_length=160)
    expected_version: int = Field(ge=1, le=INTEGER)


class Record(BaseModel):
    """The reference of the money returned, and the version of the request for a refund the caller read."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    reference: str = Field(min_length=1, max_length=80)
    expected_version: int = Field(ge=1, le=INTEGER)


class Run(BaseModel):
    """The answer of the gateway for every attempt of the tenant that has come due."""
    model_config = ConfigDict(extra="forbid")
    simulated_outcome: Literal["succeeded", "failed"]


class Policy(BaseModel):
    """The three spaces of days between the tries of a failing invoice, and the version of the policy the caller read; zero
    when the tenant has none yet."""
    model_config = ConfigDict(extra="forbid")
    retry_days: list[int] = Field(min_length=3, max_length=3)
    expected_version: int = Field(ge=0, le=INTEGER)


def digest_of(invoice_id, amount_minor, outcome, note):
    """The fingerprint of the content of a payment request, built the way the database function builds it."""
    content = ":".join([invoice_id, str(amount_minor), outcome, note])
    return hashlib.sha256(content.encode()).hexdigest()


def refund_digest_of(payment_id, amount_minor, reason):
    """The fingerprint of the content of a request for a refund, built the way the database function builds it."""
    content = ":".join([payment_id, str(amount_minor), reason])
    return hashlib.sha256(content.encode()).hexdigest()


def conflict_of(exc):
    """The refusal the database asked for: a key that arrived twice at once, or a marker at the start of the message of a
    function of the migration. None when the failure is of another kind and must surface as it is."""
    sqlstate = getattr(exc.orig, "sqlstate", None)
    if sqlstate == "23505":
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or ""
        if "request" in constraint:
            return "Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa"
        return "Khoá yêu cầu đã được dùng cho nội dung khác"
    if sqlstate == "55000":
        marker = getattr(getattr(exc.orig, "diag", None), "message_primary", "") or ""
        for name, detail in REFUSALS.items():
            if marker.startswith(name):
                return detail
    return None


def admin(db, user, tenant_id):
    """The membership of a writer of the tenant: an administrator or the owner decides everything of part three, through the
    same gate as the other writes of the line that need the role; a client contact and a stranger stay refused as for an id
    that exists nowhere."""
    return staff(db, user, tenant_id, "admin")


def fetch_invoice(db, tenant_id, invoice_id):
    """The invoice of the tenant, or 404: another tenant's invoice and an id that exists nowhere read alike."""
    invoice = db.scalar(select(BillingInvoice).where(BillingInvoice.tenant_id == tenant_id, BillingInvoice.id == invoice_id))
    if not invoice:
        raise HTTPException(404, "Resource not found")
    return invoice


def fetch_payment(db, tenant_id, payment_id):
    """The payment of the tenant, or 404: another tenant's payment and an id that exists nowhere read alike."""
    payment = db.scalar(select(BillingPayment).where(BillingPayment.tenant_id == tenant_id, BillingPayment.id == payment_id))
    if not payment:
        raise HTTPException(404, "Resource not found")
    return payment


def fetch_refund(db, tenant_id, refund_id):
    """The request for a refund of the tenant, or 404: another tenant's request and an id that exists nowhere read alike."""
    refund = db.scalar(select(BillingRefund).where(BillingRefund.tenant_id == tenant_id, BillingRefund.id == refund_id))
    if not refund:
        raise HTTPException(404, "Resource not found")
    return refund


def credits_by_invoice(db, tenant_id, *invoices):
    """What the uses of the credit ledger paid of each invoice: of the named ones, or of every invoice of the tenant."""
    used = select(BillingCredit.invoice_id, func.sum(BillingCredit.amount_minor)).where(BillingCredit.tenant_id == tenant_id, BillingCredit.kind == "use")
    if invoices:
        used = used.where(BillingCredit.invoice_id.in_(invoices))
    return defaultdict(int, {key: int(amount) for key, amount in db.execute(used.group_by(BillingCredit.invoice_id))})


def covered_by_invoice(db, tenant_id, *invoices):
    """The amount each invoice is covered by: the uses of the credit ledger that pay it, plus each succeeded payment less the
    refunds of it that are recorded."""
    covered = credits_by_invoice(db, tenant_id, *invoices)
    returned = (select(BillingRefund.payment_id, func.sum(BillingRefund.amount_minor).label("amount"))
                .where(BillingRefund.tenant_id == tenant_id, BillingRefund.status == "recorded").group_by(BillingRefund.payment_id).subquery())
    paid = (select(BillingPayment.invoice_id, func.sum(BillingPayment.amount_minor - func.coalesce(returned.c.amount, 0)))
            .outerjoin(returned, returned.c.payment_id == BillingPayment.id)
            .where(BillingPayment.tenant_id == tenant_id, BillingPayment.status == "succeeded"))
    if invoices:
        paid = paid.where(BillingPayment.invoice_id.in_(invoices))
    for key, amount in db.execute(paid.group_by(BillingPayment.invoice_id)):
        covered[key] += int(amount)
    return covered


def covered_of(db, tenant_id, invoice_id):
    return covered_by_invoice(db, tenant_id, invoice_id)[invoice_id]


def due_of(db, invoice):
    """What is still owed on one invoice: its total less what covers it."""
    return invoice.total_minor - covered_of(db, invoice.tenant_id, invoice.id)


def retry_days(db, tenant_id):
    """The three spaces of days the policy of the tenant keeps, or the default three when it has none."""
    held = db.scalar(select(BillingDunningPolicy).where(BillingDunningPolicy.tenant_id == tenant_id))
    return (held.day_1, held.day_2, held.day_3) if held else DEFAULT_RETRY_DAYS


def stop_attempts(db, tenant_id, invoice_id, now):
    """The attempts of one invoice that still wait are stopped: the schedule ends when the invoice is no longer open."""
    for held in db.scalars(select(BillingDunningAttempt).where(BillingDunningAttempt.tenant_id == tenant_id,
                                                               BillingDunningAttempt.invoice_id == invoice_id,
                                                               BillingDunningAttempt.state == "scheduled")):
        held.state, held.decided_at = "stopped", now
    db.flush()


def reconcile(db, tenant_id, now):
    """The subscription follows its open invoices, the way the database function of the same name moves it: past_due becomes
    unpaid when an open invoice of the tenant carries attempts and none of them waits any more, and past_due or unpaid
    becomes active again when no open invoice of the tenant carries an attempt."""
    held = db.scalar(select(Subscription).where(Subscription.tenant_id == tenant_id))
    if held is None or held.status not in ("past_due", "unpaid"):
        return
    open_invoices = db.scalars(select(BillingInvoice.id).where(BillingInvoice.tenant_id == tenant_id,
                                                               BillingInvoice.status == "open")).all()
    attempts = db.scalars(select(BillingDunningAttempt).where(BillingDunningAttempt.tenant_id == tenant_id,
                                                              BillingDunningAttempt.invoice_id.in_(open_invoices))).all() if open_invoices else []
    if held.status == "past_due" and attempts and all(attempt.state != "scheduled" for attempt in attempts):
        held.status, held.version = "unpaid", held.version + 1
        db.flush()
    elif not attempts:
        held.status, held.version = "active", held.version + 1
        db.flush()


def write_payment(db, tenant_id, invoice, body, answer, user, now, digest):
    """The checks the database function makes, made in Python: SQLite has no row policies and one writer at a time, so the
    same refusals come from the route. The row is written pending and decided in the same transaction: a success pays the
    invoice it covers in full and stops its waiting attempts, a failure opens the schedule of the invoice and moves an active
    subscription to past_due at once; either way the subscription is reconciled with its open invoices. Returns True when a
    row was written."""
    if invoice.status == "paid":
        raise HTTPException(409, REFUSALS["payment_paid"])
    if invoice.status != "open":
        raise HTTPException(409, REFUSALS["payment_invoice_open"])
    if body.amount_minor > due_of(db, invoice):
        raise HTTPException(409, REFUSALS["payment_amount"])
    held = BillingPayment(id=new_id(), tenant_id=tenant_id, invoice_id=invoice.id, amount_minor=body.amount_minor, status="pending",
                          simulated_outcome=body.simulated_outcome, gateway="assumed", reference=answer.reference,
                          failure=answer.failure, note=body.note, request_key=body.request_key, request_digest=digest,
                          created_by=user.id, created_at=now, decided_at=None)
    db.add(held)
    try:
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first request is the payment.
        db.rollback()
        raise HTTPException(409, "Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa") from None
    held.status, held.decided_at = answer.outcome, now
    db.flush()
    if answer.outcome == "succeeded":
        if covered_of(db, tenant_id, invoice.id) >= invoice.total_minor:
            invoice.status, invoice.version, invoice.paid_at = "paid", invoice.version + 1, now
            db.flush()
            stop_attempts(db, tenant_id, invoice.id, now)
    else:
        open_the_schedule(db, tenant_id, invoice, held, now)
        subscription = fetch(db, tenant_id)
        if subscription.status == "active":
            subscription.status, subscription.version = "past_due", subscription.version + 1
            db.flush()
    reconcile(db, tenant_id, now)
    return True


def open_the_schedule(db, tenant_id, invoice, payment, now):
    """The failure of one payment opens the schedule of the invoice once — an invoice that still has an attempt waiting
    keeps it: three attempts at the spaces of the policy of the tenant, counted from the moment of the failure."""
    if db.scalar(select(BillingDunningAttempt.id).where(BillingDunningAttempt.tenant_id == tenant_id,
                                                        BillingDunningAttempt.invoice_id == invoice.id,
                                                        BillingDunningAttempt.state == "scheduled")):
        return
    # A schedule that opens again on the same invoice is numbered after the last attempt it carries.
    base = db.scalar(select(func.max(BillingDunningAttempt.attempt_no)).where(BillingDunningAttempt.tenant_id == tenant_id,
                                                                           BillingDunningAttempt.invoice_id == invoice.id)) or 0
    for no, days in enumerate(retry_days(db, tenant_id), start=base + 1):
        db.add(BillingDunningAttempt(id=new_id(), tenant_id=tenant_id, invoice_id=invoice.id, payment_id=payment.id,
                                     attempt_no=no, scheduled_for=now + timedelta(days=days), state="scheduled",
                                     outcome=None, created_at=now, decided_at=None))
    db.flush()


def write_refund(db, tenant_id, payment, body, user, now, digest):
    """The checks the database function makes, made in Python: a refund is asked only for a succeeded payment, and never for
    more than what is still recorded as success of it, the refunds approved or recorded of the payment counted together.
    Returns True when a row was written."""
    if payment.status != "succeeded":
        raise HTTPException(409, REFUSALS["refund_payment"])
    asked = db.scalar(select(func.sum(BillingRefund.amount_minor)).where(BillingRefund.tenant_id == tenant_id,
                                                                        BillingRefund.payment_id == payment.id,
                                                                        BillingRefund.status.in_(("approved", "recorded")))) or 0
    if body.amount_minor > payment.amount_minor - asked:
        raise HTTPException(409, REFUSALS["refund_amount"])
    db.add(BillingRefund(id=new_id(), tenant_id=tenant_id, payment_id=payment.id, amount_minor=body.amount_minor, status="requested",
                         reason=body.reason, version=1, request_key=body.request_key, request_digest=digest, record_reference="",
                         created_by=user.id, created_at=now, decided_by=None, decided_at=None, recorded_at=None))
    try:
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first request is the refund.
        db.rollback()
        raise HTTPException(409, "Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa") from None
    return True


def write_decision(db, tenant_id, refund, body, user, now):
    """The checks the database function makes, made in Python: the version is the one the caller read, the request still
    waits for a decision, and an approval never lets the refunds of the payment pass what was recorded as success of it.
    Returns True when the decision was written, the note of it kept on the row as the database function keeps it."""
    if body.expected_version != refund.version:
        raise HTTPException(409, REFUSALS["refund_version"])
    if refund.status != "requested":
        raise HTTPException(409, REFUSALS["refund_state"])
    if body.decision == "approve":
        payment = db.scalar(select(BillingPayment).where(BillingPayment.tenant_id == tenant_id, BillingPayment.id == refund.payment_id))
        others = db.scalar(select(func.sum(BillingRefund.amount_minor)).where(BillingRefund.tenant_id == tenant_id,
                             BillingRefund.payment_id == refund.payment_id, BillingRefund.status.in_(("approved", "recorded")),
                             BillingRefund.id != refund.id)) or 0
        if others + refund.amount_minor > payment.amount_minor:
            raise HTTPException(409, REFUSALS["refund_amount"])
    refund.status = "approved" if body.decision == "approve" else "rejected"
    refund.decided_by, refund.decided_at, refund.version = user.id, now, refund.version + 1
    refund.decision_note = body.note
    db.flush()
    return True


def write_record(db, tenant_id, refund, body, user, now):
    """The checks the database function makes, made in Python: the version is the one the caller read, and only an approved
    request is recorded. A recorded refund that leaves the invoice short opens it again — no schedule, no reconcile.
    Returns the invoice, so the answer names what the recording made of it."""
    if body.expected_version != refund.version:
        raise HTTPException(409, REFUSALS["refund_version"])
    if refund.status != "approved":
        raise HTTPException(409, REFUSALS["refund_state"])
    refund.status, refund.record_reference, refund.recorded_at, refund.version = "recorded", body.reference, now, refund.version + 1
    db.flush()
    payment = db.scalar(select(BillingPayment).where(BillingPayment.tenant_id == tenant_id, BillingPayment.id == refund.payment_id))
    invoice = fetch_invoice(db, tenant_id, payment.invoice_id)
    if invoice.status == "paid" and covered_of(db, tenant_id, invoice.id) < invoice.total_minor:
        invoice.status, invoice.version, invoice.paid_at = "open", invoice.version + 1, None
        db.flush()
    return invoice


def write_run(db, tenant_id, answer, user, now):
    """The checks the database function makes, made in Python: every attempt of the tenant that waits and has come due is
    run in the order of its schedule. An invoice no longer open stops its attempt; a success records one payment of what the
    invoice still owes, pays it, stops the attempts that wait and reconciles; a failure is written on the attempt. After the
    run the subscription is reconciled: a schedule left spent makes it unpaid. Returns the number of attempts that ran."""
    ran = 0
    due = db.scalars(select(BillingDunningAttempt).where(BillingDunningAttempt.tenant_id == tenant_id,
                                                         BillingDunningAttempt.state == "scheduled",
                                                         BillingDunningAttempt.scheduled_for <= now)
                     .order_by(BillingDunningAttempt.scheduled_for, BillingDunningAttempt.invoice_id,
                               BillingDunningAttempt.attempt_no)).all()
    for attempt in due:
        if attempt.state != "scheduled":
            # An attempt this run stopped already (its invoice was paid by an earlier attempt) is not run again.
            continue
        invoice = db.scalar(select(BillingInvoice).where(BillingInvoice.tenant_id == tenant_id, BillingInvoice.id == attempt.invoice_id))
        if invoice.status != "open":
            attempt.state, attempt.decided_at = "stopped", now
            db.flush()
        elif answer.outcome == "succeeded":
            covered = covered_of(db, tenant_id, invoice.id)
            held = BillingPayment(id=new_id(), tenant_id=tenant_id, invoice_id=invoice.id, amount_minor=invoice.total_minor - covered,
                                  status="succeeded", simulated_outcome="succeeded", gateway="assumed",
                                  reference=f"{answer.reference}:{attempt.attempt_no}", failure="", note="dunning",
                                  request_key=f"dunning:{attempt.id}", request_digest="0" * 64, created_by=user.id,
                                  created_at=now, decided_at=now)
            db.add(held)
            attempt.state, attempt.outcome, attempt.decided_at = "done", "paid", now
            db.flush()
            if covered_of(db, tenant_id, invoice.id) >= invoice.total_minor:
                invoice.status, invoice.version, invoice.paid_at = "paid", invoice.version + 1, now
                db.flush()
                stop_attempts(db, tenant_id, invoice.id, now)
        else:
            attempt.state, attempt.outcome, attempt.decided_at = "done", "failed", now
            db.flush()
        ran += 1
    reconcile(db, tenant_id, now)
    return ran


def refund_view(refund):
    return {"id": refund.id, "payment_id": refund.payment_id, "amount_minor": refund.amount_minor, "status": refund.status,
            "reason": refund.reason, "version": refund.version, "record_reference": refund.record_reference,
            "decision_note": refund.decision_note,
            "created_by": refund.created_by, "created_at": stamp(refund.created_at), "decided_by": refund.decided_by,
            "decided_at": stamp(refund.decided_at), "recorded_at": stamp(refund.recorded_at)}


def payment_views(db, payments):
    """Payments of the tenant, each with the requests for a refund of it, newest first."""
    refunds = children(db, BillingRefund.payment_id, payments, BillingRefund.created_at.desc(), BillingRefund.id.desc())
    return [_payment_view(held, refunds[held.id]) for held in payments]


def _payment_view(held, refunds):
    return {"id": held.id, "invoice_id": held.invoice_id, "amount_minor": held.amount_minor, "status": held.status,
            "simulated_outcome": held.simulated_outcome, "gateway": held.gateway, "reference": held.reference,
            "failure": held.failure, "note": held.note, "created_by": held.created_by, "created_at": stamp(held.created_at),
            "decided_at": stamp(held.decided_at), "refunds": [refund_view(refund) for refund in refunds]}


def attempt_view(held):
    return {"id": held.id, "invoice_id": held.invoice_id, "payment_id": held.payment_id, "attempt_no": held.attempt_no,
            "scheduled_for": stamp(held.scheduled_for), "state": held.state, "outcome": held.outcome,
            "created_at": stamp(held.created_at), "decided_at": stamp(held.decided_at)}


@router.post("/invoices/{invoice_id}/payments", status_code=201)
def add_payment(tenant_id: str, invoice_id: str, body: Payment, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """One assumed payment of an open invoice: the gateway answers from the request alone, a row is written pending and
    decided in the same transaction, and the answer carries what the payment made of the invoice and of the subscription.
    The same request sent again returns the same payment and writes nothing; the same key with other content is a conflict."""
    admin(db, user, tenant_id)
    if body.request_key.startswith("callback:"):
        raise HTTPException(422, "Khoá yêu cầu này dành cho báo về của cổng thanh toán")
    now = clock(db)
    invoice = fetch_invoice(db, tenant_id, invoice_id)
    answer = GATEWAY.charge(Charge(tenant_id=tenant_id, invoice_id=invoice.id, amount_minor=body.amount_minor,
                                   request_key=body.request_key, simulated_outcome=body.simulated_outcome))
    result, created = post_payment(db, tenant_id, invoice, body, answer, user, now)
    db.commit()
    response.status_code = 201 if created else 200
    return result


def post_payment(db, tenant_id, invoice, body, answer, user, now):
    """Write one payment whose answer is already known, without asking the gateway; the caller has checked the role and
    commits. Returns the view and whether a row was written."""
    digest = digest_of(invoice.id, body.amount_minor, body.simulated_outcome, body.note)
    created = False
    if db.get_bind().dialect.name == "postgresql":
        try:
            created = db.scalar(text("SELECT amc_acl.payment_add(:tenant, :invoice, :amount, :outcome, :reference, :failure, :key, :note, :now, :actor)"),
                                {"tenant": tenant_id, "invoice": invoice.id, "amount": body.amount_minor, "outcome": body.simulated_outcome,
                                 "reference": answer.reference, "failure": answer.failure, "key": body.request_key, "note": body.note,
                                 "now": now, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            detail = conflict_of(exc)
            if detail is None:
                raise
            raise HTTPException(409, detail) from None
        db.refresh(invoice)
    else:
        prior = db.scalar(select(BillingPayment).where(BillingPayment.tenant_id == tenant_id, BillingPayment.request_key == body.request_key))
        if prior:
            if prior.request_digest != digest:
                raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác")
        else:
            created = write_payment(db, tenant_id, invoice, body, answer, user, now, digest)
    held = db.scalar(select(BillingPayment).where(BillingPayment.tenant_id == tenant_id, BillingPayment.request_key == body.request_key))
    subscription = fetch(db, tenant_id)
    if created:
        audit(db, user, "billing.payment_recorded", held, payment_id=held.id, invoice_id=invoice.id, amount_minor=held.amount_minor,
              outcome=held.status, subscription_status=subscription.status)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = {"payment": payment_views(db, [held])[0], "invoice_status": invoice.status, "due_minor": due_of(db, invoice),
              "subscription_status": subscription.status}
    return result, created


@router.get("/payments")
def list_payments(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The payments of the tenant, newest first, each with the requests for a refund of it."""
    staff(db, user, tenant_id)
    held = db.scalars(select(BillingPayment).where(BillingPayment.tenant_id == tenant_id)
                      .order_by(BillingPayment.created_at.desc(), BillingPayment.id.desc())).all()
    return {"payments": payment_views(db, held)}


@router.post("/payments/{payment_id}/refunds", status_code=201)
def add_refund(tenant_id: str, payment_id: str, body: Refund, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """One refund of a succeeded payment, asked for here and decided and recorded later; the amount never passes what is
    still recorded as success of the payment. The same request sent again returns the same request and writes nothing; the
    same key with other content is a conflict."""
    admin(db, user, tenant_id)
    now = clock(db)
    payment = fetch_payment(db, tenant_id, payment_id)
    digest = refund_digest_of(payment.id, body.amount_minor, body.reason)
    created = False
    if db.get_bind().dialect.name == "postgresql":
        try:
            created = db.scalar(text("SELECT amc_acl.refund_add(:tenant, :payment, :amount, :reason, :key, :now, :actor)"),
                                {"tenant": tenant_id, "payment": payment.id, "amount": body.amount_minor, "reason": body.reason,
                                 "key": body.request_key, "now": now, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            detail = conflict_of(exc)
            if detail is None:
                raise
            raise HTTPException(409, detail) from None
    else:
        prior = db.scalar(select(BillingRefund).where(BillingRefund.tenant_id == tenant_id, BillingRefund.request_key == body.request_key))
        if prior:
            if prior.request_digest != digest:
                raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác")
        else:
            created = write_refund(db, tenant_id, payment, body, user, now, digest)
    held = db.scalar(select(BillingRefund).where(BillingRefund.tenant_id == tenant_id, BillingRefund.request_key == body.request_key))
    if created:
        audit(db, user, "billing.refund_requested", held, payment_id=payment.id, amount_minor=held.amount_minor, reason=held.reason)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result, code = refund_view(held), (201 if created else 200)
    db.commit()
    response.status_code = code
    return result


@router.post("/refunds/{refund_id}/decide")
def decide_refund(tenant_id: str, refund_id: str, body: Decision, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A decision on a request for a refund that still waits for one: approve keeps it within what the payment still carries,
    reject closes it. The version is the one the caller read; the note of the decision is kept with the refund, and the
    decision leaves one audit event."""
    admin(db, user, tenant_id)
    now = clock(db)
    refund = fetch_refund(db, tenant_id, refund_id)
    if db.get_bind().dialect.name == "postgresql":
        try:
            db.scalar(text("SELECT amc_acl.refund_decide(:tenant, :refund, :decision, :note, :version, :now, :actor)"),
                      {"tenant": tenant_id, "refund": refund.id, "decision": body.decision, "note": body.note,
                       "version": body.expected_version, "now": now, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            detail = conflict_of(exc)
            if detail is None:
                raise
            raise HTTPException(409, detail) from None
        db.refresh(refund)
    else:
        write_decision(db, tenant_id, refund, body, user, now)
    audit(db, user, "billing.refund_decided", refund, decision=body.decision, note=refund.decision_note,
          amount_minor=refund.amount_minor, payment_id=refund.payment_id)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = refund_view(refund)
    db.commit()
    return result


@router.post("/refunds/{refund_id}/record")
def record_refund(tenant_id: str, refund_id: str, body: Record, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The reference of the money returned, written on an approved request for a refund; a recording that leaves the invoice
    short opens it again, without a schedule. The version is the one the caller read; the answer names what the recording
    made of the invoice."""
    admin(db, user, tenant_id)
    now = clock(db)
    result = post_refund_record(db, tenant_id, fetch_refund(db, tenant_id, refund_id), body, user, now)
    db.commit()
    return result


def post_refund_record(db, tenant_id, refund, body, user, now):
    """Record one approved refund; the caller has checked the role and commits."""
    if db.get_bind().dialect.name == "postgresql":
        try:
            db.scalar(text("SELECT amc_acl.refund_record(:tenant, :refund, :reference, :version, :now, :actor)"),
                      {"tenant": tenant_id, "refund": refund.id, "reference": body.reference, "version": body.expected_version,
                       "now": now, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            detail = conflict_of(exc)
            if detail is None:
                raise
            raise HTTPException(409, detail) from None
        db.refresh(refund)
    else:
        write_record(db, tenant_id, refund, body, user, now)
    payment = db.scalar(select(BillingPayment).where(BillingPayment.tenant_id == tenant_id, BillingPayment.id == refund.payment_id))
    invoice = fetch_invoice(db, tenant_id, payment.invoice_id)
    audit(db, user, "billing.refund_recorded", refund, reference=refund.record_reference, amount_minor=refund.amount_minor,
          payment_id=refund.payment_id, invoice_id=invoice.id, invoice_status=invoice.status)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    return refund_view(refund) | {"invoice_status": invoice.status}


@router.post("/dunning/run")
def run_schedule(tenant_id: str, body: Run, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The attempts of the tenant that have come due, run now in the order of their schedule with one answer of the gateway
    for all of them: a success records one payment of what the invoice still owes and pays it, a failure is written on the
    attempt. A run that ran nothing writes nothing and leaves no audit event; a run that ran something leaves exactly one."""
    admin(db, user, tenant_id)
    now = clock(db)
    answer = GATEWAY.charge(Charge(tenant_id=tenant_id, invoice_id="", amount_minor=0, request_key="dunning",
                                   simulated_outcome=body.simulated_outcome))
    if db.get_bind().dialect.name == "postgresql":
        try:
            ran = db.scalar(text("SELECT amc_acl.dunning_run(:tenant, :now, :outcome, :reference, :failure, :actor)"),
                            {"tenant": tenant_id, "now": now, "outcome": answer.outcome, "reference": answer.reference,
                             "failure": answer.failure, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            detail = conflict_of(exc)
            if detail is None:
                raise
            raise HTTPException(409, detail) from None
    else:
        ran = write_run(db, tenant_id, answer, user, now)
    subscription = fetch(db, tenant_id)
    if ran >= 1:
        audit(db, user, "billing.dunning_run", subscription, ran=ran)
    attempts = db.scalars(select(BillingDunningAttempt).where(BillingDunningAttempt.tenant_id == tenant_id)
                          .order_by(BillingDunningAttempt.scheduled_for, BillingDunningAttempt.invoice_id,
                                    BillingDunningAttempt.attempt_no)).all()
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = {"ran": ran, "attempts": [attempt_view(attempt) for attempt in attempts], "subscription_status": subscription.status}
    db.commit()
    return result


@router.get("/dunning")
def read_dunning(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The attempts of the tenant in the order of their schedule, and the policy that spaces them."""
    staff(db, user, tenant_id)
    attempts = db.scalars(select(BillingDunningAttempt).where(BillingDunningAttempt.tenant_id == tenant_id)
                          .order_by(BillingDunningAttempt.scheduled_for, BillingDunningAttempt.invoice_id,
                                    BillingDunningAttempt.attempt_no)).all()
    held = db.scalar(select(BillingDunningPolicy).where(BillingDunningPolicy.tenant_id == tenant_id))
    return {"attempts": [attempt_view(attempt) for attempt in attempts],
            "policy": {"retry_days": list(retry_days(db, tenant_id)), "version": held.version if held else 0}}


@router.post("/dunning/policy", status_code=201)
def set_policy(tenant_id: str, body: Policy, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The three spaces of days the tenant keeps between the tries of a failing invoice: created the first time, changed by
    its next version after that. A triple that does not grow from 1 to 60 is not a request."""
    admin(db, user, tenant_id)
    now = clock(db)
    day_1, day_2, day_3 = body.retry_days
    if not (1 <= day_1 < day_2 < day_3 <= 60):
        raise HTTPException(422, "Ba khoảng ngày từ 1 đến 60, tăng dần")
    created = False
    if db.get_bind().dialect.name == "postgresql":
        try:
            created = db.scalar(text("SELECT amc_acl.dunning_policy_set(:tenant, :day1, :day2, :day3, :version, :now, :actor)"),
                                {"tenant": tenant_id, "day1": day_1, "day2": day_2, "day3": day_3, "version": body.expected_version,
                                 "now": now, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            detail = conflict_of(exc)
            if detail is None:
                raise
            raise HTTPException(409, detail) from None
    else:
        held = db.scalar(select(BillingDunningPolicy).where(BillingDunningPolicy.tenant_id == tenant_id))
        if held:
            if body.expected_version != held.version:
                raise HTTPException(409, REFUSALS["policy_version"])
            held.day_1, held.day_2, held.day_3 = day_1, day_2, day_3
            held.updated_by, held.updated_at, held.version = user.id, now, held.version + 1
            db.flush()
        else:
            if body.expected_version != 0:
                raise HTTPException(409, REFUSALS["policy_version"])
            db.add(BillingDunningPolicy(tenant_id=tenant_id, day_1=day_1, day_2=day_2, day_3=day_3, version=1,
                                        updated_by=user.id, updated_at=now))
            db.flush()
            created = True
    held = db.scalar(select(BillingDunningPolicy).where(BillingDunningPolicy.tenant_id == tenant_id))
    subscription = fetch(db, tenant_id)
    audit(db, user, "billing.dunning_policy_set", subscription, retry_days=[held.day_1, held.day_2, held.day_3],
          version=held.version)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result, code = {"retry_days": [held.day_1, held.day_2, held.day_3], "version": held.version}, (201 if created else 200)
    db.commit()
    response.status_code = code
    return result
