"""Run 118: the mutations of the three `except` branches of the writing routes of part one of AD-59 (the tax-rate route has a
PostgreSQL arm and a SQLite arm), each applied IN MEMORY by $W/tmp/probe_mutate.py — nothing under app/ is written — and each
run against the tests of tests/test_billing_invoicing.py. Every mutant must turn its test red; a null mutation (control) must
leave the test green, which proves the probe can tell the two apart. Each attempt has its own log and its own trace file.
Usage (cwd = the repo, with the lab environment loaded and AMC_TEST_PG=1; without the lab environment only the SQLite arm runs):
    r118_mutate.py <repo> <W> [--only=N[,N...]] [--control]
Verdict of a mutant: KILLED when the trace file starts with «RED» (the test's own assertion failed), SURVIVED when it starts with
«stayed green», BROKEN otherwise (a red from a broken spec is not evidence: exit 2)."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
ONLY = set((sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--only=")), "")).split(",")) if "--only" in sys.argv or any(arg.startswith("--only=") for arg in sys.argv) else None
PROBE = Path(__file__).resolve().parent / "probe_mutate.py"  # the shared probe lies next to this driver, whatever workspace the logs go to
LABEL = next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--label=")), "AD-59d")  # each attempt its own log names
MODULE, FILE = "app.billing_invoicing", "tests/test_billing_invoicing.py"
REPLAY = "test_the_tax_rate_request_key_replays_without_a_second_write"
RACE = "test_a_write_that_lost_the_race_is_refused_and_the_loser_records_nothing"
LOST = "test_a_database_failure_of_another_kind_is_not_a_refusal_"
LOST_RATE, LOST_ISSUE, LOST_VOID = LOST + "on_a_rate", LOST + "on_an_issue", LOST + "on_a_void"
CHECK = 'if getattr(exc.orig, "sqlstate", None) != "23505":'
STATES = 'if getattr(exc.orig, "sqlstate", None) not in ("42501", "55000"):'
SPECS = [
    ("1", "add_tax_rate", '!= "23505"', '!= "23503"', REPLAY, ["api"], "a unique violation of the rate table is no longer caught on PostgreSQL"),
    ("2", "add_tax_rate", 'if "effective" in constraint:', 'if "request" in constraint:', REPLAY, ["api"], "the two refusals of a unique violation are swapped on PostgreSQL"),
    ("3", "add_tax_rate", 'if "effective_from" in str(exc.orig):', 'if "request_key" in str(exc.orig):', REPLAY, ["api"], "the two refusals of a unique violation are swapped on SQLite"),
    ("4", "add_tax_rate", CHECK, "if False:", LOST_RATE, [], "a failure of another kind becomes a refusal on the rate route"),
    ("5", "issue_invoice", 'not in ("42501", "55000")', 'not in ("42501",)', RACE, [], "the refusal of the database function (55000) is no longer a 409 on issuing"),
    ("6", "issue_invoice", '"Hóa đơn đã thay đổi khi ghi vào cơ sở dữ liệu"', '"Đã đổi"', RACE, [], "the 409 of a lost race carries another text on issuing"),
    ("7", "issue_invoice", STATES, "if False:", LOST_ISSUE, [], "a failure of another kind becomes a refusal on issuing"),
    ("8", "void_invoice", 'not in ("42501", "55000")', 'not in ("42501",)', RACE, [], "the refusal of the database function (55000) is no longer a 409 on voiding"),
    ("9", "void_invoice", '"Hóa đơn đã thay đổi khi ghi vào cơ sở dữ liệu"', '"Đã đổi"', RACE, [], "the 409 of a lost race carries another text on voiding"),
    ("10", "void_invoice", STATES, "if False:", LOST_VOID, [], "a failure of another kind becomes a refusal on voiding"),
]
CONTROLS = [("replay", REPLAY, ["api"]), ("race", RACE, []), ("lost-issue", LOST_ISSUE, [])]


def run(tag, test, arguments, target):
    spec = W / "tmp" / f"r118-mut-{LABEL}-{tag}.json"
    trace = W / "logs" / f"{LABEL}-mut-{tag}-trace.txt"
    if trace.exists():
        trace.unlink()
    spec.write_text(json.dumps({"test": FILE + "::" + test, "fixtures": {FILE.split("/", 1)[1][:-3]: ["clock", "lab"]}, "plugins": ["agency_fixtures", "conftest"],
                                "arguments": arguments, "target": dict(module=MODULE, **target)}), encoding="utf-8")
    log = W / "logs" / f"{LABEL}-mut-{tag}.log"
    env = dict(os.environ, AMC_PROBE_REPO=str(repo), AMC_PROBE_SPEC=str(spec), AMC_PROBE_TRACE=str(trace), PYTHONPATH=".", PYTEST_ADDOPTS="--tb=short")
    with log.open("w", encoding="utf-8", newline="\n") as held:
        held.write(f"tree {subprocess.run(['git', '-C', str(repo), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()} | probe_mutate.py {test} {json.dumps(target, ensure_ascii=False)} | started {__import__('time').strftime('%H:%M:%S')}\n")
        held.flush()
        code = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", "-c", "pyproject.toml", str(PROBE)],
                              cwd=str(repo), env=env, stdout=held, stderr=subprocess.STDOUT).returncode
        held.write(f"pytest exit={code}\n")
    text = trace.read_text(encoding="utf-8") if trace.exists() else ""
    content = log.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    # The trace file holds the outcome of the LAST variant that ran (probe_mutate.py), so every variant is read from the log:
    # red = the test itself failed, green = only the probe's own assertion failed.
    parts = re.split(r"\n_+ (test_probe(?:\[[^\]]+\])?) _+\n", "\n" + content)
    arms = {parts[number]: ("green" if "the test stayed green with the mutation applied" in parts[number + 1] else "red") for number in range(1, len(parts), 2)}
    verdict = "KILLED" if "red" in arms.values() else "SURVIVED" if arms else "SKIPPED" if code == 0 and not text else "BROKEN"
    variants = "; ".join(f"{name} {'red' if state == 'red' else 'stayed green'}" for name, state in arms.items())
    lines = [line[:200] for line in log.read_text(encoding="utf-8", errors="replace").split("\n") if line.startswith("E  ") or " passed" in line or " failed" in line or "error" in line.lower()]
    return verdict, code, (variants or " <- ".join(text.split("\n")[1:3])), lines[:3]


def tree():
    return [line for line in subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8").stdout.split("\n") if line.strip()]


before_tree = tree()
results = []
for number, name, old, new, test, arguments, meaning in SPECS:
    if ONLY and number not in ONLY:
        continue
    verdict, code, trace, lines = run(number, test, arguments, {"name": name, "old": old, "new": new})
    results.append(verdict == "KILLED")
    print(f"mutation {number} ({name}, {meaning}): {verdict} | pytest exit {code} | {trace[:200]}")
    for line in lines:
        print("   " + line)
controls = []
if "--control" in sys.argv:
    for tag, test, arguments in CONTROLS:
        verdict, code, trace, lines = run("control-" + tag, test, arguments, {"name": "add_tax_rate", "old": "created = True", "new": "created = True"})
        controls.append(verdict == "SURVIVED")
        print(f"control {tag} ({test}, no change at all): {verdict} | pytest exit {code} | {trace[:200]}")
        for line in lines:
            print("   " + line)
tree = tree()
print("tree before the mutations:", before_tree, "| after:", tree)
print(f"RESULT: {sum(results)} of {len(results)} mutations killed" + (f"; controls that stayed green: {sum(controls)} of {len(controls)}" if "--control" in sys.argv and not ONLY else ""))
sys.exit(0 if results and all(results) and (not controls or all(controls)) and tree == before_tree else 1)
