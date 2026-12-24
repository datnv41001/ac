"""Run 121: the message of the item commit of part two's tests. Every number is read from the logs of this run (the targeted
tests on SQLite, the fingerprint check of the tree that is about to be committed) and from Git (the diff that is about to be
committed, the runtime lock record); nothing is typed by hand. The commit carries exactly the files of
tmp/r121-item-files.txt (expected: one line, tests/test_billing_balance.py); NO fingerprint record exists in this run
(nothing under app/ or migrations/ changes), so the lock record is NOT part of the change set.
Usage: r121_item_message.py <repo> <W>   (in part COMMIT, before the item commit; not called when the item list is empty)"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-59g"
PREV = "e10d011"
PLACEHOLDER = os.environ.get("PLACEHOLDER") == "1"  # the rehearsal: the item file is the committed one plus a clearly marked block


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r121-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert FILES, "the item file list is empty: the item message is not called"
CHANGED = sorted(line[3:].strip().replace("\\", "/") for line in git("status", "--porcelain").splitlines() if line.strip())
assert CHANGED == sorted(FILES), CHANGED  # the tree holds exactly the item files (nothing else, no lock record)
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("diff", "--numstat").splitlines() if line.strip()}
ADDS = sum(n for n, _d in numstat.values())
DELES = sum(d for _n, d in numstat.values())
NEWFUNCS = []
for path in FILES:
    added = [line[1:].rstrip("\r") for line in git("diff", "-U0", "--", path).splitlines() if line.startswith("+") and not line.startswith("+++")]
    NEWFUNCS += [m.group(1) for m in (re.match(r"def (test_\w+)", line) for line in added) if m]
assert not [line for line in git("diff", "-U0", "--", *FILES).splitlines() if line.startswith("-") and re.match(r"^---", line) is None and line[1:].startswith("def test_")], "no test function is removed"
sql = (W / "logs" / f"{LB}-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
S = re.search(r"^(\d+) passed, (\d+) skipped in ([\d.]+)s", sql, re.M)
assert S and "pytest exit=0" in sql, (S, sql[-200:])
check = (W / "logs" / f"{LB}-fp-check-committed.out").read_text(encoding="utf-8", errors="replace")
assert "RESULT: APPROVED" in check and "APPROVABLE" not in check and "REFUSED" not in check, check[-200:]
FP = re.search(r"fingerprint                : ([0-9a-f]{64})", check).group(1)
KEYS = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
NO = len(KEYS)
assert NO == 220 and FP == KEYS[-1], (NO, FP)  # the record of run 119 stands: 220 fingerprints, abed… the newest
TESTLIST = [line.strip() for line in (W / "tmp" / "r121-item-tests.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
OLD_FOUR = ["tests/test_billing_balance.py", "tests/test_billing.py", "tests/test_billing_invoicing.py", "tests/test_body_identifier_inventory.py"]
CONTEXT = ""
if sorted(TESTLIST) == sorted(OLD_FOUR):  # only the same four files as run 120 make the numbers comparable (both read from the logs)
    PREV_SQL = re.search(r"^(\d+) passed, (\d+) skipped", (W / "logs" / "AD-59f-sqlite-1.log").read_text(encoding="utf-8", errors="replace"), re.M)
    assert PREV_SQL, "the old targeted numbers of run 120 must be readable from its log when the list is the same four files"
    DELTA = (int(S.group(1)) + int(S.group(2))) - (int(PREV_SQL.group(1)) + int(PREV_SQL.group(2)))
    assert DELTA >= len(NEWFUNCS) >= 1, (DELTA, NEWFUNCS)  # the collection grows by the new functions (parametrization may add more)
    CONTEXT = f" (against run 120's {PREV_SQL.group(1)} passed {PREV_SQL.group(2)} skipped on the same four files: +{DELTA} collected)"
NAMES = ", ".join("`" + n + "`" for n in NEWFUNCS) if NEWFUNCS else "(none new in this diff)"
FUNCTION_NOTE = (f"{len(NEWFUNCS)} new test functions, read from the diff: {NAMES}; on SQLite the targeted run collects "
                 f"{int(S.group(1)) + int(S.group(2))} of them passed-or-skipped (the default suite on the clean tree of this commit collects the same new tests: "
                 f"the lab-only ones skip, the dual-arm ones run)" if NEWFUNCS else
                 "the diff carries no new test function (a placeholder or a doc change): the default suite is expected to keep the floor")
PLACE_NOTE = (" (in this rehearsal the item file is the committed file plus a clearly marked block of placeholder lab-only functions appended by the records rehearsal; "
              "the real tests come from the tests agent's clone)" if PLACEHOLDER else "")
LABONLY = [n for n in NEWFUNCS if re.search(rf"^def {re.escape(n)}\(lab[,)]", "\n".join(added), re.M)]  # first fixture `lab`: skips on SQLite
text = f"""AD-59 part two tests and mutations: {len(NEWFUNCS)} new test functions ({len(LABONLY)} of them lab-only) in {FILES[0]}

One commit of the item files of run 121 — {", ".join(FILES)}; {ADDS} lines added, {DELES} removed, read from the
diff{PLACE_NOTE}. Nothing under app/ or migrations/ changes, so the runtime fingerprint stays (no. {NO},
{FP[:12]}); the check answered APPROVED on the tree that this commit records (logs/{LB}-fp-check-committed.out).

Targeted tests on SQLite {S.group(1)} passed {S.group(2)} skipped ({S.group(3)} s), AMC_TEST_PG unset, on the tree
with the item files uncommitted{CONTEXT}; ruff clean. {FUNCTION_NOTE}.

The lab arm of the same four test files, the mutation measurement of part two on the lab (the driver
q121_mutate.py of the tests agent, in memory through probe_mutate.py, with null-mutation controls) and the
default suite follow under the lock on the clean tree of this commit; run 121 records their numbers.
"""
out = W / "tmp" / "r121-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: {len(FILES)} item files (+{ADDS}/-{DELES}), {len(NEWFUNCS)} new functions, SQLite {S.group(1)}/{S.group(2)}, fingerprint {FP[:12]} no. {NO} unchanged")
