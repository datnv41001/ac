"""Run 133: the weakened-copy proofs of part three of AD-61 (the error-response body of a route of each stage-3 module).
The protection is structural: no route of the four modules answers an unexpected failure itself, and the app registers no
handler for a plain Exception, so the server's middleware answers one body that names nothing. Each way of giving that up is
a mutant, changed IN MEMORY by the pytest plugin tmp/r133mut.py (never a file of the repo):
  1  echo    the app answers an unhandled exception with the exception's own text: the synthetic signing key and the note of
             the other tenant (service failure) or the connection string with a password (database failure) appear -> RED;
  2  trace   the app answers with the traceback -> RED;
  3  params  the app answers with the SQL statement and its bound values -> RED for the database failure (the note and the key
             are its parameters); the service failure has no statement, so its variants stay green under this mutant (stated).
Each mutant is judged on the SQLite arm (the default suite's branch) and run once more on the lab arm for the record. The lab
database gets the rows of the test only (as every lab test does): no scratch copy is needed; the driver still counts the
databases under amc_test_r133% at the end (must be 0). One log per attempt under <W>/tmp/r133-w0/logs.
The driver prints one line per mutant («mutation <n>: <name> ... KILLED|SURVIVED|BROKEN | ...»), one per control («control
<arm>: GREEN|NOT GREEN»), the count left, the tree before and after, and ONE line «RESULT: X of Y mutations killed; controls
that stayed green: Z of N» (exit 0 only when X = Y and Z = N, nothing is left and the tree did not change).
Verdict on the judged arm: KILLED when at least one of the eight variants failed and none errored; SURVIVED when all eight
passed; BROKEN otherwise (a red from a broken run is not evidence).
Usage (cwd = the repo, with the lab environment loaded for the lab arm; the values of the environment are never printed):
       q133_mutate.py <repo> <W> [--label=<label>]"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import psycopg

repo, W = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
LABEL = next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--label=")), "r133-reh")
LOGS = W / "tmp" / "r133-w0" / "logs"
TEST = "tests/test_error_response_hygiene.py::test_failed_request_on_a_module_route_returns_one_generic_body_and_leaves_no_row"
MUTANTS = [
    ("1", "echo", "the app answers an unhandled exception with the exception's own text",
     "the synthetic signing key and the other tenant's note (service failure) or the connection string with a password (database failure) stand in the body"),
    ("2", "trace", "the app answers an unhandled exception with its traceback", "«Traceback» stands in the body"),
    ("3", "params", "the app answers an unhandled exception with the SQL statement and its bound values",
     "the bound values stand in the body of the database failure; the service failure has no statement, so its variants stay green (stated)"),
]
ARMS = {"sqlite": 8, "lab": 16}  # variants of the test on each arm (the lab arm runs both branches of the fixture)


def tree():
    status = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout
    return [line for line in status.splitlines() if line.strip()]


def run(tag, what, *, arm, mutant=None):
    """One attempt in its own log: «arm» is «lab» (AMC_TEST_PG=1) or «sqlite» (the default suite's branch: AMC_TEST_PG not set).
    Returns (counts of the summary line, the variants that failed, the exit code, the first assertion lines)."""
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"r133-{LABEL}-{tag}.log"
    env = dict(os.environ, PYTHONUTF8="1", PYTHONPATH=str(W / "tmp") + os.pathsep + str(repo))
    env.pop("AMC_TEST_PG", None)
    if arm == "lab":
        env.update(AMC_TEST_PG="1")
    command = [sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-rfs"]  # -rfs: the summary names every failed item
    if mutant:
        env.update(R133_MUT=mutant)
        command += ["-p", "r133mut"]
    command += [TEST]
    stamp = time.strftime("%H:%M:%S")
    short = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    with log.open("w", encoding="utf-8", newline="\n") as held:
        held.write(f"tree {short} uncommitted={len(tree())} | {what} ({arm} arm, changed in memory only), started {stamp} on {time.strftime('%Y-%m-%d')}\n")
        held.flush()
        code = subprocess.run(command, cwd=str(repo), env=env, stdout=held, stderr=subprocess.STDOUT).returncode
        held.write(f"exit={code}\n")
    content = log.read_text(encoding="utf-8", errors="replace")
    summaries = [line.strip().lstrip("= ").strip() for line in content.splitlines() if re.match(r"^[0-9=]+ (failed|passed|error)", line.strip().lstrip("="))]
    counts = {kind: int(value) for value, kind in re.findall(r"(\d+) (failed|passed|error|skipped)", summaries[-1])} if summaries else {}
    failed_items = sorted(set(re.findall(r"^FAILED .*\[([a-z]+-[a-z]+-[a-z]+)\]", content, re.M)))
    errors = [line[:220] for line in content.splitlines() if line.startswith(("E  ", "ERROR"))]
    return counts, failed_items, code, errors[:2]


if "AMC_MIGRATION_DSN" not in os.environ:
    raise SystemExit("the lab environment is not loaded (AMC_MIGRATION_DSN missing): the lab arm and the count of the copies cannot run")
before = tree()
results, controls = [], []
for number, name, what, meaning in MUTANTS:
    counts, failed, code, lines = run(f"mut-{number}-sqlite", f"mutation {number} ({name}: {what})", arm="sqlite", mutant=name)
    if counts.get("failed", 0) >= 1 and counts.get("error", 0) == 0 and counts.get("failed", 0) + counts.get("passed", 0) == ARMS["sqlite"]:
        verdict = "KILLED"
    elif counts.get("failed", 0) == 0 and counts.get("passed", 0) == ARMS["sqlite"]:
        verdict = "SURVIVED"
    else:
        verdict = "BROKEN"
    results.append(verdict == "KILLED")
    lab_counts, lab_failed, lab_code, _lines = run(f"mut-{number}-lab", f"mutation {number} ({name}: {what}), for the record", arm="lab", mutant=name)
    print(f"mutation {number}: {name} ... {verdict} | pytest exit {code} | judged on the SQLite arm: {len(failed)} of {ARMS['sqlite']} variants red "
          f"({', '.join(failed)}) | the same mutant on the lab arm (for the record): {len(lab_failed)} of {ARMS['lab']} variants red, pytest exit {lab_code}")
    for line in lines:
        print("   " + line)
for arm in ("sqlite", "lab"):
    counts, failed, code, lines = run(f"ctl-{arm}", f"control (the new test without a mutant, {arm} arm)", arm=arm)
    want = {"passed": ARMS[arm]} | ({"skipped": 8} if arm == "sqlite" else {})
    controls.append(counts == want)
    print(f"control {arm}: {'GREEN' if counts == want else 'NOT GREEN (' + str(counts) + ')'} | pytest exit {code}")
    for line in lines:
        print("   " + line)
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
    left = owner.execute("SELECT count(*) FROM pg_database WHERE datname LIKE 'amc_test_r133%'").fetchone()[0]
print(f"scratch copies left under amc_test_r133%: {left}")
print("tree before the mutations:", before, "| after:", tree())
print(f"RESULT: {sum(results)} of {len(results)} mutations killed; controls that stayed green: {sum(controls)} of {len(controls)}")
sys.exit(0 if sum(results) == len(results) and sum(controls) == len(controls) and left == 0 and before == tree() else 1)
