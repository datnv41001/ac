"""Support feature flags (module SAA-09, AD-57 part two): tenant-scoped sandbox feature flags with mandatory reason and
append-only change history. SQLite guards mirror the non-role rules of PostgreSQL triggers."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKeyConstraint, Index, Integer, String, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id


class SupportFeatureFlag(Base):
    __tablename__ = "support_feature_flags"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "flag_key"),
        CheckConstraint("length(trim(flag_key)) > 0", name="support_feature_flags_key"),
        CheckConstraint("length(trim(description)) > 0", name="support_feature_flags_desc"),
        CheckConstraint("version > 0", name="support_feature_flags_version"),
        Index("ix_support_feature_flags_tenant", "tenant_id", "flag_key"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    flag_key: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(String(240))
    enabled: Mapped[bool] = mapped_column(Boolean)
    version: Mapped[int] = mapped_column(Integer)
    created_by: Mapped[str] = mapped_column(String(36))
    updated_by: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SupportFeatureFlagEvent(Base):
    __tablename__ = "support_feature_flag_events"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "flag_id"], ["support_feature_flags.tenant_id", "support_feature_flags.id"]),
        UniqueConstraint("tenant_id", "flag_id", "seq"),
        CheckConstraint("seq > 0", name="support_feature_flag_events_seq"),
        CheckConstraint("length(trim(reason)) > 0", name="support_feature_flag_events_reason"),
        Index("ix_support_feature_flag_events_flag", "tenant_id", "flag_id", "seq"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    flag_id: Mapped[str] = mapped_column(String(36))
    seq: Mapped[int] = mapped_column(Integer)
    enabled: Mapped[bool] = mapped_column(Boolean)
    reason: Mapped[str] = mapped_column(String(400))
    actor_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS support_flag_identity_fixed BEFORE UPDATE ON support_feature_flags
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.flag_key IS NOT OLD.flag_key
        OR NEW.created_by IS NOT OLD.created_by OR NEW.created_at IS NOT OLD.created_at
       BEGIN SELECT RAISE(ABORT,'A feature flag keeps its tenant, key and creator'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_flag_version_step BEFORE UPDATE ON support_feature_flags
       WHEN NEW.version <> OLD.version + 1
       BEGIN SELECT RAISE(ABORT,'Feature flag version must increment by one'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_flag_event_no_update BEFORE UPDATE ON support_feature_flag_events
       BEGIN SELECT RAISE(ABORT,'Feature flag history is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS support_flag_event_no_delete BEFORE DELETE ON support_feature_flag_events
       BEGIN SELECT RAISE(ABORT,'Feature flag history is append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["SupportFeatureFlag", "SupportFeatureFlagEvent"]
