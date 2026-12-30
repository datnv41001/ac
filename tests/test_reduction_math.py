"""Order ranking uses the full monthly ledger, with no attribution to the forecast gap."""
from random import Random

import pytest
from fastapi import HTTPException

from app.revops_forecast import trace_page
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
