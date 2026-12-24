"""Throwaway probe of run 57 (SQLite): the clarification-approval test with the write role of `Workspace.__init__` lowered IN
MEMORY (the file mutation of the same line left the test green), recording where each 404 is raised (function:line from the
raise outwards; the line of `__init__` counts from its `def`).
Run from the repo without AMC_TEST_PG, with AMC_PROBE_REPO=<repo> and AMC_PROBE_TRACE=<trace file>:
    pytest -q -p no:cacheprovider --tb=short -c pyproject.toml <this file>"""
import inspect
import os
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["AMC_PROBE_REPO"]) / "tests"))

import pytest  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from app import business_workspace  # noqa: E402
from test_c3_clarification import test_client_reviewer_cannot_approve_the_unit_correction as the_test  # noqa: E402

pytest_plugins = ["agency_fixtures", "conftest"]  # the fixtures of tests/conftest.py are not loaded for a file outside the repo
OLD = 'require_tenant(db, user, tenant, "editor" if write else "viewer").role'
NEW = OLD.replace('"editor" if write else "viewer"', '"viewer"')


def test_probe(api, monkeypatch):
    source = textwrap.dedent(inspect.getsource(business_workspace.Workspace.__init__))  # a method's source is indented
    assert source.count(OLD) == 1
    namespace = dict(vars(business_workspace))
    exec(compile(source.replace(OLD, NEW), "business_workspace.py (in memory)", "exec"), namespace)  # a mutation must compile
    monkeypatch.setattr(business_workspace.Workspace, "__init__", namespace["__init__"])
    assert business_workspace.Workspace.__init__ is namespace["__init__"]
    chains = []

    def noted(self, status_code, detail=None, headers=None):
        if status_code == 404:
            chains.append(" <- ".join(f"{frame.function}:{frame.lineno}" for frame in inspect.stack()[1:7]))
        original(self, status_code, detail=detail, headers=headers)

    original = HTTPException.__init__
    monkeypatch.setattr(HTTPException, "__init__", noted)
    the_test(api)
    text = "\n".join(dict.fromkeys(chains))
    Path(os.environ["AMC_PROBE_TRACE"]).write_text(text, encoding="utf-8")
    raise AssertionError("the test stayed green with the write role lowered; 404 raised at:\n" + text)
