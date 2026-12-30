"""V2-M05. Closed complaint vocabulary and safe interpretation of recorded tickets."""
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.rfq_aftercare import Aftercare, valid_complaint


REPORTED = "2026-06-15T12:00:00+07:00"
REVIEWED = "2026-06-15T05:10:00+00:00"


def test_complaint_commands_are_exact_and_separate_from_ordinary_support():
    base = dict(kind="aftercare", request_id=uuid4().hex, plan_id=uuid4().hex, rfq_id=uuid4().hex,
                expected_revision=7, occurred_at=REPORTED, order_id=uuid4().hex, ticket_id=uuid4().hex)
    report = dict(base, step="complain", category="quality")
    review = dict(base, step="review", complaint_id=uuid4().hex, outcome="explained", occurred_at=REVIEWED)
    for category in ("delivery", "quality", "billing", "service"):
        assert Aftercare.model_validate(dict(report, category=category)).category == category
    for outcome in ("remedied", "explained", "not_upheld"):
        assert Aftercare.model_validate(dict(review, outcome=outcome)).outcome == outcome
    for body, required in ((report, ("category",)), (review, ("complaint_id", "outcome"))):
        for field in ("order_id", "ticket_id", *required):
            with pytest.raises(ValidationError):
                Aftercare.model_validate({k: v for k, v in body.items() if k != field})
        for extra in ({"topic": "delivery"}, {"assignee_id": uuid4().hex}, {"note": "private"},
                      {"reported_at": REPORTED}, {"reviewed_at": REVIEWED}, {"step": "resolve"}):
            with pytest.raises(ValidationError):
                Aftercare.model_validate({**body, **extra})
    for invalid in (dict(report, category="warranty"), dict(report, outcome="explained"),
                    dict(report, complaint_id=uuid4().hex), dict(review, category="service"),
                    dict(review, complaint_id=""), dict(review, outcome="refund")):
        with pytest.raises(ValidationError):
            Aftercare.model_validate(invalid)


def test_valid_complaint_accepts_legacy_and_rejects_inconsistent_receipts():
    ticket = dict(id=uuid4().hex, order_id=uuid4().hex, assignee_id=uuid4().hex, topic="usage",
                  opened_at="2026-06-15T04:00:00+00:00", status="open")
    pending = dict(id=uuid4().hex, category="quality", reported_at=REPORTED, outcome=None, reviewed_at=None)
    reviewed = dict(pending, outcome="explained", reviewed_at=REVIEWED)
    resolved = dict(ticket, status="resolved")
    assert valid_complaint(ticket) and valid_complaint(resolved)
    assert valid_complaint(dict(ticket, complaint=pending))
    assert valid_complaint(dict(resolved, complaint=reviewed))
    assert not valid_complaint(dict(ticket, complaint=reviewed))
    assert not valid_complaint(dict(resolved, complaint=pending))
    assert not valid_complaint(dict(ticket, status="pending", complaint=pending))
    for row, complaint in ((ticket, pending), (resolved, reviewed)):
        for field in complaint:
            assert not valid_complaint(dict(row, complaint={k: v for k, v in complaint.items() if k != field}))
        for invalid in (None, [], "pending", {}, dict(complaint, extra="private"), dict(complaint, id=""),
                        dict(complaint, category="other"), dict(complaint, reported_at="2026-06-15T05:00:00"),
                        dict(complaint, reported_at="invalid"), dict(complaint, reported_at=None)):
            assert not valid_complaint(dict(row, complaint=invalid))
    for invalid in (dict(reviewed, outcome="refund"), dict(reviewed, outcome=None),
                    dict(reviewed, reviewed_at=None), dict(reviewed, reviewed_at="2026-06-15T05:10:00"),
                    dict(reviewed, reviewed_at="2026-06-15T04:59:59+00:00")):
        assert not valid_complaint(dict(resolved, complaint=invalid))


def test_owner_projection_drops_malformed_complaint_and_internal_assignment_fields():
    from app.campaign_role_desk import visible_decision
    from test_rfq_support_projection import inquiry

    row = inquiry("a")
    row["aftercare"] = {"service_allowed": True}
    row["value"].update(complaint_reporter="staff", complaint_review_grant="private")
    row["value"]["support"]["complaint"] = {"id": "incomplete", "note": "private"}
    view = visible_decision("business_owner", row)["value"]
    assert "support" not in view and "complaint_review_grant" not in view and "complaint_reporter" not in view
    assert row["value"]["support"]["complaint"]["id"] == "incomplete"
