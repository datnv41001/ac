"""V2-W05. One contact can have different purposes on independent landing RFQs."""

from uuid import uuid4

import pytest

from agency_fixtures import create
from app import c3_assets
from knowledge_fixtures import accepted
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_consultation import ROUTE, SALES, sqlite_consultation, stocked_facts
from test_rfq_quotes import OWNER, quote_journey, sqlite_quotes
from test_sales_journey_reliability import grant, transition
from test_studio_postgres import agency_draft


pool, workforce = pool_fixture, workforce_fixture
SERVICE = "service_assignee"


def bind_form(api, owner, base, inquiry, *purposes):
    scope = inquiry["value"]["landing_source"]
    path = base + "/campaigns/" + scope["campaign_id"] + "/rfq-links/" + inquiry["entity_id"]
    link = accepted(api.get(path, headers=owner["headers"]))
    assert link["source_id"] == inquiry["id"]
    wording = {"quote_request": "Nhận báo giá", "offers": "Nhận ưu đãi",
               "service_follow_up": "Hỗ trợ sau bán", "newsletter": "Nhận bản tin"}
    return create(api, base + "/clients/" + scope["client_id"] + "/leads/forms", owner, {
        "key": link["form_key"], "synthetic": True, "brand_id": scope["brand_id"], "form": "Yêu cầu báo giá",
        "page": "/bao-gia", "name": "Lê An", "phone": "0900 000 681", "email": None,
        "need": "Tư vấn số lượng", "received_at": inquiry["recorded_at"],
        "consents": [{"purpose": name, "wording": wording[name]} for name in ("quote_request", *purposes)],
    })


def withdraw(api, owner, base, inquiry, form, purpose):
    lead = base + "/clients/" + inquiry["value"]["landing_source"]["client_id"] + "/leads/" + form["lead_id"]
    current = accepted(api.get(lead, headers=owner["headers"]))
    return create(api, lead + "/withdrawals", owner, {
        "key": uuid4().hex, "expected_revision": current["revision"], "form_id": form["form_id"], "purpose": purpose,
    })


def decision(api, desk, actor, role, body):
    return api.post(desk + "/" + role + "/decisions", headers=actor["headers"], json=body)


def win(api, owner, sales, base, plan, inquiry):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"

    def record(actor, role, step, revision, **fields):
        cmd = transition(plan["id"], inquiry["entity_id"], step, revision, kind="quotation", **fields)
        return accepted(decision(api, desk, actor, role, cmd))["value"]

    version, = record(sales, SALES, "draft", 3)["opportunity"]["versions"]
    assert version["amount_vnd"] == 2_150_000
    record(owner, OWNER, "approve", 4, quote_digest=version["digest"])
    return record(sales, SALES, "win", 5, quote_digest=version["digest"], reason="Khách đồng ý đặt năm hộp.")


def lose(api, sales, base, plan, inquiry, reason):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    cmd = transition(plan["id"], inquiry["entity_id"], "lose", 3, kind="quotation", reason=reason)
    return accepted(decision(api, desk, sales, SALES, cmd))["value"]


def settle(api, owner, base, plan, inquiry, step, revision, **fields):
    path = base + "/campaigns/" + plan["campaign_id"] + "/sandbox/commands"
    cmd = transition(plan["id"], inquiry["entity_id"], step, revision, **fields)
    return accepted(api.post(path, headers=owner["headers"], json=cmd))["value"]


def inbox(api, desk, actor, role):
    return accepted(api.get(desk + "/" + role + "/inbox", headers=actor["headers"]))


def item(api, desk, actor, role, inquiry):
    match, = [row for row in inbox(api, desk, actor, role)["items"]
              if row["entity"] == "leads" and row["value"]["id"] == inquiry["entity_id"]]
    return match


def care(plan, inquiry, step, revision, **fields):
    return transition(plan["id"], inquiry["entity_id"], step, revision, kind="aftercare", **fields)


def check_aftercare(api, owner, operator, sales, alternate, base, plan, first, second):
    root = base + "/campaigns/" + plan["campaign_id"]
    desk = root + "/business-desk"
    service, spare = reader(api, owner, "viewer"), reader(api, owner, "viewer")
    for actor in (service, spare):
        grant(api, desk, owner, actor, SERVICE)
    first_form = bind_form(api, owner, base, first, "offers", "service_follow_up")
    second_form = bind_form(api, owner, base, second, "offers", "newsletter")
    assert first_form["lead_id"] == second_form["lead_id"] and first_form["form_id"] != second_form["form_id"]

    # A returned inquiry is feedback, never an implicit grant for outreach.
    reason = "Khách chưa sẵn sàng mua, cần thêm thời gian."
    assert lose(api, sales, base, plan, second, reason)["state"] == "rejected"
    returned = item(api, desk, operator, ROUTE, second)
    assert "opportunity" not in returned["value"] and returned["aftercare"]["return_reason"] == reason
    assert returned["aftercare"]["nurture_allowed"] and not returned["aftercare"]["nurture_active"]
    nurture = care(plan, second, "nurture", 4)
    assert decision(api, desk, sales, SALES, nurture).status_code == 404
    queued = accepted(decision(api, desk, operator, ROUTE, nurture))
    assert accepted(decision(api, desk, operator, ROUTE, nurture)) == queued
    assert queued["value"]["revision"] == 5 and "opportunity" not in queued["value"]
    assert item(api, desk, operator, ROUTE, second)["aftercare"]["nurture_active"]
    withdraw(api, owner, base, second, second_form, "offers")
    stopped = item(api, desk, operator, ROUTE, second)["aftercare"]
    assert stopped["return_reason"] == reason and not stopped["nurture_allowed"] and not stopped["nurture_active"]
    assert decision(api, desk, operator, ROUTE, nurture).status_code == 409
    assert decision(api, desk, operator, ROUTE, care(plan, second, "nurture", 5)).status_code == 409

    # Withdrawal of marketing permission and of quote permission must not revoke service.
    order = win(api, owner, sales, base, plan, first)["opportunity"]["order_id"]
    opening = dict(order_id=order, topic="delivery", assignee_id=service["id"])
    before = care(plan, first, "open", 6, **opening)
    assert decision(api, desk, owner, OWNER, before).status_code == 409
    settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
    assert item(api, desk, owner, OWNER, first)["aftercare"]["net_vnd"] == 2_150_000
    for purpose in ("offers", "quote_request"):
        withdraw(api, owner, base, first, first_form, purpose)
    request = care(plan, first, "open", 7, **opening)
    assert item(api, desk, owner, OWNER, first)["aftercare"]["service_allowed"]
    assert decision(api, desk, sales, SALES, request).status_code == 404
    assert decision(api, desk, operator, ROUTE, request).status_code == 404
    assert decision(api, desk, owner, OWNER, request | {"assignee_id": alternate["id"]}).status_code == 409
    assert decision(api, desk, owner, OWNER, request | {"plan_id": uuid4().hex}).status_code == 404
    assert decision(api, desk, owner, OWNER, request | {"order_id": str(uuid4())}).status_code in (404, 409)
    assert decision(api, desk, owner, OWNER, request | {"topic": "offers"}).status_code == 422
    assert api.post(root + "/sandbox/commands", headers=owner["headers"], json=request).status_code == 422
    assert decision(api, desk.replace(owner["tenant"], service["tenant"]), owner, OWNER, request).status_code == 404

    # A real sibling brand with its own owner grant cannot use this order.
    client = first["value"]["landing_source"]["client_id"]
    brand = create(api, base + "/brands", owner, {"client_id": client, "name": "Adjacent brand"})
    sibling = create(api, base + "/campaigns", owner, {
        "brand_id": brand["id"], "name": "Adjacent launch", "brief": "Synthetic service case", "objective": "Isolate support tickets",
    })
    other = base + "/campaigns/" + sibling["id"] + "/business-desk"
    grant(api, other, owner, owner, OWNER)
    assert decision(api, other, owner, OWNER, request).status_code == 404
    assert inbox(api, other, owner, OWNER)["items"] == []

    posted = accepted(decision(api, desk, owner, OWNER, request))
    assert accepted(decision(api, desk, owner, OWNER, request)) == posted
    assert posted["value"]["revision"] == 8
    ticket = posted["value"]["support"]
    assert ticket["id"] and ticket["order_id"] == order and ticket["status"] == "open"
    assert ticket["assignee_id"] == service["id"] and ticket["topic"] == "delivery"
    assert decision(api, desk, owner, OWNER, request | {"topic": "usage"}).status_code == 409
    assert decision(api, desk, owner, OWNER, care(plan, first, "open", 8, **opening)).status_code == 409
    assert not inbox(api, desk, spare, SERVICE)["items"]

    note = {"kind": "review_feedback", "entity": "leads", "entity_id": first["entity_id"],
            "request_id": uuid4().hex, "plan_id": plan["id"], "expected_revision": 8, "note": "Internal sales note"}
    accepted(decision(api, desk, owner, OWNER, note))
    view = inbox(api, desk, service, SERVICE)
    assigned, = view["items"]
    assert assigned["value"]["support"] == ticket and assigned["aftercare"]["service_allowed"]
    assert set(assigned["value"]) == {"id", "plan_id", "revision", "state", "support"}
    assert all(label not in str(view) for label in ("Internal sales note", "0900 000 681", "Lê An", "net_vnd", "opportunity", "landing_source"))
    marketing = item(api, desk, operator, ROUTE, first)
    assert not {"support", "support_grant", "gross_vnd", "refunded_vnd", "opportunity"} & marketing["value"].keys()
    assert "aftercare" not in marketing

    # A refund updates customer value, not ticket identity. The service desk must reload.
    closing = dict(order_id=order, ticket_id=ticket["id"])
    stale = care(plan, first, "resolve", 8, **closing)
    settle(api, owner, base, plan, first, "refund", 8, amount_vnd=150_000, reason="Hoàn một phần.")
    for actor, role in ((owner, OWNER), (sales, SALES)):
        assert item(api, desk, actor, role, first)["aftercare"]["net_vnd"] == 2_000_000
    assert decision(api, desk, service, SERVICE, stale).status_code == 409
    resolve = care(plan, first, "resolve", 9, **closing)
    assert decision(api, desk, spare, SERVICE, resolve).status_code == 404
    for field in ("order_id", "ticket_id"):
        assert decision(api, desk, service, SERVICE, resolve | {field: str(uuid4())}).status_code in (404, 409)
    done = accepted(decision(api, desk, service, SERVICE, resolve))
    assert accepted(decision(api, desk, service, SERVICE, resolve)) == done
    assert done["value"]["revision"] == 10 and done["value"]["support"]["status"] == "resolved"
    assert set(done["value"]) == set(assigned["value"])
    final = item(api, desk, owner, OWNER, first)["value"]["support"]
    assert final == done["value"]["support"] and final["id"] == ticket["id"] and final["order_id"] == order
    report = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["report"]
    assert report["orders"] == report["confirmed_orders"] == 1 and report["confirmed_revenue_vnd"] == 2_000_000
    accepted(api.post(desk + "/grants", headers=owner["headers"], json={
        "key": uuid4().hex, "subject": service["id"], "role": SERVICE, "enabled": False, "expected_revision": 1,
    }))
    assert decision(api, desk, service, SERVICE, resolve).status_code == 404
    assert api.get(desk + "/" + SERVICE + "/inbox", headers=service["headers"]).status_code == 404


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_aftercare_sqlite(api, workforce, monkeypatch):
    sqlite_quotes(api, workforce, monkeypatch, check_aftercare)


def check_transfer(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    initial, replacement = reader(api, owner, "viewer"), reader(api, owner, "viewer")
    for actor in (initial, replacement):
        grant(api, desk, owner, actor, SERVICE)
    bind_form(api, owner, base, first, "service_follow_up")
    order = win(api, owner, sales, base, plan, first)["opportunity"]["order_id"]
    settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
    opening = care(plan, first, "open", 7, topic="delivery", order_id=order, assignee_id=initial["id"])
    ticket = accepted(decision(api, desk, owner, OWNER, opening))["value"]["support"]
    identity = {"order_id": order, "ticket_id": ticket["id"]}
    assert item(api, desk, initial, SERVICE, first)["value"]["support"]["id"] == ticket["id"]
    assert item(api, desk, owner, OWNER, first)["aftercare"]["assignee_active"]
    unchanged = care(plan, first, "transfer", 8, assignee_id=initial["id"], **identity)
    assert decision(api, desk, owner, OWNER, unchanged).status_code == 409
    pending = care(plan, first, "resolve", 8, **identity)
    for rev, enabled in ((1, False), (2, True)):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "subject": initial["id"], "role": SERVICE, "enabled": enabled, "expected_revision": rev,
        }))
        assert decision(api, desk, initial, SERVICE, pending).status_code in (404, 409)
    # Restoring the role does not restore an assignment made under its previous grant.
    assert inbox(api, desk, initial, SERVICE)["items"] == []
    assert not item(api, desk, owner, OWNER, first)["aftercare"]["assignee_active"]
    assert decision(api, desk, owner, OWNER, opening).status_code in (404, 409)

    transfer = care(plan, first, "transfer", 8, assignee_id=replacement["id"], **identity)
    assert decision(api, desk, operator, ROUTE, transfer).status_code == 404
    assert decision(api, desk, owner, OWNER, transfer | {"topic": "usage"}).status_code == 422
    moved = accepted(decision(api, desk, owner, OWNER, transfer))
    assert accepted(decision(api, desk, owner, OWNER, transfer)) == moved
    assert moved["value"]["revision"] == 9
    current = item(api, desk, replacement, SERVICE, first)["value"]["support"]
    assert current["status"] == "open" and current["assignee_id"] == replacement["id"]
    assert (current["id"], current["topic"], current["order_id"]) == (ticket["id"], "delivery", order)
    assert item(api, desk, owner, OWNER, first)["aftercare"]["assignee_active"]
    assert inbox(api, desk, initial, SERVICE)["items"] == []
    resolve = care(plan, first, "resolve", 9, **identity)
    assert decision(api, desk, initial, SERVICE, resolve).status_code in (404, 409)
    done = accepted(decision(api, desk, replacement, SERVICE, resolve))
    assert done["value"]["revision"] == 10 and done["value"]["support"]["status"] == "resolved"
    closed = care(plan, first, "transfer", 10, assignee_id=initial["id"], **identity)
    assert decision(api, desk, owner, OWNER, closed).status_code == 409


@PG
@pytest.mark.parametrize("inspect", [check_aftercare, check_transfer])
def test_aftercare_postgres(pool, inspect):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snapshot, *_: plan.update(commission(api, base, owner, campaign, snapshot)))
    quote_journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), inspect)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_aftercare_withdrawal_sqlite(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        service = reader(api, owner, "viewer")
        grant(api, desk, owner, service, SERVICE)
        one = bind_form(api, owner, base, first, "service_follow_up")
        two = bind_form(api, owner, base, second, "offers")
        assert one["lead_id"] == two["lead_id"]
        orders = []
        for inquiry in (first, second):
            orders.append(win(api, owner, sales, base, plan, inquiry)["opportunity"]["order_id"])
            settle(api, owner, base, plan, inquiry, "confirm", 6, amount_vnd=2_150_000)
        assert orders[0] != orders[1]
        opening = dict(topic="usage", assignee_id=service["id"])
        wrong = care(plan, first, "open", 7, order_id=orders[1], **opening)
        assert decision(api, desk, owner, OWNER, wrong).status_code in (404, 409)
        # Marketing, quote permission and a different form's grant cannot authorize service.
        missing = care(plan, second, "open", 7, order_id=orders[1], **opening)
        assert not item(api, desk, owner, OWNER, second)["aftercare"]["service_allowed"]
        assert decision(api, desk, owner, OWNER, missing).status_code == 409
        cmd = care(plan, first, "open", 7, order_id=orders[0], **opening)
        ticket = accepted(decision(api, desk, owner, OWNER, cmd))["value"]["support"]
        resolve = care(plan, first, "resolve", 8, order_id=orders[0], ticket_id=ticket["id"])
        withdraw(api, owner, base, first, one, "service_follow_up")
        assert inbox(api, desk, service, SERVICE)["items"] == []
        assert decision(api, desk, service, SERVICE, resolve).status_code == 409
        assert decision(api, desk, owner, OWNER, cmd).status_code == 409
        assert item(api, desk, owner, OWNER, first)["value"]["support"] == ticket
        settle(api, owner, base, plan, second, "cancel", 7, reason="Đơn đã được hủy.")
        assert decision(api, desk, operator, ROUTE, care(plan, second, "nurture", 8)).status_code == 409

    sqlite_quotes(api, workforce, monkeypatch, inspect)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_cancelled_order_stops_service_and_ticket_replay(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        grant(api, desk, owner, alternate, SERVICE)
        bind_form(api, owner, base, first, "service_follow_up", "offers")
        order = win(api, owner, sales, base, plan, first)["opportunity"]["order_id"]
        settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
        request = care(plan, first, "open", 7, topic="warranty", assignee_id=alternate["id"], order_id=order)
        ticket = accepted(decision(api, desk, owner, OWNER, request))["value"]["support"]
        assert item(api, desk, alternate, SERVICE, first)["value"]["support"]["id"] == ticket["id"]
        cancelled = settle(api, owner, base, plan, first, "cancel", 8, reason="Khách đã hủy đơn.")
        assert cancelled["opportunity"]["order_id"] == order
        assert inbox(api, desk, alternate, SERVICE)["items"] == []
        assert decision(api, desk, owner, OWNER, request).status_code == 409
        resolve = care(plan, first, "resolve", 9, order_id=order, ticket_id=ticket["id"])
        assert decision(api, desk, alternate, SERVICE, resolve).status_code in (404, 409)
        assert decision(api, desk, operator, ROUTE, care(plan, first, "nurture", 9)).status_code == 409

    sqlite_quotes(api, workforce, monkeypatch, inspect)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_early_return_without_offers_after_quote_withdrawal(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        form = bind_form(api, owner, base, first, "newsletter")
        withdraw(api, owner, base, first, form, "quote_request")
        # Both are still in consultation. The second inquiry has no lead form at all.
        for inquiry in (first, second):
            reason = "Khách chưa đáp ứng số lượng tối thiểu."
            reject = transition(plan["id"], inquiry["entity_id"], "reject", 2, reason=reason)
            result = accepted(decision(api, desk, sales, SALES, reject))
            assert result["value"]["state"] == "rejected" and "opportunity" not in result["value"]
            returned = item(api, desk, operator, ROUTE, inquiry)["aftercare"]
            assert returned["return_reason"] == reason
            assert not returned["nurture_allowed"] and not returned["nurture_active"]
            assert decision(api, desk, operator, ROUTE, care(plan, inquiry, "nurture", 3)).status_code == 409

    sqlite_consultation(api, workforce, monkeypatch, inspect)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_transfer_preserves_ticket_without_reviving_old_service_grant(api, workforce, monkeypatch):
    sqlite_quotes(api, workforce, monkeypatch, check_transfer)
