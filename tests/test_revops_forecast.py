"""Independent opening forecast decisions and actuals from the campaign ledger, SQLite and PostgreSQL."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from agency_fixtures import create
from app.knowledge_store import Store
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_campaign_role_desk import rfq_handoff
from test_claim_desk import reader
from test_owner_overview import Walk
from test_revops import LOCAL, advance_month, match_period, report
from test_sales_journey_reliability import grant


MISSING = dict(status="missing", amount_vnd=None, basis=None, approved_at=None, variance_vnd=None)


def preview(api, root, actor):
    response = api.get(root + "/revops/forecast", headers=actor["headers"])
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    assert set(data) == {"month", "cutoff_at", "revision", "status", "proposal_id", "amount_vnd", "basis",
                         "proposed_at", "approved_at", "can_propose", "can_review"}
    return data


def propose(view, amount, basis="pipeline"):
    return dict(key=str(uuid4()), month=view["month"], expected_revision=view["revision"],
                step="propose", amount_vnd=amount, basis=basis)


def review(view, step="approve"):
    return dict(key=str(uuid4()), month=view["month"], expected_revision=view["revision"],
                step=step, proposal_id=view["proposal_id"])


def post(api, root, actor, body):
    return api.post(root + "/revops/forecast", headers=actor["headers"], json=body)


def save(api, root, actor, body, status):
    event = accepted(post(api, root, actor, body))
    assert accepted(post(api, root, actor, body)) == event
    assert set(event) == {"id", "month", "revision", "step", "proposal_id", "status"}
    assert event["id"] and event["proposal_id"] and event["month"] == body["month"]
    assert event["step"] == body["step"] and event["status"] == status
    assert event["revision"] == body["expected_revision"] + 1
    if body["step"] != "propose":
        assert event["proposal_id"] == body["proposal_id"]
    return event


def test_forecast_revision_scope_and_independent_approval(api, agency, monkeypatch):
    owner, desk, _, operator, sales, stranger, _ = rfq_handoff(api, agency)
    root = desk.removesuffix("/business-desk")
    campaigns = root.rsplit("/", 1)[0]
    brand = next(c["brand_id"] for c in accepted(api.get(campaigns, headers=owner["headers"]))
                 if c["id"] == root.rsplit("/", 1)[1])
    sibling = create(api, campaigns, owner, dict(brand_id=brand, name="Separate forecast",
                     brief="Synthetic forecast isolation", objective="Check campaign scope"))
    other = campaigns + "/" + sibling["id"]
    admin, editor, business = (reader(api, owner, role) for role in ("admin", "editor", "viewer"))
    grant(api, desk, owner, business, "business_owner")
    empty = preview(api, root, owner)
    assert empty["status"] == "empty" and empty["revision"] == 0 and empty["can_propose"] and not empty["can_review"]
    assert all(empty[k] is None for k in ("proposal_id", "amount_vnd", "basis", "proposed_at", "approved_at"))
    body = propose(empty, 9_000_000_000_000)
    for invalid in ({"amount_vnd": True}, {"amount_vnd": -1}, {"amount_vnd": "0"}, {"amount_vnd": 0.5},
                    {"amount_vnd": 9_000_000_000_001}, {"basis": "private notes"}, {"month": "2027-13"},
                    {"step": "approve"}, {"proposal_id": str(uuid4())}, {"approved_at": empty["cutoff_at"]}):
        assert post(api, root, owner, {**body, **invalid}).status_code == 422
    initial = save(api, root, owner, body, "pending")
    assert post(api, root, owner, {**body, "basis": "trend"}).status_code == 409
    assert post(api, root, admin, body).status_code == 409  # same key, different actor
    assert post(api, other, owner, body).status_code == 409  # same brand, different campaign
    mine, theirs = preview(api, root, owner), preview(api, root, admin)
    assert mine["proposal_id"] == initial["proposal_id"] and mine["proposed_at"] and mine["approved_at"] is None
    assert mine["status"] == "pending" and not mine["can_review"] and not mine["can_propose"]
    assert theirs == dict(mine, can_review=True)
    reject = review(theirs, "reject")
    assert api.get(root + "/revops/forecast").status_code == 401
    for actor in (operator, sales, stranger, editor, business):
        denied = (404,) if actor is editor else (403, 404)
        assert api.get(root + "/revops/forecast", headers=actor["headers"]).status_code in denied
        for command in (reject, body):
            assert post(api, root, actor, command).status_code in denied
    assert post(api, root, owner, reject).status_code == 409
    assert post(api, root, admin, propose(theirs, 5)).status_code == 409
    save(api, root, admin, reject, "rejected")
    rejected = preview(api, root, admin)
    assert rejected["status"] == "rejected" and rejected["can_propose"] and not rejected["can_review"]
    assert rejected["approved_at"] is None and rejected["revision"] == 2
    replacement = save(api, root, admin, propose(rejected, 567_891, "contracts"), "pending")
    assert replacement["proposal_id"] != initial["proposal_id"]
    latest = preview(api, root, owner)
    approve = review(latest)
    assert post(api, root, admin, approve).status_code == 409
    for patch, code in (({"expected_revision": 1}, 409), ({"proposal_id": initial["proposal_id"]}, 409),
                        ({"proposal_id": str(uuid4())}, 409), ({"amount_vnd": 1}, 422)):
        assert post(api, root, owner, {**approve, **patch}).status_code == code
    save(api, root, owner, approve, "approved")
    final = preview(api, root, admin)
    assert final["status"] == "approved" and final["revision"] == 4 and final["approved_at"]
    assert not final["can_review"] and not final["can_propose"]
    assert post(api, root, admin, propose(final, 0)).status_code == 409
    assert post(api, root, owner, review(final, "reject")).status_code == 409
    assert accepted(post(api, root, owner, body)) == initial
    assert preview(api, root, owner) == final and preview(api, other, owner) == empty
    advance_month(monkeypatch, datetime.fromisoformat(final["approved_at"]))
    assert report(api, other, owner)["opening_forecast"] == MISSING
    assert report(api, root, admin)["opening_forecast"]["amount_vnd"] == 567_891
    for actor, role in ((operator, "marketing_operator"), (business, "business_owner")):
        team = accepted(api.get(f"{desk}/{role}/revops", headers=actor["headers"]))
        assert all(item not in str(team) for item in ("forecast", "567891", "contracts", final["proposal_id"]))


def test_forecast_closes_at_vietnam_midnight_even_for_pending_reviews(api, agency, monkeypatch):
    owner, base, ((_, scope), _) = agency
    root, other = (base + "/campaigns/" + cid for cid in sorted(scope["campaigns"]))
    admin = reader(api, owner, "admin")
    opening = datetime(2030, 1, 1, tzinfo=LOCAL)
    before = opening - timedelta(microseconds=1)
    monkeypatch.setattr(Store, "now", lambda self: before.astimezone(timezone.utc))
    empty = preview(api, root, owner)
    assert empty["month"] == "2030-01" and datetime.fromisoformat(empty["cutoff_at"]) == opening
    for month in ("2029-12", "2030-02"):
        assert post(api, root, owner, dict(propose(empty, 0), month=month)).status_code == 409
    body = propose(empty, 0, "trend")
    receipt = save(api, root, owner, body, "pending")
    decision = review(preview(api, root, admin))
    approval = save(api, root, admin, decision, "approved")
    other_body = propose(preview(api, other, owner), 350_000)
    save(api, other, owner, other_body, "pending")
    late = review(preview(api, other, admin))
    assert report(api, root, owner)["opening_forecast"] == MISSING
    monkeypatch.setattr(Store, "now", lambda self: opening.astimezone(timezone.utc))
    assert post(api, other, admin, late).status_code == 409
    assert post(api, root, owner, propose(empty, 0)).status_code == 409
    assert accepted(post(api, root, owner, body)) == receipt
    assert accepted(post(api, root, admin, decision)) == approval
    following = preview(api, root, owner)
    assert following["month"] == "2030-02" and following["revision"] == 0 and following["status"] == "empty"
    assert post(api, root, owner, dict(body, month=following["month"])).status_code == 409
    assert report(api, other, owner)["opening_forecast"] == MISSING
    zero = report(api, root, owner)["opening_forecast"]
    assert datetime.fromisoformat(zero["approved_at"]) == before
    assert zero == dict(MISSING, status="approved", amount_vnd=0, basis="trend", approved_at=zero["approved_at"])


def test_forecast_variance_uses_refund_month_and_keeps_naive_benchmark(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    root, owner = walk.root, walk.owner
    at = report(api, root, owner)["as_of"]
    walk.request("order", at)
    walk.serve("order", at, 550_000)
    pending = propose(preview(api, root, owner), 200_000, "contracts")
    save(api, root, owner, pending, "pending")
    save(api, root, walk.approver, review(preview(api, root, walk.approver)), "approved")
    approved = preview(api, root, owner)
    original = report(api, root, owner)
    assert original["opening_forecast"] == MISSING and original["figures"]["net_vnd"] == 550_000
    next_day = advance_month(monkeypatch, datetime.fromisoformat(at))
    start = report(api, root, owner)
    assert start["month"] == approved["month"] and start["figures"]["net_vnd"] is None
    assert start["opening_forecast"] == dict(status="approved", basis="contracts", amount_vnd=200_000,
                                             approved_at=approved["approved_at"], variance_vnd=None)
    assert start["forecast"]["forecast_vnd"] == 550_000
    walk.send("sales", owner, rfq_id="order", step="refund", expected_revision=6, amount_vnd=50_000,
              reason="Hoàn một phần.", occurred_at=next_day.isoformat())
    active = report(api, root, owner)
    assert active["figures"]["net_vnd"] == -50_000 and active["forecast"]["variance_vnd"] == -600_000
    assert active["opening_forecast"] == dict(start["opening_forecast"], variance_vnd=-250_000)
    match_period(api, root, owner, active)
    advance_month(monkeypatch, next_day)
    assert report(api, root, owner)["opening_forecast"] == MISSING
    ended = report(api, root, walk.approver, approved["month"])
    assert ended["status"] == "ended" and ended["opening_forecast"] == active["opening_forecast"]
    assert report(api, root, owner, original["month"])["figures"] == original["figures"]
