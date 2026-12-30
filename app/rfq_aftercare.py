"""Order-linked service and optional nurture in the synthetic campaign journal."""
import re
from typing import Literal, get_args

from pydantic import model_validator

from . import rfq_permission
from .campaign_operations_contracts import Id, Observation, Positive
from .knowledge_store import aware, conflict, parse_time, stamp
from .redaction import mask

ROLES = {"open": "business_owner", "transfer": "business_owner", "resolve": "service_assignee", "nurture": "marketing_operator",
         "complain": "service_assignee", "review": "business_owner"}
Category = Literal["delivery", "quality", "billing", "service"]
Outcome = Literal["remedied", "explained", "not_upheld"]


class Aftercare(Observation):
    kind: Literal["aftercare"]
    rfq_id: Id
    expected_revision: Positive
    step: Literal["open", "transfer", "resolve", "nurture", "complain", "review"]
    complaint_id: Id | None = None
    category: Category | None = None
    outcome: Outcome | None = None
    order_id: Id | None = None
    ticket_id: Id | None = None
    assignee_id: Id | None = None
    topic: Literal["delivery", "usage", "warranty"] | None = None

    @model_validator(mode="after")
    def exact_fields(self):
        required = {"open": {"order_id", "assignee_id", "topic"},
                    "complain": {"order_id", "ticket_id", "category"},
                    "review": {"order_id", "ticket_id", "complaint_id", "outcome"},
                    "transfer": {"order_id", "ticket_id", "assignee_id"}, "resolve": {"order_id", "ticket_id"}, "nurture": set()}
        supplied = {key for key in ("order_id", "ticket_id", "assignee_id", "topic", "complaint_id", "category", "outcome") if getattr(self, key) is not None}
        if supplied != required[self.step]:
            raise ValueError("Thiếu hoặc thừa trường khi xử lý yêu cầu sau bán.")
        return self


def valid_complaint(ticket):
    """Ordinary tickets predate complaint tracking. Never treat damaged evidence as ordinary."""
    if "complaint" not in ticket:
        return True
    case = ticket["complaint"]
    if (not isinstance(case, dict) or set(case) != {"id", "category", "reported_at", "outcome", "reviewed_at"}
            or not isinstance(case["id"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", case["id"])
            or case["category"] not in get_args(Category)):
        return False
    try:
        reported = parse_time(case["reported_at"])
        if not reported.tzinfo or (ticket.get("opened_at") and reported < parse_time(ticket["opened_at"])):
            return False
        if ticket.get("status") == "open":
            return case["outcome"] is None and case["reviewed_at"] is None
        reviewed = parse_time(case["reviewed_at"])
        return (ticket.get("status") == "resolved" and case["outcome"] in get_args(Outcome)
                and reviewed.tzinfo is not None and reviewed >= reported)
    except (AttributeError, TypeError, ValueError, OverflowError):
        return False


def independent(desk, row):
    # Reassignment must never allow the original reporter to review their own complaint.
    return bool(row.get("complaint_reporter") and desk.actor not in (row["complaint_reporter"], row["support"]["assignee_id"]))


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
        ticket = row.get("support")
        # Validate against the confirmed sale before hiding commercial fields from service staff.
        if ticket is not None and (ticket.get("order_id") != confirmed_order(row)
                                   or not ticket.get("id") or not ticket.get("assignee_id")
                                   or ticket.get("topic") not in {"usage", "warranty", "delivery"}
                                   or ticket.get("status") not in {"open", "resolved"} or not valid_complaint(ticket)):
            return role != "service_assignee"
        allowed = "service_follow_up" in rights
        if role == "service_assignee" and (not allowed or not assigned(desk, row)):
            return False
        item["aftercare"] = {"service_allowed": allowed}
        if role == "business_owner" and row.get("support"):
            item["aftercare"]["assignee_active"] = assigned(desk, row)
            if allowed and ticket.get("complaint"):
                item["aftercare"]["can_review"] = (ticket["status"] == "open" and independent(desk, row)
                                                    and item["aftercare"]["assignee_active"])
        if role != "service_assignee":
            item["aftercare"]["net_vnd"] = row["gross_vnd"] - row["refunded_vnd"]
    elif role == "service_assignee":
        return False
    return True


def opening_time(ticket, observed):
    # Legacy tickets have no opening timestamp. Refunds and transfers also update last_event_at.
    raw = ticket.get("opened_at")
    if isinstance(raw, str):
        try:
            opened = parse_time(raw)
            if opened.tzinfo and opened <= observed:
                return aware(opened)
        except (OverflowError, ValueError):
            pass
    return None


def support_queue(items, role, observed):
    """Project the already authorized inbox. Never use an old receipt to recover hidden rows."""
    observed = aware(observed)
    entries = []
    for item in items:
        if item["entity"] != "leads":
            continue
        care, row = item.get("aftercare") or {}, item["value"]
        ticket = row.get("support")
        if row["state"] != "confirmed" or care.get("service_allowed") is not True or not ticket or not valid_complaint(ticket):
            continue
        if ticket["status"] == "resolved":
            step = "done"
        elif role == "business_owner" and not care["assignee_active"]:
            step = "reassign"
        elif ticket.get("complaint"):
            step = "review" if role == "business_owner" else "await_review"
        else:
            step = "resolve" if role == "service_assignee" else "monitor"
        opened = opening_time(ticket, observed)
        entries.append({
            "plan_id": row["plan_id"], "rfq_id": row["id"], "revision": row["revision"],
            "order_id": ticket["order_id"], "ticket_id": ticket["id"], "topic": ticket["topic"],
            "status": ticket["status"], "next_step": step, "opened_at": stamp(opened) if opened else None,
            "elapsed_seconds": int((observed - opened).total_seconds()) if opened and step != "done" else None,
        })
    # A stranded assignment takes priority, even if another open request is older.
    entries.sort(key=lambda e: (e["status"] == "resolved", e["next_step"] != "reassign",
                                e["opened_at"] is None, e["opened_at"] or "", e["ticket_id"]))
    resolved = sum(e["status"] == "resolved" for e in entries)
    return {"observed_at": stamp(observed), "entries": entries, "open_count": len(entries) - resolved,
            "reassign_count": sum(e["next_step"] == "reassign" for e in entries), "resolved_count": resolved}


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
    if not valid_complaint(ticket):
        conflict("Dữ liệu khiếu nại chưa nhất quán. Cần đối chiếu phiếu.")
    if cmd.step == "review":
        if ((ticket.get("complaint") or {}).get("id") != cmd.complaint_id
                or not independent(desk, row) or not assigned(desk, row)):
            conflict("Cần đúng khiếu nại, người hỗ trợ còn quyền và quản lý độc lập.")
    elif cmd.step in {"resolve", "complain"}:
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
                                topic=cmd.topic, status="open", opened_at=event["recorded_at"])
    else:
        if row["support"]["status"] != "open":
            conflict("Yêu cầu đã được xử lý.")
        ticket = row["support"]
        if cmd.step == "complain":
            if "complaint" in ticket:
                conflict("Phiếu đã có khiếu nại.")
            case = dict(id=event["id"], category=cmd.category, reported_at=event["recorded_at"], outcome=None, reviewed_at=None)
            value.update(support=dict(ticket, complaint=case), complaint_reporter=desk.actor)
        elif cmd.step == "review":
            grant = desk.active_grant(desk.actor, "business_owner")
            if not grant:
                conflict("Quyền xét khiếu nại đã đổi.")
            case = dict(ticket["complaint"], outcome=cmd.outcome, reviewed_at=event["recorded_at"])
            value.update(support=dict(ticket, status="resolved", complaint=case), complaint_review_grant=grant)
        elif cmd.step == "transfer":
            if row["support"]["assignee_id"] == cmd.assignee_id and assigned(desk, row):
                conflict("Yêu cầu đã giao cho người này.")
            value["support"] = dict(row["support"], assignee_id=cmd.assignee_id)
        else:
            if "complaint" in ticket:
                conflict("Chỉ quản lý độc lập được kết thúc khiếu nại.")
            value["support"] = dict(ticket, status="resolved")
        if not valid_complaint(value["support"]):
            conflict("Cần đối chiếu mốc thời gian của khiếu nại.")
    if cmd.step in {"open", "transfer"}:
        value["support_grant"] = desk.active_grant(cmd.assignee_id, "service_assignee")
    return value
