"""Support desk (module SAA-09): incidents with an owner, SLA due times and recovery conditions that are confirmed once.
The history of an incident takes inserts only and is numbered, so its order does not depend on the resolution of the clock (AD-54)."""

from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKeyConstraint, Index, JSON, String, Text, UniqueConstraint, event, text)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id

KINDS = "('outage','security','data_loss','access','quality','billing','other')"
EVENTS = "('reported','owner_assigned','acknowledged','condition_added','condition_confirmed','resolved')"


class SupportIncident(Base):
    __tablename__ = "support_incidents"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "client_id"], ["clients.tenant_id", "clients.id"]),
        ForeignKeyConstraint(["tenant_id", "client_id", "brand_id"], ["brands.tenant_id", "brands.client_id", "brands.id"]),
        UniqueConstraint("tenant_id", "reporter_id", "request_key"),
        CheckConstraint("severity IN ('p1','p2','p3')", name="support_severity"),
        CheckConstraint(f"kind IN {KINDS}", name="support_kind"),
        CheckConstraint("(status='open')=(acknowledged_at IS NULL)", name="support_acknowledged"),
        CheckConstraint("(status='resolved')=(resolved_at IS NOT NULL)", name="support_resolved"),
        CheckConstraint("status='open' OR owner_id IS NOT NULL", name="support_owner"),
        Index("ix_support_incidents_open", "tenant_id", "status", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    brand_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reporter_id: Mapped[str] = mapped_column(String(36))
    owner_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    severity: Mapped[str] = mapped_column(String(2))
    status: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(160))
    detail: Mapped[str] = mapped_column(Text)
    sla: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SupportCondition(Base):
    __tablename__ = "support_recovery_conditions"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "incident_id"], ["support_incidents.tenant_id", "support_incidents.id"]),
        UniqueConstraint("tenant_id", "incident_id", "seq"),
        CheckConstraint("seq > 0", name="support_condition_seq"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    incident_id: Mapped[str] = mapped_column(String(36))
    seq: Mapped[int]
    requirement: Mapped[str] = mapped_column(String(400))
    author_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SupportEvent(Base):
    __tablename__ = "support_incident_events"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "incident_id"], ["support_incidents.tenant_id", "support_incidents.id"]),
        UniqueConstraint("tenant_id", "incident_id", "seq"),
        CheckConstraint(f"kind IN {EVENTS}", name="support_event_kind"),
        CheckConstraint("kind<>'condition_confirmed' OR (ref IS NOT NULL AND note IS NOT NULL)", name="support_event_confirmation"),
        # One confirmation per condition; the application turns a second one into a conflict.
        Index("uq_support_confirmation", "tenant_id", "incident_id", "ref", unique=True, sqlite_where=text("kind='condition_confirmed'")),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    incident_id: Mapped[str] = mapped_column(String(36))
    seq: Mapped[int]
    actor_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(24))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    ref: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# SQLite has no row policies, grants or transition trigger of its own: these guards repeat the rules the PostgreSQL migration
# writes. They read two tables at once, so they are installed once every table of the metadata exists.
GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS support_incident_fixed BEFORE UPDATE ON support_incidents
       WHEN NEW.tenant_id IS NOT OLD.tenant_id OR NEW.client_id IS NOT OLD.client_id OR NEW.brand_id IS NOT OLD.brand_id
        OR NEW.reporter_id IS NOT OLD.reporter_id OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest
        OR NEW.kind IS NOT OLD.kind OR NEW.severity IS NOT OLD.severity OR NEW.title IS NOT OLD.title OR NEW.detail IS NOT OLD.detail
        OR NEW.sla IS NOT OLD.sla OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'The report of an incident is fixed'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_acknowledgement_kept BEFORE UPDATE OF status ON support_incidents
       WHEN OLD.status<>'open' AND NEW.status='open'
       BEGIN SELECT RAISE(ABORT,'An acknowledged incident does not return to open'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_resolution_ready BEFORE UPDATE OF status ON support_incidents
       WHEN NEW.status='resolved' AND (OLD.status<>'acknowledged'
         OR NOT EXISTS (SELECT 1 FROM support_recovery_conditions c WHERE c.tenant_id=NEW.tenant_id AND c.incident_id=NEW.id)
         OR EXISTS (SELECT 1 FROM support_recovery_conditions c WHERE c.tenant_id=NEW.tenant_id AND c.incident_id=NEW.id
                    AND NOT EXISTS (SELECT 1 FROM support_incident_events e WHERE e.tenant_id=c.tenant_id AND e.incident_id=c.incident_id
                                    AND e.kind='condition_confirmed' AND e.ref=c.id)))
       BEGIN SELECT RAISE(ABORT,'Resolve an acknowledged incident only once every recovery condition is confirmed'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_resolution_final BEFORE UPDATE ON support_incidents
       WHEN OLD.status='resolved' AND (NEW.status<>'resolved' OR NEW.resolved_at IS NOT OLD.resolved_at
         OR NEW.acknowledged_at IS NOT OLD.acknowledged_at OR NEW.owner_id IS NOT OLD.owner_id)
       BEGIN SELECT RAISE(ABORT,'A resolved incident is final'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_condition_fixed BEFORE UPDATE ON support_recovery_conditions
       BEGIN SELECT RAISE(ABORT,'A recovery condition is fixed'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_condition_kept BEFORE DELETE ON support_recovery_conditions
       BEGIN SELECT RAISE(ABORT,'A recovery condition is kept'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_event_fixed BEFORE UPDATE ON support_incident_events
       BEGIN SELECT RAISE(ABORT,'The history of an incident is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_event_kept BEFORE DELETE ON support_incident_events
       BEGIN SELECT RAISE(ABORT,'The history of an incident is append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["SupportCondition", "SupportEvent", "SupportIncident"]
