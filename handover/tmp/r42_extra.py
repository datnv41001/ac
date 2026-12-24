import json, sys
rows2, rows3 = (json.load(open(name, encoding="utf-8")) for name in (sys.argv[1], sys.argv[2]))
name_of = lambda row: f"{row['method'].upper()} {row['path']}"
v2 = {name_of(row): row["ids"] for row in rows2 if row["ids"]}
v3 = {name_of(row): sorted(row["fields"]) for row in rows3 if row["fields"]}
print("v2 routes", len(v2), "fields", sum(len(f) for f in v2.values()), "| v3 routes", len(v3), "fields", sum(len(f) for f in v3.values()))
extra_routes = 0
for key in sorted(v2):
    extra = sorted(set(v3[key]) - set(v2[key])); missing = sorted(set(v2[key]) - set(v3[key]))
    if extra or missing:
        extra_routes += 1
        print(key.replace("/api/tenants/{tenant_id}/", "…/"), "| extra", len(extra), extra, "| missing", missing)
print("routes with a difference:", extra_routes)
