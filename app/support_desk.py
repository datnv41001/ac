"""Support desk (module SAA-09): a reported incident gets an owner, SLA due times and recovery conditions that must be confirmed
before the incident is resolved.

Staff of a tenant see every incident of the tenant; a client contact sees and reports incidents of their own client only.
The database repeats the rules for SQL writers on PostgreSQL: the scope in the row policies, the state transitions in a trigger."""

import hashlib
import json
from datetime import timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import children, get_db
from .models import AuditEvent, Brand, Client, Membership, User, new_id, utcnow
from .security import current_user, require_tenant
from .support_models import SupportCondition as Condition
from .support_models import SupportEvent as Event
from .support_models import SupportIncident as Incident

router = APIRouter(prefix="/api/tenants/{tenant_id}/support/incidents", tags=["Support desk"])

POLICY = "sandbox-sla/1"
# Minutes to acknowledge and to recover, by severity. Sandbox defaults (AD-06): no SLA is committed to a customer yet.
SLA = {"p1": (30, 240), "p2": (240, 1440), "p3": (1440, 4320)}
ADMIN, STAFF = ("admin", "owner"), ("editor", "admin", "owner")


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_key: str = Field(min_length=8, max_length=96)
    title: str = Field(min_length=1, max_length=160, pattern=r"\S")
    detail: str = Field(min_length=1, max_length=4000, pattern=r"\S")
    kind: Literal["outage", "security", "data_loss", "access", "quality", "billing", "other"]
    severity: Literal["p1", "p2", "p3"]
    client_id: str | None = Field(default=None, min_length=36, max_length=36)
    brand_id: str | None = Field(default=None, min_length=36, max_length=36)


class Owner(BaseModel):
    model_config = ConfigDict(extra="forbid")
    owner_id: str = Field(min_length=36, max_length=36)


class Requirement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    requirement: str = Field(min_length=1, max_length=400, pattern=r"\S")


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str = Field(min_length=1, max_length=400, pattern=r"\S")


def policy_for(severity):
    """The limits of one severity, stored on the incident when it is reported so that a later policy change rewrites no history."""
    acknowledge, recover = SLA[severity]
    return {"policy": POLICY, "acknowledge_minutes": acknowledge, "recover_minutes": recover}


def utc(value):
    """A datetime with a zone: SQLite hands back the UTC values it stored without one."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def stamp(value):
    return None if value is None else utc(value).isoformat()


def sla_view(incident, now):
    """Where the incident stands against its two limits at `now`; a resolved incident is judged by its resolution time."""
    acknowledge, recover = (timedelta(minutes=incident.sla[key]) for key in ("acknowledge_minutes", "recover_minutes"))
    opened = utc(incident.created_at)
    if incident.resolved_at:
        state = "resolved_within" if utc(incident.resolved_at) <= opened + recover else "resolved_late"
    elif utc(now) > opened + recover:
        state = "recovery_overdue"
    elif incident.acknowledged_at is None and utc(now) > opened + acknowledge:
        state = "acknowledgement_overdue"
    else:
        state = "within"
    return incident.sla | {"acknowledge_due_at": stamp(opened + acknowledge), "recover_due_at": stamp(opened + recover), "state": state}


def clock(db):
    return db.scalar(text("SELECT clock_timestamp()")) if db.get_bind().dialect.name == "postgresql" else utcnow()


def visible(membership):
    """Every incident of the tenant for staff, those of the member's own client for a client contact."""
    stmt = select(Incident).where(Incident.tenant_id == membership.tenant_id)
    return stmt if membership.role != "client_viewer" else stmt.where(Incident.client_id == membership.client_id)


def fetch(db, membership, incident_id):
    """One visible incident, or 404 as for an id that exists nowhere. The row is held until commit, so the history of an
    incident is numbered by one writer at a time."""
    stmt = visible(membership).where(Incident.id == incident_id)
    incident = db.scalar(stmt.with_for_update() if db.get_bind().dialect.name == "postgresql" else stmt)
    if not incident:
        raise HTTPException(404, "Resource not found")
    return incident


def record(db, incident, actor, kind, *, note=None, ref=None):
    """Append one entry to the numbered history of an incident."""
    seq = (db.scalar(select(func.max(Event.seq)).where(Event.tenant_id == incident.tenant_id, Event.incident_id == incident.id)) or 0) + 1
    db.add(Event(id=new_id(), tenant_id=incident.tenant_id, incident_id=incident.id, seq=seq, actor_id=actor, kind=kind, note=note, ref=ref, created_at=clock(db)))
    db.flush()


def audit(db, membership, user, event, incident, **details):
    """Staff actions reach the audit trail; its insert policy takes staff roles only."""
    if membership.role in STAFF:
        db.add(AuditEvent(tenant_id=incident.tenant_id, user_id=user.id, event=event, subject_id=incident.id, details=details))


def view(db, incident):
    return views(db, [incident])[0]


def views(db, incidents):
    conditions, events = (children(db, table.incident_id, incidents, table.seq) for table in (Condition, Event))
    now = clock(db)  # the whole list is judged at one moment
    return [_view(incident, conditions[incident.id], events[incident.id], now) for incident in incidents]


def _view(incident, conditions, events, now):
    proven = {event.ref: event for event in events if event.kind == "condition_confirmed"}
    return {
        "id": incident.id, "tenant_id": incident.tenant_id, "client_id": incident.client_id, "brand_id": incident.brand_id,
        "reporter_id": incident.reporter_id, "owner_id": incident.owner_id, "kind": incident.kind, "severity": incident.severity,
        "status": incident.status, "title": incident.title, "detail": incident.detail,
        "created_at": stamp(incident.created_at), "acknowledged_at": stamp(incident.acknowledged_at), "resolved_at": stamp(incident.resolved_at),
        "sla": sla_view(incident, now),
        "conditions": [
            {"id": condition.id, "seq": condition.seq, "requirement": condition.requirement, "author_id": condition.author_id, "created_at": stamp(condition.created_at),
             "confirmed_by": proven[condition.id].actor_id if condition.id in proven else None,
             "confirmed_at": stamp(proven[condition.id].created_at) if condition.id in proven else None,
             "note": proven[condition.id].note if condition.id in proven else None}
            for condition in conditions],
        "events": [
            {"id": event.id, "seq": event.seq, "actor_id": event.actor_id, "kind": event.kind, "note": event.note, "ref": event.ref, "created_at": stamp(event.created_at)}
            for event in events],
    }


def scope_of(db, membership, body):
    """The client and brand a report belongs to. Staff name a client, a brand (which brings its client) or neither for the
    whole tenant. A client contact reports for their own client and names no brand: they read no brand row (the policy of
    `brands` is staff only), so nothing could tell their brand from another client's. An id outside the caller's scope, or one
    the caller cannot check, reads as not found."""
    if membership.role == "client_viewer":
        if body.client_id not in (None, membership.client_id) or body.brand_id is not None:
            raise HTTPException(404, "Resource not found")
        return membership.client_id, None
    client_id = body.client_id
    if body.brand_id is not None:
        brand = db.get(Brand, body.brand_id)
        if not brand or brand.tenant_id != membership.tenant_id or (client_id is not None and brand.client_id != client_id):
            raise HTTPException(404, "Resource not found")
        client_id = brand.client_id
    elif client_id is not None:
        client = db.get(Client, client_id)
        if not client or client.tenant_id != membership.tenant_id:
            raise HTTPException(404, "Resource not found")
    return client_id, body.brand_id


@router.get("")
def list_incidents(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return views(db, db.scalars(visible(membership).order_by(Incident.created_at.desc(), Incident.id)).all())


@router.post("", status_code=201)
def report_incident(tenant_id: str, body: Report, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    client_id, brand_id = scope_of(db, membership, body)
    fingerprint = hashlib.sha256(json.dumps([body.title, body.detail, body.kind, body.severity, client_id, brand_id], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(visible(membership).where(Incident.reporter_id == user.id, Incident.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different report")
        return view(db, prior)
    incident = Incident(
        id=new_id(), tenant_id=tenant_id, client_id=client_id, brand_id=brand_id, reporter_id=user.id, owner_id=None,
        request_key=body.request_key, request_digest=fingerprint, kind=body.kind, severity=body.severity, status="open",
        title=body.title, detail=body.detail, sla=policy_for(body.severity), created_at=clock(db), acknowledged_at=None, resolved_at=None)
    db.add(incident)
    try:
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first one is the report.
        db.rollback()
        raise HTTPException(409, "The report was already recorded") from None
    record(db, incident, user.id, "reported")
    audit(db, membership, user, "support.incident_reported", incident, kind=incident.kind, severity=incident.severity)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, incident)
    db.commit()
    return result


@router.get("/{incident_id}")
def read_incident(tenant_id: str, incident_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return view(db, fetch(db, membership, incident_id))


@router.post("/{incident_id}/owner")
def name_owner(tenant_id: str, incident_id: str, body: Owner, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "admin")
    incident = fetch(db, membership, incident_id)
    if incident.status == "resolved":
        raise HTTPException(409, "A resolved incident is final")
    owner = db.get(Membership, {"tenant_id": tenant_id, "user_id": body.owner_id})
    if not owner or owner.role not in STAFF:
        raise HTTPException(404, "Resource not found")
    incident.owner_id = owner.user_id
    db.flush()
    record(db, incident, user.id, "owner_assigned")
    audit(db, membership, user, "support.incident_owner_assigned", incident, owner_id=owner.user_id)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, incident)
    db.commit()
    return result


@router.post("/{incident_id}/acknowledge")
def acknowledge(tenant_id: str, incident_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    incident = fetch(db, membership, incident_id)
    if incident.owner_id != user.id:
        raise HTTPException(403, "Only the owner acknowledges an incident")
    if incident.status != "open":
        raise HTTPException(409, "The incident was already acknowledged")
    incident.status, incident.acknowledged_at = "acknowledged", clock(db)
    db.flush()
    record(db, incident, user.id, "acknowledged")
    audit(db, membership, user, "support.incident_acknowledged", incident)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, incident)
    db.commit()
    return result


@router.post("/{incident_id}/conditions", status_code=201)
def add_condition(tenant_id: str, incident_id: str, body: Requirement, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    incident = fetch(db, membership, incident_id)
    if incident.status == "resolved":
        raise HTTPException(409, "A resolved incident is final")
    if membership.role not in ADMIN and incident.owner_id != user.id:
        raise HTTPException(403, "Only the owner or an administrator states a recovery condition")
    seq = (db.scalar(select(func.max(Condition.seq)).where(Condition.tenant_id == incident.tenant_id, Condition.incident_id == incident.id)) or 0) + 1
    condition = Condition(id=new_id(), tenant_id=incident.tenant_id, incident_id=incident.id, seq=seq, requirement=body.requirement, author_id=user.id, created_at=clock(db))
    db.add(condition)
    db.flush()
    record(db, incident, user.id, "condition_added", ref=condition.id)
    audit(db, membership, user, "support.incident_condition_added", incident, condition_id=condition.id)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, incident)
    db.commit()
    return result


@router.post("/{incident_id}/conditions/{condition_id}/confirmation")
def confirm_condition(tenant_id: str, incident_id: str, condition_id: str, body: Note, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    incident = fetch(db, membership, incident_id)
    condition = db.scalar(select(Condition).where(Condition.tenant_id == incident.tenant_id, Condition.incident_id == incident.id, Condition.id == condition_id))
    if not condition:
        raise HTTPException(404, "Resource not found")
    if membership.role not in ADMIN and incident.reporter_id != user.id:
        raise HTTPException(403, "Only the reporter or an administrator confirms a recovery condition")
    if incident.status == "resolved":
        raise HTTPException(409, "A resolved incident is final")
    try:
        record(db, incident, user.id, "condition_confirmed", note=body.note, ref=condition.id)
    except IntegrityError:
        # The unique confirmation of this condition already exists.
        db.rollback()
        raise HTTPException(409, "The recovery condition is already confirmed") from None
    audit(db, membership, user, "support.incident_condition_confirmed", incident, condition_id=condition.id)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, incident)
    db.commit()
    return result


@router.post("/{incident_id}/resolution")
def resolve(tenant_id: str, incident_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    incident = fetch(db, membership, incident_id)
    if incident.owner_id != user.id:
        raise HTTPException(403, "Only the owner resolves an incident")
    if incident.status == "resolved":
        raise HTTPException(409, "A resolved incident is final")
    if incident.status != "acknowledged":
        raise HTTPException(409, "Acknowledge the incident before resolving it")
    conditions = db.scalars(select(Condition.id).where(Condition.tenant_id == incident.tenant_id, Condition.incident_id == incident.id)).all()
    proven = set(db.scalars(select(Event.ref).where(Event.tenant_id == incident.tenant_id, Event.incident_id == incident.id, Event.kind == "condition_confirmed")))
    if not conditions:
        raise HTTPException(409, "State at least one recovery condition before resolving")
    if set(conditions) - proven:
        raise HTTPException(409, f"Waiting for the confirmation of {len(set(conditions) - proven)} recovery condition(s)")
    incident.status, incident.resolved_at = "resolved", clock(db)
    db.flush()
    record(db, incident, user.id, "resolved")
    audit(db, membership, user, "support.incident_resolved", incident)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, incident)
    db.commit()
    return result
