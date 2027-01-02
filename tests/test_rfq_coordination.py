"""V2-R02: coordinate live RFQs without exposing evidence or bypassing the next decision."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app import c3_assets
from app.knowledge_store import Store
from knowledge_fixtures import accepted
from test_campaign_role_desk import rfq_handoff
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_consultation import ROUTE, SALES, consult, sqlite_consultation, stocked_facts, stop_consent
from test_rfq_quotes import OWNER, stop_stock
from test_sales_journey_reliability import grant, transition
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def rows(api, desk, actor, role=SALES):
    response = api.get(f"{desk}/{role}/inbox", headers=actor["headers"])
    assert "no-store" in response.headers["cache-control"]
    inbox = accepted(response)
    snapshot = inbox["coordination"]
    assert snapshot["observed_at"] == inbox["sales_queue"]["observed_at"]
    visible = {i["value"]["id"]: i["value"] for i in inbox["items"] if i["entity"] == "leads"}
    result = {}
    for row in snapshot["entries"]:
        rid = row["rfq_id"]
        assert rid not in result
        assert set(row) == {"rfq_id", "plan_id", "revision", "assignee_id", "missing", "deadline", "response_due_at", "next_step", "qualification"}
        lead = visible[rid]
        assert (row["plan_id"], row["revision"], row["missing"]) == (lead["plan_id"], lead["revision"], lead["missing"])
        if lead["state"] != "assigned":
            assert row["deadline"] == "not_applicable" and row["response_due_at"] is None
        result[rid] = row
    return result


def revoke(api, desk, owner, actor):
    body = {"key": uuid4().hex, "expected_revision": 1, "subject": actor["id"], "role": SALES, "enabled": False}
    accepted(api.post(desk + "/grants", headers=owner["headers"], json=body))


def test_manual_coordination_tracks_deadline_ownership_and_grant_loss(api, agency, monkeypatch):
    owner, desk, plan, operator, sales, other, sibling = rfq_handoff(api, agency)
    a, b = "rfq-101", "rfq-102"
    alternate = reader(api, owner, "viewer")
    grant(api, desk, owner, alternate, SALES)
    for role in ("service_assignee", "reviewer"):
        grant(api, desk, owner, operator, role)
        assert "coordination" not in accepted(api.get(f"{desk}/{role}/inbox", headers=operator["headers"]))
    assert api.get(f"{desk}/{ROUTE}/inbox", headers=other["headers"]).status_code == 404
    assert api.get(f"{sibling}/business-desk/{ROUTE}/inbox", headers=operator["headers"]).status_code == 404
    assert rows(api, desk, alternate) == {}
    initial = rows(api, desk, sales)
    assert set(initial) == {a, b}
    assert all((r["next_step"], r["deadline"], r["response_due_at"], r["assignee_id"]) ==
               ("respond", "unset", None, sales["id"]) for r in initial.values())

    due = datetime.now(timezone(timedelta(hours=7))) + timedelta(hours=2)
    move = transition(plan["id"], a, "reassign", 2, assignee_id=alternate["id"], reason="Đổi ca", response_due_at=due.isoformat())
    path = f"{desk}/{ROUTE}/decisions"
    receipt = accepted(api.post(path, headers=operator["headers"], json=move))
    assert "coordination" not in receipt and accepted(api.post(path, headers=operator["headers"], json=move)) == receipt
    assert set(rows(api, desk, sales)) == {b}
    item = rows(api, desk, alternate)[a]
    assert (item["deadline"], item["assignee_id"], item["revision"]) == ("upcoming", alternate["id"], 3)
    assert datetime.fromisoformat(item["response_due_at"]) == due
    # Only advance the read clock. The assignment and its receipt remain unchanged.
    with monkeypatch.context() as clock:
        clock.setattr(Store, "now", lambda self: due.astimezone(timezone.utc))
        assert rows(api, desk, operator, ROUTE)[a] == {**item, "deadline": "overdue"}
    take = transition(plan["id"], a, "accept", 3, reason="Đã kiểm đủ dữ liệu")
    assert api.post(f"{desk}/{SALES}/decisions", headers=sales["headers"], json=take).status_code == 404
    accepted(api.post(f"{desk}/{SALES}/decisions", headers=alternate["headers"], json=take))
    assert rows(api, desk, alternate)[a]["next_step"] == "draft_quote"
    revoke(api, desk, owner, sales)
    assert rows(api, desk, operator, ROUTE)[b]["next_step"] == "reassign"
    revoke(api, desk, owner, alternate)
    assert rows(api, desk, owner, OWNER)[a]["next_step"] == "check_access"
    assert rows(api, desk, operator, ROUTE)[a]["next_step"] == "follow_up"
    assert api.get(f"{desk}/{SALES}/inbox", headers=alternate["headers"]).status_code == 404


def test_manual_intake_requires_permission_and_complete_details_before_routing(api, agency):
    owner, desk, plan, operator, sales, _, _ = rfq_handoff(api, agency)
    root = desk.removesuffix("/business-desk")
    now = datetime.now(timezone.utc)
    details = {"quantity": "2", "location": "Xưởng thử nghiệm", "required_date": now.date().isoformat()}
    for rid, purpose, extra in (("no-contact", "none", details), ("partial", "quote_request", {}), ("full", "quote_request", details)):
        data = dict(kind="rfq", request_id=uuid4().hex, plan_id=plan["id"], product_id=plan["product_id"], unit="machine",
                    rfq_id=rid, occurred_at=now.isoformat(), contact_purpose=purpose, **extra)
        accepted(api.post(root + "/sandbox/commands", headers=owner["headers"], json=data))
    seen = rows(api, desk, operator, ROUTE)
    assert "no-contact" not in seen
    assert seen["partial"]["next_step"] == "refer" and seen["partial"]["assignee_id"] is None
    assert set(seen["partial"]["missing"]) == {"quantity", "location", "required_date"}
    assert seen["full"]["next_step"] == "assign" and seen["full"]["assignee_id"] is None
    assert set(rows(api, desk, sales)) == {"rfq-101", "rfq-102"}
    path = f"{desk}/{ROUTE}/decisions"
    for step in ("assign", "refer"):
        data = transition(plan["id"], "partial", step, 1, assignee_id=sales["id"])
        result = api.post(path, headers=operator["headers"], json=data)
        if step == "assign":
            assert result.status_code == 409
        else:
            accepted(result)
    assert rows(api, desk, sales)["partial"]["next_step"] == "complete_details"
    revoke(api, desk, owner, sales)
    assert rows(api, desk, operator, ROUTE)["partial"]["next_step"] == "reassign"
    cancel = transition(plan["id"], "partial", "cancel", 2, reason="Khách dừng yêu cầu")
    accepted(api.post(path, headers=operator["headers"], json=cancel))
    assert "partial" not in rows(api, desk, owner, OWNER)


def check_coordination(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    grant(api, desk, owner, owner, OWNER)
    a, b = first["entity_id"], second["entity_id"]

    def send(actor, role, step, rev, **fields):
        data = transition(plan["id"], b, step, rev, **fields)
        return api.post(f"{desk}/{role}/decisions", headers=actor["headers"], json=data)

    initial = rows(api, desk, sales)
    assert set(initial) == {a, b} and not rows(api, desk, alternate)
    assert all((r["assignee_id"], r["missing"], r["next_step"]) ==
               (sales["id"], ["commercial_moq"], "complete_details") for r in initial.values())
    stop_consent(api, owner, base, first)
    for actor, role in ((operator, ROUTE), (sales, SALES), (owner, OWNER)):
        remaining = rows(api, desk, actor, role)
        assert remaining == {b: initial[b]}
    assert send(sales, SALES, "accept", 2, reason="Thiếu số lượng").status_code == 409
    advice = accepted(api.get(f"{desk}/{SALES}/rfqs/{b}/advice", headers=sales["headers"]))
    accepted(send(sales, SALES, "consultation", 2, quantity="5", note="Đã xác minh năm hộp.", advice_digest=advice["digest"]))
    qualified = rows(api, desk, operator, ROUTE)[b]
    assert (qualified["next_step"], qualified["assignee_id"], qualified["missing"]) == ("assign", None, [])
    assert send(sales, SALES, "accept", 3, reason="Chưa phân công").status_code == 409
    accepted(send(operator, ROUTE, "assign", 3, assignee_id=alternate["id"]))
    assert not rows(api, desk, sales) and rows(api, desk, alternate)[b]["next_step"] == "respond"
    accepted(send(alternate, SALES, "accept", 4, reason="Đã đối chiếu."))
    assert rows(api, desk, alternate)[b]["next_step"] == "draft_quote"
    assert rows(api, desk, operator, ROUTE)[b]["next_step"] == "follow_up"
    draft = accepted(send(alternate, SALES, "draft", 5, kind="quotation"))
    version, = draft["value"]["opportunity"]["versions"]
    assert rows(api, desk, owner, OWNER)[b]["next_step"] == "review_quote"
    assert rows(api, desk, operator, ROUTE)[b]["next_step"] == "follow_up"
    terms = {"kind": "quotation", "quote_digest": version["digest"]}
    accepted(send(owner, OWNER, "approve", 6, **terms))
    assert rows(api, desk, alternate)[b]["next_step"] == "verify_outcome"
    assert rows(api, desk, operator, ROUTE)[b]["next_step"] == "follow_up"
    # A proposed next step grants no permission to sell after the underlying terms change.
    stop_stock(api, owner, base, second)
    assert send(alternate, SALES, "win", 7, reason="Đã đồng ý.", **terms).status_code == 409
    accepted(send(alternate, SALES, "lose", 7, kind="quotation", reason="Chưa xác nhận tồn kho."))
    for actor, role in ((operator, ROUTE), (alternate, SALES), (owner, OWNER)):
        assert rows(api, desk, actor, role) == {}


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_coordinate_landing_opportunities_sqlite(api, workforce, monkeypatch):
    sqlite_consultation(api, workforce, monkeypatch, check_coordination)


@PG
def test_coordinate_landing_opportunities_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    consult(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), check_coordination)


def test_legacy_landing_without_explicit_consent_never_recommends_a_commercial_step():
    from app.rfq_coordination import snapshot

    now = datetime.now(timezone.utc)
    row = dict(id="old", plan_id="p", revision=2, state="accepted", landing_source={"id": "landing"},
               contact_purpose="quote_request", assignee_id="staff", missing=[])
    item = dict(entity="leads", value=row)
    calls = []

    def eligible(*args):
        calls.append(args)
        return True

    for intake in ({}, {"intake": None}, {"intake": {}}, {"intake": {"consent": {"purpose": "quote_request", "granted": 1}}},
                   {"intake": {"consent": {"purpose": "newsletter", "granted": True}}}):
        assert not snapshot([{**item, "value": {**row, **intake}}], OWNER, now, eligible)["entries"]
    row["intake"] = {"consent": {"purpose": "quote_request", "granted": True}}
    assert not snapshot([{**item, "quote_blocked": True}], OWNER, now, eligible)["entries"]
    assert not calls
    assert snapshot([item], OWNER, now, eligible)["entries"][0]["next_step"] == "draft_quote"


def test_only_open_assignments_use_the_response_deadline_and_ambiguous_times_are_invalid():
    from app.rfq_coordination import deadline

    now = datetime(2026, 12, 31, 17, tzinfo=timezone.utc)
    row = dict(state="assigned", required_date="2020-01-01")
    assert deadline(row, now) == ("unset", None)
    for stamp in ("", "not-a-date", "2027-01-01T00:00:00", "0001-01-01T00:00:00+07:00", 1):
        assert deadline({**row, "response_due_at": stamp}, now) == ("invalid", None)
    row["response_due_at"] = "2027-01-01T00:00:00+07:00"
    assert deadline(row, now - timedelta(microseconds=1)) == ("upcoming", now.isoformat())
    assert deadline(row, now) == ("overdue", now.isoformat())
    assert deadline(row, now + timedelta(days=1)) == ("overdue", now.isoformat())
    for state in ("received", "consulting", "awaiting_assignment", "accepted", "quoted", "cancelled"):
        assert deadline({**row, "state": state}, now) == ("not_applicable", None)
