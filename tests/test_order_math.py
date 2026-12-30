"""Order totals follow one campaign's signed journal, not the six-month forecast window."""
import pytest
from fastapi import HTTPException

from app.revops_forecast import order_trace
from test_forecast_math import approved
from test_trace_math import MONTH, move, page


def reconcile(book, receipt="refund"):
    statement = dict(approved(), revision=2)
    return order_trace("A", MONTH, statement, book, current_month="2027-03",
                       receipt_id=receipt, snapshot=page(book)["snapshot"])


def movements():
    sale = dict(move("sale", 100, "2026-12-31T16:59:59Z", "sale"),
                occurred_at="2026-12-31T16:59:59Z", month="2026-12")
    refund = move("refund", -100, "2027-01-31T17:00:00Z", "refund")
    fix = dict(move("fix", 30, "2027-03-01T00:00:00Z"), occurred_at="2027-02-28T17:00:00Z", month="2027-03")
    return sale, refund, fix


def test_order_balances_keep_zero_and_skip_months_without_movement():
    sale, refund, fix = movements()
    unrelated = dict(sale, receipt_id="other", rfq_id="elsewhere")
    book = [sale, unrelated, refund, fix]
    before = [row.copy() for row in book]
    order = reconcile(book)
    assert book == before and "private_note" not in str(order)
    assert order["net_vnd"] == 30 and order["late_count"] == 1
    assert [(m["month"], m["net_vnd"], m["running_net_vnd"], m["late_count"]) for m in order["months"]] == [
        ("2026-12", 100, 100, 0), ("2027-01", -100, 0, 1), ("2027-03", 30, 30, 0)]
    assert reconcile(book[:-1])["net_vnd"] == 0


def test_receipt_can_be_beyond_the_first_page():
    sale, refund, _ = movements()
    others = [dict(refund, rfq_id=str(i), receipt_id=str(i)) for i in range(30)]
    order = reconcile([sale, *others, refund])
    assert order["entry_count"] == 2 and order["net_vnd"] == 0
    assert order["months"][-1]["refunds_vnd"] == 100


def test_bad_order_history_cannot_pass_on_an_intact_parent_month():
    sale, refund, fix = movements()
    for book in ([refund], [sale, refund, dict(fix, receipt_id="sale")],
                 [sale, refund, dict(fix, sale_month="2027-01")], [sale, refund, dict(fix, amount_vnd=True)],
                 [sale, refund, dict(fix, kind="refund", amount_vnd=-1)],
                 [sale, refund, dict(fix, recorded_at="2027-03-31T17:00:00Z")],
                 [sale, refund, dict(fix, recorded_at="broken")], [sale, refund, dict(fix, month="2027-04")],
                 [sale, dict(refund, kind="cancellation", amount_vnd=-90)],
                 [sale, dict(refund, kind="cancellation"), fix]):
        with pytest.raises(HTTPException) as err:
            reconcile(book)
        assert err.value.status_code == 409
