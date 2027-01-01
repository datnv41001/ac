"""Order ranking uses the full monthly ledger, with no attribution to the forecast gap."""
from random import Random

import pytest
from fastapi import HTTPException

from app.revops_forecast import _rank_adjustments, history_months, order_trend, trace_page
from test_forecast_math import approved
from test_trace_math import MONTH, move


def rank(book, offset=0, snapshot=None):
    return trace_page("A", MONTH, dict(approved(), revision=2), book,
                      offset=offset, limit=1, snapshot=snapshot, reductions=True)


def line(key, order, value, late=False):
    recorded = "2027-01-31T17:00:00Z" if late else "2027-01-31T16:59:59Z"
    return dict(move(key, value, recorded), rfq_id=order)


def test_all_leaders_count_even_beyond_the_display_limit():
    rows = [line(key, key, -9_000_000_000_000) for key in ("a", "A", "X", "Z", "z")]
    rows.append(line("small", "x", -8_999_999_999_999))
    page = rank(rows)
    result = page["reductions"]
    assert result["order_count"] == 6 and result["net_vnd"] == -53_999_999_999_999
    assert result["largest_count"] == 5
    assert [row["rfq_id"] for row in result["orders"]] == ["A", "X", "Z"]
    assert rank(rows, 5, page["snapshot"])["reductions"] == rank(rows[::-1])["reductions"] == result


def test_random_signed_orders_match_independent_full_month_totals():
    rng = Random(183)
    for n in (1, 2, 4, 37, 500):
        rows = [line(str(i), str(rng.randrange(n)), rng.choice((-7, -2, 1, 5)), bool(i % 2))
                for i in range(n * 4)]
        before = [r.copy() for r in rows]
        data = rank(rows)["reductions"]
        assert rows == before
        expected = []
        for key in {r["rfq_id"] for r in rows}:
            moves = [r for r in rows if r["rfq_id"] == key]
            total = sum(r["amount_vnd"] for r in moves)
            if total < 0:
                expected.append(dict(rfq_id=key, sale_month="2026-12", receipt_id=moves[0]["receipt_id"],
                                     entry_count=len(moves), net_vnd=total,
                                     late_count=sum(int(r["receipt_id"]) % 2 for r in moves)))
        expected.sort(key=lambda r: (r["net_vnd"], r["rfq_id"]))
        assert data["orders"] == expected[:3]
        assert data["net_vnd"] == sum(r["net_vnd"] for r in expected)
        assert data["order_count"] == len(expected)
        assert data["largest_count"] == sum(r["net_vnd"] == expected[0]["net_vnd"] for r in expected)


def test_ranking_refuses_ambiguous_or_impossible_sale_month():
    first = line("1", "same", 20)
    sale = dict(first, kind="sale", sale_month=MONTH)
    refund = dict(line("2", "same", -21), kind="refund", sale_month=MONTH)
    cancel = dict(refund, kind="cancellation", amount_vnd=-20)
    extra = dict(sale, kind="correction", amount_vnd=3, receipt_id="3")
    for book in ([sale, cancel, extra], [sale, dict(cancel, amount_vnd=-10)],
                 [sale, refund], [first, dict(refund, sale_month="2026-11")], [refund],
                 [sale, dict(sale, receipt_id="2")]):
        with pytest.raises(HTTPException) as err:
            rank(book)
        assert err.value.status_code == 409
        with pytest.raises(HTTPException) as err:
            trace_page("A", MONTH, dict(approved(), revision=2), book, offset=0, limit=1, snapshot=None, adjustments=True)
        assert err.value.status_code == 409


def test_adjustments_keep_both_directions_when_they_cancel_out():
    # One row per page. Neither a later posting nor another month should hide either sign.
    rows = [line(str(i), "prior", sign * i, sign < 0) for i in range(1, 101) for sign in (1, -1)]
    for i, row in enumerate(rows):
        row["receipt_id"] = str(i)
    rows.append(dict(line("other", "prior", -1), month="2026-12"))
    result = trace_page("A", MONTH, dict(approved(), revision=2), rows,
                        offset=0, limit=1, snapshot=None, adjustments=True)
    assert result["net_vnd"] == 0 and result["next_offset"] == 1 and result["late_count"] == 100
    assert "reductions" not in result
    assert result["entry_count"] == 200
    assert set(result["adjustments"]) == {"sale", "refund", "cancellation", "correction_up", "correction_down"}
    for key, part in result["adjustments"].items():
        sign = {"correction_up": 1, "correction_down": -1}.get(key, 0)
        assert part == dict(entry_count=100 if sign else 0, net_vnd=sign * 5050)


def test_compare_across_new_year_keeps_zero_and_ignores_unrelated_months():
    issued = "2026-11-30T16:59:59Z"
    previous = dict(approved(), month="2026-12", revision=3, proposed_at=issued, approved_at=issued)
    opening = dict(approved(), revision=2)
    old = dict(line("old", "A", -10), month="2026-12", sale_month="2026-11", occurred_at="2026-12-31T16:59:59Z")
    book = [old, dict(line("now", "B", -10), kind="refund", occurred_at="2026-12-31T17:00:00Z")]

    def compare(snapshot=None):
        return trace_page("A", MONTH, opening, book, offset=0, limit=1, snapshot=snapshot, compare=True, previous=previous)

    first = compare()
    assert not {"adjustments", "reductions"} & first.keys()
    for status in ("pending", "rejected"):
        unavailable = trace_page("A", MONTH, opening, book, offset=0, limit=1, snapshot=None,
                                 compare=True, previous=dict(previous, status=status))
        assert unavailable["comparison"] is None
    summary = first["comparison"]
    assert summary["month"] == "2026-12" and summary["delta_vnd"] == 0
    assert summary["changes"] == dict(refund=-10, cancellation=0, correction_down=10, correction_up=0)
    assert summary["net_delta_vnd"] == summary["sales_delta_vnd"] == 0
    assert summary["order_metrics"] == dict(previous_count=0, count=0, count_delta=0,
                                             previous_average_vnd=None, average_vnd=None, average_delta_vnd=None,
                                             volume_effect_vnd=None, average_effect_vnd=None)
    # Sales alone, then a refund on page two that exactly offsets the sales increase.
    original_book = book[:]
    book[:] = [dict(old, kind="sale", sale_month="2026-12", amount_vnd=100),
               dict(book[1], kind="sale", sale_month=MONTH, amount_vnd=130)]
    result = compare()["comparison"]
    assert result["sales_delta_vnd"] == result["net_delta_vnd"] == 30 and result["delta_vnd"] == 0
    book.append(dict(line("refund", "B", -30), kind="refund", sale_month=MONTH))
    result = compare()["comparison"]
    assert result["sales_delta_vnd"] == 30 and result["delta_vnd"] == -30 and result["net_delta_vnd"] == 0
    assert result["order_metrics"] == dict(previous_count=1, count=1, count_delta=0,
                                            previous_average_vnd=100, average_vnd=130, average_delta_vnd=30,
                                            volume_effect_vnd=0, average_effect_vnd=30)
    book[:] = original_book
    book.append(dict(old, month="2026-11", receipt_id="outside"))
    assert compare(first["snapshot"]) == first
    # Both months would validate in isolation. Refuse a reused receipt or a later movement after cancellation.
    book[1]["receipt_id"] = old["receipt_id"]
    with pytest.raises(HTTPException) as duplicate:
        compare()
    assert duplicate.value.status_code == 409
    book[1]["receipt_id"] = "now"
    old["kind"] = "cancellation"
    original = book[1]
    book[1] = dict(original, rfq_id="A", sale_month=old["sale_month"])
    with pytest.raises(HTTPException) as cancelled:
        compare()
    assert cancelled.value.status_code == 409
    old["kind"] = "correction"
    book[1] = original
    old["receipt_id"] = "different"
    with pytest.raises(HTTPException) as exc:
        compare(first["snapshot"])
    assert exc.value.status_code == 409


def test_six_month_order_trend_weights_closed_sales_and_preserves_gaps():
    rows = [dict(month=m) for m in history_months(MONTH)]

    def sale(key, month, amount):
        return dict(line(key, key, amount), month=month, sale_month=month, kind="sale",
                    occurred_at=month + "-01T00:00:00Z")

    old = sale("old", "2026-07", 900)
    first = sale("first", "2026-08", 100)
    books = [old, first, *(sale(str(i), "2026-12", 200) for i in range(3)), sale("open", MONTH, 10_000)]
    result = order_trend(rows, books, MONTH)
    assert [p["month"] for p in result["months"]] == history_months(MONTH)
    assert [p["count"] for p in result["months"]] == [1, 3, None, None, None, 1]
    assert [p["average_vnd"] for p in result["months"]] == [10_000, 200, None, None, None, 100]
    assert result["covered_months"] == 2 and result["count"] == 4 and result["average_vnd"] == 175
    assert order_trend(rows, books, "2027-02")["average_vnd"] == 2140
    assert order_trend(rows, books[-1:], MONTH)["count"] is None
    refund = dict(line("refund", "old", -1), sale_month=old["month"], kind="refund")
    zero = order_trend(rows, [old, refund], "2027-02")
    assert zero["count"] == 0 and zero["average_vnd"] is None and zero["covered_months"] == 1
    for invalid in [first, dict(books[-1], rfq_id="first", receipt_id="again"),
                    dict(refund, sale_month="2026-10")]:
        with pytest.raises(HTTPException) as conflict:
            order_trend(rows, books + [invalid], MONTH)
        assert conflict.value.status_code == 409


def test_rank_peak_adjustments_by_order_with_offsets_ties_and_residual():
    peak = dict(previous_month="2026-07", recent_month=MONTH, previous_vnd=-10, recent_vnd=-6, delta_vnd=4)

    def entry(order, amount, month=MONTH, kind="correction"):
        return dict(rfq_id=order, amount_vnd=amount, kind=kind, month=month)

    book = [entry("unchanged", -10, "2026-07", "refund"), entry("unchanged", -10, kind="correction"),
            entry("a2", -20), entry("a1", 27), entry("a1", -7), entry("b0", 13), entry("b1", -9),
            entry("ignored", 700, kind="sale"), entry("ignored", -710, "2026-12")]
    result = _rank_adjustments(peak, book)
    assert result == _rank_adjustments(peak, reversed(book))
    assert [(r["rfq_id"], r["delta_vnd"]) for r in result["orders"]] == [("a1", 20), ("a2", -20), ("b0", 13)]
    assert result["orders"][0]["changes"] == dict(refund=0, cancellation=0, correction_up=27, correction_down=-7)
    assert result["order_count"] == 4 and result["other_delta_vnd"] == -9
    # The flat order moves categories. Its two movements belong in the residual journals.
    assert result["other_by_month_vnd"] == {
        "2026-07": dict(refund=-10, cancellation=0, correction_up=0, correction_down=0),
        MONTH: dict(refund=0, cancellation=0, correction_up=0, correction_down=-19)}
    assert result["increase_vnd"] == 33 and result["decrease_vnd"] == -29
    with pytest.raises(HTTPException) as failure:
        _rank_adjustments(dict(peak, delta_vnd=5), book)
    assert failure.value.status_code == 409


def test_consecutive_six_month_windows_use_closed_months_and_exact_averages():
    def row(key, month, value, order=None):
        return dict(line(key, order or key, value), month=month, kind="refund" if order else "sale",
                    sale_month="2026-02" if order else month,
                    occurred_at=month + "-01T00:00:00Z", recorded_at="2027-02-28T00:00:00Z")

    def compare(book, end=MONTH, current="2027-02"):
        months = [dict(month=m) for m in history_months(end)]
        return order_trend(months, book, current, compare_periods=True)["comparison"]

    prior = [row("a" + str(i), "2026-02", value) for i, value in enumerate((100, 100, 101))]
    recent = [row("b" + str(i), "2026-08", value) for i, value in enumerate((99, 100, 100, 100, 100))]
    refunds = [row(m, m, -1, "a0") for m in sorted(history_months("2026-07")[:5] + history_months(MONTH)[:5])]
    closed = prior + recent + refunds
    result = compare(closed)
    assert result["previous"]["count"] == 3 and result["recent"]["count"] == 5
    assert result["previous"]["average_vnd"] == result["recent"]["average_vnd"] == 100
    assert result["count_delta"] == 2 and result["average_delta_vnd"] == -1
    impact = result["impact"]
    assert impact["volume_effect_vnd"] == 201 and impact["average_effect_vnd"] == -3
    assert impact["sales_delta_vnd"] == impact["net_delta_vnd"] == 198 and impact["adjustments_delta_vnd"] == 0
    groups = impact["adjustments"]
    assert groups["refund"]["recent_vnd"] == groups["refund"]["previous_vnd"] == -5
    assert all(group["delta_vnd"] == 0 for group in groups.values())
    up = dict(row("up", MONTH, 7, "a0"), kind="correction")
    down = dict(up, receipt_id="down", amount_vnd=-7)
    balanced = compare(closed + [up, down])["impact"]
    assert balanced["adjustments_delta_vnd"] == 0
    assert balanced["adjustments"]["correction_up"]["delta_vnd"] == 7
    assert balanced["adjustments"]["correction_down"]["delta_vnd"] == -7
    assert balanced["net_by_month_vnd"] == impact["net_by_month_vnd"]
    assert balanced["peak_adjustment"] is impact["peak_adjustment"] is None
    # Opposite changes can sum to zero. Keep the latest of two equal magnitudes across New Year.
    earlier = dict(up, month="2026-12", occurred_at="2026-12-01T00:00:00Z")
    tied = compare(closed[:-1] + [earlier, closed[-1], down])["impact"]
    assert tied["adjustments_delta_vnd"] == 0
    assert tied["peak_adjustment"] == dict(previous_month="2026-07", recent_month="2027-01",
                                           previous_vnd=-1, recent_vnd=-8, delta_vnd=-7, tie_count=2)
    huge = compare(closed + [dict(down, amount_vnd=-(2**53))])["impact"]["peak_adjustment"]
    assert huge["delta_vnd"] == str(-(2**53)) and huge["recent_vnd"] == str(-(2**53) - 1)
    # Equal sales can hide opposing effects. A negative half tie rounds away from zero.
    half = [prior[0], prior[2], dict(recent[0], amount_vnd=201)]
    flat = compare(half + refunds)["impact"]
    assert flat["sales_delta_vnd"] == 0 and flat["volume_effect_vnd"] == -101 and flat["average_effect_vnd"] == 101
    many = [row(f"x{i}", "2026-08", 1) for i in range(1002)]
    large = compare([dict(prior[0], amount_vnd=9_000_000_000_000)] + many + refunds)["impact"]
    assert large["volume_effect_vnd"] == "9009000000000000"
    assert large["average_effect_vnd"] == "-9017999999998998"
    assert [p["month"] for p in result["previous"]["months"]] == history_months("2026-07")
    assert [p["month"] for p in result["recent"]["months"]] == history_months(MONTH)
    assert compare([row("old", "2026-01", 500)] + closed + [row("open", "2027-02", 900)], "2027-02") == result
    gap = compare(closed[:-1])
    assert gap["impact"] is None
    assert gap["recent"]["covered_months"] == 5 and gap["count_delta"] is gap["average_delta_vnd"] is None
    zero = compare(prior + refunds[:5] + [row("only", "2026-08", -5, "a0")] + refunds[5:])
    assert zero["recent"]["count"] == 0 and zero["count_delta"] == -3
    assert zero["recent"]["average_vnd"] is zero["average_delta_vnd"] is None
    assert zero["impact"]["sales_delta_vnd"] == -301 and zero["impact"]["net_delta_vnd"] == -306
    assert zero["impact"]["volume_effect_vnd"] is zero["impact"]["average_effect_vnd"] is None
    assert zero["impact"]["adjustments"]["refund"]["delta_vnd"] == -5
    assert zero["impact"]["peak_adjustment"] == dict(previous_month="2026-02", recent_month="2026-08",
                                                     previous_vnd=0, recent_vnd=-5, delta_vnd=-5, tie_count=1)
    # Adjustments posted in the provisional month never enter either complete window.
    assert compare(closed + [row("new", "2027-02", -2, "a0")], "2027-02") == result
    assert compare([], "2000-11") is None and compare([], "2000-12")["previous"]["covered_months"] == 0
    assert compare([], "2000-12", "2000-12") is None
    for extra in (dict(recent[0], receipt_id="a0", rfq_id="another"), dict(recent[0], receipt_id="x", rfq_id="a0")):
        with pytest.raises(HTTPException) as conflict:
            compare(closed + [extra])
        assert conflict.value.status_code == 409


def test_order_metrics_use_initial_sales_and_unrounded_means_across_pages():
    issued = "2026-11-30T16:59:59Z"
    previous = dict(approved(), month="2026-12", revision=3, proposed_at=issued, approved_at=issued)
    prior = [dict(line(f"p{i}", f"p{i}", value), kind="sale", month="2026-12", sale_month="2026-12",
                  occurred_at="2026-12-31T16:59:59Z") for i, value in enumerate((100, 100, 101))]
    current = [dict(line(f"n{i}", f"n{i}", value), kind="sale", sale_month=MONTH)
               for i, value in enumerate((99, 100, 100, 100, 100))]

    def compare(rows):
        return trace_page("A", MONTH, dict(approved(), revision=2), rows, offset=0, limit=1, snapshot=None,
                          compare=True, previous=previous)["comparison"]

    cancel = dict(line("cancel", "n0", -99), kind="cancellation", sale_month=MONTH)
    result = compare(prior + current + [cancel])
    assert result["sales_delta_vnd"] == 198 and result["net_delta_vnd"] == 99
    # Rounded means are equal, but the exact delta is -8/15. Cancellation is a separate movement.
    assert result["order_metrics"] == dict(previous_count=3, count=5, count_delta=2, previous_average_vnd=100,
                                            average_vnd=100, average_delta_vnd=-1, volume_effect_vnd=201,
                                            average_effect_vnd=-3)
    empty = dict(prior[0], kind="refund", sale_month="2026-11", amount_vnd=-10)
    assert compare([empty] + current[:2])["order_metrics"] == dict(
        previous_count=0, count=2, count_delta=2, previous_average_vnd=None, average_vnd=100,
        average_delta_vnd=None, volume_effect_vnd=None, average_effect_vnd=None)
    # A negative half tie rounds away from zero. Effects always reconcile to the last đồng.
    assert compare(prior[1:] + current[1:2])["order_metrics"] == dict(
        previous_count=2, count=1, count_delta=-1, previous_average_vnd=101, average_vnd=100,
        average_delta_vnd=-1, volume_effect_vnd=-101, average_effect_vnd=0)
    # Both actual totals fit in JSON safe integers, but the two offsetting effects can be much larger.
    large = [dict(prior[0], amount_vnd=9_000_000_000_000)]
    small = [dict(current[0], amount_vnd=1, receipt_id=str(i), rfq_id=str(i)) for i in range(1002)]
    effects = compare(large + small)["order_metrics"]
    assert effects["volume_effect_vnd"] == "9009000000000000"
    assert effects["average_effect_vnd"] == "-9017999999998998"
    with pytest.raises(HTTPException) as duplicate:
        compare(prior + [dict(current[0], rfq_id="p0")])
    assert duplicate.value.status_code == 409
