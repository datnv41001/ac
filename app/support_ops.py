"""Support operations (module SAA-09, AD-57 part one): help center articles, support tickets with sequential replies (hiding
staff_only notes from client contacts at both API and RLS) and idempotent escalation into AD-06 incidents."""

import hashlib
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .database import children, get_db
from .models import AuditEvent, Client, Membership, User, new_id
from .security import current_user, require_tenant
from .support_desk import STAFF, clock, policy_for, record as record_incident_event, stamp, view as incident_view
from .support_models import SupportIncident as Incident
from .support_ops_models import SupportArticle as Article
from .support_ops_models import SupportTicket as Ticket
from .support_ops_models import SupportTicketReply as Reply
from .text_search import matches

router = APIRouter(prefix="/api/tenants/{tenant_id}/support", tags=["Support operations"])
NOT_FOUND = "Resource not found"
SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class NewArticle(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    slug: str = Field(min_length=1, max_length=80, pattern=SLUG_PATTERN)
    category: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=160)
    body: str = Field(min_length=1, max_length=8000)
    audience: Literal["staff_only", "client_visible"] = "client_visible"


class UpdateArticle(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    category: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=160)
    body: str = Field(min_length=1, max_length=8000)
    audience: Literal["staff_only", "client_visible"]
    expected_version: int = Field(ge=1)


class NewTicket(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    request_key: str = Field(min_length=8, max_length=96)
    title: str = Field(min_length=1, max_length=160)
    detail: str = Field(min_length=1, max_length=4000)
    priority: Literal["low", "normal", "high"] = "normal"
    client_id: str | None = Field(default=None, min_length=36, max_length=36)


class AssignTicket(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    assignee_id: str = Field(min_length=36, max_length=36)


class NewReply(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    request_key: str = Field(min_length=8, max_length=96)
    body: str = Field(min_length=1, max_length=4000)
    visibility: Literal["public", "staff_only"] = "public"


class EscalateTicket(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["outage", "security", "data_loss", "access", "quality", "billing", "other"]
    severity: Literal["p1", "p2", "p3"]


def audit(db, membership, user, event, subject, **details):
    if membership.role in STAFF:
        db.add(AuditEvent(tenant_id=subject.tenant_id, user_id=user.id, event=event, subject_id=subject.id, details=details))


def visible_articles(membership):
    stmt = select(Article).where(Article.tenant_id == membership.tenant_id)
    if membership.role == "client_viewer":
        stmt = stmt.where(Article.state == "published", Article.audience == "client_visible", Article.published_at.is_not(None))
    return stmt


def fetch_article(db, membership, article_id, lock=False):
    stmt = visible_articles(membership).where(Article.id == article_id)
    row = db.scalar(stmt.with_for_update() if lock and db.get_bind().dialect.name == "postgresql" else stmt)
    if not row:
        raise HTTPException(404, NOT_FOUND)
    return row


def article_view(a):
    return {
        "id": a.id, "tenant_id": a.tenant_id, "slug": a.slug, "category": a.category, "title": a.title, "body": a.body,
        "audience": a.audience, "state": a.state, "version": a.version, "author_id": a.author_id, "updated_by": a.updated_by,
        "created_at": stamp(a.created_at), "updated_at": stamp(a.updated_at),
        "published_at": stamp(a.published_at), "archived_at": stamp(a.archived_at),
    }


def visible_tickets(membership):
    stmt = select(Ticket).where(Ticket.tenant_id == membership.tenant_id)
    return stmt if membership.role != "client_viewer" else stmt.where(Ticket.client_id == membership.client_id)


def fetch_ticket(db, membership, ticket_id, lock=False):
    stmt = visible_tickets(membership).where(Ticket.id == ticket_id)
    row = db.scalar(stmt.with_for_update() if lock and db.get_bind().dialect.name == "postgresql" else stmt)
    if not row:
        raise HTTPException(404, NOT_FOUND)
    return row


def reply_view(r):
    return {
        "id": r.id, "tenant_id": r.tenant_id, "ticket_id": r.ticket_id, "seq": r.seq, "author_id": r.author_id,
        "visibility": r.visibility, "body": r.body, "created_at": stamp(r.created_at),
    }


def ticket_view(db, membership, t):
    return ticket_views(db, membership, [t])[0]


def ticket_views(db, membership, tickets):
    shown = [Reply.visibility == "public"] if membership.role == "client_viewer" else []
    replies = children(db, Reply.ticket_id, tickets, Reply.seq, where=shown)
    return [_ticket_view(t, replies[t.id]) for t in tickets]


def _ticket_view(t, replies):
    return {
        "id": t.id, "tenant_id": t.tenant_id, "client_id": t.client_id, "reporter_id": t.reporter_id,
        "assignee_id": t.assignee_id, "escalated_incident_id": t.escalated_incident_id, "priority": t.priority,
        "status": t.status, "title": t.title, "detail": t.detail,
        "created_at": stamp(t.created_at), "updated_at": stamp(t.updated_at),
        "resolved_at": stamp(t.resolved_at), "closed_at": stamp(t.closed_at),
        "replies": [reply_view(r) for r in replies],
    }


def ticket_client_scope(db, membership, body):
    if membership.role == "client_viewer":
        if body.client_id not in (None, membership.client_id):
            raise HTTPException(404, NOT_FOUND)
        return membership.client_id
    if body.client_id is not None:
        client = db.get(Client, body.client_id)
        if not client or client.tenant_id != membership.tenant_id:
            raise HTTPException(404, NOT_FOUND)
    return body.client_id


@router.get("/articles")
def list_articles(
    tenant_id: str,
    category: str | None = Query(default=None, max_length=40),
    state: Literal["draft", "published", "archived"] | None = Query(default=None),
    q: str | None = Query(default=None, max_length=120),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    membership = require_tenant(db, user, tenant_id)
    stmt = visible_articles(membership)
    if category:
        stmt = stmt.where(Article.category == category.strip())
    if state and membership.role != "client_viewer":
        stmt = stmt.where(Article.state == state)
    if q and q.strip():
        stmt = stmt.where(matches(db, stmt, [Article.title, Article.body, Article.slug], q))
    rows = db.scalars(stmt.order_by(Article.updated_at.desc(), Article.id)).all()
    return [article_view(a) for a in rows]


@router.post("/articles", status_code=201)
def create_article(tenant_id: str, body: NewArticle, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    now = clock(db)
    art = Article(
        id=new_id(), tenant_id=tenant_id, slug=body.slug, category=body.category, title=body.title, body=body.body,
        audience=body.audience, state="draft", version=1, author_id=user.id, updated_by=user.id,
        created_at=now, updated_at=now, published_at=None, archived_at=None,
    )
    try:
        db.add(art)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An article with this slug already exists") from None
    audit(db, membership, user, "support.article_created", art, slug=art.slug, audience=art.audience)
    result = article_view(art)
    db.commit()
    return result


@router.get("/articles/{article_id}")
def read_article(tenant_id: str, article_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return article_view(fetch_article(db, membership, article_id))


@router.put("/articles/{article_id}")
def update_article(tenant_id: str, article_id: str, body: UpdateArticle, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    art = fetch_article(db, membership, article_id, lock=True)
    if art.state == "archived":
        raise HTTPException(409, "An archived article is final")
    if body.expected_version != art.version:
        raise HTTPException(409, "The article changed since it was read; read it again")
    art.category, art.title, art.body, art.audience = body.category, body.title, body.body, body.audience
    art.version += 1
    art.updated_by = user.id
    art.updated_at = clock(db)
    db.flush()
    audit(db, membership, user, "support.article_updated", art, version=art.version, audience=art.audience)
    result = article_view(art)
    db.commit()
    return result


@router.post("/articles/{article_id}/publish")
def publish_article(tenant_id: str, article_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    art = fetch_article(db, membership, article_id, lock=True)
    if art.state != "draft":
        raise HTTPException(409, "Only a draft article can be published")
    now = clock(db)
    art.state, art.published_at, art.updated_at, art.updated_by = "published", now, now, user.id
    art.version += 1
    db.flush()
    audit(db, membership, user, "support.article_published", art, version=art.version, audience=art.audience)
    result = article_view(art)
    db.commit()
    return result


@router.post("/articles/{article_id}/archive")
def archive_article(tenant_id: str, article_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    art = fetch_article(db, membership, article_id, lock=True)
    if art.state == "archived":
        raise HTTPException(409, "The article is already archived")
    now = clock(db)
    art.state, art.archived_at, art.updated_at, art.updated_by = "archived", now, now, user.id
    art.version += 1
    db.flush()
    audit(db, membership, user, "support.article_archived", art, version=art.version)
    result = article_view(art)
    db.commit()
    return result


@router.get("/tickets")
def list_tickets(
    tenant_id: str,
    status: Literal["open", "in_progress", "resolved", "closed"] | None = Query(default=None),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    membership = require_tenant(db, user, tenant_id)
    stmt = visible_tickets(membership)
    if status:
        stmt = stmt.where(Ticket.status == status)
    rows = db.scalars(stmt.order_by(Ticket.created_at.desc(), Ticket.id)).all()
    return ticket_views(db, membership, rows)


@router.post("/tickets", status_code=201)
def create_ticket(tenant_id: str, body: NewTicket, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role == "viewer":
        raise HTTPException(403, "Viewers cannot open support tickets")
    client_id = ticket_client_scope(db, membership, body)
    fp = hashlib.sha256(json.dumps([body.title, body.detail, body.priority, client_id], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(visible_tickets(membership).where(Ticket.reporter_id == user.id, Ticket.request_key == body.request_key))
    if prior:
        if prior.request_digest != fp:
            raise HTTPException(409, "The request key was already used for a different ticket")
        result = ticket_view(db, membership, prior)
        db.commit()
        return result
    now = clock(db)
    ticket = Ticket(
        id=new_id(), tenant_id=tenant_id, client_id=client_id, reporter_id=user.id, assignee_id=None,
        escalated_incident_id=None, request_key=body.request_key, request_digest=fp, priority=body.priority,
        status="open", title=body.title, detail=body.detail, created_at=now, updated_at=now, resolved_at=None, closed_at=None,
    )
    try:
        db.add(ticket)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "The ticket was already recorded") from None
    audit(db, membership, user, "support.ticket_created", ticket, priority=ticket.priority)
    result = ticket_view(db, membership, ticket)
    db.commit()
    return result


@router.get("/tickets/{ticket_id}")
def read_ticket(tenant_id: str, ticket_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return ticket_view(db, membership, fetch_ticket(db, membership, ticket_id))


@router.post("/tickets/{ticket_id}/assign")
def assign_ticket(tenant_id: str, ticket_id: str, body: AssignTicket, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    ticket = fetch_ticket(db, membership, ticket_id, lock=True)
    if ticket.status == "closed":
        raise HTTPException(409, "A closed ticket is final")
    assignee = db.get(Membership, {"tenant_id": tenant_id, "user_id": body.assignee_id})
    if not assignee or assignee.role not in STAFF:
        raise HTTPException(404, NOT_FOUND)
    ticket.assignee_id = assignee.user_id
    ticket.updated_at = clock(db)
    db.flush()
    audit(db, membership, user, "support.ticket_assigned", ticket, assignee_id=assignee.user_id)
    result = ticket_view(db, membership, ticket)
    db.commit()
    return result


@router.post("/tickets/{ticket_id}/replies", status_code=201)
def add_reply(tenant_id: str, ticket_id: str, body: NewReply, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role == "viewer":
        raise HTTPException(403, "Viewers cannot reply to support tickets")
    if membership.role == "client_viewer" and body.visibility != "public":
        raise HTTPException(403, "Client contacts can only post public replies")
    # Do not hold FOR UPDATE on the parent ticket when inserting a child reply (avoids FK FOR KEY SHARE contention).
    ticket = fetch_ticket(db, membership, ticket_id)
    if ticket.status == "closed":
        raise HTTPException(409, "A closed ticket accepts no more replies")
    fp = hashlib.sha256(json.dumps([ticket.id, body.visibility, body.body], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(Reply).where(Reply.tenant_id == tenant_id, Reply.ticket_id == ticket.id,
                                          Reply.author_id == user.id, Reply.request_key == body.request_key))
    if prior:
        if prior.request_digest != fp:
            raise HTTPException(409, "The request key was already used for a different reply")
        result = reply_view(prior)
        db.commit()
        return result
    next_seq = (db.scalar(select(func.max(Reply.seq)).where(Reply.tenant_id == tenant_id, Reply.ticket_id == ticket.id)) or 0) + 1
    now = clock(db)
    reply = Reply(
        id=new_id(), tenant_id=tenant_id, ticket_id=ticket.id, seq=next_seq, author_id=user.id,
        visibility=body.visibility, body=body.body, request_key=body.request_key, request_digest=fp, created_at=now,
    )
    try:
        db.add(reply)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "The reply collided with a concurrent write; try again") from None
    audit(db, membership, user, "support.ticket_replied", ticket, reply_id=reply.id, seq=reply.seq, visibility=reply.visibility)
    result = reply_view(reply)
    db.commit()
    return result


@router.post("/tickets/{ticket_id}/start")
def start_ticket(tenant_id: str, ticket_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    ticket = fetch_ticket(db, membership, ticket_id, lock=True)
    if ticket.status != "open":
        raise HTTPException(409, "Only an open ticket can be started")
    ticket.status = "in_progress"
    ticket.updated_at = clock(db)
    db.flush()
    audit(db, membership, user, "support.ticket_started", ticket)
    result = ticket_view(db, membership, ticket)
    db.commit()
    return result


@router.post("/tickets/{ticket_id}/resolve")
def resolve_ticket(tenant_id: str, ticket_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    ticket = fetch_ticket(db, membership, ticket_id, lock=True)
    if ticket.status not in ("open", "in_progress"):
        raise HTTPException(409, "Only an open or in-progress ticket can be resolved")
    now = clock(db)
    ticket.status, ticket.resolved_at, ticket.updated_at = "resolved", now, now
    db.flush()
    audit(db, membership, user, "support.ticket_resolved", ticket)
    result = ticket_view(db, membership, ticket)
    db.commit()
    return result


@router.post("/tickets/{ticket_id}/reopen")
def reopen_ticket(tenant_id: str, ticket_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role == "viewer":
        raise HTTPException(403, "Viewers cannot reopen support tickets")
    ticket = fetch_ticket(db, membership, ticket_id)
    if ticket.status != "resolved":
        raise HTTPException(409, "Only a resolved ticket can be reopened")
    ticket.status, ticket.resolved_at, ticket.updated_at = "in_progress", None, clock(db)
    try:
        db.flush()
    except DBAPIError:
        db.rollback()
        raise HTTPException(409, "The ticket changed; read it again") from None
    audit(db, membership, user, "support.ticket_reopened", ticket)
    result = ticket_view(db, membership, ticket)
    db.commit()
    return result


@router.post("/tickets/{ticket_id}/close")
def close_ticket(tenant_id: str, ticket_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    ticket = fetch_ticket(db, membership, ticket_id, lock=True)
    if ticket.status != "resolved":
        raise HTTPException(409, "Only a resolved ticket can be closed")
    now = clock(db)
    ticket.status, ticket.closed_at, ticket.updated_at = "closed", now, now
    db.flush()
    audit(db, membership, user, "support.ticket_closed", ticket)
    result = ticket_view(db, membership, ticket)
    db.commit()
    return result


@router.post("/tickets/{ticket_id}/escalate", status_code=201)
def escalate_ticket(tenant_id: str, ticket_id: str, body: EscalateTicket, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    ticket = fetch_ticket(db, membership, ticket_id)
    if ticket.status == "closed":
        raise HTTPException(409, "A closed ticket cannot be escalated")
    if ticket.escalated_incident_id is not None:
        existing = db.scalar(select(Incident).where(Incident.tenant_id == tenant_id, Incident.id == ticket.escalated_incident_id))
        if not existing:
            raise HTTPException(409, "Escalated incident link could not be verified")
        if existing.kind != body.kind or existing.severity != body.severity:
            raise HTTPException(409, "The ticket was already escalated with a different kind or severity")
        payload = {"ticket": ticket_view(db, membership, ticket), "incident": incident_view(db, existing)}
        db.commit()
        return JSONResponse(status_code=200, content=payload)
    req_key = f"ticket:{ticket.id}"
    fp = hashlib.sha256(json.dumps([ticket.title, ticket.detail, body.kind, body.severity, ticket.client_id, None], ensure_ascii=False).encode()).hexdigest()
    now = clock(db)
    incident = Incident(
        id=new_id(), tenant_id=tenant_id, client_id=ticket.client_id, brand_id=None, reporter_id=user.id, owner_id=None,
        request_key=req_key, request_digest=fp, kind=body.kind, severity=body.severity, status="open",
        title=ticket.title, detail=ticket.detail, sla=policy_for(body.severity), created_at=now, acknowledged_at=None, resolved_at=None,
    )
    try:
        db.add(incident)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "The ticket was already escalated") from None
    record_incident_event(db, incident, user.id, "reported")
    ticket.escalated_incident_id = incident.id
    ticket.updated_at = now
    db.flush()
    audit(db, membership, user, "support.incident_reported", incident, kind=incident.kind, severity=incident.severity, ticket_id=ticket.id)
    audit(db, membership, user, "support.ticket_escalated", ticket, incident_id=incident.id, kind=body.kind, severity=body.severity)
    payload = {"ticket": ticket_view(db, membership, ticket), "incident": incident_view(db, incident)}
    db.commit()
    return payload
