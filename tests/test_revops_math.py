"""V2-W06 boundaries that cannot safely rely on a particular server clock."""
from types import SimpleNamespace

import pytest

from app.revops import benchmark, by_source, first_closes, outcomes, reconcile, source_action
from app.knowledge_store import parse_time
from app.period_report import _number

JAN = "2026-01-31T16:59:59.999999Z"
FEB = "2026-01-31T17:00:00Z"
MAR = "2026-02-28T17:00:00Z"


def test_first_close_precedes_month_filter_and_survives_followup_and_cancellation():
    history = [
        ("one", "open", JAN), ("one", "won", JAN), ("one", "won", FEB), ("one", "cancelled", MAR),
        ("two", "lost", FEB), ("two", "lost", MAR), ("three", "cancelled", MAR), (None, "lost", FEB),
    ]
    views = [outcomes("plan", month, parse_time(MAR), first_closes(history)) for month in ("2026-01", "2026-02", "2026-03")]
    assert [(p["won"], p["lost"], p["win_rate"]) for p in views] == [(1, 0, 1), (0, 1, 0), (0, 0, None)]
    assert views[-1]["status"] == "running"


def test_opening_uses_recording_cutoff_not_revised_actual_and_keeps_measured_zero():
    book = [
        dict(month="2025-12", amount_vnd=100, recorded_at="2025-12-31T16:59:59Z"),
        dict(month="2025-12", amount_vnd=-100, recorded_at="2025-12-31T17:00:00Z"),
        dict(month="2026-01", amount_vnd=70, recorded_at=JAN),
        dict(month="2026-01", amount_vnd=-70, recorded_at=JAN),
        dict(month="2026-01", amount_vnd=-30, recorded_at=FEB),
    ]
    feb = benchmark(book, _number("2026-02"), -25)
    assert feb["previous_month"] == "2026-01" and feb["previous_forecast_vnd"] == 100
    assert feb["previous_actual_vnd"] == -30
    assert feb["forecast_vnd"] == 0 and feb["variance_vnd"] == -25
    assert benchmark(book, _number("2026-03"), None)["forecast_vnd"] is None
    assert benchmark(book, _number("2026-01"), None)["variance_vnd"] is None


def source_fixture():
    action = dict(plan_id="p", state="executed", executed_at=JAN, cost_vnd=15)
    session = dict(plan_id="p", action_id="media", occurred_at=JAN)
    request = dict(plan_id="p", session_id="attributed", occurred_at=JAN)
    return dict(actions={"media": action, "zero": dict(action, cost_vnd=0), "waiting": dict(action, state="scheduled")},
                sessions={"attributed": session}, leads={"a": request, "b": dict(request), "c": dict(request, session_id="none")})


@pytest.mark.parametrize(("bucket", "key", "change"), [
    ("actions", "media", {"plan_id": "different"}), ("actions", "media", {"state": "cancelled"}),
    ("actions", "media", {"executed_at": FEB}), ("sessions", "attributed", {"occurred_at": FEB}),
    ("sessions", "attributed", {"plan_id": "different"}), ("sessions", "attributed", {"action_id": "missing"}),
    ("sessions", "attributed", {"action_id": None}),
])
def test_no_media_credit_without_matching_plan_and_chronology(bucket, key, change):
    data = source_fixture()
    data[bucket][key].update(change)
    assert source_action(data["leads"]["a"], data) is None


def test_two_orders_one_execution_missing_credit_and_measured_zero_are_distinct():
    rows = [dict(rfq_id=key, amount_vnd=amount) for key, amount in (("a", 20), ("b", 45), ("a", -5), ("c", 30))]
    result = by_source(source_fixture(), "2026-01", rows)
    assert (result["attributed_vnd"], result["unattributed_vnd"], result["cost_vnd"]) == (60, 30, 15)
    assert result["sources"] == [dict(action_id="media", net_vnd=60, cost_vnd=15),
                                 dict(action_id="zero", net_vnd=None, cost_vnd=0)]


def test_rereading_later_revisions_never_moves_original_sale_or_win_to_new_month():
    def event(sequence, at, gross, refund, status, state):
        value = dict(state=state, gross_vnd=gross, refunded_vnd=refund, last_event_at=at,
                     opportunity=dict(id="d", status=status), session_id=None)
        return SimpleNamespace(result=dict(entity="leads", entity_id="rfq", sequence=sequence, value=value,
                                           recorded_at=at, id=f"r{sequence}"))

    journal = [event(1, JAN, 0, 0, "won", "ordered"), event(2, JAN, 100, 0, "won", "confirmed"),
               event(3, FEB, 100, 45, "won", "confirmed"), event(4, FEB, 100, 45, "won", "confirmed"),
               event(5, MAR, 100, 45, "cancelled", "cancelled")]
    reports = [reconcile("p", month, parse_time(MAR), journal[::-1]) for month in ("2026-01", "2026-02", "2026-03")]
    assert [r["figures"]["net_vnd"] for r in reports] == [100, -45, -55]
    assert [r["closed"] for r in reports] == [1, 0, 0]
    assert [r["forecast"]["forecast_vnd"] for r in reports] == [None, 100, -45]

    neutral = [journal[0], journal[1], event(3, JAN, 100, 100, "won", "confirmed")]
    report = reconcile("p", "2026-01", parse_time(MAR), neutral)
    assert (report["unattributed_entries"], report["unattributed_vnd"]) == (2, 0)
    assert any("phiên truy cập" in suggestion for suggestion in report["recommendations"])
