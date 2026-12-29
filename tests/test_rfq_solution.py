"""V2-R03: verify conditional Sales drafts against the assigned RFQ, buyer consent and approved terms."""
import re
from uuid import uuid4

import pytest

from app import c3_assets
from knowledge_fixtures import accepted
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_consultation import ROUTE, SALES, consult, sqlite_consultation, stocked_facts, stop_consent, stop_source, tiered_facts
from test_rfq_quotes import OWNER, quote_journey, sqlite_quotes
from test_sales_journey_reliability import grant, transition
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def read_advice(api, desk, actor, rid):
    return api.get(f"{desk}/{SALES}/rfqs/{rid}/advice", headers=actor["headers"])


def ready(api, desk, actor, rid, mode):
    response = read_advice(api, desk, actor, rid)
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    assert data["state"] == "ready" and data["rfq_id"] == rid and re.fullmatch("[0-9a-f]{64}", data["digest"])
    draft = data["draft"]
    assert set(draft) == {"mode", "requested_quantity", "candidate_quantity", "unit_label", "script", "checks",
                          "price_claim_digest", "estimate", "fact"}
    assert draft["mode"] == mode and draft["unit_label"] == "hộp"
    assert draft["fact"]["wording"] == "Lớp mặt phủ veneer."
    assert draft["fact"]["qualifiers"] == ["Dùng trong nhà."]
    assert re.fullmatch("[0-9a-f]{64}", draft["fact"]["claim_digest"])
    assert draft["script"].strip() and draft["checks"] and all(step.strip() for step in draft["checks"])
    assert re.fullmatch("[0-9a-f]{64}", draft["price_claim_digest"])
    assert all(marker not in str(data) for marker in ("PRIVATE_SYNTHETIC", "private locator", "0900 000 681", actor["email"]))
    for q in data["questions"]:
        assert set(q) == {"key", "text", "required"}
        assert q["required"] is (q["key"] not in {"budget", "decision_maker"})
    assert {q["key"] for q in data["questions"] if not q["required"]} == {"budget", "decision_maker"}
    return data


def unavailable(api, desk, actor, rid, state):
    data = accepted(read_advice(api, desk, actor, rid))
    assert data["state"] == state and data["offer"] is None
    assert data.get("draft") is None and data.get("digest") is None
    if state == "blocked":
        assert not data["questions"]
    else:
        assert data["questions"]
    assert not any(k in str(data) for k in ("2150000", "430000", "0900 000 681", "price_claim_digest", "PRIVATE_SYNTHETIC"))


def assert_estimate(draft, stock):
    assert draft["requested_quantity"] == "5" and draft["candidate_quantity"] is None
    estimate = draft["estimate"]
    assert set(estimate) == {"amount_vnd", "conditions", "valid_until", "stock_verified", "stock_basis"}
    assert estimate["amount_vnd"] == 5 * 430_000 and estimate["stock_verified"] is stock
    assert "Xác nhận số lượng trước khi đặt." in estimate["conditions"]
    if stock:
        assert re.fullmatch("[0-9a-f]{64}", estimate["stock_basis"]["claim_digest"])
        assert estimate["stock_basis"]["observed_at"]
    else:
        assert estimate["stock_basis"] is None


def check_solution(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    a, b = first["entity_id"], second["entity_id"]
    grant(api, desk, owner, owner, OWNER)

    def act(who, role, rid, step, revision, **fields):
        data = transition(plan["id"], rid, step, revision, **fields)
        return api.post(f"{desk}/{role}/decisions", headers=who["headers"], json=data)

    for actor in (operator, alternate, owner):
        assert read_advice(api, desk, actor, a).status_code == 404
    left = ready(api, desk, sales, a, "adjust_quantity")
    right = ready(api, desk, sales, b, "adjust_quantity")
    assert left["digest"] != right["digest"]
    assert ready(api, desk, sales, a, "adjust_quantity") == left
    assert left["offer"]["source_digest"] == first["value"]["landing_digest"]
    assert left["offer"]["plan_digest"] == plan["digest"]
    assert [q["key"] for q in left["questions"] if q["required"]] == ["commercial_moq"]
    draft = left["draft"]
    assert (draft["requested_quantity"], draft["candidate_quantity"], draft["estimate"]) == ("3", "5", None)
    assert "3" in draft["script"] and "5" in draft["script"]
    assert first["id"] not in str(left) and second["id"] not in str(right)
    update = {"quantity": "5", "note": "Khách xác nhận đặt năm hộp."}

    # Same user and unchanged RFQ revision. A regrant must not authorize advice from the former grant.
    for revision, enabled in ((1, False), (2, True)):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "expected_revision": revision, "subject": sales["id"], "role": SALES, "enabled": enabled}))
        if not enabled:
            assert read_advice(api, desk, sales, b).status_code == 404
            assert act(sales, SALES, b, "consultation", 2, advice_digest=right["digest"], **update).status_code == 404
    current = ready(api, desk, sales, b, "adjust_quantity")
    assert current["revision"] == right["revision"] == 2 and current["digest"] != right["digest"]
    assert act(sales, SALES, b, "consultation", 2, advice_digest=right["digest"], **update).status_code == 409

    permitted = ready(api, desk, sales, a, "adjust_quantity")
    stop_consent(api, owner, base, first)
    unavailable(api, desk, sales, a, "blocked")
    assert act(sales, SALES, a, "consultation", 2, advice_digest=permitted["digest"], **update).status_code == 409
    assert ready(api, desk, sales, b, "adjust_quantity") == current

    accepted(act(operator, ROUTE, b, "reassign", 2, assignee_id=alternate["id"], reason="Chuyển ca tư vấn"))
    assert read_advice(api, desk, sales, b).status_code == 404
    moved = ready(api, desk, alternate, b, "adjust_quantity")
    assert act(alternate, SALES, b, "consultation", 3, advice_digest=current["digest"], **update).status_code == 409
    response = accepted(act(alternate, SALES, b, "consultation", 3, advice_digest=moved["digest"], **update))
    assert response["advice_digest"] == moved["digest"] and response["value"]["intake"] == second["value"]["intake"]
    assert response["value"]["quantity"] == "5" and response["value"]["state"] == "awaiting_assignment"
    accepted(act(operator, ROUTE, b, "assign", 4, assignee_id=alternate["id"]))
    accepted(act(alternate, SALES, b, "accept", 5, reason="Đủ số lượng"))
    details = ready(api, desk, alternate, b, "review_terms")
    assert_estimate(details["draft"], True)
    assert not any(q["required"] for q in details["questions"])
    version, = accepted(act(alternate, SALES, b, "draft", 6, kind="quotation"))["value"]["opportunity"]["versions"]
    price = version["terms"]["price"]
    assert version["amount_vnd"] == details["draft"]["estimate"]["amount_vnd"]
    assert price["claim_digest"] == draft["price_claim_digest"] == details["draft"]["price_claim_digest"]
    assert details["draft"]["estimate"]["valid_until"] == price["valid_until"]
    assert ready(api, desk, alternate, b, "check_quote")["draft"]["estimate"] is None
    accepted(act(owner, OWNER, b, "approve", 7, kind="quotation", quote_digest=version["digest"]))
    assert ready(api, desk, alternate, b, "check_quote")["draft"]["estimate"] is None

    # Submit a real third form. The 5–10 box tier cannot support an estimate for eleven boxes.
    src = second["value"]["landing_source"]
    package = f"{base}/deliverables/{src['document_id']}/studio/production/{src['package_id']}"
    visit = accepted(api.post(package + "/visits", headers=owner["headers"], json={"request_id": uuid4().hex}))
    answers = {k: 11 if k in ("box_count", "quantity") else v for k, v in second["value"]["intake"]["answers"].items()}
    third = accepted(api.post(package + "/submissions", headers=owner["headers"], json={
        "request_id": uuid4().hex, "visit_id": visit["entity_id"], "contract_digest": src["intake_contract_digest"],
        "consent": True, "answers": answers}))
    c = third["entity_id"]
    accepted(act(operator, ROUTE, c, "assign", 1, assignee_id=alternate["id"]))
    accepted(act(alternate, SALES, c, "accept", 2, reason="Đã kiểm tra số lượng"))
    unavailable(api, desk, alternate, c, "source_unavailable")
    stop_source(api, owner, base, second)
    unavailable(api, desk, alternate, b, "source_unavailable")
    assert act(alternate, SALES, b, "win", 8, kind="quotation", quote_digest=version["digest"],
               reason="Thử sau khi rút nguồn.").status_code == 409


def check_price_only(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    rid = first["entity_id"]
    data = ready(api, desk, sales, rid, "review_terms")
    assert_estimate(data["draft"], False)
    cmd = transition(plan["id"], rid, "draft", 3, kind="quotation")
    event = accepted(api.post(f"{desk}/{SALES}/decisions", headers=sales["headers"], json=cmd))
    version, = event["value"]["opportunity"]["versions"]
    assert version["terms"]["missing"] == ["stock"]
    approve = transition(plan["id"], rid, "approve", 4, kind="quotation", quote_digest=version["digest"])
    assert api.post(f"{desk}/{OWNER}/decisions", headers=owner["headers"], json=approve).status_code == 409


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_rfq_solution_sqlite(api, workforce, monkeypatch):
    sqlite_consultation(api, workforce, monkeypatch, check_solution)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_rfq_solution_price_without_inventory_sqlite(api, workforce, monkeypatch):
    sqlite_quotes(api, workforce, monkeypatch, check_price_only, evidence=tiered_facts)


@PG
@pytest.mark.parametrize("journey, facts, inspect", [(consult, stocked_facts, check_solution), (quote_journey, tiered_facts, check_price_only)])
def test_rfq_solution_postgres(pool, journey, facts, inspect):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), inspect)


def test_quantity_candidate_respects_selling_unit_and_never_changes_original(monkeypatch):
    from app import rfq_solution

    checked = []
    def basis(store, plan, value, candidate):
        checked.append(candidate)
        return "a" * 64, None

    monkeypatch.setattr(rfq_solution, "evidence", basis)
    item = dict(quantity="3", missing=["commercial_moq"], minimum_order_quantities=["5.5"], unit="box")
    assert rfq_solution.draft(None, {}, item, "hộp") is None
    assert not checked
    by_weight = rfq_solution.draft(None, {}, {**item, "unit": "kg"}, "kg")
    assert by_weight["candidate_quantity"] == "5.5" and by_weight["estimate"] is None
    whole = rfq_solution.draft(None, {}, {**item, "minimum_order_quantities": ["5.00"]}, "hộp")
    assert whole["candidate_quantity"] == "5.00" and item["quantity"] == "3"
    assert checked == ["5.5", "5.00"]
    for invalid in ([], ["2"], ["5", "8"]):
        assert rfq_solution.draft(None, {}, {**item, "minimum_order_quantities": invalid}, "hộp") is None
    partial = rfq_solution.draft(None, {}, dict(missing=["location"], quantity=None), "hộp")
    assert partial["mode"] == "clarify" and partial["estimate"] is None


def test_missing_claims_and_sensitive_qualifiers_are_not_republished():
    from types import SimpleNamespace
    from app.rfq_solution import evidence, safe_copy

    assert evidence(SimpleNamespace(now=lambda: None), {"claims": None}, {}, None) is None
    assert safe_copy(["Dùng trong nhà."])
    for note in ("Liên hệ 0900 000 681", "https://example.invalid", "abc@example.invalid", "Xem\u200b thêm"):
        assert not safe_copy(["Dùng trong nhà.", note])


def test_ambiguous_consent_blocks_advice_before_reading_evidence():
    from types import SimpleNamespace
    from app.rfq_advice import advice

    user = SimpleNamespace(id="sales")
    value = dict(id="rfq", revision=2, landing_source={"plan_id": "bound"}, state="consulting",
                 assignee_id=user.id, contact_purpose="quote_request")
    for consent in ({"granted": True, "purpose": "quote_request", "withdrawn": True},
                    {"granted": 1, "purpose": "quote_request"}, "yes", None):
        value["intake"] = {"consent": consent}
        result = advice(None, user, value, {"rfq": "source"})
        assert result == dict(rfq_id="rfq", revision=2, state="blocked", questions=[], offer=None)
