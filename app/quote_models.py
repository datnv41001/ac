"""Commercial quotes (AD-58): the service catalog of a tenant, a quote whose priced lines snapshot the catalog, by version, and
the order of a client contact. Amounts are integers in minor units, so no floating point takes part in a total or a digest.
Lines and orders take inserts only; the versions of the lines are ordered by their number, not a timestamp (AD-54)."""

from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKeyConstraint, Index, Integer, String, UniqueConstraint, BigInteger, Boolean, event)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id


class ServiceItem(Base):
    __tablename__ = "service_items"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("length(trim(name)) > 0", name="service_items_name"),
        CheckConstraint("length(trim(unit)) > 0", name="service_items_unit"),
        CheckConstraint("unit_price_minor > 0", name="service_items_price"),
        CheckConstraint("length(currency) = 3", name="service_items_currency"),
        Index("ix_service_items_tenant", "tenant_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(String(2000))
    unit: Mapped[str] = mapped_column(String(40))
    unit_price_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    active: Mapped[bool] = mapped_column(Boolean)
    author_id: Mapped[str] = mapped_column(String(36))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Quote(Base):
    __tablename__ = "quotes"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "client_id"], ["clients.tenant_id", "clients.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("length(trim(title)) > 0", name="quotes_title"),
        CheckConstraint("length(currency) = 3", name="quotes_currency"),
        CheckConstraint("state IN ('draft','sent','ordered','declined','withdrawn')", name="quotes_state"),
        CheckConstraint("line_version > 0", name="quotes_lines"),
        CheckConstraint("total_minor >= 0", name="quotes_total"),
        CheckConstraint("length(digest) = 64", name="quotes_digest"),
        Index("ix_quotes_client", "tenant_id", "client_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str] = mapped_column(String(36))
    title: Mapped[str] = mapped_column(String(160))
    cover_note: Mapped[str] = mapped_column(String(2000))
    currency: Mapped[str] = mapped_column(String(3))
    state: Mapped[str] = mapped_column(String(16))
    line_version: Mapped[int] = mapped_column(Integer)
    total_minor: Mapped[int] = mapped_column(BigInteger)
    digest: Mapped[str] = mapped_column(String(64))
    author_id: Mapped[str] = mapped_column(String(36))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class QuoteLine(Base):
    __tablename__ = "quote_lines"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "quote_id"], ["quotes.tenant_id", "quotes.id"]),
        UniqueConstraint("tenant_id", "quote_id", "version", "position"),
        CheckConstraint("version > 0 AND position > 0 AND unit_price_minor > 0 AND quantity > 0", name="quote_lines_numbers"),
        CheckConstraint("amount_minor = unit_price_minor * quantity", name="quote_lines_amount"),
        Index("ix_quote_lines_quote", "tenant_id", "quote_id"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    quote_id: Mapped[str] = mapped_column(String(36))
    version: Mapped[int] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer)
    service_item_id: Mapped[str] = mapped_column(String(36))
    name: Mapped[str] = mapped_column(String(160))
    unit: Mapped[str] = mapped_column(String(40))
    unit_price_minor: Mapped[int] = mapped_column(BigInteger)
    quantity: Mapped[int] = mapped_column(Integer)
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "quote_id"], ["quotes.tenant_id", "quotes.id"]),
        UniqueConstraint("tenant_id", "quote_id"),
        CheckConstraint("length(digest) = 64", name="orders_digest"),
        CheckConstraint("total_minor >= 0", name="orders_total"),
        CheckConstraint("po_reference IS NULL OR length(trim(po_reference)) > 0", name="orders_reference"),
        Index("ix_orders_quote", "tenant_id", "quote_id"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    quote_id: Mapped[str] = mapped_column(String(36))
    digest: Mapped[str] = mapped_column(String(64))
    po_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    total_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    ordered_by: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# SQLite has no row policies, grants or triggers written in PL/pgSQL: these guards repeat the rules of the PostgreSQL migration
# that need no actor (the actor is checked by the application on this branch). They read other tables, so they are installed once
# every table of the metadata exists.
GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS service_item_fixed BEFORE UPDATE ON service_items
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.author_id IS NOT OLD.author_id
        OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A catalog entry keeps its tenant, its author and its key'); END""",
    """CREATE TRIGGER IF NOT EXISTS quote_identity_fixed BEFORE UPDATE ON quotes
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.client_id IS NOT OLD.client_id OR NEW.author_id IS NOT OLD.author_id
        OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A quote keeps its tenant, its client and its author'); END""",
    """CREATE TRIGGER IF NOT EXISTS quote_terms_fixed BEFORE UPDATE ON quotes
       WHEN OLD.state <> 'draft'
        AND (NEW.title IS NOT OLD.title OR NEW.cover_note IS NOT OLD.cover_note OR NEW.currency IS NOT OLD.currency
             OR NEW.line_version IS NOT OLD.line_version OR NEW.total_minor IS NOT OLD.total_minor OR NEW.digest IS NOT OLD.digest)
       BEGIN SELECT RAISE(ABORT,'Only a draft quote changes its terms'); END""",
    """CREATE TRIGGER IF NOT EXISTS quote_state_step BEFORE UPDATE OF state ON quotes
       WHEN NEW.state IS NOT OLD.state
        AND NOT ((OLD.state = 'draft' AND NEW.state IN ('sent','withdrawn'))
                 OR (OLD.state = 'sent' AND NEW.state IN ('withdrawn','ordered','declined')))
       BEGIN SELECT RAISE(ABORT,'This change of state is not allowed here'); END""",
    """CREATE TRIGGER IF NOT EXISTS quote_closed_kept BEFORE UPDATE OF closed_at, sent_at ON quotes
       WHEN OLD.state IN ('ordered','declined','withdrawn')
        AND (NEW.closed_at IS NOT OLD.closed_at OR NEW.sent_at IS NOT OLD.sent_at)
       BEGIN SELECT RAISE(ABORT,'A closed quote is not changed again'); END""",
    """CREATE TRIGGER IF NOT EXISTS quote_line_current BEFORE INSERT ON quote_lines
       WHEN NOT EXISTS (SELECT 1 FROM quotes q WHERE q.tenant_id=NEW.tenant_id AND q.id=NEW.quote_id AND q.state='draft' AND q.line_version=NEW.version)
       BEGIN SELECT RAISE(ABORT,'A line belongs to the current version of a draft quote'); END""",
    """CREATE TRIGGER IF NOT EXISTS quote_line_fixed BEFORE UPDATE ON quote_lines
       BEGIN SELECT RAISE(ABORT,'The lines of a quote and the orders are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS quote_line_kept BEFORE DELETE ON quote_lines
       BEGIN SELECT RAISE(ABORT,'The lines of a quote and the orders are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS order_fixed BEFORE UPDATE ON orders
       BEGIN SELECT RAISE(ABORT,'The lines of a quote and the orders are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS order_kept BEFORE DELETE ON orders
       BEGIN SELECT RAISE(ABORT,'The lines of a quote and the orders are append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["ServiceItem", "Quote", "QuoteLine", "Order"]
