"""Run 120: build the temporary workspace `$W/tmp/r120-w` for the records rehearsal (a fresh copy every time; nothing outside
it and the given clone is touched). It copies the tools the closing script imports and every r120 tool (byte-identical, hashes
printed), the public logs it reads (the release log of run 119 and the run tally), and writes FICTITIOUS logs for this run (a
masked lock copy with a start after the release of run 119, a run-begin record with a fictitious 32-hex token that is no run's
token, the model measures, the automation log, the journey's RED log and its GREEN log, the lab log and the default-suite log —
all in the exact shapes the lock-phase scripts write; the tree lines of the green journey, the lab and the default logs carry
000000000000 until r120_rehearse.sh rewrites them with the real item commit), placeholder screens (screens-120 with the
observation file of the third journey and balance-*.png files), a fictitious `lab/RUN.lock` whose 32-hex string is not a token
of any run, and `backup/HEAD.txt`. The REAL steps of the rehearsal (the three fingerprint checks, the sheet amendment and
commit, the targeted tests on SQLite, ruff, the item commit, the dry run, the write, the guard, the messages, the records
commit) produce their own logs; the fictitious ones stand only where the journey, the lab or the default suite would run (the
browser, the lab and the seven-minute suite do not run in the records rehearsal). The usage files of the agents are byte
copies of the REAL files of this run when they exist (the synthetic ones of the first rehearsal stand otherwise).
Usage: r120_rehearse_setup.py <W> <clone> [--suite-running]"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
RUNNING = "--suite-running" in sys.argv
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r120-w"
PREV = "24b7299"
LB = "AD-59f"
PASS, SKIP, SUB = 776, 494, 43  # the floor run 119 recorded (the default suite of this run must KEEP it; the rehearsal placeholder carries it)
COLL = PASS + SKIP
assert COLL == 1270


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


out = []
# 1. a fresh workspace
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59/screens-120", "tmp", "lab"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 2. the tools, byte-identical (r120m_* belongs to the main session, never copied here)
TOOLS = ["run_close.py", "run_docs_lib.py"] + sorted(p.name for p in SRC.iterdir() if p.is_file() and re.match(r"^r120((_[a-z0-9]+)+)?\.(py|sh)$", p.name))
for name in TOOLS:
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    assert sha(SRC / name) == sha(WS / "tmp" / name), name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")
# the inputs the tools of this run read from <W>/tmp: the design brief (the sheet amendment), the item files and the test list
for name in ("r120-design.md", "r120-item-files.txt", "r120-item-tests.txt", "r120-ledger-w.txt"):
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        assert sha(SRC / name) == sha(WS / "tmp" / name), name
        out.append(f"input copy {name}: sha256[:16] {sha(WS / 'tmp' / name)}")

# the lab read before the lock (the repair of the row «Lab» cites it): a byte copy into the rehearsal workspace
LABVER = LOGS / "r120-labver-before-lock.out"
if LABVER.exists():
    shutil.copyfile(LABVER, WS / "logs" / LABVER.name)
    out.append(f"input copy {LABVER.name}: sha256[:16] {sha(WS / 'logs' / LABVER.name)}")
# 3. the public logs the script reads (under the label of run 119 where this run reads them)
shutil.copyfile(LOGS / "AD-59e-release.log", WS / "logs" / "AD-59e-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
rel = (WS / "logs" / "AD-59e-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found, "no release time in the copied release log"
RELEASE = found.group(1)

# 4. the fictitious logs of this run (the lock starts after run 119 released at RELEASE and within the six-hour window)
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
TOKEN = hashlib.sha256(b"r120 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / f"{LB}-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked {len(TOKEN)} chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / f"{LB}-model-before.txt").write_text(
    "model calls before: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-model-after.txt").write_text(
    "model calls after: 0 (rehearsal placeholder: the real run measures with r116_model.py, which lists Docker containers)\n", encoding="utf-8", newline="\n")
(WS / "logs" / f"{LB}-automation.log").write_text(
    "title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\n"
    "stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\nIDENTICAL\n(rehearsal placeholder log: the real run writes its own output)\n",
    encoding="utf-8", newline="\n")
# the journey's RED log (the third journey against the OLD page, produced before the lock on the code clone; here a placeholder
# with the exact verdict shape the closing parses: the new journey fails, the two old ones pass)
(WS / "tmp" / "r120-journey-red.log").write_text(
    f"tree {PREV[:7]}+tests/browser_billing.py (the final journey file only; page and server unchanged) | browser journey tests/browser_billing.py -k balance on the old page, AMC_TEST_PG unset, started {LOCK_AT[:5]}:00 on {TODAY}\n"
    "============================= test session starts =============================\n"
    "collecting ... collected 1 item\n"
    "_________________________________ test_owner_records_trial_preview_and_credits_through_the_page _________________________________\n"
    "E   assert 3 == 0 : the new journey is red on the old page (rehearsal placeholder body)\n"
    "=========================== short test summary info ============================\n"
    "FAILED tests/browser_billing.py::test_owner_records_trial_preview_and_credits_through_the_page - assert 3 == 0\n"
    "1 failed, 2 passed in 120.00s\n"
    "pytest exit=1\n"
    "(rehearsal placeholder red log: the real run copies its own RED log from the code clone)\n", encoding="utf-8", newline="\n")
# the REAL red log of the main session (the final journey file on the OLD page, produced on the code clone before the lock): a byte copy when it exists
REAL_RED = SRC / "r120-journey-red.log"
if REAL_RED.exists():
    shutil.copyfile(REAL_RED, WS / "tmp" / "r120-journey-red.log")
    out.append(f"red log: byte copy of the real red log of the main session ({sha(REAL_RED)})")
# the GREEN journey log placeholder (the real three-journey run writes its own; the tree line is rewritten by r120_rehearse.sh)
(WS / "logs" / f"{LB}-journey-1.log").write_text(
    f"tree 000000000000 uncommitted=0 | browser journey tests/browser_billing.py (three journeys), AMC_TEST_PG unset, started {LOCK_AT[:5]}:20 on {TODAY}\n"
    "============================= test session starts =============================\n"
    "collecting ... collected 3 items\n"
    "test_staff_subscribe_grant_change_and_cancel_the_subscription_through_the_page .......................... [ 33%]\n"
    "test_owner_enters_a_tax_rate_issues_and_voids_invoices_through_the_page ................................. [ 66%]\n"
    "test_owner_records_trial_preview_and_credits_through_the_page ........................................... [100%]\n"
    "=========================== short test summary info ============================\n"
    "3 passed in 320.00s\n"
    "pytest exit=0\n"
    "(rehearsal placeholder log: the real run writes its own output with Chromium)\n", encoding="utf-8", newline="\n")
# the lab arm placeholder (the real lab runs its own; numbers rewritten by r120_rehearse.sh from the real SQLite run on the clone)
(WS / "logs" / f"{LB}-lab-1.log").write_text(
    f"tree 000000000000 uncommitted=0 | AD-59 part two page, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:40 on {TODAY}\n"
    "============================= test session starts =============================\n"
    "collecting ... collected 41 items\n"
    "41 passed in 52.00s\n"
    "pytest exit=0\n"
    "(rehearsal placeholder log: the real run writes its own output on the lab)\n", encoding="utf-8", newline="\n")

# 5. the default-suite log (complete with the KEPT floor in the finished mode, only started in the running mode)
DEFLOG = WS / "logs" / f"{LB}-default-1.log"
if not RUNNING:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        "============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        "...........................................................ss..ss..s.s  [ 92%]\n"
        ".sss.s.sss.s.............s..........................................   [100%]\n"
        f"{PASS} passed, {SKIP} skipped, {SUB} subtests passed in 452.10s (0:07:32)\n"
        "pytest exit=0\n"
        "(rehearsal placeholder log: the real suite writes its own output)\n", encoding="utf-8", newline="\n")
else:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        "============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        "(rehearsal placeholder log, --suite-running mode: the real suite appends its own output and its final exit line)\n", encoding="utf-8", newline="\n")
base = NOW.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
for name, minutes in ((f"{LB}-journey-1.log", 22), (f"{LB}-lab-1.log", 31), (f"{LB}-default-1.log", 39)):
    stamp = base + sec(LOCK_AT) + minutes * 60
    os.utime(WS / "logs" / name, (stamp, stamp))
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")

# 6. the placeholder screens of the third journey (the real journey writes its own; the shapes the closing reads)
REAL_OBS = SRC / "r120-shots-main-3" / "browser-observations-balance.json"  # the real observation file of the main session's last green run
REAL = json.loads(REAL_OBS.read_text(encoding="utf-8")) if REAL_OBS.exists() else None
STAGES = sorted({str(r["stage"]) for r in REAL["readings"]}) if REAL else ["trial", "preview-trial", "credited", "read"]
VIEWS = [[1440, 900], [820, 900], [390, 900]]
THEME_NAMES = ["light", "dark"]
readings = [{"stage": stage, "viewport": view, "theme": theme, "text_samples": 18, "minimum_ratio": 7.1, "contrast_failures": 0, "unresolved": 0, "running_motion": 0, "reflow": True}
            for stage in STAGES for view in VIEWS for theme in THEME_NAMES]
obs = {"browser": (REAL or {}).get("browser") or "159.0.8154.6", "steps": (REAL or {}).get("steps") or {"preview_to_lines_ms": 95, "credit_to_ledger_ms": 110},
       "readings": readings, "synthetic": True, "themes": THEME_NAMES, "viewports": VIEWS}
(WS / "evidence" / "AD-59" / "screens-120" / "browser-observations-balance.json").write_text(json.dumps(obs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"  # a 1x1 PNG placeholder (the real journey writes real screenshots)
                    "0000000d49444154789c626001000000ffff03000006000557bfabd40000000049454e44ae426082")
for stage in STAGES:
    for view in VIEWS:
        for theme in THEME_NAMES:
            (WS / "evidence" / "AD-59" / "screens-120" / f"balance-{stage}-{view[0]}-{theme}.png").write_bytes(PNG)
out.append(f"placeholder screens: browser-observations-balance.json ({len(STAGES)} stages x 3 widths x 2 themes = {len(readings)} readings), {len(STAGES) * 3 * 2} balance-*.png")

# 7. the agent usage files: byte copies of the REAL files of this run when they exist; the synthetic ones of the first rehearsal stand otherwise
for name in ("r120-agent-meta.json", "r120-page-agent-meta.json", "r120-records-agent-meta.json"):
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        assert sha(SRC / name) == sha(WS / "tmp" / name), name
        out.append(f"agent usage: {name} (byte copy of the real usage file, sha256[:16] {sha(WS / 'tmp' / name)})")
SYNTH = [name for name in ("r120-agent-meta.json", "r120-page-agent-meta.json", "r120-records-agent-meta.json") if not (SRC / name).exists()]
if "r120-agent-meta.json" in SYNTH:
    (WS / "tmp" / "r120-agent-meta.json").write_text(json.dumps(
        {"status": "completed", "totalTokens": 309112, "totalToolUseCount": 11, "createdAt": "2026-12-16T05:20:00Z", "completedAt": "2026-12-16T05:31:00Z", "totalDurationMs": 660000},
        indent=1) + "\n", encoding="utf-8", newline="\n")
    out.append("agent usage: r120-agent-meta.json (synthetic, status completed)")
if "r120-page-agent-meta.json" in SYNTH:
    (WS / "tmp" / "r120-page-agent-meta.json").write_text(json.dumps(
        {"status": "failed", "error": "Usage limit reached", "createdAt": "2026-12-16T05:32:00Z", "totalTokens": None, "totalToolUseCount": 4}, indent=1) + "\n", encoding="utf-8", newline="\n")
    out.append("agent usage: r120-page-agent-meta.json (synthetic, status failed on purpose: the closing must name it with its status and error)")
if "r120-records-agent-meta.json" in SYNTH:
    out.append("agent usage: r120-records-agent-meta.json absent on purpose (the closing names the records agent in words)")
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 119 at {RELEASE}: gap {gap} minutes)")
out.append("logs: journey red+green, lab and default-suite placeholders in the exact shapes; " +
           ("default complete with the KEPT floor 1270/776/494/43 (finished mode)" if not RUNNING else "default started only (--suite-running mode)") +
           "; sqlite-1.log, ruff.log, fp checks, sheet-write, write, guard, docshape, dupecheck, dry logs come from the REAL rehearsal steps")
print("\n".join(out))
print(f"r120-w ready under {WS}")
