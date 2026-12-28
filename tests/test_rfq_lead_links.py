"""WF-01: two visits by one operator, two distinct synthetic requests for a quote."""
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from agency_fixtures import create
from test_campaign_role_desk import change_fixture_membership
from app import c3_assets
from campaign_planner_fixtures import CASES, facts
from knowledge_fixtures import accepted
from test_channel_editions import commission, lifecycle, workforce as workforce_fixture
from test_claim_desk import reader
from test_moc_rfq_studio import prepare_moc_landing
from test_registry import PG, pool as pool_fixture
from test_studio_postgres import agency_draft


pool, workforce = pool_fixture, workforce_fixture


def make_inquiries(api, owner, reviewer, plan, doc, request, *, quantity=8, expected_state="qualified"):
    assert owner["id"] != reviewer["id"]
    production = doc + "/studio/production"
    package = accepted(api.post(production, headers=owner["headers"],
                                json=request | {"expected_version": 0, "landing_layout": "quick"}))
    path = production + "/" + package["id"]
    accepted(api.post(path + "/approve", headers=reviewer["headers"], json={
        "expected_digest": package["digest"], "note": "Đã kiểm tra biểu mẫu báo giá và mục đích liên hệ."}))
    contract = package["master"]["intake_contract"]
    selected = {"box_count": quantity, "quantity": quantity, "destination": "north", "need_date": "2"}
    answers = {field["id"]: selected[field["id"]] for field in contract["fields"]}

    def submit():
        visit = accepted(api.post(path + "/visits", headers=owner["headers"], json={"request_id": uuid4().hex}))
        form = {"request_id": uuid4().hex, "visit_id": visit["entity_id"], "contract_digest": contract["digest"],
                "consent": True, "answers": answers}
        event = accepted(api.post(path + "/submissions", headers=owner["headers"], json=form))
        assert accepted(api.post(path + "/submissions", headers=owner["headers"], json=form)) == event
        value = event["value"]
        assert event["kind"] == "rfq" and value["state"] == expected_state
        assert value["session_id"] == visit["entity_id"] and value["id"] == event["entity_id"]
        assert value["landing_source"] == visit["value"]["landing_source"]
        assert value["landing_digest"] == package["digest"] and value["landing_source"]["plan_digest"] == plan["digest"]
        assert value["intake"]["consent"] == {"purpose": "quote_request", "granted": True}
        assert value["intake"]["answers"] == answers
        return event

    first, second = submit(), submit()
    assert first["entity_id"] != second["entity_id"] and first["id"] != second["id"]
    assert first["value"]["session_id"] != second["value"]["session_id"]
    assert first["value"]["landing_source"] == second["value"]["landing_source"]
    return first, second


def two_inquiries(api, owner, reviewer, buyer, base, plan, doc, request):
    first, second = make_inquiries(api, owner, reviewer, plan, doc, request)
    walk(api, owner, reviewer, buyer, base, plan, first, second)
    return first["id"], second["id"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_two_landing_rfqs_and_lead_identity_sqlite(api, workforce, monkeypatch):
    owner, buyer, _, base, *_ = workforce
    doc, plan, reviewer, request = prepare_moc_landing(api, workforce, monkeypatch)
    two_inquiries(api, owner, reviewer, buyer, base, plan, doc, request)


@PG
def test_two_landing_rfqs_and_lead_identity_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=facts(CASES[0]),
                                before_queue=lambda snapshot, *_: plan.update(commission(api, base, owner, campaign, snapshot)))
    editor = reader(api, owner, "editor")

    def after_signoff(*_):
        # lifecycle edits the document again after this callback. Use the signed revision while current.
        view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
        request = {"kind": "landing", "expected_revision": view["revision"], "expected_plan_digest": plan["digest"],
                   "expected_groups": {group: view["asset_digests"][group] for group in ("copy", "seo")}}
        sources = two_inquiries(api, owner, reader(api, owner, "admin"), buyer, base, plan, doc, request)
        records = pool.owner.execute("SELECT visibility, key, result FROM knowledge_commands WHERE tenant_id=%s "
                                     "AND operation IN ('lead_form', 'rfq_lead_link')", (owner["tenant"],)).fetchall()
        assert any(v == "restricted" for v, *_ in records) and any(v == "internal" for v, *_ in records)
        for visibility, key, value in records:
            if visibility != "restricted":
                assert all(source not in str((key, value)) for source in sources)
            else:
                assert all(plain not in str((key, value)) for plain in ("0900 000 678", "900.000.678", "84900000678", "Trần Mai"))

    lifecycle(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, editor, observe=after_signoff)


def walk(api, owner, reviewer, buyer, base, plan, first, second):
    """Two independent grants and decisions, one lead, no contact propagated to the Sales inbox."""
    src = first["value"]["landing_source"]
    brand, client = src["brand_id"], src["client_id"]
    leads = base + "/clients/" + client + "/leads"
    campaign = base + "/campaigns/" + plan["campaign_id"]
    links, desk = campaign + "/rfq-links", campaign + "/business-desk"
    phone, alternate = "0900 000 678", "+84 (0) 900.000.678"

    def post(path, who, **body):
        return api.post(path, headers=who["headers"], json={"key": uuid4().hex} | body)

    def get(path, who=owner):
        return accepted(api.get(path, headers=who["headers"]))

    def url(event):
        return links + "/" + event["entity_id"]

    def record(number, **options):
        return accepted(post(leads + "/forms", owner, **(dict(
            synthetic=True, brand_id=brand, form="Phiếu tư vấn", page="/bao-gia", received_at=first["recorded_at"],
            name="Trần Mai", phone=number, email=None, need="Hỏi báo giá sản phẩm mẫu",
            consents=[{"purpose": "quote_request", "wording": "Đồng ý nhận báo giá"},
                      {"purpose": "newsletter", "wording": "Nhận tin"}]) | options)))

    assert [get(url(r))["state"] for r in (first, second)] == ["separate", "separate"]
    assert not get(leads)["leads"]
    viewer = reader(api, owner, "viewer")
    accepted(post(desk + "/grants", owner, subject=viewer["id"], role="marketing_operator", expected_revision=0, enabled=True))
    inbox = desk + "/marketing_operator/inbox"
    saved = get(inbox, viewer)["items"]
    assert len(saved) == 2
    for who in (viewer, buyer):
        assert api.get(url(first), headers=who["headers"]).status_code == 404
    key_a, key_b = get(url(first))["form_key"], get(url(second))["form_key"]
    assert key_a != key_b and all(r["id"] not in k for k in (key_a, key_b) for r in (first, second))
    a, b = record(phone, key=key_a), record(alternate, key=key_b)
    assert a["lead_id"] == b["lead_id"] and a["form_id"] != b["form_id"]
    lead = leads + "/" + a["lead_id"]
    reverse = links + "?lead_id=" + a["lead_id"]

    def link_ids():
        return sorted(item["rfq_id"] for item in get(reverse)["rfqs"])

    def propose(rfq, form, **changes):
        return dict(synthetic=True, key=uuid4().hex, expected_revision=get(url(rfq))["revision"], source_id=rfq["id"],
                    rfq_revision=get(url(rfq))["rfq_revision"], lead_revision=get(lead)["revision"], lead_id=a["lead_id"],
                    form_id=form["form_id"], phone=phone) | changes

    def decide(receipt, decision="approve"):
        return dict(synthetic=True, key=uuid4().hex, proposal_id=receipt["proposal"]["id"], expected_digest=receipt["digest"],
                    decision=decision, expected_revision=receipt["revision"]) | ({"phone": alternate} if decision == "approve" else {})

    one, two = url(first), url(second)
    start, finish = one + "/proposals", one + "/decisions"
    data = propose(first, a)
    assert link_ids() == []
    assert post(start, owner, **propose(first, b)).status_code == 409
    assert post(two + "/proposals", owner, **propose(second, a)).status_code == 409
    assert post(start, viewer, **data).status_code in (403, 404)
    for wrong in (dict(source_id=second["id"]), dict(rfq_revision=9), dict(lead_revision=1), dict(phone="0900000543")):
        assert post(start, owner, **(data | wrong)).status_code == 409
    assert post(start, owner, **(data | {"form_id": str(uuid4())})).status_code == 404
    assert post(start, owner, **(data | {"lead_id": str(uuid4())})).status_code == 404
    assert post(start, owner, **(data | {"source_id": str(uuid4())})).status_code == 409
    assert post(start, owner, **(data | {"synthetic": False})).status_code == 422
    pending = accepted(post(start, owner, **data))
    assert pending["state"] == "pending" and not link_ids()
    assert post(finish, viewer, **decide(pending)).status_code in (403, 404)
    assert post(two + "/decisions", reviewer, **(decide(pending) | {"expected_revision": 1})).status_code == 409
    assert get(one)["proposal"] == pending["proposal"]
    assert accepted(post(start, owner, **data)) == pending
    assert post(start, owner, **(data | {"phone": "0900000543"})).status_code == 409
    assert post(two + "/proposals", owner, **propose(second, a)).status_code == 409
    decision = decide(pending)
    assert post(finish, owner, **decision).status_code == 403
    for wrong in (dict(proposal_id=str(uuid4())), dict(proposal_id=second["id"]), dict(expected_digest="0" * 64), dict(phone="0900000543")):
        assert post(finish, reviewer, **(decision | wrong)).status_code == 409
    approved = accepted(post(finish, reviewer, **decision))
    assert approved["state"] == "approved" and approved["actor"] != pending["actor"]
    assert accepted(post(finish, reviewer, **decision)) == approved
    assert post(finish, reviewer, **decide(pending)).status_code == 409
    assert link_ids() == [first["entity_id"]]
    pending2 = accepted(post(two + "/proposals", owner, **propose(second, b)))
    approved2 = accepted(post(two + "/decisions", reviewer, **decide(pending2)))
    assert link_ids() == sorted([first["entity_id"], second["entity_id"]])
    assert get(inbox, viewer)["items"] == saved
    assert get(one)["lead_id"] == get(two)["lead_id"] == a["lead_id"]
    for receipt in (pending, approved, approved2, get(one), get(two), get(reverse)):
        assert all(v not in str(receipt) for v in (phone, alternate, "84900000678", "Trần Mai"))
    assert api.get(reverse, headers=viewer["headers"]).status_code == 404

    # A commercial approval remains a separate boundary, bound to this customer's exact SOW revision.
    sows = base + "/commercial/sows"
    sow = accepted(api.post(sows, headers=owner["headers"], json=dict(client_id=client, title="Báo giá vật liệu",
        scope="Cung cấp gạch theo yêu cầu mẫu", price_amount="12000000", currency="VND", request_key=uuid4().hex)))
    accepted(post(lead + "/scope", owner, expected_revision=get(lead)["revision"], sow_id=sow["id"]))
    sow_url = sows + "/" + sow["id"]
    term = sow["revisions"][-1]
    sign = dict(revision=term["revision"], digest=term["digest"])
    accepted(api.post(sow_url + "/signoffs", headers=buyer["headers"], json=sign))
    assert get(lead)["state"] == "signed"
    accepted(api.post(sow_url + "/revisions", headers=owner["headers"], json={
        "base_revision": term["revision"], "scope": term["scope"], "price_amount": "13000000", "currency": "VND", "reason": "Tăng số lượng"}))
    assert get(lead)["state"] == "signoff_needed" and len(link_ids()) == 2
    assert api.post(sow_url + "/signoffs", headers=buyer["headers"], json=sign).status_code == 409

    def withdraw(purpose):
        accepted(post(lead + "/withdrawals", owner, expected_revision=get(lead)["revision"], form_id=a["form_id"], purpose=purpose))

    withdraw("newsletter")
    assert len(link_ids()) == 2
    withdraw("quote_request")
    assert get(one)["reason"] == "no_quote_permission" and link_ids() == [second["entity_id"]]
    assert accepted(post(finish, reviewer, **decision)) == approved
    assert get(one)["state"] == "suspended"
    # No campaign assignment exists yet. The consent gate must also protect pure sandbox routing.
    assert api.post(campaign + "/sandbox/commands", headers=owner["headers"], json={
        "kind": "sales", "step": "assign", "plan_id": plan["id"], "rfq_id": first["entity_id"],
        "assignee_id": owner["id"], "expected_revision": 1, "request_id": uuid4().hex,
        "occurred_at": datetime.now(timezone.utc).isoformat()}).status_code == 409
    accepted(post(finish, owner, **decide(approved, "revoke")))
    assert post(start, owner, **propose(first, a)).status_code == 409

    # A mistaken split and rejoin never revives a previous decision on the moved form.
    move = accepted(post(lead + "/placements", owner, expected_revision=get(lead)["revision"], form_id=b["form_id"],
                         to_lead=None, reason="Kiểm lại cùng tên"))
    assert get(two)["state"] == "suspended" and not link_ids()
    other = leads + "/" + move["lead_id"]
    accepted(post(other + "/placements", owner, expected_revision=get(other)["revision"], form_id=b["form_id"],
                  to_lead=a["lead_id"], expected_target_revision=get(lead)["revision"], reason="Đã kiểm lại"))
    assert get(two)["reason"] == "placement_changed" and not link_ids()
    accepted(post(two + "/decisions", owner, **decide(approved2, "revoke")))
    replacement = accepted(post(two + "/proposals", reviewer, **propose(second, b)))
    change_fixture_membership(api, owner["tenant"], reviewer["id"], "editor")
    assert post(two + "/decisions", owner, **decide(replacement)).status_code == 409
    assert post(finish, reviewer, **decision).status_code == 404
    accepted(post(two + "/decisions", owner, **decide(replacement, "reject")))
    assert get(two)["state"] == "rejected" and not link_ids()

    # A second brand of this client cannot provide a contact for this campaign.
    foreign = create(api, base + "/brands", owner, {"name": "Second brand", "client_id": client})["id"]
    wrong = record(phone, brand_id=foreign)
    assert post(start, owner, **propose(first, wrong)).status_code == 404
    foreign_client = create(api, base + "/clients", owner, {"name": "Other synthetic customer"})["id"]
    brand_b = create(api, base + "/brands", owner, {"name": "Other brand", "client_id": foreign_client})["id"]
    other_form = accepted(post(leads.replace(client, foreign_client) + "/forms", owner, synthetic=True, brand_id=brand_b, form="Test",
                               page="/quote", received_at=first["recorded_at"], name="Trần Mai", phone=phone, email=None, need="Báo giá",
                               consents=[{"purpose": "quote_request", "wording": "Đồng ý nhận báo giá"}]))
    for bad in (dict(lead_id=other_form["lead_id"]), dict(form_id=other_form["form_id"])):
        assert post(start, owner, **propose(first, a, **bad)).status_code == 404
    assert api.get(links + "?lead_id=" + other_form["lead_id"], headers=owner["headers"]).status_code == 404
    for old, now in zip(saved, get(inbox, viewer)["items"], strict=True):
        expected = old
        if old["value"]["id"] == first["entity_id"]:
            expected = {**old, "quote_blocked": True, "identity_review": {"decision": "keep_separate", "reason": "no_quote_permission"}}
        assert now == expected

    # A real routing change supersedes an unreviewed proposal. A cancellation stops even an approved link.
    next_admin = reader(api, owner, "admin")
    sales = reader(api, owner, "viewer")
    accepted(post(desk + "/grants", owner, subject=sales["id"], role="sales_recipient", expected_revision=0, enabled=True))

    def route(step, revision, **kwargs):
        accepted(api.post(desk + "/marketing_operator/decisions", headers=viewer["headers"], json={
            "kind": "sales", "step": step, "plan_id": plan["id"], "rfq_id": second["entity_id"], "request_id": uuid4().hex,
            "expected_revision": revision, "occurred_at": datetime.now(timezone.utc).isoformat(), **kwargs}))

    stale = accepted(post(two + "/proposals", owner, **propose(second, b)))
    route("assign", 1, assignee_id=sales["id"])
    assert get(two)["reason"] == "revision_changed"
    assert post(two + "/decisions", next_admin, **decide(stale)).status_code == 409
    accepted(post(two + "/decisions", next_admin, **decide(stale, "reject")))
    current = accepted(post(two + "/proposals", owner, **propose(second, b)))
    accepted(post(two + "/decisions", next_admin, **decide(current)))
    assert link_ids() == [second["entity_id"]]
    assert api.get(two, headers=sales["headers"]).status_code == 404
    route("cancel", 2, reason="Đã rút yêu cầu báo giá")
    assert get(two)["reason"] == "inactive_request" and get(two)["state"] == "suspended" and not link_ids()
    assert "form_key" not in get(two)

    # Copying session and product details cannot turn a manual entry into a landing receipt.
    v = first["value"]
    manual = accepted(api.post(campaign + "/sandbox/commands", headers=owner["headers"], json=dict(
        kind="rfq", request_id=uuid4().hex, rfq_id=uuid4().hex, plan_id=plan["id"], occurred_at=datetime.now(timezone.utc).isoformat(),
        **{k: v[k] for k in ("product_id", "unit", "quantity", "location", "required_date", "contact_purpose", "session_id")})))
    assert manual["origin"] == "manual" and manual["value"]["state"] == "qualified"
    form = record(phone)
    unverified = get(url(manual))
    assert unverified["reason"] == "unverified_source" and "form_key" not in unverified
    assert post(url(manual) + "/proposals", owner, **propose(manual, form)).status_code == 409
    assert not link_ids()
