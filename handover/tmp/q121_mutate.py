"""Run 121: the mutations of every refusal branch and every `except` branch of the three functions of part two of AD-59 (the
proration preview, the credit route with its PostgreSQL arm and its SQLite arm, and the record of the SQLite arm), each
applied IN MEMORY by $W/tmp/probe_mutate.py — nothing under app/ is written — and each run against one test of
tests/test_billing_balance.py. Every mutant must turn its test red; a null mutation (control) must leave the test green,
which proves the probe can tell the two apart. Each attempt has its own log and its own trace file.
Usage (cwd = the repo, with the lab environment loaded and AMC_TEST_PG=1; without the lab environment only the SQLite arm
runs, and the mutants of the branches of the PostgreSQL arm cannot be killed there):
    q121_mutate.py <repo> <W> [--only=N[,N...]] [--control]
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
ONLY = set((sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--only=")), "")).split(",")) if "--only" in sys.argv or any(arg.startswith("--only=") for arg in sys.argv) else None
PROBE = Path(__file__).resolve().parent / "probe_mutate.py"  # the shared probe lies next to this driver, whatever workspace the logs go to
LOGS = W / "tmp" / "r121-w0" / "logs"
LABEL = next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--label=")), "AD-59g")  # each attempt its own log names
MODULE, FILE = "app.billing_balance", "tests/test_billing_balance.py"
PREVIEW = "test_the_preview_of_a_plan_change_calculates_and_writes_nothing"
ORDER = "test_a_credit_pays_the_open_invoices_in_order_and_within_the_balance"
EXPIRE = "test_an_expire_writes_off_part_of_a_grant_and_the_request_key_replays_once"
SHAPE = "test_a_credit_row_carries_the_shape_of_its_kind_and_a_grant_expires_after_now"
TWICE = "test_two_arrivals_with_one_request_key_collide_in_the_record"
RACE = "test_a_credit_that_lost_the_race_for_its_request_key_is_refused_and_records_nothing"
LOST = "test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_credit"
OTHER_CONFLICT = 'raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung đã khác")'
SPECS = [
    ("1", "preview_change", '"Resource not found"', '"Nowhere in sight"', PREVIEW, ["api"], "an unknown plan no longer answers not found"),
    ("2", "preview_change", '"A cancelled subscription does not change its plan"', '"A stopped subscription does not change its plan"',
     PREVIEW, ["api"], "the refusal of a cancelled subscription carries another text"),
    ("3", "preview_change", '"The subscription changed since it was read"', '"The subscription moved since it was read"',
     PREVIEW, ["api"], "the refusal of a stale version carries another text"),
    ("4", "preview_change", '"The subscription is on this plan or already waits for it"', '"The subscription holds this plan or waits for it"',
     PREVIEW, ["api"], "the refusal of the plan in force or waited for carries another text"),
    ("5", "add_credit", '"Một dòng tín dụng mang đúng hình dạng của loại của nó"', '"Một dòng tín dụng không khớp loại của nó"',
     SHAPE, ["api"], "the refusal of a row without the shape of its kind carries another text"),
    ("6", "add_credit", '"Một lần cấp hết hạn sau thời điểm hiện tại"', '"Một lần cấp hết hạn sau thời điểm đã chỉ"',
     SHAPE, ["api"], "the refusal of an expiry before the clock carries another text"),
    ("7", "add_credit", '"Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa"', '"Khoá yêu cầu đã được dùng cho nội dung khác"',
     RACE, [], "the loser of the race for the request key carries another text (PostgreSQL arm)"),
    ("8", "add_credit", 'raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác") from None', OTHER_CONFLICT + " from None",
     EXPIRE, ["api"], "the conflict of a used key carries another text (PostgreSQL arm)"),
    ("9", "add_credit", 'if sqlstate == "55000":', 'if sqlstate == "56000":', ORDER, ["api"],
     "the refusal of the database function (55000) is no longer a 409 (PostgreSQL arm)"),
    ("10", "add_credit", "\n            raise\n    else:", "\n            " + OTHER_CONFLICT + " from None\n    else:", LOST, [],
     "a failure of another kind becomes a refusal on the credit route"),
    ("11", "add_credit", 'raise HTTPException(409, "Khoá yêu cầu đã được dùng cho nội dung khác")\n        else:', OTHER_CONFLICT + "\n        else:",
     EXPIRE, ["api"], "the conflict of a used key carries another text on SQLite"),
    ("12", "record", 'REFUSALS["credit_invoice_open"]', 'REFUSALS["credit_order"]', ORDER, ["api"],
     "the refusal of a credit on an invoice that is not open carries the text of another refusal"),
    ("13", "record", 'REFUSALS["credit_order"]', 'REFUSALS["credit_invoice"]', ORDER, ["api"],
     "the refusal of the number order carries the text of another refusal"),
    ("14", "record", 'REFUSALS["credit_invoice"]', 'REFUSALS["credit_balance"]', ORDER, ["api"],
     "the refusal above the amount of the invoice carries the text of another refusal"),
    ("15", "record", 'REFUSALS["credit_expire"]', 'REFUSALS["credit_balance"]', EXPIRE, ["api"],
     "the refusal above the remainder of the grant carries the text of another refusal"),
    ("16", "record", 'REFUSALS["credit_balance"]', 'REFUSALS["credit_invoice"]', ORDER, ["api"],
     "the refusal above the balance carries the text of another refusal"),
    ("17", "record", 'raise HTTPException(409, "Khoá yêu cầu đã được dùng, hãy gửi yêu cầu lần nữa") from None', OTHER_CONFLICT + " from None",
     TWICE, [], "the refusal of a key that arrived twice at once carries another text"),
]
CONTROLS = [("preview", PREVIEW, ["api"]), ("expire", EXPIRE, ["api"]), ("twice", TWICE, [])]


def sources():
    """Every function of part two that holds a mutated branch, printed the way the probe mutates it, with each spec's `old`
    checked to occur exactly once: a spec against a source it does not name once is a broken spec, not evidence."""
    import importlib
    import inspect

    sys.path.insert(0, str(repo))
    module = importlib.import_module(MODULE)
    held = {}
    for name in dict.fromkeys(spec[1] for spec in SPECS):
        source = textwrap.dedent(inspect.getsource(getattr(module, name)))
        held[name] = source
        print(f"----- {MODULE}.{name} -----")
        print(source)
    broken = [(number, name, old, source.count(old)) for number, name, old, _new, _test, _args, _meaning in SPECS
              for source in [held[name]] if source.count(old) != 1]
    if broken:
        for number, name, old, count in broken:
            print(f"spec {number}: {old!r} occurs {count} times in {MODULE}.{name}")
        sys.exit(2)


def run(tag, test, arguments, target):
    LOGS.mkdir(parents=True, exist_ok=True)
    spec = W / "tmp" / "r121-w0" / f"q121-mut-{LABEL}-{tag}.json"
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


sources()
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
        verdict, code, trace, lines = run("control-" + tag, test, arguments, {"name": "preview_change", "old": '"written": False', "new": '"written": False'})
        controls.append(verdict == "SURVIVED")
        print(f"control {tag} ({test}, no change at all): {verdict} | pytest exit {code} | {trace[:200]}")
        for line in lines:
            print("   " + line)
tree = tree()
print("tree before the mutations:", before_tree, "| after:", tree)
print(f"RESULT: {sum(results)} of {len(results)} mutations killed" + (f"; controls that stayed green: {sum(controls)} of {len(controls)}" if "--control" in sys.argv and not ONLY else ""))
sys.exit(0 if results and all(results) and (not controls or all(controls)) and tree == before_tree else 1)
