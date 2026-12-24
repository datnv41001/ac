from uuid import uuid4

from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, bundle, call, scope
from test_workforce import DATA


def campaign_target(api, actor, path):
    """A campaign and its brief of the scope that `path` names; the brief is submitted by its recipient."""
    tenant, cid, bid = path.split("/")[3], path.split("/")[5], path.split("/")[7]
    base = "/api/tenants/" + tenant
    viewer = account(api, "Viewer" + uuid4().hex[:8])
    invite_member(api, base, actor["headers"], viewer["headers"], email=viewer["email"], client_id=cid, role="client_viewer")
    campaign = create(api, base + "/campaigns", actor, dict(brand_id=bid, name="Campaign", brief="New tile description", objective="Product enquiries"))
    brief = create(api, base + "/workforce/briefs", actor, dict(campaign_id=campaign["id"], recipient_id=viewer["id"], title="Check brief"))
    submitted = api.put(base + "/workforce/briefs/" + brief["id"] + "/submission", headers=viewer["headers"], json=DATA)
    print("PROBE submit", submitted.status_code, submitted.text[:160])
    return {"campaign_id": campaign["id"], "brief_id": brief["id"]}


def test_probe(api):
    owner, path, _, claim, _ = bundle(api)
    target = campaign_target(api, owner, path)
    preview = accepted(call(api, owner, path, "/previews", claims=[claim["id"]], target=target))
    key = uuid4().hex
    body = {"key": key, "operation": "queue", "snapshot_id": preview["id"], "digest": preview["digest"], "target": target}
    r = api.post(path + "/authorize", headers=owner["headers"], json=body)
    print("PROBE queue own target", r.status_code, r.text[:200])
    outsider = account(api, "TargetOutsider")
    outside = scope(api, outsider, "Target outside")
    foreign = campaign_target(api, outsider, outside)
    key2 = uuid4().hex
    for name, where in (("foreign", foreign), ("campaign", target | {"campaign_id": foreign["campaign_id"]}), ("brief", target | {"brief_id": foreign["brief_id"]})):
        body2 = body | {"key": key2, "target": where}
        codes = [api.post(path + "/authorize", headers=owner["headers"], json=body2).status_code for _ in range(2)]
        resp = api.post(path + "/authorize", headers=owner["headers"], json=body2)
        print("PROBE queue target", name, codes, resp.text[:150])
    r = api.post(path + "/authorize", headers=owner["headers"], json=body | {"key": key2})
    print("PROBE queue own target (refused key reused)", r.status_code, r.text[:120])
