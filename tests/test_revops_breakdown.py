"""V2-R05. Signed movements and first-close feedback with historical and incomplete sources."""
from copy import deepcopy
from datetime import datetime, timezone
from typing import get_args

from app.campaign_operations_contracts import OutcomeFactor
from app.revops import CHECKS, attribution, breakdown, first_closes, outcomes, partition, source_totals
from test_revops_math import JAN, FEB, MAR, source_fixture


def test_feedback_at_month_boundary_keeps_first_classification_and_ignores_free_text():
    rows = [
        ("x", "open", JAN, "fit"), ("x", "won", JAN, "price"), ("x", "won", FEB, "timing"),
        ("x", "cancelled", MAR, "fit"), ("y", "lost", FEB, "supply"), ("y", "lost", MAR, "price"),
        ("z", "lost", FEB, "Internal synthetic note"), ("k", "lost", FEB),
        ("m", "won", FEB, ["price"]), (None, "lost", FEB, "price"),
    ]
    assert set(get_args(OutcomeFactor)) == set(CHECKS) - {"unclassified"}
    for month, expected in (("01", {"price": (1, 0)}), ("02", {"supply": (0, 1), "unclassified": (1, 2)}), ("03", {})):
        report = outcomes("campaign", "2026-" + month, datetime(2026, 3, 9, tzinfo=timezone.utc), first_closes(rows))
        assert {r["code"]: (r["won"], r["lost"]) for r in report["feedback"]} == expected
        assert report["closed"] == sum(won + lost for won, lost in expected.values())
        assert "synthetic note" not in str(report)


def test_missing_link_never_gets_credit_even_when_the_plan_or_time_looks_close():
    data = source_fixture()
    lead = data["leads"]["a"]
    assert attribution(lead, data) == ("media", None)
    cases = [
        ("sessions", "attributed", {"plan_id": "q"}, "plan_mismatch"),
        ("actions", "media", {"plan_id": "q"}, "plan_mismatch"),
        ("sessions", "attributed", {"action_id": None}, "missing_action"),
        ("sessions", "attributed", {"action_id": "unknown"}, "missing_action"),
        ("actions", "media", {"state": "cancelled"}, "not_executed"),
        ("sessions", "attributed", {"occurred_at": FEB}, "invalid_timeline"),
        ("actions", "media", {"executed_at": FEB}, "invalid_timeline"),
        ("sessions", "attributed", {"occurred_at": JAN.rstrip("Z")}, "invalid_timeline"),
        ("actions", "media", {"executed_at": "not a timestamp"}, "invalid_timeline"),
    ]
    for table, key, change, gap in cases:
        broken = deepcopy(data)
        broken[table][key].update(change)
        assert attribution(lead, broken) == (None, gap)
        group = partition(broken, [dict(rfq_id="a", kind="refund", amount_vnd=-7)])
        assert source_totals(broken, "2026-01", group)["unattributed_vnd"] == -7
        assert breakdown(group)[0]["gap"] == gap


def test_source_codes_never_collide_with_gap_names_and_zero_net_remains_visible():
    data = source_fixture()
    data["actions"]["missing_session"] = data["actions"].pop("media")
    data["sessions"]["attributed"]["action_id"] = "missing_session"
    groups = partition(data, [
        dict(rfq_id="a", kind="sale", amount_vnd=45),
        dict(rfq_id="a", kind="correction", amount_vnd=-10),
        dict(rfq_id="a", kind="cancellation", amount_vnd=-35),
        dict(rfq_id="c", kind="refund", amount_vnd=-35),
    ])
    before = deepcopy(groups)
    linked, unknown = breakdown(groups)
    assert linked["action_id"] == unknown["gap"] == "missing_session"
    assert linked["gap"] is None and unknown["action_id"] is None
    assert linked["entry_count"] == 3 and linked["figures"]["net_vnd"] == 0
    assert unknown["entry_count"] == 1 and unknown["figures"]["net_vnd"] == -35
    assert groups == before and breakdown({}) == []
