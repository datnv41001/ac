"""Run 119: build the temporary workspace `$W/tmp/r119-w` for the records rehearsal (a fresh copy every time; nothing outside it
and the given clone is touched). It copies the tools the closing script imports and every r119 tool (byte-identical, hashes
printed), the public logs it reads (the release log of run 118 and the run tally), and writes FICTITIOUS logs for this run (a
masked lock copy with a start after the release of run 118, a run-begin with a fictitious token, the model measures, the
automation log, the targeted log of the lab branch (its numbers are rewritten by r119_rehearse.sh from the real SQLite run on
the clone), and the default-suite log — complete with the NEW floor 1269/775/494/43 in the finished mode, only started in the
`--suite-running` mode), a fictitious `lab/RUN.lock` whose 32-hex string is not a token of any run, and `backup/HEAD.txt`. The
REAL steps of the rehearsal (the fingerprint checks and the append, the sheet amendment and commit, the targeted tests on
SQLite, ruff, the item commit, the dry run, the write, the guard, the messages, the records commit) produce their own logs; the
fictitious ones stand only where the lab or the default suite would run. The usage file of the reader agent is the real one
(status completed); the code and records agents have none, so the closing script names them in words.
Usage: r119_rehearse_setup.py <W> <clone> [--suite-running]"""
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
WS = W / "tmp" / "r119-w"
PREV = "046bb7a"
COLL, PASS, SKIP, SUB = 1269, 775, 494, 43  # the NEW floor of run 119 in the finished mode (a placeholder: the real run reads the real log)
assert COLL == PASS + SKIP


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
TOOLS = ["run_close.py", "run_docs_lib.py"] + sorted(p.name for p in SRC.iterdir() if p.name.startswith("r119") and p.suffix in (".py", ".sh"))
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
# the inputs the tools of this run read from <W>/tmp: the design brief (the sheet amendment), the item files and the test list
for name in ("r119-design.md", "r119-item-files.txt", "r119-item-tests.txt"):
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"input copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")

# 3. the public logs the script reads (under this run's label where the run writes its own)
shutil.copyfile(LOGS / "AD-59d-release.log", WS / "logs" / "AD-59d-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
rel = (WS / "logs" / "AD-59d-release.log").read_text(encoding="utf-8")
found = __import__("re").search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)

# 4. the fictitious logs of this run (the lock starts after run 118 released at RELEASE and within the six-hour window)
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
TOKEN = hashlib.sha256(b"r119 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / "AD-59e-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59e-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / "AD-59e-model-before.txt").write_text(
    "model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59e-model-after.txt").write_text(
    "model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59e-automation.log").write_text(
    "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\n"
    "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\nIDENTICAL\n(rehearsal placeholder log: the real run writes its own output)\n",
    encoding="utf-8", newline="\n")
# the migrate log of the lab (real mode only; the placeholder stands so the closing script's ordering assert keeps its teeth)
(WS / "logs" / "AD-59e-lab-migrate.log").write_text(
    "> migrations/apply.py\n(rehearsal placeholder log: the real migrate prints one line per release and installs 003_balance.sql on the lab)\n"
    "Migrations and releases are current.\n", encoding="utf-8", newline="\n")

# 5. the placeholder lab log (the numbers are rewritten by r119_rehearse.sh from the real SQLite run on the clone; the tree
#    line is rewritten after the sheet commit exists)
(WS / "logs" / "AD-59e-lab-1.log").write_text(
    f"tree 0000000+part2 uncommitted=12 | AD-59 part two, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:40 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected 50 items\n"
    f"..................................................................\n"
    f"50 passed in 40.00s\n"
    f"pytest exit=0\n"
    f"(rehearsal placeholder log: the real run writes its own output on the lab)\n", encoding="utf-8", newline="\n")

# 6. the default-suite log (complete with the NEW floor in the finished mode, only started in the running mode)
DEFLOG = WS / "logs" / "AD-59e-default-1.log"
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
for name, minutes in (("AD-59e-lab-migrate.log", 25), ("AD-59e-lab-1.log", 31), ("AD-59e-default-1.log", 39)):
    stamp = base + sec(LOCK_AT) + minutes * 60
    os.utime(WS / "logs" / name, (stamp, stamp))
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")
# 7. the agent usage files (the reader's REAL file, status completed; the code and records agents have none on purpose)
if (SRC / "r119-agent-meta.json").exists():
    shutil.copyfile(SRC / "r119-agent-meta.json", WS / "tmp" / "r119-agent-meta.json")
    out.append("agent usage: r119-agent-meta.json (the real file of the reader agent, status completed)")
else:
    shutil.copyfile(SRC / "r116-agent-meta.json", WS / "tmp" / "r119-agent-meta.json")
    out.append("agent usage: r119-agent-meta.json (placeholder, copy of r116-agent-meta.json; the real file was not there)")
for name in ("r119-code-agent-meta.json", "r119-records-agent-meta.json"):  # the REAL files when they exist (a failed one included)
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        out.append(f"agent usage: {name} (the real file)")
    else:
        out.append(f"agent usage: {name} absent (the closing script names the agent in words)")
# the pre-lock rehearsal of the main session on the code clone (the lab ran 003 there) and the reads of the lab's billing version
REHSRC = SRC / "r119-w0" / "logs"
if REHSRC.exists():
    (WS / "tmp" / "r119-w0" / "logs").mkdir(parents=True, exist_ok=True)
    for path in sorted(REHSRC.glob("AD-59e-rehearsal-*")):
        shutil.copyfile(path, WS / "tmp" / "r119-w0" / "logs" / path.name)
    out.append(f"pre-lock rehearsal logs copied: {len(list(REHSRC.glob('AD-59e-rehearsal-*')))}")
if (LOGS / "AD-59e-labver-before-lock.out").exists():
    for name in ("AD-59e-labver-before-lock.out", "AD-59e-labver-after-migrate.out"):  # the read before the lock stands for both reads of the lock phase
        shutil.copyfile(LOGS / "AD-59e-labver-before-lock.out", WS / "logs" / name)
    out.append("lab version reads: copies of the real read before the lock stand for both reads of the lock phase")
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 118 at {RELEASE}: gap {gap} minutes)")
out.append("default-suite log: " + ("complete, 1269/775/494/43, mtime lock + 39 minutes (finished mode)" if not RUNNING else "started only (--suite-running mode)"))
out.append("placeholder lab/model/automation logs written; sqlite-1.log, ruff.log, fp checks, sheet-write, write, guard, docshape, dupecheck, dry logs come from the REAL rehearsal steps")
print("\n".join(out))
print(f"r119-w ready under {WS}")
