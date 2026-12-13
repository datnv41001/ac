"""PR & Influence in the sandbox (module MKT-14): a communication brief of one client with items of three kinds.
An item carries numbered revisions. An approval names one revision and its digest and counts for the current revision only, so
a new revision makes every earlier approval stop counting. Revisions and approvals take inserts only; the pointer to the
current revision and the handover of the brief move one step at a time."""

from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, event)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id

KINDS = ("image", "claim", "statement")


class InfluenceBrief(Base):
    __tablename__ = "influence_briefs"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        ForeignKeyConstraint(["tenant_id", "client_id"], ["clients.tenant_id", "clients.id"]),
        ForeignKeyConstraint(["tenant_id", "client_id", "brand_id"], ["brands.tenant_id", "brands.client_id", "brands.id"]),
        CheckConstraint("status IN ('draft','handed_over')", name="influence_briefs_status"),
        CheckConstraint("status <> 'handed_over' OR (handed_over_at IS NOT NULL AND handed_over_by IS NOT NULL)", name="influence_briefs_handed"),
        CheckConstraint("status = 'handed_over' OR (handed_over_at IS NULL AND handed_over_by IS NULL)", name="influence_briefs_open"),
        CheckConstraint("length(trim(title)) > 0", name="influence_briefs_title"),
        CheckConstraint("length(request_digest) = 64", name="influence_briefs_digest"),
        Index("ix_influence_briefs_client", "tenant_id", "client_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"))
    client_id: Mapped[str] = mapped_column(String(36))
    brand_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    title: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(12))
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    handed_over_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    handed_over_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class InfluenceItem(Base):
    __tablename__ = "influence_items"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "brief_id"], ["influence_briefs.tenant_id", "influence_briefs.id"]),
        CheckConstraint("kind IN ('image','claim','statement')", name="influence_items_kind"),
        CheckConstraint("current_revision > 0", name="influence_items_revision"),
        Index("ix_influence_items_brief", "tenant_id", "brief_id", "kind"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    brief_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(16))
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    current_revision: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceRevision(Base):
    __tablename__ = "influence_item_revisions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "item_id"], ["influence_items.tenant_id", "influence_items.id"]),
        UniqueConstraint("tenant_id", "item_id", "revision"),
        CheckConstraint("revision > 0", name="influence_item_revisions_number"),
        CheckConstraint("length(trim(content)) > 0", name="influence_item_revisions_content"),
        CheckConstraint("length(digest) = 64", name="influence_item_revisions_digest"),
        Index("ix_influence_item_revisions_item", "tenant_id", "item_id", "revision"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    item_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    digest: Mapped[str] = mapped_column(String(64))
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InfluenceApproval(Base):
    __tablename__ = "influence_approvals"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "item_id"], ["influence_items.tenant_id", "influence_items.id"]),
        UniqueConstraint("tenant_id", "item_id", "revision"),
        CheckConstraint("revision > 0", name="influence_approvals_number"),
        CheckConstraint("length(digest) = 64", name="influence_approvals_digest"),
        Index("ix_influence_approvals_item", "tenant_id", "item_id", "revision"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    item_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int] = mapped_column(Integer)
    digest: Mapped[str] = mapped_column(String(64))
    approver_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# SQLite has no row policies, grants or triggers written in PL/pgSQL: these guards repeat the rules of the PostgreSQL
# migration that need no actor (the actor is checked by the application on this branch). They read other tables, so they are
# installed once every table of the metadata exists.
GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS influence_brief_first BEFORE INSERT ON influence_briefs
       WHEN NEW.status <> 'draft' OR NEW.handed_over_at IS NOT NULL OR NEW.handed_over_by IS NOT NULL
       BEGIN SELECT RAISE(ABORT,'A brief starts as a draft'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_brief_step BEFORE UPDATE ON influence_briefs
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.client_id IS NOT OLD.client_id OR NEW.brand_id IS NOT OLD.brand_id
         OR NEW.title IS NOT OLD.title OR NEW.author_id IS NOT OLD.author_id OR NEW.request_key IS NOT OLD.request_key
         OR NEW.request_digest IS NOT OLD.request_digest OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A brief is fixed; only its handover is written'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_brief_handed BEFORE UPDATE ON influence_briefs
       WHEN (NEW.status IS NOT OLD.status OR NEW.handed_over_at IS NOT OLD.handed_over_at OR NEW.handed_over_by IS NOT OLD.handed_over_by)
         AND NOT (OLD.status = 'draft' AND OLD.handed_over_at IS NULL AND OLD.handed_over_by IS NULL
                  AND NEW.status = 'handed_over' AND NEW.handed_over_at IS NOT NULL AND NEW.handed_over_by IS NOT NULL
                  AND EXISTS (SELECT 1 FROM influence_items i WHERE i.tenant_id=NEW.tenant_id AND i.brief_id=NEW.id)
                  AND NOT EXISTS (SELECT 1 FROM influence_items i WHERE i.tenant_id=NEW.tenant_id AND i.brief_id=NEW.id
                                  AND NOT EXISTS (SELECT 1 FROM influence_approvals a WHERE a.tenant_id=i.tenant_id AND a.item_id=i.id
                                                  AND a.revision=i.current_revision)))
       BEGIN SELECT RAISE(ABORT,'A brief is handed over once, when every item is approved at its current revision'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_brief_kept BEFORE DELETE ON influence_briefs
       BEGIN SELECT RAISE(ABORT,'A brief is never removed'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_item_first BEFORE INSERT ON influence_items
       WHEN NEW.current_revision <> 1
         OR NOT EXISTS (SELECT 1 FROM influence_briefs b WHERE b.tenant_id=NEW.tenant_id AND b.id=NEW.brief_id AND b.status='draft')
       BEGIN SELECT RAISE(ABORT,'An item starts at its first revision, in a brief that is a draft'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_item_step BEFORE UPDATE ON influence_items
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.brief_id IS NOT OLD.brief_id OR NEW.kind IS NOT OLD.kind
         OR NEW.author_id IS NOT OLD.author_id OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'An item is fixed; a change is a new revision'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_item_moved BEFORE UPDATE ON influence_items
       WHEN NEW.current_revision IS NOT OLD.current_revision
         AND (NEW.current_revision <> OLD.current_revision + 1
              OR NOT EXISTS (SELECT 1 FROM influence_briefs b WHERE b.tenant_id=NEW.tenant_id AND b.id=NEW.brief_id AND b.status='draft')
              OR NOT EXISTS (SELECT 1 FROM influence_item_revisions r WHERE r.tenant_id=NEW.tenant_id AND r.item_id=NEW.id
                             AND r.revision=NEW.current_revision))
       BEGIN SELECT RAISE(ABORT,'The current revision moves to the next revision while the brief is a draft'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_item_kept BEFORE DELETE ON influence_items
       BEGIN SELECT RAISE(ABORT,'Items of a brief are never removed'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_revision_first BEFORE INSERT ON influence_item_revisions
       WHEN NOT EXISTS (SELECT 1 FROM influence_items i JOIN influence_briefs b ON b.tenant_id=i.tenant_id AND b.id=i.brief_id
                        WHERE i.tenant_id=NEW.tenant_id AND i.id=NEW.item_id AND b.status='draft'
                          AND (NEW.revision = i.current_revision + 1
                               OR (NEW.revision = 1 AND i.current_revision = 1 AND i.author_id = NEW.author_id)))
       BEGIN SELECT RAISE(ABORT,'A revision is the next number of an item of a draft brief; the first is written by the author of the item'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_revision_fixed BEFORE UPDATE ON influence_item_revisions
       BEGIN SELECT RAISE(ABORT,'Revisions and approvals of a brief are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_revision_kept BEFORE DELETE ON influence_item_revisions
       BEGIN SELECT RAISE(ABORT,'Revisions and approvals of a brief are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_approval_first BEFORE INSERT ON influence_approvals
       WHEN NOT EXISTS (SELECT 1 FROM influence_items i JOIN influence_briefs b ON b.tenant_id=i.tenant_id AND b.id=i.brief_id
                        JOIN influence_item_revisions r ON r.tenant_id=i.tenant_id AND r.item_id=i.id AND r.revision=i.current_revision
                        WHERE i.tenant_id=NEW.tenant_id AND i.id=NEW.item_id AND b.status='draft'
                          AND NEW.revision = i.current_revision AND NEW.digest = r.digest)
       BEGIN SELECT RAISE(ABORT,'An approval names the current revision of an item of a draft brief, with its digest'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_approval_fixed BEFORE UPDATE ON influence_approvals
       BEGIN SELECT RAISE(ABORT,'Revisions and approvals of a brief are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS influence_approval_kept BEFORE DELETE ON influence_approvals
       BEGIN SELECT RAISE(ABORT,'Revisions and approvals of a brief are append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["InfluenceBrief", "InfluenceItem", "InfluenceRevision", "InfluenceApproval"]
