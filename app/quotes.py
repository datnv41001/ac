"""Commercial quotes (AD-58, the part of AGY-03 beyond its acceptance signal): the service catalog of a tenant, a quote with
priced lines that snapshot the catalog, the order of the client contact, and the statement of work a staff member writes from
that order on the path of AD-07. The server computes every amount, every total and every digest; a client sends none of them.
A sent quote is never edited: it is withdrawn, and a new one is written."""

import hashlib
import json
from decimal import Decimal
from itertools import batched

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .commercial import Create as Statement
from .commercial import clock, create_sow, shown, stamp
from .commercial import view as statement_view
from .commercial_models import SowDocument
from .database import children, get_db
from .models import AuditEvent, Client, User, new_id
from .quote_models import Order, Quote, QuoteLine as Line, ServiceItem
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/commercial", tags=["Commercial quotes"])
POLICY = "commercial-quote-order/1"
CURRENCY, HEX = r"^[A-Z]{3}$", r"^[0-9a-f]{64}$"
ORDER_KEY = "order:"
# A quote must fit the statement of work it becomes (the closed terms of AD-07): a price of at most twelve digits in minor units
# and a scope of at most 4000 characters. Fifty lines of a four-digit quantity keep every amount a bigint.
LIMIT_MINOR, LIMIT_SCOPE, LIMIT_PRICE, LIMIT_LINES, LIMIT_QUANTITY = 999999999999, 4000, 10**14 - 1, 50, 9999
NOT_FOUND = "Resource not found"


class Service(BaseModel):
    """One entry of the catalog; the price is an integer in minor units."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)
    unit: str = Field(min_length=1, max_length=40)
    unit_price_minor: int = Field(ge=1, le=LIMIT_PRICE)
    currency: str = Field(pattern=CURRENCY)


class NewService(Service):
    request_key: str = Field(min_length=8, max_length=96)


class ChangeService(Service):
    """The entry as it reads after the change; a flag left out keeps its value."""
    active: bool | None = None


class LineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    service_item_id: str = Field(min_length=1)
    quantity: int = Field(ge=1, le=LIMIT_QUANTITY)


class Terms(BaseModel):
    """The text of a quote and the lines it prices."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=160)
    cover_note: str = Field(default="", max_length=2000)
    currency: str = Field(pattern=CURRENCY)
    lines: list[LineIn] = Field(min_length=1, max_length=LIMIT_LINES)


class NewQuote(Terms):
    client_id: str = Field(min_length=1)
    request_key: str = Field(min_length=8, max_length=96)


class ChangeQuote(Terms):
    """The terms as the editor read them: the digest of the draft goes with the change."""
    base_digest: str = Field(pattern=HEX)


class OrderIn(BaseModel):
    """What the client contact confirms: the digest of the sent quote they read, and the number of their order if they have one."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    digest: str = Field(pattern=HEX)
    po_reference: str | None = Field(default=None, min_length=1, max_length=120)


def field(subject, key):
    return subject[key] if isinstance(subject, dict) else getattr(subject, key)


def digest_of(quote, lines):
    """The same quote gives the same digest on every run: the parties, the text and the priced lines, in a fixed order."""
    material = [POLICY, field(quote, "tenant_id"), field(quote, "client_id"), field(quote, "title"), field(quote, "cover_note"), field(quote, "currency"),
                [[line["position"], line["name"], line["unit"], line["unit_price_minor"], line["quantity"], line["amount_minor"]] for line in lines]]
    return hashlib.sha256(json.dumps(material, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def statement_scope(quote, lines, total):
    """The scope of the statement of work a quote becomes: its title, its cover note, every line with its price, and the total."""
    currency = field(quote, "currency")
    rows = [f"{number}. {line['name']} ({line['unit']}): {line['quantity']} x {shown(line['unit_price_minor'])} = {shown(line['amount_minor'])} {currency}"
            for number, line in enumerate(lines, 1)]
    return "\n".join([field(quote, "title"), field(quote, "cover_note"), *rows, f"Total: {shown(total)} {currency}"])


def audit(db, user, event, subject, **details):
    """Staff actions reach the audit trail; its insert policy takes staff roles only. An order and a decline are the client's own
    records and stand in their tables."""
    db.add(AuditEvent(tenant_id=subject.tenant_id, user_id=user.id, event=event, subject_id=subject.id, details=details))


def visible(membership):
    """Every quote of the tenant for staff; for a client contact the quotes of the member's own client that were actually sent
    (a draft withdrawn before sending keeps sent_at NULL and stays hidden as internal work)."""
    stmt = select(Quote).where(Quote.tenant_id == membership.tenant_id)
    return stmt if membership.role != "client_viewer" else stmt.where(Quote.client_id == membership.client_id, Quote.state != "draft", Quote.sent_at.is_not(None))


def fetch(db, membership, quote_id, lock=False):
    """One visible quote, or 404 as for an id that exists nowhere. A write by staff holds the row until commit, so a quote is
    changed by one writer at a time; a client contact locks nothing (the trigger and the key of the order are the referee)."""
    stmt = visible(membership).where(Quote.id == quote_id)
    quote = db.scalar(stmt.with_for_update() if lock and db.get_bind().dialect.name == "postgresql" else stmt)
    if not quote:
        raise HTTPException(404, NOT_FOUND)
    return quote


def priced(lines):
    return [{"position": number, "service_item_id": line.service_item_id, "name": line.name, "unit": line.unit, "unit_price_minor": line.unit_price_minor,
             "quantity": line.quantity, "amount_minor": line.amount_minor} for number, line in enumerate(lines, 1)]


def lines_of(db, quote):
    """The lines of the current version of a quote, by position."""
    return db.scalars(select(Line).where(Line.tenant_id == quote.tenant_id, Line.quote_id == quote.id, Line.version == quote.line_version)
                      .order_by(Line.position)).all()


def order_of(db, quote):
    """The order of a quote, or None."""
    return db.scalar(select(Order).where(Order.tenant_id == quote.tenant_id, Order.quote_id == quote.id))


def statement_of(db, order):
    """The statement of work a staff member wrote from an order, or None."""
    return statements_of(db, [order]).get(order.id)


def statements_of(db, orders):
    """The statements of work written from these orders of one tenant, by the id of the order."""
    found = {}
    for some in batched(orders, 500):
        for statement in db.scalars(select(SowDocument).where(SowDocument.tenant_id == some[0].tenant_id,
                                                              SowDocument.request_key.in_([ORDER_KEY + order.id for order in some]))):
            found.setdefault(statement.request_key.removeprefix(ORDER_KEY), statement)
    return found


def view(db, quote):
    return views(db, [quote])[0]


def views(db, quotes):
    lines, orders = children(db, Line.quote_id, quotes, Line.position), children(db, Order.quote_id, quotes)
    statements = statements_of(db, [order for placed in orders.values() for order in placed])
    return [_view(quote, [line for line in lines[quote.id] if line.version == quote.line_version], next(iter(orders[quote.id]), None), statements) for quote in quotes]


def _view(quote, lines, order, statements):
    statement = statements.get(order.id) if order else None
    return {"id": quote.id, "tenant_id": quote.tenant_id, "client_id": quote.client_id, "title": quote.title, "cover_note": quote.cover_note,
            "currency": quote.currency, "state": quote.state, "digest": quote.digest, "line_version": quote.line_version, "lines": priced(lines),
            "total_minor": quote.total_minor, "total_amount": shown(quote.total_minor), "policy": POLICY, "author_id": quote.author_id,
            "created_at": stamp(quote.created_at), "updated_at": stamp(quote.updated_at), "sent_at": stamp(quote.sent_at), "closed_at": stamp(quote.closed_at),
            "order_id": order.id if order else None, "sow_id": statement.id if statement else None}


def order_view(db, order, quote):
    statement = statement_of(db, order)
    return {"id": order.id, "tenant_id": order.tenant_id, "quote_id": order.quote_id, "client_id": quote.client_id, "digest": order.digest,
            "po_reference": order.po_reference, "total_minor": order.total_minor, "total_amount": shown(order.total_minor), "currency": order.currency,
            "ordered_by": order.ordered_by, "created_at": stamp(order.created_at), "sow_id": statement.id if statement else None}


def service_view(item):
    return {"id": item.id, "tenant_id": item.tenant_id, "name": item.name, "description": item.description, "unit": item.unit,
            "unit_price_minor": item.unit_price_minor, "unit_price_amount": shown(item.unit_price_minor), "currency": item.currency, "active": item.active,
            "author_id": item.author_id, "created_at": stamp(item.created_at), "updated_at": stamp(item.updated_at)}


def build(db, tenant_id, body):
    """The lines of a quote from the catalog entries they name: each line copies the name, the unit and the price of its entry
    and multiplies by the quantity; the server alone computes every amount and the total."""
    wanted = list(dict.fromkeys(line.service_item_id for line in body.lines))
    found = {item.id: item for item in db.scalars(select(ServiceItem).where(ServiceItem.tenant_id == tenant_id, ServiceItem.id.in_(wanted)))} if wanted else {}
    if any(key not in found for key in wanted):
        # An id outside the caller's tenant is refused as an entry that exists nowhere, whether it exists elsewhere or not.
        raise HTTPException(422, "A catalog entry of the body belongs to another tenant or exists nowhere")
    rows, total = [], 0
    for number, line in enumerate(body.lines, 1):
        item = found[line.service_item_id]
        if item.currency != body.currency:
            raise HTTPException(422, "Every line carries the currency of the quote")
        if not item.active:
            raise HTTPException(422, "A stopped catalog entry is not quoted again")
        amount = item.unit_price_minor * line.quantity
        total += amount
        rows.append(Line(tenant_id=tenant_id, quote_id="", version=0, position=number, service_item_id=item.id, name=item.name, unit=item.unit,
                         unit_price_minor=item.unit_price_minor, quantity=line.quantity, amount_minor=amount, created_at=clock(db)))
    if total > LIMIT_MINOR:
        raise HTTPException(422, "The total exceeds the price a statement of work can carry")
    terms = {"tenant_id": tenant_id, "title": body.title, "cover_note": body.cover_note, "currency": body.currency}
    if len(statement_scope(terms, priced(rows), total)) > LIMIT_SCOPE:
        raise HTTPException(422, "The quote is too long to become a statement of work")
    return rows, total


def terms_digest(quote, body, rows):
    return digest_of({"tenant_id": quote["tenant_id"], "client_id": quote["client_id"], "title": body.title, "cover_note": body.cover_note,
                      "currency": body.currency}, priced(rows))


def request_digest(body):
    return hashlib.sha256(json.dumps([body.client_id, body.title, body.cover_note, body.currency, [[line.service_item_id, line.quantity] for line in body.lines]],
                                     ensure_ascii=False).encode()).hexdigest()


# --- the service catalog ---------------------------------------------------------------------------------------------------
@router.get("/service-items")
def list_services(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role == "client_viewer":
        raise HTTPException(404, NOT_FOUND)
    stmt = select(ServiceItem).where(ServiceItem.tenant_id == tenant_id).order_by(ServiceItem.created_at.desc(), ServiceItem.id)
    return [service_view(item) for item in db.scalars(stmt)]


@router.post("/service-items", status_code=201)
def create_service(tenant_id: str, body: NewService, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "editor")
    fingerprint = hashlib.sha256(json.dumps([body.name, body.description, body.unit, body.unit_price_minor, body.currency], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(ServiceItem).where(ServiceItem.tenant_id == tenant_id, ServiceItem.author_id == user.id, ServiceItem.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different catalog entry")
        return service_view(prior)
    now = clock(db)
    item = ServiceItem(id=new_id(), tenant_id=tenant_id, name=body.name, description=body.description, unit=body.unit, unit_price_minor=body.unit_price_minor,
                       currency=body.currency, active=True, author_id=user.id, request_key=body.request_key, request_digest=fingerprint, created_at=now, updated_at=now)
    db.add(item)
    try:
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first one is the entry.
        db.rollback()
        raise HTTPException(409, "The catalog entry was already recorded") from None
    audit(db, user, "commercial.service_created", item)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = service_view(item)
    db.commit()
    return result


@router.put("/service-items/{item_id}")
def change_service(tenant_id: str, item_id: str, body: ChangeService, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "editor")
    item = db.scalar(select(ServiceItem).where(ServiceItem.tenant_id == tenant_id, ServiceItem.id == item_id))
    if not item:
        raise HTTPException(404, NOT_FOUND)
    for key in ("name", "description", "unit", "unit_price_minor", "currency"):
        setattr(item, key, getattr(body, key))
    if body.active is not None:
        item.active = body.active
    item.updated_at = clock(db)
    try:
        db.flush()
    except (IntegrityError, DBAPIError):
        # The entry is not valid as sent (its price or its currency), or it cannot be changed: nothing is kept.
        db.rollback()
        raise HTTPException(422, "The catalog entry cannot be changed to these values") from None
    audit(db, user, "commercial.service_changed", item)
    result = service_view(item)
    db.commit()
    return result


# --- quotes -------------------------------------------------------------------------------------------------------------------
@router.get("/quotes")
def list_quotes(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return views(db, db.scalars(visible(membership).order_by(Quote.created_at.desc(), Quote.id)).all())


@router.post("/quotes", status_code=201)
def create_quote(tenant_id: str, body: NewQuote, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "editor")
    client = db.get(Client, body.client_id)
    # An id outside the caller's tenant reads as not found, whether it exists elsewhere or nowhere.
    if not client or client.tenant_id != tenant_id:
        raise HTTPException(404, NOT_FOUND)
    fingerprint = request_digest(body)
    prior = db.scalar(select(Quote).where(Quote.tenant_id == tenant_id, Quote.author_id == user.id, Quote.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different quote")
        return view(db, prior)
    rows, total = build(db, tenant_id, body)
    now = clock(db)
    quote = Quote(id=new_id(), tenant_id=tenant_id, client_id=client.id, title=body.title, cover_note=body.cover_note, currency=body.currency, state="draft",
                  line_version=1, total_minor=total, digest="", author_id=user.id, request_key=body.request_key, request_digest=fingerprint, created_at=now, updated_at=now)
    quote.digest = terms_digest({"tenant_id": tenant_id, "client_id": client.id}, body, rows)
    # The quote stands before its lines: the database itself checks that a line belongs to the current version of a draft.
    # Both writes stand in the block that catches a lost race: the key of a request can arrive twice between the lookup and the write.
    try:
        db.add(quote)
        db.flush()
        for row in rows:
            row.quote_id, row.version = quote.id, quote.line_version
        db.add_all(rows)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "The quote was already recorded") from None
    audit(db, user, "commercial.quote_created", quote, lines=len(rows), total_minor=total)
    result = view(db, quote)
    db.commit()
    return result


@router.get("/quotes/{quote_id}")
def read_quote(tenant_id: str, quote_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return view(db, fetch(db, membership, quote_id))


@router.put("/quotes/{quote_id}")
def change_quote(tenant_id: str, quote_id: str, body: ChangeQuote, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    quote = fetch(db, membership, quote_id, lock=True)
    if quote.state != "draft":
        raise HTTPException(409, "Only a draft quote changes; withdraw it and write a new one")
    if body.base_digest != quote.digest:
        raise HTTPException(409, "The quote changed since it was read; read it again and change it by its digest")
    rows, total = build(db, tenant_id, body)
    quote.title, quote.cover_note, quote.currency, quote.total_minor = body.title, body.cover_note, body.currency, total
    quote.line_version += 1
    quote.digest = terms_digest({"tenant_id": tenant_id, "client_id": quote.client_id}, body, rows)
    quote.updated_at = clock(db)
    # The new version number stands first, then its lines.
    db.flush()
    for row in rows:
        row.quote_id, row.version = quote.id, quote.line_version
    db.add_all(rows)
    db.flush()
    audit(db, user, "commercial.quote_changed", quote, base_digest=body.base_digest, line_version=quote.line_version, total_minor=total)
    result = view(db, quote)
    db.commit()
    return result


@router.post("/quotes/{quote_id}/send")
def send_quote(tenant_id: str, quote_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    quote = fetch(db, membership, quote_id, lock=True)
    if quote.state != "draft":
        raise HTTPException(409, "Only a draft quote is sent")
    if len(lines_of(db, quote)) < 2:
        raise HTTPException(422, "A quote is sent with two lines at least")
    now = clock(db)
    quote.state, quote.sent_at, quote.updated_at = "sent", now, now
    db.flush()
    audit(db, user, "commercial.quote_sent", quote, digest=quote.digest)
    result = view(db, quote)
    db.commit()
    return result


@router.post("/quotes/{quote_id}/withdraw")
def withdraw_quote(tenant_id: str, quote_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    quote = fetch(db, membership, quote_id, lock=True)
    if quote.state not in ("draft", "sent"):
        raise HTTPException(409, "Only a draft or a sent quote is withdrawn")
    now = clock(db)
    quote.state, quote.closed_at, quote.updated_at = "withdrawn", now, now
    db.flush()
    audit(db, user, "commercial.quote_withdrawn", quote, digest=quote.digest)
    result = view(db, quote)
    db.commit()
    return result


# --- the client's order and the statement of work ---------------------------------------------------------------------------
@router.post("/quotes/{quote_id}/decline")
def decline_quote(tenant_id: str, quote_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role != "client_viewer":
        raise HTTPException(403, "Only a contact of the client declines a quote")
    quote = fetch(db, membership, quote_id)
    if quote.state != "sent":
        raise HTTPException(409, "Only a sent quote is declined")
    now = clock(db)
    quote.state, quote.closed_at, quote.updated_at = "declined", now, now
    try:
        db.flush()
    except DBAPIError:
        # Another request moved the quote first (the trigger keeps the transitions); this one has to read again.
        db.rollback()
        raise HTTPException(409, "The quote changed; read it again") from None
    result = view(db, quote)
    db.commit()
    return result


@router.post("/quotes/{quote_id}/orders")
def place_order(tenant_id: str, quote_id: str, body: OrderIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role != "client_viewer":
        raise HTTPException(403, "Only a contact of the client orders")
    quote = fetch(db, membership, quote_id)
    existing = order_of(db, quote)
    if existing:
        if (existing.digest, existing.ordered_by, existing.po_reference) != (body.digest, user.id, body.po_reference):
            raise HTTPException(409, "This quote already carries its order; send the digest of the quote and the same order to read it again")
        # The same order sent again gives the same record.
        result = order_view(db, existing, quote)
        db.commit()
        return result
    if quote.state != "sent":
        raise HTTPException(409, "Only a sent quote takes an order")
    if body.digest != quote.digest:
        raise HTTPException(409, "The quote read is not the sent one; read it again and name its digest")
    order = Order(id=new_id(), tenant_id=tenant_id, quote_id=quote.id, digest=quote.digest, po_reference=body.po_reference, total_minor=quote.total_minor,
                  currency=quote.currency, ordered_by=user.id, created_at=clock(db))
    # The order names the quote as it was sent; the database checks the signer, the client and the digest again.
    db.add(order)
    try:
        db.flush()
        now = clock(db)
        quote.state, quote.closed_at, quote.updated_at = "ordered", now, now
        db.flush()
    except (IntegrityError, DBAPIError):
        # Another order reached this quote first, or the quote moved on: nothing is kept of this request.
        db.rollback()
        raise HTTPException(409, "This quote already carries its order or is no longer sent") from None
    result = order_view(db, order, quote)
    db.commit()
    return JSONResponse(status_code=201, content=result)


@router.post("/orders/{order_id}/statement")
def write_statement(tenant_id: str, order_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The statement of work of an order, written by a staff member on the closed commercial line: price and scope come from the
    quote as it was ordered. Sending it again gives the same statement of work; the quote is held while it is written, so one
    order gets one statement of work whoever sends the request."""
    membership = require_tenant(db, user, tenant_id, "editor")
    order = db.scalar(select(Order).where(Order.tenant_id == tenant_id, Order.id == order_id))
    if not order:
        raise HTTPException(404, NOT_FOUND)
    quote = fetch(db, membership, order.quote_id, lock=True)
    if quote.digest != order.digest or order_of(db, quote).id != order.id:
        raise HTTPException(409, "The order does not belong to this quote as it was sent")
    existing = statement_of(db, order)
    if existing:
        result = statement_view(db, existing)
        db.commit()
        return result
    lines = lines_of(db, quote)
    body = Statement(client_id=quote.client_id, title=quote.title, request_key=ORDER_KEY + order.id, scope=statement_scope(quote, priced(lines), order.total_minor),
                     price_amount=Decimal(order.total_minor) / 100, currency=order.currency)
    audit(db, user, "commercial.order_statement", order, quote_id=quote.id, total_minor=order.total_minor)
    # The event above is written with the statement of work: the route of AD-07 flushes and commits this session.
    return JSONResponse(status_code=201, content=create_sow(tenant_id=tenant_id, body=body, user=user, db=db))
