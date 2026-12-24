"""Run 70: where does the new route sort among the pinned entries of the identifier inventory? Read-only."""
import re
import sys
from pathlib import Path

body = (Path(sys.argv[1]) / "tests" / "test_body_identifier_inventory.py").read_bytes().decode("utf-8").replace("\r\n", "\n")
head = body[:body.index("\n}\n", body.index("PINNED = {")) + 1]
names = re.findall(r'^    "(POST|PUT|PATCH|DELETE) ([^"]+)": [\(\{]', head, re.M)
keys = [f"{method} {route}" for method, route in names]
NEW = "POST /api/tenants/{tenant_id}/influence/briefs"
print("entries", len(keys), "sorted", keys == sorted(keys), "NEW present", NEW in keys)
order = sorted(keys + [NEW])
at = order.index(NEW)
print("index of NEW", at, "of", len(order))
print("before:", order[at - 1] if at else None)
print("after:", order[at + 1] if at + 1 < len(order) else None)
for key in order:
    if "/tenants/{tenant_id}/i" in key:
        print("  ", key)
