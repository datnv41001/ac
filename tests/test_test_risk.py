"""AD-37: every test file has a CI job or a written reason, the tables say what ci.yml does, and the parts of the suite lose no file."""
import json
from pathlib import Path
import re
import subprocess

import pytest

from scripts import test_discovery_inventory as discovery
from scripts import test_parts, test_risk

CI = (test_risk.ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_no_test_file_is_without_a_job_and_without_a_reason():
    listed, called = test_risk.rows(), test_risk.gates()
    assert test_risk.unexplained(listed, called) == []
    # A reason for a file that has a job, or that is gone, is out of date.
    uncalled = {name for name, _, status, _ in listed if status == "Chưa thấy"}
    assert set(test_risk.ON_DEMAND) <= uncalled


def test_both_documents_say_what_the_workflow_does():
    skips = json.loads(test_risk.COUNTS.read_text(encoding="utf-8"))
    risk = test_risk.render(skips, test_risk.rows(), test_risk.gates())
    assert test_risk.REPORT.read_text(encoding="utf-8") == risk, "python scripts/test_risk.py --write"
    assert discovery.REPORT.read_text(encoding="utf-8") == discovery.render(discovery.inventory(discovery.ROOT)), \
        "python scripts/test_discovery_inventory.py --write"
    assert sum(sum(counts.values()) for counts in skips["files"].values()) == skips["skipped"] <= skips["tests"]


def test_a_gate_is_read_from_the_job_and_the_step(tmp_path):
    workflow = tmp_path / ".github/workflows/ci.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("on: push\njobs:\n  a:\n    if: github.event_name == 'push'\n    steps:\n      - run: pytest tests/browser_a.py \\\n          tests/browser_b.py\n"
                        "  b:\n    steps:\n      - run: pytest tests/browser_b.py\n      - if: github.event_name != 'push'\n        run: pytest tests/browser_c.py\n"
                        "  c:\n    if: *full_run\n    steps:\n      - run: pytest tests/browser_d.py::test_x\n", encoding="utf-8")
    assert test_risk.gates(tmp_path) == {"tests/browser_a.py": {"push"}, "tests/browser_b.py": {"push", "full"}, "tests/browser_c.py": {"full"},
                                         "tests/browser_d.py": {"full"}}
    listed = [("tests/browser_d.py", 1, "Trực tiếp", ""), ("tests/browser_new.py", 1, "Chưa thấy", "")]
    assert test_risk.unexplained(listed, test_risk.gates(tmp_path)) == ["tests/browser_new.py"]


def test_skips_are_counted_once_from_the_parts_of_a_run(tmp_path):
    part = tmp_path / "part.xml"
    part.write_text('<testsuites><testsuite><testcase classname="tests.test_billing" name="a[postgres]"><skipped type="pytest.skip" '
                    'message="Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests"/></testcase><testcase classname="tests.test_billing" name="a[sqlite]"/>'
                    '<testcase classname="tests.test_x" name="b"><skipped type="pytest.xfail" message=""/></testcase></testsuite></testsuites>')
    assert test_risk.counted([part, part]) == {"tests": 3, "skipped": 1, "files": {"tests/test_billing.py": {"A": 1}}, "without_sqlite_arm": {}}
    part.write_text(part.read_text().replace('<testcase classname="tests.test_billing" name="a[sqlite]"/>', ""))
    assert test_risk.counted([part])["without_sqlite_arm"] == {"tests/test_billing.py": 1}
    assert [test_risk.group_of(name) for name in ("tests/test_billing.py", "tests/test_client_isolation.py", "tests/test_vocabulary.py")] == ["T", "C", "N"]


def test_the_parts_of_the_suite_cover_every_file_once():
    names = subprocess.check_output(["git", "ls-files", "-z", "--", "tests/*.py"], cwd=test_risk.ROOT).decode().split("\0")
    files = {name for name in names if re.search(r"(^|/)(test_[^/]*|[^/]*_test)\.py$", name)}
    parts = [test_parts.divide(files, part) for part in ["kept", *re.search(r"part: \[(.*)\]", CI)[1].replace("'", "").split(", ")]]
    alone = {name for name in files if Path(name).name in test_parts.ALONE}
    assert set().union(*parts) == files - alone and sum(map(len, parts)) == len(files - alone) and all(parts)
    # What no part holds has a job of its own in the full run, and that job covers all of its own parts.
    job = CI.split("\n  identifier-sweep:\n", 1)[1].split("\n  upgrade-tests:\n", 1)[0]
    assert len(alone) == len(test_parts.ALONE) == 1 and "if: *full_run" in job and f"{next(iter(alone))} --junitxml" in job and " -k " not in job
    sweeps = re.search(r"sweep: \[(.*)\]", job)[1].replace("'", "").split(", ")
    assert sweeps == [f"{n}/{len(sweeps)}" for n in range(1, len(sweeps) + 1)]
    for wrong in ("4/3", "0/3", "", "rest"):
        with pytest.raises(ValueError):
            test_parts.divide(files, wrong)


def test_the_files_that_write_uploaded_evidence_stay_in_the_job_that_uploads_it():
    job = CI.split("\n  api-tests:\n", 1)[1].split("\n  api-parts:\n", 1)[0]
    variables = set(re.findall(r"\b(AMC_\w*(?:EVIDENCE|RESULTS))=", job))
    assert len(variables) > 10
    for file in Path(test_risk.ROOT / "tests").glob("test_*.py"):
        if variables & set(re.findall(r"\bAMC_\w+", file.read_text(encoding="utf-8"))) and file.name != Path(__file__).name:
            assert test_parts.divide({file.name}, "kept") == {file.name}, file.name


def test_a_job_that_starts_an_earlier_release_fetches_the_whole_history():
    # Run 519 failed on this: the newest commit alone holds no earlier release, and a checkout fetches no more unless it is asked to.
    tests = test_risk.ROOT / "tests"
    sources = {path.stem: path.read_text(encoding="utf-8") for path in tests.glob("*.py")}
    needs = {name for name, text in sources.items() if re.search(r'"git", "(?:archive|show)"', text) and name != Path(__file__).stem}
    while more := {name for name, text in sources.items() if name not in needs
                   and any(re.search(rf"(?:from|import) (?:tests\.)?{other}\b|from tests import [^\n]*\b{other}\b", text) for other in needs if not other.startswith("test_"))}:
        needs |= more  # through helpers only: who borrows a function from a test file does not run its tests
    assert "test_business_authority_paths" in needs
    jobs = re.split(r"(?m)^  ([\w-]+):\n", CI.split("\njobs:\n", 1)[1])
    for name, body in zip(jobs[1::2], jobs[2::2], strict=True):
        called = needs & set(re.findall(r"tests/(\w+)\.py", body))
        assert not called or "fetch-depth: 0" in body, (name, sorted(called))
