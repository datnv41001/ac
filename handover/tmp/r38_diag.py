import sys, collections, typing
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import fastapi, pydantic
from fastapi.routing import APIRoute, Mount
from app.main import app
print("fastapi", fastapi.__version__, "| pydantic", pydantic.VERSION)
kinds = collections.Counter(type(r).__name__ for r in app.routes)
print("route classes", dict(kinds))
posts = [r for r in app.routes if isinstance(r, APIRoute) and (r.methods & {"POST", "PUT", "PATCH"})]
print("APIRoute with mutating method", len(posts))
if posts:
    r = next((x for x in posts if x.path.endswith("/sandbox/commands")), posts[0])
    d = r.dependant
    print("sample", r.path, "| body_params", len(d.body_params), "| dependant attrs", [a for a in dir(d) if not a.startswith("_")][:20])
    if d.body_params:
        p = d.body_params[0]
        print("param attrs", [a for a in dir(p) if not a.startswith("_")])
        print("annotation", getattr(p, "annotation", None), "| type_", getattr(p, "type_", None), "| field_info.type_", getattr(p.field_info, "type_", None))
for r in app.routes:
    if isinstance(r, Mount):
        print("mount", r.path, type(r.app).__name__, "routes", len(getattr(r.app, "routes", []) or []))
