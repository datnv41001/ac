"""The six visible months never expose hidden receipt fields or fabricate approval."""
import pytest
from fastapi import HTTPException

from app.revops_forecast import history_months, history_row
from test_forecast_math import approved


def test_window_is_newest_first_and_stops_at_the_first_supported_month():
    assert history_months("2000-01") == ["2000-01"]
    assert history_months("2028-02") == ["2028-02", "2028-01", "2027-12", "2027-11", "2027-10", "2027-09"]
    assert history_months("2099-12")[-1] == "2099-07"


def test_decision_keeps_actual_zero_and_does_not_leak_actor_or_receipt():
    row = dict(approved(), revision=2)
    item = history_row("2027-01", row, 0)
    assert item["variance_vnd"] == -100 and item["net_vnd"] == 0
    assert not {"proposal_id", "proposer", "reviewer"} & item.keys()
    assert history_row("2027-01", row, None)["variance_vnd"] is None
    for status, label in (("rejected", "rejected"), ("pending", "expired")):
        proposal = dict(row, status=status, approved_at=None)
        result = history_row("2027-01", proposal, -1)
        assert proposal["status"] == status
        assert result["status"] == label and result["amount_vnd"] == 100
        assert result["variance_vnd"] is None and result["approved_at"] is None


def test_invalid_receipt_cannot_masquerade_as_a_missing_forecast():
    row = dict(approved(), revision=2)
    for patch in (dict(month="2027-02"), dict(amount_vnd=True), dict(revision=0),
                  dict(approved_at="2027-01-01T00:00:00+07:00"), dict(reviewer=row["proposer"]),
                  dict(status="rejected", reviewer=None), dict(proposed_at="invalid"), dict(status="hidden")):
        with pytest.raises(HTTPException) as caught:
            history_row("2027-01", dict(row, **patch), 100)
        assert caught.value.status_code == 409