"""Identifiers in the body of the workforce commands must name records of the caller's own scope (matrix row 3, workforce group):
queueing a brief reads `knowledge_manifest.id` in the knowledge store of the brief's own scope (`c3_boundaries.checked` →
`c3_projection.unpack`), so a manifest captured for another tenant is not found on either send and no run is recorded.
A registry workflow is planned on the PostgreSQL worker pool only; on SQLite the route refuses before the manifest lookup,
alike for a manifest of another tenant and for the brief's own."""
from c3_fixtures import capture
from c3_task_fixtures import fixture as internal_task


def scoped(api):
    """An internal landing task of a fresh tenant, with the manifest captured for it and its registry workflow."""
    owner, base, client, brand, campaign, task, brief, state, guide = internal_task(api)
    return owner, base, brief, state["params"]["workflow"], capture(api, owner, state)


def test_queue_cannot_use_a_knowledge_manifest_of_another_tenant(api, request):
    owner, base, brief, workflow, own = scoped(api)
    _, _, _, _, foreign = scoped(api)
    runs, route = base + "/workforce/runs", base + "/workforce/briefs/" + brief["id"] + "/run"

    def send(manifest):
        body = {"knowledge_manifest": {"id": manifest["id"], "digest": manifest["digest"]}, "registry_workflow": workflow, "workflow": "dynamic-v1", "budget_microusd": 0}
        return api.post(route, headers=owner["headers"], json=body)

    assert api.get(runs, headers=owner["headers"]).json() == []
    if request.node.callspec.params["api"] == "sqlite":
        for manifest in (foreign, own):
            response = send(manifest)
            assert response.status_code == 409 and response.json() == {"detail": "Dynamic planning requires the PostgreSQL worker pool"}
        assert api.get(runs, headers=owner["headers"]).json() == []
        return
    for _ in range(2):
        response = send(foreign)
        assert response.status_code == 404 and response.json() == {"detail": "Knowledge resource not found"}
    assert api.get(runs, headers=owner["headers"]).json() == []
    # Control: the manifest captured for this brief passes the lookup and stops at the registry pin, which a tenant outside the worker pool does not hold.
    response = send(own)
    assert response.status_code == 409 and response.json() == {"detail": "Required workflow skills are unavailable"}
    assert api.get(runs, headers=owner["headers"]).json() == []
