"""Commercial contracts and annexes (AD-58, part two of AGY-03): contracts generated from signed statements of work and numbered
annexes attached to an active contract. SQLite guards mirror the non-role rules of PostgreSQL triggers `contract_step` and `annex_step`."""

from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id


class CommercialContract(Base):
    __tablename__ = "commercial_contracts"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(["tenant_id", "client_id"], ["clients.tenant_id", "clients.id"]),
        ForeignKeyConstraint(["tenant_id", "sow_id"], ["sow_documents.tenant_id", "sow_documents.id"]),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("length(trim(title)) > 0", name="commercial_contracts_title"),
        CheckConstraint("length(trim(terms_body)) > 0", name="commercial_contracts_terms"),
        CheckConstraint("length(trim(base_scope)) > 0", name="commercial_contracts_scope"),
        CheckConstraint("base_price_minor >= 0", name="commercial_contracts_price"),
        CheckConstraint("length(currency) = 3", name="commercial_contracts_currency"),
        CheckConstraint("length(effective_from) = 10", name="commercial_contracts_from"),
        CheckConstraint("effective_until IS NULL OR (length(effective_until) = 10 AND effective_until >= effective_from)", name="commercial_contracts_until"),
        CheckConstraint("state IN ('draft','sent','active','terminated')", name="commercial_contracts_state"),
        CheckConstraint("length(digest) = 64 AND length(sow_digest) = 64", name="commercial_contracts_digest"),
        CheckConstraint("sow_revision > 0", name="commercial_contracts_sow_rev"),
        Index("ix_commercial_contracts_client", "tenant_id", "client_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str] = mapped_column(String(36))
    sow_id: Mapped[str] = mapped_column(String(36))
    sow_revision: Mapped[int] = mapped_column(Integer)
    sow_digest: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(160))
    terms_body: Mapped[str] = mapped_column(Text)
    base_price_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    base_scope: Mapped[str] = mapped_column(Text)
    effective_from: Mapped[str] = mapped_column(String(10))
    effective_until: Mapped[str | None] = mapped_column(String(10), nullable=True)
    state: Mapped[str] = mapped_column(String(16))
    digest: Mapped[str] = mapped_column(String(64))
    author_id: Mapped[str] = mapped_column(String(36))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    signed_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    terminated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CommercialAnnex(Base):
    __tablename__ = "commercial_annexes"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "contract_id"], ["commercial_contracts.tenant_id", "commercial_contracts.id"]),
        UniqueConstraint("tenant_id", "contract_id", "annex_number"),
        UniqueConstraint("tenant_id", "author_id", "request_key"),
        CheckConstraint("annex_number > 0", name="commercial_annexes_number"),
        CheckConstraint("length(trim(title)) > 0", name="commercial_annexes_title"),
        CheckConstraint("length(trim(change_summary)) > 0", name="commercial_annexes_summary"),
        CheckConstraint("length(currency) = 3", name="commercial_annexes_currency"),
        CheckConstraint("state IN ('sent','signed','withdrawn')", name="commercial_annexes_state"),
        CheckConstraint("length(digest) = 64", name="commercial_annexes_digest"),
        Index("ix_commercial_annexes_contract", "tenant_id", "contract_id", "annex_number"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    contract_id: Mapped[str] = mapped_column(String(36))
    annex_number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(160))
    change_summary: Mapped[str] = mapped_column(Text)
    price_delta_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    state: Mapped[str] = mapped_column(String(16))
    digest: Mapped[str] = mapped_column(String(64))
    author_id: Mapped[str] = mapped_column(String(36))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    signed_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS contract_identity_fixed BEFORE UPDATE ON commercial_contracts
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.client_id IS NOT OLD.client_id
        OR NEW.sow_id IS NOT OLD.sow_id OR NEW.sow_revision IS NOT OLD.sow_revision OR NEW.sow_digest IS NOT OLD.sow_digest
        OR NEW.base_price_minor IS NOT OLD.base_price_minor OR NEW.currency IS NOT OLD.currency OR NEW.base_scope IS NOT OLD.base_scope
        OR NEW.author_id IS NOT OLD.author_id OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest
        OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A contract keeps its tenant, client, SOW snapshot and author'); END""",
    """CREATE TRIGGER IF NOT EXISTS contract_terms_fixed BEFORE UPDATE ON commercial_contracts
       WHEN OLD.state <> 'draft'
        AND (NEW.title IS NOT OLD.title OR NEW.terms_body IS NOT OLD.terms_body
             OR NEW.effective_from IS NOT OLD.effective_from OR NEW.effective_until IS NOT OLD.effective_until
             OR NEW.digest IS NOT OLD.digest)
       BEGIN SELECT RAISE(ABORT,'Only a draft contract changes its terms'); END""",
    """CREATE TRIGGER IF NOT EXISTS contract_state_step BEFORE UPDATE OF state ON commercial_contracts
       WHEN NEW.state IS NOT OLD.state
        AND NOT ((OLD.state = 'draft' AND NEW.state IN ('sent','terminated'))
                 OR (OLD.state = 'sent' AND NEW.state IN ('active','terminated'))
                 OR (OLD.state = 'active' AND NEW.state = 'terminated'))
       BEGIN SELECT RAISE(ABORT,'This change of state is not allowed here'); END""",
    """CREATE TRIGGER IF NOT EXISTS contract_closed_kept BEFORE UPDATE OF sent_at, signed_by, signed_at, terminated_at ON commercial_contracts
       WHEN OLD.state IN ('active','terminated') AND NEW.state IS OLD.state
        AND (NEW.sent_at IS NOT OLD.sent_at OR NEW.signed_by IS NOT OLD.signed_by
             OR NEW.signed_at IS NOT OLD.signed_at OR NEW.terminated_at IS NOT OLD.terminated_at)
       BEGIN SELECT RAISE(ABORT,'A signed or terminated contract is not signed again'); END""",
    """CREATE TRIGGER IF NOT EXISTS annex_content_fixed BEFORE UPDATE ON commercial_annexes
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.contract_id IS NOT OLD.contract_id
        OR NEW.annex_number IS NOT OLD.annex_number OR NEW.title IS NOT OLD.title OR NEW.change_summary IS NOT OLD.change_summary
        OR NEW.price_delta_minor IS NOT OLD.price_delta_minor OR NEW.currency IS NOT OLD.currency OR NEW.digest IS NOT OLD.digest
        OR NEW.author_id IS NOT OLD.author_id OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest
        OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'An annex keeps its content and numbering'); END""",
    """CREATE TRIGGER IF NOT EXISTS annex_state_step BEFORE UPDATE OF state ON commercial_annexes
       WHEN NEW.state IS NOT OLD.state
        AND NOT (OLD.state = 'sent' AND NEW.state IN ('signed','withdrawn'))
       BEGIN SELECT RAISE(ABORT,'This change of state is not allowed here'); END""",
    """CREATE TRIGGER IF NOT EXISTS annex_closed_kept BEFORE UPDATE OF signed_by, signed_at, closed_at ON commercial_annexes
       WHEN OLD.state IN ('signed','withdrawn')
        AND (NEW.signed_by IS NOT OLD.signed_by OR NEW.signed_at IS NOT OLD.signed_at OR NEW.closed_at IS NOT OLD.closed_at)
       BEGIN SELECT RAISE(ABORT,'A closed annex is not changed again'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["CommercialContract", "CommercialAnnex"]
