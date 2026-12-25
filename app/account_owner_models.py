"""The owners of a customer account (AGY-06): one append-only row per decision; the highest revision is the current owner."""

from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKeyConstraint, String, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id


class ClientAccountOwner(Base):
    __tablename__ = "client_account_owners"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "client_id"], ["clients.tenant_id", "clients.id"]),
        ForeignKeyConstraint(["owner_id"], ["users.id"]),
        ForeignKeyConstraint(["assigned_by"], ["users.id"]),
        UniqueConstraint("tenant_id", "client_id", "revision", name="uq_client_account_owners_revision"),
        UniqueConstraint("tenant_id", "client_id", "assigned_by", "request_key", name="uq_client_account_owners_request"),
        CheckConstraint("revision > 0", name="account_owner_revision"),
        CheckConstraint("length(trim(note)) > 0", name="account_owner_note"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    client_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int]
    owner_id: Mapped[str] = mapped_column(String(36))
    membership_epoch: Mapped[int] = mapped_column(BigInteger)
    note: Mapped[str] = mapped_column(String(480))
    request_key: Mapped[str] = mapped_column(String(96))
    assigned_by: Mapped[str] = mapped_column(String(36))
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


GUARDS = tuple(f"""CREATE TRIGGER IF NOT EXISTS account_history_{verb.lower()} BEFORE {verb} ON client_account_owners
       BEGIN SELECT RAISE(ABORT,'The history of account owners is append-only'); END""" for verb in ("UPDATE", "DELETE"))


@event.listens_for(Base.metadata, "after_create")
def install_account_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)
