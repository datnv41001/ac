"""Identifiers in the body of the knowledge commands must name records of the caller's own scope (matrix row 3).

Nothing recorded is observed through the API on both arms: the command receipt of a refused key stays absent, the same
request sent again is refused again (a recorded command would replay its result), and history and dependent snapshots
stay as they were. The control of each test moves those observations, so they are not empty."""

from uuid import uuid4

from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, bundle, call, revision, scope
from test_business_workspace import post, read, workspace


def company_area(api, actor, label):
    return workspace(api, actor, label)[0].rsplit("/", 1)[0] + "/company-objectives"


def target_in(api, actor, path):
    """A campaign brief of the scope that ``path`` names, in the shape the preview target takes."""
    tenant, cid, bid = path.split("/")[3], path.split("/")[5], path.split("/")[7]
    base = "/api/tenants/" + tenant
    viewer = account(api, "Recipient" + uuid4().hex[:8])
    invite_member(api, base, actor["headers"], viewer["headers"], email=viewer["email"], client_id=cid, role="client_viewer")
    campaign = create(api, base + "/campaigns", actor, dict(brand_id=bid, name="Campaign", brief="New tile description", objective="Product enquiries"))
    brief = create(api, base + "/workforce/briefs", actor, dict(campaign_id=campaign["id"], recipient_id=viewer["id"], title="Check brief"))
    return {"campaign_id": campaign["id"], "brief_id": brief["id"]}


def impact(api, actor, path, row):
    return api.get(path + "/revisions/" + row["id"] + "/impact", headers=actor["headers"]).json()


def test_event_cannot_prefer_a_revision_of_another_scope(api):
    owner = account(api, "PreferenceOwner")
    mine, other_client = scope(api, owner, "Preference own client"), scope(api, owner, "Preference other client")
    outsider = account(api, "PreferenceOutsider")
    other_tenant = scope(api, outsider, "Preference other tenant")

    def policies(path, actor):
        product = revision(api, actor, path, "ceramic", "product", {"name": "Tile", "sku": "T"})
        market = revision(api, actor, path, "vn", "market", {"name": "Vietnam", "locales": ["vi-VN"]})
        place = dict(product=product["id"], market=market["id"], locale="vi-VN", channel="web", region="HN")
        return [revision(api, actor, path, name, "policy", {"placement": place, "warranty": "12 months"}) for name in ("standard", "extended")]

    def retire(**changes):
        return call(api, owner, mine, f"/revisions/{first['id']}/events", state="superseded", expected_digest=first["digest"], expected_sequence=1, reason="Replaced by the extended terms", **changes)

    def history():
        return api.get(mine + "/revisions/" + first["id"] + "/events", headers=owner["headers"]).json()

    first, second = policies(mine, owner)
    foreign = [policies(other_client, owner)[0], policies(other_tenant, outsider)[0]]
    before = history()
    for preferred in foreign:
        key = uuid4().hex
        refused = retire(key=key, preferred_revision=preferred["id"])
        assert (refused.status_code, retire(key=key, preferred_revision=preferred["id"]).status_code) == (404, 404), refused.text
        assert api.get(mine + "/claim-desk/commands/" + key, headers=owner["headers"]).status_code == 404
        assert history() == before
    key = uuid4().hex
    accepted(retire(key=key, preferred_revision=second["id"]))
    assert api.get(mine + "/claim-desk/commands/" + key, headers=owner["headers"]).json() == {"kind": "policy", "id": first["id"]}
    assert [event["preferred_revision"] for event in history() if event["state"] == "superseded"] == [second["id"]]


def test_preview_cannot_use_claims_or_a_target_of_another_scope(api):
    owner, mine, _, claim, _ = bundle(api)
    outsider = account(api, "PreviewOutsider")
    outside = scope(api, outsider, "Preview other tenant")
    foreign = [(actor, path, bundle(api, actor, path)[3]) for actor, path in ((owner, scope(api, owner, "Preview other client")), (outsider, outside))]
    target = target_in(api, owner, mine)
    foreign_target = target_in(api, outsider, outside)
    watched = [(owner, mine, claim), *foreign]
    before = [impact(api, *row) for row in watched]
    mixed = (target | {"brief_id": foreign_target["brief_id"]}, target | {"campaign_id": foreign_target["campaign_id"]})
    cases = [([row["id"]], target) for _, _, row in foreign] + [([claim["id"]], where) for where in (foreign_target, *mixed)]
    for claims, where in cases:
        body = dict(key=uuid4().hex, claims=claims, target=where)
        refused = api.post(mine + "/previews", headers=owner["headers"], json=body)
        assert (refused.status_code, api.post(mine + "/previews", headers=owner["headers"], json=body).status_code) == (404, 404), refused.text
        assert [impact(api, *row) for row in watched] == before
    body = dict(key=uuid4().hex, claims=[claim["id"]], target=target)
    assert api.post(outside + "/previews", headers=outsider["headers"], json=body).status_code == 404
    assert [impact(api, *row) for row in watched] == before
    created = accepted(api.post(mine + "/previews", headers=owner["headers"], json=body))
    assert api.post(mine + "/previews", headers=owner["headers"], json=body).json() == created
    assert created["target"]["kind"] == "campaign_brief" and created["target"]["brief_id"] == target["brief_id"]
    after = [impact(api, *row) for row in watched]
    assert after[1:] == before[1:] and len(after[0]["snapshots"]) == len(before[0]["snapshots"]) + 1


def test_claim_draft_cannot_bind_a_source_of_another_scope(api):
    owner, mine, source, _, _ = bundle(api)
    desk = mine + "/claim-desk"
    statement = api.get(mine + "/revisions/" + source["id"], headers=owner["headers"]).json()["data"]["entries"][0]["assertion"]
    outsider = account(api, "DraftOutsider")

    def draft(source_revision):
        key = uuid4().hex
        response = api.post(desk + "/drafts", headers=owner["headers"], json=dict(key=key, expected_revision=0, source_revision=source_revision, locator="row 2", assertion=statement))
        return key, response

    def claims():
        return api.get(mine + "/revisions?kind=claim", headers=owner["headers"]).json()

    foreign = [bundle(api, actor, path)[2] for actor, path in ((owner, scope(api, owner, "Draft other client")), (outsider, scope(api, outsider, "Draft other tenant")))]
    before = claims()
    for row in foreign:
        key, response = draft(row["id"])
        assert response.status_code == 404, response.text
        assert api.get(desk + "/commands/" + key, headers=owner["headers"]).status_code == 404
        assert claims() == before
    key, response = draft(source["id"])
    created = accepted(response)
    assert created["kind"] == "claim"
    assert api.get(desk + "/commands/" + key, headers=owner["headers"]).json() == {"kind": "claim", "id": created["id"]}
    assert [row["id"] for row in claims()] == [created["id"], *[row["id"] for row in before]]


def test_company_objective_cannot_revise_a_subject_of_another_client_or_tenant(api):
    owner, outsider = account(api, "ObjectiveSubjectOwner"), account(api, "ObjectiveSubjectOutsider")
    mine, other_client, other_tenant = company_area(api, owner, "Own client"), company_area(api, owner, "Other client"), company_area(api, outsider, "Other tenant")
    root = post(api, mine, owner, name="Own inquiries", owner="Sales", expected_revision=0)
    foreign = [post(api, area, actor, name="Other inquiries", owner="Sales", expected_revision=0) for area, actor in ((other_client, owner), (other_tenant, outsider))]
    areas = ((mine, owner), (other_client, owner), (other_tenant, outsider))

    def subjects():
        return [[item["subject"] for item in read(api, area, actor)["items"]] for area, actor in areas]

    before = subjects()
    for area, actor, subject in ((mine, owner, foreign[0]["subject"]), (mine, owner, foreign[1]["subject"]), (other_tenant, outsider, root["subject"])):
        key = uuid4().hex
        response = api.post(area, headers=actor["headers"], json=dict(key=key, expected_revision=1, subject=subject, name="Taken over", owner="Sales"))
        assert response.status_code == 404, response.text
        assert api.get(area + "/commands/" + key, headers=actor["headers"]).status_code == 404
        assert subjects() == before
    key = uuid4().hex
    revised = accepted(api.post(mine, headers=owner["headers"], json=dict(key=key, expected_revision=1, subject=root["subject"], name="Own inquiries v2", owner="Sales")))
    assert (revised["revision"], revised["subject"]) == (2, root["subject"])
    assert api.get(mine + "/commands/" + key, headers=owner["headers"]).json() == revised
    assert [[item["revision"] for item in read(api, area, actor)["items"]] for area, actor in areas] == [[2], [1], [1]]
