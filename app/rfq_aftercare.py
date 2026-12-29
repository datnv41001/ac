"""Order-linked service and optional nurture in the synthetic campaign journal."""
from typing import Literal

from pydantic import model_validator

from . import rfq_permission
from .campaign_operations_contracts import Id, Observation, Positive
from .knowledge_store import aware, conflict, parse_time, stamp
from .redaction import mask

ROLES = {"open": "business_owner", "transfer": "business_owner", "resolve": "service_assignee", "nurture": "marketing_operator"}


class Aftercare(Observation):
    kind: Literal["aftercare"]
    rfq_id: Id
    expected_revision: Positive
    step: Literal["open", "transfer", "resolve", "nurture"]
    order_id: Id | None = None
    ticket_id: Id | None = None
    assignee_id: Id | None = None
    topic: Literal["delivery", "usage", "warranty"] | None = None

    @model_validator(mode="after")
    def exact_fields(self):
        required = {"open": {"order_id", "assignee_id", "topic"},
                    "transfer": {"order_id", "ticket_id", "assignee_id"}, "resolve": {"order_id", "ticket_id"}, "nurture": set()}
        supplied = {key for key in ("order_id", "ticket_id", "assignee_id", "topic") if getattr(self, key) is not None}
        if supplied != required[self.step]:
            raise ValueError("Thiếu hoặc thừa trường khi xử lý yêu cầu sau bán.")
        return self


def confirmed_order(row):
    deal = row.get("opportunity") or {}
    if (row.get("landing_source") and row["state"] == "confirmed" and row.get("ordered") and row.get("confirmed")
            and deal.get("status") == "won" and row["gross_vnd"] == deal.get("order_amount_vnd")):
        return deal.get("order_id")


def returned(row):
    if not row.get("landing_source") or row["state"] != "rejected":
        return None
    reason = (row.get("opportunity") or {}).get("reason") or next(
        (f["text"] for f in reversed(row["feedback"]) if f["step"] == "reject"), "")
    return mask(reason) if reason.strip() else "Sales từ chối tiếp nhận."


def assigned(desk, row):
    ticket = row.get("support")
    return bool(ticket and row.get("support_grant") and
                desk.active_grant(ticket["assignee_id"], "service_assignee") == row["support_grant"])


def project(desk, item, rights):
    """Show current permission, never a snapshot of permission from a receipt."""
    role, row = desk.role, item["value"]
    if role in {"marketing_operator", "business_owner"} and (reason := returned(row)):
        allowed = "offers" in rights
        item["aftercare"] = {"return_reason": reason, "nurture_allowed": allowed,
                             "nurture_active": allowed and bool(row.get("nurture_receipt"))}
    elif role in {"business_owner", "sales_recipient", "service_assignee"} and confirmed_order(row):
        allowed = "service_follow_up" in rights
        if role == "service_assignee" and (not allowed or not assigned(desk, row)):
            return False
        item["aftercare"] = {"service_allowed": allowed}
        if role == "business_owner" and row.get("support"):
            item["aftercare"]["assignee_active"] = assigned(desk, row)
        if role != "service_assignee":
            item["aftercare"]["net_vnd"] = row["gross_vnd"] - row["refunded_vnd"]
    elif role == "service_assignee":
        return False
    return True


def check(desk, user, cmd, row, sources):
    """Runs after campaign and actor checks, before replay and before appending."""
    source = sources.get(row["id"])
    if not source:
        conflict("Không xác minh được phiếu gốc.")
    grants = rfq_permission.purposes(desk.store, user, desk.cid, {row["id"]: source}, lock=True)
    rights = grants.get(row["id"], ())
    if cmd.step == "nurture":
        if not returned(row) or "offers" not in rights:
            conflict("Chỉ xếp phiếu trả lại còn quyền nhận ưu đãi.")
        return
    if not cmd.order_id or confirmed_order(row) != cmd.order_id or "service_follow_up" not in rights:
        conflict("Cần đúng đơn đã xác nhận và quyền hỗ trợ còn hiệu lực.")
    ticket = row.get("support") or {}
    if cmd.step != "open" and (ticket.get("id"), ticket.get("order_id")) != (cmd.ticket_id, cmd.order_id):
        conflict("Cần đúng yêu cầu của đơn này.")
    if cmd.step == "resolve":
        if ticket.get("assignee_id") != desk.actor or not assigned(desk, row):
            conflict("Cần đúng người đang phụ trách đơn này.")
    elif not desk.active_grant(cmd.assignee_id, "service_assignee"):
        conflict("Người xử lý cần có quyền dịch vụ ở chiến dịch này.")


def decide(desk, cmd, row, event):
    if cmd.occurred_at < parse_time(row["last_event_at"]) or cmd.occurred_at > aware(desk.store.now()):
        conflict("Thời điểm xử lý phiếu không hợp lệ.")
    value = dict(row, revision=row["revision"] + 1, last_event_at=stamp(cmd.occurred_at))
    if cmd.step == "nurture":
        if row.get("nurture_receipt"):
            conflict("Phiếu đã có trong danh sách nuôi dưỡng.")
        value["nurture_receipt"] = event["id"]
    elif cmd.step == "open":
        if row.get("support"):
            conflict("Đơn này đã có yêu cầu hỗ trợ.")
        value["support"] = dict(id=event["id"], order_id=cmd.order_id, assignee_id=cmd.assignee_id,
                                topic=cmd.topic, status="open")
    else:
        if row["support"]["status"] != "open":
            conflict("Yêu cầu đã được xử lý.")
        if cmd.step == "transfer":
            if row["support"]["assignee_id"] == cmd.assignee_id and assigned(desk, row):
                conflict("Yêu cầu đã giao cho người này.")
            value["support"] = dict(row["support"], assignee_id=cmd.assignee_id)
        else:
            value["support"] = dict(row["support"], status="resolved")
    if cmd.step in {"open", "transfer"}:
        value["support_grant"] = desk.active_grant(cmd.assignee_id, "service_assignee")
    return value
