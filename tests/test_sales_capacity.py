"""V2-M01. Exercise signed quarterly assumptions through both planner and manager APIs."""
import unicodedata

from agency_fixtures import account
from knowledge_fixtures import accepted, scope
from test_icp_profile import refused
from test_sales_planner import Planning
from test_sales_targets import Targets


def assumption(line, **changes):
    return {"team": line["team"], "region": line["region"], "staff": 2,
            "monthly_opportunities": 7, "win_percent": 25, "average_vnd": 2_111_111, **changes}


def test_territory_surplus_never_hides_another_shortfall_or_unallocated_revenue(api):
    d = Targets(api)
    a, b = d.allocations
    inputs = [assumption(b, staff=1, monthly_opportunities=10, win_percent=100, average_vnd=2_000_000),
              assumption(a)]
    body = d.proposal(capacity=inputs)
    first = accepted(d.submit(body))
    assert set(first) == {"digest", "revision"} and accepted(d.submit(body)) == first
    # Even if the allocation is identical, the assumptions are part of the decision.
    revised = [{**inputs[0], "staff": 0}, inputs[1]]
    refused(d.submit({**body, "capacity": revised}), 409)
    refused(d.approve(first, d.owner), 409)
    pending, = accepted(d.board(d.admin))["history"]
    assert pending["can_approve"] and len(pending["capacity"]) == 2
    assert all(item in pending["capacity"] for item in inputs)
    review = pending["capacity_review"]
    rows = {(r["team"], r["region"]): r for r in review["territories"]}
    assert len(rows) == len(review["territories"]) == 2
    north, central = rows["Đội Một", "Hà Nội"], rows["Đội Hai", "Huế"]
    assert north["assumptions"] == {"staff": 2, "monthly_opportunities": 7, "win_percent": 25,
                                    "average_vnd": 2_111_111}
    # Round down once, after multiplying all factors. Even a combined surplus cannot staff Hà Nội.
    assert (north["assigned_vnd"], north["capacity_vnd"], north["shortfall_vnd"], north["surplus_vnd"]) == (
        30_000_000, 22_166_665, 7_833_335, 0)
    assert (central["assigned_vnd"], central["capacity_vnd"], central["shortfall_vnd"], central["surplus_vnd"]) == (
        45_000_000, 60_000_000, 0, 15_000_000)
    assert (review["missing_count"], review["shortfall_vnd"], pending["unallocated_vnd"]) == (0, 7_833_335, 15_000_000)
    assert accepted(d.approve(first)) == first
    second = accepted(d.submit(d.proposal(expected_revision=1, capacity=revised)))
    assert second["digest"] != first["digest"]
    refused(d.approve(second, expected_digest=first["digest"]), 409)
    assert accepted(d.board())["current"]["capacity_review"] == review
    assert accepted(d.approve(second)) == second
    board = accepted(d.board())
    assert board["current"]["capacity_review"]["shortfall_vnd"] == 52_833_335
    assert board["history"][1]["capacity_review"] == review


def test_missing_capacity_and_zero_capacity_are_distinct_and_do_not_block_approval(api):
    d = Planning(api)
    grant = accepted(d.assign(d.viewer))["id"]
    old = d.proposal(grant_id=grant)
    first = accepted(d.submit(old, d.viewer))
    assert accepted(d.submit({**old, "capacity": None}, d.viewer)) == first
    accepted(d.approve(first))
    legacy = accepted(d.board())["current"]["capacity_review"]
    assert legacy["missing_count"] == 2 and legacy["shortfall_vnd"] is None
    assert len(legacy["territories"]) == 2 and all(r["assumptions"] is None for r in legacy["territories"])

    # The same team can split its staff between regions. An explicit zero is meaningful for one only.
    a, b = d.allocations
    partial = d.proposal(expected_revision=1, grant_id=grant, allocations=[a, {**b, "team": a["team"]}],
                         capacity=[assumption(a, staff=0)])
    second = accepted(d.submit(partial, d.viewer))
    assert accepted(d.approve(second)) == second
    current = accepted(d.board(d.viewer))["current"]
    review = current["capacity_review"]
    assert review["missing_count"] == 1 and review["shortfall_vnd"] is None
    territories = {r["region"]: r for r in review["territories"]}
    zero, unknown = territories["Hà Nội"], territories["Huế"]
    assert (zero["capacity_vnd"], zero["shortfall_vnd"], zero["surplus_vnd"]) == (0, 30_000_000, 0)
    assert unknown["assigned_vnd"] == 45_000_000
    assert all(unknown[k] is None for k in ("assumptions", "capacity_vnd", "shortfall_vnd", "surplus_vnd"))
    third = accepted(d.submit(d.proposal(expected_revision=2)))
    accepted(d.approve(third))
    cleared = accepted(d.board(d.viewer))["current"]
    assert not cleared.get("capacity") and cleared["capacity_review"] == legacy


def test_two_accounts_in_one_normalized_territory_share_one_capacity(api):
    d = Targets(api)
    a, b = d.allocations
    alias = {**b, "team": "ĐỘI  MỘT", "region": unicodedata.normalize("NFD", "hà nội")}
    rows = [a, alias]
    inputs = [assumption(a, monthly_opportunities=10, win_percent=50, average_vnd=2_500_000)]
    refused(d.submit(d.proposal(allocations=rows, capacity=inputs + [assumption(alias)])), 409)
    first = accepted(d.submit(d.proposal(allocations=rows, capacity=inputs)))
    accepted(d.approve(first))
    current = accepted(d.board())["current"]
    assert current["by_team"] == {"Đội Một": 75_000_000}
    assert current["by_region"] == {"Hà Nội": 75_000_000}
    review = current["capacity_review"]
    territory, = review["territories"]
    assert (territory["assigned_vnd"], territory["capacity_vnd"]) == (75_000_000, 75_000_000)
    assert (review["missing_count"], review["shortfall_vnd"], territory["surplus_vnd"]) == (0, 0, 0)


def test_unknown_pairs_invalid_assumptions_and_forged_results_never_advance_revision(api):
    d = Targets(api)
    a, b = d.allocations
    base = assumption(a)
    # Both labels are known, but their combination was never assigned.
    refused(d.submit(d.proposal(capacity=[assumption(a, region=b["region"])])), 409)
    for field, bad in (("staff", True), ("staff", -1), ("staff", 10001), ("monthly_opportunities", 1.5),
                       ("monthly_opportunities", 10001), ("win_percent", "25"), ("win_percent", 101),
                       ("average_vnd", 0), ("average_vnd", 9_000_000_000_000_001),
                       ("capacity_vnd", 0), ("region", "user@example.invalid")):
        refused(d.submit(d.proposal(capacity=[{**base, field: bad}])), 422)
    for invalid in ([], [base] * 31, [{k: v for k, v in base.items() if k != "staff"}]):
        refused(d.submit(d.proposal(capacity=invalid)), 422)
    refused(d.submit(d.proposal(capacity_review={"missing_count": 0, "shortfall_vnd": 0})), 422)
    # Each estimate is representable. Adding even one more VND beyond the combined limit must fail.
    limit = assumption(a, staff=1, monthly_opportunities=1, win_percent=100, average_vnd=3_000_000_000_000_000)
    extra = assumption(b, staff=1, monthly_opportunities=1, win_percent=50, average_vnd=1)
    refused(d.submit(d.proposal(capacity=[limit, extra])), 409)
    assert accepted(d.board())["revision"] == 0
    accepted(d.submit(d.proposal(capacity=[limit, {**extra, "win_percent": 0}])))
    report = accepted(d.board())["history"][0]["capacity_review"]
    assert report["shortfall_vnd"] == 45_000_000


def test_scoped_assumptions_follow_live_grants_and_withdrawn_evidence(api):
    d = Planning(api)
    grant = accepted(d.assign(d.viewer))["id"]
    value = assumption(d.allocations[0], average_vnd=1_234_567)
    proposal = d.proposal(grant_id=grant, capacity=[value])
    outsider = account(api, "Outside")
    refused(d.submit(proposal, outsider), 404)
    refused(d.submit(proposal, d.author), 404)
    first = accepted(d.submit(proposal, d.viewer))
    assert accepted(d.submit(proposal, d.viewer)) == first
    refused(d.submit({**proposal, "capacity": [{**value, "win_percent": 24}]}, d.viewer), 409)
    refused(d.approve(first, d.viewer), 404)
    accepted(d.approve(first))
    refused(d.board(outsider), 404)
    sibling = scope(api, d.owner, "Cửa hàng khác").removesuffix("/knowledge")
    url = sibling + d.url.removeprefix(d.path.removesuffix("/knowledge"))
    for actor in (d.owner, d.viewer):
        refused(api.get(url, headers=actor["headers"]), 404)
    refused(api.post(url, headers=d.viewer["headers"], json=proposal), 404)

    pending = accepted(d.submit(d.proposal(expected_revision=1, grant_id=grant,
                                           capacity=[{**value, "average_vnd": 8_765_432}]), d.viewer))
    accepted(d.assign(d.author, 1))
    refused(d.board(d.viewer), 404)
    refused(d.submit(proposal, d.viewer), 404)
    refused(d.approve(pending), 409)
    board = accepted(d.board(d.author))
    assert board["current"]["capacity"] == [value] and len(board["history"]) == 1
    assert board["history"][0]["capacity"] == [value] and board["history"][0]["digest"] == first["digest"]
    stale, active = accepted(d.board())["history"]
    assert stale["status"] == "blocked" and not stale.get("capacity") and stale["capacity_review"] is None
    assert active["capacity"] == [value]
    d.withdraw()
    assert accepted(d.board(d.author))["history"] == []
    board = accepted(d.board())
    assert board["current"] is None and len(board["history"]) == 2
    for row in board["history"]:
        assert row["status"] == "blocked" and not row.get("capacity") and row["capacity_review"] is None
