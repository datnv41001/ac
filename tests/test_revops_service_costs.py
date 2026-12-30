"""V2-M06. A settled support ticket authorizes one independently reviewed cost in its resolution month."""
from datetime import datetime
from uuid import uuid4

import pytest

from agency_fixtures import create
from app import c3_assets
from knowledge_fixtures import accepted
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_revops import advance_month, match_period, report
from test_rfq_aftercare import SERVICE, care, decision, inbox, settle
from test_rfq_consultation import ROUTE, SALES, stocked_facts
from test_rfq_quotes import OWNER, quote_journey, sqlite_quotes
from test_rfq_support_queue import open_ticket, orders
from test_sales_journey_reliability import grant
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def proposal(ticket, source_ref, amount_vnd):
    return dict(key=str(uuid4()), step="propose", order_id=ticket["order_id"], ticket_id=ticket["id"],
                source_ref=source_ref, amount_vnd=amount_vnd)


def review(body, receipt, step="approve"):
    return dict(key=str(uuid4()), step=step, order_id=body["order_id"], ticket_id=body["ticket_id"],
                proposal_id=receipt["proposal_id"])


class Costs:
    def __init__(self, api, owner, sales, base, plan, first, second):
        self.api, self.owner, self.plan = api, owner, plan
        self.root = base + "/campaigns/" + plan["campaign_id"]
        self.url = self.root + "/revops/service-costs"
        self.desk = self.root + "/business-desk"
        self.admin, self.service = reader(api, owner, "admin"), reader(api, owner, "viewer")
        grant(api, self.desk, owner, self.service, SERVICE)
        _, (a, b) = orders(api, owner, sales, base, plan, first, second)
        self.one = open_ticket(api, self.desk, owner, plan, first, a, self.service, "delivery")
        self.two = open_ticket(api, self.desk, owner, plan, second, b, self.service, "usage")

    def close(self, inquiry, ticket, complaint=False):
        fields = {"order_id": ticket["order_id"], "ticket_id": ticket["id"]}
        cmd = care(self.plan, inquiry, "complain" if complaint else "resolve", 8,
                   **fields, **({"category": "quality"} if complaint else {}))
        receipt = accepted(decision(self.api, self.desk, self.service, SERVICE, cmd))
        if complaint:
            assert ticket["order_id"] not in self.details()
            cmd = care(self.plan, inquiry, "review", 9, **fields, complaint_id=receipt["id"], outcome="explained")
            receipt = accepted(decision(self.api, self.desk, self.owner, OWNER, cmd))
        return receipt

    def details(self, actor=None, month=None):
        params = {"month": month} if month else {}
        response = self.api.get(self.url, headers=(actor or self.owner)["headers"], params=params)
        assert "no-store" in response.headers["cache-control"]
        data = accepted(response)
        if month:
            assert data["month"] == month
        rows = {r["order_id"]: r for r in data["items"]}
        assert len(rows) == len(data["items"])
        for row in rows.values():
            assert set(row) == {"order_id", "ticket_id", "resolved_at", "status", "proposal_id", "source_ref",
                                "amount_vnd", "can_propose", "can_review", "approved_at"}
        return rows

    def post(self, actor, body):
        return self.api.post(self.url, headers=actor["headers"], json=body)

    def save(self, actor, body, expected):
        event = accepted(self.post(actor, body))
        assert accepted(self.post(actor, body)) == event
        assert event["id"] and event["step"] == body["step"] and event["status"] == expected
        if body["step"] != "propose":
            assert event["proposal_id"] == body["proposal_id"]
        return event

    def summary(self, missing, pending, approved, total, *, month=None, late=0):
        data = report(self.api, self.root, self.owner, month)
        assert data["service_cost"] == dict(resolved_orders=missing + pending + approved, missing_orders=missing,
                                            pending_orders=pending, approved_orders=approved, approved_vnd=total,
                                            late_approvals=late, complete=bool(approved and not missing and not pending))
        assert data["cost_vnd"] is None  # no media action was executed
        match_period(self.api, self.root, self.owner, data)
        for ticket in (self.one, self.two):
            assert ticket["id"] not in str(data) and ticket["order_id"] not in str(data)
        return data


def check_journal(api, owner, operator, sales, alternate, base, plan, first, second):
    c = Costs(api, owner, sales, base, plan, first, second)
    a, b = c.one["order_id"], c.two["order_id"]
    paid, zero = proposal(c.one, "SUP-ALPHA", 150_000), proposal(c.two, "SUP-BETA", 0)
    assert c.details() == {}
    c.summary(0, 0, 0, None)
    assert c.post(owner, paid).status_code == 409
    settled = c.close(first, c.one)
    reviewed = c.close(second, c.two, complaint=True)
    c.summary(2, 0, 0, None)
    rows = c.details()
    for rid, ticket, event in ((a, c.one, settled), (b, c.two, reviewed)):
        row = rows[rid]
        assert row["ticket_id"] == ticket["id"] and row["status"] == "missing"
        assert datetime.fromisoformat(row["resolved_at"]) == datetime.fromisoformat(event["recorded_at"])
        assert row["can_propose"] and not row["can_review"]
        assert all(row[k] is None for k in ("source_ref", "amount_vnd", "proposal_id", "approved_at"))

    first_cost = c.save(owner, paid, "pending")
    second_cost = c.save(c.admin, zero, "pending")
    assert first_cost["proposal_id"] != second_cost["proposal_id"]
    assert c.post(owner, {**paid, "amount_vnd": 1}).status_code == 409
    assert c.post(c.admin, proposal(c.one, "SUP-REPLACEMENT", 120_000)).status_code == 409
    c.summary(0, 2, 0, None)
    for actor, mine, other in ((owner, a, b), (c.admin, b, a)):
        view = c.details(actor)
        assert view[mine]["status"] == "pending" and not view[mine]["can_review"] and not view[mine]["can_propose"]
        assert view[other]["can_review"] and not view[other]["can_propose"]
    accept = review(paid, first_cost)
    assert c.post(owner, accept).status_code == 409
    for patch in ({"order_id": b}, {"ticket_id": c.two["id"]}, {"proposal_id": second_cost["proposal_id"]},
                  {"order_id": str(uuid4())}, {"ticket_id": str(uuid4())}, {"proposal_id": str(uuid4())}):
        assert c.post(c.admin, {**accept, **patch}).status_code == 409
    c.save(owner, review(zero, second_cost), "approved")
    c.summary(0, 1, 1, 0)
    c.save(c.admin, accept, "approved")
    assert c.post(c.admin, {**accept, "step": "reject"}).status_code == 409
    assert c.post(c.admin, review(paid, first_cost, "reject")).status_code == 409
    assert accepted(c.post(owner, paid)) == first_cost
    data = c.summary(0, 0, 2, 150_000)
    assert data["figures"]["net_vnd"] == 4_300_000
    assert "SUP-ALPHA" not in str(data) and first_cost["proposal_id"] not in str(data)
    final = c.details()
    for body in (paid, zero):
        row = final[body["order_id"]]
        assert row["status"] == "approved" and row["approved_at"] and not row["can_review"] and not row["can_propose"]
        assert row["source_ref"] == body["source_ref"] and row["amount_vnd"] == body["amount_vnd"]
    settle(api, owner, base, plan, first, "refund", 9, amount_vnd=100_000, reason="Hoàn một phần.")
    settle(api, owner, base, plan, second, "cancel", 10, reason="Hủy sau khi đã hỗ trợ.")
    assert c.details() == final
    assert c.summary(0, 0, 2, 150_000)["figures"]["net_vnd"] == 2_050_000


def check_scope(api, owner, operator, sales, alternate, base, plan, first, second):
    c = Costs(api, owner, sales, base, plan, first, second)
    c.close(first, c.one)
    c.close(second, c.two)
    a = c.one["order_id"]
    body = proposal(c.one, "SERVICE-RECEIPT", 1_000_000_000)
    for patch in ({"amount_vnd": True}, {"amount_vnd": -1}, {"amount_vnd": 1.5}, {"amount_vnd": "0"},
                  {"amount_vnd": 1_000_000_001}, {"source_ref": "XX"}, {"source_ref": "X" * 49},
                  {"source_ref": "x@example.invalid"}, {"source_ref": "SUP 123"}, {"source_ref": "0901234567"}, {"source_ref": "REF-123456789"}, {"note": "private"},
                  {"proposal_id": str(uuid4())}):
        assert c.post(owner, {**body, **patch}).status_code == 422
    assert c.post(owner, {**body, "ticket_id": c.two["id"]}).status_code == 409
    initial = c.save(owner, body, "pending")
    reject = review(body, initial, "reject")
    assert c.post(owner, reject).status_code == 409
    grant(api, c.desk, owner, alternate, OWNER)
    editor = reader(api, owner, "editor")
    for actor in (operator, sales, alternate, c.service, editor):
        denied = (404,) if actor is editor else (403, 404)
        assert api.get(c.url, headers=actor["headers"]).status_code in denied
        assert c.post(actor, reject).status_code in denied
    assert api.get(c.url).status_code == 401
    sibling = create(api, base + "/campaigns", owner, {"brand_id": first["value"]["landing_source"]["brand_id"],
                     "name": "Other synthetic campaign", "brief": "Internal test only", "objective": "Check isolation"})
    other_url = base + "/campaigns/" + sibling["id"] + "/revops/service-costs"
    assert accepted(api.get(other_url, headers=owner["headers"]))["items"] == []
    for cmd in (body, reject):
        assert api.post(other_url, headers=owner["headers"], json=cmd).status_code == 409
    c.save(c.admin, reject, "rejected")
    rejected = c.details()[a]
    assert rejected["status"] == "rejected" and rejected["can_propose"] and not rejected["can_review"]
    assert rejected["proposal_id"] == initial["proposal_id"] and rejected["approved_at"] is None
    assert rejected["source_ref"] == body["source_ref"] and rejected["amount_vnd"] == body["amount_vnd"]
    c.summary(2, 0, 0, None)
    assert c.post(c.admin, proposal(c.two, body["source_ref"], 100_000)).status_code == 409
    corrected = proposal(c.one, body["source_ref"], 123_456)
    fresh = c.save(owner, corrected, "pending")
    assert fresh["proposal_id"] != initial["proposal_id"]
    assert c.post(c.admin, review(body, initial)).status_code == 409
    assert c.post(c.admin, {**review(corrected, fresh), "amount_vnd": 1}).status_code == 422
    c.save(c.admin, review(corrected, fresh), "approved")
    c.summary(1, 0, 1, 123_456)
    for actor, role in ((operator, ROUTE), (sales, SALES), (alternate, OWNER), (c.service, SERVICE)):
        view = inbox(api, c.desk, actor, role)
        assert all(s not in str(view) for s in ("service_cost", body["source_ref"], fresh["proposal_id"]))
        if role in (ROUTE, OWNER):
            team = accepted(api.get(f"{c.desk}/{role}/revops", headers=actor["headers"]))
            assert "service_cost" not in team and body["source_ref"] not in str(team)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("inspect", [check_journal, check_scope])
def test_service_costs_sqlite(api, workforce, monkeypatch, inspect):
    sqlite_quotes(api, workforce, monkeypatch, inspect)


@PG
@pytest.mark.parametrize("inspect", [check_journal, check_scope])
def test_service_costs_postgres(pool, inspect):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    quote_journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), inspect)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_late_approval_stays_in_the_first_resolution_month(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        c = Costs(api, owner, sales, base, plan, first, second)
        resolution = c.close(first, c.one)
        body = proposal(c.one, "LAB-LATE", 75_000)
        pending = c.save(owner, body, "pending")
        period = c.summary(0, 1, 0, None)
        next_month = advance_month(monkeypatch, datetime.fromisoformat(resolution["recorded_at"]))
        c.save(c.admin, review(body, pending), "approved")
        current = c.summary(0, 0, 0, None)
        assert current["month"] == next_month.strftime("%Y-%m") and not c.details()
        prior = c.summary(0, 0, 1, 75_000, month=period["month"], late=1)
        assert prior["status"] == "ended" and prior["figures"] == period["figures"]
        row = c.details(month=prior["month"])[c.one["order_id"]]
        assert row["status"] == "approved" and row["amount_vnd"] == 75_000

    sqlite_quotes(api, workforce, monkeypatch, inspect)
