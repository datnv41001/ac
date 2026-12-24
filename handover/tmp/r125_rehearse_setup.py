"""Run 125: build the temporary workspace `$W/tmp/r125-agent-w` for the records rehearsal (a fresh copy every time; nothing outside
it and the given clone is touched). It copies the tools the closing script imports and every r125 tool of the records agent
(byte-identical, hashes printed; the main session's r125m_* tools and r125_sheet.* / r125_default.sh / r125_mutate-related files are
copied as INPUTS, never run here), the public logs the closing reads (the release log of run 124, the run tally with its folded
marker), the application record of run 124's agents (agent-124-metadata.json, read by the closing for the corrected death time),
and the preparation logs of the main session (under $WS/tmp/r125-w0/logs/, the path the closing reads in the real workspace too),
and writes FICTITIOUS logs for this run (a masked lock copy with a start after the release of run 124, a run-begin with a
fictitious token, the model measures, the automation log — placeholder with `enabled: 1 | status: active` —, the placeholder lab
log whose numbers are rewritten by --lab-recheck from the real SQLite run on the clone; NO migrate placeholder: this run must not
migrate, and the default-suite log whose BODY is the main session's REAL suite rehearsal on the fixed clone
(AD-59k-reh-default-1.log, 798/521/43), only started in the `--suite-running` mode). The REAL steps of the rehearsal (the
fingerprint checks, the sheet amendment and commit, the targeted tests on SQLite, ruff, the item commit, the dry run, the write,
the guard, the messages, the records commit) produce their own logs. The item files come from the REAL code clone tmp/r125-clone.
Modes (after the two positional arguments):
  (default)                 build the workspace
  --lab-recheck <SHEET7>    rewrite the lab placeholder's tree line and its passed count from the real SQLite log
  --default-tree <CODE7>    rewrite the default placeholder's tree line with the item commit
  --restamp                 re-stamp the REAL logs of the rehearsal in the order of the lock phase
Usage: r125_rehearse_setup.py <W> <clone> [--suite-running | --lab-recheck H | --default-tree H | --restamp]"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
REST = sys.argv[3:]
RUNNING = "--suite-running" in REST
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r125-agent-w"
PREV = "3ac49c4"
LB = "AD-59k"


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


if "--restamp" in REST:
    L = WS / "logs"
    assert str(L.resolve()).replace("\\", "/").endswith("tmp/r125-agent-w/logs"), L  # the rehearsal workspace only, never the real logs
    A = (L / f"{LB}-fp-append.out").stat().st_mtime
    LAST = 700
    if A + LAST > time.time():
        A = time.time() - LAST - 5
    ORDER = ((f"{LB}-fp-check.out", -15), (f"{LB}-fp-append.out", 0), (f"{LB}-fp-check-2.out", 5), (f"{LB}-sqlite-1.log", 15),
             (f"{LB}-lab-1.log", 100), (f"{LB}-ruff.log", 160), (f"{LB}-fp-check-committed.out", 165), (f"{LB}-default-1.log", 640))
    moved = []
    for name, offset in ORDER:
        path = L / name
        if path.exists():
            os.utime(path, (A + offset, A + offset))
            moved.append(name)
    assert (L / f"{LB}-fp-append.out").stat().st_mtime < (L / f"{LB}-sqlite-1.log").stat().st_mtime
    assert not (L / f"{LB}-lab-migrate.log").exists()
    print(f"re-stamped {len(moved)} logs of the rehearsal workspace: append at {time.strftime('%H:%M:%S', time.localtime(A))}, "
          f"default suite last at {time.strftime('%H:%M:%S', time.localtime(A + LAST))}")
    sys.exit(0)

if "--lab-recheck" in REST:
    SHEET7 = REST[REST.index("--lab-recheck") + 1]
    lab = WS / "logs" / f"{LB}-lab-1.log"
    lines = lab.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith("tree 0000000+code uncommitted=3 |"), lines[0]
    lines[0] = f"tree {SHEET7}+code uncommitted=3 | AD-59 part three except tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started " + lines[0].split("started ", 1)[1]
    sql = (WS / "logs" / f"{LB}-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^(\d+) passed, (\d+) skipped", sql, re.M)
    assert m, sql[-200:]
    LABN = int(m.group(1)) + int(m.group(2))
    text = "\n".join(lines).replace("collected 90 items", f"collected {LABN} items").replace("90 passed in 40.00s", f"{LABN} passed in 40.00s")
    assert f"{LABN} passed in 40.00s" in text
    lab.write_text(text, encoding="utf-8", newline="")
    print(f"lab placeholder rewritten: tree {SHEET7}+code, {LABN} passed on the lab arm (SQLite {m.group(1)} passed {m.group(2)} skipped)")
    sys.exit(0)

if "--default-tree" in REST:
    CODE7 = REST[REST.index("--default-tree") + 1]
    defl = WS / "logs" / f"{LB}-default-1.log"
    lines = defl.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith("tree 000000000000 uncommitted=0 |"), lines[0]
    lines[0] = f"tree {CODE7} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started " + lines[0].split("started ", 1)[1]
    defl.write_text("\n".join(lines), encoding="utf-8", newline="")
    mut = WS / "logs" / f"{LB}-mut-lab-1.log"
    mlines = mut.read_text(encoding="utf-8").split("\n")
    assert mlines[0].startswith("tree 000000000000 uncommitted=0 |"), mlines[0]
    mlines[0] = f"tree {CODE7} uncommitted=0 | mutations of part three on the lab (probe_mutate.py, in memory), started " + mlines[0].split("started ", 1)[1]
    mut.write_text("\n".join(mlines), encoding="utf-8", newline="")
    print(f"default and mutation placeholders rewritten: tree {CODE7} uncommitted=0")
    sys.exit(0)

# ---------------- the build mode ----------------
out = []
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 1. the tools, byte-identical (the records agent's own r125_* files; run_close imports its sibling run_docs_lib)
TOOLS = ["run_close.py", "run_docs_lib.py"] + sorted(p.name for p in SRC.iterdir() if p.is_file() and re.match(r"^r125[a-z0-9_]*\.(py|sh)$", p.name) and not p.name.startswith("r125m"))
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")

# 2. the inputs the tools of this run read from <W>/tmp (the main session's sheet/default tools and the facts are INPUTS, never run)
for name in ("r125-item-files.txt", "r125-item-tests.txt", "r125-fp-reason.txt", "agent-125-read.txt", "r125-reader1-agent-meta.json"):
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"input copy {name}: sha256[:16] {sha(SRC / name)}")
for name in ("r125_sheet.py", "r125_sheet.sh", "r125_default.sh"):
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        out.append(f"input copy {name} (the main session's sheet/default tool; the rehearsal runs the sheet tool in REHEARSAL mode)")
(PAGE := WS / "tmp" / "r125-page").mkdir(parents=True, exist_ok=True)
shutil.copyfile(SRC / "r125-page" / "texts.json", PAGE / "texts.json")
out.append(f"input copy r125-page/texts.json: sha256[:16] {sha(SRC / 'r125-page' / 'texts.json')}")
# the code clone's own lock record (the clone recorded the fingerprint of the same item files in its rehearsal)
(CLP := WS / "tmp" / "r125-clone" / "migrations").mkdir(parents=True, exist_ok=True)
shutil.copyfile(SRC / "r125-clone" / "migrations" / "registry-runtime.lock.json", CLP / "registry-runtime.lock.json")
out.append(f"input copy r125-clone lock record: sha256[:16] {sha(CLP / 'registry-runtime.lock.json')}")

# 3. the preparation logs of the main session, at the relative path the closing reads (tmp/r125-w0/logs under the workspace)
PREPSRC = SRC / "r125-w0" / "logs"
(PWS := WS / "tmp" / "r125-w0" / "logs").mkdir(parents=True, exist_ok=True)
nprep = 0
if PREPSRC.exists():
    for path in sorted(PREPSRC.iterdir()):
        if path.is_file():
            shutil.copy2(path, PWS / path.name)
            nprep += 1
out.append(f"preparation logs copied into the workspace: {nprep} (REHEARSAL facts only)")

# 4. the public logs the closing reads, and the application record of run 124's agents (the corrected death time)
shutil.copyfile(LOGS / "AD-59j-release.log", WS / "logs" / "AD-59j-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
REALMETA = W / "evidence" / "AD-59" / "agent-124-metadata.json"
if REALMETA.exists():
    shutil.copyfile(REALMETA, WS / "evidence" / "AD-59" / "agent-124-metadata.json")
    out.append("agent-124-metadata.json copied (the corrected death time is read from it)")
rel = (WS / "logs" / "AD-59j-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)

# 5. the fictitious logs of this run: the lock a moment ago on TODAY, after the release of run 124
TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now()
LOCK_S = max(sec(RELEASE) + 3 * 60, sec(NOW.strftime("%H:%M:%S")) - 120)
if LOCK_S >= 24 * 3600:
    LOCK_S = sec(RELEASE) + 8 * 60
LOCK_AT = f"{LOCK_S // 3600:02d}:{LOCK_S % 3600 // 60:02d}:{LOCK_S % 60:02d}"
gap = (LOCK_S - sec(RELEASE)) // 60
assert 0 < gap <= 600, gap
TOKEN = hashlib.sha256(b"r125 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / f"{LB}-model-before.txt").write_text("model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text("model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
if (LOGS / f"{LB}-automation.log").exists():
    (WS / "logs" / f"{LB}-automation.log").write_bytes((LOGS / f"{LB}-automation.log").read_bytes())
    out.append("automation log: the REAL log of this run")
else:
    (WS / "logs" / f"{LB}-automation.log").write_text(
        "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\n"
        "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\nIDENTICAL\n(rehearsal placeholder log: the real run writes its own output)\n",
        encoding="utf-8", newline="\n")
    out.append("automation log: placeholder with `enabled: 1 | status: active`")

# 6. the placeholder lab log (numbers rewritten by --lab-recheck from the real SQLite run on the clone; NO migrate log in this run)
(WS / "logs" / f"{LB}-lab-1.log").write_text(
    f"tree 0000000+code uncommitted=3 | AD-59 part three except tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:40 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected 90 items\n..................................................................\n90 passed in 40.00s\npytest exit=0\n"
    f"(rehearsal placeholder log: numbers rewritten by --lab-recheck from the real SQLite run on the clone)\n", encoding="utf-8", newline="\n")
DEFLOG = WS / "logs" / f"{LB}-default-1.log"
REALDEF = SRC / "r125-w0" / "logs" / "AD-59k-reh-default-1.log"
if not RUNNING and REALDEF.exists() and "pytest exit=0" in REALDEF.read_text(encoding="utf-8", errors="replace"):
    body = REALDEF.read_text(encoding="utf-8", errors="replace")
    DEFLOG.write_text("tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started 00:00:00 on 2000-01-01\n" + body
                      + "\n(rehearsal placeholder: tree line rewritten by the rehearse script; body copied from the main session's REAL suite rehearsal on the CLONE, not a run log)\n",
                      encoding="utf-8", newline="\n")
    out.append("default-suite log: body from the main session's REAL rehearsal on the fixed clone tree (798/521/43)")
elif not RUNNING:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\ncollecting ... collected 1319 items\n"
        f"...................................................................ss..s.s.   [100%]\n"
        f"798 passed, 521 skipped, 43 subtests passed in 664.00s (0:11:04)\npytest exit=0\n"
        f"(rehearsal placeholder log with the numbers the main session's rehearsal reported)\n", encoding="utf-8", newline="\n")
    out.append("default-suite log: PLACEHOLDER (the real rehearsal log was not there)")
else:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\ncollecting ... collected 1319 items\n"
        f"(rehearsal placeholder log, --suite-running mode: the real suite appends its own output and its final exit line)\n", encoding="utf-8", newline="\n")
    out.append("default-suite log: started only (--suite-running mode)")
base = NOW.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
# 7. the placeholder mutation log: body from the main session's REAL second full rehearsal on the fixed clone (36 of 36, 3 of 3),
#    its tree line replaced by the clean-tree line the real lock-phase run will show (the item commit is made before the driver runs)
REALMUT = SRC / "r125-w0" / "logs" / "AD-59k-mut-reh2.log"
MUTLOG = WS / "logs" / f"{LB}-mut-lab-1.log"
if REALMUT.exists() and "RESULT: 36 of 36 mutations killed" in REALMUT.read_text(encoding="utf-8", errors="replace"):
    mtext = REALMUT.read_text(encoding="utf-8", errors="replace")
    mlines = mtext.split("\n")
    mbody = "\n".join(mlines[1:])  # the header line of the rehearsal (clone tree) is dropped
    mbody = re.sub(r"^tree before the mutations: \[.*", "tree before the mutations: [] | after: []", mbody, count=1, flags=re.M)
    assert "tree before the mutations: [] | after: []" in mbody and re.search(r"^exit=0$", mbody, re.M)
    MUTLOG.write_text(f"tree 000000000000 uncommitted=0 | mutations of part three on the lab (probe_mutate.py, in memory), started 00:00:00 on 2000-01-01\n" + mbody
                      + "\n(rehearsal placeholder: tree line of the body replaced by the clean-tree line; body copied from the main session's REAL second full rehearsal on the FIXED CLONE, not a run log)\n",
                      encoding="utf-8", newline="")
    out.append("mutation log: body from the main session's REAL rehearsal reh2 on the fixed clone (36 of 36, 3 of 3), tree line replaced")
else:
    MUTLOG.write_text(
        f"tree 000000000000 uncommitted=0 | mutations of part three on the lab (probe_mutate.py, in memory), started {LOCK_AT[:5]}:50 on {TODAY}\n"
        f"RESULT: 36 of 36 mutations killed; controls that stayed green: 3 of 3\ntree before the mutations: [] | after: []\nexit=0\n"
        f"(rehearsal placeholder: the real rehearsal log was not there)\n", encoding="utf-8", newline="")
    out.append("mutation log: PLACEHOLDER (the real rehearsal log was not there)")
stamp = base + sec(LOCK_AT) + 45 * 60
os.utime(MUTLOG, (stamp, stamp))
for name, minutes in ((f"{LB}-lab-1.log", 31), (f"{LB}-default-1.log", 39)):
    stamp = base + sec(LOCK_AT) + minutes * 60
    os.utime(WS / "logs" / name, (stamp, stamp))
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 124 at {RELEASE}: gap {gap} minutes)")
out.append("placeholder lab/model/automation logs written (NO migrate log: this run must not migrate); fp checks, sheet-write, sqlite, ruff, write, guard, dupecheck, dry logs come from the REAL rehearsal steps")
print("\n".join(out))
print(f"r125-agent-w ready under {WS} (item files: REAL from r125-clone)")
