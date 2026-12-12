"""Matrix row 3, the knowledge authorize route: a receipt and a campaign target of another scope, named in the body, cannot be used here."""

from uuid import uuid4

from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, bundle, call, scope
from test_knowledge_authorize_scope import lab, queue
from test_workforce import DATA

NOT_FOUND = {"detail": "Knowledge resource not found"}
DIFFERS = {"detail": "Snapshot target differs; a brand foundation receipt cannot authorize campaign work"}
BOUND = {"detail": "Command key already used with different inputs"}


def send(api, owner, path, key, snapshot, operation, **fields):
    """One authorization request under `key`; `fields` name a receipt or a target."""
    return api.post(path + "/authorize", headers=owner["headers"], json=dict(key=key, operation=operation, snapshot_id=snapshot["id"], digest=snapshot["digest"], **fields))


def campaign_target(api, actor, path):
    """A campaign and its brief under the client and brand that `path` names; the brief is submitted by its recipient."""
    tenant, client, brand = (path.split("/")[at] for at in (3, 5, 7))
    base = "/api/tenants/" + tenant
    viewer = account(api, "Viewer" + uuid4().hex[:8])
    invite_member(api, base, actor["headers"], viewer["headers"], email=viewer["email"], client_id=client, role="client_viewer")
    campaign = create(api, base + "/campaigns", actor, dict(brand_id=brand, name="Campaign", brief="New tile description", objective="Product enquiries"))
    brief = create(api, base + "/workforce/briefs", actor, dict(campaign_id=campaign["id"], recipient_id=viewer["id"], title="Check brief"))
    assert api.put(base + "/workforce/briefs/" + brief["id"] + "/submission", headers=viewer["headers"], json=DATA).status_code == 200
    return {"campaign_id": campaign["id"], "brief_id": brief["id"]}


def test_authorization_cannot_stand_on_a_receipt_of_another_tenant(api):
    owner, path, own = lab(api, "ReceiptOne")
    receipt = accepted(queue(api, owner, path, own))
    outsider, outside, foreign = lab(api, "ReceiptTwo")
    foreign_receipt = accepted(queue(api, outsider, outside, foreign))
    # The queue receipt of another tenant, offered as the authority that moves this tenant's preview on to question answering.
    key = uuid4().hex
    answers = [send(api, owner, path, key, own, "qa", previous_receipt=foreign_receipt["id"]) for _ in range(2)]
    # A receipt that exists nowhere gets the very same answer.
    nowhere = send(api, owner, path, uuid4().hex, own, "qa", previous_receipt=str(uuid4()))
    assert [(r.status_code, r.json()) for r in answers] == [(404, NOT_FOUND)] * 2 and (nowhere.status_code, nowhere.json()) == (404, NOT_FOUND)
    # Control: the same key with this tenant's own queue receipt is accepted, the receipt names that authority, a replay returns it again.
    first = send(api, owner, path, key, own, "qa", previous_receipt=receipt["id"])
    assert first.status_code == 200 and first.json()["operation"] == "qa" and first.json()["previous_receipt"] == receipt["id"]
    assert send(api, owner, path, key, own, "qa", previous_receipt=receipt["id"]).json() == first.json()
    # The key is bound to that request: the foreign receipt under it is now refused as a different input.
    bound = send(api, owner, path, key, own, "qa", previous_receipt=foreign_receipt["id"])
    assert (bound.status_code, bound.json()) == (409, BOUND)


def test_authorization_cannot_point_at_the_target_of_another_scope(api):
    owner, path, _, claim, _ = bundle(api)
    own = campaign_target(api, owner, path)
    preview = accepted(call(api, owner, path, "/previews", claims=[claim["id"]], target=own))
    outsider = account(api, "TargetTwo")
    outside = scope(api, outsider, "TargetTwo scope")
    foreign = campaign_target(api, outsider, outside)
    key = uuid4().hex
    # Another tenant's campaign with its brief, its campaign alone, its brief alone: each offered as the target of this tenant's preview.
    for where in (foreign, own | {"campaign_id": foreign["campaign_id"]}, own | {"brief_id": foreign["brief_id"]}):
        answers = [send(api, owner, path, key, preview, "queue", target=where) for _ in range(2)]
        assert [(r.status_code, r.json()) for r in answers] == [(409, DIFFERS)] * 2
    # Control: the same key with the target this preview was made for is accepted, so the refusals left nothing under it.
    control = send(api, owner, path, key, preview, "queue", target=own)
    assert control.status_code == 200 and control.json()["snapshot_id"] == preview["id"] and control.json()["target"]["kind"] == "campaign_brief"
