"""Order service costs. Keep internal evidence out of the shared campaign and revenue journals."""
import re
from typing import Annotated, Literal

from pydantic import Field, field_validator

from . import period_report as periods
from .campaign_operations_contracts import Id
from .knowledge_contracts import Input
from .knowledge_models import KnowledgeCommand
from .knowledge_store import conflict, missing, parse_time, stamp
from .models import new_id
from .rfq_aftercare import confirmed_order, valid_complaint

OP = "revops_service_cost"


class Target(Input):
    key: Id
    order_id: Id
    ticket_id: Id


class Propose(Target):
    step: Literal["propose"]
    source_ref: Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9_-]{2,47}$")]
    amount_vnd: Annotated[int, Field(strict=True, ge=0, le=1_000_000_000)]

    @field_validator("source_ref")
    @classmethod
    def internal_reference(cls, value):
        if re.search(r"[0-9]{9}", value):
            raise ValueError("Chỉ dùng mã chứng từ nội bộ, không nhập số liên hệ.")
        return value


class Review(Target):
    step: Literal["approve", "reject"]
    proposal_id: Id


def require_finance(store):
    if not store.approver:
        missing()


def resolutions(rows):
    """Freeze the order and service date at the original close, even after refunds or cancellation."""
    found = {}
    for row in rows:
        event = row.result
        if (event.get("kind") != "aftercare" or event.get("entity") != "leads"
                or event.get("step") not in ("resolve", "review")):
            continue
        value = event["value"]
        ticket = value.get("support") or {}
        reviewed = event["step"] == "review"
        if (event.get("desk_role") != ("business_owner" if reviewed else "service_assignee")
                or reviewed != ("complaint" in ticket) or not valid_complaint(ticket)):
            continue
        order = confirmed_order(value)
        if (not order or ticket.get("order_id") != order or not ticket.get("id")
                or ticket.get("status") != "resolved" or event["entity_id"] != value["id"]
                or event["plan_id"] != value["plan_id"]):
            continue
        if order not in found or event["sequence"] < found[order]["sequence"]:
            found[order] = event
    return found


def history(store, campaign_id, cutoff=None):
    query = store.query(KnowledgeCommand).where(
        KnowledgeCommand.operation == OP, KnowledgeCommand.visibility == "restricted",
        KnowledgeCommand.result["campaign_id"].as_string() == campaign_id)
    if cutoff is not None:
        query = query.where(KnowledgeCommand.effective_at <= cutoff)
    latest = {}
    for row in store.db.scalars(query):
        cost = row.result
        key = cost["resolution_id"]
        if key not in latest or latest[key]["revision"] < cost["revision"]:
            latest[key] = cost
    return latest


def items(store, campaign_id, rows, month, cutoff):
    require_finance(store)
    current = history(store, campaign_id, cutoff)
    result = []
    for order, event in resolutions(rows).items():
        resolved = parse_time(event["recorded_at"])
        if resolved > cutoff or periods.month_of(resolved) != month:
            continue
        cost = current.get(event["id"], {})
        status = cost.get("status", "missing")
        result.append(dict(order_id=order, ticket_id=event["value"]["support"]["id"],
                           resolved_at=event["recorded_at"], status=status,
                           proposal_id=cost.get("proposal_id"), source_ref=cost.get("source_ref"),
                           amount_vnd=cost.get("amount_vnd"), approved_at=cost.get("approved_at"),
                           can_propose=status in ("missing", "rejected"),
                           can_review=status == "pending" and cost["proposer"] != store.actor))
    return sorted(result, key=lambda item: (item["resolved_at"], item["order_id"]))


def summary(items, month):
    approved = [item for item in items if item["status"] == "approved"]
    pending = sum(item["status"] == "pending" for item in items)
    return dict(resolved_orders=len(items), approved_orders=len(approved), pending_orders=pending,
                missing_orders=len(items) - len(approved) - pending,
                approved_vnd=sum(item["amount_vnd"] for item in approved) if approved else None,
                late_approvals=sum(periods.month_of(parse_time(item["approved_at"])) > month for item in approved),
                complete=bool(items) and len(items) == len(approved))


def record(store, campaign_id, rows, body):
    # Store(write=True) holds the brand lock before reading the journal, including on replay.
    require_finance(store)

    def apply(at):
        event = resolutions(rows).get(body.order_id)
        if not event or event["value"]["support"]["id"] != body.ticket_id:
            conflict("Cần đúng đơn và phiếu đã xử lý trong chiến dịch này.")
        current = history(store, campaign_id).get(event["id"], {})
        receipt = new_id()
        if isinstance(body, Propose):
            if current.get("status") not in (None, "rejected"):
                conflict("Phiếu đã có khoản chờ duyệt hoặc đã được duyệt.")
            # A reference identifies one allocation within the brand, even across campaigns.
            # A rejected statement may be corrected only for the same resolution.
            result = KnowledgeCommand.result
            used = store.query(KnowledgeCommand).where(
                KnowledgeCommand.operation == OP, result["source_ref"].as_string() == body.source_ref,
                result["resolution_id"].as_string() != event["id"]).limit(1)
            if store.db.scalar(used):
                conflict("Mã chứng từ đã gắn với phiếu khác.")
            statement = dict(campaign_id=campaign_id, order_id=body.order_id, ticket_id=body.ticket_id,
                             resolution_id=event["id"], proposal_id=receipt, proposer=store.actor,
                             amount_vnd=body.amount_vnd, source_ref=body.source_ref, status="pending",
                             proposed_at=stamp(at), approved_at=None)
        else:
            if current.get("status") != "pending" or current["proposal_id"] != body.proposal_id:
                conflict("Đề xuất đã thay đổi. Tải lại để kiểm tra.")
            if current["proposer"] == store.actor:
                conflict("Cần người khác có quyền tài chính xét đề xuất.")
            approve = body.step == "approve"
            statement = dict(current, status="approved" if approve else "rejected",
                             approved_at=stamp(at) if approve else None, reviewer=store.actor)
        statement.update(id=receipt, step=body.step, revision=current.get("revision", 0) + 1,
                         recorded_at=stamp(at))
        return statement, "restricted", None

    statement = store.command(OP, body, apply, target=campaign_id)
    return {key: statement[key] for key in ("id", "step", "proposal_id", "status", "recorded_at")}
