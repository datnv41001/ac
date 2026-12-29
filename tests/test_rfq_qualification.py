"""V2-M02. Qualification is evidence on the current RFQ, never permission or a stored decision."""
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app import c3_assets
from knowledge_fixtures import accepted
from test_campaign_role_desk import rfq_handoff
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_consultation import ROUTE, SALES, consult, sqlite_consultation, stocked_facts, stop_consent
from test_rfq_coordination import revoke, rows
from test_rfq_quotes import OWNER
from test_sales_journey_reliability import grant, transition
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture

LEAD = {"stage": "lead", "reason": "needs_details"}
READY = {"stage": "mql", "reason": "ready_to_assign"}
AWAITING = {"stage": "mql", "reason": "awaiting_sales"}
SQL = {"stage": "sql", "reason": "accepted_by_sales"}


def signals(api, desk, actor, role=SALES):
    # rows() checks exact projection keys and ties each entry to its visible plan, revision and RFQ.
    entries = rows(api, desk, actor, role)
    assert all(set(row["qualification"]) == {"stage", "reason"} for row in entries.values())
    return {rid: row["qualification"] for rid, row in entries.items()}


def test_manual_routing_never_grants_sql_on_intake_and_keeps_unrelated_roles_out(api, agency):
    owner, desk, plan, operator, sales, other, sibling = rfq_handoff(api, agency)
    root = desk.removesuffix("/business-desk")
    now = datetime.now(timezone.utc)
    details = dict(location="Xưởng thử nghiệm", required_date=now.date().isoformat(), quantity="2")
    for rid, purpose, extra in (("partial", "quote_request", {}), ("complete", "quote_request", details),
                                ("no-grant", "none", details)):
        body = dict(kind="rfq", request_id=uuid4().hex, plan_id=plan["id"], product_id=plan["product_id"],
                    rfq_id=rid, occurred_at=now.isoformat(), unit="machine", contact_purpose=purpose, **extra)
        accepted(api.post(root + "/sandbox/commands", headers=owner["headers"], json=body))

    assigned = {"rfq-101": AWAITING, "rfq-102": AWAITING}
    for actor, role in ((operator, ROUTE), (owner, OWNER)):
        assert signals(api, desk, actor, role) == {**assigned, "partial": LEAD, "complete": READY}
    assert signals(api, desk, sales) == assigned
    for role in ("service_assignee", "reviewer"):
        grant(api, desk, owner, operator, role)
        inbox = accepted(api.get(f"{desk}/{role}/inbox", headers=operator["headers"]))
        assert "coordination" not in inbox and "qualification" not in inbox
        assert all("qualification" not in i and "qualification" not in i["value"] for i in inbox["items"])
    assert api.get(f"{desk}/{ROUTE}/inbox", headers=other["headers"]).status_code == 404
    assert api.get(f"{sibling}/business-desk/{ROUTE}/inbox", headers=operator["headers"]).status_code == 404

    path = f"{desk}/{ROUTE}/decisions"
    accept = transition(plan["id"], "complete", "accept", 1, reason="Đủ thông tin.")
    assert api.post(path, headers=operator["headers"], json=accept).status_code == 404
    for step, rid in (("refer", "partial"), ("assign", "complete")):
        cmd = transition(plan["id"], rid, step, 1, assignee_id=sales["id"])
        accepted(api.post(path, headers=operator["headers"], json=cmd))
    assert signals(api, desk, sales) == {**assigned, "partial": LEAD, "complete": AWAITING}
    revoke(api, desk, owner, sales)
    assert signals(api, desk, operator, ROUTE)["partial"] == LEAD
    assert signals(api, desk, owner, OWNER)["complete"] == {"stage": "mql", "reason": "reassign"}


def test_current_acceptance_proof_survives_replay_but_not_loss_of_sales_access(api, agency):
    owner, desk, plan, operator, sales, _, _ = rfq_handoff(api, agency)
    alternate = reader(api, owner, "viewer")
    grant(api, desk, owner, alternate, SALES)
    a, b = "rfq-101", "rfq-102"
    move = transition(plan["id"], a, "reassign", 2, reason="Chuyển cho ca sau.", assignee_id=alternate["id"])
    path = f"{desk}/{ROUTE}/decisions"
    old = accepted(api.post(path, headers=operator["headers"], json=move))
    assert signals(api, desk, sales) == {b: AWAITING}
    assert signals(api, desk, alternate) == {a: AWAITING}
    post = f"{desk}/{SALES}/decisions"
    cmd = transition(plan["id"], a, "accept", 3, reason="Đã kiểm theo hồ sơ nội bộ.")
    assert api.post(post, headers=sales["headers"], json=cmd).status_code == 404
    assert api.post(post, headers=alternate["headers"], json={**cmd, "expected_revision": 2}).status_code == 409
    assert api.post(post, headers=alternate["headers"], json={**cmd, "qualification": SQL}).status_code == 422
    assert signals(api, desk, alternate) == {a: AWAITING}
    receipt = accepted(api.post(post, headers=alternate["headers"], json=cmd))
    assert accepted(api.post(post, headers=alternate["headers"], json=cmd)) == receipt
    assert accepted(api.post(path, headers=operator["headers"], json=move)) == old
    for result in (receipt, old):
        assert "qualification" not in result and "qualification" not in result["value"]
    assert signals(api, desk, alternate) == {a: SQL}
    assert signals(api, desk, operator, ROUTE) == {a: SQL, b: AWAITING}
    assert rows(api, desk, owner, OWNER)[a]["revision"] == 4
    revoke(api, desk, owner, alternate)
    assert api.get(f"{desk}/{SALES}/inbox", headers=alternate["headers"]).status_code == 404
    assert api.post(post, headers=alternate["headers"], json=cmd).status_code == 404
    review = {"stage": "review", "reason": "verify_acceptance"}
    assert signals(api, desk, owner, OWNER) == {a: review, b: AWAITING}
    assert signals(api, desk, operator, ROUTE) == {a: review, b: AWAITING}
    assert rows(api, desk, operator, ROUTE)[a]["next_step"] == "follow_up"
    reject = transition(plan["id"], b, "reject", 2, reason="Không kịp thời hạn.")
    accepted(api.post(post, headers=sales["headers"], json=reject))
    assert b not in signals(api, desk, operator, ROUTE) and not signals(api, desk, sales)


def check_landing(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    grant(api, desk, owner, owner, OWNER)
    a, b = first["entity_id"], second["entity_id"]

    def record(actor, role, rid, step, rev, **fields):
        data = transition(plan["id"], rid, step, rev, **fields)
        return accepted(api.post(f"{desk}/{role}/decisions", headers=actor["headers"], json=data))

    # Both intakes share one visitor. Neither is qualified while its declared quantity is below the MOQ.
    assert signals(api, desk, sales) == {a: LEAD, b: LEAD} and not signals(api, desk, alternate)
    advice = accepted(api.get(f"{desk}/{SALES}/rfqs/{a}/advice", headers=sales["headers"]))
    record(sales, SALES, a, "consultation", 2, quantity="5", note="Xác nhận đủ năm hộp.", advice_digest=advice["digest"])
    assert signals(api, desk, operator, ROUTE) == {a: READY, b: LEAD}
    record(operator, ROUTE, a, "assign", 3, assignee_id=alternate["id"])
    assert signals(api, desk, sales) == {b: LEAD}
    assert signals(api, desk, alternate) == {a: AWAITING}
    record(alternate, SALES, a, "accept", 4, reason="Đã đối chiếu số lượng và nơi giao.")
    assert signals(api, desk, owner, OWNER) == {a: SQL, b: LEAD}
    draft = record(alternate, SALES, a, "draft", 5, kind="quotation")
    version, = draft["value"]["opportunity"]["versions"]
    assert signals(api, desk, operator, ROUTE) == {a: SQL, b: LEAD}
    record(owner, OWNER, a, "approve", 6, kind="quotation", quote_digest=version["digest"])
    assert signals(api, desk, alternate) == {a: SQL}
    assert signals(api, desk, operator, ROUTE) == {a: SQL, b: LEAD}
    stop_consent(api, owner, base, first)
    assert not signals(api, desk, alternate)
    for actor, role in ((sales, SALES), (operator, ROUTE), (owner, OWNER)):
        assert signals(api, desk, actor, role) == {b: LEAD}
    record(operator, ROUTE, b, "cancel", 2, reason="Khách yêu cầu dừng.")
    for actor, role in ((sales, SALES), (operator, ROUTE), (owner, OWNER)):
        assert not signals(api, desk, actor, role)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_landing_qualification_stays_specific_to_one_consented_rfq_sqlite(api, workforce, monkeypatch):
    sqlite_consultation(api, workforce, monkeypatch, check_landing)


@PG
def test_landing_qualification_stays_specific_to_one_consented_rfq_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    consult(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), check_landing)


def test_sandbox_acceptance_by_another_manager_is_not_sales_assignee_evidence(api, agency):
    owner, desk, plan, operator, _, _, _ = rfq_handoff(api, agency)
    assignee = reader(api, owner, "admin")
    grant(api, desk, owner, assignee, SALES)
    path = desk.removesuffix("/business-desk") + "/sandbox/commands"
    now = datetime.now(timezone.utc)
    rid = "sandbox-only"
    intake = dict(kind="rfq", request_id=uuid4().hex, plan_id=plan["id"], product_id=plan["product_id"],
                  rfq_id=rid, occurred_at=now.isoformat(), unit="machine", contact_purpose="quote_request",
                  quantity="2", location="Xưởng thử nghiệm", required_date=now.date().isoformat())
    accepted(api.post(path, headers=owner["headers"], json=intake))
    # Sandbox managers can handle a manual request that has never been routed via the desk.
    # The current recipient really does have access, but another person authored the acceptance.
    assign = transition(plan["id"], rid, "assign", 1, assignee_id=assignee["id"])
    accepted(api.post(path, headers=owner["headers"], json=assign))
    assert signals(api, desk, assignee) == {rid: AWAITING}
    accept = transition(plan["id"], rid, "accept", 2, reason="Quản trị viên đã kiểm tra.")
    value = accepted(api.post(path, headers=owner["headers"], json=accept))["value"]
    assert value["sales_accepted"] and value["assignee_id"] == assignee["id"]
    assert value["feedback"][-1]["actor"] == owner["id"]
    for actor, role in ((owner, OWNER), (operator, ROUTE), (assignee, SALES)):
        assert signals(api, desk, actor, role)[rid] == {"stage": "review", "reason": "verify_acceptance"}
