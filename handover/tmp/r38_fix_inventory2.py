import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
start = text.index("def walk(routes, label):")
end = text.index("rows = []")
new_walk = '''def walk(routes, label):
    """Every API route with its full path; FastAPI 0.165 keeps included routers as groups, so the app's own helper is used."""
    for route, context in _iter_routes_with_context(routes):
        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from walk(route.app.routes, route.path)
        elif isinstance(route, APIRoute):
            for method in sorted(route.methods & set(METHODS)):
                yield label, method.lower(), route.path, context.dependant if context is not None else route.dependant


'''
text = text[:start] + new_walk + text[end:]
text = text.replace("for label, method, path, route in walk(app.routes, \"main\"):", "for label, method, path, dependant in walk(app.routes, \"main\"):")
text = text.replace("    for parameter in route.dependant.body_params:", "    for parameter in dependant.body_params:")
old_import = "from fastapi.routing import APIRoute, Mount  # noqa: E402"
assert text.count(old_import) == 1
text = text.replace(old_import, "from fastapi.routing import APIRoute, Mount, _iter_routes_with_context  # noqa: E402")
assert "route.dependant.body_params" not in text
path.write_text(text, encoding="utf-8", newline="")
print("inventory script rewritten")
