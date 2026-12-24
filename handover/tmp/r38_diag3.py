import inspect, sys
sys.path.insert(0, sys.argv[1])
import fastapi.routing as fr
src = inspect.getsource(fr._iter_routes_with_context)
print("\n".join(src.splitlines()[:28]))
from app.main import app
from fastapi.routing import APIRoute
items = list(fr._iter_routes_with_context(app.router))
print("yielded", len(items), "| item types", sorted({type(i[0]).__name__ for i in items}), "| context attrs", [a for a in dir(items[0][1]) if not a.startswith("__")][:12])
