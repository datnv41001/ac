from c3_task_fixtures import fixture as internal_task


def test_probe(api):
    owner, base, client, brand, campaign, task, brief, state, guide = internal_task(api)
    _, _, _, _, _, _, _, other, _ = internal_task(api)
    p, q = state["params"], other["params"]
    route = state["marketing"]
    r = api.post(route + "/readiness", headers=owner["headers"], json=p | {"market": q["market"]}); print("PROBE readiness foreign market", r.status_code, r.text[:100])
    r = api.post(route + "/readiness", headers=owner["headers"], json=p); print("PROBE readiness own", r.status_code, r.text[:80])
    r = api.post(route + "/manifests", headers=owner["headers"], json=p | {"market": q["market"]}); print("PROBE manifests foreign market (key unbound)", r.status_code, r.text[:100])
    r = api.post(route + "/manifests", headers=owner["headers"], json=p); first = r.json().get("id"); print("PROBE manifests own", r.status_code, str(first)[:36])
    r = api.post(route + "/manifests", headers=owner["headers"], json=p); print("PROBE manifests own again", r.status_code, "same id" if r.json().get("id") == first else r.text[:120])
    r = api.post(route + "/manifests", headers=owner["headers"], json=p | {"market": q["market"]}); print("PROBE manifests foreign market (key bound)", r.status_code, r.text[:140])
    r = api.post(route + "/readiness", headers=owner["headers"], json=p); print("PROBE readiness own after manifest", r.status_code, r.text[:100])
    r = api.post(route + "/manifests", headers=owner["headers"], json=p | {"key": p["key"] + "x", "market": q["market"]}); print("PROBE manifests foreign market (other key)", r.status_code, r.text[:100])
