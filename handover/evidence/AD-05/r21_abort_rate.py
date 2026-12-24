"""Count how often the real lab server closes the connection instead of answering a failed request that carried a body (AD-53).
Each call of request() sends up to two times; this script counts the raw sends by calling the client directly."""
import json, os, sys
from uuid import uuid4

import httpx

sys.path.insert(0, "tests")
from agency_fixtures import account, create, postgres_api
from app import main
from test_error_response_hygiene import failing, markers

assert os.environ.get("AMC_TEST_PG") == "1"
out = {}
with postgres_api() as api:
    owner = account(api, "AgencyA")
    base = f"/api/tenants/{owner['tenant']}"
    create(api, base + "/clients", owner, {"name": "Client A"})
    for kind in ("service", "database"):
        target, name, function = failing(markers(), kind)
        original = getattr(target, name)
        setattr(target, name, function)
        counts = {"answered_500": 0, "closed": 0, "other": 0}
        for n in range(12):
            try:
                response = api.post(base + "/clients", headers=owner["headers"], json={"name": "Refused " + uuid4().hex})
            except httpx.ReadError:
                counts["closed"] += 1
                continue
            key = "answered_500" if response.status_code == 500 else "other"
            counts[key] += 1
            if key == "other":
                counts["status"] = response.status_code
        setattr(target, name, original)
        out[kind] = counts
open(sys.argv[1], "w", encoding="utf-8").write(json.dumps(out, indent=1))
print(json.dumps(out))
