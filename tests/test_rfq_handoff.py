"""V2-W02: the same synthetic visitor can submit two different buyers' quote requests."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app import c3_assets
from campaign_planner_fixtures import CASES, facts
from knowledge_fixtures import accepted
from scripts.pilot_chain import assess_chain, demo_record, sales_reference
from test_channel_editions import commission, lifecycle, workforce as workforce_fixture
from test_claim_desk import reader
from test_moc_rfq_studio import prepare_moc_landing
from test_registry import PG, pool as pool_fixture
from test_rfq_lead_links import make_inquiries
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def check_handoff(api, owner, reviewer, base, plan, doc, request):
    first, second = make_inquiries(api, owner, reviewer, plan, doc, request)
    a, b = first["entity_id"], second["entity_id"]
    src = first["value"]["landing_source"]
    campaign = base + "/campaigns/" + plan["campaign_id"]
    desk, links, sandbox = (campaign + path for path in ("/business-desk", "/rfq-links", "/sandbox"))
    leads = base + "/clients/" + src["client_id"] + "/leads"
    phones = ("0900 000 681", "0900 000 682")
    route, sales = "marketing_operator", "sales_recipient"

    def get(path, actor=owner):
        return accepted(api.get(path, headers=actor["headers"]))

    def post(path, actor, body):
        return api.post(path, headers=actor["headers"], json=body)

    def twice(path, actor, body):
        receipt = accepted(post(path, actor, body))
        assert accepted(post(path, actor, body)) == receipt
        return receipt

    # A single signed-in operator on one synthetic landing page. Visits are attribution, not identity.
    initial = get(sandbox)
    assert len(initial["sessions"]) == 2 and len({v["visitor"] for v in initial["sessions"]}) == 1
    assert {v["id"] for v in initial["sessions"]} == {r["value"]["session_id"] for r in (first, second)}
    assert initial["report"]["rfqs"] == 2 and get(leads)["total"] == 0

    def bind(event, phone, wrong):
        url = links + "/" + event["entity_id"]
        current = get(url)
        assert current["source_id"] == event["id"] and current["state"] == "separate"
        form = dict(key=current["form_key"], synthetic=True, brand_id=src["brand_id"], form="Báo giá", page="/bao-gia",
                    name="Lê An", phone=phone, email=None, received_at=event["recorded_at"], need="Hỏi giá vật liệu",
                    consents=[{"purpose": "quote_request", "wording": "Đồng ý nhận báo giá"}])
        contact = twice(leads + "/forms", owner, form)
        assert not contact["joined"] and not contact["candidates"]
        assert post(leads + "/forms", owner, form | {"phone": wrong}).status_code == 409
        lead = get(leads + "/" + contact["lead_id"])
        check = get(url)
        assert check["candidate"] == {"lead_id": lead["id"], "lead_revision": lead["revision"], "form_id": contact["form_id"]}
        assert check["contact_fields"] == ["phone"] and phone not in str(check)
        data = dict(key=uuid4().hex, synthetic=True, phone=phone, expected_revision=current["revision"], source_id=event["id"],
                    rfq_revision=current["rfq_revision"], lead_revision=lead["revision"], lead_id=lead["id"], form_id=contact["form_id"])
        proposal = twice(url + "/proposals", owner, data)
        decision = dict(key=uuid4().hex, synthetic=True, decision="approve", expected_revision=proposal["revision"],
                        proposal_id=proposal["proposal"]["id"], expected_digest=proposal["digest"], phone=phone)
        assert post(url + "/decisions", reviewer, decision | {"phone": wrong}).status_code == 409
        approval = twice(url + "/decisions", reviewer, decision)
        assert approval["state"] == "approved" and get(url)["lead_id"] == lead["id"]
        return lead["id"], contact["form_id"], decision, approval

    left = bind(first, phones[0], phones[1])
    right = bind(second, phones[1], phones[0])
    assert left[0] != right[0] and left[1] != right[1] and get(leads)["total"] == 2

    def linked(contact):
        return [r["rfq_id"] for r in get(links + "?lead_id=" + contact[0])["rfqs"]]

    assert linked(left) == [a] and linked(right) == [b]
    operator, new = (reader(api, owner, "viewer") for _ in range(2))
    old = reader(api, owner, "admin")
    for actor, role in ((operator, route), (old, sales), (new, sales)):
        accepted(post(desk + "/grants", owner, dict(key=uuid4().hex, subject=actor["id"], role=role, enabled=True, expected_revision=0)))
        if actor is not old:
            assert api.get(links + "/" + a, headers=actor["headers"]).status_code == 404

    def visible(actor, role=sales):
        inbox = get(desk + "/" + role + "/inbox", actor)
        assert all(token not in str(inbox) for token in (*phones, "Lê An", left[0], right[0], left[1], right[1], first["id"], second["id"]))
        return {i["value"]["id"]: i["value"] for i in inbox["items"] if i["entity"] == "leads"}

    def command(rid, step, revision, **extra):
        return dict(kind="sales", step=step, request_id=uuid4().hex, plan_id=plan["id"], rfq_id=rid,
                    expected_revision=revision, occurred_at=datetime.now(timezone.utc).isoformat(), **extra)

    routing, receiving = (desk + "/" + role + "/decisions" for role in (route, sales))
    assert not visible(old) and not visible(new)
    due = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    assign = command(a, "assign", 1, assignee_id=old["id"])
    assert post(routing, operator, assign | {"response_due_at": assign["occurred_at"]}).status_code == 409
    assert post(routing, operator, assign | {"response_due_at": "2027-12-31T19:00:00"}).status_code == 422
    twice(routing, operator, assign | {"response_due_at": due})
    assert post(routing, operator, assign).status_code == 409
    twice(routing, operator, command(b, "assign", 1, assignee_id=old["id"]))
    assert set(visible(old)) == {a, b}
    stale = command(a, "accept", 2, reason="Đã đối chiếu yêu cầu")
    moved = twice(routing, operator, command(a, "reassign", 2, assignee_id=new["id"], reason="Đổi ca"))
    assert moved["value"]["revision"] == 3 and moved["value"]["response_due_at"] == due
    assert set(visible(old)) == {b} and set(visible(new)) == {a}
    take = command(a, "accept", 3, reason="Đã kiểm tra đủ dữ liệu")
    for body in (stale, take):
        assert post(receiving, old, body).status_code == 404
    assert post(receiving, new, stale).status_code == 409
    # Even a former assignee with administrative rights must not use Sandbox to accept for another person.
    assert post(sandbox + "/commands", old, take).status_code == 409
    assert post(receiving, new, take | {"response_due_at": due}).status_code == 409
    receipt = twice(receiving, new, take)
    assert receipt["actor"] == new["id"] and receipt["value"]["state"] == "accepted"
    # Accepting an RFQ supplies the assignment, never proof that the guide was used.
    ref = sales_reference(receipt)
    assert ref == dict(rfq_id=a, recipient=new["id"], rfq_revision=4,
                       campaign_id=plan["campaign_id"], rfq_receipt=receipt["id"])
    with pytest.raises(ValueError):
        sales_reference(moved)
    with pytest.raises(ValueError):
        sales_reference(dict(receipt, actor=old["id"]))
    chain = demo_record(sales=ref)
    assert assess_chain(chain)["complete"]
    del chain["editions"][0]["use"]
    assert not assess_chain(chain)["complete"]
    assert post(receiving, new, take | {"reason": "Lý do khác"}).status_code == 409
    assert visible(operator, route)[a]["feedback"][-1]["text"] == take["reason"]
    assert linked(left) == [a] and linked(right) == [b]

    def withdraw(contact, rid, who, step, revision):
        lead, form, decision, approval = contact
        url = links + "/" + rid
        path = leads + "/" + lead
        assert get(url)["state"] == "approved"
        before = visible(who)[rid]
        assert before["revision"] == revision and before["assignee_id"] == who["id"]
        pending = command(rid, step, revision, **({"reason": "Đã xem thông tin"} if step == "accept" else {}))
        twice(path + "/withdrawals", owner, dict(key=uuid4().hex, expected_revision=get(path)["revision"],
                                               form_id=form, purpose="quote_request"))
        # Replaying a historical approval must never restore permission.
        assert accepted(post(url + "/decisions", reviewer, decision)) == approval
        status = get(url)
        assert status["state"] == "suspended" and status["reason"] == "no_quote_permission"
        assert not linked(contact) and not get(path)["consents"]
        assert post(receiving, who, pending).status_code == 409
        assert post(sandbox + "/commands", owner, pending | {"request_id": uuid4().hex}).status_code == 409
        assert visible(who)[rid]["revision"] == revision
        for actor, role in ((who, sales), (operator, route)):
            inbox = get(desk + "/" + role + "/inbox", actor)
            card = next(item for item in inbox["items"] if item["value"]["id"] == rid)
            assert card["quote_blocked"] and card["identity_review"]["reason"] == "no_quote_permission"
            assert rid not in {item["rfq_id"] for item in inbox["sales_queue"]["entries"]}

    withdraw(left, a, new, "quote", 4)
    assert linked(right) == [b] and get(links + "/" + b)["state"] == "approved"
    withdraw(right, b, old, "accept", 2)
    result = get(sandbox)["report"]
    assert (result["visitors"], result["sessions"], result["rfqs"], result["sales_accepted"]) == (1, 2, 2, 1)
    assert result["quotations"] == result["orders"] == result["confirmed_revenue_vnd"] == 0
    assert get(leads)["total"] == 2
    refusal = twice(receiving, old, command(b, "reject", 2, reason="Đã rút đồng ý báo giá"))
    assert refusal["value"]["state"] == "rejected" and not visible(operator, route)[b]["sales_accepted"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_shared_visitor_and_sales_handoff_sqlite(api, workforce, monkeypatch):
    owner, _, _, base, *_ = workforce
    doc, plan, reviewer, request = prepare_moc_landing(api, workforce, monkeypatch)
    check_handoff(api, owner, reviewer, base, plan, doc, request)


@PG
def test_shared_visitor_and_sales_handoff_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=facts(CASES[0]),
                                before_queue=lambda snapshot, *_: plan.update(commission(api, base, owner, campaign, snapshot)))

    def after_signoff(*_):
        view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
        request = {"kind": "landing", "expected_revision": view["revision"], "expected_plan_digest": plan["digest"],
                   "expected_groups": {group: view["asset_digests"][group] for group in ("copy", "seo")}}
        check_handoff(api, owner, reader(api, owner, "admin"), base, plan, doc, request)

    lifecycle(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), observe=after_signoff)
