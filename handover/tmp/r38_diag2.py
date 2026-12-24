import sys
sys.path.insert(0, sys.argv[1])
from fastapi.routing import APIRoute
from app.main import app
group = next(r for r in app.routes if type(r).__name__ == "_IncludedRouter")
print("attrs", [a for a in dir(group) if not a.startswith("__")])
print("path/prefix", getattr(group, "path", None), getattr(group, "prefix", None))
for name in ("router", "routes", "original_router", "included_router"):
    if hasattr(group, name):
        value = getattr(group, name)
        print(name, type(value).__name__, len(getattr(value, "routes", []) or []))
import fastapi.routing as fr
print([n for n in dir(fr) if "outer" in n.lower() or "match" in n.lower() or "routes" in n.lower()])
allroutes = fr.routes if hasattr(fr, "routes") else None
try:
    from fastapi.routing import routes as getroutes  # noqa
except Exception as err:
    print("no fastapi.routing.routes helper:", type(err).__name__)
