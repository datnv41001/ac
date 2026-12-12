"""Row 3 of the negative test matrix for a unit-price correction proposal: the workspace brief of the selection and the corrected
claim must belong to this workspace and to this selection. Another tenant on the route is covered by
``tests/test_c3_clarification.py``."""
import json
from pathlib import Path
from uuid import uuid4

from c3_task_fixtures import internal_workspace
from evaluation.c3.recovery_fixture import attestation, start_recovery
from knowledge_fixtures import accepted

CASE = next(c for c in json.loads((Path(__file__).parent / "evaluation/c3/holdout-v1.json").read_text(encoding="utf8"))["cases"]
            if c["id"] == "service-01")


def workspace_with_price_issue(api):
    """A new tenant whose brief is blocked on one price card with the unit «service»; no model is called."""
    owner, base, client, brand, campaign = internal_workspace(api)
    s, _ = start_recovery(api, CASE, owner, base, client, brand, campaign)
    first = accepted(api.post(s["marketing"] + "/readiness", headers=owner["headers"], json=s["params"]))
    assert first["status"] == "needs_input" and len(first["clarifications"]) == 1
    return owner, s, first["clarifications"][0]


def test_proposal_cannot_use_a_brief_or_claim_outside_its_selection(api):
    owner, s, issue = workspace_with_price_issue(api)
    other_owner, other, other_issue = workspace_with_price_issue(api)
    selected = s["params"]
    correction = attestation(CASE, issue)
    assert other_issue["claim"] not in selected["claims"]
    assert other["params"]["workspace_brief_id"] != selected["workspace_brief_id"]

    def propose(body):
        return api.post(s["marketing"] + "/clarifications/propose", headers=owner["headers"], json=body)

    def proposals(who, base, brief):
        return accepted(api.get(base + "/clarifications", headers=who["headers"], params={"workspace_brief_id": brief}))["items"]

    proposal = {"selection": selected, "correction": correction}
    # The claim is real, but it is not in this selection: it belongs to another workspace.
    assert propose(proposal | {"correction": correction | {"claim": other_issue["claim"]}}).status_code == 404
    # The workspace brief is real but of another workspace, or well-formed and unknown.
    for brief in (other["params"]["workspace_brief_id"], str(uuid4())):
        assert propose(proposal | {"selection": selected | {"workspace_brief_id": brief}}).status_code == 404
    assert proposals(owner, s["marketing"], selected["workspace_brief_id"]) == []
    assert proposals(other_owner, other["marketing"], other["params"]["workspace_brief_id"]) == []
    assert accepted(api.get(s["marketing"] + "/clarifications", headers=s["commercial_reviewer"]["headers"]))["items"] == []
    staged = accepted(propose(proposal))
    assert accepted(propose(proposal)) == staged
