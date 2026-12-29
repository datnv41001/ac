"""V2-W01. One independently approved allocation per brand strategy, with live account evidence."""
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
import re
from typing import Annotated
import unicodedata

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, StrictInt, field_validator
from sqlalchemy import select

from . import icp_profile, quarter_strategy as strategy
from . import sales_planner as planner
from .business_knowledge import writer
from .campaign_schedule import plan_day
from .claim_desk import no_cache
from .knowledge_contracts import Input, Key, Money, Name, Ref
from .knowledge_authority import eligible
from .knowledge_models import KnowledgeCommand, KnowledgeRevision
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .text_hygiene import comparable, hidden

router = APIRouter(prefix=strategy.router.prefix + "/{strategy_id}/sales-targets",
                   tags=["Sales targets"], dependencies=[Depends(no_cache)])
PROPOSE, APPROVE = "sales_targets", "sales_targets_approval"
Revision = Annotated[StrictInt, Field(ge=0)]


def normalized(label):
    return " ".join(unicodedata.normalize("NFKC", comparable(label)).casefold().split())


def target_amount(kpi):
    """Only an explicitly named revenue KPI can fund a target. Never infer revenue from a budget."""
    if not kpi or any(hidden(kpi.get(field) or "")["total"] for field in ("name", "unit")):
        return None
    if normalized(kpi.get("name") or "") not in ("doanh thu", "doanh thu ròng"):
        return None
    if normalized(kpi.get("unit") or "") != "vnd":
        return None
    try:
        amount = Decimal(str(kpi["target"]))
    except (KeyError, InvalidOperation):
        return None
    if amount.is_finite() and 0 < amount <= 9_000_000_000_000_000 and amount == amount.to_integral_value():
        return int(amount)


def label_ok(value):
    if not normalized(value) or hidden(value)["total"] or any(c.isspace() and c != " " for c in value):
        return False
    key = normalized(value)
    return not re.search(r"@|://|www\.|mailto:|\w+\.[a-z]{2,}\b|(?:\d\D*){8}", key) and any(c.isalpha() for c in key)


def account_name(excerpt):
    prefix = "Doanh nghiệp: "
    if excerpt.startswith(prefix) and len(excerpt.splitlines()) == 1 and label_ok(excerpt):
        name = excerpt[len(prefix):].strip()
        if len(name) <= 160 and label_ok(name):
            return name


class Territory(Input):
    team: Annotated[Name, Field(max_length=64)]
    region: Annotated[Name, Field(max_length=64)]

    @field_validator("team", "region")
    @classmethod
    def descriptive_label(cls, value):
        if not label_ok(value):
            raise ValueError("Dùng tên đội và vùng, không nhập thông tin liên hệ.")
        return value


class Allocation(Territory):
    observation_id: Ref
    amount_vnd: Annotated[Money, Field(gt=0)]


class Capacity(Territory):
    """Dedicated staff over a full quarter. Never infer these values from the allocation."""
    staff: Annotated[StrictInt, Field(ge=0, le=10_000)]
    monthly_opportunities: Annotated[StrictInt, Field(ge=0, le=10_000)]
    win_percent: Annotated[StrictInt, Field(ge=0, le=100)]
    average_vnd: Annotated[Money, Field(gt=0)]


def territory_key(line):
    return normalized(line["team"]), normalized(line["region"])


def capacity_review(row):
    """Compare signed assumptions with assigned revenue once per team/region, never net across pairs."""
    areas = {}
    for line in row["allocations"]:
        key = territory_key(line)
        if key not in areas:
            areas[key] = dict(team=line["team"], region=line["region"], assigned_vnd=0, assumptions=None,
                              capacity_vnd=None, shortfall_vnd=None, surplus_vnd=None)
        areas[key]["assigned_vnd"] += line["amount_vnd"]

    total = 0
    for item in row.get("capacity") or ():
        area = areas.get(territory_key(item))
        if area is None:
            conflict("Chỉ ước tính cho đội và địa bàn đã được giao chỉ tiêu.")
        if area["assumptions"] is not None:
            conflict("Mỗi cặp đội và địa bàn chỉ dùng một bộ giả định năng lực.")
        # Keep full precision through the percentage multiplication, then floor once per pair.
        estimate = item["staff"] * item["monthly_opportunities"] * 3 * item["win_percent"] * item["average_vnd"] // 100
        total += estimate
        if total > 9_000_000_000_000_000:
            conflict("Tổng năng lực ước tính vượt giới hạn tiền tệ. Kiểm tra lại giả định.")
        gap = area["assigned_vnd"] - estimate
        inputs = {k: item[k] for k in ("staff", "monthly_opportunities", "win_percent", "average_vnd")}
        area.update(assumptions=inputs, capacity_vnd=estimate, shortfall_vnd=max(0, gap), surplus_vnd=max(0, -gap))

    missing_count = sum(area["assumptions"] is None for area in areas.values())
    return dict(territories=list(areas.values()), missing_count=missing_count,
                shortfall_vnd=None if missing_count else sum(area["shortfall_vnd"] for area in areas.values()))


class Proposal(Input):
    key: Key
    expected_revision: Revision
    grant_id: Ref | None = None
    strategy_digest: strategy.Digest
    profile_id: Ref
    profile_digest: strategy.Digest
    basis_digest: strategy.Digest
    allocations: list[Allocation] = Field(min_length=1, max_length=30)
    capacity: list[Capacity] | None = Field(default=None, min_length=1, max_length=30)


class Approval(Input):
    key: Key
    expected_revision: Revision
    expected_digest: strategy.Digest


def profile_options(store, pin):
    basis = icp_profile.strategy_basis(store, pin["id"], pin["digest"])
    accounts = {}
    for part in basis["parts"]:
        if part["aspect"] != "who" or part["contested"]:
            continue
        for line in part["explanations"]:
            if line["use"] != "evidence" or line["state"] != "supported":
                continue
            for item in line["observations"]:
                account = account_name(item["excerpt"])
                if account and item["date_state"] == "current" and item["source"]["state"] == "approved":
                    accounts[item["id"]] = dict(observation_id=item["id"], account=account,
                                                locator=item["source"]["locator"], source_revision=item["source"]["revision_id"])
    return dict(id=pin["id"], digest=pin["digest"], basis_digest=basis["basis_digest"], name=basis["profile"]["name"],
                product=basis["product"]["name"], accounts=list(accounts.values()))


def options(store, proposals):
    products = icp_profile.products(store)
    pins = {p["profile"]["id"]: p["profile"] for p in products["products"] if p["profile"]}
    # The picker is bounded. A new product must not push a valid allocation out of history.
    for proposal in proposals:
        row = proposal.result
        pins.setdefault(row["profile_id"], {"id": row["profile_id"], "digest": row["profile_digest"]})
    profiles = {}
    for pin in pins.values():
        try:
            profile = profile_options(store, pin)
        except HTTPException as exc:
            if exc.status_code not in (404, 409):
                raise
            continue
        if profile["accounts"]:
            profiles[profile["id"]] = profile
    return profiles, products['more']


def evidence(profile, row):
    if not profile or profile["digest"] != row["profile_digest"] or profile["basis_digest"] != row["basis_digest"]:
        return {}
    names = {a["observation_id"]: a["account"] for a in profile["accounts"]}
    return names if all(a["observation_id"] in names for a in row["allocations"]) else {}


def records(store, strategy_id):
    if store.postgres and not store.approver:
        rows = planner.delegated_records(store, strategy_id)
    else:
        # SQLite has no row policies. Only use this scoped projection after checking the grant.
        query = select(KnowledgeCommand).filter_by(**store.scope, visibility="restricted").where(
            KnowledgeCommand.operation.in_((PROPOSE, planner.PROPOSAL, APPROVE)),
            KnowledgeCommand.result["strategy_id"].as_string() == strategy_id)
        rows = list(store.db.scalars(query.order_by(KnowledgeCommand.result["revision"].as_integer().desc())))
    return [r for r in rows if "allocations" in r.result], {r.result["digest"]: r for r in rows if "allocations" not in r.result}


def eligible_amount(store, row):
    if row["status"] != "approved" or not strategy.audience_holds(store, row, store.now()):
        return None, "Cần chiến lược quý đang được duyệt và nhóm khách hàng còn hiệu lực."
    if not store.approver and row.get("audience"):
        try:
            eligible(store, store.get(KnowledgeRevision, row["audience"]["id"]), store.now(), {})
        except HTTPException as exc:
            if exc.status_code not in (404, 409, 422):
                raise
            return None, "Cần quản trị viên kiểm tra lại căn cứ của nhóm khách hàng."
    kpi = row["primary_kpi"]
    target = target_amount(kpi)
    if target is None:
        return None, "KPI cần mang tên Doanh thu hoặc Doanh thu ròng, đơn vị VND và mục tiêu nguyên dương."
    if date.fromisoformat(kpi["due"]) < plan_day(store.now()):
        return None, "Đã qua ngày đạt mục tiêu của chiến lược này."
    return target, None


def totals(allocations, field):
    result = Counter()
    labels = {}
    for allocation in allocations:
        label = labels.setdefault(normalized(allocation[field]), allocation[field])
        result[label] += allocation["amount_vnd"]
    return dict(result)


@router.get("")
def read(strategy_id: Ref, store=Depends(planner.board_reader)):
    grant = planner.active_grant(store)
    if not store.approver and not grant:
        missing()
    strategy_row = next((r for r in strategy.strategies(store) if r["id"] == strategy_id), None)
    if strategy_row is None:
        missing()
    target, blocked = eligible_amount(store, strategy_row)
    proposals, approvals = records(store, strategy_id)
    profiles, more = options(store, proposals) if not blocked else ({}, False)
    history, current = [], None
    # Decide precedence before checking authority. Never revive an older assignment after source loss.
    live = next((p for p in proposals if p.result["digest"] in approvals), None)
    for record in proposals:
        row = record.result
        names = evidence(profiles.get(row["profile_id"]), row)
        accepted = approvals.get(row["digest"])
        status = "approved" if live is record else "proposed" if record is proposals[0] else "superseded"
        if not names or (not accepted and row.get("grant_id") and row["grant_id"] != grant):
            status, names = "blocked", {}
        if not store.approver and status not in ("proposed", "approved"):
            continue
        lines = [dict(a, account=names.get(a["observation_id"])) for a in row["allocations"]]
        view = dict(row, status=status, allocations=lines, can_approve=store.approver and status == "proposed" and record.actor != store.actor,
                    proposed_at=stamp(record.effective_at), approved_at=stamp(accepted.effective_at) if accepted else None,
                    by_team=totals(lines, "team"), by_region=totals(lines, "region"))
        if status == "blocked":
            view.pop("capacity", None)
            view["capacity_review"] = None
        else:
            view["capacity_review"] = capacity_review(row)
        if not store.approver:
            view.pop("grant_id", None)
        history.append(view)
        if status == "approved":
            current = view
    return dict(grant_id=None if store.approver else grant, more_profiles=more, quarter=strategy_row["quarter"], target_vnd=target, blocked=blocked, profiles=list(profiles.values()),
                revision=proposals[0].result["revision"] if proposals else 0, current=current, history=history)


def validate(store, strategy_id, row):
    strategy_row = strategy.served_strategy(store, strategy_id, row["strategy_digest"])
    target, blocked = eligible_amount(store, strategy_row)
    if blocked:
        conflict(blocked)
    profile = profile_options(store, {"id": row["profile_id"], "digest": row["profile_digest"]})
    names = evidence(profile, row)
    if not names:
        conflict("Căn cứ tài khoản đã thay đổi hoặc không còn đủ điều kiện.")
    accounts = [normalized(names[a["observation_id"]]) for a in row["allocations"]]
    if len(accounts) != len(set(accounts)):
        conflict("Mỗi doanh nghiệp chỉ được giao một lần trong bản phân bổ.")
    assigned = sum(a["amount_vnd"] for a in row["allocations"])
    if assigned > target:
        conflict("Tổng phân bổ vượt mục tiêu doanh thu quý.")
    capacity_review(row)  # Validate against the same live allocations on proposal and independent approval.
    return dict(target_vnd=target, assigned_vnd=assigned, unallocated_vnd=target - assigned)


def receipt(row):
    # Even an idempotent retry after withdrawal must not return product or account claims.
    return {"digest": row["digest"], "revision": row["revision"]}


@router.post("", status_code=201)
def propose(strategy_id: Ref, body: Proposal, store=Depends(planner.proposal_store)):
    if store.approver and body.grant_id is not None:
        conflict("Hãy tải lại quyền lập kế hoạch trước khi gửi.")

    def save(at):
        proposals, _ = records(store, strategy_id)
        if body.expected_revision != (proposals[0].result["revision"] if proposals else 0):
            conflict("Bản phân bổ đã đổi. Hãy tải lại.")
        row = body.model_dump(mode="json", exclude={"key", "expected_revision"}, exclude_none=True)
        row.update(strategy_id=strategy_id, revision=body.expected_revision + 1)
        row.update(validate(store, strategy_id, row))
        return dict(row, digest=digest(canonical(row))), "restricted", None

    if not store.approver:
        return receipt(planner.submit(store, strategy_id, body, save))
    # Preserve MS166 fingerprints for administrative requests made before delegation existed.
    return receipt(store.command(PROPOSE, body, save, target=strategy_id, fingerprint_input=body.model_dump(mode="json", exclude_none=True)))


@router.post("/approval")
def approve(strategy_id: Ref, body: Approval, store=Depends(writer)):
    if not store.approver:
        missing()

    def accept(at):
        proposals, approvals = records(store, strategy_id)
        if not proposals:
            missing()
        latest = proposals[0]
        row = latest.result
        if receipt(row) != dict(revision=body.expected_revision, digest=body.expected_digest) or row["digest"] in approvals:
            conflict("Chỉ duyệt đúng bản đề xuất mới nhất đang chờ.")
        if row.get("grant_id") and row["grant_id"] != planner.active_grant(store):
            conflict("Phân công đã thay đổi. Cần lập đề xuất mới.")
        if latest.actor == store.actor:
            conflict("Cần một quản trị viên khác duyệt bản phân bổ.")
        validate(store, strategy_id, row)
        return dict(receipt(row), strategy_id=strategy_id), "restricted", None

    return receipt(store.command(APPROVE, body, accept, target=strategy_id))
