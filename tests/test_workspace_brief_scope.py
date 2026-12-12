"""Matrix row 3, the business workspace marketing routes: a workspace brief of another scope named in the body cannot be used here."""

from agency_fixtures import create
from c3_task_fixtures import fixture
from knowledge_fixtures import accepted


def test_workspace_brief_of_another_scope_cannot_be_used_here(api):
    actor, base, client, brand, _, _, _, s, _ = fixture(api)
    _, _, _, _, _, _, _, other_s, _ = fixture(api)
    routes = ("/readiness", "/manifests")
    # Another tenant's workspace brief, named under this tenant's brand: refused on both routes.
    foreign = s["params"] | {"workspace_brief_id": other_s["params"]["workspace_brief_id"]}
    for route in routes:
        assert api.post(s["marketing"] + route, headers=actor["headers"], json=foreign).status_code == 404
    # Doubled claims would otherwise be refused with 409; with the foreign brief the answer is still 404, so the scope check runs first.
    assert api.post(s["marketing"] + "/manifests", headers=actor["headers"], json=foreign | {"claims": foreign["claims"] * 2}).status_code == 404
    # This tenant's own brief, named under another brand of the same tenant: refused on both routes.
    second = create(api, base + "/brands", actor, {"client_id": client, "name": "Second brand"})["id"]
    elsewhere = s["marketing"].replace("/brands/" + brand + "/", "/brands/" + second + "/")
    for route in routes:
        assert api.post(elsewhere + route, headers=actor["headers"], json=s["params"]).status_code == 404
    # Control: the tenant's own brief under its own brand passes both routes, and doubled claims are 409 there.
    assert accepted(api.post(s["marketing"] + "/readiness", headers=actor["headers"], json=s["params"])) == {"status": "ready", "guidance": []}
    assert api.post(s["marketing"] + "/manifests", headers=actor["headers"], json=s["params"]).status_code == 201
    assert api.post(s["marketing"] + "/manifests", headers=actor["headers"], json=s["params"] | {"claims": s["params"]["claims"] * 2}).status_code == 409
