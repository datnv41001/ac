import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1])))
from fastapi.routing import APIRoute
from app.main import app
route = next(r for r in app.routes if isinstance(r, APIRoute) and r.path.endswith("/brands") and "POST" in r.methods)
d = route.dependant
print("routes", sum(isinstance(r, APIRoute) for r in app.routes))
print("dependant attrs:", [a for a in dir(d) if not a.startswith("_")])
print("body_params", len(d.body_params), "| body_fields", len(getattr(d, "body_fields", [])))
for p in d.body_params + getattr(d, "body_fields", []):
    print(type(p).__name__, [a for a in dir(p) if not a.startswith("_")][:40])
    for a in ("type", "type_", "field_info", "name"):
        print("  ", a, "=", repr(getattr(p, a, None))[:120])
