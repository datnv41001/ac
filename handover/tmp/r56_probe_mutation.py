"""Throwaway probe of run 56: the Landing-form visit test with the visitor comparison of `intake` removed IN MEMORY (a file change under
`app/` changes the runtime fingerprint and the pool fixture breaks before the first request, measured in run 55). The distribution
routes call `studio.intake` through the module attribute, so swapping that attribute is enough. The failing assertion is written to a
file because the mutation tools pass no `-s`.
Run from the repo with AMC_TEST_PG=1, AMC_PROBE_REPO=<repo> and AMC_PROBE_TRACE=<trace file>:
    pytest -q -p no:cacheprovider --tb=short -c pyproject.toml <this file>"""
import inspect
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["AMC_PROBE_REPO"]) / "tests"))

from app import production_studios  # noqa: E402
from test_storyboard_distribution import PG, pool  # noqa: E402,F401
from test_storyboard_distribution import test_landing_form_names_only_a_visit_of_this_visitor as the_test  # noqa: E402

pytestmark = PG
OLD = 'if not visit or visit["plan_id"] != plan["id"] or visit["visitor"] != visitor:'
NEW = 'if not visit or visit["plan_id"] != plan["id"]:'


def test_probe(pool, monkeypatch):
    source = inspect.getsource(production_studios.intake)
    assert source.startswith("def intake(") and source.count(OLD) == 1
    namespace = dict(vars(production_studios))
    exec(compile(source.replace(OLD, NEW), "production_studios.py (in memory)", "exec"), namespace)  # a mutation must compile
    monkeypatch.setattr(production_studios, "intake", namespace["intake"])
    try:
        the_test(pool)
    except AssertionError as exc:
        Path(os.environ["AMC_PROBE_TRACE"]).write_text(str(exc.args[0] if exc.args else exc)[:2400], encoding="utf-8")
        raise
    raise AssertionError("the test stayed green with the visitor comparison removed")
