"""Billing (module SAA-05, sandbox without a payment provider): one subscription per tenant, periods numbered from 1 and one
row per unit of work granted. The plan catalogue carries no price and one limit that is checked. Periods and work grants take
inserts only, apart from the count of work and the closing time of a period; the order of the periods is their number, not a
timestamp (AD-54)."""

from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, String, UniqueConstraint, event, text)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id

# The sandbox catalogue of plans: code -> (name, days per period, units of work granted per period). The PostgreSQL migration
# seeds the same rows; SQLite gets them when the table is created.
PLANS = {"sandbox-starter": ("Starter (sandbox)", 30, 20), "sandbox-team": ("Team (sandbox)", 30, 100), "sandbox-scale": ("Scale (sandbox)", 30, 500)}


class BillingPlan(Base):
    __tablename__ = "billing_plans"
    __table_args__ = (
        CheckConstraint("period_days > 0", name="billing_plans_days"),
        CheckConstraint("grants_per_period > 0", name="billing_plans_grants"),
    )
    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    period_days: Mapped[int] = mapped_column(Integer)
    grants_per_period: Mapped[int] = mapped_column(Integer)


class Subscription(Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id"),
        CheckConstraint("status IN ('active','canceled','ended')", name="subscriptions_status"),
        CheckConstraint("version > 0", name="subscriptions_version"),
        CheckConstraint("status <> 'ended' OR ended_at IS NOT NULL", name="subscriptions_running"),
        CheckConstraint("status = 'ended' OR ended_at IS NULL", name="subscriptions_open"),
        Index("ix_subscriptions_tenant", "tenant_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"))
    plan_code: Mapped[str] = mapped_column(String(32), ForeignKey("billing_plans.code"))
    pending_plan: Mapped[str | None] = mapped_column(String(32), ForeignKey("billing_plans.code"), nullable=True)
    status: Mapped[str] = mapped_column(String(12))
    version: Mapped[int] = mapped_column(Integer)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SubscriptionPeriod(Base):
    __tablename__ = "subscription_periods"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "subscription_id"], ["subscriptions.tenant_id", "subscriptions.id"]),
        UniqueConstraint("tenant_id", "subscription_id", "period"),
        CheckConstraint("period > 0", name="subscription_periods_number"),
        CheckConstraint("ends_at > starts_at", name="subscription_periods_order"),
        CheckConstraint("granted >= 0", name="subscription_periods_count"),
        CheckConstraint("closed_at IS NULL OR closed_at >= ends_at", name="subscription_periods_closed"),
        Index("ix_subscription_periods_subscription", "tenant_id", "subscription_id", "period"),
        # One period of a subscription is open at a time.
        Index("uq_subscription_periods_open", "tenant_id", "subscription_id", unique=True, postgresql_where=text("closed_at IS NULL"),
              sqlite_where=text("closed_at IS NULL")),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    subscription_id: Mapped[str] = mapped_column(String(36))
    period: Mapped[int] = mapped_column(Integer)
    plan_code: Mapped[str] = mapped_column(String(32), ForeignKey("billing_plans.code"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    granted: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WorkGrant(Base):
    __tablename__ = "work_grants"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "subscription_id", "period"],
                             ["subscription_periods.tenant_id", "subscription_periods.subscription_id", "subscription_periods.period"]),
        UniqueConstraint("tenant_id", "subscription_id", "id"),
        UniqueConstraint("tenant_id", "request_key"),
        CheckConstraint("length(trim(work)) > 0", name="work_grants_work"),
        CheckConstraint("length(request_digest) = 64", name="work_grants_digest"),
        Index("ix_work_grants_period", "tenant_id", "subscription_id", "period"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    subscription_id: Mapped[str] = mapped_column(String(36))
    period: Mapped[int] = mapped_column(Integer)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    work: Mapped[str] = mapped_column(String(160))
    actor_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


@event.listens_for(BillingPlan.__table__, "after_create")
def seed_sqlite_plans(target, connection, **kwargs):
    """SQLite has no migration: the catalogue is seeded from the constant the application names."""
    if connection.dialect.name == "sqlite":
        connection.execute(target.insert(), [dict(code=code, name=name, period_days=days, grants_per_period=grants) for code, (name, days, grants) in PLANS.items()])


# SQLite has no row policies, grants or triggers written in PL/pgSQL: these guards repeat the rules of the PostgreSQL
# migration that need no actor (the actor is checked by the application on this branch). They read other tables, so they are
# installed once every table of the metadata exists.
GUARDS = (
    """CREATE TRIGGER IF NOT EXISTS billing_plan_fixed BEFORE UPDATE ON billing_plans
       BEGIN SELECT RAISE(ABORT,'The plan catalogue takes no write from the application'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_plan_added BEFORE INSERT ON billing_plans
       BEGIN SELECT RAISE(ABORT,'The plan catalogue takes no write from the application'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_plan_kept BEFORE DELETE ON billing_plans
       BEGIN SELECT RAISE(ABORT,'The plan catalogue takes no write from the application'); END""",
    """CREATE TRIGGER IF NOT EXISTS subscription_first BEFORE INSERT ON subscriptions
       WHEN NEW.version <> 1 OR NEW.status <> 'active' OR NEW.pending_plan IS NOT NULL OR NEW.ended_at IS NOT NULL
       BEGIN SELECT RAISE(ABORT,'A subscription starts active, on its plan, at version 1'); END""",
    """CREATE TRIGGER IF NOT EXISTS subscription_step BEFORE UPDATE ON subscriptions
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.author_id IS NOT OLD.author_id OR NEW.created_at IS NOT OLD.created_at
         OR NEW.version <> OLD.version + 1
         OR NOT ((OLD.status = 'active' AND NEW.status = 'active' AND NEW.plan_code = OLD.plan_code AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'active' AND NEW.status = 'active' AND NEW.plan_code IS OLD.pending_plan AND NEW.plan_code IS NOT OLD.plan_code
                     AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'active' AND NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'canceled' AND NEW.status = 'ended' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NOT NULL))
       BEGIN SELECT RAISE(ABORT,'A plan waits for the next period before it takes over; an active subscription is cancelled before it ends'); END""",
    """CREATE TRIGGER IF NOT EXISTS subscription_period_first BEFORE INSERT ON subscription_periods
       WHEN NEW.granted <> 0 OR NEW.closed_at IS NOT NULL OR NEW.ends_at <= NEW.starts_at
         OR NOT EXISTS (SELECT 1 FROM subscriptions s WHERE s.tenant_id=NEW.tenant_id AND s.id=NEW.subscription_id AND s.status='active' AND s.plan_code=NEW.plan_code)
         OR EXISTS (SELECT 1 FROM subscription_periods p WHERE p.tenant_id=NEW.tenant_id AND p.subscription_id=NEW.subscription_id AND p.period >= NEW.period)
         OR (NEW.period > 1 AND NOT EXISTS (SELECT 1 FROM subscription_periods p WHERE p.tenant_id=NEW.tenant_id AND p.subscription_id=NEW.subscription_id
                                             AND p.period = NEW.period - 1 AND p.ends_at = NEW.starts_at AND p.closed_at IS NOT NULL))
       BEGIN SELECT RAISE(ABORT,'A period follows the last one of an active subscription, starts where it ended and starts open'); END""",
    """CREATE TRIGGER IF NOT EXISTS subscription_period_step BEFORE UPDATE ON subscription_periods
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.subscription_id IS NOT OLD.subscription_id OR NEW.period IS NOT OLD.period
         OR NEW.plan_code IS NOT OLD.plan_code OR NEW.starts_at IS NOT OLD.starts_at OR NEW.ends_at IS NOT OLD.ends_at OR NEW.created_at IS NOT OLD.created_at
         OR (NEW.granted <> OLD.granted AND (NEW.granted <> OLD.granted + 1 OR OLD.closed_at IS NOT NULL OR NEW.closed_at IS NOT NULL))
         OR (NEW.closed_at IS NOT OLD.closed_at AND (OLD.closed_at IS NOT NULL OR NEW.closed_at IS NULL OR NEW.closed_at < NEW.ends_at))
       BEGIN SELECT RAISE(ABORT,'Work is counted one unit at a time in an open period; a period closes once, after its end'); END""",
    """CREATE TRIGGER IF NOT EXISTS work_grant_open BEFORE INSERT ON work_grants
       WHEN NOT EXISTS (SELECT 1 FROM subscription_periods p JOIN subscriptions s ON s.tenant_id=p.tenant_id AND s.id=p.subscription_id
                        WHERE p.tenant_id=NEW.tenant_id AND p.subscription_id=NEW.subscription_id AND p.period=NEW.period
                          AND p.closed_at IS NULL AND s.status<>'ended' AND s.plan_code=p.plan_code)
       BEGIN SELECT RAISE(ABORT,'Work is granted in the open period of a subscription that has not ended'); END""",
    """CREATE TRIGGER IF NOT EXISTS work_grant_fixed BEFORE UPDATE ON work_grants
       BEGIN SELECT RAISE(ABORT,'Work grants are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS work_grant_kept BEFORE DELETE ON work_grants
       BEGIN SELECT RAISE(ABORT,'Work grants are append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["BillingPlan", "Subscription", "SubscriptionPeriod", "WorkGrant"]
