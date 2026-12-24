import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = '''    # The dispatch service: refused even with the service key in place. The body names the other tenant's plan, so an open gate
    # would answer 409 (plan not active here); 404 is the gate.
    body = {"kind": "execute", "request_id": uuid4().hex, "plan_id": foreign["id"], "action_id": "service-preview"}
    for headers in (owner["headers"], owner["headers"] | {"X-AMC-Sandbox-Dispatch": secret}):
        assert api.post(path + "/dispatch", headers=headers, json=body).status_code == 404
'''
new = '''    # The dispatch service. Without the service key in the environment the route answers 404 to any caller. With the key set it
    # still answers 404 to a caller that is not on loopback (the SQLite arm uses an in-process client). A caller on loopback (the
    # PostgreSQL arm runs a real server) passes the gate and reaches the command checks, which refuse the other tenant's plan with 409.
    body = {"kind": "execute", "request_id": uuid4().hex, "plan_id": foreign["id"], "action_id": "service-preview"}
    assert api.post(path + "/dispatch", headers=owner["headers"] | {"X-AMC-Sandbox-Dispatch": "x" * 64}, json=body).status_code == 404
    assert api.post(path + "/dispatch", headers=owner["headers"], json=body).status_code == 404
    admitted = api.post(path + "/dispatch", headers=owner["headers"] | {"X-AMC-Sandbox-Dispatch": secret}, json=body)
    assert admitted.status_code == (404 if type(api).__name__ == "TestClient" else 409), admitted.text[:200]
'''
assert text.count(old) == 1, text.count(old)
path.write_text(text.replace(old, new), encoding="utf-8", newline="")
print("test fixed")
