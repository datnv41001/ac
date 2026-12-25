"""Billing invoicing (part one of AD-59): assumed prices on the sandbox plans, one draft invoice per period of the
subscription with one line at the price of that period, tax rates as tenant data, and the two decisions of an administrator
or the owner: issuing moves draft -> open and records the tax in force at that moment with the totals, voiding moves
open -> void and names a reason. Money is integer minor units everywhere and the tax is rounded half up in integers; no
float ever touches it. On PostgreSQL the writes go through the SECURITY DEFINER functions of migration 002, whose triggers
keep the invariants for raw SQL too; SQLite repeats those rules in the guards of billing_models and computes the same
arithmetic here. Refusals are in Vietnamese; a client contact and a user of another tenant are refused as for an id that
exists nowhere."""

import hashlib
import json
from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .billing import audit, clock, fetch, staff, stamp, zone
from .billing_models import BillingCredit as Credit
from .billing_models import BillingInvoice as Invoice
from .billing_models import BillingInvoiceLine as Line
from .billing_models import BillingPayment
from .billing_models import BillingPlan
from .billing_models import BillingTaxRate as Rate
from .billing_models import SubscriptionPeriod as Period
from .billing_payments import REFUSALS, reconcile, stop_attempts
from .database import get_db
from .input_rules import Time
from .models import User, new_id
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/billing", tags=["Billing"])

# The name recorded when no rate of the tenant is in force yet: the rate itself is then 0.
NO_RATE = "Chưa có tỷ lệ thuế"


class TaxRate(BaseModel):
    """A rate of the tenant, named and entered by an administrator or the owner, in force from a moment that carries its
    zone clearly; the request key makes a request sent again return the same rate."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    rate_per_mille: int = Field(ge=0, le=1000)
    effective_from: Time
    request_key: str = Field(min_length=8, max_length=96)

    @field_validator("effective_from")
    @classmethod
    def with_zone(cls, value):
        """A moment without its zone is refused; an aware one is normalized to UTC before it is stored or compared."""
        if value.tzinfo is None:
            raise ValueError("effective_from phải mang múi giờ rõ")
        return value.astimezone(timezone.utc)


class Issue(BaseModel):
    """The version of the invoice the administrator read before issuing it."""
    model_config = ConfigDict(extra="forbid")
    expected_version: int = Field(ge=1)


class Void(BaseModel):
    """The version of the invoice the administrator read before voiding it, and the reason that is recorded with the void."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    expected_version: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=200)


def tax_half_up(subtotal_minor, rate_per_mille):
    """The tax of a subtotal at a per mille rate, half up, in integers."""
    return (subtotal_minor * rate_per_mille * 2 + 1000) // 2000


def digest_of(body):
    """The fingerprint of the content of a tax-rate request, the way the fingerprint of a work grant is made."""
    content = [body.name, body.rate_per_mille, body.effective_from.astimezone(timezone.utc).isoformat()]
    return hashlib.sha256(json.dumps(content, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def rate_in_force(db, tenant_id, now):
    """The name and the per mille of the rate in force at `now`: the greatest effective_from <= now, or none at rate 0."""
    held = db.scalar(select(Rate).where(Rate.tenant_id == tenant_id, Rate.effective_from <= now)
                     .order_by(Rate.effective_from.desc()).limit(1))
    return (NO_RATE, 0) if held is None else (held.name, held.rate_per_mille)


def rate_view(held):
    return {"id": held.id, "name": held.name, "rate_per_mille": held.rate_per_mille, "effective_from": stamp(held.effective_from),
            "created_by": held.created_by, "created_at": stamp(held.created_at)}


def line_view(line):
    return {"id": line.id, "kind": line.kind, "label": line.label, "quantity": line.quantity, "unit_amount_minor": line.unit_amount_minor,
            "amount_minor": line.amount_minor, "period_start": stamp(line.period_start), "period_end": stamp(line.period_end)}


def invoice_view(invoice, lines):
    return {"id": invoice.id, "tenant_id": invoice.tenant_id, "period_id": invoice.period_id, "number": invoice.number,
            "status": invoice.status, "version": invoice.version, "subtotal_minor": invoice.subtotal_minor,
            "tax_name": invoice.tax_name, "tax_rate_per_mille": invoice.tax_rate_per_mille, "tax_minor": invoice.tax_minor,
            "total_minor": invoice.total_minor, "issued_at": stamp(invoice.issued_at), "issued_by": invoice.issued_by,
            "voided_at": stamp(invoice.voided_at), "void_reason": invoice.void_reason, "paid_at": stamp(invoice.paid_at),
            "created_at": stamp(invoice.created_at), "lines": [line_view(line) for line in lines]}


def lines_of(db, invoice):
    return db.scalars(select(Line).where(Line.tenant_id == invoice.tenant_id, Line.invoice_id == invoice.id).order_by(Line.created_at)).all()


def fetch_invoice(db, tenant_id, invoice_id):
    """The invoice of the tenant, or 404: another tenant's invoice and an id that exists nowhere read alike."""
    invoice = db.scalar(select(Invoice).where(Invoice.tenant_id == tenant_id, Invoice.id == invoice_id))
    if not invoice:
        raise HTTPException(404, "Resource not found")
    return invoice


def open_draft(db, tenant_id, period, now, prices):
    """The draft invoice of one period, opened once: its number is the greatest number of the tenant plus one. On PostgreSQL
    the SECURITY DEFINER function holds the row of the subscription while that number moves, so concurrent reads open no
    second draft; SQLite is written by one writer at a time, so the same computation in Python is safe there. The line is
    the price of the plan the period runs on, as the ledger recorded it."""
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT amc_acl.invoice_open_draft(:tenant, :period)"), {"tenant": tenant_id, "period": period.id})
        return
    price = prices[period.plan_code].price_minor
    number = (db.scalar(select(func.max(Invoice.number)).where(Invoice.tenant_id == tenant_id)) or 0) + 1
    invoice = Invoice(id=new_id(), tenant_id=tenant_id, period_id=period.id, number=number, status="draft", version=1,
                      subtotal_minor=price, created_at=now)
    db.add(invoice)
    db.flush()
    db.add(Line(id=new_id(), tenant_id=tenant_id, invoice_id=invoice.id, kind="period_price",
                label=f"{prices[period.plan_code].name} — kỳ {period.period}", quantity=1, unit_amount_minor=price,
                amount_minor=price, period_start=zone(period.starts_at), period_end=zone(period.ends_at), created_at=now))
    db.flush()


def open_missing_drafts(db, tenant_id):
    """Every period of the subscription without a draft gets its draft: a derived write of the read, with no actor and no
    audit event; the three staff decisions (a rate, an issuing, a void) each leave exactly one event. The trial period of a
    subscription is never invoiced: it is the period that ends where the subscription's trial_end is."""
    subscription = fetch(db, tenant_id)
    now, prices = clock(db), {plan.code: plan for plan in db.scalars(select(BillingPlan))}
    trial_end = zone(subscription.trial_end) if subscription.trial_end is not None else None
    for period in db.scalars(select(Period).where(Period.tenant_id == tenant_id, Period.subscription_id == subscription.id).order_by(Period.period)):
        if trial_end is not None and zone(period.ends_at) == trial_end:
            continue
        if not db.scalar(select(Invoice.id).where(Invoice.tenant_id == tenant_id, Invoice.period_id == period.id)):
            open_draft(db, tenant_id, period, now, prices)


@router.get("/tax-rates")
def list_tax_rates(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id)
    return [rate_view(rate) for rate in db.scalars(select(Rate).where(Rate.tenant_id == tenant_id).order_by(Rate.effective_from.desc()))]


@router.post("/tax-rates")
def add_tax_rate(tenant_id: str, body: TaxRate, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id, "admin")
    created = False
    if db.get_bind().dialect.name == "postgresql":
        try:
            created = db.scalar(text("SELECT amc_acl.billing_tax_rate_add(:tenant, :name, :rate, :from, :key, :actor)"),
                                {"tenant": tenant_id, "name": body.name, "rate": body.rate_per_mille, "from": body.effective_from,
                                 "key": body.request_key, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            if getattr(exc.orig, "sqlstate", None) != "23505":
                raise
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or ""
            if "effective" in constraint:
                raise HTTPException(409, "Đã có tỷ lệ thuế khác hiệu lực từ đúng lúc đó") from None
            raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác") from None
    else:
        prior = db.scalar(select(Rate).where(Rate.tenant_id == tenant_id, Rate.request_key == body.request_key))
        if prior:
            if prior.request_digest != digest_of(body):
                raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác")
        else:
            db.add(Rate(id=new_id(), tenant_id=tenant_id, name=body.name, rate_per_mille=body.rate_per_mille,
                        effective_from=body.effective_from, request_key=body.request_key, request_digest=digest_of(body),
                        created_at=clock(db), created_by=user.id))
            try:
                db.flush()
            except IntegrityError as exc:
                # The same key arrived twice at once; the first request is the rate. A second rate in force from the same
                # moment is a conflict, not a retry.
                db.rollback()
                if "effective_from" in str(exc.orig):
                    raise HTTPException(409, "Đã có tỷ lệ thuế khác hiệu lực từ đúng lúc đó") from None
                raise HTTPException(409, "Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa") from None
            created = True
    held = db.scalar(select(Rate).where(Rate.tenant_id == tenant_id, Rate.request_key == body.request_key))
    if created:
        audit(db, user, "billing.tax_rate_added", held, rate_per_mille=held.rate_per_mille, effective_from=stamp(held.effective_from))
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result, code = rate_view(held), (201 if created else 200)
    db.commit()
    response.status_code = code
    return result


@router.get("/invoices")
def list_invoices(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id)
    # Every period of the subscription gets its draft before the list is read, whether the reader decides anything or not.
    open_missing_drafts(db, tenant_id)
    held = db.scalars(select(Invoice).where(Invoice.tenant_id == tenant_id).order_by(Invoice.number.desc())).all()
    result = [invoice_view(invoice, lines_of(db, invoice)) for invoice in held]
    db.commit()
    return result


@router.get("/invoices/{invoice_id}")
def read_invoice(tenant_id: str, invoice_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id)
    open_missing_drafts(db, tenant_id)
    invoice = fetch_invoice(db, tenant_id, invoice_id)
    result = invoice_view(invoice, lines_of(db, invoice))
    db.commit()
    return result


@router.post("/invoices/{invoice_id}/issue")
def issue_invoice(tenant_id: str, invoice_id: str, body: Issue, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id, "admin")
    invoice = fetch_invoice(db, tenant_id, invoice_id)
    if invoice.status != "draft":
        raise HTTPException(409, "Hóa đơn không còn ở dạng nháp")
    if body.expected_version != invoice.version:
        raise HTTPException(409, "Hóa đơn đã thay đổi từ lúc được đọc")
    if db.get_bind().dialect.name == "postgresql":
        try:
            db.execute(text("SELECT amc_acl.invoice_issue(:tenant, :invoice, :version, :actor)"),
                       {"tenant": tenant_id, "invoice": invoice.id, "version": body.expected_version, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            if getattr(exc.orig, "sqlstate", None) not in ("42501", "55000"):
                raise
            raise HTTPException(409, "Hóa đơn đã thay đổi khi ghi vào cơ sở dữ liệu") from None
        db.refresh(invoice)
    else:
        now = clock(db)
        name, per_mille = rate_in_force(db, tenant_id, now)
        tax = tax_half_up(invoice.subtotal_minor, per_mille)
        invoice.status, invoice.version = "open", invoice.version + 1
        invoice.issued_at, invoice.issued_by = now, user.id
        invoice.tax_name, invoice.tax_rate_per_mille = name, per_mille
        invoice.tax_minor, invoice.total_minor = tax, invoice.subtotal_minor + tax
        db.flush()
    audit(db, user, "billing.invoice_issued", invoice, number=invoice.number, tax_name=invoice.tax_name,
          tax_rate_per_mille=invoice.tax_rate_per_mille, total_minor=invoice.total_minor)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = invoice_view(invoice, lines_of(db, invoice))
    db.commit()
    return result


@router.post("/invoices/{invoice_id}/void")
def void_invoice(tenant_id: str, invoice_id: str, body: Void, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id, "admin")
    invoice = fetch_invoice(db, tenant_id, invoice_id)
    if invoice.status != "open":
        raise HTTPException(409, "Chỉ hóa đơn đã phát hành mới bị vô hiệu")
    if body.expected_version != invoice.version:
        raise HTTPException(409, "Hóa đơn đã thay đổi từ lúc được đọc")
    # A use of the credit ledger or a succeeded payment holds on the invoice: voiding it would take the credit away or
    # reverse a payment the tenant made, so both are refused before any write and on both arms alike. The checks lock no
    # row; the same rule lives in the database, where the trigger of the invoice and the advisory lock of invoice_void keep it.
    paid = db.scalar(select(func.sum(Credit.amount_minor)).where(Credit.tenant_id == tenant_id, Credit.kind == "use",
                                                                 Credit.invoice_id == invoice.id)) or 0
    if paid > 0:
        raise HTTPException(409, "Hóa đơn đã dùng tín dụng nên không vô hiệu được")
    if db.scalar(select(BillingPayment.id).where(BillingPayment.tenant_id == tenant_id, BillingPayment.invoice_id == invoice.id,
                                                 BillingPayment.status == "succeeded")):
        raise HTTPException(409, "Hóa đơn đã có lần thanh toán thành công nên không vô hiệu được")
    if db.get_bind().dialect.name == "postgresql":
        try:
            db.execute(text("SELECT amc_acl.invoice_void(:tenant, :invoice, :version, :reason, :actor)"),
                       {"tenant": tenant_id, "invoice": invoice.id, "version": body.expected_version, "reason": body.reason, "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            marker = getattr(getattr(exc.orig, "diag", None), "message_primary", "") or ""
            if getattr(exc.orig, "sqlstate", None) == "55000" and marker.startswith("invoice_void_covered"):
                raise HTTPException(409, REFUSALS["invoice_void_covered"]) from None
            if getattr(exc.orig, "sqlstate", None) not in ("42501", "55000"):
                raise
            raise HTTPException(409, "Hóa đơn đã thay đổi khi ghi vào cơ sở dữ liệu") from None
        db.refresh(invoice)
    else:
        now = clock(db)
        invoice.status, invoice.version = "void", invoice.version + 1
        invoice.voided_at, invoice.void_reason = now, body.reason
        db.flush()
        # The schedule of the invoice ends with it: its waiting attempts are stopped and the subscription is reconciled
        # with the open invoices that are left.
        stop_attempts(db, tenant_id, invoice.id, now)
        reconcile(db, tenant_id, now)
    audit(db, user, "billing.invoice_voided", invoice, number=invoice.number, reason=invoice.void_reason)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = invoice_view(invoice, lines_of(db, invoice))
    db.commit()
    return result
