"""Matrix row 3, the engine plans: a manifest of another tenant named in the body cannot make a plan of this tenant."""

from uuid import uuid4

from agency_fixtures import account, make_client_data
from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from identity_fixtures import invite_member
from knowledge_fixtures import accepted


def lab(api, name):
    """One tenant with a client viewer, a client, a brand, a campaign and an approved manifest of the first case."""
    owner, reader = account(api, name), account(api, name + "Reader")
    base = "/api/tenants/" + owner["tenant"]
    data = make_client_data(api, base, owner, name)
    campaign = sorted(data["campaigns"])[0]
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == campaign)
    invite_member(api, base, owner["headers"], reader["headers"], email=reader["email"], role="client_viewer", client_id=next(iter(data["clients"])))
    snaps, _ = prepare_inputs(api, owner, reader, next(iter(data["clients"])), brand, campaign, CASES[0], workflows=(c3_assets.RESEARCH,))
    return owner, base + f"/campaigns/{campaign}/engine", snaps[0]["id"]


def proposal(manifest):
    return {"key": uuid4().hex, "expected_revision": 0, "manifest_ids": [manifest], "duration_days": 14, "budget_vnd": 50000, "target_outcome": CASES[0]["kpi"]}


def test_plan_cannot_be_made_from_a_manifest_of_another_tenant(api):
    first, second = lab(api, "AgencyOne"), lab(api, "AgencyTwo")
    # Each tenant names the manifest of the other one: refused, and no plan is left behind.
    for mine, theirs in ((first, second), (second, first)):
        owner, engine, _ = mine
        refused = api.post(engine + "/plans", headers=owner["headers"], json=proposal(theirs[2]))
        assert refused.status_code == 404, refused.text
        state = api.get(engine + "/planner", headers=owner["headers"]).json()
        assert (state["active"], state["proposed"]) == (None, None)
    # Control: each tenant makes a plan from its own manifest, and the planner then shows it as proposed.
    for owner, engine, own in (first, second):
        assert api.post(engine + "/plans", headers=owner["headers"], json=proposal(own)).status_code == 201
        assert api.get(engine + "/planner", headers=owner["headers"]).json()["proposed"] is not None
