"""V2-M02: only active, evidenced, in-scope quote requests can have a current stage."""
from copy import deepcopy
from datetime import datetime, timezone

from app.campaign_role_desk import rfq_identity_review
from app.rfq_coordination import snapshot

NOW = datetime(2026, 12, 29, 9, tzinfo=timezone.utc)
REVIEW = {"stage": "review", "reason": "verify_details"}
SQL = {"stage": "sql", "reason": "accepted_by_sales"}
ROUTE = "marketing_operator"


def request(**changes):
    return dict({"id": "r", "plan_id": "private-plan", "revision": 6, "product_id": "p", "unit": "machine",
                 "state": "accepted", "contact_purpose": "quote_request", "quantity": "5",
                 "required_date": "2027-01-02", "location": "Kho nội bộ", "assignee_id": "recipient", "missing": [],
                 "sales_accepted": True, "feedback": [{"actor": "recipient", "step": "accept", "text": "Kiểm tra riêng"}]},
                **changes)


def entries(value, role=ROUTE, allowed=True, **flags):
    def eligible(actor, staff):
        return allowed and (actor, staff) == ("recipient", "sales_recipient")

    before = deepcopy(value)
    result = snapshot([dict(entity="leads", value=value, **flags)], role, NOW, eligible)
    assert before == value
    return result["entries"]


def test_only_the_assigned_acceptance_counts_even_after_a_quote_or_consultation():
    good = request()["feedback"][0]
    for state in ("accepted", "quoted"):
        value = request(state=state, opportunity={"status": "approved", "gross_vnd": 12345})
        for role in ("business_owner", ROUTE, "sales_recipient"):
            assert entries(value, role)[0]["qualification"] == SQL
            assert entries(value, role, False)[0]["qualification"] == {"stage": "review", "reason": "verify_acceptance"}
        for fields in ({"sales_accepted": 1}, {"sales_accepted": False}, {"assignee_id": None}, {"feedback": None},
                       {"feedback": [good, good]}, {"feedback": [dict(good, actor="other")]},
                       {"feedback": [dict(good, text=" \u200b ")]}, {"feedback": [dict(good, step="consultation")]}):
            entry, = entries({**value, **fields})
            assert entry["qualification"] == {"stage": "review", "reason": "verify_acceptance"}
            assert entry["next_step"] == "follow_up"


def test_inconsistent_or_missing_journal_fields_never_generate_a_positive_status_or_expose_text():
    for fields in ({"quantity": "NaN"}, {"quantity": 1}, {"quantity": "2.5"}, {"quantity": "-1"}, {"location": " \u200b "},
                   {"required_date": "2026-02-29"}, {"product_id": ""}, {"unit": "invalid"},
                   {"minimum_order_quantities": ["6"]}, {"minimum_order_quantities": ["3", "4"]},
                   {"minimum_order_quantities": None}, {"minimum_order_quantities": ["not numeric"]},
                   {"missing": None}, {"missing": "private"}, {"missing": ["private"]}):
        entry, = entries(request(**fields))
        assert entry["qualification"] == REVIEW and entry["missing"] == []
    value = request()
    del value["missing"]
    assert entries(value)[0]["qualification"] == REVIEW


def test_shared_device_or_expired_deadline_never_merges_or_promotes_a_request():
    first = request(session_id="shared", state="assigned", sales_accepted=False, feedback=[],
                    response_due_at=NOW.isoformat())
    second = request(id="r2", session_id="shared")
    data = snapshot([dict(entity="leads", value=row) for row in (first, second)], ROUTE, NOW, lambda *_: True)
    pending, accepted = data["entries"]
    assert pending["qualification"] == {"stage": "mql", "reason": "awaiting_sales"}
    assert pending["deadline"] == "overdue" and accepted["qualification"] == SQL
    assert "shared" not in str(data) and "Kiểm tra riêng" not in str(data) and "Kho nội bộ" not in str(data)


def test_exact_minimum_uses_the_selling_unit_and_the_original_quantity_threshold():
    value = request(unit="kg", quantity="1.250", minimum_order_quantities=["1.25"],
                    state="awaiting_assignment", sales_accepted=False, feedback=[])
    row, = entries(value)
    assert row["qualification"] == {"stage": "mql", "reason": "ready_to_assign"} and row["assignee_id"] is None
    below = dict(value, quantity="1.249", state="consulting", missing=["commercial_moq"])
    assert entries(below)[0]["qualification"] == {"stage": "lead", "reason": "needs_details"}
    assert entries(dict(below, missing=[]))[0]["qualification"] == REVIEW


def test_closed_or_blocked_requests_and_legacy_consent_are_not_a_pipeline():
    for state in ("cancelled", "rejected", "ordered", "confirmed"):
        assert not entries(request(state=state))
    assert not entries(request(), quote_blocked=True)
    assert not entries(request(contact_purpose="none"))
    consent = {"purpose": "quote_request", "granted": True}
    for intake in (None, 1, "old", {}, {"consent": dict(consent, granted=1)}, {"consent": dict(consent, purpose="offers")}):
        value = request(landing_source={"id": "source"}, intake=intake)
        assert rfq_identity_review(value)["reason"] == "no_quote_permission"
        assert not entries(value)
    assert not entries(request(landing_source={}))
    value = request(landing_source={"id": "source"}, intake={"consent": consent})
    assert entries(value)[0]["qualification"] == SQL
    assert rfq_identity_review(value)["decision"] == "keep_separate"
