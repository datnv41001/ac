"""The webhook receiver (AD-56; charter AIO-11 with AIO-05): an event a provider signs is recorded once with one effect.

Only the owner of a tenant creates and revokes an endpoint; the signing secret is shown when the endpoint is created and never
again. A provider delivers to `POST /api/webhooks/{provider}` with the endpoint id, a timestamp and an HMAC-SHA256 over
«timestamp.raw body» in three headers. A delivery that is sent again returns the answer of its first delivery and adds nothing;
a delivery that is refused, or whose body is not acceptable, records nothing. On PostgreSQL the database repeats the rules for
SQL writers: staff of the tenant read the endpoints, the events and the ledger, and only the receiver writes an event and its
effect. The receiver is a system actor whose transaction proof needs the key of the API, so a writer that holds only the
database login records nothing, and no member is ever named as the author of a delivery."""

import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictInt
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from .access import set_context
from .database import get_db
from .input_rules import problem
from .models import AuditEvent, User, new_id, utcnow
from .security import current_user, require_tenant, sign_actor
from .webhook_models import WebhookEffect as Effect
from .webhook_models import WebhookEndpoint as Endpoint
from .webhook_models import WebhookEvent as Received

manage = APIRouter(prefix="/api/tenants/{tenant_id}/webhooks", tags=["Webhooks"])
receiver = APIRouter(prefix="/api/webhooks", tags=["Webhooks"])

PROTOCOL = "amc-webhook/1"
RECEIVER = "webhook-receiver"
WINDOW = timedelta(minutes=5)
ENDPOINT_HEADER, TIMESTAMP_HEADER, SIGNATURE_HEADER = "X-AMC-Webhook-Endpoint", "X-AMC-Webhook-Timestamp", "X-AMC-Webhook-Signature"
# The fields of each kind of delivery, and the field that names what the effect is about.
FIELDS = {"spend": ("amount", "campaign_ref", "currency"), "post": ("channel", "post_ref"), "mail": ("mail_ref", "recipient_count"), "invoice": ("amount", "currency", "invoice_ref"),
          "payment": ("amount", "currency", "customer_ref", "invoice_ref", "payment_ref"),
          "refund": ("amount", "currency", "customer_ref", "invoice_ref", "payment_ref", "refund_ref")}
SUBJECT = {"spend": "campaign_ref", "post": "post_ref", "mail": "mail_ref", "invoice": "invoice_ref", "payment": "invoice_ref", "refund": "invoice_ref"}
# A payment or a refund is about an invoice: the ledger keeps it under that kind, and its detail names what happened.
ABOUT_AN_INVOICE = ("payment", "refund")
_REFERENCE = Field(default=None, min_length=1, max_length=200, pattern=r"\S")
# The reference of a payment provider is copied into the billing record, whose column takes 80 characters.
_PROVIDER_REFERENCE = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}$")
_NAMED = text("SELECT set_config('amc.webhook_endpoint',:endpoint,true)")


class NewEndpoint(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{1,39}$")


class Delivery(BaseModel):
    """What a provider may send: an id of its own, a kind and the fields of that kind; every other name is refused."""
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=200, pattern=r"\S")
    type: Literal["spend", "post", "mail", "invoice", "payment", "refund"]
    campaign_ref: str | None = _REFERENCE
    post_ref: str | None = _REFERENCE
    mail_ref: str | None = _REFERENCE
    invoice_ref: str | None = _REFERENCE
    customer_ref: str | None = _REFERENCE
    payment_ref: str | None = _PROVIDER_REFERENCE
    refund_ref: str | None = _PROVIDER_REFERENCE
    channel: str | None = Field(default=None, min_length=1, max_length=40, pattern=r"\S")
    amount: StrictInt | None = None
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    recipient_count: StrictInt | None = None


def utc(value):
    """A datetime with a zone: SQLite hands back the UTC values it stored without one."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def stamp(value):
    return None if value is None else utc(value).isoformat()


def clock(db):
    return db.scalar(text("SELECT clock_timestamp()")) if db.get_bind().dialect.name == "postgresql" else utcnow()


def signature(secret, timestamp, raw):
    return "sha256=" + hmac.new(secret.encode(), timestamp.encode() + b"." + raw, "sha256").hexdigest()


def refused():
    # One answer for every delivery that is not acceptable as a delivery: nothing tells whether an endpoint exists.
    raise HTTPException(401, "Webhook not accepted")


def not_acceptable():
    raise HTTPException(422, "The delivery is not acceptable")


def enter(db, endpoint_id, tenant=""):
    """The transaction of the receiver: the proof of the system actor and the endpoint it names. The proof lasts one
    transaction, so this runs again after a rollback; without it a transaction reads and writes nothing of this module."""
    set_context(db, actor=RECEIVER, tenant=tenant)
    if db.get_bind().dialect.name == "postgresql":
        sign_actor(db, RECEIVER)
        db.execute(_NAMED, {"endpoint": endpoint_id})


def effect_of(delivery):
    """The one effect of an acceptable delivery: (kind, subject, amount, currency, detail). A missing field, a field of
    another kind or a value that makes no sense makes the whole delivery not acceptable, and nothing is recorded."""
    data = delivery.model_dump()
    kind, data["id"] = data.pop("type"), None
    needed = FIELDS[kind]
    if {name for name, value in data.items() if value is not None} != set(needed):
        not_acceptable()
    if (("amount" in needed and data["amount"] <= 0) or ("recipient_count" in needed and data["recipient_count"] < 0)):
        not_acceptable()
    detail = {name: data[name] for name in needed if name not in ("amount", "currency", SUBJECT[kind])}
    if kind in ABOUT_AN_INVOICE:
        return "invoice", data[SUBJECT[kind]], data["amount"], data["currency"], detail | {"event": kind}
    return kind, data[SUBJECT[kind]], data.get("amount"), data.get("currency"), detail


def effect_view(effect):
    return {"id": effect.id, "kind": effect.kind, "subject": effect.subject, "amount": effect.amount, "currency": effect.currency, "detail": effect.detail}


def event_view(event, effect):
    return {"id": event.id, "endpoint_id": event.endpoint_id, "provider": event.provider, "provider_event_id": event.provider_event_id, "kind": event.kind,
            "received_at": stamp(event.created_at), "effect": effect_view(effect)}


def endpoint_view(endpoint, *, secret=None):
    """An endpoint as staff read it: never the secret, which is shown when the endpoint is created and never again."""
    view = {"id": endpoint.id, "tenant_id": endpoint.tenant_id, "provider": endpoint.provider, "created_by": endpoint.created_by,
            "created_at": stamp(endpoint.created_at), "revoked_at": stamp(endpoint.revoked_at), "revoked_by": endpoint.revoked_by}
    return view | {"secret": secret} if secret else view


def audit(db, user, event, endpoint, **details):
    """Staff actions reach the audit trail; its insert policy takes staff roles only. The secret is never among the details."""
    db.add(AuditEvent(tenant_id=endpoint.tenant_id, user_id=user.id, event=event, subject_id=endpoint.id, details=details))


def staff(membership):
    """Staff of the tenant read the endpoints and the events; a client contact reads none of them."""
    if membership.role == "client_viewer":
        raise HTTPException(404, "Resource not found")
    return membership


def fetch(db, tenant_id, endpoint_id):
    endpoint = db.scalar(select(Endpoint).where(Endpoint.tenant_id == tenant_id, Endpoint.id == endpoint_id))
    if not endpoint:
        raise HTTPException(404, "Resource not found")
    return endpoint


@manage.post("/endpoints", status_code=201)
def create_endpoint(tenant_id: str, body: NewEndpoint, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "owner")
    endpoint = Endpoint(id=new_id(), tenant_id=tenant_id, provider=body.provider, secret=secrets.token_hex(32), created_by=user.id, created_at=clock(db), revoked_at=None, revoked_by=None)
    db.add(endpoint)
    db.flush()
    audit(db, user, "webhook.endpoint_created", endpoint, provider=endpoint.provider)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = endpoint_view(endpoint, secret=endpoint.secret)
    db.commit()
    return result


@manage.get("/endpoints")
def list_endpoints(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(require_tenant(db, user, tenant_id))
    endpoints = db.scalars(select(Endpoint).where(Endpoint.tenant_id == tenant_id).order_by(Endpoint.created_at.desc(), Endpoint.id)).all()
    return [endpoint_view(endpoint) for endpoint in endpoints]


@manage.post("/endpoints/{endpoint_id}/revoke")
def revoke_endpoint(tenant_id: str, endpoint_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "owner")
    endpoint = fetch(db, tenant_id, endpoint_id)
    if endpoint.revoked_at is not None:
        raise HTTPException(409, "The endpoint is already revoked")
    endpoint.revoked_at, endpoint.revoked_by = clock(db), user.id
    db.flush()
    audit(db, user, "webhook.endpoint_revoked", endpoint, provider=endpoint.provider)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = endpoint_view(endpoint)
    db.commit()
    return result


@manage.get("/events")
def list_events(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(require_tenant(db, user, tenant_id))
    events = db.scalars(select(Received).where(Received.tenant_id == tenant_id).order_by(Received.created_at, Received.id)).all()
    effects = {effect.event_id: effect for effect in db.scalars(select(Effect).where(Effect.tenant_id == tenant_id))}
    return [event_view(event, effects[event.id]) for event in events]


def accept(db, provider, headers, raw):
    """One delivery: (status, answer). Everything that can refuse a delivery runs before the first write, so a refused
    delivery records nothing; the event and its one effect are written in the same transaction."""
    named, timestamp, given = (headers.get(name, "") for name in (ENDPOINT_HEADER, TIMESTAMP_HEADER, SIGNATURE_HEADER))
    if not named or not re.fullmatch("[0-9]{1,12}", timestamp) or not given.startswith("sha256="):
        refused()
    # The receiver has no tenant before this read: on PostgreSQL the row policy lets the signed receiver read the one row
    # with that id, and every other reader needs the tenant and a membership.
    enter(db, named)
    endpoint = db.scalar(select(Endpoint).where(Endpoint.id == named))
    if not endpoint or endpoint.provider != provider or endpoint.revoked_at is not None:
        refused()
    set_context(db, actor=RECEIVER, tenant=endpoint.tenant_id)
    endpoint_id, tenant_id = endpoint.id, endpoint.tenant_id
    # The signature covers the timestamp and the bytes as delivered, compared in constant time; the window keeps a delivery
    # that was intercepted from being accepted later.
    if not hmac.compare_digest(signature(endpoint.secret, timestamp, raw).encode(), given.encode()):
        refused()
    if abs(datetime.now(timezone.utc).timestamp() - int(timestamp)) > WINDOW.total_seconds():
        refused()
    try:
        delivery = Delivery.model_validate_json(raw)
    except ValueError:
        not_acceptable()
    if problem(delivery.model_dump()):
        not_acceptable()
    kind, subject, amount, currency, detail = effect_of(delivery)
    digest = hashlib.sha256(raw).hexdigest()
    prior = db.scalar(select(Received).where(Received.endpoint_id == endpoint.id, Received.provider_event_id == delivery.id))
    if prior and prior.body_digest != digest:
        raise HTTPException(409, "The event id was already used for a different delivery")
    if prior:
        # The answer is read in the transaction that holds the receiver's proof; a fresh transaction would read nothing.
        answer = prior.first_result
        db.commit()
        return 200, answer
    received_at = clock(db)
    # Two deliveries in a row can be handed the same instant by the clock, and the lists are ordered by this stamp: an event is
    # stamped after the newest one of its endpoint, so equal stamps cannot put a later arrival before an earlier one.
    newest = db.scalar(select(func.max(Received.created_at)).where(Received.endpoint_id == endpoint.id))
    if newest is not None and received_at <= utc(newest):
        received_at = utc(newest) + timedelta(microseconds=1)
    event = Received(id=new_id(), tenant_id=endpoint.tenant_id, endpoint_id=endpoint.id, provider=endpoint.provider, provider_event_id=delivery.id, kind=kind,
                     body_digest=digest, first_result=None, created_at=received_at)
    effect = Effect(id=new_id(), tenant_id=endpoint.tenant_id, endpoint_id=endpoint.id, event_id=event.id, kind=kind, subject=subject, amount=amount, currency=currency,
                    detail=detail, created_at=received_at)
    event.first_result = event_view(event, effect)
    db.add(event)
    try:
        # The event goes in first: the ledger row points at it, and the two are not linked in the ORM, so the order is ours to keep.
        db.flush()
    except IntegrityError:
        # The same delivery arrived twice at once; the first one is the event, and the transaction of this attempt is gone.
        # The endpoint is named by values read before the write: after the rollback its row is behind the policy again, and
        # the answer is read in the transaction that holds the proof, which lasts no longer than that.
        db.rollback()
        enter(db, endpoint_id, tenant_id)
        prior = db.scalar(select(Received).where(Received.endpoint_id == endpoint_id, Received.provider_event_id == delivery.id))
        if not prior or prior.body_digest != digest:
            db.rollback()
            raise HTTPException(409, "The event id was already used for a different delivery") from None
        answer = prior.first_result
        db.commit()
        return 200, answer
    db.add(effect)
    # A failure here rolls the whole transaction back, event included: a failed delivery records nothing.
    db.flush()
    result = event.first_result
    db.commit()
    return 201, result


@receiver.post("/{provider}", status_code=201)
async def receive(provider: str, request: Request, db: Session = Depends(get_db)) -> Response:
    """A delivery of a provider. The body is read as delivered, because the signature covers its exact bytes."""
    raw = await request.body()
    status, result = await run_in_threadpool(accept, db, provider, request.headers, raw)
    return Response(content=json.dumps(result), status_code=status, media_type="application/json")
