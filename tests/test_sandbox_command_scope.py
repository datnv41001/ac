"""Matrix row 3, the sandbox commands and the dispatch service: a plan of another tenant named under this campaign is refused, an action
this campaign never commissioned cannot be decided here, and the dispatch route answers to the loopback service only."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx

from agency_fixtures import account, make_client_data
from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from identity_fixtures import invite_member
from knowledge_fixtures import accepted


def lab(api, name):
    owner, viewer = account(api, name), account(api, name + "Reader")
    base = "/api/tenants/" + owner["tenant"]
    data = make_client_data(api, base, owner, name)
    campaign = sorted(data["campaigns"])[0]
    client = next(iter(data["clients"]))
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == campaign)
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="client_viewer", client_id=client)
    return owner, base, campaign, client, brand, viewer


def commission(api, owner, base, campaign, client, brand, viewer):
    """An approved plan, through the ordinary planner route."""
    snaps, _ = prepare_inputs(api, owner, viewer, client, brand, campaign, CASES[1], workflows=(c3_assets.LANDING,))
    root = base + "/campaigns/" + campaign
    draft = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "target_outcome": CASES[1]["kpi"], "budget_vnd": 30000,
        "duration_days": 30, "secondary_rfq": True, "manifest_ids": [s["id"] for s in snaps]}))
    accepted(api.post(root + "/engine/plans/" + draft["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": draft["digest"]}))
    return root, draft


def test_command_cannot_name_a_plan_of_another_tenant_and_dispatch_is_loopback_only(api, monkeypatch):
    owner, base, campaign, client, brand, viewer = lab(api, "SandboxOne")
    other = lab(api, "SandboxTwo")
    root, plan = commission(api, owner, base, campaign, client, brand, viewer)
    _, foreign = commission(api, *other)
    path = root + "/sandbox"

    def send(kind, *, code=200, plan_id=plan["id"], key=None, **fields):
        answer = api.post(path + "/commands", headers=owner["headers"],
                          json={"kind": kind, "request_id": key or uuid4().hex, "plan_id": plan_id, **fields})
        assert answer.status_code == code, (kind, answer.status_code, answer.text[:300])
        return answer.json()

    now = datetime.now(timezone.utc)
    lead = {"rfq_id": "machine-quote", "product_id": plan["product_id"], "unit": "machine", "quantity": "2", "location": None,
            "required_date": (now.date() + timedelta(days=3)).isoformat(), "contact_purpose": "quote_request",
            "occurred_at": now.isoformat(), "details": {"schema_id": "service_v1", "service_scope": "Inspection", "equipment_type": "Industrial pump"}}
    # The other tenant's real plan, named under this campaign: refused. Nothing is recorded under that request id, because the same
    # request id is then accepted here as a new request.
    send("rfq", plan_id=foreign["id"], key="received-after-retry", **lead, code=409)
    recorded = send("rfq", key="received-after-retry", **lead)
    assert recorded["id"]
    # An action this campaign never commissioned cannot be authorized, executed or cancelled here.
    for kind in ("authorize", "execute", "cancel"):
        send(kind, action_id="service-preview", code=404)
    assert "service-preview" not in {row["id"] for row in accepted(api.get(path, headers=owner["headers"]))["actions"]}
    # The dispatch service. Without the service key in the environment the route answers 404 to any caller. With the key set it
    # still answers 404 to a caller that is not on loopback (the SQLite arm uses an in-process client). A caller on loopback (the
    # PostgreSQL arm runs a real server) passes the gate and reaches the command checks, which refuse the other tenant's plan with 409.
    body = {"kind": "execute", "request_id": uuid4().hex, "plan_id": foreign["id"], "action_id": "service-preview"}
    assert api.post(path + "/dispatch", headers=owner["headers"] | {"X-AMC-Sandbox-Dispatch": "x" * 64}, json=body).status_code == 404
    secret = uuid4().hex + uuid4().hex
    monkeypatch.setenv("AMC_SANDBOX_DISPATCH_KEY", secret)
    assert api.post(path + "/dispatch", headers=owner["headers"], json=body).status_code == 404
    signed = owner["headers"] | {"X-AMC-Sandbox-Dispatch": secret}
    # The client of a test has an address of its own (postgres_api), which the gate does not know: refused with the right key as well.
    assert api.post(path + "/dispatch", headers=signed, json=body).status_code == 404
    if type(api).__name__ != "TestClient":
        with httpx.Client(base_url=api.base_url, timeout=10, trust_env=False) as service:
            admitted = service.post(path + "/dispatch", headers=signed, json=body)
        assert admitted.status_code == 409, admitted.text[:200]
    # The refused dispatch recorded nothing under its request id: the same id is free for a new command here.
    accepted(api.post(path + "/commands", headers=owner["headers"],
                     json={"kind": "rfq", "request_id": body["request_id"], "plan_id": plan["id"], **lead, "rfq_id": "second-quote"}))
