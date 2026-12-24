"""Third inventory of the routes whose request body carries identifier fields (row 3 of the negative test matrix).

The first two inventories kept a field when its name ends with `id` or `_ids`, at the top level of the body models only. This one
also walks nested models (lists, dictionaries, unions, optional) and keeps a field when its type says «identifier», whatever
its name: a 36-character reference (`Ref`), or the `Id`/`Subject` pattern.
Usage: r41_inventory.py <repo> <second inventory json> <out json>"""
import json
import sys
import types
import typing
from pathlib import Path

repo, second, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(repo))
from fastapi.routing import APIRoute, Mount, _iter_routes_with_context  # noqa: E402
from pydantic import BaseModel  # noqa: E402
from app.main import app  # noqa: E402

METHODS = ("POST", "PUT", "PATCH")
ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"
NAME_RULE, REF_RULE, ID_RULE = "name", "ref36", "idpattern"


def by_name(name):
    return name.endswith("id") or name.endswith("_ids")


def leaves(annotation):
    """Every (type, constraints) leaf of an annotation: unions, optional, annotated, lists, tuples, sets, dictionary values."""
    origin = typing.get_origin(annotation)
    if origin is typing.Annotated:
        base, *extra = typing.get_args(annotation)
        for kind, constraints in leaves(base):
            yield kind, constraints + list(extra)
    elif origin is typing.Union or isinstance(annotation, types.UnionType):
        for argument in typing.get_args(annotation):
            yield from leaves(argument)
    elif origin in (list, set, frozenset, tuple):
        for argument in typing.get_args(annotation):
            yield from leaves(argument)
    elif origin is dict:
        for argument in typing.get_args(annotation)[1:]:
            yield from leaves(argument)
    else:
        yield annotation, []


def models_in(annotation):
    """Every pydantic model the annotation may carry (unions and annotated types are unwrapped)."""
    for kind, _ in leaves(annotation):
        if isinstance(kind, type) and issubclass(kind, BaseModel):
            yield kind


def identifier_rules(annotation, field):
    """The type rules that make a field an identifier."""
    rules = set()
    for kind, extra in leaves(annotation):
        if kind is not str:
            continue
        constraints = [*field.metadata, *extra]
        for item in extra:
            constraints += list(getattr(item, "metadata", []))
        lengths = {type(c).__name__: getattr(c, "min_length", None) or getattr(c, "max_length", None) for c in constraints
                   if type(c).__name__ in ("MinLen", "MaxLen")}
        if lengths.get("MinLen") == 36 and lengths.get("MaxLen") == 36:
            rules.add(REF_RULE)
        if any(getattr(c, "pattern", None) == ID_PATTERN for c in constraints):
            rules.add(ID_RULE)
    return sorted(rules)


def identifier_fields(model, prefix="", seen=()):
    """(path, rules) of every identifier field of a model and of the models nested in it."""
    for name, field in model.model_fields.items():
        rules = set(identifier_rules(field.annotation, field))
        if by_name(name):
            rules.add(NAME_RULE)
        if rules:
            yield prefix + name, sorted(rules)
        if model not in seen:
            for nested in models_in(field.annotation):
                yield from identifier_fields(nested, prefix + name + ".", (*seen, model))


def walk(routes, prefix=""):
    """Every API route with its full path; FastAPI 0.165 keeps included routers as groups, so the app's own helper is used."""
    for route, context in _iter_routes_with_context(routes):
        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from walk(route.app.routes, prefix + route.path)
        elif isinstance(route, APIRoute):
            # A route included through another router keeps a relative path on the original; the context holds the effective one.
            path = (getattr(context, "path", None) or route.path) if context is not None else route.path
            for method in sorted(route.methods & set(METHODS)):
                yield method.lower(), prefix + path, context.dependant if context is not None else route.dependant


rows = []
for method, path, dependant in walk(app.routes):
    models = []
    for parameter in dependant.body_params:
        annotation = getattr(parameter, "annotation", None) or getattr(getattr(parameter, "field_info", None), "annotation", None)
        for model in models_in(annotation):
            if model not in models:
                models.append(model)
    fields = {}
    for model in models:
        for where, rules in identifier_fields(model):
            fields.setdefault(where, set()).update(rules)
    rows.append({"method": method, "path": path, "models": [model.__name__ for model in models],
                 "fields": {where: sorted(rules) for where, rules in sorted(fields.items())},
                 "ids": sorted(where for where, rules in fields.items() if NAME_RULE in rules and "." not in where)})
out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")

old_rows = {(row["method"].upper(), row["path"]): row for row in json.loads(second.read_text(encoding="utf-8")) if row["method"].upper() in METHODS}
old = {key for key, row in old_rows.items() if row["ids"]}
new = {(row["method"].upper(), row["path"]): row for row in rows}
by_top_name = {key for key, row in new.items() if any(NAME_RULE in rules and "." not in where for where, rules in row["fields"].items())}
any_field = {key for key, row in new.items() if row["fields"]}
print("operations", len(rows), "| with a JSON body", sum(1 for row in rows if row["models"]))
print("routes with identifier fields: top-level name rule", len(by_top_name), "(second inventory:", len(old), "of", len(old_rows), "operations) | any rule, nested included:", len(any_field))
print("same set as the second inventory for the top-level name rule:", by_top_name == old)
only_type = sorted(any_field - by_top_name)
print("routes found only by type or by nesting:", len(only_type))
for key in only_type:
    print("   ", key[0].upper(), key[1], "|", ", ".join(f"{where} ({'+'.join(rules)})" for where, rules in new[key]["fields"].items()))
extra_fields = {key: {where: rules for where, rules in row["fields"].items() if NAME_RULE not in rules or "." in where}
                for key, row in new.items() if key in by_top_name and any(NAME_RULE not in rules or "." in where for where, rules in row["fields"].items())}
print("already-inventoried routes with further identifier fields (typed or nested):", len(extra_fields), "| fields:", sum(len(f) for f in extra_fields.values()))
for key, fields in sorted(extra_fields.items()):
    print("   ", key[0].upper(), key[1], "|", ", ".join(f"{where} ({'+'.join(rules)})" for where, rules in fields.items()))
print("identifier fields in total:", sum(len(row["fields"]) for row in rows), "| nested:", sum(1 for row in rows for where in row["fields"] if "." in where))
