"""Diagnostic of the pinned-inventory test: a route with an identifier field added in memory must be reported as new."""
import sys
sys.path[:0] = [sys.argv[1], sys.argv[1] + "/tests"]
from pydantic import BaseModel
import test_body_identifier_inventory as guard

before = sorted(guard.routes_with_body_identifiers())
assert len(before) == 28 and all(f"{m} {p}" in guard.PINNED for m, p in before), len(before)


class Diagnostic(BaseModel):
    tenant_id: str


def endpoint(body: Diagnostic):
    return {"ok": body.tenant_id}


guard.app.add_api_route("/api/diagnostic-in-memory-route", endpoint, methods=["POST"])
after = sorted(guard.routes_with_body_identifiers())
added = sorted(set(after) - set(before))
print("before", len(before), "| after", len(after), "| added", added)
assert added == [("POST", "/api/diagnostic-in-memory-route")], added
print("the guard reports the new route with an identifier field: yes")
