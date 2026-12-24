"""Throwaway probe of run 55: the storyboard-edition test with the handler's cross-scope check removed IN MEMORY. A file change under
`app/` changes the runtime fingerprint, so the pool fixture breaks before the first request (log AD-05aj-mutation-storyboard-check.log);
here the route keeps its dependant and only the function it calls is swapped. The failing assertion is written to a file because the
mutation tools pass no `-s`. The first run (log …-memory.log) also collected the imported test itself: 1 passed, the positive side of
this harness.
Run from the repo with AMC_TEST_PG=1, AMC_PROBE_REPO=<repo> and AMC_PROBE_TRACE=<trace file>:
    pytest -q -p no:cacheprovider --tb=short -c pyproject.toml <this file>"""
import inspect
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["AMC_PROBE_REPO"]) / "tests"))

from fastapi.routing import APIRoute, Mount, _iter_routes_with_context  # noqa: E402

from app import workforce  # noqa: E402
from app.main import app  # noqa: E402
from test_storyboard_distribution import PG, pool  # noqa: E402,F401
from test_storyboard_distribution import test_storyboard_edition_names_only_its_own_distribution as the_test  # noqa: E402

pytestmark = PG
OLD = 'raise HTTPException(404, "Distribution unavailable for this storyboard")'


def storyboard_edition_dependants(routes):
    """The dependant FastAPI calls for the POST storyboard-edition route (this FastAPI keeps included routers as groups)."""
    for route, context in _iter_routes_with_context(routes):
        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from storyboard_edition_dependants(route.app.routes)
        elif isinstance(route, APIRoute):
            path = (getattr(context, "path", None) or route.path) if context is not None else route.path
            if "POST" in route.methods and path.endswith("/runs/{rid}/storyboard-edition"):
                yield context.dependant if context is not None else route.dependant


def test_probe(pool, monkeypatch):
    source = inspect.getsource(workforce.edit_storyboard)
    assert source.startswith('@router.post("/runs/{rid}/storyboard-edition")') and source.count(OLD) == 1
    changed = source.split("\n", 1)[1].replace(OLD, "pass")
    namespace = dict(vars(workforce))
    exec(compile(changed, "workforce.py (in memory)", "exec"), namespace)  # a mutation must compile, or a red is not evidence
    found = list(storyboard_edition_dependants(app.routes))
    assert len(found) == 1 and found[0].call is workforce.edit_storyboard, len(found)
    monkeypatch.setattr(found[0], "call", namespace["edit_storyboard"])
    try:
        the_test(pool)
    except AssertionError as exc:
        Path(os.environ["AMC_PROBE_TRACE"]).write_text(str(exc.args[0] if exc.args else exc)[:2400], encoding="utf-8")
        raise
    raise AssertionError("the test stayed green with the cross-scope check removed")
