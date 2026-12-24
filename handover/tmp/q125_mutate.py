"""Run 125: the mutations of every refusal branch and every `except` branch of the six writing routes of part three of AD-59
(the payment, the refund, the decision, the record, the dunning run and the policy), of the helper that reads the refusal
out of a database error (conflict_of, shared by the six), and of the refusal branches of the SQLite arm (write_payment,
write_refund, write_decision, write_record, the policy arm, and the guard of write_run), each applied IN MEMORY by
$W/tmp/probe_mutate.py — nothing under app/ is written — and each run against one test of tests/test_billing_payments.py.
Every mutant must turn its test red; a null mutation (control) must leave the test green, which proves the probe can tell
the two apart. Each attempt has its own log and its own trace file.
Usage (cwd = the repo, with the lab environment loaded and AMC_TEST_PG=1; without the lab environment only the SQLite arm
runs, and the mutants of the branches of the PostgreSQL arm cannot be killed there):
    q125_mutate.py <repo> <W> [--only=N[,N...]] [--control] [--label=<label>] [--masked]
`--masked` runs on the tree BEFORE run 125 (the guard of write_run written three times): it removes the first copy only
and must report SURVIVED — the two other copies hide the removal — which is why run 125 removed the copies first.
Verdict of a mutant: KILLED when the trace file starts with «RED» (the test's own assertion failed), SURVIVED when it starts
with «stayed green», BROKEN otherwise (a red from a broken spec is not evidence: exit 2)."""
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
MASKED = "--masked" in sys.argv
ONLY = set((sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--only=")), "")).split(",")) if "--only" in sys.argv or any(arg.startswith("--only=") for arg in sys.argv) else None
PROBE = Path(__file__).resolve().parent / "probe_mutate.py"  # the shared probe lies next to this driver, whatever workspace the logs go to
LOGS = W / "tmp" / "r125-w0" / "logs"
LABEL = next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--label=")), "AD-59k-reh")  # each attempt its own log names
MODULE, FILE = "app.billing_payments", "tests/test_billing_payments.py"
TWO = "test_two_payments_reach_the_total_and_a_third_is_refused"
RACE = "test_a_payment_that_lost_the_race_for_its_request_key_is_refused_and_records_nothing"
KEYS = "test_the_same_request_key_writes_once_and_other_content_is_a_conflict"
REFUND = "test_a_refund_never_passes_what_was_recorded_as_success"
POLICY = "test_the_policy_of_the_tenant_decides_the_schedule"
LOST = "test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_payment"
LOST5 = "test_a_database_failure_of_another_kind_is_not_a_refusal_on_the_other_writes"
OVER = "test_a_payment_above_what_the_invoice_still_owes_is_refused_and_writes_nothing"
DRAFT = "test_a_draft_invoice_is_not_paid_until_it_is_issued"
COLLIDE = "test_two_arrivals_with_one_request_key_collide_in_the_write_of_a_payment_and_of_a_refund"
NOTE = "test_the_note_of_a_refund_decision_is_kept_with_the_refund"
LATE = "test_a_late_run_that_succeeds_pays_once_and_stops_the_rest"
AGAIN = '"Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa"'
OTHER = '"Khoá yêu cầu đã được dùng cho nội dung khác"'
LOST_OLD = "            if detail is None:\n                raise\n"
LOST_NEW = "            if detail is None:\n                raise HTTPException(409, " + OTHER + ") from None\n"
RAISE_OLD = "raise HTTPException(409, detail) from None"
KEY_OLD = 'raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác")'
GUARD = ('        if attempt.state != "scheduled":\n'
         '            # An attempt this run stopped already (its invoice was paid by an earlier attempt) is not run again.\n'
         '            continue\n')
HELD_OLD = ('            if body.expected_version != held.version:\n'
            '                raise HTTPException(409, REFUSALS["policy_version"])')
SPECS = [
    ("1", "conflict_of", 'if sqlstate == "55000":', 'if sqlstate == "56000":', TWO, ["api"],
     "the refusal of the database function (55000) is no longer a 409"),
    ("2", "conflict_of", 'if "request" in constraint:', 'if "xrequest" in constraint:', RACE, [],
     "the two refusals of a unique violation are swapped"),
    ("3", "conflict_of", "return " + AGAIN, "return " + OTHER, RACE, [],
     "the refusal of a key that arrived twice at once carries another text"),
    ("4", "conflict_of", "return " + OTHER, "return " + AGAIN, KEYS, ["api"],
     "the conflict of a key used for other content carries another text (PostgreSQL arm)"),
    ("5", "conflict_of", "if marker.startswith(name):", 'if marker.startswith(name) and name != "payment_paid":', TWO, ["api"],
     "the refusal payment_paid is no longer a 409"),
    ("6", "conflict_of", "if marker.startswith(name):", 'if marker.startswith(name) and name != "refund_amount":', REFUND, ["api"],
     "the refusal refund_amount is no longer a 409"),
    ("7", "conflict_of", "if marker.startswith(name):", 'if marker.startswith(name) and name != "policy_version":', POLICY, ["api"],
     "the refusal policy_version is no longer a 409"),
    ("8", "add_payment", LOST_OLD, LOST_NEW, LOST, [], "a failure of another kind becomes a refusal on the payment route"),
    ("9", "add_refund", LOST_OLD, LOST_NEW, LOST5, [], "a failure of another kind becomes a refusal on the refund route"),
    ("10", "decide_refund", LOST_OLD, LOST_NEW, LOST5, [], "a failure of another kind becomes a refusal on the decision route"),
    ("11", "record_refund", LOST_OLD, LOST_NEW, LOST5, [], "a failure of another kind becomes a refusal on the record route"),
    ("12", "run_schedule", LOST_OLD, LOST_NEW, LOST5, [], "a failure of another kind becomes a refusal on the dunning run"),
    ("13", "set_policy", LOST_OLD, LOST_NEW, LOST5, [], "a failure of another kind becomes a refusal on the policy route"),
    ("14", "add_payment", RAISE_OLD, "raise", TWO, ["api"], "a refusal of the database function becomes a 500 on the payment route"),
    ("15", "add_refund", RAISE_OLD, "raise", REFUND, ["api"], "a refusal of the database function becomes a 500 on the refund route"),
    ("16", "decide_refund", RAISE_OLD, "raise", REFUND, ["api"], "a refusal of the database function becomes a 500 on the decision route"),
    ("17", "record_refund", RAISE_OLD, "raise", REFUND, ["api"], "a refusal of the database function becomes a 500 on the record route"),
    ("18", "set_policy", RAISE_OLD, "raise", POLICY, ["api"], "a refusal of the database function becomes a 500 on the policy route"),
    ("19", "add_payment", KEY_OLD, "raise HTTPException(409, " + AGAIN + ")", KEYS, ["api"],
     "the conflict of a used key carries another text on SQLite (payment)"),
    ("20", "add_refund", KEY_OLD, "raise HTTPException(409, " + AGAIN + ")", KEYS, ["api"],
     "the conflict of a used key carries another text on SQLite (refund)"),
    ("21", "write_payment", 'REFUSALS["payment_paid"]', 'REFUSALS["payment_amount"]', TWO, ["api"],
     "the refusal of a paid invoice carries the text of another refusal"),
    ("22", "write_payment", 'REFUSALS["payment_amount"]', 'REFUSALS["payment_paid"]', OVER, ["api"],
     "the refusal above what the invoice owes carries the text of another refusal"),
    ("23", "write_payment", 'REFUSALS["payment_invoice_open"]', 'REFUSALS["payment_paid"]', DRAFT, ["api"],
     "the refusal of an invoice that is not open carries the text of another refusal"),
    ("24", "write_payment", "raise HTTPException(409, " + AGAIN + ") from None", "raise HTTPException(409, " + OTHER + ") from None",
     COLLIDE, [], "the replay refusal of a payment that collided carries another text"),
    ("25", "write_refund", 'REFUSALS["refund_payment"]', 'REFUSALS["refund_amount"]', REFUND, ["api"],
     "the refusal of a refund on a failed payment carries the text of another refusal"),
    ("26", "write_refund", 'REFUSALS["refund_amount"]', 'REFUSALS["refund_payment"]', REFUND, ["api"],
     "the refusal above what was recorded as success carries the text of another refusal"),
    ("27", "write_refund", "raise HTTPException(409, " + AGAIN + ") from None", "raise HTTPException(409, " + OTHER + ") from None",
     COLLIDE, [], "the replay refusal of a refund that collided carries another text"),
    ("28", "write_decision", 'REFUSALS["refund_version"]', 'REFUSALS["refund_state"]', REFUND, ["api"],
     "the refusal of a stale version carries the text of another refusal at the decision"),
    ("29", "write_decision", 'REFUSALS["refund_state"]', 'REFUSALS["refund_version"]', NOTE, ["api"],
     "the refusal of a request no longer waiting carries the text of another refusal at the decision"),
    ("30", "write_decision", 'REFUSALS["refund_amount"]', 'REFUSALS["refund_state"]', REFUND, ["api"],
     "the refusal of an approval above what was recorded carries the text of another refusal"),
    ("31", "write_record", 'REFUSALS["refund_version"]', 'REFUSALS["refund_state"]', REFUND, ["api"],
     "the refusal of a stale version carries the text of another refusal at the record"),
    ("32", "write_record", 'REFUSALS["refund_state"]', 'REFUSALS["refund_version"]', REFUND, ["api"],
     "the refusal of a request not approved carries the text of another refusal at the record"),
    ("33", "set_policy", "if not (1 <= day_1 < day_2 < day_3 <= 60):", "if False:", POLICY, ["api"],
     "a triple of days that does not grow is accepted"),
    ("34", "set_policy", HELD_OLD, HELD_OLD.replace('REFUSALS["policy_version"]', 'REFUSALS["refund_state"]'), POLICY, ["api"],
     "the refusal of a stale policy version carries the text of another refusal"),
    ("35", "set_policy", "if body.expected_version != 0:", "if body.expected_version != -1:", POLICY, ["api"],
     "a first policy is accepted with a version other than 0"),
    ("36", "write_run", GUARD, "", LATE, ["api"],
     "an attempt stopped already is run and counted again"),
]
MASKED_SPEC = ("masked-36", "write_run", "    for attempt in due:\n" + GUARD, "    for attempt in due:\n", LATE, ["api"],
               "the FIRST copy of the guard is removed on the tree of c054c7b (two copies remain)")
CONTROLS = [("payment", TWO, ["api"], "add_payment", "created = False"), ("collide", COLLIDE, [], "write_payment", "return True"),
            ("late", LATE, ["api"], "write_run", "ran = 0")]


def sources(specs):
    """Every function that holds a mutated branch, printed the way the probe mutates it, with each spec's `old` checked to
    occur exactly once: a spec against a source it does not name once is a broken spec, not evidence."""
    import importlib
    import inspect

    sys.path.insert(0, str(repo))
    module = importlib.import_module(MODULE)
    held = {}
    for name in dict.fromkeys(spec[1] for spec in specs):
        source = textwrap.dedent(inspect.getsource(getattr(module, name)))
        held[name] = source
        print(f"----- {MODULE}.{name} -----")
        print(source)
    broken = [(number, name, old, source.count(old)) for number, name, old, _new, _test, _args, _meaning in specs
              for source in [held[name]] if source.count(old) != 1]
    for number, name, old, count in broken:
        print(f"BROKEN spec {number}: {old!r} occurs {count} times in {MODULE}.{name}")
    if broken:
        sys.exit(2)


def run(tag, test, arguments, target):
    LOGS.mkdir(parents=True, exist_ok=True)
    (W / "tmp" / "r125-w0").mkdir(parents=True, exist_ok=True)
    spec = W / "tmp" / "r125-w0" / f"q125-mut-{LABEL}-{tag}.json"
    trace = LOGS / f"{LABEL}-mut-{tag}-trace.txt"
    if trace.exists():
        trace.unlink()
    spec.write_text(json.dumps({"test": FILE + "::" + test, "fixtures": {FILE.split("/", 1)[1][:-3]: ["clock", "lab"]}, "plugins": ["agency_fixtures", "conftest"],
                                "arguments": arguments, "target": dict(module=MODULE, **target)}, ensure_ascii=False), encoding="utf-8")
    log = LOGS / f"{LABEL}-mut-{tag}.log"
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


specs = [MASKED_SPEC] if MASKED else SPECS
if "--check" in sys.argv:  # every anchor of every spec must occur exactly once; nothing is run
    sources(SPECS)
    print(f"CHECK: the `old` of each of the {len(SPECS)} specs occurs exactly once; nothing was run")
    sys.exit(0)
if ONLY:
    specs = [spec for spec in specs if spec[0] in ONLY]
sources(specs)
before_tree = tree()
results = []
for number, name, old, new, test, arguments, meaning in specs:
    verdict, code, trace, lines = run(number, test, arguments, {"name": name, "old": old, "new": new})
    results.append(verdict == "KILLED")
    print(f"mutation {number} ({name}, {meaning}): {verdict} | pytest exit {code} | {trace[:200]}")
    for line in lines:
        print("   " + line)
controls = []
if "--control" in sys.argv and not MASKED and not ONLY:
    for tag, test, arguments, name, text in CONTROLS:
        verdict, code, trace, lines = run("control-" + tag, test, arguments, {"name": name, "old": text, "new": text})
        controls.append(verdict == "SURVIVED")
        print(f"control {tag} ({test}, no change at all): {verdict} | pytest exit {code} | {trace[:200]}")
        for line in lines:
            print("   " + line)
tree = tree()
print("tree before the mutations:", before_tree, "| after:", tree)
if MASKED:
    print(f"RESULT (masked demonstration on the tree before run 125): {len(results)} removal of the first copy; "
          f"{'SURVIVED — the two other copies hide it' if results == [False] else 'NOT SURVIVED'}")
    sys.exit(0 if results == [False] and tree == before_tree else 1)
print(f"RESULT: {sum(results)} of {len(results)} mutations killed" + (f"; controls that stayed green: {sum(controls)} of {len(controls)}" if "--control" in sys.argv and not ONLY else ""))
sys.exit(0 if results and all(results) and (not controls or all(controls)) and tree == before_tree else 1)
