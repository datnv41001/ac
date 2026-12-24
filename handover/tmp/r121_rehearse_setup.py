"""Run 121: build the temporary workspace `$W/tmp/r121-w` for the records rehearsal (a fresh copy every time; nothing outside
it and the given clone is touched). It copies the tools the closing script imports and every r121 tool (byte-identical, hashes
printed), the public logs the closing reads (the release log of run 120 and the run tally), and writes FICTITIOUS logs for this
run (a masked lock copy with a start after the release of run 120, a run-begin record with a fictitious 32-hex token that is no
run's token, the model measures, the automation log, the lab mutation log of the driver in the exact shape — every mutant KILLED,
3 controls SURVIVED, tree unchanged, exit=0 —, the SQLite arm of the same driver under <WS>/tmp/r121-w0/logs, the lab targeted
log and the default-suite log; the tree lines carry 000000000000 until r121_rehearse.sh rewrites them with the real hashes and
the lab numbers come from the real SQLite run on the clone). The SHAPE decides the item files: `commit` (the item list holds
tests/test_billing_balance.py and the source folder <WS>/tmp/r121-src carries that file as the committed one plus a clearly
marked block of FOUR lab-only placeholder functions; the floor placeholder then carries 1274/776/498/43) or `nocommit` (an EMPTY
item list, no item commit, the floor placeholder keeps 1270/776/494/43). The REAL steps of the rehearsal (the fingerprint check,
the targeted tests on SQLite, ruff and the item commit in the commit shape, the dry run, the write, the guard, the messages, the
records commit) produce their own logs. The usage files of the agents are byte copies of the REAL files of this run when they
exist (the synthetic ones stand otherwise; the records agent's file is absent on purpose in the synthetic set).
Usage: r121_rehearse_setup.py <W> <clone> <commit|nocommit> [--suite-running]"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

W, CLONE, SHAPE = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
RUNNING = "--suite-running" in sys.argv
assert SHAPE in ("commit", "nocommit"), SHAPE
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r121-w"
PREV = "e10d011"
LB = "AD-59g"
PASS, SKIP, SUB = 776, 494, 43  # the floor run 119 recorded and run 120 kept
# in the commit shape the floor placeholder is marked FLOOR-REWRITE-PENDING and the rehearse script rewrites it with the
# deltas it measures from the REAL new test functions on SQLite (the passed and skipped splits are not known in advance)
COLL = PASS + SKIP
SKIPN = SKIP


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


out = []
# 1. a fresh workspace
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59", "tmp", "lab", "tmp/r121-w0/logs", "tmp/r121-src/tests"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 2. the tools, byte-identical (r121m_* belongs to the main session, never copied here)
TOOLS = ["run_close.py", "run_docs_lib.py", "probe_mutate.py"] + sorted(p.name for p in SRC.iterdir() if p.is_file() and re.match(r"^r121((_[a-z0-9]+)+)?\.(py|sh)$", p.name))
for name in TOOLS:
    if not (SRC / name).exists():
        continue  # probe_mutate.py may be absent from tmp in a fresh workspace: the placeholder mutation log stands without it
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
# 3. the inputs the tools of this run read from <WS>/tmp: the journey files, the wrapped ledger read and the test list (byte copies)
for name in ("r121-item-tests.txt", "r121-journey.txt", "r121-journey-field10.txt", "r121-ledger-w.txt"):
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        assert sha(SRC / name) == sha(WS / "tmp" / name), name
        out.append(f"input copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
    else:
        out.append(f"input copy {name}: ABSENT from $W/tmp (the closing requires r121-journey.txt and r121-journey-field10.txt in the real run)")
# 4. the item shape: the item-files list and the source folder of the item files. The commit shape copies the REAL test file of
# the tests agent from the tests clone ($W/tmp/r121-clone, whose working tree differs from the committed one); the no-commit
# shape copies the committed files unchanged and leaves the item list EMPTY.
TESTS_CLONE = W / "tmp" / "r121-clone"
if SHAPE == "commit":
    (WS / "tmp" / "r121-item-files.txt").write_text("tests/test_billing_balance.py\n", encoding="utf-8", newline="\n")
    assert (TESTS_CLONE / "tests/test_billing_balance.py").exists(), "the tests clone is missing the item test file"
    shutil.copyfile(TESTS_CLONE / "tests/test_billing_balance.py", WS / "tmp" / "r121-src" / "tests" / "test_billing_balance.py")
    for name in ("tests/test_billing.py", "tests/test_billing_invoicing.py", "tests/test_body_identifier_inventory.py"):
        shutil.copyfile(CLONE / name, WS / "tmp" / "r121-src" / name)
    out.append("item shape COMMIT: item list = tests/test_billing_balance.py; source file = the REAL file of the tests agent ($W/tmp/r121-clone, working tree)")
else:
    (WS / "tmp" / "r121-item-files.txt").write_text("", encoding="utf-8", newline="\n")
    for name in ("tests/test_billing_balance.py", "tests/test_billing.py", "tests/test_billing_invoicing.py", "tests/test_body_identifier_inventory.py"):
        shutil.copyfile(CLONE / name, WS / "tmp" / "r121-src" / name)
    out.append("item shape NOCOMMIT: the item list is EMPTY (no item commit; the source folder holds the committed test files unchanged)")
# 5. the public logs the closing reads (under the label of run 120 where this run reads them)
shutil.copyfile(LOGS / "AD-59f-release.log", WS / "logs" / "AD-59f-release.log")
shutil.copyfile(LOGS / "AD-59f-sqlite-1.log", WS / "logs" / "AD-59f-sqlite-1.log")  # the old numbers of the targeted tests (20 passed, 21 skipped)
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
rel = (WS / "logs" / "AD-59f-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)
# 6. the fictitious logs of this run (the lock starts after run 120 released at RELEASE and within the six-hour window; its DAY is the journey's day)
TODAY = "2026-12-16"  # the journey row is dated 16/12/2026: the fictitious lock keeps that day so the journey-day assert holds
JROW = (WS / "tmp" / "r121-journey.txt").read_text(encoding="utf-8")
JD = re.match(r"\| (\d\d)/(\d\d)/(\d{4}) \|", JROW)
assert JD and JD.group(1) == "16" and JD.group(3) == "2026", JD and JD.groups() if JD else None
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
TOKEN = hashlib.sha256(b"r121 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / f"{LB}-model-before.txt").write_text(
    "model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text(
    "model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
if (W / "logs" / f"{LB}-automation.log").exists():  # the REAL automation log of this run, when it exists: the rehearsal sees the real state of the schedule
    (WS / "logs" / f"{LB}-automation.log").write_bytes((W / "logs" / f"{LB}-automation.log").read_bytes())
else:
    (WS / "logs" / f"{LB}-automation.log").write_text(
        "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\n"
        "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\nIDENTICAL\n(rehearsal placeholder log: the real run writes its own output)\n",
        encoding="utf-8", newline="\n")
# 7. the mutation placeholders: the lab arm (under the label of this run) mirrors the REAL pre-lock SQLite arm of the driver when
# it exists (every mutant KILLED on the lab, the 3 controls SURVIVED, tree unchanged, exit=0); the SQLite arm under <WS>/tmp/r121-w0/logs
# is a byte copy of that real log (the newest), else a synthetic placeholder of the same shape.
REAL_SQLARM = sorted((SRC / "r121-w0" / "logs").glob(f"{LB}-mut-sqlite-*.log"), key=lambda q: q.stat().st_mtime) if (SRC / "r121-w0" / "logs").exists() else []
lines = [f"tree 000000000000 uncommitted=0 | mutations of part two on the lab (probe_mutate.py, in memory), started {LOCK_AT[:5]}:10 on {TODAY}",
         "============================= rehearsal placeholder: the real driver of the tests agent writes its own output under the lock ============================="]
if REAL_SQLARM:
    real = REAL_SQLARM[-1].read_text(encoding="utf-8", errors="replace")
    real_muts = re.findall(r"^mutation (\d+) \((\w+), (.*?)\): (KILLED|SURVIVED|BROKEN|SKIPPED) \| pytest exit (\d+)", real, re.M)
    real_ctls = re.findall(r"^control (\S+) \((.+?), no change at all\): (SURVIVED|KILLED|BROKEN|SKIPPED) \|", real, re.M)
    assert real_muts and len(real_ctls) == 3, (len(real_muts), len(real_ctls))
    for n, f, m, _v, _e in real_muts:  # on the lab every mutant must die: the placeholder flips the SQLite verdicts to KILLED
        lines.append(f"mutation {n} ({f}, {m}): KILLED | pytest exit 1 | test_probe[postgres] red, test_probe[sqlite] red")
    for tag, desc, _v in real_ctls:
        lines.append(f"control {tag} ({desc}, no change at all): SURVIVED | pytest exit 0 | test_probe green")
    NMUT = len(real_muts)
    out.append(f"mutation placeholders built from the REAL pre-lock SQLite arm {REAL_SQLARM[-1].name} ({NMUT} mutants)")
else:
    MEANINGS = {
        "preview_change": ("mục 1", "bản xem trước ghi một dòng khi tính lại cho cùng số", "bản xem trước không trả 409 khi phiên bản cũ"),
        "add_credit": ("bản ghi tín dụng không còn một sự kiện audit", "số dư tăng sai khi cấp", "lần cấp quá hạn mức không bị từ chối"),
        "record": ("dòng tín dụng không còn thứ tự mới nhất trước", "dùng tín dụng quá số dư không bị từ chối", "hết hạn một phần không tăng số đã hết hạn"),
    }
    NMUT = 0
    for f in ("preview_change", "add_credit", "record"):
        for m in MEANINGS[f]:
            NMUT += 1
            lines.append(f"mutation {NMUT} ({f}, {m}): KILLED | pytest exit 1 | test_probe[postgres] red, test_probe[sqlite] red")
    for tag, test in (("replay", "test_the_tax_rate_request_key_replays_without_a_second_write"), ("race", "test_a_write_that_lost_the_race_is_refused_and_the_loser_records_nothing"), ("lost-issue", "test_a_database_failure_of_another_kind_is_not_a_refusal_on_an_issue")):
        lines.append(f"control {tag} ({test}, no change at all): SURVIVED | pytest exit 0 | test_probe green")
    out.append("mutation placeholders synthetic (no real pre-lock SQLite arm found under $W/tmp/r121-w0/logs)")
lines += ["tree before the mutations: [] | after: []",
          f"RESULT: {NMUT} of {NMUT} mutations killed; controls that stayed green: 3 of 3",
          "exit=0",
          "(rehearsal placeholder mutation log: the real run writes its own output under the lock)"]
(WS / "logs" / f"{LB}-mut-lab-1.log").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
if REAL_SQLARM:
    shutil.copyfile(REAL_SQLARM[-1], WS / "tmp" / "r121-w0" / "logs" / REAL_SQLARM[-1].name)
for name in ("AD-59g-lab-rehearsal-1.log", "AD-59g-lab-rehearsal-3.log", "AD-59g-mut-lab-rehearsal-1.log"):  # the main session's pre-lock lab rehearsal on the code clone
    if (SRC / "r121-w0" / "logs" / name).exists():
        (WS / "tmp" / "r121-w0" / "logs" / name).write_bytes((SRC / "r121-w0" / "logs" / name).read_bytes())
    out.append(f"SQLite arm: byte copy of {REAL_SQLARM[-1].name} (the REAL pre-lock log of the tests agent, its own verdict stands)")
else:
    sql_lines = list(lines)
    sql_lines[0] = f"tree {PREV[:7]}+tests uncommitted=1 | mutations of part two on SQLite (probe_mutate.py, in memory), started {LOCK_AT[:5]}:05 on {TODAY}"
    sql_lines[-1] = "(rehearsal placeholder of the pre-lock SQLite arm: the real run leaves its own log in $W/tmp/r121-w0/logs)"
    (WS / "tmp" / "r121-w0" / "logs" / f"{LB}-mut-sqlite-1.log").write_text("\n".join(sql_lines) + "\n", encoding="utf-8", newline="\n")
out.append(f"lab placeholder: AD-59g-mut-lab-1.log with {NMUT} mutants KILLED, 3 controls SURVIVED, tree unchanged, exit=0")

# 8. the lab targeted placeholder (numbers rewritten by r121_rehearse.sh from the real SQLite run on the clone)
(WS / "logs" / f"{LB}-lab-1.log").write_text(
    f"tree 000000000000 uncommitted=0 | AD-59 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:30 on {TODAY}\n"
    "============================= test session starts =============================\n"
    "collecting ... collected 41 items\n"
    "41 passed in 52.00s\n"
    "pytest exit=0\n"
    "(rehearsal placeholder log: the real run writes its own output on the lab; r121_rehearse.sh rewrites the numbers from the real SQLite run)\n", encoding="utf-8", newline="\n")
# 9. the default-suite log (complete with the floor of this shape in the finished mode, only started in the running mode)
DEFLOG = WS / "logs" / f"{LB}-default-1.log"
if not RUNNING:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:40 on {TODAY}\n"
        "============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        "...........................................................ss..ss..s.s  [ 92%]\n"
        ".sss.s.sss.s.............s..........................................   [100%]\n"
        + (f"FLOOR-REWRITE-PENDING {PASS} passed, {SKIPN} skipped, {SUB} subtests passed in 452.10s (0:07:32)\n" if SHAPE == "commit" else
           f"{PASS} passed, {SKIPN} skipped, {SUB} subtests passed in 452.10s (0:07:32)\n") +
        "pytest exit=0\n"
        "(rehearsal placeholder log: the real suite writes its own output; in the commit shape the rehearse script rewrites the floor after measuring the new functions on SQLite)\n", encoding="utf-8", newline="\n")
else:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:40 on {TODAY}\n"
        "============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        "(rehearsal placeholder log, --suite-running mode: the real suite appends its own output and its final exit line)\n", encoding="utf-8", newline="\n")
base = NOW.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
for name, minutes in ((f"{LB}-mut-lab-1.log", 20), (f"{LB}-lab-1.log", 31), (f"{LB}-default-1.log", 39)):
    stamp = base + sec(LOCK_AT) + minutes * 60
    os.utime(WS / "logs" / name, (stamp, stamp))
for sq in (WS / "tmp" / "r121-w0" / "logs").glob(f"{LB}-mut-sqlite-*.log"):  # the real pre-lock arm (or the placeholder) predates the lock
    os.utime(sq, (base + sec(LOCK_AT) - 600, base + sec(LOCK_AT) - 600))
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")
# 10. the agent usage files: byte copies of the REAL files of this run when they exist; the synthetic ones stand otherwise
for name in ("r121-agent-meta.json", "r121-tests-agent-meta.json", "r121-records-agent-meta.json"):
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        assert sha(SRC / name) == sha(WS / "tmp" / name), name
        out.append(f"agent usage: {name} (byte copy of the real usage file, sha256[:16] {sha(WS / 'tmp' / name)})")
if not (WS / "tmp" / "r121-agent-meta.json").exists():
    (WS / "tmp" / "r121-agent-meta.json").write_text(json.dumps(
        {"status": "completed", "totalTokens": 309112, "totalToolUseCount": 11, "createdAt": "2026-12-16T06:10:00Z", "completedAt": "2026-12-16T06:21:00Z", "totalDurationMs": 660000},
        indent=1) + "\n", encoding="utf-8", newline="\n")
    out.append("agent usage: r121-agent-meta.json (synthetic, status completed)")
if not (WS / "tmp" / "r121-tests-agent-meta.json").exists():
    (WS / "tmp" / "r121-tests-agent-meta.json").write_text(json.dumps(
        {"status": "completed", "totalTokens": 1234567, "totalToolUseCount": 23, "createdAt": "2026-12-16T05:10:00Z", "completedAt": "2026-12-16T06:05:00Z", "totalDurationMs": 3300000},
        indent=1) + "\n", encoding="utf-8", newline="\n")
    out.append("agent usage: r121-tests-agent-meta.json (synthetic, status completed; the failed status of the closing's agent() is code-reviewed, not rehearsed)")
if not (WS / "tmp" / "r121-records-agent-meta.json").exists():
    out.append("agent usage: r121-records-agent-meta.json absent on purpose (the closing names the records agent in words)")
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 120 at {RELEASE}: gap {gap} minutes); shape {SHAPE}, mode " + ("running" if RUNNING else "finished"))
out.append("logs: mutation placeholders (lab + sqlite arm), lab and default-suite placeholders in the exact shapes; " +
           ("default complete with the floor " + f"{COLL}/{PASS}/{SKIPN}/{SUB}" + (" (moved by the four placeholder lab-only functions)" if SHAPE == "commit" else " (kept)") + " (finished mode)" if not RUNNING else "default started only (--suite-running mode)") +
           "; sqlite-1.log, ruff.log, fp checks, item message, item commit, write, guard, docshape, dupecheck, dry logs come from the REAL rehearsal steps")
print("\n".join(out))
print(f"r121-w ready under {WS}")
