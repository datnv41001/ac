"""Throwaway probe of run 57: the Studio-approval test with the role requirement of the group-approval route lowered IN MEMORY
(`scoped(..., "admin")` becomes `scoped(..., "viewer")` in `review_asset`; a file change under `app/` changes the runtime fingerprint and
the pool fixture breaks). The route keeps its dependant; only the function it calls is swapped (the route is found by the identity of its
function, because included routers are groups in this FastAPI). The failing assertion is written to a file.
Run from the repo with AMC_TEST_PG=1, AMC_PROBE_REPO=<repo> and AMC_PROBE_TRACE=<trace file>:
    pytest -q -p no:cacheprovider --tb=short -c pyproject.toml <this file>"""
import inspect
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["AMC_PROBE_REPO"]) / "tests"))

from fastapi import HTTPException  # noqa: E402
from fastapi.routing import APIRoute, Mount, _iter_routes_with_context  # noqa: E402

from app import c3_studio_routes  # noqa: E402
from app.main import app  # noqa: E402
from test_storyboard_distribution import PG, pool  # noqa: E402,F401
from test_storyboard_distribution import test_client_reviewer_cannot_approve_studio_work as the_test  # noqa: E402

pytestmark = PG
OLD = 'doc, run = scoped(db, user, tenant_id, did, "admin")'
NEW = OLD.replace('"admin"', '"viewer"')


def holders(routes):
    """Every dependant object that can make a route call `review_asset`: the route's own and, when the route sits in a group, the
    group context's copy (the handler reads one of them at request time; both are swapped)."""
    for route, context in _iter_routes_with_context(routes):
        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from holders(route.app.routes)
        elif isinstance(route, APIRoute):
            for dependant in (route.dependant, getattr(context, "dependant", None)):
                if dependant is not None and dependant.call is c3_studio_routes.review_asset:
                    yield dependant


def test_probe(pool, monkeypatch):
    source = inspect.getsource(c3_studio_routes.review_asset)
    assert source.startswith('@router.post("/approvals")') and source.count(OLD) == 1
    namespace = dict(vars(c3_studio_routes))
    exec(compile(source.split("\n", 1)[1].replace(OLD, NEW), "c3_studio_routes.py (in memory)", "exec"), namespace)  # a mutation must compile
    found = list(holders(app.routes))
    assert 1 <= len(found) <= 2, len(found)
    for dependant in found:
        monkeypatch.setattr(dependant, "call", namespace["review_asset"])
    assert all(dependant.call is namespace["review_asset"] for dependant in found) and not list(holders(app.routes))
    trace = Path(os.environ["AMC_PROBE_TRACE"])
    trace.write_text(f"holders swapped: {len(found)}", encoding="utf-8")
    chains = []

    def noted(self, status_code, detail=None, headers=None):
        """Under the mutation, keep where each 404 is raised (function:line from the raise outwards)."""
        if status_code == 404:
            chains.append(" <- ".join(f"{frame.function}:{frame.lineno}" for frame in inspect.stack()[1:8]))
        original(self, status_code, detail=detail, headers=headers)

    original = HTTPException.__init__
    monkeypatch.setattr(HTTPException, "__init__", noted)
    try:
        the_test(pool)
    except AssertionError as exc:
        trace.write_text(f"holders swapped: {len(found)}\n" + str(exc.args[0] if exc.args else exc)[:2400], encoding="utf-8")
        raise
    counted = Counter(chains)
    trace.write_text(f"holders swapped: {len(found)}\n404 raised: {len(chains)}\n" + "\n".join(f"{count} x {chain[:400]}" for chain, count in counted.items()), encoding="utf-8")
    raise AssertionError("the test stayed green with the role requirement of the group approvals lowered")
