"""Billing (module SAA-05, sandbox without a payment provider): one subscription per tenant, periods numbered from 1 and one
row per unit of work granted. The plan catalogue carries its assumed sandbox price in minor units and one limit that is
checked. Periods and work grants take inserts only, apart from the count of work and the closing time of a period; the order
of the periods is their number, not a timestamp (AD-54). Part one of AD-59 adds the tenant's tax rates and, for every period,
one draft invoice with one line at the price of the period; issuing and voiding are the only moves an invoice makes. Part two
lets a subscription start with a trial period that gets no invoice, and adds the tenant's credit ledger, which takes inserts
only and is written through one function on PostgreSQL. Part three adds the assumed payments of an open invoice with their
refunds and the dunning schedule of a failed one, and with them the paid state of an invoice and the past_due and unpaid
states of a subscription; the four tables of part three take a write only when a row is made or a move of its state
machine is made, never a deletion."""

from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, String, UniqueConstraint, event, text)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id

# The sandbox catalogue of plans: code -> (name, days per period, units of work granted per period, assumed price in minor
# units). The PostgreSQL migration seeds the same rows; SQLite gets them when the table is created. The prices are assumed
# («giá giả định»), never real.
PLANS = {"sandbox-starter": ("Starter (sandbox)", 30, 20, 199000), "sandbox-team": ("Team (sandbox)", 30, 100, 799000),
         "sandbox-scale": ("Scale (sandbox)", 30, 500, 2990000)}


class BillingPlan(Base):
    __tablename__ = "billing_plans"
    __table_args__ = (
        CheckConstraint("period_days > 0", name="billing_plans_days"),
        CheckConstraint("grants_per_period > 0", name="billing_plans_grants"),
        CheckConstraint("price_minor >= 0", name="billing_plans_price"),
        CheckConstraint("price_kind = 'assumed'", name="billing_plans_price_kind"),
    )
    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    period_days: Mapped[int] = mapped_column(Integer)
    grants_per_period: Mapped[int] = mapped_column(Integer)
    price_minor: Mapped[int] = mapped_column(Integer, default=0)
    price_kind: Mapped[str] = mapped_column(String(16), default="assumed")


class Subscription(Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id"),
        CheckConstraint("status IN ('active','canceled','ended','past_due','unpaid')", name="subscriptions_status"),
        CheckConstraint("version > 0", name="subscriptions_version"),
        CheckConstraint("status <> 'ended' OR ended_at IS NOT NULL", name="subscriptions_running"),
        CheckConstraint("status = 'ended' OR ended_at IS NULL", name="subscriptions_open"),
        CheckConstraint("trial_end IS NULL OR trial_end > created_at", name="subscriptions_trial"),
        Index("ix_subscriptions_tenant", "tenant_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"))
    plan_code: Mapped[str] = mapped_column(String(32), ForeignKey("billing_plans.code"))
    pending_plan: Mapped[str | None] = mapped_column(String(32), ForeignKey("billing_plans.code"), nullable=True)
    # active runs and pays; past_due is active with a debt: periods, drafts and grants continue; unpaid is frozen until it
    # pays again or is cancelled; a cancelled subscription ends with its period and an ended one stays ended. Which moves
    # exist is kept by subscription_step, not here.
    status: Mapped[str] = mapped_column(String(12))
    version: Mapped[int] = mapped_column(Integer)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    trial_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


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


class BillingTaxRate(Base):
    """A tax rate is tenant data and takes inserts only: named, entered by its administrators, a per mille in force from a
    moment. The rate in force at a moment is the row with the greatest effective_from <= that moment; no row means rate 0."""

    __tablename__ = "billing_tax_rates"
    __table_args__ = (
        UniqueConstraint("tenant_id", "request_key"),
        UniqueConstraint("tenant_id", "effective_from"),
        CheckConstraint("length(trim(name)) > 0", name="billing_tax_rates_named"),
        CheckConstraint("rate_per_mille BETWEEN 0 AND 1000", name="billing_tax_rates_rate"),
        CheckConstraint("length(request_digest) = 64", name="billing_tax_rates_digest"),
        Index("ix_billing_tax_rates_tenant", "tenant_id", "effective_from"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"))
    name: Mapped[str] = mapped_column(String(80))
    rate_per_mille: Mapped[int] = mapped_column(Integer)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))


class BillingInvoice(Base):
    """One invoice per period of the subscription. The number is given when the draft is created, the greatest number of the
    tenant plus one. Issuing moves draft -> open and records the tax in force at that moment and the totals; voiding moves
    open -> void with a reason; paying moves open -> paid once what covers it reaches the total, and a recorded refund that
    leaves it short opens it again. Money is integer minor units."""

    __tablename__ = "billing_invoices"
    __table_args__ = (
        UniqueConstraint("tenant_id", "period_id"),
        UniqueConstraint("tenant_id", "number"),
        CheckConstraint("status IN ('draft','open','void','paid')", name="billing_invoices_status"),
        CheckConstraint("version > 0", name="billing_invoices_version"),
        CheckConstraint("number > 0", name="billing_invoices_number"),
        CheckConstraint("subtotal_minor >= 0", name="billing_invoices_subtotal"),
        CheckConstraint("tax_rate_per_mille IS NULL OR tax_rate_per_mille BETWEEN 0 AND 1000", name="billing_invoices_tax"),
        CheckConstraint("tax_name IS NULL OR length(trim(tax_name)) > 0", name="billing_invoices_named"),
        CheckConstraint("total_minor IS NULL OR total_minor = subtotal_minor + tax_minor", name="billing_invoices_total"),
        CheckConstraint("void_reason IS NULL OR length(trim(void_reason)) > 0", name="billing_invoices_reason"),
        CheckConstraint("(status = 'draft') = (issued_at IS NULL AND issued_by IS NULL AND tax_name IS NULL "
                        "AND tax_rate_per_mille IS NULL AND tax_minor IS NULL AND total_minor IS NULL)",
                        name="billing_invoices_shape"),
        CheckConstraint("(status = 'void') = (voided_at IS NOT NULL AND void_reason IS NOT NULL)", name="billing_invoices_voided"),
        CheckConstraint("(status = 'paid') = (paid_at IS NOT NULL)", name="billing_invoices_paid"),
        Index("ix_billing_invoices_tenant", "tenant_id", "number"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    period_id: Mapped[str] = mapped_column(String(36), ForeignKey("subscription_periods.id"))
    number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(12), default="draft")
    version: Mapped[int] = mapped_column(Integer, default=1)
    subtotal_minor: Mapped[int] = mapped_column(Integer, default=0)
    tax_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    tax_rate_per_mille: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tax_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    issued_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    void_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BillingInvoiceLine(Base):
    """One row per kind of line, written when the draft is opened, and never changed nor deleted: the period runs on its plan,
    so its line is one unit at the price of that plan."""

    __tablename__ = "billing_invoice_lines"
    __table_args__ = (
        UniqueConstraint("invoice_id", "kind"),
        CheckConstraint("kind = 'period_price'", name="billing_invoice_lines_kind"),
        CheckConstraint("quantity = 1", name="billing_invoice_lines_count"),
        CheckConstraint("amount_minor = unit_amount_minor * quantity AND amount_minor >= 0", name="billing_invoice_lines_amount"),
        CheckConstraint("period_end > period_start", name="billing_invoice_lines_order"),
        CheckConstraint("length(trim(label)) > 0", name="billing_invoice_lines_label"),
        Index("ix_billing_invoice_lines_invoice", "tenant_id", "invoice_id"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36))
    invoice_id: Mapped[str] = mapped_column(String(36), ForeignKey("billing_invoices.id"))
    kind: Mapped[str] = mapped_column(String(20))
    label: Mapped[str] = mapped_column(String(120))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_amount_minor: Mapped[int] = mapped_column(Integer)
    amount_minor: Mapped[int] = mapped_column(Integer)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BillingCredit(Base):
    """One row of the credit ledger of the tenant, and the table takes inserts only: a grant carries an amount and an
    optional expiry, a use pays one open invoice of the tenant, an expire writes off part of one grant. The request key is
    unique in the tenant, like every request key of the billing line: the same key with the same content is the same row
    and is never written twice; with other content it is a conflict. Money is integer minor units."""

    __tablename__ = "billing_credits"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "request_key"),
        CheckConstraint("kind IN ('grant','use','expire')", name="billing_credits_kind"),
        CheckConstraint("amount_minor > 0", name="billing_credits_amount"),
        CheckConstraint("kind <> 'grant' OR (invoice_id IS NULL AND credit_id IS NULL)", name="billing_credits_grant"),
        CheckConstraint("kind <> 'use' OR (invoice_id IS NOT NULL AND credit_id IS NULL AND expires_at IS NULL)", name="billing_credits_use"),
        CheckConstraint("kind <> 'expire' OR (invoice_id IS NULL AND credit_id IS NOT NULL AND expires_at IS NULL)", name="billing_credits_expire"),
        Index("ix_billing_credits_tenant", "tenant_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"))
    kind: Mapped[str] = mapped_column(String(8))
    amount_minor: Mapped[int] = mapped_column(Integer)
    invoice_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("billing_invoices.id"), nullable=True)
    credit_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("billing_credits.id"), nullable=True)
    note: Mapped[str] = mapped_column(String(160), default="")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BillingPayment(Base):
    """One assumed payment of one open invoice of the tenant: the row is written pending and decided in the same transaction,
    so no row rests pending. The reference of a success and the failure word of a refusal travel with the answer of the
    gateway, which is the one in process and answers from the request alone; the request key is unique in the tenant, like
    every request key of the billing line, and the digest carries the content of the request. Money is integer minor units."""

    __tablename__ = "billing_payments"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "request_key"),
        CheckConstraint("amount_minor > 0", name="billing_payments_amount"),
        CheckConstraint("status IN ('pending','succeeded','failed')", name="billing_payments_status"),
        CheckConstraint("simulated_outcome IN ('succeeded','failed')", name="billing_payments_outcome"),
        CheckConstraint("gateway = 'assumed'", name="billing_payments_gateway"),
        CheckConstraint("length(request_digest) = 64", name="billing_payments_digest"),
        CheckConstraint("(status = 'pending') = (decided_at IS NULL)", name="billing_payment_decided"),
        Index("ix_billing_payments_tenant", "tenant_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"))
    invoice_id: Mapped[str] = mapped_column(String(36), ForeignKey("billing_invoices.id"))
    amount_minor: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(9))
    simulated_outcome: Mapped[str] = mapped_column(String(9))
    gateway: Mapped[str] = mapped_column(String(16), default="assumed")
    reference: Mapped[str] = mapped_column(String(80), default="")
    failure: Mapped[str] = mapped_column(String(40), default="")
    note: Mapped[str] = mapped_column(String(160), default="")
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BillingRefund(Base):
    """One refund of a succeeded payment, asked for by a staff member of the tenant, decided with a version and recorded with
    a reference; the amount never passes what is still recorded as success of the payment, and a recorded refund that leaves
    the invoice short opens it again. The request key of the request is unique in the tenant, the version is the one a
    decide or a record reads; the note of the decision is kept on the row since version 5."""

    __tablename__ = "billing_refunds"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "request_key"),
        CheckConstraint("amount_minor > 0", name="billing_refunds_amount"),
        CheckConstraint("status IN ('requested','approved','rejected','recorded')", name="billing_refunds_status"),
        CheckConstraint("length(trim(reason)) > 0", name="billing_refunds_reason"),
        CheckConstraint("version > 0", name="billing_refunds_version"),
        CheckConstraint("length(request_digest) = 64", name="billing_refunds_digest"),
        CheckConstraint("(status = 'requested') = (decided_at IS NULL)", name="billing_refunds_decided"),
        CheckConstraint("(status = 'recorded') = (recorded_at IS NOT NULL)", name="billing_refunds_recorded"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"))
    payment_id: Mapped[str] = mapped_column(String(36), ForeignKey("billing_payments.id"))
    amount_minor: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(9))
    reason: Mapped[str] = mapped_column(String(200))
    version: Mapped[int] = mapped_column(Integer)
    request_key: Mapped[str] = mapped_column(String(96))
    request_digest: Mapped[str] = mapped_column(String(64))
    record_reference: Mapped[str] = mapped_column(String(80), default="")
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decided_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_note: Mapped[str] = mapped_column(String(160), default="", server_default="")


class BillingDunningAttempt(Base):
    """One of the tries the failure of a payment opens for one open invoice, spaced by the policy of the tenant: the schedule
    holds the attempt until a run decides it with an outcome, or the invoice is no longer open and it is stopped without one.
    The attempt names the failed payment that opened the schedule."""

    __tablename__ = "billing_dunning_attempts"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "invoice_id", "attempt_no"),
        CheckConstraint("attempt_no > 0", name="billing_dunning_attempts_no"),
        CheckConstraint("state IN ('scheduled','done','stopped')", name="billing_dunning_attempts_state"),
        CheckConstraint("outcome IS NULL OR outcome IN ('paid','failed')", name="billing_dunning_attempts_outcome"),
        CheckConstraint("(state = 'scheduled') = (decided_at IS NULL)", name="billing_dunning_attempts_undecided"),
        CheckConstraint("(state = 'done') = (outcome IS NOT NULL)", name="billing_dunning_attempts_decided"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"))
    invoice_id: Mapped[str] = mapped_column(String(36), ForeignKey("billing_invoices.id"))
    payment_id: Mapped[str] = mapped_column(String(36), ForeignKey("billing_payments.id"))
    attempt_no: Mapped[int] = mapped_column(Integer)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state: Mapped[str] = mapped_column(String(9))
    outcome: Mapped[str | None] = mapped_column(String(7), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BillingDunningPolicy(Base):
    """The three spaces of days, growing, each from 1 to 60, that the tenant keeps between the tries of a failing invoice; the
    schedule of a tenant without a policy is spaced 3, 7 and 14 days. One row per tenant, changed by its next version."""

    __tablename__ = "billing_dunning_policies"
    __table_args__ = (
        CheckConstraint("day_1 BETWEEN 1 AND 60 AND day_2 BETWEEN 1 AND 60 AND day_3 BETWEEN 1 AND 60", name="billing_dunning_policies_days"),
        CheckConstraint("day_1 < day_2 AND day_2 < day_3", name="billing_dunning_policies_order"),
        CheckConstraint("version > 0", name="billing_dunning_policies_version"),
    )
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), primary_key=True)
    day_1: Mapped[int] = mapped_column(Integer)
    day_2: Mapped[int] = mapped_column(Integer)
    day_3: Mapped[int] = mapped_column(Integer)
    version: Mapped[int] = mapped_column(Integer)
    updated_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


@event.listens_for(BillingPlan.__table__, "after_create")
def seed_sqlite_plans(target, connection, **kwargs):
    """SQLite has no migration: the catalogue is seeded from the constant the application names."""
    if connection.dialect.name == "sqlite":
        connection.execute(target.insert(), [dict(code=code, name=name, period_days=days, grants_per_period=grants, price_minor=price, price_kind="assumed")
                                             for code, (name, days, grants, price) in PLANS.items()])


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
         OR NEW.trial_end IS NOT OLD.trial_end OR NEW.version <> OLD.version + 1
         OR NOT ((OLD.status = 'active' AND NEW.status = 'active' AND NEW.plan_code = OLD.plan_code AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'active' AND NEW.status = 'active' AND NEW.plan_code IS OLD.pending_plan AND NEW.plan_code IS NOT OLD.plan_code
                     AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'active' AND NEW.status = 'past_due' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS OLD.pending_plan AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'active' AND NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'past_due' AND NEW.status = 'active' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS OLD.pending_plan AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'past_due' AND NEW.status = 'unpaid' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS OLD.pending_plan AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'past_due' AND NEW.status = 'past_due' AND NEW.plan_code IS OLD.pending_plan AND NEW.pending_plan IS NULL AND NEW.plan_code IS NOT OLD.plan_code AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'past_due' AND NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'unpaid' AND NEW.status = 'active' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS OLD.pending_plan AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'unpaid' AND NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)
                 OR (OLD.status = 'canceled' AND NEW.status = 'ended' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NOT NULL))
       BEGIN SELECT RAISE(ABORT,'A plan waits for the next period before it takes over; an active subscription is cancelled before it ends'); END""",
    """CREATE TRIGGER IF NOT EXISTS subscription_period_first BEFORE INSERT ON subscription_periods
       WHEN NEW.granted <> 0 OR NEW.closed_at IS NOT NULL OR NEW.ends_at <= NEW.starts_at
         OR NOT EXISTS (SELECT 1 FROM subscriptions s WHERE s.tenant_id=NEW.tenant_id AND s.id=NEW.subscription_id
                          AND s.status IN ('active','past_due') AND s.plan_code=NEW.plan_code)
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
                          AND p.closed_at IS NULL AND s.status NOT IN ('ended','unpaid') AND s.plan_code=p.plan_code)
       BEGIN SELECT RAISE(ABORT,'Work is granted in the open period of a subscription that has not ended'); END""",
    """CREATE TRIGGER IF NOT EXISTS work_grant_fixed BEFORE UPDATE ON work_grants
       BEGIN SELECT RAISE(ABORT,'Work grants are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS work_grant_kept BEFORE DELETE ON work_grants
       BEGIN SELECT RAISE(ABORT,'Work grants are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_tax_rate_fixed BEFORE UPDATE ON billing_tax_rates
       BEGIN SELECT RAISE(ABORT,'Tax rates are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_tax_rate_kept BEFORE DELETE ON billing_tax_rates
       BEGIN SELECT RAISE(ABORT,'Tax rates are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_invoice_line_fixed BEFORE UPDATE ON billing_invoice_lines
       BEGIN SELECT RAISE(ABORT,'Invoice lines are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_invoice_line_kept BEFORE DELETE ON billing_invoice_lines
       BEGIN SELECT RAISE(ABORT,'Invoice lines are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_invoice_line_first BEFORE INSERT ON billing_invoice_lines
       WHEN NEW.kind <> 'period_price' OR NEW.quantity <> 1 OR NEW.amount_minor <> NEW.unit_amount_minor * NEW.quantity
         OR NEW.amount_minor < 0 OR NEW.period_end <= NEW.period_start
         OR NOT EXISTS (SELECT 1 FROM billing_invoices i WHERE i.tenant_id=NEW.tenant_id AND i.id=NEW.invoice_id
                          AND i.status='draft' AND i.subtotal_minor = NEW.amount_minor)
       BEGIN SELECT RAISE(ABORT,'The line of a draft is one unit at the subtotal of that draft'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_invoice_first BEFORE INSERT ON billing_invoices
       WHEN NEW.status <> 'draft' OR NEW.version <> 1 OR NEW.number < 1 OR NEW.subtotal_minor < 0
         OR NEW.issued_at IS NOT NULL OR NEW.issued_by IS NOT NULL OR NEW.voided_at IS NOT NULL OR NEW.void_reason IS NOT NULL
         OR NEW.tax_name IS NOT NULL OR NEW.tax_rate_per_mille IS NOT NULL OR NEW.tax_minor IS NOT NULL OR NEW.total_minor IS NOT NULL
         OR NOT EXISTS (SELECT 1 FROM subscription_periods p WHERE p.tenant_id=NEW.tenant_id AND p.id=NEW.period_id)
       BEGIN SELECT RAISE(ABORT,'An invoice starts as a draft of a period of its own tenant, at version 1, with no totals'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_invoice_step BEFORE UPDATE ON billing_invoices
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.period_id IS NOT OLD.period_id
         OR NEW.number IS NOT OLD.number OR NEW.created_at IS NOT OLD.created_at OR NEW.version <> OLD.version + 1
         OR NOT ((OLD.status = 'draft' AND NEW.status = 'open' AND NEW.paid_at IS NULL AND NEW.issued_at IS NOT NULL AND NEW.issued_by IS NOT NULL
                  AND NEW.tax_name IS COALESCE((SELECT r.name FROM billing_tax_rates r WHERE r.tenant_id = NEW.tenant_id
                                                AND r.effective_from <= NEW.issued_at ORDER BY r.effective_from DESC LIMIT 1),
                                               'Chưa có tỷ lệ thuế')
                  AND NEW.tax_rate_per_mille IS COALESCE((SELECT r.rate_per_mille FROM billing_tax_rates r WHERE r.tenant_id = NEW.tenant_id
                                                          AND r.effective_from <= NEW.issued_at ORDER BY r.effective_from DESC LIMIT 1), 0)
                  AND NEW.tax_rate_per_mille BETWEEN 0 AND 1000
                  AND NEW.tax_minor = (NEW.subtotal_minor * NEW.tax_rate_per_mille * 2 + 1000) / 2000
                  AND NEW.total_minor = NEW.subtotal_minor + NEW.tax_minor AND NEW.subtotal_minor = OLD.subtotal_minor
                  AND NEW.voided_at IS NULL AND NEW.void_reason IS NULL)
              OR (OLD.status = 'open' AND NEW.status = 'void' AND NEW.paid_at IS NULL AND NEW.voided_at IS NOT NULL
                  AND length(trim(NEW.void_reason)) > 0 AND NEW.subtotal_minor = OLD.subtotal_minor
                  AND NEW.issued_at IS OLD.issued_at AND NEW.issued_by IS OLD.issued_by AND NEW.tax_name IS OLD.tax_name
                  AND NEW.tax_rate_per_mille IS OLD.tax_rate_per_mille AND NEW.tax_minor IS OLD.tax_minor
                  AND NEW.total_minor IS OLD.total_minor
                  AND NOT EXISTS (SELECT 1 FROM billing_credits c WHERE c.tenant_id=NEW.tenant_id AND c.kind='use' AND c.invoice_id=NEW.id)
                  AND NOT EXISTS (SELECT 1 FROM billing_payments p WHERE p.tenant_id=NEW.tenant_id AND p.invoice_id=NEW.id AND p.status='succeeded'))
              OR (OLD.status = 'open' AND NEW.status = 'paid' AND NEW.paid_at IS NOT NULL
                  AND NEW.subtotal_minor = OLD.subtotal_minor AND NEW.issued_at IS OLD.issued_at AND NEW.issued_by IS OLD.issued_by
                  AND NEW.tax_name IS OLD.tax_name AND NEW.tax_rate_per_mille IS OLD.tax_rate_per_mille AND NEW.tax_minor IS OLD.tax_minor
                  AND NEW.total_minor IS OLD.total_minor AND NEW.total_minor IS NOT NULL AND NEW.voided_at IS NULL AND NEW.void_reason IS NULL
                  AND (SELECT COALESCE(SUM(c.amount_minor),0) FROM billing_credits c WHERE c.tenant_id=NEW.tenant_id AND c.kind='use' AND c.invoice_id=NEW.id)
                    + (SELECT COALESCE(SUM(p.amount_minor - (SELECT COALESCE(SUM(r.amount_minor),0) FROM billing_refunds r
                                                             WHERE r.tenant_id=p.tenant_id AND r.payment_id=p.id AND r.status='recorded')),0)
                       FROM billing_payments p WHERE p.tenant_id=NEW.tenant_id AND p.invoice_id=NEW.id AND p.status='succeeded')
                    >= NEW.total_minor)
              OR (OLD.status = 'paid' AND NEW.status = 'open' AND NEW.paid_at IS NULL
                  AND NEW.subtotal_minor = OLD.subtotal_minor AND NEW.issued_at IS OLD.issued_at AND NEW.issued_by IS OLD.issued_by
                  AND NEW.tax_name IS OLD.tax_name AND NEW.tax_rate_per_mille IS OLD.tax_rate_per_mille AND NEW.tax_minor IS OLD.tax_minor
                  AND NEW.total_minor IS OLD.total_minor AND NEW.total_minor IS NOT NULL AND NEW.voided_at IS NULL AND NEW.void_reason IS NULL
                  AND (SELECT COALESCE(SUM(c.amount_minor),0) FROM billing_credits c WHERE c.tenant_id=NEW.tenant_id AND c.kind='use' AND c.invoice_id=NEW.id)
                    + (SELECT COALESCE(SUM(p.amount_minor - (SELECT COALESCE(SUM(r.amount_minor),0) FROM billing_refunds r
                                                             WHERE r.tenant_id=p.tenant_id AND r.payment_id=p.id AND r.status='recorded')),0)
                       FROM billing_payments p WHERE p.tenant_id=NEW.tenant_id AND p.invoice_id=NEW.id AND p.status='succeeded')
                    < NEW.total_minor))
       BEGIN SELECT RAISE(ABORT,'Issuing records the tax in force at the moment of issuing, and nothing else moves'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_credit_first BEFORE INSERT ON billing_credits
       WHEN NEW.kind NOT IN ('grant','use','expire') OR NEW.amount_minor <= 0
         OR (NEW.kind = 'grant' AND (NEW.invoice_id IS NOT NULL OR NEW.credit_id IS NOT NULL))
         OR (NEW.kind = 'use' AND (NEW.invoice_id IS NULL OR NEW.credit_id IS NOT NULL OR NEW.expires_at IS NOT NULL))
         OR (NEW.kind = 'expire' AND (NEW.invoice_id IS NOT NULL OR NEW.credit_id IS NULL OR NEW.expires_at IS NOT NULL))
         OR (NEW.invoice_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM billing_invoices i
                                                        WHERE i.tenant_id=NEW.tenant_id AND i.id=NEW.invoice_id))
         OR (NEW.credit_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM billing_credits c
                                                       WHERE c.tenant_id=NEW.tenant_id AND c.id=NEW.credit_id))
       BEGIN SELECT RAISE(ABORT,'A credit carries the shape of its kind, a positive amount and references of its own tenant'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_credit_fixed BEFORE UPDATE ON billing_credits
       BEGIN SELECT RAISE(ABORT,'Credits are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_credit_kept BEFORE DELETE ON billing_credits
       BEGIN SELECT RAISE(ABORT,'Credits are append-only'); END""",
    # Part three: the payments of an open invoice, their refunds and the dunning schedule. A payment is written pending and
    # its row then moves once, to the answer of the gateway; a refund climbs requested -> approved | rejected -> recorded;
    # an attempt is decided once, with an outcome, or stopped without one; a policy is changed by its next version. Nothing
    # of the four is ever deleted.
    """CREATE TRIGGER IF NOT EXISTS billing_payment_first BEFORE INSERT ON billing_payments
       WHEN NOT EXISTS (SELECT 1 FROM billing_invoices i WHERE i.tenant_id=NEW.tenant_id AND i.id=NEW.invoice_id)
       BEGIN SELECT RAISE(ABORT,'A payment belongs to an invoice of its own tenant'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_payment_step BEFORE UPDATE ON billing_payments
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.invoice_id IS NOT OLD.invoice_id
         OR NEW.amount_minor IS NOT OLD.amount_minor OR NEW.simulated_outcome IS NOT OLD.simulated_outcome OR NEW.gateway IS NOT OLD.gateway
         OR NEW.note IS NOT OLD.note OR NEW.request_key IS NOT OLD.request_key OR NEW.request_digest IS NOT OLD.request_digest
         OR NEW.created_by IS NOT OLD.created_by OR NEW.created_at IS NOT OLD.created_at
         OR NOT ((OLD.status = 'pending' AND NEW.status = 'succeeded' AND NEW.reference <> '' AND NEW.failure = '' AND NEW.decided_at IS NOT NULL)
                 OR (OLD.status = 'pending' AND NEW.status = 'failed' AND NEW.reference = '' AND NEW.failure <> '' AND NEW.decided_at IS NOT NULL))
       BEGIN SELECT RAISE(ABORT,'payment_state'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_payment_fixed BEFORE DELETE ON billing_payments
       BEGIN SELECT RAISE(ABORT,'Payments are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_refund_first BEFORE INSERT ON billing_refunds
       WHEN NOT EXISTS (SELECT 1 FROM billing_payments p WHERE p.tenant_id=NEW.tenant_id AND p.id=NEW.payment_id)
       BEGIN SELECT RAISE(ABORT,'A refund belongs to a payment of its own tenant'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_refund_step BEFORE UPDATE ON billing_refunds
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.payment_id IS NOT OLD.payment_id
         OR NEW.amount_minor IS NOT OLD.amount_minor OR NEW.reason IS NOT OLD.reason OR NEW.request_key IS NOT OLD.request_key
         OR NEW.request_digest IS NOT OLD.request_digest OR NEW.created_by IS NOT OLD.created_by OR NEW.created_at IS NOT OLD.created_at
         OR NEW.version <> OLD.version + 1
         OR NOT ((OLD.status = 'requested' AND (NEW.status = 'approved' OR NEW.status = 'rejected') AND NEW.decided_by IS NOT NULL
                  AND NEW.decided_at IS NOT NULL AND NEW.recorded_at IS NULL AND NEW.record_reference = '')
                 OR (OLD.status = 'approved' AND NEW.status = 'recorded' AND NEW.decided_by IS OLD.decided_by AND NEW.decided_at IS OLD.decided_at
                     AND NEW.decision_note IS OLD.decision_note AND NEW.recorded_at IS NOT NULL AND NEW.record_reference <> ''))
       BEGIN SELECT RAISE(ABORT,'refund_state'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_refund_fixed BEFORE DELETE ON billing_refunds
       BEGIN SELECT RAISE(ABORT,'Refunds are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_dunning_attempt_first BEFORE INSERT ON billing_dunning_attempts
       WHEN NOT EXISTS (SELECT 1 FROM billing_invoices i WHERE i.tenant_id=NEW.tenant_id AND i.id=NEW.invoice_id)
         OR NOT EXISTS (SELECT 1 FROM billing_payments p WHERE p.tenant_id=NEW.tenant_id AND p.id=NEW.payment_id)
       BEGIN SELECT RAISE(ABORT,'An attempt belongs to an invoice and a payment of its own tenant'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_dunning_attempt_step BEFORE UPDATE ON billing_dunning_attempts
       WHEN NEW.id IS NOT OLD.id OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.invoice_id IS NOT OLD.invoice_id OR NEW.payment_id IS NOT OLD.payment_id
         OR NEW.attempt_no IS NOT OLD.attempt_no OR NEW.scheduled_for IS NOT OLD.scheduled_for OR NEW.created_at IS NOT OLD.created_at
         OR NOT ((OLD.state = 'scheduled' AND NEW.state = 'done' AND (NEW.outcome = 'paid' OR NEW.outcome = 'failed') AND NEW.decided_at IS NOT NULL)
                 OR (OLD.state = 'scheduled' AND NEW.state = 'stopped' AND NEW.outcome IS NULL AND NEW.decided_at IS NOT NULL))
       BEGIN SELECT RAISE(ABORT,'dunning_state'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_dunning_attempt_fixed BEFORE DELETE ON billing_dunning_attempts
       BEGIN SELECT RAISE(ABORT,'Attempts are append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_dunning_policy_step BEFORE UPDATE ON billing_dunning_policies
       WHEN NEW.tenant_id IS NOT OLD.tenant_id OR NEW.version <> OLD.version + 1
       BEGIN SELECT RAISE(ABORT,'A policy is changed by its next version'); END""",
    """CREATE TRIGGER IF NOT EXISTS billing_dunning_policy_fixed BEFORE DELETE ON billing_dunning_policies
       BEGIN SELECT RAISE(ABORT,'Policies are append-only'); END""",
)


@event.listens_for(Base.metadata, "after_create")
def install_sqlite_guards(metadata, connection, **kwargs):
    if connection.dialect.name == "sqlite":
        for guard in GUARDS:
            connection.exec_driver_sql(guard)


__all__ = ["BillingPlan", "Subscription", "SubscriptionPeriod", "WorkGrant", "BillingTaxRate", "BillingInvoice", "BillingInvoiceLine",
           "BillingCredit", "BillingPayment", "BillingRefund", "BillingDunningAttempt", "BillingDunningPolicy"]
