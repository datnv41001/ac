"""Second inventory of the routes whose JSON request body carries identifier fields (row 3 of the negative test matrix).

Reads the FastAPI routes and their pydantic body models directly, including unions (the first inventory, built from the OpenAPI schema,
recorded a union body as no model and no identifier field). The field criterion is the one of the first inventory: a name that ends
with `id` or `_ids`.
Usage: r38_inventory.py <repo> <first inventory json> <out json>"""
import json
import sys
import types
import typing
from pathlib import Path

repo, first, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(repo))
from fastapi.routing import APIRoute, Mount, _iter_routes_with_context  # noqa: E402
from pydantic import BaseModel  # noqa: E402
from app.main import app  # noqa: E402

METHODS = ("POST", "PUT", "PATCH")


def models_of(annotation):
    """Every pydantic model the annotation may carry (unions and annotated types are unwrapped)."""
    origin = typing.get_origin(annotation)
    if origin is typing.Union or isinstance(annotation, types.UnionType):
        found = []
        for argument in typing.get_args(annotation):
            found += models_of(argument)
        return found
    if origin is typing.Annotated:
        return models_of(typing.get_args(annotation)[0])
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return [annotation]
    return []


def walk(routes, label):
    """Every API route with its full path; FastAPI 0.165 keeps included routers as groups, so the app's own helper is used."""
    for route, context in _iter_routes_with_context(routes):
        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from walk(route.app.routes, route.path)
        elif isinstance(route, APIRoute):
            for method in sorted(route.methods & set(METHODS)):
                # A route included through another router keeps a relative path on the original; the context holds the effective one.
                full = (getattr(context, "path", None) or route.path) if context is not None else route.path
                yield label, method.lower(), full, context.dependant if context is not None else route.dependant


rows = []
for label, method, path, dependant in walk(app.routes, "main"):
    models = []
    for parameter in dependant.body_params:
        info = getattr(parameter, "field_info", None)
        annotation = (getattr(parameter, "annotation", None) or getattr(info, "annotation", None)
                      or getattr(parameter, "type_", None) or getattr(info, "type_", None))
        for model in models_of(annotation):
            if model not in models:
                models.append(model)
    ids, required = [], []
    for model in models:
        for name, field in model.model_fields.items():
            if (name.endswith("id") or name.endswith("_ids")) and name not in ids:
                ids.append(name)
                if field.is_required():
                    required.append(name)
    rows.append({"app": label, "method": method, "path": path, "models": [model.__name__ for model in models],
                 "ids": sorted(ids), "required_ids": sorted(required)})
out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")

old = {(row["app"], row["method"], row["path"]): row for row in json.loads(first.read_text(encoding="utf-8"))
       if row["method"] in ("post", "put", "patch")}
new = {(row["app"], row["method"], row["path"]): row for row in rows}
with_body = [row for row in rows if row["models"]]
with_ids = [row for row in rows if row["ids"]]
print("operations", len(rows), "| with json body", len(with_body), "| with id fields", len(with_ids),
      "| first inventory: operations", len(old), "with id fields", sum(1 for row in old.values() if row["ids"]))
print("only in first:", sorted(set(old) - set(new)))
print("only in second:", sorted(set(new) - set(old)))
for key, row in new.items():
    before = old.get(key, {}).get("ids", [])
    if row["ids"] != before:
        print("CHANGED", key, "| first:", before, "| second:", row["ids"], "| models:", row["models"], "| required:", row["required_ids"])
