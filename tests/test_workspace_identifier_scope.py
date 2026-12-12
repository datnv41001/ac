"""Identifiers in the body of the workspace commands must name records of the caller's own scope (matrix row 3, workspace group):
a workspace brief's pinned revisions, a unit-correction approval's proposal and qualification, and a campaign desk grant's subject.
Nothing recorded is observed through the API, as in tests/test_knowledge_identifier_scope.py."""

import json
from pathlib import Path
from uuid import uuid4

from agency_fixtures import account, create
from c3_task_fixtures import internal_workspace
from evaluation.c3.recovery_fixture import attestation, start_recovery
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, bundle, call, revision, scope
from test_business_workspace import post, read
from test_claim_desk import reader

CASE = next(c for c in json.loads((Path(__file__).parent / "evaluation/c3/holdout-v1.json").read_text(encoding="utf8"))["cases"] if c["id"] == "service-01")
STAGED = ("offer", "source", "binding", "claim")


def staged_unit_correction(api):
    """A fresh tenant whose scoped brief waits on one price card with the unit «service»; a correction is proposed, not approved."""
    owner, base, client, brand, campaign = internal_workspace(api)
    s, _ = start_recovery(api, CASE, owner, base, client, brand, campaign)
    check = accepted(api.post(s["marketing"] + "/readiness", headers=owner["headers"], json=s["params"]))
    (issue,) = check["clarifications"]
    correction = attestation(CASE, issue)
    staged = accepted(api.post(s["marketing"] + "/clarifications/propose", headers=owner["headers"], json={"selection": s["params"], "correction": correction}))
    return owner, s, staged


def test_workspace_brief_cannot_pin_a_revision_of_another_tenant(api):
    owner, mine, _, _, _ = bundle(api)
    ui = mine.removesuffix("/knowledge") + "/business-workspace"
    outsider = account(api, "PinOutsider")
    foreign = revision(api, outsider, scope(api, outsider, "Pin other tenant"), "far-blue", "product", {"name": "Far tile"})["id"]
    own = revision(api, owner, mine, "own-blue", "product", {"name": "Own tile", "sku": "OT-1"})["id"]
    fields = dict(title="Planning study", expected_revision=0, expected_company_revision=0)
    before = read(api, ui, owner)["briefs"]
    for selections in ({"product": foreign}, {"product": own, "audience": foreign}):
        body = dict(key=uuid4().hex, **fields, selections=selections)
        refused = api.post(ui + "/briefs", headers=owner["headers"], json=body)
        assert (refused.status_code, api.post(ui + "/briefs", headers=owner["headers"], json=body).status_code) == (422, 422), refused.text
        assert api.get(ui + "/commands/" + body["key"], headers=owner["headers"]).status_code == 404
        assert read(api, ui, owner)["briefs"] == before
    created = post(api, ui + "/briefs", owner, **fields, selections={"product": own})
    assert created["selections"]["product"]["available"] is True
    assert [row["id"] for row in read(api, ui, owner)["briefs"]] == [created["id"], *[row["id"] for row in before]]


def test_unit_approval_cannot_use_a_proposal_or_a_qualification_of_another_tenant(api):
    owner, s, staged = staged_unit_correction(api)
    reviewer, path, marketing = s["commercial_reviewer"], s["path"], s["marketing"]
    _, far_scope, _ = staged_unit_correction(api)
    far = accepted(api.get(far_scope["marketing"] + "/clarifications", headers=far_scope["commercial_reviewer"]["headers"]))["items"][0]["proposal"]
    far_mandate = far_scope["mandates"]["unclassified"]
    assert far_mandate != s["mandates"]["unclassified"]

    def pending():
        return accepted(api.get(marketing + "/clarifications", headers=reviewer["headers"]))["items"][0]["proposal"]

    def states():
        return [accepted(api.get(path + "/revisions/" + staged[kind], headers=owner["headers"]))["state"] for kind in STAGED]

    def saved():
        return accepted(api.get(marketing + "/clarifications", headers=owner["headers"], params={"workspace_brief_id": s["params"]["workspace_brief_id"]}))["items"]

    def decide(key, **changes):
        return api.post(marketing + "/clarifications/approve", headers=reviewer["headers"], json=dict(key=key, proposal=current["id"], qualification_revision=current["qualifications"][0], reason="Đối chiếu đơn vị.") | changes)

    def event(qualification_revision):
        claim = accepted(api.get(path + "/revisions/" + staged["claim"], headers=owner["headers"]))
        return call(api, reviewer, path, f"/revisions/{staged['claim']}/events", state="approved", expected_digest=claim["digest"], expected_sequence=0, reason="Đối chiếu đơn vị.", qualification_revision=qualification_revision)

    current = pending()
    assert (current["claim"], current["state"], states()) == (staged["claim"], "draft", ["draft"] * 4)
    assert [item["status"] for item in saved()] == ["draft"]
    key = uuid4().hex
    assert (decide(key, proposal=far["id"]).status_code, decide(key, proposal=far["id"]).status_code) == (404, 404)
    key = uuid4().hex
    assert (decide(key, qualification_revision=far_mandate).status_code, decide(key, qualification_revision=far_mandate).status_code) == (404, 404)
    assert event(far_mandate).status_code == 404
    assert (pending()["state"], states(), [item["status"] for item in saved()]) == ("draft", ["draft"] * 4, ["draft"])
    # The mandate of this scope passes the lookup; the claim still waits on its binding.
    assert event(current["qualifications"][0]).status_code == 409
    assert states() == ["draft"] * 4
    key = uuid4().hex
    resolved = accepted(decide(key))
    assert accepted(decide(key)) == resolved
    assert (states(), [item["status"] for item in saved()]) == (["approved"] * 4, ["approved"])
    assert accepted(api.get(marketing + "/clarifications", headers=reviewer["headers"]))["items"] == []


def test_campaign_grant_cannot_name_a_subject_without_an_internal_role(api):
    owner, outsider = account(api, "GrantOwner"), account(api, "GrantOutsider")
    base = "/api/tenants/" + owner["tenant"]
    client = create(api, base + "/clients", owner, {"name": "Grant client"})["id"]
    brand = create(api, base + "/brands", owner, {"client_id": client, "name": "Grant brand"})["id"]
    campaign = create(api, base + "/campaigns", owner, dict(brand_id=brand, name="Campaign", brief="Synthetic brief", objective="Product enquiries"))["id"]
    desk = base + "/campaigns/" + campaign + "/business-desk"
    viewer, editor = account(api, "GrantViewer"), reader(api, owner, "editor")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], client_id=client, role="client_viewer")

    def grant(subject, key=None):
        key = key or uuid4().hex
        return key, api.post(desk + "/grants", headers=owner["headers"], json=dict(key=key, subject=subject, role="marketing_operator", enabled=True, expected_revision=0))

    def listed():
        return accepted(api.get(desk + "/grants", headers=owner["headers"]))

    before = listed()
    assert before == []
    for subject in (outsider["id"], viewer["id"]):
        key, refused = grant(subject)
        assert (refused.status_code, grant(subject, key)[1].status_code) == (404, 404), refused.text
        assert listed() == before
    key, granted = grant(editor["id"])
    created = accepted(granted)
    assert accepted(grant(editor["id"], key)[1]) == created
    assert [(row["subject"], row["enabled"], row["effective"]) for row in listed()] == [(editor["id"], True, True)]
