"""V2-W03. Check consultation advice against current assignment, consent and price evidence."""
from uuid import uuid4

import pytest

from app import c3_assets
from c3_fixtures import withdraw
from campaign_planner_fixtures import CASES, facts
from knowledge_fixtures import accepted
from test_channel_editions import commission, lifecycle, sqlite_channel, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_lead_links import make_inquiries
from test_sales_journey_reliability import grant, transition
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture
CASE = CASES[0] | {"moq": "5"}
ROUTE, SALES = "marketing_operator", "sales_recipient"


def tiered_facts():
    rows = facts(CASE)
    rows[1]["price"]["tier_max"] = "10"
    return rows


def stocked_facts():
    return [*tiered_facts(), {"category": "availability", "wording": "available", "qualifiers": []}]


def stop_consent(api, owner, base, inquiry):
    """Withdraw only this RFQ's quote grant using the exact original form receipt."""
    scope = inquiry["value"]["landing_source"]
    url = base + "/campaigns/" + scope["campaign_id"] + "/rfq-links/" + inquiry["entity_id"]
    headers = owner["headers"]
    link = accepted(api.get(url, headers=headers))
    assert link["source_id"] == inquiry["id"]
    leads = base + "/clients/" + scope["client_id"] + "/leads"
    form = accepted(api.post(leads + "/forms", headers=headers, json={
        "key": link["form_key"], "synthetic": True, "brand_id": scope["brand_id"], "form": "Yêu cầu báo giá",
        "page": "/bao-gia", "name": "Lê An", "phone": "0900 000 681", "email": None,
        "need": "Tư vấn số lượng", "received_at": inquiry["recorded_at"],
        "consents": [{"purpose": "quote_request", "wording": "Đồng ý nhận báo giá"}],
    }))
    lead = leads + "/" + form["lead_id"]
    revision = accepted(api.get(lead, headers=headers))["revision"]
    return accepted(api.post(lead + "/withdrawals", headers=headers, json={
        "key": uuid4().hex, "form_id": form["form_id"], "expected_revision": revision, "purpose": "quote_request",
    }))


def stop_source(api, owner, base, inquiry):
    """Withdraw the restricted price evidence, without changing the RFQ or its original consent."""
    scope = inquiry["value"]["landing_source"]
    path = base + "/clients/" + scope["client_id"] + "/brands/" + scope["brand_id"] + "/knowledge"
    sources = accepted(api.get(path + "/revisions?kind=source", headers=owner["headers"]))
    price, = [s for s in sources if s["subject"] == "source-1"]
    assert price["visibility"] == "restricted" and price["state"] == "approved"
    return accepted(withdraw(api, owner, {"path": path}, price))


def consult(api, base, owner, buyer, other, doc, snap, plan, editor, inspect):
    def after_signoff(*_):
        view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
        request = {"kind": "landing", "expected_revision": view["revision"], "expected_plan_digest": plan["digest"],
                   "expected_groups": {group: view["asset_digests"][group] for group in ("copy", "seo")}}
        first, second = make_inquiries(api, owner, reader(api, owner, "admin"), plan, doc, request, quantity=3, expected_state="received")
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        operator, sales, alternate = (reader(api, owner, "viewer") for _ in range(3))
        for actor, role in ((operator, ROUTE), (sales, SALES), (alternate, SALES)):
            grant(api, desk, owner, actor, role)
        for inquiry in (first, second):
            assert inquiry["value"]["quantity"] == "3" and inquiry["value"]["missing"] == ["commercial_moq"]
            refer = transition(plan["id"], inquiry["entity_id"], "refer", 1, assignee_id=sales["id"])
            routed = accepted(api.post(desk + "/" + ROUTE + "/decisions", headers=operator["headers"], json=refer))
            assert routed["value"]["state"] == "consulting" and routed["value"]["revision"] == 2
        inspect(api, owner, operator, sales, alternate, base, plan, first, second)

    lifecycle(api, base, owner, buyer, other, doc, snap, plan, editor, observe=after_signoff)


def sqlite_consultation(api, workforce, monkeypatch, inspect):
    monkeypatch.setattr("campaign_planner_fixtures.facts", lambda _: stocked_facts())
    doc, snap, plan, editor, other, _ = sqlite_channel(api, workforce, monkeypatch, CASE)
    owner, buyer, _, base, *_ = workforce
    consult(api, base, owner, buyer, other, doc, snap, plan, editor, inspect)


def check_advice(api, owner, operator, sales, alternate, base, plan, first, second):
    root = base + "/campaigns/" + plan["campaign_id"]
    desk = root + "/business-desk"
    a, b = first["entity_id"], second["entity_id"]

    def read(actor, rid):
        return api.get(desk + "/" + SALES + "/rfqs/" + rid + "/advice", headers=actor["headers"])

    def advice(actor, rid, revision, state="ready"):
        data = accepted(read(actor, rid))
        assert (data["rfq_id"], data["revision"], data["state"]) == (rid, revision, state)
        assert all(secret not in str(data) for secret in ("PRIVATE_SYNTHETIC", "private locator", first["id"], second["id"], "0900 000 681"))
        if state == "ready":
            assert len(data["digest"]) == 64
        else:
            assert data["offer"] is None
        return data

    def post(actor, body):
        role = ROUTE if actor is operator else SALES
        return api.post(desk + "/" + role + "/decisions", headers=actor["headers"], json=body)

    def current(actor, rid):
        items = accepted(api.get(desk + "/" + SALES + "/inbox", headers=actor["headers"]))["items"]
        return next(i["value"] for i in items if i["value"]["id"] == rid)

    def cmd(rid, step, revision, **extra):
        return transition(plan["id"], rid, step, revision, **extra)

    for who in (operator, owner, alternate):
        assert read(who, a).status_code == 404
    assert read(sales, uuid4().hex).status_code == 404
    one = advice(sales, a, 2)
    two = advice(sales, b, 2)
    assert one["digest"] != two["digest"] and two == advice(sales, b, 2)
    questions = {q["key"]: q["text"] for q in two["questions"]}
    assert set(questions) == {"commercial_moq", "budget", "decision_maker"} and all(questions.values())
    assert two["offer"]["plan_digest"] == plan["digest"] and len(two["offer"]["source_digest"]) == 64
    assert "3 hộp" in two["offer"]["text"] and "5 hộp" in two["offer"]["text"]
    assert "no-store" in read(sales, b).headers["cache-control"]
    for invalid in ({"budget": 5000}, {"decision_maker": "Ai đó"}):
        assert post(sales, cmd(b, "consultation", 2, note="Rà lại điều kiện.", **invalid)).status_code == 422
    assert post(sales, cmd(b, "consultation", 2, note="Gọi 0900 000 681")).status_code == 409
    assert current(sales, b)["revision"] == 2

    # A consultation prepared while the grant was valid cannot be committed after withdrawal.
    note = cmd(a, "consultation", 2, note="Khách muốn hỏi thêm về số lượng.")
    stop_consent(api, owner, base, first)
    denied = advice(sales, a, 2, "blocked")
    assert not denied["questions"]
    assert post(sales, note | {"advice_digest": one["digest"]}).status_code == 409
    assert post(sales, note).status_code == 409
    assert current(sales, a)["revision"] == 2
    assert advice(sales, b, 2) == two
    refused = accepted(post(sales, cmd(a, "reject", 2, reason="Dừng theo yêu cầu của khách.")))
    assert refused["value"]["state"] == "rejected"

    # Another Sales member has a grant but cannot read or act until explicitly assigned.
    old = cmd(b, "consultation", 2, note="Cần xác nhận số lượng.", advice_digest=two["digest"])
    assert post(alternate, old).status_code == 404
    moved = accepted(post(operator, cmd(b, "reassign", 2, assignee_id=alternate["id"], reason="Đổi ca tư vấn.")))
    assert moved["value"]["state"] == "consulting"
    assert read(sales, b).status_code == post(sales, old).status_code == 404
    latest = advice(alternate, b, 3)
    update = cmd(b, "consultation", 3, note="Khách xác nhận đủ năm hộp.", quantity="5")
    assert post(alternate, update | {"advice_digest": two["digest"]}).status_code == 409
    confirmed = update | {"advice_digest": latest["digest"]}
    receipt = accepted(post(alternate, confirmed))
    assert accepted(post(alternate, confirmed)) == receipt
    ready = receipt["value"]
    assert ready["state"] == "awaiting_assignment" and ready["revision"] == 4
    assert ready["intake"] == second["value"]["intake"] and not ready["missing"]
    assert not ready["sales_accepted"] and not ready["quoted"]
    accepted(post(operator, cmd(b, "assign", 4, assignee_id=alternate["id"])))
    accepted(post(alternate, cmd(b, "accept", 5, reason="Đã đối chiếu yêu cầu cập nhật.")))
    valid = advice(alternate, b, 6)
    assert {q["key"] for q in valid["questions"]} == {"budget", "decision_maker"}
    assert valid["offer"]["text"] and valid["offer"]["plan_digest"] == plan["digest"]

    # A separate RFQ can be quoted while its source is valid. An unrelated Sandbox
    # RFQ has no Desk assignment. It cannot bypass mandatory independent review.
    def qualified(quantity=5):
        src = second["value"]["landing_source"]
        path = base + "/deliverables/" + src["document_id"] + "/studio/production/" + src["package_id"]
        visit = accepted(api.post(path + "/visits", headers=owner["headers"], json={"request_id": uuid4().hex}))
        answers = {k: quantity if k in ("box_count", "quantity") else v for k, v in second["value"]["intake"]["answers"].items()}
        event = accepted(api.post(path + "/submissions", headers=owner["headers"], json={
            "request_id": uuid4().hex, "visit_id": visit["entity_id"], "contract_digest": src["intake_contract_digest"],
            "consent": True, "answers": answers,
        }))
        assert event["value"]["state"] == "qualified" and event["value"]["landing_source"] == src
        return event["entity_id"]

    c, d = qualified(), qualified()
    assert len({a, b, c, d}) == 4
    accepted(post(operator, cmd(c, "assign", 1, assignee_id=alternate["id"])))
    accepted(post(alternate, cmd(c, "accept", 2, reason="Đã kiểm tra đủ năm hộp.")))
    offer = advice(alternate, c, 3)
    assert post(alternate, cmd(c, "quote", 3, advice_digest=offer["digest"])).status_code == 409
    grant(api, desk, owner, owner, "business_owner")
    draft = accepted(post(alternate, cmd(c, "draft", 3, kind="quotation")))
    version = draft["value"]["opportunity"]["versions"][0]
    quote_c = cmd(c, "approve", 4, kind="quotation", quote_digest=version["digest"])

    def approve():
        return accepted(api.post(desk + "/business_owner/decisions", headers=owner["headers"], json=quote_c))

    quoted = approve()
    assert quoted["value"]["state"] == "quoted" and quoted["value"]["revision"] == 5
    assert approve() == quoted
    order_c = cmd(c, "win", 5, kind="quotation", quote_digest=version["digest"], reason="Khách chấp thuận.")

    def sandbox(body):
        return api.post(root + "/sandbox/commands", headers=owner["headers"], json=body)

    accepted(sandbox(cmd(d, "assign", 1, assignee_id=owner["id"])))
    accepted(sandbox(cmd(d, "accept", 2, reason="Đủ dữ liệu báo giá thử.")))
    quote_d = cmd(d, "quote", 3)

    # Neither route may apply the approved 5–10 box price to an 11-box request.
    e, f = qualified(11), qualified(11)
    accepted(post(operator, cmd(e, "assign", 1, assignee_id=alternate["id"])))
    accepted(post(alternate, cmd(e, "accept", 2, reason="Cần kiểm tra bậc giá.")))
    advice(alternate, e, 3, "source_unavailable")
    assert post(alternate, cmd(e, "quote", 3)).status_code == 409
    accepted(sandbox(cmd(f, "assign", 1, assignee_id=owner["id"])))
    accepted(sandbox(cmd(f, "accept", 2, reason="Kiểm tra bậc giá.")))
    assert sandbox(cmd(f, "quote", 3)).status_code == 409

    # A lost price source blocks both new quotes and orders against a prior quote.
    quote = cmd(b, "quote", 6)
    stop_source(api, owner, base, second)
    advice(alternate, b, 6, "source_unavailable")
    assert post(alternate, quote | {"advice_digest": valid["digest"]}).status_code == 409
    assert post(alternate, quote).status_code == 409
    assert post(alternate, order_c).status_code == 409
    assert approve() == quoted
    assert sandbox(quote_d).status_code == 409
    unchanged = current(alternate, b)
    assert unchanged["revision"] == 6 and unchanged["state"] == "accepted" and not unchanged["quoted"]
    assert current(alternate, c) == quoted["value"]
    snapshot = accepted(api.get(root + "/sandbox", headers=owner["headers"]))
    row = next(v for v in snapshot["leads"] if v["id"] == d)
    assert row["state"] == "accepted" and row["revision"] == 3 and not row["quoted"]
    report = snapshot["report"]
    assert (report["rfqs"], report["sales_accepted"], report["quotations"]) == (6, 5, 1)
    assert report["orders"] == report["confirmed_revenue_vnd"] == 0


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_current_consultation_and_source_loss_sqlite(api, workforce, monkeypatch):
    sqlite_consultation(api, workforce, monkeypatch, check_advice)


@PG
def test_current_consultation_and_source_loss_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snapshot, *_: plan.update(commission(api, base, owner, campaign, snapshot)))
    consult(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), check_advice)
