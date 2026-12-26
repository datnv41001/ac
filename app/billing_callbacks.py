"""Payment callbacks reach the subscription (WF-24). The one webhook receiver keeps what a payment provider signed; here an
administrator or the owner books what fits. Only such a person may write a payment in the database, so a callback is evidence and
never books itself. A payment is booked when customer, currency, invoice and the full amount due agree, a refund when a person
approved a refund of that amount on that payment. Everything else stays in a list with its reason until it fits or a person closes
it with a note. What was booked is read from the billing records and nothing is stored twice; a closing is one audit event."""

import hashlib

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .billing import audit, clock, stamp
from .billing_models import BillingCredit, BillingDunningAttempt, BillingInvoice, BillingPayment, BillingRefund, Subscription
from .billing_payments import Answer, Payment, Record, admin, covered_of, post_payment, post_refund_record
from .database import get_db
from .models import AuditEvent, User
from .security import current_user
from .webhook_models import WebhookEffect, WebhookEvent

router = APIRouter(prefix="/api/tenants/{tenant_id}/billing/callbacks", tags=["Billing"])
CURRENCY = "VND"  # the billing records name no currency; a callback in any other one is never booked
CLOSED = "billing.callback_closed"
SHOWN = 50


class Settle(BaseModel):
    """The callbacks the person saw as ready; one that is booked already answers as booked, so a request may be sent again."""
    model_config = ConfigDict(extra="forbid")
    event_ids: list[str] = Field(min_length=1, max_length=100)


class Close(BaseModel):
    """The reason the person read, and what they did about it outside the system."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    expected_reason: str = Field(min_length=1, max_length=40)
    note: str = Field(min_length=3, max_length=500)


def hold(db, tenant_id):
    """The lock the billing functions of the database take: two people who book or close at once run one after the other."""
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:tenant,42))"), {"tenant": tenant_id})


def payment_key(provider, reference):
    """The request key of a provider payment: unique in the tenant, so one payment of the provider is one row, whatever callback names it."""
    return "callback:" + hashlib.sha256(f"{provider}|{reference}".encode()).hexdigest()


def said(row):
    return row["amount"], row["currency"], row["customer_ref"], row["invoice_ref"], row["payment_ref"]


class Book:
    """The callbacks of a tenant beside its billing records, judged once."""

    def __init__(self, db, tenant_id):
        self.db, self.tenant_id = db, tenant_id

        def held(model):
            return db.scalars(select(model).where(model.tenant_id == tenant_id).order_by(model.created_at, model.id)).all()
        self.invoices = {invoice.id: invoice for invoice in held(BillingInvoice)}
        self.payments, self.refunds = held(BillingPayment), held(BillingRefund)
        self.covered = {key: covered_of(db, tenant_id, key) for key in self.invoices}
        self.by_key = {payment.request_key: payment for payment in self.payments}
        closings = {}
        for entry in db.scalars(select(AuditEvent).where(AuditEvent.tenant_id == tenant_id, AuditEvent.event == CLOSED).order_by(AuditEvent.occurred_at, AuditEvent.id)):
            closings.setdefault(entry.subject_id, entry)
        self.rows, self.taken, groups = [], set(), {}
        for event, effect in db.execute(select(WebhookEvent, WebhookEffect).join(WebhookEffect, WebhookEffect.event_id == WebhookEvent.id).where(
                WebhookEvent.tenant_id == tenant_id, WebhookEvent.kind == "invoice").order_by(WebhookEvent.created_at, WebhookEvent.id)):
            kind = effect.detail.get("event")
            if kind not in ("payment", "refund"):
                continue
            row = {"event": event, "kind": kind, "amount": effect.amount, "currency": effect.currency, "customer_ref": effect.detail["customer_ref"],
                   "invoice_ref": effect.subject, "payment_ref": effect.detail["payment_ref"], "refund_ref": effect.detail.get("refund_ref"),
                   "closing": closings.get(event.id), "refund": None, "money": 0}
            self.rows.append(row)
            groups.setdefault((kind, event.provider, row["refund_ref"] or row["payment_ref"]), []).append(row)
        # Payments first: a refund is judged against the payment it names.
        for key in sorted(groups, key=lambda item: item[0] == "refund"):
            self.judge(groups[key])

    def judge(self, group):
        """All callbacks of one payment or refund of the provider: one of them speaks for it, the others say it again or contradict it."""
        # Closing a callback that only said it again decides nothing about the payment itself.
        closed = [said(row) for row in group if row["closing"] and row["closing"].details["reason"] != "duplicate"]
        for row in group:
            row["reason"], row["refund"] = (self.payment if row["kind"] == "payment" else self.refund)(row)
            row["state"] = row["reason"] if row["reason"] in ("recorded", "ready") else "problem"
            if row["closing"] and row["state"] != "recorded":
                row["state"], row["reason"] = "closed", row["closing"].details["reason"]
            elif row["state"] == "ready" and said(row) in closed:
                row["state"] = "problem"  # a person decided this very content already
        speaker = next((row for state in ("recorded", "ready", "closed") for row in group if row["state"] == state), group[0])
        sign = 1 if speaker["kind"] == "payment" else -1
        for row in group:
            if row is speaker:
                row["money"] = 0 if row["state"] == "recorded" else sign * row["amount"]
            elif row["state"] != "closed":
                same = said(row) == said(speaker)
                row["state"], row["reason"] = "problem", "duplicate" if same else "conflict"
                row["money"] = sign * (row["amount"] - (speaker["amount"] if row["currency"] == speaker["currency"] else 0))
            if row["state"] in ("recorded", "ready"):
                row["reason"] = ""
        if speaker["state"] == "ready":
            self.taken.add(speaker["refund"].id if speaker["refund"] else speaker["invoice_ref"])

    def payment(self, row):
        booked = self.by_key.get(payment_key(row["event"].provider, row["payment_ref"]))
        if booked and booked.note == "callback:" + row["event"].id:
            return "recorded", None
        if row["customer_ref"] != self.tenant_id:
            return "customer", None
        if row["currency"] != CURRENCY:
            return "currency", None
        invoice = self.invoices.get(row["invoice_ref"])
        if not invoice:
            return "invoice_unknown", None
        if invoice.status == "paid" or invoice.id in self.taken:
            return "invoice_paid", None
        if invoice.status != "open":
            return "invoice_not_open", None
        return ("ready" if row["amount"] == invoice.total_minor - self.covered[invoice.id] else "amount"), None

    def refund(self, row):
        if row["customer_ref"] != self.tenant_id:
            return "customer", None
        if row["currency"] != CURRENCY:
            return "currency", None
        paid = self.by_key.get(payment_key(row["event"].provider, row["payment_ref"]))
        if not paid:
            return "refund_early", None
        if paid.invoice_id != row["invoice_ref"]:
            return "invoice_unknown", None
        mine = [refund for refund in self.refunds if refund.payment_id == paid.id]
        done = [refund for refund in mine if refund.status == "recorded"]
        named = [refund.amount_minor for refund in done if refund.record_reference == row["refund_ref"]]
        if named:
            return ("recorded" if row["amount"] in named else "amount"), None
        if row["amount"] > paid.amount_minor - sum(refund.amount_minor for refund in done):
            return "refund_too_large", None
        approved = next((refund for refund in mine if refund.status == "approved" and refund.amount_minor == row["amount"] and refund.id not in self.taken), None)
        return ("ready", approved) if approved else ("refund_not_approved", None)

    def view(self, row):
        event, closing, invoice = row["event"], row["closing"], self.invoices.get(row["invoice_ref"])
        return {"event_id": event.id, "provider": event.provider, "provider_event_id": event.provider_event_id, "received_at": stamp(event.created_at),
                **{name: row[name] for name in ("kind", "state", "reason", "currency", "customer_ref", "invoice_ref", "payment_ref", "refund_ref")},
                "amount_minor": row["amount"], "invoice_number": invoice.number if invoice else None,
                "due_minor": invoice.total_minor - self.covered[invoice.id] if invoice and invoice.status == "open" else None,
                **({"note": closing.details["note"], "closed_by": closing.user_id, "closed_at": stamp(closing.occurred_at)} if row["state"] == "closed" else {})}

    def reconciliation(self):
        """What the provider says beside what the books hold, and the books among themselves; every difference is one named line."""
        def line(source, reason, amount, currency=CURRENCY, **more):
            return {"source": source, "reason": reason, "amount_minor": amount, "currency": currency, "explained": False} | more
        lines = [line("provider", row["reason"] or row["state"], row["money"], row["currency"], event_id=row["event"].id, explained=row["state"] == "closed")
                 for row in self.rows if row["money"] or row["reason"] == "conflict"]
        ours = {payment.id: payment for payment in self.payments if payment.request_key.startswith("callback:")}
        confirmed = {(payment_key(row["event"].provider, row["payment_ref"]), row["refund_ref"]) for row in self.rows if row["kind"] == "refund" and row["state"] == "recorded"}
        recorded = [refund for refund in self.refunds if refund.status == "recorded"]
        lines += [line("provider", "refund_unconfirmed", refund.amount_minor, refund_id=refund.id) for refund in recorded
                  if refund.payment_id in ours and (ours[refund.payment_id].request_key, refund.record_reference) not in confirmed]
        for invoice in self.invoices.values():
            covered = self.covered[invoice.id]
            off = {"paid": covered != invoice.total_minor, "open": covered >= invoice.total_minor > 0}.get(invoice.status, covered != 0) if invoice.total_minor is not None else covered != 0
            if off:
                lines.append(line("books", "invoice_status", covered - (invoice.total_minor or 0), invoice_number=invoice.number))
        subscription = self.db.scalar(select(Subscription).where(Subscription.tenant_id == self.tenant_id))
        owing = [invoice for invoice in self.invoices.values() if invoice.status == "open"]
        tries = self.db.execute(select(BillingDunningAttempt.invoice_id, BillingDunningAttempt.state).where(BillingDunningAttempt.tenant_id == self.tenant_id)).all()
        tried = {state for invoice_id, state in tries if invoice_id in {invoice.id for invoice in owing}}
        if subscription and (subscription.status in ("past_due", "unpaid") and not tried or subscription.status == "active" and "scheduled" in tried):
            lines.append(line("books", "subscription_status", 0))
        told = [item for item in lines if item["source"] == "provider" and item["currency"] == CURRENCY]
        issued = [invoice for invoice in self.invoices.values() if invoice.status in ("open", "paid")]
        credit = self.db.scalars(select(BillingCredit.amount_minor).where(BillingCredit.tenant_id == self.tenant_id, BillingCredit.kind == "use")).all()
        return {"balanced": all(item["explained"] for item in lines), "difference_minor": sum(item["amount_minor"] for item in told if not item["explained"]),
                "explained_minor": sum(item["amount_minor"] for item in told if item["explained"]), "lines": lines,
                "subscription_status": subscription.status if subscription else None, "invoiced_minor": sum(invoice.total_minor for invoice in issued),
                "credits_minor": sum(credit), "payments_minor": sum(payment.amount_minor for payment in self.payments if payment.status == "succeeded"),
                "refunds_minor": sum(refund.amount_minor for refund in recorded),
                "owed_minor": sum(invoice.total_minor - self.covered[invoice.id] for invoice in owing)}


@router.get("")
def list_callbacks(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The callbacks that wait, oldest first, the newest ones that are done, and the reconciliation."""
    admin(db, user, tenant_id)
    book = Book(db, tenant_id)
    done = [row for row in book.rows if row["state"] in ("recorded", "closed")]
    return {"currency": CURRENCY, "items": [book.view(row) for row in book.rows if row["state"] in ("ready", "problem")],
            "done": [book.view(row) for row in done[::-1][:SHOWN]], "done_count": len(done), "reconciliation": book.reconciliation()}


@router.post("/settle")
def settle_callbacks(tenant_id: str, body: Settle, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Book the callbacks named here that still fit, all in one transaction. The provider has moved the money already, so the
    gateway is never asked to charge."""
    admin(db, user, tenant_id)
    hold(db, tenant_id)
    now, book = clock(db), Book(db, tenant_id)
    if set(body.event_ids) - {row["event"].id for row in book.rows}:
        raise HTTPException(404, "Resource not found")
    for row in book.rows:
        if row["event"].id not in body.event_ids or row["state"] != "ready":
            continue
        if row["kind"] == "payment":
            payment = Payment(amount_minor=row["amount"], simulated_outcome="succeeded", request_key=payment_key(row["event"].provider, row["payment_ref"]),
                              note="callback:" + row["event"].id)
            post_payment(db, tenant_id, book.invoices[row["invoice_ref"]], payment, Answer("succeeded", row["payment_ref"], ""), user, now)
        else:
            post_refund_record(db, tenant_id, row["refund"], Record(reference=row["refund_ref"], expected_version=row["refund"].version), user, now)
        # On PostgreSQL a function wrote the rows, so what the session holds of them is read again.
        db.flush()
        db.expire_all()
    after = {row["event"].id: row for row in Book(db, tenant_id).rows}
    result = {"results": [{"event_id": key, "state": after[key]["state"], "reason": after[key]["reason"]} for key in dict.fromkeys(body.event_ids)]}
    db.commit()
    return result


@router.post("/{event_id}/close")
def close_callback(tenant_id: str, event_id: str, body: Close, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A person takes one callback off the list with a note; it is then never booked. The same closing sent again answers the same."""
    admin(db, user, tenant_id)
    hold(db, tenant_id)
    book = Book(db, tenant_id)
    row = next((row for row in book.rows if row["event"].id == event_id), None)
    if not row:
        raise HTTPException(404, "Resource not found")
    if row["state"] == "closed":
        if (row["closing"].user_id, row["reason"], row["closing"].details["note"]) != (user.id, body.expected_reason, body.note):
            raise HTTPException(409, "Báo về này đã được đóng")
        return book.view(row)
    if row["state"] == "recorded" or body.expected_reason != (row["reason"] or row["state"]):
        raise HTTPException(409, "Báo về này đã đổi trạng thái từ lúc được đọc")
    audit(db, user, CLOSED, row["event"], reason=body.expected_reason, note=body.note, kind=row["kind"], amount_minor=row["amount"], currency=row["currency"])
    db.flush()
    result = next(book.view(row) for book in [Book(db, tenant_id)] for row in book.rows if row["event"].id == event_id)
    db.commit()
    return result
