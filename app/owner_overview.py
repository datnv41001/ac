"""One screen for the owner of the business (AD-27): for one month the money spent and its cap, the work, the customers and the revenue;
and, as of now, the risks and the decisions that wait. Everything is derived on read from the records of the other screens and names the
screen it comes from. A figure without a record is null, never zero. Batched journal queries serve all campaigns, so the number of queries
does not grow with them."""
from datetime import timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, select, tuple_
from sqlalchemy.orm import Session

from . import brand_memory, localization
from .billing import clock
from .billing_models import BillingInvoice, BillingRefund
from .campaign_operations import OP, state_of
from .campaign_planner import revisions
from .campaign_schedule import plan_day
from .database import get_db
from .knowledge_models import KnowledgeCommand
from .knowledge_store import aware, missing, parse_time
from .models import ActionRequest, Brand, Campaign, Client, Deliverable, Membership, User
from .period_report import ZONE_NOTE, Month, _number, _period, _start, ledger, month_of
from .product_guide_studio import readable
from .security import current_user, require_tenant
from .spend_lock import could_spend, current
from .task_stop import tasks

router = APIRouter(prefix="/api/tenants/{tenant_id}", tags=["Owner overview"])
PLANS, SANDBOX = ("campaign_plan", "campaign_plan_approve"), ("campaign_sandbox_v1", OP)
MAX_CAMPAIGNS, MAX_DECISIONS, NEAR_CAP_PERCENT = 100, 20, 80
FIGURES = ("spent_vnd", "cap_vnd", "used_vnd", "remaining_vnd", "finished", "running", "late", "requests", "customers", "revenue_vnd")
KINDS = ("plan", "spend_lock", "action", "assign_request", "document", "refund", "brand_memory", "optimization", "external_action")  # the order of the list
LIMITS = ["All money is simulated VND of the lab; it is not matched with a bank, an advertising account or an ERP.",
          "Money spent is the cost of the actions that ran. Production cost and AI cost are on the campaign and operations screens.",
          "The cap belongs to the whole approved plan or its spend lock, not to one month.",
          "Work is counted from approved plans; a customer is one order confirmed and not cancelled in the month, or one completed visit.",
          "Brand memory groups actionable proposals per brand with a listed campaign. Translations have their own on-demand queue. Decisions on positioning drafts and discovery answers are not listed; quotes and contracts wait for the customer."]


def _source(campaign, area=None, screen="campaigns"):
    return {"screen": screen, "brand": campaign.brand_id, "campaign": campaign.id, **({"area": area} if area else {})}


def _known(row):
    """When the business knew it: a customer's decision counts from its own time, whenever the team recorded it."""
    accepted = row.result["value"].get("acceptance") if row.result.get("kind") == "unit_receipt" else None
    return parse_time(accepted["at"]) if accepted else aware(row.effective_at)


def _state(rows, at):
    """The plan in force and the sandbox as they stood at that moment."""
    rows = [row for row in rows if _known(row) <= at]
    plans = revisions(row for row in rows if row.operation in PLANS)
    return plans, next((p for p in plans if p["status"] == "approved"), None), state_of(row for row in rows if row.operation in SANDBOX)


def _money(plan, state, approvers):
    """The cap in force and what counts against it, by the rule that refuses an action: spend of earlier plans counts too.
    `approvers` is None for an ended month: who left since then does not change what the month had."""
    if not plan:
        return None, None, None, None
    lock, actions = current(state, plan), state["actions"].values()
    lock = lock if lock and (approvers is None or {lock["owner_id"], lock["approved_by"]} <= approvers) else None
    cap = lock["cap_vnd"] if lock else plan["budget_vnd"]
    used = sum(a["cost_vnd"] for a in actions if a["state"] == "executed" or a["plan_id"] == plan["id"] and a["state"] in ("authorized", "failed"))
    return lock, cap, used, cap - used


def _open_work(plan, state, at):
    """(running, late, days, stopped): tasks not accepted yet. Late: past its day, or moved past it by a recorded delay."""
    rows = [t for t in tasks(plan, state, at) if t["status"] != "done"]
    today = (plan_day(at) - plan_day(parse_time(plan["approval"]["at"]))).days + 1
    slips = {t["output"]: max(today, t["effective_due_day"]) - t["due_day"] for t in rows}
    late = {name: days for name, days in slips.items() if days > 0}
    return len(rows) - len(late), late, [t["output"] for t in rows if t["status"] == "stop"]


def _finished(rows, month):
    last = {}
    for event in sorted((r.result for r in rows if r.result.get("kind") == "unit_receipt"), key=lambda e: e["sequence"]):
        if month_of(parse_time(event["value"]["acceptance"]["at"])) == month:
            last[event["entity_id"]] = event["value"]["acceptance"]["status"]
    return sum(status != "rejected" for status in last.values())


def _month(campaign, rows, number, running, closing, approvers):
    """The figures of one campaign for the month; what no record measured stays None."""
    month, sandbox = _start(number).strftime("%Y-%m"), [r for r in rows if r.operation in SANDBOX]
    _, plan, state = _state(rows, closing)
    everything, book = state_of(sandbox), ledger(sandbox)
    lock, cap, used, left = _money(plan, state, approvers)
    spent = [a["cost_vnd"] for a in everything["actions"].values() if a["state"] == "executed" and month_of(parse_time(a["executed_at"])) == month]
    asked = sum(month_of(parse_time(r["occurred_at"])) == month for k in ("leads", "appointments") for r in everything[k].values())
    visits = sum(a["state"] == "completed" and month_of(parse_time(a["last_event_at"])) == month for a in everything["appointments"].values())
    sold, undone = ({e["rfq_id"] for e in book if e["kind"] == kind and e["month"] == month} for kind in ("sale", "cancellation"))
    period, finished = _period(number, book, number if running else -1), _finished(sandbox, month)
    working, late, _ = _open_work(plan, state, closing) if plan else (None, None, None)
    return {"id": campaign.id, "name": campaign.name, "client": campaign.client, "spent_vnd": sum(spent) if spent else None, "cap_vnd": cap,
            "cap_from": None if not plan else "spend_lock" if lock else "plan_budget", "used_vnd": used, "remaining_vnd": left,
            "finished": finished if plan or finished else None, "running": working, "late": len(late) if plan else None,
            "requests": asked or None, "customers": len(sold - undone) + visits or None, "revenue_vnd": period["figures"]["net_vnd"],
            "later_changes": period["later_changes"], "sources": {name: _source(campaign, area) for name, area in (
                ("money", "execution"), ("work", "production"), ("customers", "sales"), ("revenue", "sales"))}}


def _risks(campaign, plan, state, now, approvers):
    if not plan:
        return []
    found, own = [], [a for a in state["actions"].values() if a["plan_id"] == plan["id"]]

    def risk(kind, area, **fields):
        found.append({"kind": kind, "campaign": campaign.name, **fields, "source": _source(campaign, area)})
    lock, cap, used, _ = _money(plan, state, approvers)
    if used and used * 100 >= cap * NEAR_CAP_PERCENT:
        risk("over_cap" if used > cap else "near_cap", "execution", percent=used * 100 // cap if cap else None, used_vnd=used, cap_vnd=cap)
    if not lock and (held := [a for a in own if a["state"] in ("scheduled", "authorized", "failed") and could_spend(a)]):
        risk("no_spend_lock", "execution", count=len(held))
    if failed := sum(a["state"] == "failed" for a in own):
        risk("failed_action", "execution", count=failed)
    _, late, stopped = _open_work(plan, state, now)
    if late:
        risk("late_work", "production", count=len(late), days=max(late.values()), names=list(late))
    if stopped:
        risk("stopped_work", "production", count=len(stopped), names=stopped)
    return found


def _decisions(campaign, plans, plan, state, me):
    """What waits for an approver. `yours` is true when this person may decide it on the screen it links to."""
    def item(kind, ident, subject, area, yours=True, **fields):
        return {"kind": kind, "id": ident, "subject": subject, "campaign": campaign.name, "yours": yours, **fields, "source": _source(campaign, area)}
    found = []
    if plans and plans[0]["status"] == "proposed":
        found.append(item("plan", plans[0]["id"], plans[0]["target_outcome"], "plan", amount_vnd=plans[0]["budget_vnd"],
                          revision=plans[0]["revision"], digest=plans[0]["digest"]))
    if plan:
        newest = max(state["spend_locks"].values(), key=lambda row: row["revision"], default=None)
        if newest and newest["status"] == "proposed" and newest["plan_id"] == plan["id"]:
            found.append(item("spend_lock", newest["id"], None, "execution", newest["proposed_by"] != me, amount_vnd=newest["cap_vnd"],
                              revision=newest["revision"], digest=newest["digest"]))
        found += [item("action", a["id"], a["id"], "execution", me not in (a["scheduled_by"], a.get("retargeted_by"), a.get("account_named_by")), amount_vnd=a["cost_vnd"])
                  for a in state["actions"].values() if a["plan_id"] == plan["id"] and a["state"] == "scheduled"]
        found += [item("optimization", p["id"], p["recommendation"], "analytics", p["author"] != me)
                  for p in state["proposals"].values() if p["plan_id"] == plan["id"] and p["status"] == "proposed"]
    unassigned = sum(r["state"] in ("qualified", "awaiting_assignment") for r in state["leads"].values())
    if waiting := unassigned + sum(a["state"] in ("requested", "confirmed") for a in state["appointments"].values()):
        found.append(item("assign_request", campaign.id, None, "sales", count=waiting))
    return found


def _waiting_memory(db, tenant_id, me, campaigns):
    """One link per visible brand. Only approvers reach this read, and only the destination receives the text."""
    targets = {}
    for campaign in campaigns.values():
        targets.setdefault((campaign.client_id, campaign.brand_id), campaign)
    if not targets:
        return []

    record = KnowledgeCommand
    # A decision (including withdrawal) closes its own revision. A correction opens a higher one.
    # Compare the newest revision by another writer to all own revisions and all decisions.
    revision = record.result["revision"].as_integer()
    other = (record.operation == brand_memory.ITEM) & (record.actor != me)
    pending = (select(record.client_id, record.brand_id)
               .where(record.tenant_id == tenant_id, record.operation.in_((brand_memory.ITEM, brand_memory.DECISION)),
                      tuple_(record.client_id, record.brand_id).in_(list(targets)))
               .group_by(record.client_id, record.brand_id, record.result["item_id"].as_string())
               .having(func.max(case((other, revision), else_=0)) > func.max(case((other, 0), else_=revision)))
               .subquery())
    counts = {(client, brand): count for client, brand, count in db.execute(
        select(pending.c.client_id, pending.c.brand_id, func.count()).group_by(pending.c.client_id, pending.c.brand_id))}
    return [{"kind": "brand_memory", "yours": True, "count": min(counts[key], brand_memory.LISTED),
             "more": counts[key] > brand_memory.LISTED, "brand": campaign.brand_name, "source": _source(campaign, "memory")}
            for key, campaign in targets.items() if key in counts]


def _waiting_records(db, user, tenant_id, campaigns):
    """Documents submitted for review and external requests, which are rows of their own and not journal entries."""
    doc, ask = Deliverable, ActionRequest
    rows = db.execute(select(doc.id, doc.title, doc.campaign_id, doc.created_by, doc.last_editor_id)
                      .where(doc.tenant_id == tenant_id, doc.status == "submitted", doc.campaign_id.in_(list(campaigns))).order_by(doc.id))
    found = [("document", r, r.title, "reviews", user.id not in (r.created_by, r.last_editor_id)) for r in readable(db, user, tenant_id, rows)]
    # The lab blocks these requests and no screen decides them, so they are listed and wait for nobody.
    rows = db.execute(select(ask.id, ask.action_kind, ask.campaign_id)
                      .where(ask.tenant_id == tenant_id, ask.state == "proposed", ask.campaign_id.in_(list(campaigns))).order_by(ask.id))
    found += [("external_action", r, r.action_kind, "deliverables", False) for r in rows]
    return [{"kind": kind, "id": r.id, "subject": subject, "campaign": campaigns[r.campaign_id].name, "yours": yours,
             "source": _source(campaigns[r.campaign_id], screen=screen)} for kind, r, subject, screen, yours in found]


def journals(db, tenant_id, campaigns):
    """{campaign id: its plan and sandbox records}, in one query. Row security shows them to approvers only."""
    found, record = {ident: [] for ident in campaigns}, KnowledgeCommand
    for row in db.execute(select(record.id, record.actor, record.operation, record.result, record.effective_at).where(
            record.tenant_id == tenant_id, record.operation.in_(PLANS + SANDBOX), record.result["campaign_id"].as_string().in_(list(campaigns)))):
        found[row.result["campaign_id"]].append(row)
    return found


def _total(rows, name):
    values = [row[name] for row in rows if row[name] is not None]
    return {"value": sum(values) if values else None, "measured": len(values), "missing": len(rows) - len(values)}


@router.get("/translation-queue")
def translation_queue(tenant_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)],
                      client_id: str | None = None, locale: Literal["vi-VN", "en-US"] | None = None,
                      offset: Annotated[int, Query(ge=0, le=2147483647)] = 0):
    """Count eligible translations on this page only. Continue with next_offset if present."""
    return localization.translation_queue(db, user, tenant_id, client_id, locale, offset)


@router.get("/owner-overview")
def owner_overview(tenant_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)],
                   month: Month | None = None, client_id: str | None = None):
    require_tenant(db, user, tenant_id, "admin")  # the journal is restricted to the approvers of the tenant
    scope = [Client.tenant_id == tenant_id, *([Client.id == client_id] if client_id is not None else [])]
    clients = db.scalar(select(func.count()).select_from(Client).where(*scope))
    if client_id is not None and not clients:
        missing()
    now = aware(clock(db))
    running, number = _number(month_of(now)), _number(month or month_of(now))
    if number > running:
        raise HTTPException(422, "Choose the current month or an earlier one")
    end = _start(number + 1)
    closing = now if number == running else aware(end) - timedelta(microseconds=1)
    known = (select(Campaign.id, Campaign.name, Campaign.brand_id, Brand.client_id, Brand.name.label("brand_name"), Client.name.label("client")).join(Brand, Brand.id == Campaign.brand_id)
             .join(Client, Client.id == Brand.client_id).where(Campaign.tenant_id == tenant_id, Brand.tenant_id == tenant_id, *scope))
    count = db.scalar(select(func.count()).select_from(known.subquery()))
    campaigns = {row.id: row for row in db.execute(known.order_by(Campaign.name, Campaign.id).limit(MAX_CAMPAIGNS))}
    journal = journals(db, tenant_id, campaigns)
    approvers = set(db.scalars(select(Membership.user_id).where(Membership.tenant_id == tenant_id, Membership.role.in_(("admin", "owner")))))
    rows, risks, decisions = [], [], []
    for ident, campaign in campaigns.items():
        rows.append(_month(campaign, journal[ident], number, number == running, closing, approvers if number == running else None))
        plans, plan, state = _state(journal[ident], now)
        risks += _risks(campaign, plan, state, now, approvers)
        decisions += _decisions(campaign, plans, plan, state, user.id)
    decisions += _waiting_records(db, user, tenant_id, campaigns)
    decisions += _waiting_memory(db, tenant_id, user.id, campaigns)
    if client_id is None and (refunds := db.scalar(select(func.count()).where(BillingRefund.tenant_id == tenant_id, BillingRefund.status == "requested"))):
        decisions.append({"kind": "refund", "count": refunds, "yours": True, "source": {"screen": "billing"}})
    decisions.sort(key=lambda d: (not d["yours"], KINDS.index(d["kind"])))
    if client_id is None and (unpaid := db.scalar(select(func.count()).where(BillingInvoice.tenant_id == tenant_id, BillingInvoice.status == "open"))):
        risks.append({"kind": "unpaid_invoice", "count": unpaid, "source": {"screen": "billing"}})
    return {"synthetic": True, "money_label": "simulated_vnd", "month": _start(number).strftime("%Y-%m"),
            "status": "running" if number == running else "ended", "starts_at": _start(number).isoformat(), "ends_before": end.isoformat(),
            "time_zone": ZONE_NOTE, "as_of": now.isoformat(), "clients": clients, "campaigns_left_out": count - len(campaigns),
            "totals": {name: _total(rows, name) for name in FIGURES}, "campaigns": rows, "risks": risks,
            "decisions": {"total": len(decisions), "yours": sum(d["yours"] for d in decisions), "items": decisions[:MAX_DECISIONS]}, "limits": LIMITS}
