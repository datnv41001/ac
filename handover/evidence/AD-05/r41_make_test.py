"""Write the pinned-inventory test from the third inventory, so routes and fields are copied by a script and not by hand.
Usage: r41_make_test.py <third inventory json> <out test file>"""
import json
import sys
from pathlib import Path

rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
pinned = {f'{row["method"].upper()} {row["path"]}': tuple(row["fields"]) for row in rows if row["fields"]}
assert len(pinned) == 39 and sum(len(fields) for fields in pinned.values()) == 108, (len(pinned), sum(len(f) for f in pinned.values()))
entries = "\n".join(f'    "{name}": (\n' + "".join(f'        "{field}",\n' for field in fields) + "    )," for name, fields in sorted(pinned.items()))
text = '''"""Row 3 of the negative test matrix is defined by an inventory: every mutating route whose request body carries identifier fields.

A field counts when its name ends with `id` or `_ids`, or when its type says identifier whatever its name (a 36-character reference,
or the `Id` pattern); nested body models are walked. Routes and their identifier fields are pinned here, so a new one cannot appear
unnoticed: a new entry needs a sweep or a written reason, a removed one needs an update of this table.
"""

import types
import typing

import fastapi.routing
from fastapi.routing import APIRoute, Mount
from pydantic import BaseModel

from app.main import app

ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"
PINNED = {
%LISTING%
}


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
        lengths = {type(item).__name__: getattr(item, "min_length", None) or getattr(item, "max_length", None)
                   for item in constraints if type(item).__name__ in ("MinLen", "MaxLen")}
        if lengths.get("MinLen") == 36 and lengths.get("MaxLen") == 36:
            rules.add("ref36")
        if any(getattr(item, "pattern", None) == ID_PATTERN for item in constraints):
            rules.add("idpattern")
    return rules


def identifier_fields(model, prefix="", seen=()):
    """Path of every identifier field of a model and of the models nested in it."""
    for name, field in model.model_fields.items():
        rules = identifier_rules(field.annotation, field)
        if name.endswith("id") or name.endswith("_ids"):
            rules.add("name")
        if rules:
            yield prefix + name
        if model not in seen:
            for nested in models_in(field.annotation):
                yield from identifier_fields(nested, prefix + name + ".", (*seen, model))


def api_routes(rows, prefix=""):
    """Every API route with its full path; included routers are kept as groups in FastAPI 0.165, so the app's own helper is used."""
    iterate = getattr(fastapi.routing, "_iter_routes_with_context", None) or (lambda items: ((route, None) for route in items))
    for route, context in iterate(rows):
        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from api_routes(route.app.routes, prefix + route.path)
        elif isinstance(route, APIRoute):
            path = (getattr(context, "path", None) or route.path) if context is not None else route.path
            yield route, prefix + path, context.dependant if context is not None else route.dependant


def inventory():
    """{method and path: sorted identifier fields} of every POST, PUT or PATCH route whose body carries any."""
    found = {}
    for route, path, dependant in api_routes(app.routes):
        fields = set()
        for parameter in dependant.body_params:
            annotation = getattr(parameter, "annotation", None) or getattr(getattr(parameter, "field_info", None), "annotation", None)
            for model in models_in(annotation):
                fields.update(identifier_fields(model))
        for method in sorted(route.methods & {"POST", "PUT", "PATCH"}):
            if fields:
                found[f"{method} {path}"] = tuple(sorted(fields))
    return found


def test_every_identifier_field_of_every_mutating_route_is_on_the_pinned_list():
    found = inventory()
    added = sorted(set(found) - set(PINNED))
    gone = sorted(set(PINNED) - set(found))
    changed = {name: sorted(set(found[name]) ^ set(PINNED[name])) for name in sorted(set(found) & set(PINNED)) if found[name] != PINNED[name]}
    assert not added and not gone and not changed, {
        "new routes with identifier fields in the body: sweep them for matrix row 3 or record why not": added,
        "routes no longer present: update this table": gone,
        "routes whose identifier fields changed: sweep the new field or record why not": changed,
    }
'''.replace("%LISTING%", entries)
Path(sys.argv[2]).write_text(text, encoding="utf-8", newline="")
print("test written with", len(pinned), "pinned routes and", sum(len(fields) for fields in pinned.values()), "pinned fields")
