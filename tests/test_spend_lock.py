"""MKT-10 · Paid Media / Ads — «Khóa forecast, cap và owner trước mọi hành động có thể phát sinh chi.» (AD-11, run 143).

The forecast, the cap and the owner of the active plan are locked together by a proposer and a different approver. Every sandbox
action that costs money, or places paid media, is refused until that lock is in force, and again when any of its terms changes.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from agency_fixtures import account
from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_channel_editions import lifecycle, sqlite_channel
from test_claim_desk import reader
from test_workforce import workforce as workforce_fixture

workforce = workforce_fixture
FORECAST = {"spend_low_vnd": 6000, "spend_high_vnd": 9000, "result_name": "Lượt gửi yêu cầu", "result_low": 3, "result_high": 8,
            "assumptions": ["Giá mỗi lượt nhấp giữ như tháng trước."], "source": "Ước tính tay từ báo cáo tổng hợp tháng 11."}


def sandbox_sender(api, root, plan):
    def send(kind, actor, *, code=200, key=None, route=None, plan_id=None, **fields):
        answer = api.post((route or root) + "/sandbox/commands", headers=actor["headers"],
                          json={"kind": kind, "request_id": key or uuid4().hex, "plan_id": plan_id or plan["id"], **fields})
        assert answer.status_code == code, (kind, answer.status_code, answer.text[:400])
        return answer.json()
    return send


def lock_spend(api, root, plan, proposer, approver, *, cap, revision=0, owner_id=None, **forecast):
    """Propose and approve the spend lock of the active plan; the forecast fills the cap unless the caller says otherwise."""
    send = sandbox_sender(api, root, plan)
    draft = send("propose_spend_lock", proposer, expected_revision=revision, cap_vnd=cap, owner_id=owner_id or proposer["id"],
                 forecast=FORECAST | {"spend_low_vnd": 0, "spend_high_vnd": cap} | forecast)["value"]
    return send("approve_spend_lock", approver, expected_digest=draft["digest"])["value"]


def approved_plan(api, owner, base, root, manifest, revision, budget):
    draft = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": revision, "manifest_ids": [manifest], "budget_vnd": budget, "duration_days": 14}))
    accepted(api.post(root + "/engine/plans/" + draft["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": draft["digest"]}))
    return draft


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_no_action_spends_before_its_forecast_cap_and_owner_are_locked(api, agency, monkeypatch, case):
    from app import campaign_operations
    # The QA gate of the document has its own tests, and the next test walks it; here every action stands on a QA-approved document.
    monkeypatch.setattr(campaign_operations, "current_asset", lambda *a, **kw: None)
    owner, base, ((customer, scope), (stranger, other)) = agency
    cid = sorted(scope["campaigns"])[0]
    documents = accepted(api.get(base + "/deliverables", headers=owner["headers"]))
    document = next(d["id"] for d in documents if d["campaign_id"] == cid)
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == cid)
    snaps, _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), brand, cid, case, workflows=(c3_assets.LANDING,))
    root = base + "/campaigns/" + cid
    plan = approved_plan(api, owner, base, root, snaps[0]["id"], 0, 30000)
    approver, editor = reader(api, owner, "admin"), reader(api, owner, "editor")
    send = sandbox_sender(api, root, plan)

    def view():
        return accepted(api.get(root + "/sandbox", headers=owner["headers"]))

    from test_ad_accounts import named_account  # that module imports this one

    def schedule(name, cost, **kw):
        send("schedule", owner, action_id=name, deliverable_id=document, expected_revision=1, expected_digest="a" * 64, cost_vnd=cost,
             due_at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), **(named_account(api, root, owner, approver) if cost else {}), **kw)

    def propose(actor=owner, code=200, revision=0, forecast=FORECAST, **kw):
        terms = {"cap_vnd": 10000, "owner_id": owner["id"], "expected_revision": revision, "forecast": forecast} | kw
        return send("propose_spend_lock", actor, code=code, **terms)

    # Without a lock nothing that costs money is authorized; work without a cost still runs.
    schedule("search", 7000)
    assert view()["spend_lock"] is None
    assert "spend lock" in send("authorize", approver, code=409, action_id="search")["detail"]
    schedule("free", 0)
    send("authorize", approver, action_id="free")
    send("execute", approver, action_id="free")

    # The terms are complete and consistent, the cap stays inside the plan, the owner is an approver of this agency.
    for gap in ("assumptions", "source", "spend_low_vnd", "spend_high_vnd", "result_low", "result_high"):
        propose(code=422, forecast={k: v for k, v in FORECAST.items() if k != gap})
    propose(code=422, forecast=FORECAST | {"assumptions": []})
    propose(code=422, forecast=FORECAST | {"source": "  "})
    propose(code=422, forecast=FORECAST | {"spend_low_vnd": 9001})
    propose(code=422, forecast=FORECAST | {"result_low": 9})
    for cap in (None, True, "10000", 10000.5, -1, 9_000_000_000_001):
        propose(code=422, cap_vnd=cap)
    propose(code=409, cap_vnd=8999)
    propose(code=409, cap_vnd=30001)
    for person in (editor, customer, stranger, account(api, "Elsewhere")):
        propose(code=409, owner_id=person["id"])

    # A proposal is no lock. Its proposer cannot approve it, and an approval names the exact digest.
    key = uuid4().hex
    draft = propose(key=key)
    assert draft == propose(key=key)
    propose(code=409, key=key, cap_vnd=9999)
    propose(code=409)  # the revision moved
    value = draft["value"]
    assert (value["status"], value["revision"], value["forecast"]["label"]) == ("proposed", 1, "estimate")
    send("authorize", approver, code=409, action_id="search")
    send("approve_spend_lock", owner, code=409, expected_digest=value["digest"])
    send("approve_spend_lock", approver, code=409, expected_digest="0" * 64)
    key = uuid4().hex
    first = send("approve_spend_lock", approver, key=key, expected_digest=value["digest"])
    assert first == send("approve_spend_lock", approver, key=key, expected_digest=value["digest"])
    send("approve_spend_lock", approver, code=409, expected_digest=value["digest"])
    seen = view()["spend_lock"]
    assert (seen["in_force"], seen["cap_vnd"], seen["owner_id"], seen["approved_by"], seen["digest"]) == (
        True, 10000, owner["id"], approver["id"], value["digest"])
    assert seen["forecast"] == FORECAST | {"label": "estimate"} and seen["money"] == "simulated_vnd"

    # Under the lock the action runs, and its receipt names the lock. The cap binds although the plan still has budget.
    assert send("authorize", approver, action_id="search")["value"]["spend_lock_digest"] == value["digest"]
    send("execute", approver, action_id="search", outcome="temporary_failure")
    schedule("display", 3001)  # what failed can still be retried, so it keeps its place under the cap
    assert "cap" in send("authorize", approver, code=409, action_id="display")["detail"]
    schedule("retarget", 3000)
    send("authorize", approver, action_id="retarget")
    schedule("extra", 1)
    assert "cap" in send("authorize", approver, code=409, action_id="extra")["detail"]
    assert send("execute", approver, action_id="search")["value"]["spend_lock_digest"] == value["digest"]

    # A proposed change leaves the lock in force; once it is approved, what was authorized under the old terms no longer runs.
    raised = propose(revision=1, cap_vnd=20000, owner_id=approver["id"])["value"]
    assert raised["digest"] != value["digest"] and view()["spend_lock"]["digest"] == value["digest"]
    send("approve_spend_lock", approver, expected_digest=raised["digest"])
    assert "changed" in send("execute", approver, code=409, action_id="retarget")["detail"]
    send("cancel", owner, action_id="retarget")
    schedule("retarget-2", 3000)
    assert send("authorize", approver, action_id="retarget-2")["value"]["spend_lock_digest"] == raised["digest"]
    send("execute", approver, action_id="retarget-2")
    assert view()["report"]["simulated_spend_vnd"] == 10000
    assert [(r["revision"], r["status"]) for r in view()["spend_locks"]] == [(1, "approved"), (2, "approved")]

    # Every single term is part of the digest.
    revision, digests = 2, {value["digest"], raised["digest"]}
    for change in ({"cap_vnd": 19999}, {"owner_id": owner["id"]}, *({"forecast": FORECAST | {k: v}} for k, v in (
            ("spend_low_vnd", 1), ("spend_high_vnd", 9001), ("result_low", 2), ("result_high", 9), ("result_name", "Cuộc gọi"),
            ("source", "Nguồn khác."), ("assumptions", ["Giả định khác."])))):
        draft = propose(**({"cap_vnd": 20000, "owner_id": approver["id"], "revision": revision} | change))["value"]
        digests.add(draft["digest"])
        revision += 1
    assert len(digests) == 11

    # Other people and other campaigns do not reach it.
    for actor in (editor, customer, stranger, account(api, "AgencyTwo")):
        propose(actor=actor, code=404, revision=revision)
        send("approve_spend_lock", actor, code=404, expected_digest=raised["digest"])
    elsewhere = base + "/campaigns/" + next(iter(other["campaigns"]))
    propose(code=409, route=elsewhere)  # the plan of this campaign is not addressed through another one
    foreign = account(api, "AgencyThree")
    propose(actor=foreign, code=404, route="/api/tenants/" + foreign["tenant"] + "/campaigns/" + cid)
    assert accepted(api.get(elsewhere + "/sandbox", headers=owner["headers"]))["spend_lock"] is None

    # A new approved plan starts without a lock.
    second = approved_plan(api, owner, base, root, snaps[0]["id"], 1, 30000)
    assert view()["spend_lock"] is None
    send("approve_spend_lock", approver, code=409, plan_id=second["id"], expected_digest=draft["digest"])  # terms of the earlier plan
    schedule("after-replan", 2000, plan_id=second["id"])
    schedule("one-more", 1, plan_id=second["id"])
    send("authorize", approver, code=409, plan_id=second["id"], action_id="after-replan")
    lock_spend(api, root, second, owner, approver, cap=12000, revision=revision)
    # The 10000 already executed under the earlier plan count toward the cap; what was cancelled or never authorized does not.
    send("authorize", approver, plan_id=second["id"], action_id="after-replan")
    assert "cap" in send("authorize", approver, code=409, plan_id=second["id"], action_id="one-more")["detail"]


def test_the_lock_ends_with_the_authority_of_its_owner_or_its_approver(api, agency, monkeypatch):
    from app import campaign_operations
    monkeypatch.setattr(campaign_operations, "current_asset", lambda *a, **kw: None)
    owner, base, ((customer, scope), _) = agency
    cid = sorted(scope["campaigns"])[0]
    document = next(d["id"] for d in accepted(api.get(base + "/deliverables", headers=owner["headers"])) if d["campaign_id"] == cid)
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == cid)
    snaps, _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), brand, cid, CASES[0], workflows=(c3_assets.LANDING,))
    root = base + "/campaigns/" + cid
    plan = approved_plan(api, owner, base, root, snaps[0]["id"], 0, 30000)
    send, approver = sandbox_sender(api, root, plan), reader(api, owner, "admin")
    from test_ad_accounts import named_account
    for revision, leaving in enumerate(("owner_id", "approved_by")):
        leaver = reader(api, owner, "admin")
        lock = lock_spend(api, root, plan, owner, leaver if leaving == "approved_by" else approver, cap=10000, revision=revision,
                          owner_id=leaver["id"] if leaving == "owner_id" else None)
        assert lock[leaving] == leaver["id"]
        name = "ad-" + str(revision)
        send("schedule", owner, action_id=name, deliverable_id=document, expected_revision=1, expected_digest="a" * 64, cost_vnd=10,
             due_at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), **named_account(api, root, owner, approver))
        send("authorize", approver, action_id=name)
        change_fixture_membership(api, owner["tenant"], leaver["id"], "viewer")
        assert accepted(api.get(root + "/sandbox", headers=owner["headers"]))["spend_lock"]["in_force"] is False
        assert "no longer" in send("execute", approver, code=409, action_id=name)["detail"]
        send("cancel", owner, action_id=name)
    leaver = reader(api, owner, "admin")
    draft = send("propose_spend_lock", owner, expected_revision=2, cap_vnd=10000, owner_id=leaver["id"], forecast=FORECAST)["value"]
    change_fixture_membership(api, owner["tenant"], leaver["id"], "viewer")
    assert "no longer" in send("approve_spend_lock", approver, code=409, expected_digest=draft["digest"])["detail"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_reviewed_paid_placement_needs_the_lock_even_when_it_is_booked_without_a_cost(api, workforce, monkeypatch):
    """The real QA and group approvals of one ad (SQLite seeds only the worker run); the PostgreSQL journeys lock before they spend."""
    monkeypatch.setenv("AMC_SANDBOX_DISPATCH_KEY", "k" * 40)
    owner, buyer, _, base, *_ = workforce
    doc, snap, plan, editor, other, _ = sqlite_channel(api, workforce, monkeypatch, CASES[1])
    root, approver, walked = base + "/campaigns/" + plan["campaign_id"], reader(api, owner, "admin"), []
    send = sandbox_sender(api, root, plan)

    def place(_owner, _buyer, did, _shared, _plan):
        from test_ad_accounts import named_account
        paying = named_account(api, root, owner, approver)
        assets = accepted(api.get(root + "/engine/plans/" + plan["id"] + "/production", headers=owner["headers"]))["assets"]
        ad = next(a for a in assets if a["kind"] == "ad")
        target = {"contract": "sandbox-capability/1", "mode": "manual", "group": "ad", "channel": "paid_media",
                  "destination": "sandbox_ad_slot", "group_digest": ad["digest"], "action_type": "rehearse_placement"}
        for name, cost in (("paid", 4000), ("booked-free", 0)):
            send("schedule", owner, action_id=name, deliverable_id=did, expected_revision=ad["revision"], target=target, cost_vnd=cost,
                 expected_digest=ad["document_digest"], due_at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), **paying)
            assert "spend lock" in send("authorize", approver, code=409, action_id=name)["detail"]
        lock = lock_spend(api, root, plan, owner, approver, cap=4000)
        for name in ("paid", "booked-free"):
            send("authorize", approver, action_id=name)
            done = send("execute", approver, action_id=name)["value"]
            assert (done["state"], done["spend_lock_digest"], done["sandbox_output"]["external_writes"]) == ("executed", lock["digest"], 0)
            walked.append(name)
        # The local dispatcher is the other way to run an action; it obeys the same lock.
        queue = TestClient(api.app, client=("127.0.0.1", 50000))
        for name, code in (("queued", 409), ("queued-again", 200)):
            send("schedule", owner, action_id=name, deliverable_id=did, expected_revision=ad["revision"], target=target | {"mode": "scheduled"},
                 cost_vnd=0, expected_digest=ad["document_digest"], due_at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), **paying)
            send("authorize", approver, action_id=name)
            if code == 409:
                lock_spend(api, root, plan, owner, approver, cap=4000, revision=1, source="Báo giá mới của kênh.")
            answer = queue.post(root + "/sandbox/dispatch", headers=owner["headers"] | {"X-AMC-Sandbox-Dispatch": "k" * 40}, json={
                "kind": "execute", "request_id": uuid4().hex, "plan_id": plan["id"], "action_id": name})
            assert answer.status_code == code, answer.text[:400]
            assert "changed" in answer.text if code == 409 else answer.json()["value"]["executed_via"] == "local_dispatcher"
            walked.append(name)

    lifecycle(api, base, owner, buyer, other, doc, snap, plan, editor, observe=place)
    assert walked == ["paid", "booked-free", "queued", "queued-again"]
