"""Shared in-memory mutation probe (decision of the seventh eight-run review, written in run 59): run ONE test with ONE narrow
change applied in memory; nothing under app/ is written. Usage, from the repo:
    AMC_PROBE_REPO=<repo> AMC_PROBE_SPEC=<spec.json> AMC_PROBE_TRACE=<trace file> pytest -q -p no:cacheprovider --tb=short -c pyproject.toml <this file>
Spec:
    {"test": "tests/<file>.py::<name>", "fixtures": {"<module>": ["<fixture>", ...]}, "plugins": ["agency_fixtures", "conftest"],
     "arguments": ["<parametrized fixture, for example api>"], "target": {"module": "app.<x>", "name": "<function>", "class": "<Class, for a method>", "old": "<text>", "new": "<text>"}}
The test is one function without parametrization of its own; its parametrized fixtures go into "arguments" so that every variant runs. `target.old` must occur exactly once in the source of the function or method
(decorator lines are dropped from the mutated copy). The mutated copy replaces the original where it was bound: its class or
module, every loaded `app*` module that holds it under the same name, and the `call` of every route dependant that pointed at it.
Fixtures named in `fixtures` come from their test module; `plugins` gives the fixtures of `tests/conftest.py`.
Outcome: the test's own AssertionError is re-raised (red) and written to the trace file; a test that stays green fails with
"stayed green", and the trace file then lists where each HTTP error was raised."""
import importlib
import inspect
import json
import os
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["AMC_PROBE_REPO"]) / "tests"))
SPEC = json.loads(Path(os.environ["AMC_PROBE_SPEC"]).read_text(encoding="utf-8"))
TRACE = Path(os.environ["AMC_PROBE_TRACE"])
pytest_plugins = SPEC.get("plugins", [])

from fastapi import HTTPException  # noqa: E402
from fastapi.routing import APIRoute, _iter_routes_with_context  # noqa: E402

_file, _name = SPEC["test"].split("::")
_test = getattr(importlib.import_module(_file.split("/", 1)[1].removesuffix(".py")), _name)
for _holder, _names in SPEC.get("fixtures", {}).items():
    for _fixture in _names:
        globals()[_fixture] = getattr(importlib.import_module(_holder), _fixture)


def mutated(target, original):
    """The function with `old` replaced by `new`, compiled in the namespace of its module."""
    module = importlib.import_module(target["module"])
    source = textwrap.dedent(inspect.getsource(original))  # a method's source is indented
    assert source.count(target["old"]) == 1, source.count(target["old"])
    lines = source.replace(target["old"], target["new"]).split("\n")
    while lines[0].startswith("@"):
        lines.pop(0)
    namespace = dict(vars(module))
    exec(compile("\n".join(lines), target["module"] + " (in memory)", "exec"), namespace)  # a mutation must compile
    return namespace[target["name"]]


def bindings(target, original):
    """Every (object, attribute) that holds the original: the class of a method, modules under the same name, route dependants."""
    found = []
    if "class" in target:
        owner = getattr(importlib.import_module(target["module"]), target["class"])
        if getattr(owner, target["name"]) is original:
            found.append((owner, target["name"]))
    for name, module in list(sys.modules.items()):
        if name.startswith("app") and getattr(module, target["name"], None) is original:
            found.append((module, target["name"]))
    from app.main import app

    for route, context in _iter_routes_with_context(app.routes):
        if isinstance(route, APIRoute):
            for dependant in (route.dependant, getattr(context, "dependant", None)):
                if dependant is not None and dependant.call is original:
                    found.append((dependant, "call"))
    return found


def _probe(request, monkeypatch, **given):
    target = SPEC["target"]
    original = getattr(importlib.import_module(target["module"]), target["name"])
    if "class" in target:
        original = getattr(getattr(importlib.import_module(target["module"]), target["class"]), target["name"])
    replacement = mutated(target, original)
    places = bindings(target, original)
    assert places, "the original function is not bound anywhere"
    for owner, attribute in places:
        monkeypatch.setattr(owner, attribute, replacement)
    assert not bindings(target, original) and bindings(target, replacement) == places
    errors = []

    def noted(self, status_code, detail=None, headers=None):
        if status_code >= 400:
            errors.append(f"{status_code}: " + " <- ".join(f"{frame.function}:{frame.lineno}" for frame in inspect.stack()[1:7]))
        original_init(self, status_code, detail=detail, headers=headers)

    original_init = HTTPException.__init__
    monkeypatch.setattr(HTTPException, "__init__", noted)
    head = "swapped: " + ", ".join(f"{type(owner).__name__} {getattr(owner, '__name__', '')}.{attribute}" for owner, attribute in places) + "\n"
    values = {name: request.getfixturevalue(name) for name in inspect.signature(_test).parameters if name not in given}
    values.update(given)
    try:
        _test(**values)
    except AssertionError as exc:
        TRACE.write_text("RED\n" + head + str(exc.args[0] if exc.args else exc)[:2400], encoding="utf-8")
        raise
    TRACE.write_text("stayed green\n" + head + f"HTTP errors raised: {len(errors)}\n" + "\n".join(dict.fromkeys(errors))[:4000], encoding="utf-8")
    raise AssertionError("the test stayed green with the mutation applied (the trace file lists the HTTP errors raised)")


# A parametrized fixture (for example `api`) has to be an argument of the test so that every variant runs: spec "arguments"
# lists them (extended in run 60). The trace file then holds the outcome of the last variant that ran.
exec(
    "def test_probe(request, monkeypatch"
    + "".join(", " + name for name in SPEC.get("arguments", []))
    + "):\n    _probe(request, monkeypatch"
    + "".join(", " + name + "=" + name for name in SPEC.get("arguments", []))
    + ")",
    globals(),
)
