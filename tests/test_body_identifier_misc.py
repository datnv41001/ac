"""Row 3 of the mandatory negative tests, remaining simple routes: internal tasks, the workspace request key, the closed member route."""

from uuid import uuid4

from agency_fixtures import account, create
from c3_task_fixtures import INTENT, internal_workspace


def test_internal_task_rejects_a_campaign_of_another_tenant(api):
    owner, base, _, _, campaign = internal_workspace(api)
    other = account(api, "AgencyB")
    other_base = other["base"] = f"/api/tenants/{other['tenant']}"
    other["client"] = create(api, other_base + "/clients", other, {"name": "Client B"})["id"]
    other["brand"] = create(api, other_base + "/brands", other, {"client_id": other["client"], "name": "Brand B"})["id"]
    other["campaign"] = create(api, other_base + "/campaigns", other, {"brand_id": other["brand"], "name": "Campaign B", "brief": "Synthetic marketing brief",
                                                                        "objective": "Verify internal tasks"})["id"]

    def task(client, campaign_id):
        return {"key": uuid4().hex, "campaign_id": campaign_id, "intent": INTENT}

    response = api.post(base + "/workforce/internal-tasks", headers=owner["headers"], json=task(owner, other["campaign"]))
    assert response.status_code == 404, response.text
    # An agency tenant has no internal tasks at all, even for its own campaign.
    response = api.post(other_base + "/workforce/internal-tasks", headers=other["headers"], json=task(other, other["campaign"]))
    assert response.status_code == 404, response.text
    accepted = api.post(base + "/workforce/internal-tasks", headers=owner["headers"], json=task(owner, campaign))
    assert accepted.status_code == 201, accepted.text


def test_workspace_request_key_of_another_user_opens_only_the_callers_own_workspace(api):
    first, second = account(api, "AgencyA"), account(api, "WorkspaceB")
    body = {"request_id": str(uuid4()), "organization_name": "Studio shared key", "mode": "agency"}
    opened = api.post("/api/me/workspaces", headers=first["headers"], json=body)
    assert opened.status_code == 201, opened.text
    again = api.post("/api/me/workspaces", headers=first["headers"], json=body)
    assert again.status_code == 201 and again.json() == opened.json()
    assert api.post("/api/me/workspaces", headers=first["headers"], json=body | {"organization_name": "Another name"}).status_code == 409
    copied = api.post("/api/me/workspaces", headers=second["headers"], json=body)
    assert copied.status_code == 201 and copied.json()["tenant_id"] != opened.json()["tenant_id"]
    mine = api.get("/api/me", headers=first["headers"]).text
    theirs = api.get("/api/me", headers=second["headers"]).text
    assert opened.json()["tenant_id"] in mine and opened.json()["tenant_id"] not in theirs
    assert copied.json()["tenant_id"] in theirs and copied.json()["tenant_id"] not in mine


def test_closed_member_route_refuses_before_looking_at_the_client_identifier(api):
    owner, other = account(api, "AgencyA"), account(api, "WorkspaceB")
    base = f"/api/tenants/{owner['tenant']}"
    foreign_client = create(api, f"/api/tenants/{other['tenant']}/clients", other, {"name": "Client B"})["id"]
    body = {"email": f"someone-{uuid4().hex}@example.com", "role": "client_viewer", "client_id": foreign_client}
    assert api.post(base + "/members", headers=owner["headers"], json=body).status_code == 410
    # Someone outside the tenant is refused as a non-member (404 hides the tenant) before the route's own 410.
    assert api.post(base + "/members", headers=other["headers"], json=body).status_code == 404


def test_closed_strategy_route_tells_a_campaign_of_another_tenant_from_nothing_else(api):
    """The route answers 410 for a campaign of the caller, so no sweep can use it. Another tenant's campaign reads as one that does not exist."""
    owner, other = account(api, "AgencyA"), account(api, "WorkspaceB")
    made = []
    for who in (owner, other):
        base = f"/api/tenants/{who['tenant']}"
        client = create(api, base + "/clients", who, {"name": "Client"})["id"]
        brand = create(api, base + "/brands", who, {"client_id": client, "name": "Brand"})["id"]
        made.append(create(api, base + "/campaigns", who, {"brand_id": brand, "name": "Campaign", "brief": "Synthetic marketing brief", "objective": "Verify the closed route"})["id"])

    def ask(tenant, campaign):
        answer = api.post(f"/api/tenants/{tenant}/campaigns/{campaign}/strategy", headers=owner["headers"])
        return answer.status_code, answer.json()

    assert ask(owner["tenant"], made[0])[0] == 410
    nowhere = ask(owner["tenant"], str(uuid4()))
    assert nowhere[0] == 404 and ask(owner["tenant"], made[1]) == nowhere
    assert ask(other["tenant"], made[1])[0] == ask(str(uuid4()), made[1])[0] == 404
