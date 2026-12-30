"""V2-M06. The approved opening forecast is frozen before midnight in Viet Nam."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.revops_forecast import next_period, opening


VN = timezone(timedelta(hours=7))
LAST = "2026-12-31T16:59:59.999999+00:00"
FIRST = "2026-12-31T17:00:00Z"
MISSING = dict(status="missing", amount_vnd=None, basis=None, approved_at=None, variance_vnd=None)


def approved():
    return dict(status="approved", month="2027-01", amount_vnd=100, basis="pipeline", proposed_at=LAST, approved_at=LAST,
                proposer=uuid4().hex, reviewer=uuid4().hex, proposal_id=uuid4().hex)


def test_next_period_tracks_vietnam_midnight_across_new_year_and_leap_day():
    for raw, month, expected in (
        (LAST, "2027-01", datetime(2027, 1, 1, tzinfo=VN)),
        (FIRST, "2027-02", datetime(2027, 2, 1, tzinfo=VN)),
        ("2028-03-01T00:59:59+08:00", "2028-03", datetime(2028, 3, 1, tzinfo=VN)),
        ("2028-02-29T16:00:00-01:00", "2028-04", datetime(2028, 4, 1, tzinfo=VN)),
    ):
        target, cutoff = next_period(datetime.fromisoformat(raw))
        assert target == month and cutoff == expected
        assert cutoff.utcoffset() == timedelta(hours=7)


@pytest.mark.parametrize(("basis", "amount", "actual", "variance"), [
    ("pipeline", 0, None, None),
    ("trend", 0, 0, 0),
    ("contracts", 100, -20, -120),
    ("pipeline", 20, 45, 25),
    ("trend", 9_000_000_000_000, 0, -9_000_000_000_000),
])
def test_approved_opening_keeps_zero_and_uses_signed_net_without_exposing_reviewers(basis, amount, actual, variance):
    statement = dict(approved(), basis=basis, amount_vnd=amount)
    assert opening(statement, actual) == dict(status="approved", amount_vnd=amount, basis=basis,
                                              approved_at=LAST, variance_vnd=variance)


def test_missing_or_invalid_approval_never_becomes_an_opening_forecast():
    row = approved()
    assert opening(None, 200) == MISSING
    for proposed in (None, "2026-11-25T15:00:00Z", "2026-12-31T16:59:59", FIRST):
        assert opening(dict(row, proposed_at=proposed), 200) == MISSING
    assert opening(dict(row, reviewer=row["proposer"]), 200) == MISSING
    for key, values in {
        "status": ("pending", "rejected", "missing"),
        "approved_at": (FIRST, "2027-01-01T00:00:00+07:00", "2027-01-02T02:00:00+07:00",
                        "2026-12-31T16:59:59", "2026-11-31T12:00:00Z", "invalid", None),
        "amount_vnd": (-1, 9_000_000_000_001, True, False, 100.0, "100", None),
        "basis": ("other", "PIPELINE", None),
    }.items():
        for value in values:
            assert opening({**row, key: value}, 200) == MISSING, (key, value)
