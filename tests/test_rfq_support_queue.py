"""V2-R04: follow only permitted support tickets on confirmed orders in the current campaign."""
from datetime import datetime
from uuid import uuid4

import pytest

from app import c3_assets
from knowledge_fixtures import accepted
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_aftercare import SERVICE, bind_form, care, decision, inbox, settle, win, withdraw
from test_rfq_consultation import ROUTE, SALES, stocked_facts
from test_rfq_quotes import OWNER, quote_journey, sqlite_quotes
from test_sales_journey_reliability import grant
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def orders(api, owner, sales, base, plan, first, second):
    """Two forms for one lead. Each order has its own service consent and is confirmed at revision 7."""
    forms = tuple(bind_form(api, owner, base, inquiry, "service_follow_up", "offers") for inquiry in (first, second))
    assert forms[0]["lead_id"] == forms[1]["lead_id"] and forms[0]["form_id"] != forms[1]["form_id"]
    ids = []
    for inquiry in (first, second):
        order = win(api, owner, sales, base, plan, inquiry)["opportunity"]["order_id"]
        confirmed = settle(api, owner, base, plan, inquiry, "confirm", 6, amount_vnd=2_150_000)
        assert confirmed["revision"] == 7 and confirmed["opportunity"]["order_id"] == order
        ids.append(order)
    assert ids[0] != ids[1]
    return forms, tuple(ids)


def queue(api, desk, actor, role=SERVICE):
    response = api.get(f"{desk}/{role}/inbox", headers=actor["headers"])
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    if role == SERVICE:
        for secret in ("0900 000 681", "Lê An", "PRIVATE_SYNTHETIC", "opportunity", "net_vnd", "support_grant", "landing_source"):
            assert secret not in str(data)
    snapshot = data["support_queue"]
    assert set(snapshot) == {"observed_at", "open_count", "reassign_count", "resolved_count", "entries"}
    now = datetime.fromisoformat(snapshot["observed_at"])
    assert now.utcoffset() is not None
    entries = snapshot["entries"]
    assert snapshot["reassign_count"] == sum(r["next_step"] == "reassign" for r in entries)
    assert snapshot["open_count"] == sum(r["status"] == "open" for r in entries)
    assert snapshot["resolved_count"] == sum(r["status"] == "resolved" for r in entries)
    assert len({r["order_id"] for r in entries}) == len({r["ticket_id"] for r in entries}) == len(entries)
    visible = {i["value"]["id"]: i["value"] for i in data["items"] if i["entity"] == "leads"}
    for r in entries:
        assert set(r) == {"plan_id", "rfq_id", "revision", "order_id", "ticket_id", "topic", "status",
                          "next_step", "opened_at", "elapsed_seconds"}
        current = visible[r["rfq_id"]]
        ticket = current["support"]
        assert (r["plan_id"], r["revision"], r["ticket_id"]) == (current["plan_id"], current["revision"], ticket["id"])
        assert all(r[key] == ticket[key] for key in ("order_id", "topic", "opened_at", "status"))
        elapsed = (now - datetime.fromisoformat(r["opened_at"])).total_seconds()
        assert elapsed >= 0
        assert r["elapsed_seconds"] == (int(elapsed) if r["status"] == "open" else None)
    return entries


def open_ticket(api, desk, owner, plan, inquiry, order, person, topic):
    payload = care(plan, inquiry, "open", 7, assignee_id=person["id"], order_id=order, topic=topic)
    event = accepted(decision(api, desk, owner, OWNER, payload))
    assert accepted(decision(api, desk, owner, OWNER, payload)) == event
    ticket = event["value"]["support"]
    assert ticket["opened_at"] == event["recorded_at"] and "support_queue" not in event
    return ticket


def check_order_scope(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    service = reader(api, owner, "viewer")
    grant(api, desk, owner, service, SERVICE)
    grant(api, desk, owner, alternate, "reviewer")
    forms, (a, b) = orders(api, owner, sales, base, plan, first, second)
    assert queue(api, desk, owner, OWNER) == queue(api, desk, service) == []
    one = open_ticket(api, desk, owner, plan, first, a, service, "delivery")
    two = open_ticket(api, desk, owner, plan, second, b, service, "warranty")
    for actor, role in ((operator, ROUTE), (sales, SALES), (alternate, "reviewer")):
        assert "support_queue" not in inbox(api, desk, actor, role)
    for actor, role, step in ((service, SERVICE, "resolve"), (owner, OWNER, "monitor")):
        entries = queue(api, desk, actor, role)
        assert [(r["order_id"], r["next_step"], r["topic"]) for r in entries] == [
            (a, step, "delivery"), (b, step, "warranty")]

    # An otherwise valid ticket for the same lead and same employee cannot authorize a different order.
    pending = care(plan, first, "resolve", 8, order_id=a, ticket_id=one["id"])
    for wrong in ({"order_id": b}, {"ticket_id": two["id"]}, {"rfq_id": second["entity_id"]}):
        assert decision(api, desk, service, SERVICE, pending | wrong).status_code == 409
    settle(api, owner, base, plan, first, "refund", 8, amount_vnd=150_000, reason="Hoàn một phần.")
    assert decision(api, desk, service, SERVICE, pending).status_code == 409
    rows = queue(api, desk, service)
    assert [(r["order_id"], r["revision"]) for r in rows] == [(a, 9), (b, 8)]
    assert rows[0]["opened_at"] == one["opened_at"]
    resolve = care(plan, first, "resolve", 9, order_id=a, ticket_id=one["id"])
    done = accepted(decision(api, desk, service, SERVICE, resolve))
    assert accepted(decision(api, desk, service, SERVICE, resolve)) == done
    for actor, role in ((owner, OWNER), (service, SERVICE)):
        opened, closed = queue(api, desk, actor, role)
        assert (opened["order_id"], opened["status"]) == (b, "open")
        assert (closed["order_id"], closed["status"], closed["next_step"]) == (a, "resolved", "done")

    withdraw(api, owner, base, first, forms[0], "service_follow_up")
    assert decision(api, desk, service, SERVICE, resolve).status_code == 409
    for actor, role in ((owner, OWNER), (service, SERVICE)):
        remaining, = queue(api, desk, actor, role)
        assert remaining["order_id"] == b and remaining["ticket_id"] == two["id"]
    settle(api, owner, base, plan, second, "cancel", 8, reason="Khách hủy đơn.")
    assert queue(api, desk, owner, OWNER) == queue(api, desk, service) == []


def check_transfer_priority(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    primary, backup = (reader(api, owner, "viewer") for _ in range(2))
    for actor in (primary, backup):
        grant(api, desk, owner, actor, SERVICE)
    forms, (a, b) = orders(api, owner, sales, base, plan, first, second)
    one = open_ticket(api, desk, owner, plan, first, a, primary, "usage")
    two = open_ticket(api, desk, owner, plan, second, b, backup, "delivery")
    assert [r["ticket_id"] for r in queue(api, desk, primary)] == [one["id"]]
    assert [r["ticket_id"] for r in queue(api, desk, backup)] == [two["id"]]
    stale = care(plan, second, "resolve", 8, order_id=b, ticket_id=two["id"])
    for revision, enabled in ((1, False), (2, True)):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "subject": backup["id"], "role": SERVICE, "enabled": enabled, "expected_revision": revision}))
        if not enabled:
            assert api.get(f"{desk}/{SERVICE}/inbox", headers=backup["headers"]).status_code == 404
        rows = queue(api, desk, owner, OWNER)
        assert [(r["order_id"], r["next_step"]) for r in rows] == [(b, "reassign"), (a, "monitor")]
    assert queue(api, desk, backup) == []
    transfer = care(plan, second, "transfer", 8, order_id=b, ticket_id=two["id"], assignee_id=primary["id"])
    accepted(decision(api, desk, owner, OWNER, transfer))
    assert decision(api, desk, backup, SERVICE, stale).status_code in (404, 409)
    assert queue(api, desk, backup) == []
    for purpose in ("offers", "quote_request"):
        withdraw(api, owner, base, second, forms[1], purpose)
    for actor, role in ((owner, OWNER), (primary, SERVICE)):
        rows = queue(api, desk, actor, role)
        assert [(r["order_id"], r["ticket_id"], r["opened_at"]) for r in rows] == [
            (a, one["id"], one["opened_at"]), (b, two["id"], two["opened_at"])]
        assert rows[1]["revision"] == 9 and rows[1]["next_step"] != "reassign"
    withdraw(api, owner, base, second, forms[1], "service_follow_up")
    assert [r["order_id"] for r in queue(api, desk, primary)] == [a]
    assert [r["order_id"] for r in queue(api, desk, owner, OWNER)] == [a]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("inspect", [check_order_scope, check_transfer_priority])
def test_support_queue_sqlite(api, workforce, monkeypatch, inspect):
    sqlite_quotes(api, workforce, monkeypatch, inspect)


@PG
@pytest.mark.parametrize("inspect", [check_order_scope, check_transfer_priority])
def test_support_queue_postgres(pool, inspect):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    quote_journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), inspect)
