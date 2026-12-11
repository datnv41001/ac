"""Row 3 of the mandatory negative tests: an identifier in the request body cannot override the verified tenant scope."""

from uuid import uuid4

import pytest

from agency_fixtures import account, create
from app.main import app

ROUTES = ("brands", "campaigns", "deliverables", "actions")


def seed(api):
    """Two tenants, each with one client, brand and campaign."""
    actors = [account(api, label) for label in ("AgencyA", "WorkspaceB")]
    for n, actor in enumerate(actors):
        base = actor["base"] = f"/api/tenants/{actor['tenant']}"
        actor["client"] = create(api, base + "/clients", actor, {"name": f"Client {n}"})["id"]
        actor["brand"] = create(api, base + "/brands", actor, {"client_id": actor["client"], "name": f"Brand {n}"})["id"]
        actor["campaign"] = create(api, base + "/campaigns", actor, {"brand_id": actor["brand"], "name": f"Campaign {n}", "brief": "Synthetic marketing brief",
                                                                      "objective": "Verify body identifiers"})["id"]
    return actors


def body(route, actor, mark):
    return {"brands": lambda: {"client_id": actor["client"], "name": f"Refused brand {mark}"},
            "campaigns": lambda: {"brand_id": actor["brand"], "name": f"Refused campaign {mark}", "brief": "Synthetic marketing brief",
                                  "objective": "Verify body identifiers"},
            "deliverables": lambda: {"campaign_id": actor["campaign"], "title": f"Refused deliverable {mark}", "content": {"brief": "refused"}},
            "actions": lambda: {"campaign_id": actor["campaign"], "action_kind": "publish_social", "payload": {"draft": f"Refused action {mark}"}}}[route]()


def listing(api, actor, route):
    response = api.get(actor["base"] + "/" + route, headers=actor["headers"])
    assert response.status_code == 200, response.text
    return [row["id"] for row in response.json()]


@pytest.mark.parametrize("route", ROUTES)
def test_foreign_identifier_in_body_is_refused_and_changes_nothing(api, route):
    owner, other = seed(api)
    mark = uuid4().hex
    before = {actor["tenant"]: listing(api, actor, route) for actor in (owner, other)}
    response = api.post(owner["base"] + "/" + route, headers=owner["headers"], json=body(route, other, mark))
    assert response.status_code == 404, response.text
    for actor in (owner, other):
        assert listing(api, actor, route) == before[actor["tenant"]]
    # Positive control: the same body with the caller's own identifier is accepted, and only in the caller's tenant.
    accepted = api.post(owner["base"] + "/" + route, headers=owner["headers"], json=body(route, owner, mark))
    assert accepted.status_code == 201, accepted.text
    assert set(listing(api, owner, route)) == set(before[owner["tenant"]]) | {accepted.json()["id"]}
    assert listing(api, other, route) == before[other["tenant"]]


def test_no_request_body_carries_a_tenant_identifier():
    """Read from the app's own schema: the tenant comes from the path and the membership check, never from a body field."""
    schemas = app.openapi()["components"]["schemas"]
    assert "client_id" in schemas["BrandIn"]["properties"]
    assert sorted(name for name, model in schemas.items() if "tenant_id" in model.get("properties", {})) == []
