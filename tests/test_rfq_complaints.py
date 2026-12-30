"""V2-M05. An order complaint is reviewed independently without issuing a refund or changing another ticket."""
from uuid import uuid4

import pytest

from app import c3_assets
from knowledge_fixtures import accepted
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_aftercare import SERVICE, care, decision, inbox, item, settle, withdraw
from test_rfq_consultation import ROUTE, SALES, stocked_facts
from test_rfq_quotes import OWNER, quote_journey, sqlite_quotes
from test_rfq_support_queue import open_ticket, orders, queue
from test_sales_journey_reliability import grant
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def check_scope(api, owner, operator, sales, alternate, base, plan, first, second):
    root = base + "/campaigns/" + plan["campaign_id"]
    desk = root + "/business-desk"
    service = reader(api, owner, "viewer")
    for actor in (service, alternate):
        grant(api, desk, owner, actor, SERVICE)
    forms, (a, b) = orders(api, owner, sales, base, plan, first, second)
    one = open_ticket(api, desk, owner, plan, first, a, service, "delivery")
    two = open_ticket(api, desk, owner, plan, second, b, service, "usage")
    ticket = {"order_id": a, "ticket_id": one["id"]}
    cmd = care(plan, first, "complain", 8, category="billing", **ticket)

    def report(body):
        return decision(api, desk, service, SERVICE, body)

    def review(body):
        return decision(api, desk, owner, OWNER, body)

    assert decision(api, desk, alternate, SERVICE, cmd).status_code == 404
    assert decision(api, desk, operator, ROUTE, cmd).status_code == 404
    assert decision(api, desk, sales, SALES, cmd).status_code == 404
    assert review(cmd).status_code == 404
    for patch in ({"category": None}, {"category": "unknown"}, {"note": "Không thu thập liên hệ."},
                  {"amount_vnd": 1}, {"outcome": "remedied"}, {"complaint_id": str(uuid4())}):
        assert report(cmd | patch).status_code == 422
    for patch in ({"order_id": b}, {"ticket_id": two["id"]}, {"rfq_id": second["entity_id"]}, {"expected_revision": 7}):
        assert report(cmd | patch).status_code == 409

    # This form still allows service. Sales and marketing permissions are separate.
    for purpose in ("offers", "quote_request"):
        withdraw(api, owner, base, first, forms[0], purpose)
    event = accepted(report(cmd))
    assert accepted(report(cmd)) == event
    assert report(cmd | {"category": "quality"}).status_code == 409
    assert set(event["value"]) == {"id", "plan_id", "state", "revision", "support"}
    complaint = event["value"]["support"]["complaint"]
    assert complaint == {"id": event["id"], "category": "billing", "reported_at": event["recorded_at"],
                         "outcome": None, "reviewed_at": None}
    assert event["value"]["support"] == {**one, "complaint": complaint}
    assert report(care(plan, first, "complain", 9, category="service", **ticket)).status_code == 409
    assert report(care(plan, first, "resolve", 9, **ticket)).status_code == 409
    assert item(api, desk, owner, OWNER, first)["aftercare"]["can_review"] is True
    assert "can_review" not in item(api, desk, service, SERVICE, first)["aftercare"]
    for actor, role, action, ordinary in ((owner, OWNER, "review", "monitor"), (service, SERVICE, "await_review", "resolve")):
        by_order = {r["order_id"]: r for r in queue(api, desk, actor, role)}
        assert (by_order[a]["revision"], by_order[a]["next_step"], by_order[b]["next_step"]) == (9, action, ordinary)
        assert item(api, desk, actor, role, second)["value"]["support"] == two
    for actor, role in ((operator, ROUTE), (sales, SALES), (alternate, SERVICE)):
        view = inbox(api, desk, actor, role)
        assert complaint["id"] not in str(view) and "complaint" not in str(view) and "can_review" not in str(view)

    other = care(plan, second, "complain", 8, order_id=b, ticket_id=two["id"], category="delivery")
    sibling = accepted(report(other))["value"]["support"]["complaint"]
    assert sibling["id"] != complaint["id"]
    verify = care(plan, first, "review", 9, complaint_id=complaint["id"], outcome="remedied", **ticket)
    assert report(verify).status_code == 404
    for patch in ({"complaint_id": None}, {"outcome": None}, {"outcome": "refund"}, {"category": "billing"},
                  {"amount_vnd": 150_000}, {"reason": "Không có trường văn bản."}):
        assert review(verify | patch).status_code == 422
    for patch in ({"complaint_id": sibling["id"]}, {"complaint_id": str(uuid4())}, {"order_id": b}, {"ticket_id": two["id"]}):
        assert review(verify | patch).status_code == 409
    settle(api, owner, base, plan, first, "refund", 9, amount_vnd=150_000, reason="Điều chỉnh riêng theo đơn.")
    assert review(verify).status_code == 409
    assert item(api, desk, service, SERVICE, first)["value"]["support"]["complaint"] == complaint
    final = care(plan, first, "review", 10, complaint_id=complaint["id"], outcome="remedied", **ticket)
    # A rejected reference cannot consume the request ID or change either ticket.
    assert review(final | {"complaint_id": sibling["id"]}).status_code == 409
    assert item(api, desk, service, SERVICE, second)["value"]["support"]["complaint"] == sibling
    reviewed = accepted(review(final))
    assert accepted(review(final)) == reviewed
    assert review(final | {"outcome": "explained"}).status_code == 409
    assert review(care(plan, first, "review", 11, complaint_id=complaint["id"], outcome="not_upheld", **ticket)).status_code == 409
    assert report(care(plan, first, "complain", 11, category="quality", **ticket)).status_code == 409
    expected = {**complaint, "outcome": "remedied", "reviewed_at": reviewed["recorded_at"]}
    assert reviewed["value"]["support"] == {**one, "status": "resolved", "complaint": expected}
    assert item(api, desk, service, SERVICE, first)["value"]["support"] == reviewed["value"]["support"]
    assert item(api, desk, owner, OWNER, first)["aftercare"]["net_vnd"] == 2_000_000
    summary = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["report"]
    assert summary["confirmed_orders"] == 2 and summary["confirmed_revenue_vnd"] == 4_150_000
    assert summary["refunds_vnd"] == 150_000
    assert {r["order_id"]: r["next_step"] for r in queue(api, desk, service)} == {a: "done", b: "await_review"}

    withdraw(api, owner, base, first, forms[0], "service_follow_up")
    assert "support" not in item(api, desk, owner, OWNER, first)["value"]
    assert report(cmd).status_code == review(final).status_code == 409
    assert [r["order_id"] for r in queue(api, desk, service)] == [b]
    assert complaint["id"] not in str(inbox(api, desk, service, SERVICE))
    settle(api, owner, base, plan, second, "cancel", 9, reason="Hủy theo yêu cầu.")
    assert report(other).status_code in (404, 409)
    close = care(plan, second, "review", 10, order_id=b, ticket_id=two["id"], complaint_id=sibling["id"], outcome="explained")
    assert review(close).status_code == 409
    assert queue(api, desk, owner, OWNER) == queue(api, desk, service) == []


def check_transfer(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    reporter, next_agent = (reader(api, owner, "viewer") for _ in range(2))
    for actor in (reporter, next_agent):
        grant(api, desk, owner, actor, SERVICE)
        grant(api, desk, owner, actor, OWNER)
    _, (a, b) = orders(api, owner, sales, base, plan, first, second)
    # A later ticket needing reassignment must take priority over an older ordinary one.
    open_ticket(api, desk, owner, plan, second, b, next_agent, "usage")
    original = open_ticket(api, desk, owner, plan, first, a, reporter, "warranty")
    ticket = {"order_id": a, "ticket_id": original["id"]}
    report = care(plan, first, "complain", 8, category="quality", **ticket)
    result = accepted(decision(api, desk, reporter, SERVICE, report))
    pending = result["value"]["support"]
    complaint = pending["complaint"]

    def review(actor, rev):
        body = care(plan, first, "review", rev, complaint_id=complaint["id"], outcome="explained", **ticket)
        return decision(api, desk, actor, OWNER, body)

    assert review(reporter, 9).status_code == 409
    for rev, enabled in ((1, False), (2, True)):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "subject": reporter["id"], "role": SERVICE, "enabled": enabled,
            "expected_revision": rev}))
        assert [row["next_step"] for row in queue(api, desk, owner, OWNER)] == ["reassign", "monitor"]
        assert item(api, desk, owner, OWNER, first)["aftercare"]["can_review"] is False
        assert review(owner, 9).status_code == 409
        assert decision(api, desk, reporter, SERVICE, report).status_code in (404, 409)
    assert queue(api, desk, reporter) == []

    # Even reassignment to the same human cannot replay the old grant's complaint receipt.
    for rev, who in ((9, reporter), (10, next_agent)):
        move = care(plan, first, "transfer", rev, assignee_id=who["id"], **ticket)
        changed = accepted(decision(api, desk, owner, OWNER, move))
        assert changed["value"]["support"] == {**pending, "assignee_id": who["id"]}
        assert decision(api, desk, reporter, SERVICE, report).status_code in (404, 409)
    assert queue(api, desk, reporter) == []
    for actor in (reporter, next_agent):
        assert item(api, desk, actor, OWNER, first)["aftercare"]["can_review"] is False
        assert review(actor, 11).status_code == 409
    assert item(api, desk, owner, OWNER, first)["aftercare"]["can_review"] is True
    assert item(api, desk, next_agent, SERVICE, first)["value"]["support"]["complaint"] == complaint
    final = care(plan, first, "review", 11, complaint_id=complaint["id"], outcome="explained", **ticket)
    receipt = accepted(decision(api, desk, owner, OWNER, final))
    assert accepted(decision(api, desk, owner, OWNER, final)) == receipt
    for rev, enabled in ((1, False), (2, True)):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "subject": owner["id"], "role": OWNER, "enabled": enabled, "expected_revision": rev}))
    assert decision(api, desk, owner, OWNER, final).status_code == 409
    closed = receipt["value"]["support"]
    assert closed["status"] == "resolved" and closed["complaint"]["outcome"] == "explained"
    assert closed["id"] == original["id"] and closed["opened_at"] == original["opened_at"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("inspect", [check_scope, check_transfer])
def test_order_complaints_sqlite(api, workforce, monkeypatch, inspect):
    sqlite_quotes(api, workforce, monkeypatch, inspect)


@PG
@pytest.mark.parametrize("inspect", [check_scope, check_transfer])
def test_order_complaints_postgres(pool, inspect):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    quote_journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), inspect)
