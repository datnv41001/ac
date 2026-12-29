"""V2-M01. Protect exact integer VND and distinguish partial coverage from zero."""
from copy import deepcopy
from itertools import permutations

from app.sales_targets import capacity_review


def test_estimate_floors_once_and_retains_one_vnd_under_the_limit():
    area = dict(team="Kinh doanh", region="Tây")
    proposal = {"allocations": [dict(area, amount_vnd=8_909_999_999_999_950)],
                "capacity": [dict(area, staff=1, monthly_opportunities=1, win_percent=33,
                                  average_vnd=8_999_999_999_999_949)]}
    row, = capacity_review(proposal)["territories"]
    assert (row["capacity_vnd"], row["shortfall_vnd"]) == (8_909_999_999_999_949, 1)


def test_pair_keys_and_shortfalls_are_independent_of_account_order():
    # Text concatenation with a separator would collapse these first two different territories.
    areas = [dict(team=team, region=region) for team, region in [
        ("A-B", "C"), ("A", "B-C"), ("A", "C")]]
    inputs = [dict(area, staff=i, monthly_opportunities=1, win_percent=50, average_vnd=101)
              for i, area in enumerate(areas)]
    lines = [dict(area, amount_vnd=100) for area in [*areas, areas[1]]]
    for order in permutations(lines):
        row = dict(allocations=list(order), capacity=inputs)
        before = deepcopy(row)
        report = capacity_review(row)
        assert row == before and report["missing_count"] == 0 and report["shortfall_vnd"] == 149
        assert {(r["team"], r["region"]): r["capacity_vnd"] for r in report["territories"]} == {
            ("A-B", "C"): 0, ("A", "B-C"): 151, ("A", "C"): 303}


def test_unfilled_input_is_never_treated_as_zero_or_carried_from_a_different_area():
    pair = dict(team="A", region="Bắc")
    allocations = [dict(pair, amount_vnd=70), dict(pair, region="Nam", amount_vnd=90)]
    for zero in ["staff", "monthly_opportunities", "win_percent"]:
        inputs = dict(pair, staff=3, monthly_opportunities=2, win_percent=25, average_vnd=100)
        inputs[zero] = 0
        review = capacity_review(dict(allocations=allocations, capacity=[inputs]))
        north, south = review["territories"]
        assert north["shortfall_vnd"] == 70 and north["capacity_vnd"] == 0
        assert south["shortfall_vnd"] is None and south["capacity_vnd"] is None
        assert review["missing_count"] == 1 and review["shortfall_vnd"] is None
