"""Row 3 of the negative test matrix over every route (AD-61): an identifier of another scope, wherever a request carries it, selects nothing.

tests/twin_sweep.py says how a place is swept. tests/identifier_scope_table.py says where: each place of each operation of the app that can
name a record stands there with the scenario that sweeps it, a test written by hand, or a reason from the closed list below. The places are
read from the code, so a new route or a new field turns the first test red until somebody decides.

The reading of row 3 is ours (proposal G-9, reading B, waiting for the owner): a field that can select a record of another scope has a test,
any other field has a written reason.

Not swept here: another client of the same organisation. Where the table names a test written by hand, that test decides.

The whole sweep takes long. AMC_SWEEP_PART=2/4 runs the second of four independent parts."""

import ast
import importlib
import os
import re
import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
from anyio.from_thread import start_blocking_portal
from fastapi.testclient import TestClient
from sqlalchemy import event

import agency_fixtures
from agency_fixtures import postgres_api
from app.main import app
from identifier_scope_table import BY_HAND, LEFT_OUT, NAMED, NOT_ON_SERVER, POSTGRES_ONLY, REASONED, SCENARIOS, SWEPT
from route_inventory import OWN_KEYS, operations
from test_client_decision_scope import bind_of
from twin_sweep import PatchAll, Replaced, Server, Twins

TESTS = Path(__file__).resolve().parent
PART, _, PARTS = os.environ.get("AMC_SWEEP_PART", "1/1").partition("/")
# Why a place needs no sweep. A reason is one of these; anything else is a test.
REASONS = {
    "fixed list": "a name from a list in the code, the same for every organisation",
    "own line": "a name the caller gives to a line of its own request; it is compared inside this request only",
    "own record": "looked up only among the records of the scope that the path has already selected and checked",
    "no organisation": "a public route: the path names a kind of sender, and the signed delivery chooses the record",
}
# A query parameter that chooses a record although its name does not end in "id".
QUERY = {"after", "cursor", "snapshot"}


def places():
    """(operation, place) of everything a request can name a record with."""
    for operation in operations():
        for name in operation.in_path:
            yield operation.name, "path:" + name
        for name in operation.in_query:
            if name.endswith("_id") or name in QUERY:
                yield operation.name, "query:" + name
        for name in operation.in_body:
            yield operation.name, "body:" + name


def decisions():
    """(operation, place) of every line of the table, once for each time it stands there."""
    yield from ((name, place) for rows in SWEPT.values() for name, found in rows.items() for place in found.split())
    yield from ((name, place) for table in (BY_HAND, REASONED) for name, rows in table.items() for place in rows)


def test_every_place_that_can_name_a_record_is_swept_or_has_a_reason():
    found, decided = set(places()), list(decisions())
    assert len(decided) == len(set(decided)), "one place, one decision"
    assert not (missing := sorted(found - set(decided))), {"sweep it, name a test, or give a reason in tests/identifier_scope_table.py": missing}
    assert not (gone := sorted(set(decided) - found)), {"no longer in the app: take it out of tests/identifier_scope_table.py": gone}


def test_every_decision_points_at_something_that_exists():
    assert set(SWEPT) == set(SCENARIOS) and {*POSTGRES_ONLY, *NOT_ON_SERVER} <= set(SCENARIOS)
    assert {reason for rows in REASONED.values() for reason, _ in rows.values()} <= set(REASONS)
    assert not set(LEFT_OUT) & set(SCENARIOS.values())
    for test in sorted({*SCENARIOS.values(), *LEFT_OUT, *(test for rows in BY_HAND.values() for test in rows.values())}):
        module, _, function = test.partition("::")
        tree = ast.parse((TESTS / f"{module}.py").read_text(encoding="utf-8"))
        assert any(isinstance(node, ast.FunctionDef) and node.name == function for node in tree.body), test
    # A reason names the line of the code that was read for it.
    for rows in REASONED.values():
        for _, (file, words) in rows.values():
            assert words in (TESTS.parent / file).read_text(encoding="utf-8"), (file, words)


def test_what_one_twin_replaces_is_its_own_and_nothing_of_it_stays_behind():
    place, book = SimpleNamespace(read="real"), {"kept": 1}
    with Replaced() as replaced:
        with pytest.MonkeyPatch.context() as first:
            first.setattr(place, "read", "a")
            first.setitem(book, "new", "a")
            replaced.switch("a", "b")
            assert (place.read, book) == ("real", {"kept": 1})
            second = pytest.MonkeyPatch()
            second.setattr(place, "read", "b")
            second.setitem(book, "new", "b")
            replaced.switch("b", "a")
            assert (place.read, book["new"]) == ("a", "a")
        assert (place.read, book) == ("real", {"kept": 1})  # the first twin is done while the second one still works
        replaced.switch("a", "b")
        assert (place.read, book["new"]) == ("b", "b")
        second.undo()
    assert (place.read, book) == ("real", {"kept": 1})


def test_a_module_imported_during_a_scenario_gets_the_real_helpers_back(monkeypatch):
    real, stand_in, late = agency_fixtures.account, object(), ModuleType("imported_late")
    with PatchAll(((agency_fixtures, "account", stand_in),)):
        late.account = agency_fixtures.account  # what `from agency_fixtures import account` does
        monkeypatch.setitem(sys.modules, "imported_late", late)
        assert late.account is stand_in
    assert late.account is agency_fixtures.account is real


@contextmanager
def in_memory():
    """A client with one event loop for all its requests. A loop for each, as TestClient does by itself, uses up the sockets of the computer
    in a sweep of thousands."""
    api = TestClient(app, client=("127.0.0.1", 50000))
    with start_blocking_portal() as api.portal:
        yield api


@pytest.fixture(params=["sqlite", "postgres"])
def arm(request):
    """A client and, on PostgreSQL, a reader of every table past the row policies."""
    if request.param == "sqlite":
        request.getfixturevalue("client")
        with in_memory() as api:
            yield api, None
        return
    if os.environ.get("AMC_TEST_PG") != "1":
        pytest.skip("Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests")
    store = Server(os.environ["AMC_MIGRATION_DSN"])
    try:
        with postgres_api() as api:
            yield api, store
    finally:
        store.close()


def scenario_of(test):
    module, _, function = test.partition("::")
    module = importlib.import_module(module)
    return getattr(module, function), module


def as_twins(arm, test, wanted):
    twins = Twins(arm[0], "tenant", wanted=wanted, most=1, store=arm[1], alone=test in {SCENARIOS[code] for code in POSTGRES_ONLY})
    return twins, lambda: twins.run(*scenario_of(test))


def in_memory_only(code):
    """A test that puts itself on SQLite, as its author wrote it, or one of NOT_ON_SERVER."""
    marks = getattr(scenario_of(SCENARIOS[code])[0], "pytestmark", ())
    return code in NOT_ON_SERVER or any(mark.name == "parametrize" and mark.args[0] == "api" and list(mark.args[1]) == ["sqlite"] for mark in marks)


def clean(twins):
    """The places where every identifier of the other twin was refused or found nothing. Where a caller also names new things of its own, the
    name the other twin uses works like any other: those places stand in NAMED."""
    fine = {"refused", "empty", "own"}
    return {(name, place) for (name, place), kinds in twins.found.items()
            if {kind.split()[0] for kind in kinds} <= (fine | {"named"} if place in NAMED.get(name, "").split() else fine)}


@pytest.mark.parametrize("code", sorted(SCENARIOS)[int(PART) - 1::int(PARTS)])
def test_an_identifier_of_another_organisation_selects_nothing(arm, code):
    if code in POSTGRES_ONLY and not arm[1]:
        pytest.skip("The fixtures of this scenario exist on PostgreSQL only")
    if arm[1] and in_memory_only(code):
        pytest.skip("This scenario runs on SQLite only")
    promised = {(name, place) for name, found in SWEPT[code].items() for place in found.split()}
    twins, run = as_twins(arm, SCENARIOS[code], promised)
    run()
    assert not twins.problems, twins.problems
    left = promised - clean(twins)
    if arm[1]:  # a command key of the other twin may be used, and that cannot be put back there: SQLite sweeps those
        left = {(name, place) for name, place in left if not place.startswith("body:") or re.split("[.:]", place)[-1] not in OWN_KEYS}
    assert not left, {"promised but not swept": sorted(left)}


@contextmanager
def without_filter(twins, column):
    """The app as it would be if nobody had written `<table>.<column> = ?` into its reads. Memberships keep theirs: they say who is asking."""
    def loosen(conn, cursor, statement, parameters, context, many):
        if twins.attacking and column and statement.startswith("SELECT"):
            statement = re.sub(rf"\b((?!memberships\b)\w+\.{column} = \?)", r"(\1 OR 1)", statement)
        return statement, parameters
    event.listen(bind_of(), "before_cursor_execute", loosen, retval=True)
    try:
        yield
    finally:
        event.remove(bind_of(), "before_cursor_execute", loosen)


@pytest.mark.parametrize("column", ["tenant_id", None])
def test_the_sweep_sees_a_missing_scope_filter(client, column):
    """The same scenario with the same settings: red when the filter is gone, green when it is there."""
    with in_memory() as api:
        twins, run = as_twins((api, None), "test_contracts::test_isolation_hidden_draft_termination_and_raw_sql_rls", None)
        with without_filter(twins, column):
            run()
    kinds = {problem[2] for problem in twins.problems}
    assert kinds == ({"leaked", "told apart"} if column else set()), twins.problems
