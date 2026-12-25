"""The webhook receiver (AD-56): endpoints with a signing secret, the events a provider delivers and the effect ledger.
An event and its effect take inserts only, and one effect per event is a key of the ledger, so a delivery sent twice cannot
double a spend, a posting, a mail or an invoice even for a writer that bypasses the API."""

from datetime import datetime

from sqlalchemy import (BigInteger, CheckConstraint, DateTime, ForeignKeyConstraint, Index, JSON, String, UniqueConstraint, event)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id

KINDS = "('spend','post','mail','invoice')"


class WebhookEndpoint(Base):
    __tablename__ = "webhook_endpoints"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_webhook_endpoints_tenant_id"),
        CheckConstraint("provider = lower(provider) AND length(provider) BETWEEN 2 AND 40", name="webhook_provider"),
        CheckConstraint("length(secret) = 64", name="webhook_secret"),
        CheckConstraint("(revoked_at IS NULL) = (revoked_by IS NULL)", name="webhook_revoked"),
        Index("ix_webhook_endpoints_tenant", "tenant_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    provider: Mapped[str] = mapped_column(String(40))
    secret: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class WebhookEvent(Base):
    __tablename__ = "webhook_events"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "endpoint_id"], ["webhook_endpoints.tenant_id", "webhook_endpoints.id"]),
        UniqueConstraint("tenant_id", "id", name="uq_webhook_events_tenant_id"),
        # One event per id of the provider on one endpoint: a delivery sent again finds this row.
        UniqueConstraint("endpoint_id", "provider_event_id", name="uq_webhook_events_provider_event"),
        CheckConstraint(f"kind IN {KINDS}", name="webhook_event_kind"),
        CheckConstraint("provider_event_id <> ''", name="webhook_event_external"),
        Index("ix_webhook_events_endpoint", "tenant_id", "endpoint_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    endpoint_id: Mapped[str] = mapped_column(String(36))
    provider: Mapped[str] = mapped_column(String(40))
    provider_event_id: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(16))
    body_digest: Mapped[str] = mapped_column(String(64))
    first_result: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WebhookEffect(Base):
    __tablename__ = "webhook_effects"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "event_id"], ["webhook_events.tenant_id", "webhook_events.id"]),
        UniqueConstraint("tenant_id", "id", name="uq_webhook_effects_tenant_id"),
        # One effect per event is the key that keeps a delivery sent twice from doubling a spend, a posting, a mail or an invoice.
        UniqueConstraint("event_id", name="uq_webhook_effects_event"),
        CheckConstraint(f"kind IN {KINDS}", name="webhook_effect_kind"),
        CheckConstraint("amount IS NULL OR amount > 0", name="webhook_effect_amount"),
        CheckConstraint("currency IS NULL OR (currency = upper(currency) AND length(currency) = 3)", name="webhook_effect_currency"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    endpoint_id: Mapped[str] = mapped_column(String(36))
    event_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(16))
    subject: Mapped[str] = mapped_column(String(200))
    amount: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    detail: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# SQLite has no row policies, grants or transition trigger of its own: these guards repeat the rules the PostgreSQL migration
# writes. They are installed once every table of the metadata exists.
GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS webhook_endpoint_fixed BEFORE UPDATE ON webhook_endpoints
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.provider IS NOT OLD.provider OR NEW.secret IS NOT OLD.secret
        OR NEW.created_by IS NOT OLD.created_by OR NEW.created_at IS NOT OLD.created_at
        OR OLD.revoked_at IS NOT NULL OR NEW.revoked_at IS NULL OR NEW.revoked_by IS NULL
       BEGIN SELECT RAISE(ABORT,'An endpoint is fixed once created and is revoked once; create another'); END""",
    """CREATE TRIGGER IF NOT EXISTS webhook_event_fixed BEFORE UPDATE ON webhook_events
       BEGIN SELECT RAISE(ABORT,'A received event is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS webhook_event_kept BEFORE DELETE ON webhook_events
       BEGIN SELECT RAISE(ABORT,'A received event is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS webhook_effect_fixed BEFORE UPDATE ON webhook_effects
       BEGIN SELECT RAISE(ABORT,'The effect ledger is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS webhook_effect_kept BEFORE DELETE ON webhook_effects
       BEGIN SELECT RAISE(ABORT,'The effect ledger is append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_webhook_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["WebhookEffect", "WebhookEndpoint", "WebhookEvent"]
