"""Current next steps for visible RFQs. No ownership changes or commercial decisions on read."""
from .knowledge_store import aware, parse_time, stamp

ROUTING = {"received": "refer", "qualified": "assign", "awaiting_assignment": "assign"}
ASSIGNED = {"consulting": "complete_details", "assigned": "respond"}
COMMERCIAL = {"accepted", "quoted"}


def deadline(value, observed_at):
    if value["state"] != "assigned":
        return "not_applicable", None
    due = value.get("response_due_at")
    if due is None:
        return "unset", None
    if isinstance(due, str):
        try:
            moment = parse_time(due)
            if moment.tzinfo:
                return ("overdue" if aware(moment) <= observed_at else "upcoming"), stamp(moment)
        except (ValueError, OverflowError):
            pass
    return "invalid", None


def next_step(value, role, eligible):
    state = value["state"]
    if state in ROUTING:
        # A consultation can still carry the former adviser. No commercial owner yet.
        return ROUTING[state], None
    subject = value.get("assignee_id")
    if state in ASSIGNED:
        return (ASSIGNED[state] if subject and eligible(subject, "sales_recipient") else "reassign"), subject
    if state not in COMMERCIAL:
        return None, None
    # Marketing follows the handoff without seeing quote status or inferring approval.
    if role == "marketing_operator":
        return "follow_up", subject
    if not subject or not eligible(subject, "sales_recipient"):
        # Commercial acceptance has already happened. The CRM no longer permits reassignment.
        return "check_access", subject
    if not value.get("landing_source"):
        return "follow_up", subject
    if state == "quoted":
        return "verify_outcome", subject
    draft = (value.get("opportunity") or {}).get("status") == "draft"
    return ("review_quote" if draft else "draft_quote"), subject


def snapshot(items, role, observed_at, eligible):
    """Use only consent-checked, role-filtered items. Never duplicate answers, feedback or terms."""
    now = aware(observed_at)
    entries = []
    for item in items:
        if item["entity"] != "leads" or item.get("quote_blocked"):
            continue
        value = item["value"]
        if value.get("contact_purpose") != "quote_request":
            continue
        # Legacy landing events can lack an intake entirely. Never infer consent from attribution.
        if value.get("landing_source") or "intake" in value:
            consent = (value.get("intake") or {}).get("consent")
            if consent != {"purpose": "quote_request", "granted": True} or consent["granted"] is not True:
                continue
        action, subject = next_step(value, role, eligible)
        if not action:
            continue
        status, due = deadline(value, now)
        entries.append({
            "rfq_id": value["id"], "plan_id": value["plan_id"], "revision": value["revision"],
            "assignee_id": subject, "missing": list(value["missing"]), "next_step": action,
            "deadline": status, "response_due_at": due,
        })
    return {"observed_at": stamp(now), "entries": entries}
