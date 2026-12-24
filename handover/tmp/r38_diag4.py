import sys
sys.path.insert(0, sys.argv[1])
import fastapi.routing as fr
from fastapi.routing import APIRoute
from app.main import app
items = list(fr._iter_routes_with_context(app.routes))
print("yielded", len(items), "| with context", sum(1 for r, c in items if c is not None), "| APIRoute", sum(1 for r, c in items if isinstance(r, APIRoute)))
context = next(c for r, c in items if c is not None)
print("context attrs", [a for a in dir(context) if not a.startswith("__")])
for route, ctx in items:
    if isinstance(route, APIRoute) and route.path.endswith("/sandbox/commands"):
        print("route.path", route.path, "| ctx prefix", getattr(ctx, "prefix", None), "| ctx path", getattr(ctx, "path", None), "| methods", sorted(route.methods))
        break
spec = app.openapi()
print("openapi paths", len(spec["paths"]), "| sample", [p for p in spec["paths"] if p.endswith("/sandbox/commands")])
