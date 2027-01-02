"""A3c arithmetic only. All rates and windows below are synthetic inputs, never product defaults."""
from copy import deepcopy
from datetime import date
from fractions import Fraction

import pytest

from app.quote_tax import line_amount_vnd, tax_breakdown


DAY = "2025-06-15"


def policy(version):
    return dict(version=version, approved=True, proposer="preparer", approver="reviewer",
                basis_ref="LAB-ONLY", valid_from="2025-06-01", valid_until="2025-06-30")


def rule(scope):
    return dict(policy("round-v1"), scope=scope, method="half_up")


def item(product, amount, mode, bps):
    rate = dict(policy("rate-v1"), product_id=product, rate_bps=bps)
    return dict(product_id=product, amount_vnd=amount, tax=mode, rate=rate)


def check_totals(result):
    for key in ("net_vnd", "tax_vnd", "gross_vnd"):
        assert type(result[key]) is int and all(type(row[key]) is int for row in result["lines"])
        assert result[key] == sum(row[key] for row in result["lines"])
    for row in [result, *result["lines"]]:
        assert row["net_vnd"] + row["tax_vnd"] == row["gross_vnd"]


@pytest.mark.parametrize("mode,scope,taxes,net,gross", [
    ("excluded", "line", [80_000, 80_000], 2_000_010, 2_160_010),
    ("excluded", "invoice", [80_001, 80_000], 2_000_010, 2_160_011),
    ("included", "line", [74_074, 74_074], 1_851_862, 2_000_010),
    ("included", "invoice", [74_075, 74_074], 1_851_861, 2_000_010),
])
def test_two_equal_lines_reconcile_to_the_last_dong(mode, scope, taxes, net, gross):
    rows = [item(product, 1_000_005, mode, 800) for product in ("B", "A")]
    result = tax_breakdown(rows, rounding=rule(scope), as_of=DAY)
    check_totals(result)
    assert [(line["product_id"], line["tax_vnd"]) for line in result["lines"]] == list(zip(("B", "A"), taxes))
    assert (result["net_vnd"], result["tax_vnd"], result["gross_vnd"]) == (net, sum(taxes), gross)


def test_invoice_allocates_only_within_a_rate_and_price_mode():
    rows = [item("A", 1, "excluded", 800), item("B", 6, "excluded", 800), item("C", 5, "excluded", 800),
            item("D", 5, "excluded", 900), item("E", 6, "included", 800), item("F", 1, "excluded", 0)]
    result = tax_breakdown(rows, rounding=rule("invoice"), as_of=DAY)
    check_totals(result)
    assert [r["tax_vnd"] for r in result["lines"]] == [0, 1, 0, 0, 0, 0]
    # Each bucket contributes less than half a dong. Combining two of them would add a spurious dong.
    separate = tax_breakdown(rows[1:2] + rows[3:5], rounding=rule("invoice"), as_of=DAY)
    assert separate["tax_vnd"] == 0


@pytest.mark.parametrize("mode", ["excluded", "included"])
def test_one_to_fifty_lines_match_an_exact_rational_sum(mode):
    for n in (1, 50):
        rows = [item(f"P{i}", 1 + i * 37, mode, 825) for i in range(n)]
        result = tax_breakdown(rows, rounding=rule("invoice"), as_of=DAY)
        check_totals(result)
        source = sum(r["amount_vnd"] for r in rows)
        exact = Fraction(source * 825, 10_825 if mode == "included" else 10_000)
        assert result["tax_vnd"] == int(exact + Fraction(1, 2))
        assert result["gross_vnd" if mode == "included" else "net_vnd"] == source
    for invalid in ([], [*rows, item("extra", 1, mode, 825)]):
        with pytest.raises(ValueError):
            tax_breakdown(invalid, rounding=rule("invoice"), as_of=DAY)


def test_decimal_quantity_and_half_dong_boundaries():
    def amount(price, quantity, basis="1"):
        return line_amount_vnd(price, quantity, basis_quantity=basis, rounding=rule("line"), as_of=DAY)

    assert amount(285_333, "12.345") == 3_522_436
    assert [amount(1, n) for n in ("1.499", "1.500", "1.501")] == [1, 2, 2]
    assert amount(3, "1", "2") == 2
    assert tax_breakdown([item("A", 1, "excluded", 5000)], rounding=rule("line"), as_of=DAY)["tax_vnd"] == 1
    for args in ((1, "1.2345"), (1, "0"), (1, "-1"), (1, "1", "0"), (1, 1.5), (True, "1"), (1.0, "1")):
        with pytest.raises(ValueError):
            amount(*args)


@pytest.mark.parametrize("target", ["rate", "rounding"])
def test_only_independently_approved_current_inputs_can_be_pinned(target):
    rows, rounding = [item("A", 100_000, "included", 800)], rule("line")
    policy_record = rows[0]["rate"] if target == "rate" else rounding
    policy_record.update(valid_from="2025-06-10", valid_until="2025-06-20")
    for day in ("2025-06-10", date(2025, 6, 20)):
        check_totals(tax_breakdown(rows, rounding=rounding, as_of=day))
    for day in ("2025-06-09", "2025-06-21"):
        with pytest.raises(ValueError):
            tax_breakdown(rows, rounding=rounding, as_of=day)
    # A caller cannot replace independent approval with a self-asserted role.
    policy_record["role"] = "admin"
    with pytest.raises(ValueError):
        tax_breakdown(rows, rounding=rounding, as_of=DAY)
    del policy_record["role"]
    for key, bad in (("approved", False), ("approved", 1), ("proposer", ""), ("approver", "preparer"),
                     ("basis_ref", ""), ("version", ""), ("valid_from", "2025-06-21")):
        original = policy_record[key]
        policy_record[key] = bad
        with pytest.raises(ValueError):
            tax_breakdown(rows, rounding=rounding, as_of=DAY)
        policy_record[key] = original
    for field in list(policy_record):
        original = policy_record.pop(field)
        with pytest.raises(ValueError):
            tax_breakdown(rows, rounding=rounding, as_of=DAY)
        policy_record[field] = original


def test_absent_or_ambiguous_tax_is_not_a_zero_rate():
    row = item("A", 1_000_005, "excluded", 0)
    assert tax_breakdown([row], rounding=rule("line"), as_of=DAY)["tax_vnd"] == 0
    for invalid in ({"rate": None}, {"tax": "unknown"}, {"rate": row["rate"] | {"product_id": "B"}},
                    {"amount_vnd": True}, {"amount_vnd": 1.0}, {"amount_vnd": 0}):
        with pytest.raises(ValueError):
            tax_breakdown([row | invalid], rounding=rule("line"), as_of=DAY)
    for bps in (True, 800.0, "800", -1, 10_001):
        with pytest.raises(ValueError):
            tax_breakdown([item("A", 1, "excluded", bps)], rounding=rule("line"), as_of=DAY)
    for invalid in (None, rule("unknown"), rule("line") | {"method": "truncate"}):
        with pytest.raises(ValueError):
            tax_breakdown([row], rounding=invalid, as_of=DAY)


def test_order_limit_covers_tax_and_all_lines():
    ceiling = 9_000_000_000_000
    full = item("A", ceiling, "included", 10_000)
    assert tax_breakdown([full], rounding=rule("invoice"), as_of=DAY)["gross_vnd"] == ceiling
    for too_large in ([full | {"tax": "excluded"}], [full, item("B", 1, "excluded", 0)]):
        with pytest.raises(ValueError):
            tax_breakdown(too_large, rounding=rule("invoice"), as_of=DAY)


def test_reprinting_uses_the_pinned_inputs_even_if_the_source_record_changes():
    rows, rounding = [item("A", 1_000_005, "excluded", 800)], rule("invoice")
    originals = deepcopy((rows, rounding))
    issued = tax_breakdown(rows, rounding=rounding, as_of=DAY)
    assert (rows, rounding) == originals
    rows[0]["rate"].update(version="rate-v2", rate_bps=1_000)
    rounding.update(version="round-v2", scope="line")
    assert issued["lines"][0]["rate"] == originals[0][0]["rate"]
    assert issued["rounding"] == originals[1]
    assert tax_breakdown(originals[0], rounding=originals[1], as_of=DAY) == issued
