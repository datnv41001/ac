"""Billing balance (part two of AD-59): the proration preview of a plan change and the credit ledger of the tenant. The
preview is a pure calculation on the period in force: nothing is locked, written or audited, and by the rule in force the
new plan takes effect from the next period, so the line of the remaining time is only an estimate. The credits are the
tenant's append-only ledger: a grant carries a positive amount and an optional expiry, a use pays one open invoice of the
tenant, an expire writes off part of one grant; the balance is the grants not yet expired less the uses and the expires and
never goes below zero. On PostgreSQL the writes go through the SECURITY DEFINER function of migration 003, whose triggers
keep the invariants for raw SQL too; SQLite repeats those checks here, where one writer at a time holds the ledger.
Refusals are in Vietnamese; a client contact and a user of another tenant are refused as for an id that exists nowhere."""

import hashlib
from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from . import billing
from .billing import Change, audit, fetch, last_period, staff, stamp, window, zone
from .billing_models import BillingCredit as Entry
from .billing_models import BillingInvoice as Invoice
from .billing_models import BillingPlan
from .billing_payments import covered_of
from .database import get_db
from .input_rules import INTEGER, Time
from .models import User, new_id
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/billing", tags=["Billing"])
MICROSECOND = timedelta(microseconds=1)

# The database function refuses with a marker at the start of its message; each marker is one refusal of the route, and
# the SQLite arm raises the same texts from the same checks in Python.
REFUSALS = {"credit_invoice_open": "Tín dụng chỉ dùng cho hóa đơn đã phát hành",
            "credit_order": "Cấp tín dụng cho các hóa đơn mở trước đó trước",
            "credit_invoice": "Tín dụng không vượt số tiền của hóa đơn",
            "credit_balance": "Số dư tín dụng không đủ",
            "credit_expire": "Số hết hạn không vượt phần còn lại của lần cấp"}


class Credit(BaseModel):
    """One row of the ledger of the tenant; the request key makes a request sent again return the same row."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: str = Field(pattern="^(grant|use|expire)$")
    amount_minor: int = Field(gt=0, le=INTEGER)
    invoice_id: str | None = None
    credit_id: str | None = None
    expires_at: Time | None = None
    note: str = Field(default="", max_length=160)
    request_key: str = Field(min_length=8, max_length=96)

    @field_validator("expires_at")
    @classmethod
    def with_zone(cls, value):
        """A moment without its zone is refused; an aware one is normalized to UTC before it is stored or compared."""
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("expires_at phải mang múi giờ rõ")
        return value.astimezone(timezone.utc)


def prorated(price_from, price_to, remaining, length):
    """The share of the price difference that the remaining time of the period carries: (remaining / length) times the
    difference in integer arithmetic on the microseconds of the two timedeltas, half up on the line and away from zero for
    a negative difference; the remaining time counts as nothing before the start and as the whole period past the end."""
    span = length // MICROSECOND
    rem = max(0, min(remaining // MICROSECOND, span))
    diff = price_to - price_from
    whole = (abs(diff) * rem * 2 + span) // (2 * span)
    return whole if diff >= 0 else -whole


def digest_of(body):
    """The fingerprint of the content of a credit request, built the way the database function builds it: from the epoch of
    the moment, whose text does not depend on the zone of the session."""
    content = ":".join([body.kind, str(body.amount_minor), body.invoice_id or "", body.credit_id or "",
                        "" if body.expires_at is None else str(int(body.expires_at.timestamp())), body.note])
    return hashlib.sha256(content.encode()).hexdigest()


def balance_of(db, tenant_id, now):
    """The balance of the ledger: the grants whose expiry has not passed, less the uses and the expires, in minor units."""
    unexpired = db.scalar(select(func.sum(Entry.amount_minor)).where(Entry.tenant_id == tenant_id, Entry.kind == "grant",
                                                                     or_(Entry.expires_at.is_(None), Entry.expires_at > now))) or 0
    uses = db.scalar(select(func.sum(Entry.amount_minor)).where(Entry.tenant_id == tenant_id, Entry.kind == "use")) or 0
    expires = db.scalar(select(func.sum(Entry.amount_minor)).where(Entry.tenant_id == tenant_id, Entry.kind == "expire")) or 0
    return unexpired - uses - expires


def credited_of(db, tenant_id, invoice_id):
    """The amount of the uses that pay one invoice."""
    return db.scalar(select(func.sum(Entry.amount_minor)).where(Entry.tenant_id == tenant_id, Entry.kind == "use",
                                                                Entry.invoice_id == invoice_id)) or 0


def expired_of(db, tenant_id, credit_id):
    """The amount already written off one grant."""
    return db.scalar(select(func.sum(Entry.amount_minor)).where(Entry.tenant_id == tenant_id, Entry.kind == "expire",
                                                                Entry.credit_id == credit_id)) or 0


def written_off(db, tenant_id):
    """The total of the expires: what the ledger has written off, in minor units."""
    return db.scalar(select(func.sum(Entry.amount_minor)).where(Entry.tenant_id == tenant_id, Entry.kind == "expire")) or 0


def entry_view(entry):
    return {"id": entry.id, "tenant_id": entry.tenant_id, "kind": entry.kind, "amount_minor": entry.amount_minor,
            "invoice_id": entry.invoice_id, "credit_id": entry.credit_id, "note": entry.note, "expires_at": stamp(entry.expires_at),
            "created_by": entry.created_by, "created_at": stamp(entry.created_at)}


def record(db, tenant_id, body, user, now):
    """The checks the database function makes, made in Python: SQLite has no row policies and one writer at a time, so the
    same refusals come from the route. Returns True when a row was written."""
    if body.kind == "use":
        invoice = db.scalar(select(Invoice).where(Invoice.tenant_id == tenant_id, Invoice.id == body.invoice_id))
        if not invoice or invoice.status != "open":
            raise HTTPException(409, REFUSALS["credit_invoice_open"])
        # Every open invoice with a smaller number is covered in full before this one is paid.
        earlier = db.scalars(select(Invoice).where(Invoice.tenant_id == tenant_id, Invoice.status == "open",
                                                   Invoice.number < invoice.number)).all()
        if any(credited_of(db, tenant_id, held.id) != held.total_minor for held in earlier):
            raise HTTPException(409, REFUSALS["credit_order"])
        if credited_of(db, tenant_id, invoice.id) + body.amount_minor > invoice.total_minor:
            raise HTTPException(409, REFUSALS["credit_invoice"])
    elif body.kind == "expire":
        grant = db.scalar(select(Entry).where(Entry.tenant_id == tenant_id, Entry.id == body.credit_id))
        if not grant or grant.kind != "grant" or body.amount_minor > grant.amount_minor - expired_of(db, tenant_id, grant.id):
            raise HTTPException(409, REFUSALS["credit_expire"])
    if body.kind != "grant" and balance_of(db, tenant_id, now) < body.amount_minor:
        raise HTTPException(409, REFUSALS["credit_balance"])
    db.add(Entry(id=new_id(), tenant_id=tenant_id, kind=body.kind, amount_minor=body.amount_minor, invoice_id=body.invoice_id,
                 credit_id=body.credit_id, note=body.note, expires_at=body.expires_at, request_key=body.request_key,
                 request_digest=digest_of(body), created_by=user.id, created_at=now))
    try:
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first request is the credit.
        db.rollback()
        raise HTTPException(409, "Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa") from None
    return True


@router.post("/subscription/change/preview")
def preview_change(tenant_id: str, body: Change, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """What a plan change would cost, computed on the period in force: the remaining time of the period carries its share of
    the price difference and every period after it runs on the difference of the whole period. Nothing is locked, written
    or audited; by the rule in force the new plan takes effect from the next period, so this is only an estimate."""
    staff(db, user, tenant_id, "admin")
    subscription = fetch(db, tenant_id)
    now = billing.clock(db)
    plans = {plan.code: plan for plan in db.scalars(select(BillingPlan))}
    if body.plan_code not in plans:
        raise HTTPException(404, "Resource not found")
    catalogue = {code: (plan.period_days, plan.grants_per_period) for code, plan in plans.items()}
    held = window(subscription, last_period(db, subscription), now, catalogue)
    if held is None or subscription.status != "active":
        raise HTTPException(409, "A cancelled subscription does not change its plan")
    if body.version != subscription.version:
        raise HTTPException(409, "The subscription changed since it was read")
    if body.plan_code in (subscription.plan_code, subscription.pending_plan):
        raise HTTPException(422, "The subscription is on this plan or already waits for it")
    number, plan_from, start, end = held
    remaining = end - now
    in_trial = number == 1 and subscription.trial_end is not None and zone(subscription.trial_end) == end
    # Nothing is invoiced for a trial period, so its remaining time carries none of the price difference.
    remaining_line = 0 if in_trial else prorated(plans[plan_from].price_minor, plans[body.plan_code].price_minor, remaining, end - start)
    next_line = plans[body.plan_code].price_minor - plans[plan_from].price_minor
    return {"now": now.isoformat(), "period": number, "plan_from": plan_from, "plan_to": body.plan_code,
            "period_days": plans[plan_from].period_days, "remaining_seconds": remaining // timedelta(seconds=1),
            "effective_from": end.isoformat(), "in_trial": in_trial, "priced": not in_trial,
            "lines": [{"kind": "remaining", "amount_minor": remaining_line}, {"kind": "next_period", "amount_minor": next_line}],
            "total_minor": remaining_line + next_line, "written": False, "applies": "next_period",
            "note": "Chỉ là phép tính xem trước: không đổi thuê bao, không ghi gì; theo quy tắc hiện hành gói mới có hiệu lực từ kỳ kế tiếp."}


@router.get("/credits")
def list_credits(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The ledger of the tenant, newest first, with the balance, what has been written off, and the open invoices in number
    order with what each one has been paid and what it still owes."""
    staff(db, user, tenant_id)
    now = billing.clock(db)
    entries = db.scalars(select(Entry).where(Entry.tenant_id == tenant_id).order_by(Entry.created_at.desc(), Entry.id.desc())).all()
    invoices = db.scalars(select(Invoice).where(Invoice.tenant_id == tenant_id, Invoice.status == "open").order_by(Invoice.number)).all()
    return {"entries": [entry_view(entry) for entry in entries], "balance_minor": balance_of(db, tenant_id, now),
            "expired_minor": written_off(db, tenant_id),
            "invoices": [{"invoice_id": held.id, "number": held.number, "total_minor": held.total_minor,
                          "credited_minor": credited_of(db, tenant_id, held.id),
                          # What is still owed counts the payments of part three too: covered is the uses of the ledger plus
                          # the succeeded payments less their recorded refunds.
                          "due_minor": held.total_minor - covered_of(db, tenant_id, held.id)} for held in invoices]}


@router.post("/credits", status_code=201)
def add_credit(tenant_id: str, body: Credit, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """One row of the ledger: a grant, a use paying an open invoice, or an expire writing off part of one grant. The same
    request sent again with the same content returns the row it made and writes nothing; the same key with other content is
    a conflict. The shape of a row is fixed by its kind, a grant expires after the clock, and the balance never goes below
    zero: a use pays the open invoices in their number order, in full, one after another, and an expire never writes off
    more than the grant still carries."""
    staff(db, user, tenant_id, "admin")
    now = billing.clock(db)
    # The shape and the expiry are refused before the write is sent to the database, on both arms alike.
    if ((body.kind == "grant" and (body.invoice_id is not None or body.credit_id is not None))
            or (body.kind == "use" and (body.invoice_id is None or body.credit_id is not None or body.expires_at is not None))
            or (body.kind == "expire" and (body.invoice_id is not None or body.credit_id is None or body.expires_at is not None))):
        raise HTTPException(422, "Một dòng tín dụng mang đúng hình dạng của loại của nó")
    if body.expires_at is not None and body.expires_at <= now:
        raise HTTPException(422, "Một lần cấp hết hạn sau thời điểm hiện tại")
    created = False
    if db.get_bind().dialect.name == "postgresql":
        try:
            created = db.scalar(text("SELECT amc_acl.credit_add(:tenant, :kind, :amount, :invoice, :credit, :expires, :key, :note, :actor)"),
                                {"tenant": tenant_id, "kind": body.kind, "amount": body.amount_minor, "invoice": body.invoice_id,
                                 "credit": body.credit_id, "expires": body.expires_at, "key": body.request_key, "note": body.note,
                                 "actor": user.id})
        except DBAPIError as exc:
            db.rollback()
            sqlstate = getattr(exc.orig, "sqlstate", None)
            if sqlstate == "23505":
                constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or ""
                if "request" in constraint:
                    raise HTTPException(409, "Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa") from None
                raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác") from None
            if sqlstate == "55000":
                marker = getattr(getattr(exc.orig, "diag", None), "message_primary", "") or ""
                for name, detail in REFUSALS.items():
                    if marker.startswith(name):
                        raise HTTPException(409, detail) from None
            raise
    else:
        prior = db.scalar(select(Entry).where(Entry.tenant_id == tenant_id, Entry.request_key == body.request_key))
        if prior:
            if prior.request_digest != digest_of(body):
                raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác")
        else:
            created = record(db, tenant_id, body, user, now)
    held = db.scalar(select(Entry).where(Entry.tenant_id == tenant_id, Entry.request_key == body.request_key))
    if created:
        audit(db, user, "billing.credit_recorded", held, kind=held.kind, amount_minor=held.amount_minor,
              invoice_id=held.invoice_id, credit_id=held.credit_id)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result, code = entry_view(held), (201 if created else 200)
    db.commit()
    response.status_code = code
    return result
