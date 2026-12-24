"""Run 96: the fifth mutation again, against the test that asserts the scope of the staff member in charge through the API
(the overdue test); the first run pointed it at the isolation test, which keeps that rule in raw SQL only.
Usage (with the lab environment loaded and AMC_TEST_PG=1): r96_mutate_b.py <repo> <W>"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LABEL, MODULE = "AD-60e", "app/influence_execution.py"
OVERDUE = "tests/test_influence_execution.py::test_an_event_task_is_overdue_only_as_read_and_the_client_only_reads"
LOOKUP = 'found = db.scalar(text("SELECT amc_acl.influence_staff(:t, :u)"), {"t": tenant_id, "u": assignee_id})'
assert os.environ.get("AMC_TEST_PG") == "1", "a lab mutation needs AMC_TEST_PG=1"


def tree():
    return [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]


before = tree()
assert not before, before
spec = W / "tmp" / "r96-mut-5.json"
spec.write_text(json.dumps({"file": MODULE, "after": "def assignee_of(", "old": LOOKUP, "new": "found = True"}), encoding="utf-8")
log = W / "logs" / f"{LABEL}-mut-5b.log"
run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "code_mutate_pg.py"), str(repo), OVERDUE, str(spec), str(log)],
                     capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTEST_ADDOPTS="--tb=short"))
out = run.stdout + run.stderr
verdict = next((line for line in reversed(out.split("\n")) if line.startswith("reverted:")), "")
exit_line = next((line for line in out.split("\n") if " exit " in line), "")
code = int(exit_line.split(" exit ")[1].split()[0]) if " exit " in exit_line else -1
red = code not in (0, -1) and "reverted: True" in verdict
print(f"mutation 5 against the overdue test: pytest exit {code} | {verdict[:40]} | {'KILLED' if red else 'SURVIVED OR NOT REVERTED'}")
print("   " + " | ".join(line[:150] for line in out.split("\n") if line.startswith("E  "))[:480])
after = tree()
print("tree after the mutation:", after)
print(f"RESULT: {'1 of 1' if red and after == before else 'NOT CLEAN'}")
sys.exit(0 if red and after == before else 1)
