"""One inventory of the app's operations, read from the code, for the sweeps of rows 3 and 8 of the negative test matrix.

Both sweeps and the pinned table of identifier fields ask the same walk, so a new route or a new field reaches all of them at once."""

import re
import types
import typing
from types import SimpleNamespace

import fastapi.routing
from fastapi.routing import APIRoute, Mount
from pydantic import BaseModel
from starlette.routing import compile_path

from app.main import app

ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"

# The caller makes these up for its own request. Another organisation may have used the same one.
OWN_KEYS = {"key", "request_key", "request_id"}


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


def dependants(dependant):
    yield dependant
    for inner in dependant.dependencies:
        yield from dependants(inner)


def named_keys(model, prefix="", seen=()):
    """Path of every key a caller makes up for its command: it finds the receipt of an earlier one."""
    for name, field in model.model_fields.items():
        if name in OWN_KEYS:
            yield prefix + name
        if model not in seen:
            for inner in models_in(field.annotation):
                yield from named_keys(inner, prefix + name + ".", (*seen, model))


def text_fields(model, prefix="", seen=()):
    """Path of every field of a body that can carry free text and is not one of `identifier_fields`. Numbers, times, switches and lists
    of fixed words cannot name a record: every identifier of this app is text."""
    for name, field in model.model_fields.items():
        kinds = [kind for kind, _ in leaves(field.annotation)]
        nested = [kind for kind in kinds if isinstance(kind, type) and issubclass(kind, BaseModel)]
        named = identifier_rules(field.annotation, field) or name.endswith("id") or name.endswith("_ids")
        if not named and any(kind in (str, dict, typing.Any, object) for kind in kinds):
            yield prefix + name
        if model not in seen:
            for inner in nested:
                yield from text_fields(inner, prefix + name + ".", (*seen, model))


def operations():
    """Every operation of the app: its route, the names in its path and query, and the identifier and text fields of its body."""
    for route, path, dependant in api_routes(app.routes):
        every = list(dependants(dependant))
        # A body made of several parameters carries the name of each.
        whole = len(dependant.body_params) == 1
        models = [(model, "" if whole else parameter.alias + ".") for parameter in dependant.body_params for model in models_in(parameter.field_info.annotation)]
        for method in sorted(route.methods - {"HEAD"}):
            yield SimpleNamespace(
                name=f"{method} {path}", method=method, path=path, route=route, dependant=dependant, match=compile_path(path)[0],
                in_path=sorted(re.findall(r"\{(\w+)", path)), in_query=sorted({p.alias for d in every for p in d.query_params}),
                in_body=sorted({f for model, at in models for f in (*identifier_fields(model, at), *named_keys(model, at))}),
                text=sorted({f for model, at in models for f in text_fields(model, at)}))


def finder():
    """Which operation answers a method and a path: the first one that matches, as the router decides."""
    table = list(operations())
    return lambda method, path: next((found for found in table if found.method == method and found.match.match(path)), None)
