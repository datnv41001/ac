"""Row 3 of the mandatory negative tests, grant routes: an identifier in the body cannot give rights over another tenant's object."""

from agency_fixtures import account, create
from identity_fixtures import invite_member


def tenants(api):
    """Two tenants with a client, a brand and a campaign each, and one client viewer who belongs only to the first."""
    owner, other = account(api, "AgencyA"), account(api, "WorkspaceB")
    for n, actor in enumerate((owner, other)):
        base = actor["base"] = f"/api/tenants/{actor['tenant']}"
        actor["client"] = create(api, base + "/clients", actor, {"name": f"Client {n}"})["id"]
        actor["brand"] = create(api, base + "/brands", actor, {"client_id": actor["client"], "name": f"Brand {n}"})["id"]
        actor["campaign"] = create(api, base + "/campaigns", actor, {"brand_id": actor["brand"], "name": f"Campaign {n}", "brief": "Synthetic marketing brief",
                                                                      "objective": "Verify grants"})["id"]
    reader = account(api, "Reader")
    invite_member(api, owner["base"], owner["headers"], reader["headers"], email=reader["email"], role="client_viewer", client_id=owner["client"])
    return owner, other, reader


def grants(api, actor):
    response = api.get(actor["base"] + "/recipients", headers=actor["headers"])
    assert response.status_code == 200, response.text
    return [(row["user_id"], row["client_id"], row["brand_id"], row["campaign_id"], row["can_comment"], row["can_decide"]) for row in response.json()]


def test_review_rights_cannot_point_at_another_tenants_brand_or_campaign(api):
    owner, other, reader = tenants(api)
    path = owner["base"] + f"/members/{reader['id']}/review-rights"
    kept = [(reader["id"], owner["client"], owner["brand"], None, False, False)]
    own = {"can_comment": False, "can_decide": False, "brand_id": owner["brand"]}
    assert api.put(path, headers=owner["headers"], json=own).status_code == 200
    assert grants(api, owner) == kept
    # A wider right tied to the other tenant's brand, and a campaign of the other tenant under our own brand.
    for foreign in ({"brand_id": other["brand"], "can_decide": True}, {"brand_id": owner["brand"], "campaign_id": other["campaign"], "can_decide": True}):
        response = api.put(path, headers=owner["headers"], json=own | foreign)
        assert response.status_code == 404, response.text
    # The other tenant's administrator on the same member.
    assert api.put(other["base"] + f"/members/{reader['id']}/review-rights", headers=other["headers"], json=own).status_code == 404
    assert grants(api, owner) == kept and grants(api, other) == []


def test_client_scope_cannot_be_set_to_another_tenants_client(api):
    owner, other, reader = tenants(api)
    path = owner["base"] + f"/members/{reader['id']}/client-scope"
    response = api.put(path, headers=owner["headers"], json={"client_id": other["client"]})
    assert response.status_code == 404, response.text
    assert api.put(other["base"] + f"/members/{reader['id']}/client-scope", headers=other["headers"], json={"client_id": other["client"]}).status_code == 404
    assert grants(api, owner) == [(reader["id"], owner["client"], None, None, False, False)]
    assert api.put(path, headers=owner["headers"], json={"client_id": owner["client"]}).status_code == 200


def test_invitation_cannot_name_another_tenants_client_brand_or_campaign(api):
    owner, other, _ = tenants(api)
    path = owner["base"] + "/invitations"
    visitor = account(api, "Visitor")
    own = {"email": visitor["email"], "role": "client_viewer", "client_id": owner["client"]}
    for foreign in ({"client_id": other["client"]}, {"brand_id": other["brand"]}, {"brand_id": other["brand"], "campaign_id": other["campaign"]}):
        response = api.post(path, headers=owner["headers"], json=own | foreign)
        assert response.status_code == 404, response.text
    pending = api.get(path, headers=owner["headers"])
    assert pending.status_code == 200 and pending.json() == []
    accepted = api.post(path, headers=owner["headers"], json=own | {"brand_id": owner["brand"]})
    assert accepted.status_code == 201, accepted.text


def test_workforce_brief_rejects_a_foreign_campaign_or_recipient(api):
    owner, other, reader = tenants(api)
    path = owner["base"] + "/workforce/briefs"
    own = {"title": "Refused brief", "campaign_id": owner["campaign"], "recipient_id": reader["id"]}
    for foreign in ({"campaign_id": other["campaign"]}, {"recipient_id": other["id"]}):
        response = api.post(path, headers=owner["headers"], json=own | foreign)
        assert response.status_code == 404, response.text
    accepted = api.post(path, headers=owner["headers"], json=own)
    assert accepted.status_code == 201, accepted.text
