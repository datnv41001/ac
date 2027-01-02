"""AD-24 · The release report holds 49 modules, 37 roles and 24 workflows, every evidence link opens, and no level is typed or exceeds
what a recorded run shows. Only files are read: no database, no network."""
import json
import re
from pathlib import Path

import pytest

from scripts import release_readiness as rr

ROOT = Path(__file__).resolve().parents[1]
GOOD = {"kind": "module", "tests": ["a", "b"], "whole": True}
PASSED, ON_PG = {"sqlite": "passed", "pg": "passed", "pg_cases": 0}, {"sqlite": "skipped", "pg": "passed", "pg_cases": 1}


def document():
    return rr.text_of(rr.DOCUMENT)


def test_the_report_holds_exactly_49_modules_37_roles_and_24_workflows():
    text = document()
    shown = {"module": re.findall(r"^\| ((?:SAA|AGY|MKT|AIO)-\d\d) \|", text, re.M), "workflow": re.findall(r"^\| (WF-\d\d) \|", text, re.M),
             "vai trò": re.findall(r"^\| (ai-[a-z-]+) \|", text, re.M)}
    assert {kind: len(ids) for kind, ids in shown.items()} == rr.EXPECTED == {"module": 49, "vai trò": 37, "workflow": 24}
    assert all(len(set(ids)) == len(ids) for ids in shown.values())
    assert shown["vai trò"] == [r["id"] for r in json.loads(rr.text_of("catalog/agent_roles.json"))]


def test_the_report_is_what_the_sources_and_the_receipts_give():
    assert rr.rendered(document(), rr.receipts()) == document(), "run: python scripts/release_readiness.py --write"


def test_every_evidence_link_opens():
    links = re.findall(r"\]\(([^)]+)\)", document())
    assert len(links) > 150
    for link in links:
        path, _, anchor = link.partition("#")
        target = ROOT / "docs" / path
        assert target.is_file(), link
        if anchor:
            slugs = [re.sub(r"[^\w\- ]", "", line.lstrip("# ").lower()).replace(" ", "-") for line in target.read_text(encoding="utf-8").split("\n") if line.startswith("#")]
            assert anchor in slugs, link


def test_a_level_follows_from_recorded_runs_and_never_passes_l3():
    def level(a, b, **row):
        return rr.level_of(GOOD | row, {"a": a, "b": b})
    assert level(PASSED, ON_PG) == "L3"
    assert level(PASSED, PASSED) == "L2"  # no case used PostgreSQL
    assert level(ON_PG, {"sqlite": "passed", "pg": "changed"}) == "L2"  # the file changed after the PostgreSQL run
    for unproved in ({}, {"sqlite": "skipped"}, {"sqlite": "skipped", "pg": "skipped"}, {"sqlite": "skipped", "pg": "changed"}, {"sqlite": "failed", "pg": "passed", "pg_cases": 1}):
        assert level(ON_PG, unproved) == "L1"
    assert level(ON_PG, ON_PG, whole=False) == "L1" and level(ON_PG, ON_PG, tests=[]) == "L1"
    assert level(ON_PG, ON_PG, kind="vai trò", bound=False) == "L0"
    assert rr.LEVELS == ("L0", "L1", "L2", "L3")
    cells = re.findall(r"^\| (?:(?:SAA|AGY|MKT|AIO|WF)-\d\d|ai-[a-z-]+) \| [^|]+ \| ([^|]+) \|", document(), re.M)
    assert len(cells) == 110 and set(cells) <= set(rr.LEVELS)


def test_only_roles_with_an_adapter_stand_above_l0():
    bound = rr.bound_roles()
    assert "Sáu vai trò AI đã chạy" in document() and len(bound) == 6
    for row in (r for r in rr.rows() if r["kind"] == "vai trò"):
        assert (rr.level_of(row, rr.receipts()["outcomes"]) != "L0") == (row["id"] in bound)


def test_a_missing_row_gate_or_test_stops_the_report(monkeypatch):
    rr.check()
    for name, table, said in (("ROWS", {k: v for k, v in rr.ROWS.items() if k != "WF-24"}, "WF-24"),
                              ("ROWS", rr.ROWS | {"WF-24": ("G-XX", "", "")}, "unknown gate G-XX"),
                              ("GATES", rr.GATES | {"G-NT": ("x", "x", "no-such-file.md", "x")}, "no-such-file.md does not exist"),
                              ("EXPECTED", rr.EXPECTED | {"module": 48}, "counts"),
                              ("ROLE_TESTS", {k: v for k, v in rr.ROLE_TESTS.items() if k != "ai-video-storyboard"}, "ai-video-storyboard")):
        with monkeypatch.context() as patch, pytest.raises(ValueError, match=said):
            patch.setattr(rr, name, table)
            rr.check()
    links = rr.modules_matrix.READ_LINKS
    with monkeypatch.context() as patch, pytest.raises(ValueError, match="test_not_there does not exist"):
        patch.setitem(links, "SAA-01", links["SAA-01"] | {"tests": ["tests/test_api.py::test_not_there"]})
        rr.check()


def test_what_the_report_calls_api_only_has_a_route_and_no_screen():
    screens = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "app/static").glob("*.js"))
    routes = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "app").glob("*.py"))
    for name, (_, _, api) in rr.ROWS.items():
        for segment in api.split():
            assert "/" + segment in routes and "/" + segment not in screens, f"{name}: {segment} now has a screen or lost its route; correct ROWS"


def test_results_are_read_from_junit_files_and_old_runs_do_not_vouch_for_changed_tests(tmp_path, monkeypatch):
    def junit(name, cases):
        body = "".join(f'<testcase classname="tests.test_x" name="{n}">{inner}</testcase>' for n, inner in cases)
        (tmp_path / name).write_text(f"<testsuites><testsuite>{body}</testsuite></testsuites>", encoding="utf-8")
        return tmp_path / name
    skip = '<skipped message="needs a server"/>'
    light = junit("light.xml", [("test_a[one]", ""), ("test_a[two]", skip), ("test_b", ""), ("test_c", '<failure message="x"/>')])
    heavy = junit("heavy.xml", [("test_a[one]", ""), ("test_a[two]", ""), ("test_b", ""), ("test_c", ""), ("test_e[postgres]", ""), ("test_f", "")])
    monkeypatch.setattr(rr, "ROOT", tmp_path)
    monkeypatch.setattr(rr, "rows", lambda: [{"tests": [f"tests/test_x.py::test_{n}" for n in "abcdef"]}])
    monkeypatch.setattr(rr, "postgres_only", lambda: {"tests/test_x.py::test_f"})
    monkeypatch.setattr(rr, "changed_since", lambda commit, *places: {"tests/test_x.py"} if (commit, places) == ("old", ("tests",)) else {"app/a.py"} if commit == "old" else set())

    def saved(pg_commit):
        rr.take_receipts([light], [heavy], "new", pg_commit, "lab")
        outcomes = json.loads((tmp_path / rr.RECEIPTS).read_text(encoding="utf-8"))["outcomes"]
        return [outcomes[f"tests/test_x.py::test_{n}"] for n in "abcdef"]
    only_pg = {"pg": "passed", "pg_cases": 1}
    assert saved("new") == [PASSED | {"pg_cases": 1}, PASSED, {"sqlite": "failed", "pg": "passed", "pg_cases": 0}, {}, only_pg, only_pg]
    assert saved("old")[0] == {"sqlite": "passed", "pg": "changed"}
    runs = json.loads((tmp_path / rr.RECEIPTS).read_text(encoding="utf-8"))["runs"]
    assert "1 tệp mã ứng dụng đã đổi" in runs[1]["text"] and "mã ứng dụng" not in runs[0]["text"]
    assert "1 phép thử đỏ trong cả lần chạy: `tests/test_x.py::test_c`" in runs[0]["text"] and "không có phép thử đỏ" in runs[1]["text"]
