"""Routes of the app whose JSON request body carries identifier fields (row 3 of the negative test matrix), read from the OpenAPI schema.
Usage: r22_inventory.py <repo> <out json>"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1])))
from fastapi.routing import APIRoute, Mount
from app.main import app

apps = [("main", app)]
for route in app.routes:
    if isinstance(route, Mount) and getattr(route.app, "openapi", None):
        apps.append((route.path, route.app))
out = []
for label, target in apps:
    spec = target.openapi()
    schemas = spec.get("components", {}).get("schemas", {})
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            if method not in ("get", "post", "put", "patch", "delete"):
                continue
            reference = (operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {}))
            name = reference.get("$ref", "").rsplit("/", 1)[-1]
            model = schemas.get(name, {})
            props = model.get("properties", {})
            ids = sorted(key for key in props if key.endswith("id") or key.endswith("_ids"))
            out.append({"app": label, "method": method, "path": path, "model": name or "(none)", "ids": ids, "required": model.get("required", [])})
Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
with_body = [row for row in out if row["model"] != "(none)"]
with_ids = [row for row in out if row["ids"]]
print("apps", [(label, len(a[1].routes)) for label, a in zip([a[0] for a in apps], apps)], "| operations", len(out), "| with json body", len(with_body), "| with id fields", len(with_ids))
for row in with_ids:
    print(row["method"].upper(), row["app"], row["path"], "|", row["model"], row["ids"], "| required:", [k for k in row["ids"] if k in row["required"]])
