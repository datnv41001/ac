from time import monotonic
from c3_fixtures import capture
from c3_task_fixtures import fixture
from knowledge_fixtures import accepted


def scoped(api):
    owner, base, client, brand, campaign, task, brief, state, guide = fixture(api)
    snap = capture(api, owner, state)
    return owner, base, brief, state, snap


def test_probe(api):
    t = monotonic()
    owner, base, brief, state, snap = scoped(api)
    _, _, far_brief, far_state, far_snap = scoped(api)
    print("PROBE setup seconds", round(monotonic() - t, 2), "| workflow", state["params"]["workflow"], "| brief", brief["id"][:8])
    url = base + "/workforce/briefs/" + brief["id"] + "/run"

    def send(manifest, note, workflow=None, bid=None):
        body = {"knowledge_manifest": {"id": manifest["id"], "digest": manifest["digest"]}, "registry_workflow": workflow or state["params"]["workflow"], "workflow": "dynamic-v1", "budget_microusd": 0}
        r = api.post((base + "/workforce/briefs/" + (bid or brief["id"]) + "/run"), headers=owner["headers"], json=body)
        print("PROBE", note, r.status_code, r.text[:240])

    runs = api.get(base + "/workforce/runs", headers=owner["headers"])
    print("PROBE runs before", runs.status_code, runs.text[:120])
    send(far_snap, "foreign-manifest")
    send(far_snap, "foreign-manifest-again")
    send(snap, "own-manifest")
    runs = api.get(base + "/workforce/runs", headers=owner["headers"])
    print("PROBE runs after", runs.status_code, runs.text[:200])
    print("PROBE total seconds", round(monotonic() - t, 2))
