"""Row 3 under the third inventory, compared with the second: counts by status as far as the ledger records them."""
import json, sys
from pathlib import Path
v2 = {(r["method"].upper(), r["path"]): r for r in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if r["ids"]}
v3 = {(r["method"].upper(), r["path"]): r["fields"] for r in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")) if r["fields"]}
old_rule = lambda where: where.split(".")[-1].endswith("id") or where.split(".")[-1].endswith("_ids")
further = {key: [w for w in v3[key] if not old_rule(w)] for key in v3 if any(not old_rule(w) for w in v3[key])}
in_v2_swept = {key: w for key, w in further.items() if key in v2 and "sandbox/commands" not in key[1]}
partial = [w for key, w in further.items() if "sandbox/commands" in key[1]]
new = {key: v3[key] for key in v3 if key not in v2}
print("v3 routes", len(v3), "| fields", sum(len(f) for f in v3.values()), "| nested", sum(1 for f in v3.values() for w in f if "." in w))
print("routes of the second inventory", len(v2), "| routes new in the third", len(new), "| new-route fields", sum(len(f) for f in new.values()))
print("swept routes (old rule) with further fields:", len(in_v2_swept), "| their further fields:", sum(len(w) for w in in_v2_swept.values()))
print("partial route further fields:", partial)
for key, fields in sorted(new.items()):
    print("   NEW", key[0], key[1].replace("/api/tenants/{tenant_id}", "…"), "|", ", ".join(fields))
for key, fields in sorted(in_v2_swept.items()):
    print("   MORE", key[0], key[1].replace("/api/tenants/{tenant_id}", "…"), "|", ", ".join(fields))
