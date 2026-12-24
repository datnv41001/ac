"""Write the pinned-inventory test from the second inventory, so the list is copied by a script and not by hand.
Usage: r38_make_test.py <second inventory json> <out test file>"""
import json
import sys
from pathlib import Path

rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
pinned = sorted(f'{row["method"].upper()} {row["path"]}' for row in rows if row["ids"])
assert len(pinned) == len(set(pinned)) == 28, len(pinned)
listing = "\n".join(f'    "{entry}",' for entry in pinned)
text = '''"""Row 3 of the negative test matrix is defined by an inventory: every mutating route whose request body carries identifier fields.

The list is pinned here, so a new such route cannot appear unnoticed: a new entry needs a sweep or a written reason, and a removed
one needs an update of this list. The inventory is read from the routes and their body models, unions included.
"""

import types
import typing

import fastapi.routing
from fastapi.routing import APIRoute
from pydantic import BaseModel

from app.main import app

PINNED = [
%LISTING%
]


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


def routes_with_body_identifiers():
    """(method, full path) of every POST, PUT or PATCH route whose body model has a field named like an identifier."""
    # Included routers are kept as groups in FastAPI 0.165; its own helper yields every route with its effective path.
    iterate = getattr(fastapi.routing, "_iter_routes_with_context", None) or (lambda routes: ((route, None) for route in routes))
    for route, context in iterate(app.routes):
        if not isinstance(route, APIRoute):
            continue
        dependant = context.dependant if context is not None else route.dependant
        path = (getattr(context, "path", None) or route.path) if context is not None else route.path
        models = [model for parameter in dependant.body_params for model in models_of(
            getattr(parameter, "annotation", None) or getattr(getattr(parameter, "field_info", None), "annotation", None))]
        for method in sorted(route.methods & {"POST", "PUT", "PATCH"}):
            if any(name.endswith("id") or name.endswith("_ids") for model in models for name in model.model_fields):
                yield method, path


def test_every_route_with_identifiers_in_its_body_is_on_the_pinned_list():
    found = sorted(f"{method} {path}" for method, path in routes_with_body_identifiers())
    added = sorted(set(found) - set(PINNED))
    gone = sorted(set(PINNED) - set(found))
    assert not added and not gone, {
        "new routes with identifier fields in the body: sweep them for matrix row 3 or record why not": added,
        "routes no longer present: update this list": gone,
    }
    assert len(PINNED) == len(set(PINNED))
'''.replace('%LISTING%', listing)
Path(sys.argv[2]).write_text(text, encoding="utf-8", newline="")
print("test written with", len(pinned), "pinned routes")
