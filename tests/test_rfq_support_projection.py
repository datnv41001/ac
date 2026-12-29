"""Edge cases for order-scoped service inboxes. No customer identifiers or commercial detail."""
from datetime import datetime, timezone
from types import SimpleNamespace

from app.rfq_aftercare import project, support_queue


NOW = datetime(2026, 12, 29, 9, tzinfo=timezone.utc)


def inquiry(code):
    ticket = dict(id=code, topic="usage", order_id="order-" + code, status="open", assignee_id="staff")
    row = dict(id="rfq-" + code, revision=8, plan_id="plan", state="confirmed", support=ticket,
               landing_source=True, ordered=True, confirmed=True, gross_vnd=30, refunded_vnd=0,
               last_event_at="2026-12-29T08:59:59Z", support_grant="grant",
               opportunity=dict(status="won", order_id=ticket["order_id"], order_amount_vnd=30))
    return dict(entity="leads", value=row)


def test_support_clock_never_guesses_from_last_activity():
    legacy = inquiry("old")
    current = inquiry("new")
    current["value"]["support"]["opened_at"] = "2026-12-29T15:00:00+07:00"
    for item in (legacy, current):
        item["aftercare"] = dict(service_allowed=True)
    for raw in (None, "not a timestamp", "2026-12-29T09:01:00Z", "2026-12-28T09:00:00", 0):
        if raw is not None:
            legacy["value"]["support"]["opened_at"] = raw
        queue = support_queue([legacy, current], "service_assignee", NOW)
        first, second = queue["entries"]
        assert (first["opened_at"], first["elapsed_seconds"]) == ("2026-12-29T08:00:00+00:00", 3600)
        assert second["ticket_id"] == "old" and second["opened_at"] is second["elapsed_seconds"] is None


def test_mismatched_ticket_cannot_cross_orders():
    for field, invalid in (("order_id", "order-b"), ("status", "unknown"), ("id", ""), ("topic", "other")):
        item = inquiry("a")
        item["value"]["support"][field] = invalid
        for role in ("service_assignee", "business_owner"):
            desk = SimpleNamespace(role=role, active_grant=lambda *_: "grant")
            assert project(desk, item, {"service_follow_up"}) == (role == "business_owner")
            assert "aftercare" not in item
            assert not support_queue([item], role, NOW)["entries"]


def test_support_priority_ignores_unrelated_items_and_breaks_ties():
    rows = [inquiry(code) for code in ("c", "b", "a", "d", "e")]
    for item in rows:
        item["aftercare"] = dict(service_allowed=True, assignee_active=True)
        item["value"]["support"]["opened_at"] = "2026-12-29T08:00:00Z"
    rows[0]["aftercare"]["assignee_active"] = False
    rows[3]["aftercare"]["service_allowed"] = False
    rows[4]["value"]["support"]["status"] = "resolved"
    rows.append(dict(entity="appointments", value={"id": "rfq-a"}))
    actual = support_queue(rows, "business_owner", NOW)
    assert actual == support_queue(rows[::-1], "business_owner", NOW)
    assert actual["open_count"] == 3 and actual["reassign_count"] == actual["resolved_count"] == 1
    assert [r["ticket_id"] for r in actual["entries"]] == ["c", "a", "b", "e"]
