"""Identifiers in the body of the three Marketing workspace routes must name records of the caller's own scope (matrix row 3):
`market`, `kpi`, `claims` and `guidelines` are read in the knowledge store of the workspace, and `target` names a campaign and
a brief of this workspace, so a real record of another tenant gets 404 and leaves no command behind. `workspace_brief_id` and
`correction.claim` of a proposal are covered by tests/test_clarification_proposal_scope.py."""
from c3_task_fixtures import fixture as internal_task
from evaluation.c3.recovery_fixture import attestation
from knowledge_fixtures import accepted
from test_clarification_proposal_scope import CASE, workspace_with_price_issue

NOT_FOUND = {"detail": "Knowledge resource not found"}


def task_selection(api):
    """A tenant with an internal landing task: its owner, the Marketing path and the selection of its manifest."""
    owner, base, client, brand, campaign, task, brief, state, guide = internal_task(api)
    return owner, state["marketing"], state["params"]


def outside(own, foreign, fields):
    """Each listed field replaced by the real record of the other tenant, then the whole target of that tenant and each half of it on its own."""
    changes = [(field, foreign[field]) for field in fields]
    return changes + [("target", foreign["target"]), ("target", own["target"] | {"campaign_id": foreign["target"]["campaign_id"]}), ("target", own["target"] | {"brief_id": foreign["target"]["brief_id"]})]


def test_manifest_and_readiness_cannot_select_records_of_another_tenant(api):
    owner, marketing, own = task_selection(api)
    _, _, foreign = task_selection(api)
    for route in ("readiness", "manifests"):
        for field, value in outside(own, foreign, ("market", "kpi", "claims", "guidelines")):
            for _ in range(2):
                response = api.post(marketing + "/" + route, headers=owner["headers"], json=own | {field: value})
                assert response.status_code == 404 and response.json() == NOT_FOUND, (route, field, response.text)
    ready = api.post(marketing + "/readiness", headers=owner["headers"], json=own)
    assert ready.status_code == 200 and ready.json() == {"status": "ready", "guidance": []}
    # Control: the refused requests left no command under the key of this selection, so the selection itself is still accepted;
    # once recorded, the same key refuses other inputs with 409.
    manifest = accepted(api.post(marketing + "/manifests", headers=owner["headers"], json=own))
    assert manifest["id"] and manifest["digest"]
    bound = api.post(marketing + "/manifests", headers=owner["headers"], json=own | {"market": foreign["market"]})
    assert bound.status_code == 409 and bound.json() == {"detail": "Command key already used with different inputs"}


def test_proposal_selection_cannot_name_records_of_another_workspace(api):
    owner, s, issue = workspace_with_price_issue(api)
    _, other, _ = workspace_with_price_issue(api)
    route, proposals = s["marketing"] + "/clarifications/propose", s["marketing"] + "/clarifications"
    for field, value in outside(s["params"], other["params"], ("market", "kpi", "claims")):
        for _ in range(2):
            response = api.post(route, headers=owner["headers"], json={"selection": s["params"] | {field: value}, "correction": attestation(CASE, issue)})
            assert response.status_code == 404 and response.json() == NOT_FOUND, (field, response.text)
    brief = {"workspace_brief_id": s["params"]["workspace_brief_id"]}
    assert accepted(api.get(proposals, headers=owner["headers"], params=brief))["items"] == []
    staged = accepted(api.post(route, headers=owner["headers"], json={"selection": s["params"], "correction": attestation(CASE, issue)}))
    assert staged["offer"]
    assert len(accepted(api.get(proposals, headers=owner["headers"], params=brief))["items"]) == 1
