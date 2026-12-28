"""V2-W04. A landing RFQ can become one order only on the latest approved quotation."""

from uuid import uuid4

import pytest

from app import c3_assets
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_channel_editions import commission, lifecycle, sqlite_channel, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_consultation import CASE, ROUTE, SALES, stocked_facts, stop_consent, tiered_facts
from test_rfq_lead_links import make_inquiries
from test_sales_journey_reliability import grant, transition
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture
OWNER = "business_owner"


def stop_stock(api, owner, base, inquiry):
    scope = inquiry["value"]["landing_source"]
    path = base + "/clients/" + scope["client_id"] + "/brands/" + scope["brand_id"] + "/knowledge"
    rows = accepted(api.get(path + "/revisions?kind=source", headers=owner["headers"]))
    stock, = [row for row in rows if row["subject"] == "source-2"]
    assert stock["visibility"] == "restricted" and stock["state"] == "approved"
    return accepted(withdraw(api, owner, {"path": path}, stock))


def quote_journey(api, base, owner, buyer, other, doc, snap, plan, editor, inspect):
    def after_signoff(*_):
        view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
        request = {"kind": "landing", "expected_revision": view["revision"], "expected_plan_digest": plan["digest"],
                   "expected_groups": {group: view["asset_digests"][group] for group in ("copy", "seo")}}
        first, second = make_inquiries(api, owner, reader(api, owner, "admin"), plan, doc, request, quantity=5)
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        operator, sales, alternate = (reader(api, owner, "viewer") for _ in range(3))
        for actor, role in ((operator, ROUTE), (sales, SALES), (alternate, SALES), (owner, OWNER)):
            grant(api, desk, owner, actor, role)
        for inquiry in (first, second):
            rid = inquiry["entity_id"]
            assign = transition(plan["id"], rid, "assign", 1, assignee_id=sales["id"])
            accepted(api.post(desk + "/" + ROUTE + "/decisions", headers=operator["headers"], json=assign))
            confirm = transition(plan["id"], rid, "accept", 2, reason="Đã xác nhận yêu cầu năm hộp.")
            row = accepted(api.post(desk + "/" + SALES + "/decisions", headers=sales["headers"], json=confirm))["value"]
            assert (row["revision"], row["state"], row["assignee_id"]) == (3, "accepted", sales["id"])
            assert row["quantity"] == "5" and not row["missing"]
        inspect(api, owner, operator, sales, alternate, base, plan, first, second)

    lifecycle(api, base, owner, buyer, other, doc, snap, plan, editor, observe=after_signoff)


def sqlite_quotes(api, workforce, monkeypatch, inspect, evidence=stocked_facts):
    monkeypatch.setattr("campaign_planner_fixtures.facts", lambda _: evidence())
    doc, snap, plan, editor, other, _ = sqlite_channel(api, workforce, monkeypatch, CASE)
    owner, buyer, _, base, *_ = workforce
    quote_journey(api, base, owner, buyer, other, doc, snap, plan, editor, inspect)


def check_quotes(api, owner, operator, sales, alternate, base, plan, first, second):
    root = base + "/campaigns/" + plan["campaign_id"]
    desk = root + "/business-desk"
    a, b = first["entity_id"], second["entity_id"]

    def post(actor, body, role=SALES):
        return api.post(desk + "/" + role + "/decisions", headers=actor["headers"], json=body)

    def cmd(rid, step, revision, **fields):
        return transition(plan["id"], rid, step, revision, kind="quotation", **fields)

    def record(actor, body, revision, status, role=SALES):
        receipt = accepted(post(actor, body, role))
        assert accepted(post(actor, body, role)) == receipt
        value = receipt["value"]
        assert (value["id"], value["revision"]) == (body["rfq_id"], revision)
        assert value["opportunity"]["status"] == status
        return value

    draft = cmd(a, "draft", 3)
    assert post(alternate, draft).status_code == 404
    assert post(operator, draft, ROUTE).status_code == 404
    assert post(owner, draft, OWNER).status_code == 404
    assert post(sales, transition(plan["id"], a, "quote", 3)).status_code == 409
    initial = record(sales, draft, 4, "draft")
    opportunity = initial["opportunity"]
    assert opportunity["id"] and not initial["ordered"]
    v1, = opportunity["versions"]
    assert v1["number"] == 1 and v1["amount_vnd"] == 2_150_000 and len(v1["digest"]) == 64
    terms = v1["terms"]
    assert terms["ready"] and terms["missing"] == [] and terms["amount_vnd"] == 2_150_000
    assert terms["stock"]["status"] == "available"
    assert terms["price"]["unit"] == "box" and terms["price"]["currency"] == "VND"
    assert all(len(terms[key]["claim_digest"]) == 64 for key in ("stock", "price"))
    assert all(secret not in str(opportunity) for secret in ("PRIVATE_SYNTHETIC", "private locator", "0900 000 681"))
    assert post(sales, draft | {"amount_vnd": 2_100_000}).status_code == 409

    # Dual roles must never allow the person who prepared the price to approve it.
    approval = cmd(a, "approve", 4, quote_digest=v1["digest"])
    assert post(sales, approval).status_code == 404
    grant(api, desk, owner, sales, OWNER)
    assert post(sales, approval, OWNER).status_code == 409
    approved = record(owner, approval, 5, "approved", OWNER)
    assert approved["state"] == "quoted" and approved["quoted"] and not approved["ordered"]
    assert post(sales, transition(plan["id"], a, "order", 5)).status_code == 409

    # Restoring membership cannot silently revive the old authority to sell.
    for revision, enabled in ((1, False), (2, True)):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "role": OWNER, "subject": owner["id"],
            "expected_revision": revision, "enabled": enabled,
        }))
        assert post(sales, cmd(a, "win", 5, quote_digest=v1["digest"], reason="Thử sau đổi quyền.")).status_code == 409

    adjusted = record(sales, cmd(a, "draft", 5, amount_vnd=2_100_000), 6, "draft")
    assert adjusted["opportunity"]["id"] == opportunity["id"]
    prior, v2 = adjusted["opportunity"]["versions"]
    assert prior == approved["opportunity"]["versions"][0]
    assert v2["number"] == 2 and v2["amount_vnd"] == 2_100_000 and v2["digest"] != v1["digest"]
    assert v2["terms"]["amount_vnd"] == 2_150_000 and v2["terms"]["ready"]
    won_reason = "Khách chấp thuận giá điều chỉnh."
    assert post(sales, cmd(a, "win", 6, quote_digest=v2["digest"], reason=won_reason)).status_code == 409
    assert post(owner, cmd(a, "approve", 6, quote_digest=v1["digest"]), OWNER).status_code == 409
    assert post(owner, cmd(a, "approve", 5, quote_digest=v2["digest"]), OWNER).status_code == 409
    record(owner, cmd(a, "approve", 6, quote_digest=v2["digest"]), 7, "approved", OWNER)
    assert post(sales, cmd(a, "win", 7, quote_digest=v1["digest"], reason=won_reason)).status_code == 409
    assert post(sales, cmd(a, "win", 7, quote_digest=v2["digest"])).status_code in (409, 422)
    assert post(sales, cmd(a, "win", 7, quote_digest=v2["digest"], reason="Gọi 0900 000 681")).status_code == 422
    win = cmd(a, "win", 7, quote_digest=v2["digest"], reason=won_reason)
    won = record(sales, win, 8, "won")
    assert won["state"] == "ordered" and won["ordered"] and not won["confirmed"]
    assert won["opportunity"]["id"] == opportunity["id"] and won["opportunity"]["reason"] == won_reason
    assert post(sales, win | {"request_id": uuid4().hex, "expected_revision": 8}).status_code == 409

    # Losing stock evidence invalidates the signed manifest, including any co-signed price.
    ready = record(sales, cmd(b, "draft", 3), 4, "draft")["opportunity"]
    assert ready["id"] != opportunity["id"]
    original, = ready["versions"]
    assert original["terms"]["ready"]
    pending = cmd(b, "approve", 4, quote_digest=original["digest"])
    stop_stock(api, owner, base, second)
    assert post(owner, pending, OWNER).status_code == 409
    changed = record(sales, cmd(b, "draft", 4), 5, "draft")["opportunity"]
    assert changed["versions"][0] == original
    latest = changed["versions"][1]
    assert not latest["terms"]["ready"] and "stock" in latest["terms"]["missing"]
    assert latest["terms"]["stock"] is None
    assert post(owner, cmd(b, "approve", 5, quote_digest=latest["digest"]), OWNER).status_code == 409
    assert post(sales, cmd(b, "lose", 5)).status_code in (409, 422)
    lost_reason = "Khách dừng vì chưa xác nhận được tồn kho."
    lost = record(sales, cmd(b, "lose", 5, reason=lost_reason), 6, "lost")
    assert lost["state"] == "rejected" and lost["opportunity"]["reason"] == lost_reason
    assert post(sales, cmd(b, "draft", 6)).status_code == 409
    assert accepted(post(sales, win))["value"] == won
    snapshot = accepted(api.get(root + "/sandbox", headers=owner["headers"]))
    assert {r["id"]: r for r in snapshot["leads"]} == {a: won, b: lost}
    report = snapshot["report"]
    assert (report["rfqs"], report["quotations"], report["orders"]) == (2, 1, 1)
    assert report["confirmed_orders"] == report["confirmed_revenue_vnd"] == 0

    def settle(step, revision, **fields):
        body = transition(plan["id"], a, step, revision, **fields)
        return api.post(root + "/sandbox/commands", headers=owner["headers"], json=body)

    assert settle("confirm", 8, amount_vnd=3_000_000).status_code == 409
    confirmed = accepted(settle("confirm", 8, amount_vnd=2_100_000))
    assert confirmed["value"]["confirmed"] and confirmed["value"]["gross_vnd"] == 2_100_000
    assert settle("correct", 9, amount_vnd=3_000_000, reason="Thử sửa vượt báo giá.").status_code == 409
    assert settle("cancel", 9, reason="Liên hệ 0900 000 681").status_code == 409
    report = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["report"]
    assert report["confirmed_revenue_vnd"] == 2_100_000
    cancelled = accepted(settle("cancel", 9, reason="Khách dừng đơn."))["value"]["opportunity"]
    assert cancelled["status"] == "cancelled" and cancelled["order_id"] == won["opportunity"]["order_id"]
    assert cancelled["reason"] == "Khách dừng đơn." and cancelled["won_reason"] == won_reason


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_versioned_landing_quotes_sqlite(api, workforce, monkeypatch):
    sqlite_quotes(api, workforce, monkeypatch, check_quotes)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_price_without_stock_stays_draft(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        rid = first["entity_id"]
        draft = transition(plan["id"], rid, "draft", 3, kind="quotation", amount_vnd=2_100_000)
        event = accepted(api.post(desk + "/" + SALES + "/decisions", headers=sales["headers"], json=draft))
        version = event["value"]["opportunity"]["versions"][0]
        assert version["terms"]["missing"] == ["stock"] and not version["terms"]["ready"]
        assert version["terms"]["amount_vnd"] == 2_150_000 and version["amount_vnd"] == 2_100_000
        review = transition(plan["id"], rid, "approve", 4, kind="quotation", quote_digest=version["digest"])
        assert api.post(desk + "/" + OWNER + "/decisions", headers=owner["headers"], json=review).status_code == 409
        routing = accepted(api.get(desk + "/" + ROUTE + "/inbox", headers=operator["headers"]))
        assert all("opportunity" not in i["value"] for i in routing["items"])

    sqlite_quotes(api, workforce, monkeypatch, inspect, evidence=tiered_facts)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_withdraw_after_approval(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        root = base + "/campaigns/" + plan["campaign_id"]
        desk = root + "/business-desk"
        rid = first["entity_id"]

        def post(actor, step, revision, **fields):
            body = transition(plan["id"], rid, step, revision, kind="quotation", **fields)
            role = OWNER if actor is owner else SALES
            return api.post(desk + "/" + role + "/decisions", headers=actor["headers"], json=body)

        version = accepted(post(sales, "draft", 3))["value"]["opportunity"]["versions"][0]
        approved = accepted(post(owner, "approve", 4, quote_digest=version["digest"]))
        stop_consent(api, owner, base, first)
        assert post(sales, "win", 5, quote_digest=version["digest"], reason="Khách đồng ý.").status_code == 409
        assert post(sales, "draft", 5).status_code == 409
        inbox = accepted(api.get(desk + "/" + SALES + "/inbox", headers=sales["headers"]))
        item = next(i for i in inbox["items"] if i["value"]["id"] == rid)
        assert item["quote_blocked"] and item["value"] == approved["value"]
        assert accepted(api.get(root + "/sandbox", headers=owner["headers"]))["report"]["orders"] == 0

    sqlite_quotes(api, workforce, monkeypatch, inspect)


@PG
def test_versioned_landing_quotes_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snapshot, *_: plan.update(commission(api, base, owner, campaign, snapshot)))
    quote_journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), check_quotes)
