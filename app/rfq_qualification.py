"""V2-M02. Explain a visible, open quote request without storing another lead or decision."""
from datetime import date
from typing import get_args

from pydantic import TypeAdapter

from .campaign_operations_crm import DISCRETE_UNITS, missing_fields
from .knowledge_contracts import Amount, Unit
from .text_hygiene import comparable

_AMOUNT = TypeAdapter(Amount)
_UNITS = frozenset(get_args(Unit))


def visible_text(value):
    return isinstance(value, str) and bool(comparable(value).strip())


def consistent_details(value):
    """Check journal evidence, including the original selling unit and pinned minimums."""
    unit = value.get("unit")
    if not isinstance(unit, str) or unit not in _UNITS or not visible_text(value.get("product_id")):
        return False
    location = value.get("location")
    if location is not None and not visible_text(location):
        return False
    thresholds = value.get("minimum_order_quantities", [])
    if not isinstance(thresholds, list):
        return False
    try:
        day = value["required_date"]
        if day is not None and date.fromisoformat(day).isoformat() != day:
            return False
        quantity = value["quantity"]
        if quantity is not None:
            if not isinstance(quantity, str):
                return False
            amount = _AMOUNT.validate_python(quantity)
            if unit in DISCRETE_UNITS and amount != amount.to_integral_value():
                return False
        for minimum in thresholds:
            if not isinstance(minimum, str):
                return False
            _AMOUNT.validate_python(minimum)
        # Reuse the same rules as intake. Do not trust an empty list when a source field disagrees.
        return missing_fields(value) == value.get("missing")
    except (KeyError, TypeError, ValueError):
        return False


def accepted_by_recipient(value, eligible):
    subject = value.get("assignee_id")
    if value.get("sales_accepted") is not True or not visible_text(subject):
        return False
    history = value.get("feedback")
    if not isinstance(history, list):
        return False
    decisions = [note for note in history if isinstance(note, dict) and note.get("step") == "accept"]
    return (len(decisions) == 1 and decisions[0].get("actor") == subject and visible_text(decisions[0].get("text"))
            and bool(eligible(subject, "sales_recipient")))


def assess(value, action, eligible):
    """Use after the live permission and open-state filters. Return codes only, never customer answers."""
    state = value["state"]
    review = {"stage": "review", "reason": "verify_details"}
    if not consistent_details(value):
        return review
    if state in {"accepted", "quoted"}:
        if value["missing"]:
            return review
        if accepted_by_recipient(value, eligible):
            return {"stage": "sql", "reason": "accepted_by_sales"}
        return {"stage": "review", "reason": "verify_acceptance"}
    if value.get("sales_accepted") is not False:
        return review
    if state in {"received", "consulting"} and value["missing"]:
        return {"stage": "lead", "reason": "needs_details"}
    if value["missing"]:
        return review
    if state in {"qualified", "awaiting_assignment"}:
        return {"stage": "mql", "reason": "ready_to_assign"}
    if state == "assigned":
        return {"stage": "mql", "reason": "reassign" if action == "reassign" else "awaiting_sales"}
    return review
