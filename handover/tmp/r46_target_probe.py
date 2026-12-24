from c3_task_fixtures import fixture as internal_task

TRACE = "C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r46_target_trace.txt"


def test_probe(api):
    first, second = internal_task(api), internal_task(api)
    owner, state = first[0], first[7]
    own, foreign = state["params"], second[7]["params"]
    lines = []
    for name, value in (("whole", foreign["target"]), ("campaign", own["target"] | {"campaign_id": foreign["target"]["campaign_id"]}), ("brief", own["target"] | {"brief_id": foreign["target"]["brief_id"]})):
        for route in ("readiness", "manifests"):
            response = api.post(state["marketing"] + "/" + route, headers=owner["headers"], json=own | {"target": value})
            lines.append(f"{route} {name} -> {response.status_code} {response.text[:110]}")
    with open(TRACE, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
