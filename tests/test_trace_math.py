"""Trace balances are tied to journal order, approved amount and the exact month."""
import pytest
from fastapi import HTTPException

from app import revops_forecast
from test_forecast_math import approved

MONTH = "2027-01"


def move(key, amount, recorded, kind="correction"):
    return dict(receipt_id=key, rfq_id="order", kind=kind, amount_vnd=amount, sale_month="2026-12",
                occurred_at="2027-01-31T16:00:00Z", recorded_at=recorded, month=MONTH, private_note="not projected")


def page(book, *, campaign="A", offset=0, snapshot=None, amount=100):
    statement = dict(approved(), revision=2, amount_vnd=amount)
    return revops_forecast.trace_page(campaign, MONTH, statement, book, limit=1, offset=offset, snapshot=snapshot)


def test_trace_keeps_a_running_balance_across_vietnam_midnight():
    rows = [move("a", -60, "2027-01-31T16:59:59.999999Z", "refund"), move("b", 160, "2027-01-31T17:00:00Z")]
    before = [dict(row) for row in rows]
    first = page(rows)
    assert first["late_count"] == 1 and first["variance_vnd"] == 0
    assert first["entries"][0]["running_variance_vnd"] == -160
    assert first["entries"][0]["late"] is False and "private_note" not in first["entries"][0]
    second = page(rows, offset=1, snapshot=first["snapshot"])
    assert second["entries"][0]["late"] is True and second["entries"][0]["running_variance_vnd"] == 0
    assert second["next_offset"] is None and rows == before


def test_trace_version_tracks_scope_posting_order_and_the_opening_forecast():
    rows = [move("a", 12, "2027-01-31T16:00:00Z"), move("b", -12, "2027-01-31T16:00:00Z")]
    tag = page(rows)["snapshot"]
    assert tag == page([*rows, dict(rows[0], month="2026-12", receipt_id="c")])["snapshot"]
    for data, opts in ((rows, {"campaign": "B"}), (rows, {"amount": 0}), (rows[::-1], {}),
                       ([rows[0], dict(rows[1], receipt_id="c")], {})):
        with pytest.raises(HTTPException) as exc:
            page(data, snapshot=tag, offset=1, **opts)
        assert exc.value.status_code == 409


def test_trace_refuses_ambiguous_receipts_or_a_corrupt_approval():
    row = move("a", -7, "2027-01-31T16:00:00Z")
    valid = dict(approved(), revision=2)
    for book, statement in (([row, row], valid), ([row], dict(valid, reviewer=valid["proposer"])),
                            ([dict(row, amount_vnd=True)], valid), ([dict(row, recorded_at="bad")], valid),
                            ([dict(row, rfq_id="")], valid), ([dict(row, sale_month="2027-02")], valid),
                            ([dict(row, recorded_at="2027-01-31T15:59:59Z")], valid)):
        with pytest.raises(HTTPException) as exc:
            revops_forecast.trace_page("A", MONTH, statement, book, limit=1, offset=0, snapshot=None)
        assert exc.value.status_code == 409
