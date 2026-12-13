"""Commercial (module AGY-03): statements of work with numbered revisions and one sign-off per revision.
The price is kept in minor units of the currency, so no floating point takes part in a digest or a comparison. A revision and
a sign-off take inserts only; the order of the revisions is their number, not a timestamp (AD-54)."""

from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, BigInteger, event)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id


class SowDocument(Base):
    __tablename__ = "sow_documents"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "client_id"], ["clients.tenant_id", "clients.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("current_revision > 0", name="sow_documents_revision"),
        CheckConstraint("length(trim(title)) > 0", name="sow_documents_title"),
        Index("ix_sow_documents_client", "tenant_id", "client_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str] = mapped_column(String(36))
    title: Mapped[str] = mapped_column(String(160))
    current_revision: Mapped[int] = mapped_column(Integer)
    author_id: Mapped[str] = mapped_column(String(36))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SowRevision(Base):
    __tablename__ = "sow_revisions"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "sow_id"], ["sow_documents.tenant_id", "sow_documents.id"]),
        UniqueConstraint("tenant_id", "sow_id", "revision"),
        CheckConstraint("price_minor >= 0", name="sow_revisions_price"),
        CheckConstraint("length(currency) = 3", name="sow_revisions_currency"),
        CheckConstraint("length(trim(scope)) > 0", name="sow_revisions_scope"),
        CheckConstraint("length(digest) = 64", name="sow_revisions_digest"),
        CheckConstraint("revision = 1 OR reason IS NOT NULL", name="sow_revisions_reason"),
        Index("ix_sow_revisions_sow", "tenant_id", "sow_id"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    sow_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int] = mapped_column(Integer)
    price_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    scope: Mapped[str] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(String(400), nullable=True)
    digest: Mapped[str] = mapped_column(String(64))
    author_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SowSignoff(Base):
    __tablename__ = "sow_signoffs"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "sow_id"], ["sow_documents.tenant_id", "sow_documents.id"]),
        UniqueConstraint("tenant_id", "sow_id", "revision"),
        Index("ix_sow_signoffs_sow", "tenant_id", "sow_id"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    sow_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int] = mapped_column(Integer)
    digest: Mapped[str] = mapped_column(String(64))
    signer_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# SQLite has no row policies, grants or triggers written in PL/pgSQL: these guards repeat the rules of the PostgreSQL
# migration that need no actor (the actor is checked by the application on this branch). They read other tables, so they are
# installed once every table of the metadata exists.
GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS sow_document_fixed BEFORE UPDATE ON sow_documents
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.client_id IS NOT OLD.client_id OR NEW.title IS NOT OLD.title
        OR NEW.author_id IS NOT OLD.author_id OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest
        OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A statement of work is fixed; a change is a new revision'); END""",
    """CREATE TRIGGER IF NOT EXISTS sow_pointer_step BEFORE UPDATE OF current_revision ON sow_documents
       WHEN NEW.current_revision IS NOT OLD.current_revision
        AND (NEW.current_revision <> OLD.current_revision + 1
             OR NOT EXISTS (SELECT 1 FROM sow_revisions r WHERE r.tenant_id=NEW.tenant_id AND r.sow_id=NEW.id AND r.revision=NEW.current_revision))
       BEGIN SELECT RAISE(ABORT,'The current revision moves to the next revision, which must exist'); END""",
    """CREATE TRIGGER IF NOT EXISTS sow_revision_next BEFORE INSERT ON sow_revisions
       WHEN NOT EXISTS (SELECT 1 FROM sow_documents d WHERE d.tenant_id=NEW.tenant_id AND d.id=NEW.sow_id
                        AND (NEW.revision = d.current_revision + 1 OR (NEW.revision = 1 AND d.current_revision = 1)))
       BEGIN SELECT RAISE(ABORT,'A revision is the first one or follows the current one'); END""",
    """CREATE TRIGGER IF NOT EXISTS sow_signoff_current BEFORE INSERT ON sow_signoffs
       WHEN NOT EXISTS (SELECT 1 FROM sow_documents d JOIN sow_revisions r ON r.tenant_id=d.tenant_id AND r.sow_id=d.id AND r.revision=d.current_revision
                        WHERE d.tenant_id=NEW.tenant_id AND d.id=NEW.sow_id AND r.revision=NEW.revision AND r.digest=NEW.digest)
       BEGIN SELECT RAISE(ABORT,'Sign the current revision as it stands'); END""",
    """CREATE TRIGGER IF NOT EXISTS sow_revision_fixed BEFORE UPDATE ON sow_revisions
       BEGIN SELECT RAISE(ABORT,'The revisions of a statement of work are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS sow_revision_kept BEFORE DELETE ON sow_revisions
       BEGIN SELECT RAISE(ABORT,'The revisions of a statement of work are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS sow_signoff_fixed BEFORE UPDATE ON sow_signoffs
       BEGIN SELECT RAISE(ABORT,'The sign-offs of a statement of work are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS sow_signoff_kept BEFORE DELETE ON sow_signoffs
       BEGIN SELECT RAISE(ABORT,'The sign-offs of a statement of work are append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["SowDocument", "SowRevision", "SowSignoff"]
