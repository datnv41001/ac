"""Run 109: eight mutations of app/influence_execution.py on the withdrawal path, each compile-checked and reverted by
code_mutate_pg.py: the except branch of the withdraw route, three refusals before its write (a second withdrawal, a reconciled
outcome, a version not read), the audit event of the withdrawal, the receipt on a withdrawn outcome, the reason in the view and
the split of the summary. The rival-write test and the journey test of the withdrawal path must go red for them.
Usage (with the lab environment loaded and AMC_TEST_PG=1): r109_mutate.py <repo> <W>"""
import json
import os
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LABEL, MODULE = "AD-60p", "app/influence_execution.py"
RIVAL = "tests/test_influence_execution.py::test_rival_writes_reach_the_refusal_of_the_withdrawal_and_the_database_keeps_its_rules"
JOURNEY = "tests/test_influence_execution.py::test_a_declared_outcome_is_withdrawn_once_with_a_reason_counts_in_no_total_and_is_declared_again"
assert os.environ.get("AMC_TEST_PG") == "1", "a lab mutation needs AMC_TEST_PG=1"
SPECS = [
    ("1", "def withdraw_outcome(", "    except DBAPIError:", "    except ValueError:", RIVAL, "the rival withdrawal before withdraw_outcome is no longer caught"),
    ("2", "def withdraw_outcome(", '"The outcome is already withdrawn; it takes no change"', '"The outcome takes no change"', JOURNEY, "a second withdrawal is no longer told from the first"),
    ("3", "def withdraw_outcome(", 'if row.status == "reconciled":', 'if row.status == "never":', JOURNEY, "a reconciled outcome is no longer refused before the write (the database still refuses it, with another text)"),
    ("4", "def withdraw_outcome(", "if body.expected_version != row.version:", "if False:", JOURNEY, "the version read is no longer checked"),
    ("5", "def withdraw_outcome(", '"influence.outcome_withdrawn"', '"influence.outcome_withdraw"', JOURNEY, "the withdrawal leaves an audit event of another name"),
    ("6", "def reconcile_outcome(", 'if row.status == "withdrawn":', 'if row.status == "never":', JOURNEY, "a receipt on a withdrawn outcome is no longer refused before the write (the database still refuses it, with another text)"),
    ("7", "def outcome_view(", '"withdraw_reason": row.withdraw_reason,', '"withdraw_reason": None,', JOURNEY, "the view no longer shows the reason of the withdrawal"),
    ("8", "def totals(", "chosen = [row for row in rows if row.status == status]", "chosen = [row for row in rows if row.status != status]", JOURNEY, "the summary no longer tells the two statuses apart"),
]


def tree():
    return [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]


before = tree()
assert not before, before
results = []
for number, after, old, new, TEST, meaning in SPECS:
    spec = W / "tmp" / f"r109-mut-{number}.json"
    spec.write_text(json.dumps({"file": MODULE, "after": after, "old": old, "new": new}), encoding="utf-8")
    source = (repo / MODULE).read_text(encoding="utf-8")
    start = source.index(after)
    marks = [source.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\nclass ", "\n@router.")]
    end = min([found for found in marks if found != -1] or [len(source)])
    assert source[start:end].count(old) == 1, (number, source[start:end].count(old))
    at = source.index(old, start)
    compile(source[:at] + new + source[at + len(old):], MODULE, "exec")
    log = W / "logs" / f"{LABEL}-mut-{number}.log"
    run = subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "code_mutate_pg.py"), str(repo), TEST, str(spec), str(log)],
                         capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTEST_ADDOPTS="--tb=short"))
    out = run.stdout + run.stderr
    verdict = next((line for line in reversed(out.split("\n")) if line.startswith("reverted:")), "")
    exit_line = next((line for line in out.split("\n") if " exit " in line), "")
    code = int(exit_line.split(" exit ")[1].split()[0]) if " exit " in exit_line else -1
    red = code not in (0, -1) and "reverted: True" in verdict
    results.append(red)
    print(f"mutation {number} ({after}): {meaning}: pytest exit {code} | {verdict[:40]} | {'KILLED' if red else 'SURVIVED OR NOT REVERTED'}")
    print("   " + " | ".join(line[:150] for line in out.split("\n") if line.startswith("E  "))[:480])
after = tree()
print("tree after the mutations:", after)
print(f"RESULT: {sum(results)} of {len(results)} mutations killed")
sys.exit(0 if all(results) and after == before else 1)
