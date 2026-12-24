"""Run 118: build the temporary workspace `$W/tmp/r118-w` for the records rehearsal (a fresh copy every time; nothing outside it
and the given clone is touched). It copies the tools the closing script imports and every r118 tool (byte-identical, hashes
printed), the public logs it reads (the release log of run 117, the run tally, the automation log and the model measures —
copied from run 117's files under this run's label), and writes FICTITIOUS logs for this run (a masked lock copy with a start
after the release of run 117, a run-begin with a fictitious token, the targeted log of the lab branch, the aggregate mutation
log with the ten mutants KILLED and the three controls SURVIVED — functions and meanings parsed from `r118_mutate.py` by ast,
per-mutant logs and traces in the shapes of `$W/tmp/r118-w0/logs/`, and the default-suite log — complete with the NEW floor
1257/769/488/43 in the finished mode, only started in the `--suite-running` mode), a fictitious `lab/RUN.lock` whose 32-hex
string is not a token of any run, and `backup/HEAD.txt`. The REAL steps of the rehearsal (the targeted tests on SQLite, the
fingerprint checks, ruff, the item commit, the dry run, the write, the guard, the messages, the records commit, the mutation
driver smoke run `--only=3 --control`) produce their own logs; the fictitious ones stand only where the lab or the default
suite would run. Usage: r118_rehearse_setup.py <W> <clone> [--suite-running]"""
import ast
import hashlib
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
RUNNING = "--suite-running" in sys.argv
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r118-w"
PREV = "3e48298"
CODE_CLONE = W / "tmp" / "r118-clone"
COLL, PASS, SKIP, SUB = 1257, 769, 488, 43  # the NEW floor of run 118 (read from the real log in the real run)


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


out = []
# 1. a fresh workspace
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 2. the tools, byte-identical
TOOLS = ["run_close.py", "run_docs_lib.py"] + sorted(p.name for p in SRC.iterdir() if p.name.startswith("r118") and p.suffix in (".py", ".sh"))
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
shutil.copyfile(SRC / "probe_mutate.py", WS / "tmp" / "probe_mutate.py")  # the mutation driver finds its probe next to itself

# 3. the public logs the script reads (under this run's label)
shutil.copyfile(LOGS / "AD-59c-release.log", WS / "logs" / "AD-59c-release.log")
shutil.copyfile(LOGS / "AD-59c-sqlite-1.log", WS / "logs" / "AD-59c-sqlite-1.log")  # the targeted log of run 117: the base of the skip delta
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
for old, new in (("AD-59c-automation.log", "AD-59d-automation.log"), ("AD-59c-model-before.txt", "AD-59d-model-before.txt"), ("AD-59c-model-after.txt", "AD-59d-model-after.txt")):
    shutil.copyfile(LOGS / old, WS / "logs" / new)
rel = (WS / "logs" / "AD-59c-release.log").read_text(encoding="utf-8")
found = __import__("re").search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)

# 4. the fictitious logs of this run (the lock starts after run 117 released at RELEASE and within the six-hour window)
TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now()
def sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s
LOCK_S = max(sec(RELEASE) + 3 * 60, min(sec(NOW.strftime("%H:%M:%S")) - 120, sec(RELEASE) + 55 * 60))
if LOCK_S >= 24 * 3600:  # the lock may fall after midnight: keep the same day for the rehearsal labels
    LOCK_S = sec(RELEASE) + 8 * 60
LOCK_AT = f"{LOCK_S // 3600:02d}:{LOCK_S % 3600 // 60:02d}:{LOCK_S % 60:02d}"
gap = (LOCK_S - sec(RELEASE)) // 60
assert 0 < gap <= 600, gap
TOKEN = hashlib.sha256(b"r118 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / "AD-59d-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59d-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)

# 5. the placeholder lab log (the real lab arm runs only under the real lock)
(WS / "logs" / "AD-59d-lab-1.log").write_text(
    f"tree {PREV}+tests uncommitted=1 | AD-59 part one, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:40 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected 31 items\n"
    f"tests/test_billing_invoicing.py ...................................\n"
    f"27 passed in 34.12s\n"
    f"pytest exit=0\n"
    f"(rehearsal placeholder log: the real run writes its own output on the lab)\n", encoding="utf-8", newline="\n")

# 6. the placeholder aggregate mutation log: functions and meanings parsed from r118_mutate.py (never retyped). Only the
#    module-level CONSTANT assignments are evaluated, in order, into a namespace; every assignment that needs an import,
#    sys.argv or a function call fails and is skipped — no code of the driver runs.
tree_src = (SRC / "r118_mutate.py").read_text(encoding="utf-8")
module = ast.parse(tree_src)
ns: dict = {}
SPECS = CONTROLS = None
for node in module.body:
    if not isinstance(node, ast.Assign):
        continue
    try:
        value = eval(compile(ast.Expression(node.value), "<r118_mutate constants>", "eval"), ns)  # noqa: S307
    except Exception:
        continue
    names = []
    pairs = []
    for t in node.targets:
        if isinstance(t, ast.Name):
            names.append(t.id)
            pairs.append((t.id, value))
        elif isinstance(t, ast.Tuple) and len(t.elts) == len(value):
            for e, v in zip(t.elts, value):
                if isinstance(e, ast.Name):
                    names.append(e.id)
                    pairs.append((e.id, v))
    for name, bound in pairs:
        ns[name] = bound
    if "SPECS" in names:
        SPECS = value
    if "CONTROLS" in names:
        CONTROLS = value
assert SPECS and len(SPECS) == 10 and CONTROLS and len(CONTROLS) == 3, (SPECS and len(SPECS), CONTROLS and len(CONTROLS))
lines = [f"tree {PREV}+tests uncommitted=1 | mutations of the except branches of app/billing_invoicing.py in memory (probe_mutate.py), started {LOCK_AT[:5]}:50 on {TODAY}",
         "(rehearsal placeholder log: the real run measures the ten mutants on the lab; verdict lines follow the shapes of $W/tmp/r118_mutate.py)"]
for number, fname, _old, _new, test, arguments, meaning in SPECS:
    arms = {"1": "test_probe[sqlite] stayed green; test_probe[postgres] red", "2": "test_probe[sqlite] stayed green; test_probe[postgres] red", "3": "test_probe[sqlite] red; test_probe[postgres] stayed green"}.get(number, "test_probe red")
    lines.append(f"mutation {number} ({fname}, {meaning}): KILLED | pytest exit 1 | {arms}")  # the shape of the driver since r118_patch_driver4.py; the real run reads the real log
for tag, test, arguments in CONTROLS:
    lines.append(f"control {tag} ({test}, no change at all): SURVIVED | pytest exit 1")
lines.append(f"tree before the mutations: [' M tests/test_billing_invoicing.py'] | after: [' M tests/test_billing_invoicing.py']")
lines.append(f"RESULT: 10 of 10 mutations killed; controls that stayed green: 3 of 3")
lines.append(f"mutate exit=0")
(WS / "logs" / "AD-59d-mutate.log").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

# 7. the placeholder per-mutant logs and traces (shapes from $W/tmp/r118-w0/logs/; the driver's smoke run --only=3 --control
#    overwrites three of them with its real outputs on the clone)
for number, fname, _old, _new, test, arguments, meaning in SPECS:
    (WS / "logs" / f"AD-59d-mut-{number}.log").write_text(
        f"tree {PREV} | probe_mutate.py {test} {{\"name\": \"{fname}\"}} | started {LOCK_AT[:5]}:5{int(number) % 10}\n"
        f"Fs                                                                       [100%]\n"
        f"================================== FAILURES ===================================\n"
        f"FAILED ::test_probe - AssertionError: rehearsal placeholder for mutation {number} ({fname}: {meaning})\n"
        f"1 failed, 1 skipped, 1 warning in 2.55s\n"
        f"pytest exit=1\n", encoding="utf-8", newline="\n")
    (WS / "logs" / f"AD-59d-mut-{number}-trace.txt").write_text(
        f"RED: rehearsal placeholder trace of mutation {number} ({fname})\n"
        f"swapped: module app.billing_invoicing.{fname} (nothing under app/ is written)\n", encoding="utf-8", newline="\n")
for tag, test, arguments in CONTROLS:
    (WS / "logs" / f"AD-59d-mut-control-{tag}.log").write_text(
        f"tree {PREV} | probe_mutate.py {test} {{\"name\": \"add_tax_rate\", \"old\": \"created = True\", \"new\": \"created = True\"}} | started {LOCK_AT[:5]}:56\n"
        f"Fs                                                                       [100%]\n"
        f"1 failed, 1 skipped, 1 warning in 2.61s\n"
        f"pytest exit=1\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59d-mut-control-replay-trace.txt").write_text(
    "stayed green: rehearsal placeholder trace of the replay control (the null mutation changes nothing)\n", encoding="utf-8", newline="\n")

# 8. the default-suite log (complete with the NEW floor in the finished mode, only started in the running mode)
DEFLOG = WS / "logs" / "AD-59d-default-1.log"
if not RUNNING:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        f"...........................................................ss..ss..s.s  [ 92%]\n"
        f".sss.s.sss.s.............s..........................................   [100%]\n"
        f"{PASS} passed, {SKIP} skipped, {SUB} subtests passed in 452.10s (0:07:32)\n"
        f"pytest exit=0\n"
        f"(rehearsal placeholder log: the real suite writes its own output)\n", encoding="utf-8", newline="\n")
else:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        f"(rehearsal placeholder log, --suite-running mode: the real suite appends its own output and its final exit line)\n", encoding="utf-8", newline="\n")
base = NOW.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
for name, minutes in (("AD-59d-lab-1.log", 31), ("AD-59d-mutate.log", 36), ("AD-59d-default-1.log", 39)):
    stamp = base + sec(LOCK_AT) + minutes * 60
    os.utime(WS / "logs" / name, (stamp, stamp))
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")
# 9. the agent usage files (placeholders: run 116's real usage under this run's names, as r117's rehearsal did)
for old, new in (("r116-agent-meta.json", "r118-agent-meta.json"), ("r116-records-agent-meta.json", "r118-records-agent-meta.json")):
    shutil.copyfile(SRC / old, WS / "tmp" / new)
    out.append(f"agent placeholder {new} (copy of {old})")
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 117 at {RELEASE}: gap {gap} minutes)")
out.append("default-suite log: " + ("complete, 1257/769/488/43, mtime lock + 39 minutes (finished mode)" if not RUNNING else "started only (--suite-running mode)"))
(WS / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
shutil.copyfile(SRC.parent / "evidence" / "AD-59" / "agent-118-read.txt", WS / "evidence" / "AD-59" / "agent-118-read.txt")  # the reader's report for READNOTE
out.append("placeholder lab/mutate logs and per-mutant logs+traces written; sqlite-1.log, ruff.log, fp checks, write, guard, docshape, dry logs come from the REAL rehearsal steps")
out.append("backup/HEAD.txt: " + (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip())
print("\n".join(out))
print(f"r118-w ready under {WS}")
