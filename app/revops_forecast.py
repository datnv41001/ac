"""Immutable, independently approved monthly forecasts for the campaign finance desk."""
from typing import Annotated, Literal, get_args

from pydantic import Field

from . import period_report as periods
from .campaign_operations_contracts import Id, Money
from .knowledge_contracts import Input
from .knowledge_models import KnowledgeCommand
from .knowledge_store import conflict, missing, parse_time, stamp
from .models import new_id

OP = "revops_forecast"
Basis = Literal["pipeline", "contracts", "trend"]


class Target(Input):
    key: Id
    month: Annotated[str, Field(pattern=r"^20[0-9]{2}-(0[1-9]|1[0-2])$")]
    expected_revision: Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]


class Propose(Target):
    step: Literal["propose"]
    amount_vnd: Money
    basis: Basis


class Review(Target):
    step: Literal["approve", "reject"]
    proposal_id: Id


def next_period(now):
    cutoff = periods._start(periods._number(periods.month_of(now)) + 1)
    return periods.month_of(cutoff), cutoff


def valid_approval(row):
    if (not row or row.get("status") != "approved" or not row.get("proposal_id")
            or not row.get("proposer") or not row.get("reviewer") or row["proposer"] == row["reviewer"]
            or row.get("basis") not in get_args(Basis) or type(row.get("amount_vnd")) is not int
            or not 0 <= row["amount_vnd"] <= 9_000_000_000_000):
        return False
    try:
        approved = parse_time(row["approved_at"])
        proposed = parse_time(row["proposed_at"])
        if not proposed.tzinfo or next_period(proposed)[0] != row["month"] or proposed > approved:
            return False
        return bool(approved.tzinfo and next_period(approved)[0] == row["month"])
    except (KeyError, AttributeError, ValueError, TypeError, OverflowError):
        return False


def opening(statement, actual):
    # Never fill an absent approval with the reconstructed prior-month comparison.
    if not valid_approval(statement):
        return dict(status="missing", amount_vnd=None, basis=None, approved_at=None, variance_vnd=None)
    amount = statement["amount_vnd"]
    return dict(status="approved", amount_vnd=amount, basis=statement["basis"], approved_at=statement["approved_at"],
                variance_vnd=actual - amount if actual is not None else None)


def current(store, campaign_id, month):
    if not store.approver:
        missing()
    result = KnowledgeCommand.result
    query = store.query(KnowledgeCommand).where(
        KnowledgeCommand.operation == OP, KnowledgeCommand.visibility == "restricted",
        result["campaign_id"].as_string() == campaign_id, result["month"].as_string() == month)
    row = store.db.scalar(query.order_by(result["revision"].as_integer().desc()).limit(1))
    return row.result if row else {}


def preview(store, campaign_id):
    month, cutoff = next_period(store.now())
    row = current(store, campaign_id, month)
    status = row.get("status", "empty")
    return dict(month=month, cutoff_at=cutoff.isoformat(), revision=row.get("revision", 0), status=status,
                proposal_id=row.get("proposal_id"), amount_vnd=row.get("amount_vnd"), basis=row.get("basis"),
                proposed_at=row.get("proposed_at"), approved_at=row.get("approved_at"),
                can_propose=status in ("empty", "rejected"),
                can_review=status == "pending" and store.actor != row["proposer"])


def record(store, campaign_id, body):
    if not store.approver:
        missing()

    def apply(at):
        # Command admission uses server time under the brand lock. A retry only reads
        # the original actor's receipt, even when the month has since rolled over.
        if body.month != next_period(at)[0]:
            conflict("Chỉ được ghi dự báo cho tháng kế tiếp. Tải lại để kiểm tra kỳ.")
        prior = current(store, campaign_id, body.month)
        if prior.get("revision", 0) != body.expected_revision:
            conflict("Phiên bản đã thay đổi. Kiểm tra lại dự báo trước khi tiếp tục.")
        receipt = new_id()
        if isinstance(body, Propose):
            if prior and prior["status"] != "rejected":
                conflict("Kỳ đã có dự báo chờ duyệt hoặc đã chốt.")
            row = dict(campaign_id=campaign_id, month=body.month, status="pending", amount_vnd=body.amount_vnd,
                       basis=body.basis, proposed_at=stamp(at), proposal_id=receipt, proposer=store.actor,
                       reviewer=None, approved_at=None)
        else:
            if prior.get("status") != "pending" or prior["proposal_id"] != body.proposal_id:
                conflict("Cần đúng bản dự báo đang chờ duyệt.")
            if prior["proposer"] == store.actor:
                conflict("Cần người có quyền tài chính khác xét dự báo.")
            if at < parse_time(prior["proposed_at"]):
                conflict("Thời điểm xét sớm hơn đề xuất. Kiểm tra lại đồng hồ máy chủ.")
            approve = body.step == "approve"
            row = dict(prior, status="approved" if approve else "rejected", reviewer=store.actor,
                       approved_at=stamp(at) if approve else None)
        row.update(id=receipt, step=body.step, recorded_at=stamp(at), revision=body.expected_revision + 1)
        return row, "restricted", None

    row = store.command(OP, body, apply, target=campaign_id)
    return {k: row[k] for k in ("id", "month", "revision", "step", "proposal_id", "status")}
