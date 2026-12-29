"""The strategy of one brand for one quarter (WF-04), and the primary KPI that a strategy and a campaign plan need before approval.

A strategy names what was chosen, at least one alternative that was not and why, a low, a base and a high budget, and one primary KPI.
A draft may leave parts of the KPI open; the approval names what is missing. Each save is a new revision in the knowledge journal, and
another approver accepts the exact revision and digest. A campaign plan keeps its KPI in the approved catalog record its manifests pin."""
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, Field, field_validator, model_validator

from .business_knowledge import reader, writer
from .claim_desk import no_cache
from .campaign_schedule import plan_day
from .knowledge_authority import eligible, invalid
from .knowledge_contracts import Input, Key, Measure, Money, Name, Note, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_models import KnowledgeEvent, KnowledgeRevision
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .models import new_id
from .sales_planner import active_grant
from .task_stop import plan_last_day
from .text_hygiene import comparable

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/quarter-strategies", tags=["Quarter strategy"])
STRATEGY, APPROVAL = "quarter_strategy", "quarter_approval"
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Quarter = Annotated[str, Field(pattern=r"^20[0-9][0-9]-Q[1-4]$")]
KPI_PARTS = {"name": "name", "unit": "unit", "formula": "formula", "baseline": "baseline", "baseline_source": "source of the baseline",
             "target": "target", "due": "date"}


def readable(value):
    if not comparable(value).strip():
        raise ValueError("Write words a reader can see")
    return value


Title, Words = Annotated[Name, AfterValidator(readable)], Annotated[Note, AfterValidator(readable)]


class PrimaryKpi(Input):
    name: Title | None = None
    unit: Title | None = None
    formula: Words | None = None
    baseline: Measure | None = None
    baseline_source: Title | None = None
    target: Measure | None = None
    due: Annotated[str, Field(pattern=r"^\d{4}-\d\d-\d\d$")] | None = None

    @field_validator("due")
    @classmethod
    def due_is_a_calendar_date(cls, value):
        if value is not None:
            date.fromisoformat(value)
        return value


class Chosen(Input):
    name: Title
    reason: Words


class Rejected(Input):
    name: Title
    why_not: Words


class Scenario(Input):
    amount_vnd: Money
    buys: Words


class Budget(Input):
    low: Scenario
    base: Scenario
    high: Scenario

    @model_validator(mode="after")
    def ordered(self):
        if not self.low.amount_vnd < self.base.amount_vnd < self.high.amount_vnd:
            raise ValueError("The low, base and high budget must rise")
        return self


class StrategyIn(Input):
    key: Key
    quarter: Quarter
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    goal: Words
    audience: Ref | None = None
    chosen: Chosen
    rejected: Annotated[list[Rejected], Field(min_length=1, max_length=5)]
    budget: Budget
    primary_kpi: PrimaryKpi = Field(default_factory=PrimaryKpi)

    @model_validator(mode="after")
    def alternatives_differ(self):
        names = [" ".join(comparable(option.name).split()).casefold() for option in (self.chosen, *self.rejected)]
        if len(set(names)) != len(names):
            raise ValueError("Each alternative needs its own name")
        return self


class ApprovalIn(Input):
    key: Key
    expected_revision: Annotated[int, Field(strict=True, ge=1)]
    expected_digest: Digest


class StrategyPin(Input):
    id: Ref
    digest: Digest


def bounds(quarter):
    """The first and the last day of a quarter such as 2027-Q1."""
    first = date(int(quarter[:4]), 3 * int(quarter[-1]) - 2, 1)
    return first, (first + timedelta(days=95)).replace(day=1) - timedelta(days=1)


def missing_parts(kpi):
    return [part for part in KPI_PARTS if (kpi or {}).get(part) is None]


def require_complete(kpi, owner):
    if gaps := missing_parts(kpi):
        named = f" «{kpi['name']}»" if (kpi or {}).get("name") else ""
        conflict(f"The primary KPI{named} of this {owner} is incomplete: " + ", ".join("no " + KPI_PARTS[part] for part in gaps))


def strategies(store, quarter=None):
    """Every revision of this brand, newest quarter and revision first, with the state derived from the approvals."""
    query = store.query(Record).where(Record.operation.in_((STRATEGY, APPROVAL)))
    if quarter:
        query = query.where(Record.result["quarter"].as_string() == quarter)
    records = store.db.scalars(query).all()
    approvals = {r.result["id"]: {"actor": r.actor, "at": stamp(r.effective_at)} for r in records if r.operation == APPROVAL}
    rows, seen = [], {}
    for row in sorted((r for r in records if r.operation == STRATEGY), key=lambda r: (r.result["quarter"], r.result["revision"]), reverse=True):
        mine, approval = row.result, approvals.get(row.result["id"])
        newer = seen.setdefault(mine["quarter"], {"any": False, "approved": False})
        status = "approved" if approval and not newer["approved"] else "superseded" if newer["any"] or approval else "proposed"
        newer.update(any=True, approved=newer["approved"] or bool(approval))
        rows.append({**mine, "status": status, "author": row.actor, "proposed_at": stamp(row.effective_at), "approval": approval,
                     "missing_kpi_parts": missing_parts(mine["primary_kpi"])})
    return rows


def pinned_audience(store, revision_id, at):
    """The approved customer group of the research step, by id, revision and digest."""
    row = store.get(KnowledgeRevision, revision_id)
    if row.kind not in ("icp", "segment"):
        invalid("The audience must be a customer profile or a segment")
    if row.visibility == "restricted":
        conflict("A restricted customer profile cannot enter a strategy the whole team reads")
    if store.approver:
        eligible(store, row, at, {})
    elif store.summary(row, at)["state"] != "approved":  # an editor may not see a restricted source below; the approval checks the whole chain
        conflict("Revision lacks current approved authority")
    return {"id": row.id, "revision": row.revision, "digest": row.digest, "name": row.data["name"]}


def audience_holds(store, row, at):
    """False once the customer profile a strategy rests on was replaced, withdrawn or has expired."""
    try:
        return not row["audience"] or pinned_audience(store, row["audience"]["id"], at) == row["audience"]
    except HTTPException:
        return False


def approved_strategy(store, strategy_id, expected_digest):
    """For the next step: the strategy this id and digest name, while it is still the approved one of its quarter."""
    row = next((r for r in strategies(store) if r["id"] == strategy_id), None)
    if row is None:
        missing()
    if row["digest"] != expected_digest or row["status"] != "approved":
        conflict("The quarter strategy is not the approved one. Read the strategies again and name the approved revision")
    if not audience_holds(store, row, store.now()):
        conflict("The customer profile of this quarter strategy changed. Approve a new revision of the strategy first")
    return row


@router.get("", dependencies=[Depends(no_cache)])
def read(store=Depends(reader)):
    decided = store.query(KnowledgeEvent).where(KnowledgeEvent.state == "approved").with_only_columns(KnowledgeEvent.revision_id)
    audiences = store.db.scalars(store.query(KnowledgeRevision).where(
        KnowledgeRevision.kind.in_(("icp", "segment")), KnowledgeRevision.visibility != "restricted",
        KnowledgeRevision.id.in_(decided))
        .order_by(KnowledgeRevision.created_at.desc(), KnowledgeRevision.id)).all()
    at = store.now()
    rows = [row | {"audience_holds": row["status"] == "superseded" or audience_holds(store, row, at)} for row in strategies(store)]
    return {"strategies": rows, "sales_grant_id": None if store.approver else active_grant(store),
            "can_approve": store.approver, "can_write": store.role != "viewer", "today": plan_day(at).isoformat(),
            "audiences": [{"id": row.id, "name": row.data["name"]} for row in audiences if store.summary(row, at)["state"] == "approved"]}


@router.post("", status_code=201)
def propose(body: StrategyIn, store=Depends(writer)):
    def save(at):
        rows = strategies(store, body.quarter)
        if body.expected_revision != (rows[0]["revision"] if rows else 0):
            conflict("The strategy of this quarter has a newer revision. Reload it")
        content = body.model_dump(mode="json", exclude={"key", "expected_revision"})
        if body.audience:
            content["audience"] = pinned_audience(store, body.audience, at)
        content |= {"id": new_id(), "scope": store.scope, "revision": body.expected_revision + 1}
        return {**content, "digest": digest(canonical(content))}, "internal", None

    return store.command(STRATEGY, body, save)


@router.post("/{strategy_id}/approval")
def approve(strategy_id: Ref, body: ApprovalIn, store=Depends(writer)):
    if not store.approver:
        missing()

    def accept(at):
        found = next((r for r in strategies(store) if r["id"] == strategy_id), None)
        if found is None:
            missing()
        if (found["revision"], found["digest"], found["status"]) != (body.expected_revision, body.expected_digest, "proposed"):
            conflict("Approve the current proposed revision and digest. Reload the strategy")
        if found["author"] == store.actor:
            conflict("Another approver must approve the strategy you wrote")
        require_complete(found["primary_kpi"], "strategy")
        (first, last), due = bounds(found["quarter"]), date.fromisoformat(found["primary_kpi"]["due"])
        if not first <= due <= last or due < plan_day(at):
            conflict("The date of the primary KPI must be a coming day inside the quarter of the strategy")
        if not audience_holds(store, found, at):
            conflict("The customer profile changed after the proposal. Save a new revision with the current one")
        return {"id": strategy_id, "quarter": found["quarter"], "revision": found["revision"], "digest": found["digest"], "status": "approved"}, "internal", None

    return store.command(APPROVAL, body, accept, target=strategy_id)


def plan_kpi(store, manifest, plan):
    """The KPI record the manifest of a plan pins, in the parts a primary KPI needs. Its date is the last day of the plan, day 1 being the approval."""
    row = store.get(KnowledgeRevision, manifest["options"]["kpi"])
    return {"id": row.id, "revision": row.revision, "digest": row.digest, "formula": row.data["method"], "due_day": plan_last_day(plan),
            **{part: row.data.get(part) for part in ("name", "unit", "window", "baseline", "target", "source")}}


def served_strategy(store, strategy_id, expected_digest):
    row = approved_strategy(store, strategy_id, expected_digest)
    if bounds(row["quarter"])[1] < plan_day(store.now()):
        conflict("The quarter of this strategy is over. Name the strategy of the running quarter or of a coming one")
    return row


def bind_plan(store, plan, manifest, pin):
    """A new proposal with its primary KPI and, when the planner names one, the approved quarter strategy it serves, under its digest."""
    body = {k: v for k, v in plan.items() if k != "digest"} | {"primary_kpi": plan_kpi(store, manifest, plan)}
    if pin:
        served = served_strategy(store, pin.id, pin.digest)
        body["quarter_strategy"] = {k: served[k] for k in ("id", "revision", "digest", "quarter")}
    return {**body, "digest": digest(canonical(body))}


def check_plan(store, plan, manifest):
    """Called inside the approval of a plan. It reads the pinned record, so a proposal saved before this rule is held to it as well."""
    kpi = plan_kpi(store, manifest, plan)
    require_complete(kpi | {"baseline_source": kpi["source"], "due": kpi["due_day"]}, "campaign plan")
    if served := plan.get("quarter_strategy"):
        served_strategy(store, served["id"], served["digest"])
