"""Billing (module SAA-05, sandbox without a payment provider): one subscription per tenant, divided into numbered periods.
A plan change waits for the next period; a cancellation keeps the entitlement until the current period ends; a subscription
may start with a trial, whose period grants work under the limit of the plan and gets no invoice. Before work is granted,
the ledger of periods is brought up to the clock and the grant is counted in the period that holds the moment. Which period
and plan are in force is computed when the subscription is read, never stored. A failed payment makes an active subscription
past_due: it runs with a debt, and when its schedule of tries is spent it is unpaid, where nothing moves until it pays again
or is cancelled."""

import hashlib
import json
from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .billing_models import BillingPlan
from .billing_models import Subscription
from .billing_models import SubscriptionPeriod as Period
from .billing_models import WorkGrant as Grant
from .database import get_db
from .models import AuditEvent, User, new_id, utcnow
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/billing", tags=["Billing"])
POLICY = "period-entitlement/1"
CODE = r"^[a-z][a-z0-9-]{1,31}$"


class Subscribe(BaseModel):
    """The plan a tenant starts on; there is no price to pay in the sandbox. A subscription may start with a trial of up to
    thirty days: period 1 is then the trial, carries no invoice and grants work under the limit of the plan."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    plan_code: str = Field(pattern=CODE)
    trial_days: int = Field(default=0, ge=0, le=30)


class Change(BaseModel):
    """The plan the subscription moves to from the next period, and the version of the subscription the administrator read."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    plan_code: str = Field(pattern=CODE)
    version: int = Field(ge=1)


class Cancel(BaseModel):
    """The version of the subscription the administrator read before cancelling it."""
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)


class Work(BaseModel):
    """One unit of work to be granted; the request key makes a request sent again return the same grant."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    request_key: str = Field(min_length=8, max_length=96)
    work: str = Field(min_length=1, max_length=160)


def clock(db):
    return db.scalar(text("SELECT clock_timestamp()")) if db.get_bind().dialect.name == "postgresql" else utcnow()


def zone(value):
    """A time of a column as UTC: SQLite hands column times back without their zone."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def stamp(value):
    return None if value is None else zone(value).isoformat()


def catalog(db):
    """The plan catalogue as the database holds it: code -> (days per period, units of work granted per period)."""
    return {plan.code: (plan.period_days, plan.grants_per_period) for plan in db.scalars(select(BillingPlan))}


def window(subscription, last, now, plans):
    """The period that holds `now`: its number, its plan and its bounds, or None when nothing is in force. An ended or an
    unpaid subscription has nothing in force; a past_due one runs as an active one with a debt. A period past the last one
    written is derived from the plan in force, so reading needs no write; the plan waiting for the next period is the plan
    of every period after the last one written."""
    if subscription.status in ("ended", "unpaid"):
        return None
    number, plan, start, end = last.period, last.plan_code, zone(last.starts_at), zone(last.ends_at)
    if now < end:
        return number, plan, start, end
    if subscription.status not in ("active", "past_due"):
        return None
    plan = subscription.pending_plan or plan
    number, start = number + 1, end
    days = timedelta(days=plans[plan][0])
    while start + days <= now:
        number, start = number + 1, start + days
    return number, plan, start, start + days


def last_period(db, subscription):
    return db.scalar(select(Period).where(Period.tenant_id == subscription.tenant_id, Period.subscription_id == subscription.id)
                     .order_by(Period.period.desc()).limit(1))


def settle(db, subscription, now, plans):
    """Bring the ledger of periods up to `now`, one step at a time as the database checks: a period whose end has passed is
    closed, the period the clock entered is opened on the plan in force, and a cancelled subscription ends with its period.
    Nothing moves while the subscription is unpaid: it pays again first. Returns the period that holds `now`, or None when
    nothing is in force."""
    if subscription.status == "unpaid":
        return None
    while True:
        last = last_period(db, subscription)
        if now < zone(last.ends_at):
            return last
        if subscription.status == "ended":
            # It ended with its period when that period closed; there is nothing left to bring up to the clock.
            return None
        last.closed_at = now
        db.flush()
        if subscription.status not in ("active", "past_due"):
            subscription.status, subscription.ended_at, subscription.version = "ended", zone(last.ends_at), subscription.version + 1
            db.flush()
            return None
        if subscription.pending_plan:
            # The plan that waited becomes the plan in force before the period that runs on it is written, for a
            # subscription past due as for an active one: it runs with a debt, and nothing else changes.
            subscription.plan_code, subscription.pending_plan, subscription.version = subscription.pending_plan, None, subscription.version + 1
            db.flush()
        db.add(Period(id=new_id(), tenant_id=subscription.tenant_id, subscription_id=subscription.id, period=last.period + 1, plan_code=subscription.plan_code,
                      starts_at=zone(last.ends_at), ends_at=zone(last.ends_at) + timedelta(days=plans[subscription.plan_code][0]), closed_at=None, granted=0,
                      created_at=now))
        db.flush()


def entitlement(subscription, last, now, plans):
    """What the tenant may do in the period that holds `now`: in force until the plan's limit of work is used up."""
    held = window(subscription, last, now, plans)
    if held is None:
        return {"state": "none", "period": None, "plan": None, "starts_at": None, "ends_at": None, "grants_limit": None, "grants_used": None}
    number, plan, start, end = held
    used = last.granted if number == last.period else 0
    return {"state": "active" if used < plans[plan][1] else "limited", "period": number, "plan": plan, "starts_at": start.isoformat(), "ends_at": end.isoformat(),
            "grants_limit": plans[plan][1], "grants_used": used}


def view(db, subscription, now, plans):
    periods = db.scalars(select(Period).where(Period.tenant_id == subscription.tenant_id, Period.subscription_id == subscription.id).order_by(Period.period)).all()
    last = periods[-1]
    # A cancelled subscription whose last period is over has ended, whether or not a write has closed that period yet.
    ended = subscription.status == "ended" or (subscription.status == "canceled" and now >= zone(last.ends_at))
    return {"id": subscription.id, "tenant_id": subscription.tenant_id, "policy": POLICY, "at": now.isoformat(),
            "status": "ended" if ended else subscription.status, "plan": subscription.plan_code, "pending_plan": subscription.pending_plan,
            "version": subscription.version, "author_id": subscription.author_id, "created_at": stamp(subscription.created_at),
            "trial_end": stamp(subscription.trial_end),
            "ended_at": (stamp(subscription.ended_at) or zone(last.ends_at).isoformat()) if ended else None,
            "periods": [{"period": p.period, "plan": p.plan_code, "starts_at": stamp(p.starts_at), "ends_at": stamp(p.ends_at), "closed_at": stamp(p.closed_at),
                         "grants": p.granted, "state": "closed" if p.closed_at is not None else "open" if now < zone(p.ends_at) else "past"} for p in periods],
            "granted": sum(p.granted for p in periods), "entitlement": entitlement(subscription, last, now, plans)}


def grant_view(grant):
    return {"id": grant.id, "period": grant.period, "work": grant.work, "actor_id": grant.actor_id, "created_at": stamp(grant.created_at)}


def staff(db, user, tenant_id, min_role="viewer"):
    """The membership of a staff member of the tenant. A client contact has no business with the subscription of the agency
    and is refused as for an id that exists nowhere."""
    membership = require_tenant(db, user, tenant_id, min_role)
    if membership.role == "client_viewer":
        raise HTTPException(404, "Resource not found")
    return membership


def fetch(db, tenant_id, lock=False):
    """The subscription of the tenant, or 404. A write holds its row until commit: every write first brings the ledger of
    periods up to the clock, so the writes of one subscription run one at a time. No client contact writes here, so the row
    lock never sits on a path that the update policy keeps from a client."""
    stmt = select(Subscription).where(Subscription.tenant_id == tenant_id)
    subscription = db.scalar(stmt.with_for_update() if lock and db.get_bind().dialect.name == "postgresql" else stmt)
    if not subscription:
        raise HTTPException(404, "Resource not found")
    return subscription


def audit(db, user, event, subscription, **details):
    """Every write of this module is a staff action, so each one reaches the audit trail."""
    db.add(AuditEvent(tenant_id=subscription.tenant_id, user_id=user.id, event=event, subject_id=subscription.id, details=details))


@router.get("/plans")
def list_plans(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id)
    # The assumed sandbox price of a plan travels with the plan (integer minor units; the kind says it is assumed) so that the
    # page can label it; no real currency has been chosen, so nothing here names one.
    return [{"code": plan.code, "name": plan.name, "period_days": plan.period_days, "grants_per_period": plan.grants_per_period,
             "price_minor": plan.price_minor, "price_kind": plan.price_kind}
            for plan in db.scalars(select(BillingPlan).order_by(BillingPlan.grants_per_period))]


@router.post("/subscription", status_code=201)
def subscribe(tenant_id: str, body: Subscribe, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id, "admin")
    plans = catalog(db)
    # A plan that exists nowhere reads as not found, for everyone alike.
    if body.plan_code not in plans:
        raise HTTPException(404, "Resource not found")
    now = clock(db)
    prior = db.scalar(select(Subscription).where(Subscription.tenant_id == tenant_id))
    if prior:
        # The same request sent again gives the same subscription; the tenant has one subscription.
        if (prior.plan_code, prior.status, prior.version, prior.pending_plan) == (body.plan_code, "active", 1, None):
            result = view(db, prior, now, plans)
            db.commit()
            return result
        raise HTTPException(409, "The tenant already has a subscription")
    subscription = Subscription(id=new_id(), tenant_id=tenant_id, plan_code=body.plan_code, pending_plan=None, status="active", version=1, author_id=user.id,
                                created_at=now, trial_end=now + timedelta(days=body.trial_days) if body.trial_days else None)
    db.add(subscription)
    try:
        db.flush()
    except IntegrityError:
        # The same tenant subscribed twice at once; the first one holds.
        db.rollback()
        raise HTTPException(409, "The tenant already has a subscription") from None
    # The period row stands before the view is read: the database itself checks that period 1 runs on the plan in force.
    # With trial days, period 1 is the trial and lasts trial_days instead of one period of the plan; nothing is invoiced for it.
    db.add(Period(id=new_id(), tenant_id=tenant_id, subscription_id=subscription.id, period=1, plan_code=body.plan_code, starts_at=now,
                  ends_at=now + (timedelta(days=body.trial_days) if body.trial_days else timedelta(days=plans[body.plan_code][0])),
                  closed_at=None, granted=0, created_at=now))
    db.flush()
    audit(db, user, "billing.subscribed", subscription, plan=body.plan_code)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, subscription, now, plans)
    db.commit()
    return result


@router.get("/subscription")
def read_subscription(tenant_id: str, optional: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """`optional` answers null for a tenant without a subscription: a page that asks before there is one is not at fault."""
    staff(db, user, tenant_id)
    if optional and not db.scalar(select(Subscription.id).where(Subscription.tenant_id == tenant_id)):
        return None
    subscription = fetch(db, tenant_id)
    return view(db, subscription, clock(db), catalog(db))


@router.post("/subscription/change")
def change_plan(tenant_id: str, body: Change, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id, "admin")
    subscription = fetch(db, tenant_id, lock=True)
    now, plans = clock(db), catalog(db)
    settle(db, subscription, now, plans)
    if subscription.status in ("past_due", "unpaid"):
        raise HTTPException(409, "Thuê bao đang nợ hoặc chưa thanh toán nên không đổi gói")
    if body.plan_code not in plans:
        raise HTTPException(404, "Resource not found")
    if subscription.status != "active":
        raise HTTPException(409, "A cancelled subscription does not change its plan")
    if body.version != subscription.version:
        raise HTTPException(409, "The subscription changed since it was read")
    if body.plan_code in (subscription.plan_code, subscription.pending_plan):
        raise HTTPException(422, "The subscription is on this plan or already waits for it")
    waiting_for = subscription.pending_plan
    subscription.pending_plan, subscription.version = body.plan_code, subscription.version + 1
    db.flush()
    audit(db, user, "billing.plan_changed", subscription, plan=body.plan_code, waiting_for=waiting_for)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, subscription, now, plans)
    db.commit()
    return result


@router.post("/subscription/cancel")
def cancel(tenant_id: str, body: Cancel, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id, "admin")
    subscription = fetch(db, tenant_id, lock=True)
    now, plans = clock(db), catalog(db)
    held = settle(db, subscription, now, plans)
    if subscription.status not in ("active", "past_due", "unpaid"):
        raise HTTPException(409, "The subscription is already cancelled or ended")
    if body.version != subscription.version:
        raise HTTPException(409, "The subscription changed since it was read")
    # The entitlement lasts until the current period ends; nothing is deleted. When nothing is in force, the end named is
    # the end of the last period written.
    subscription.status, subscription.pending_plan, subscription.version = "canceled", None, subscription.version + 1
    db.flush()
    audit(db, user, "billing.canceled", subscription, ends_at=zone((held or last_period(db, subscription)).ends_at).isoformat())
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, subscription, now, plans)
    db.commit()
    return result


@router.post("/grants", status_code=201)
def grant_work(tenant_id: str, body: Work, user: User = Depends(current_user), db: Session = Depends(get_db)):
    staff(db, user, tenant_id, "editor")
    subscription = fetch(db, tenant_id, lock=True)
    now, plans = clock(db), catalog(db)
    fingerprint = hashlib.sha256(json.dumps([body.work], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    # The acceptance signal: the ledger of periods is reconciled with the clock before the work is counted in the period
    # that holds the moment.
    held = settle(db, subscription, now, plans)
    prior = db.scalar(select(Grant).where(Grant.tenant_id == tenant_id, Grant.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for other work")
        # The same request sent again gives the same grant, and is not counted twice.
        result = view(db, subscription, now, plans) | {"grant": grant_view(prior)}
        db.commit()
        return result
    if subscription.status == "unpaid":
        # A subscription that has not paid is frozen: no work while it owes, though everything stands.
        db.commit()
        raise HTTPException(403, "Thuê bao chưa thanh toán nên không cấp việc")
    if held is None:
        # A refusal leaves one trace: the ledger of periods now shows that the subscription has ended.
        db.commit()
        raise HTTPException(403, "The subscription has ended; no work can be granted")
    if held.granted >= plans[held.plan_code][1]:
        db.commit()
        raise HTTPException(403, "The plan allows no more work in this period")
    # The row of the subscription is held, so the count of the period moves under one writer; the database keeps the step to one.
    held.granted += 1
    db.flush()
    grant = Grant(id=new_id(), tenant_id=tenant_id, subscription_id=subscription.id, period=held.period, request_key=body.request_key,
                  request_digest=fingerprint, work=body.work, actor_id=user.id, created_at=now)
    db.add(grant)
    try:
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first request is the grant.
        db.rollback()
        raise HTTPException(409, "The request key was already used; send the request again") from None
    audit(db, user, "billing.work_granted", subscription, period=held.period, plan=held.plan_code)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, subscription, now, plans) | {"grant": grant_view(grant)}
    db.commit()
    return result
