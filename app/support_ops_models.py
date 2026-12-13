"""Support operations (module SAA-09, AD-57 part one): help center articles, support tickets and sequential replies.
SQLite guards mirror the non-role rules of PostgreSQL triggers `support_article_step`, `support_ticket_step` and `support_reply_fixed`."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id


class SupportArticle(Base):
    __tablename__ = "support_articles"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "slug"),
        CheckConstraint("length(trim(slug)) > 0", name="support_articles_slug"),
        CheckConstraint("length(trim(category)) > 0", name="support_articles_category"),
        CheckConstraint("length(trim(title)) > 0", name="support_articles_title"),
        CheckConstraint("length(trim(body)) > 0", name="support_articles_body"),
        CheckConstraint("audience IN ('staff_only','client_visible')", name="support_articles_audience"),
        CheckConstraint("state IN ('draft','published','archived')", name="support_articles_state"),
        CheckConstraint("version > 0", name="support_articles_version"),
        CheckConstraint("state <> 'published' OR published_at IS NOT NULL", name="support_articles_published"),
        CheckConstraint("(state = 'archived') = (archived_at IS NOT NULL)", name="support_articles_archived"),
        Index("ix_support_articles_tenant", "tenant_id", "state", "category", "slug"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    slug: Mapped[str] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    audience: Mapped[str] = mapped_column(String(16))
    state: Mapped[str] = mapped_column(String(16))
    version: Mapped[int] = mapped_column(Integer)
    author_id: Mapped[str] = mapped_column(String(36))
    updated_by: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SupportTicket(Base):
    __tablename__ = "support_tickets"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "client_id"], ["clients.tenant_id", "clients.id"]),
        ForeignKeyConstraint(["tenant_id", "escalated_incident_id"], ["support_incidents.tenant_id", "support_incidents.id"]),
        UniqueConstraint("tenant_id", "reporter_id", "request_key"),
        CheckConstraint("priority IN ('low','normal','high')", name="support_tickets_priority"),
        CheckConstraint("status IN ('open','in_progress','resolved','closed')", name="support_tickets_status"),
        CheckConstraint("length(trim(title)) > 0", name="support_tickets_title"),
        CheckConstraint("length(trim(detail)) > 0", name="support_tickets_detail"),
        CheckConstraint("length(request_digest) = 64", name="support_tickets_digest"),
        CheckConstraint("(status IN ('resolved','closed')) = (resolved_at IS NOT NULL)", name="support_tickets_resolved"),
        CheckConstraint("(status = 'closed') = (closed_at IS NOT NULL)", name="support_tickets_closed"),
        Index("ix_support_tickets_tenant", "tenant_id", "status", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reporter_id: Mapped[str] = mapped_column(String(36))
    assignee_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    escalated_incident_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    priority: Mapped[str] = mapped_column(String(8))
    status: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(160))
    detail: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SupportTicketReply(Base):
    __tablename__ = "support_ticket_replies"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "ticket_id"], ["support_tickets.tenant_id", "support_tickets.id"]),
        UniqueConstraint("tenant_id", "ticket_id", "seq"),
        UniqueConstraint("tenant_id", "ticket_id", "author_id", "request_key"),
        CheckConstraint("seq > 0", name="support_ticket_replies_seq"),
        CheckConstraint("visibility IN ('public','staff_only')", name="support_ticket_replies_visibility"),
        CheckConstraint("length(trim(body)) > 0", name="support_ticket_replies_body"),
        CheckConstraint("length(request_digest) = 64", name="support_ticket_replies_digest"),
        Index("ix_support_ticket_replies_ticket", "tenant_id", "ticket_id", "seq"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    ticket_id: Mapped[str] = mapped_column(String(36))
    seq: Mapped[int] = mapped_column(Integer)
    author_id: Mapped[str] = mapped_column(String(36))
    visibility: Mapped[str] = mapped_column(String(16))
    body: Mapped[str] = mapped_column(Text)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS support_article_identity_fixed BEFORE UPDATE ON support_articles
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.slug IS NOT OLD.slug
        OR NEW.author_id IS NOT OLD.author_id OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'An article keeps its tenant, slug and author'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_article_version_step BEFORE UPDATE ON support_articles
       WHEN NEW.version <> OLD.version + 1
       BEGIN SELECT RAISE(ABORT,'Article version must increment by one'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_article_state_step BEFORE UPDATE ON support_articles
       WHEN (OLD.state = 'archived')
        OR (NEW.state IS NOT OLD.state AND NOT (
             (OLD.state = 'draft' AND NEW.state IN ('published','archived'))
             OR (OLD.state = 'published' AND NEW.state = 'archived')))
       BEGIN SELECT RAISE(ABORT,'This article state change is not allowed'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_ticket_identity_fixed BEFORE UPDATE ON support_tickets
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.client_id IS NOT OLD.client_id
        OR NEW.reporter_id IS NOT OLD.reporter_id OR NEW.request_key IS NOT OLD.request_key
        OR NEW.request_digest IS NOT OLD.request_digest OR NEW.priority IS NOT OLD.priority
        OR NEW.title IS NOT OLD.title OR NEW.detail IS NOT OLD.detail OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A support ticket keeps its identity, reporter and content'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_ticket_escalate_kept BEFORE UPDATE OF escalated_incident_id ON support_tickets
       WHEN OLD.escalated_incident_id IS NOT NULL AND NEW.escalated_incident_id IS NOT OLD.escalated_incident_id
       BEGIN SELECT RAISE(ABORT,'An escalated ticket keeps its incident link'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_ticket_state_step BEFORE UPDATE ON support_tickets
       WHEN (OLD.status = 'closed')
        OR (NEW.status IS NOT OLD.status AND NOT (
             (OLD.status = 'open' AND NEW.status IN ('in_progress','resolved'))
             OR (OLD.status = 'in_progress' AND NEW.status = 'resolved')
             OR (OLD.status = 'resolved' AND NEW.status IN ('in_progress','closed'))))
       BEGIN SELECT RAISE(ABORT,'This ticket status transition is not allowed'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_reply_no_update BEFORE UPDATE ON support_ticket_replies
       BEGIN SELECT RAISE(ABORT,'Ticket replies are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_reply_no_delete BEFORE DELETE ON support_ticket_replies
       BEGIN SELECT RAISE(ABORT,'Ticket replies are append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["SupportArticle", "SupportTicket", "SupportTicketReply"]
