"""Run 117: build the temporary workspace `$W/tmp/r117-w` for the records rehearsal (a fresh copy every time; nothing outside it
and the given clone is touched). It copies the tools the closing script imports (byte-identical, hashes printed), the public logs
it reads (the release log of run 116, the run tally, an automation log, the model measures — copied from run 116's files under
this run's label), and writes FICTITIOUS logs for this run (lock copy with a masked token and a start after the release of run
116, the targeted logs of both branches, the migrate and ruff logs, the red journey on the old page, the green journey log, a
fictitious run-begin with a fictitious token, and the default-suite log — complete in the finished mode, only started in the
`--suite-running` mode), a fictitious `lab/RUN.lock` whose 32-hex string is not a token of any run, `backup/HEAD.txt`, fictitious
journey observation files with plausible timings and placeholder pictures under `evidence/AD-59/screens-117/`, the three agent
usage files of run 116 under this run's names (placeholders for the real ones), and STUB item files under `stubs-src/` (the REAL
changed `app/billing.py` copied from `$W/tmp/r117-clone`, plausible static and journey stubs). The fingerprint check/append and
the ruff of part LAB and part COMMIT run for real on the clone; their logs are not fictitious.
Usage: r117_rehearse_setup.py <W> <clone> [--suite-running]"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

W, CLONE = Path(sys.argv[1]), Path(sys.argv[2])
RUNNING = "--suite-running" in sys.argv
SRC, LOGS = W / "tmp", W / "logs"
WS = W / "tmp" / "r117-w"
PREV = "a41a73b"
RELEASE = "00:30:49"  # run 116 released the lock at this time (re-read from the copied release log below; asserted equal)
CODE_CLONE = W / "tmp" / "r117-clone"


def git(*args):
    return subprocess.run(["git", "-C", str(CLONE), *args], capture_output=True, encoding="utf-8", check=True).stdout.strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


# 1. a fresh workspace
if WS.exists():
    shutil.rmtree(WS)
for sub in ("logs", "backup", "evidence/AD-59/screens-117", "tmp", "lab", "stubs", "stubs-src"):
    (WS / sub).mkdir(parents=True, exist_ok=True)

# 2. the tools, byte-identical
out = []
for name in ("run_close.py", "run_docs_lib.py", "r117_sheet.py", "r117.py", "r117_messages.py"):
    shutil.copyfile(SRC / name, WS / "tmp" / name)
    same = sha(SRC / name) == sha(WS / "tmp" / name)
    assert same, name
    out.append(f"tool copy {name}: sha256[:16] {sha(WS / 'tmp' / name)} (identical to the original: {same})")

# 3. the public logs the script reads (under this run's label)
shutil.copyfile(LOGS / "AD-59b-release.log", WS / "logs" / "AD-59b-release.log")
shutil.copyfile(LOGS / "run-tally.log", WS / "logs" / "run-tally.log")
shutil.copyfile(LOGS / "run-tally.folded", WS / "logs" / "run-tally.folded")
shutil.copyfile(LOGS / "AD-59b-automation.log", WS / "logs" / "AD-59c-automation.log")
shutil.copyfile(LOGS / "AD-59b-model-before.txt", WS / "logs" / "AD-59c-model-before.txt")
shutil.copyfile(LOGS / "AD-59b-model-after.txt", WS / "logs" / "AD-59c-model-after.txt")
rel = (WS / "logs" / "AD-59b-release.log").read_text(encoding="utf-8")
found = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", rel)
assert found and found.group(1) == RELEASE, found and found.group(1)
tally_lines = [l for l in (WS / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(tally_lines) == int((WS / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip()) == 27

# 4. the fictitious logs of this run (the lock starts after run 116 released at 00:30:49 and within the six-hour window)
TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now()
def sec(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s
LOCK_AT = max(32 * 60, min(sec(NOW.strftime("%H:%M:%S")) - 180, sec("10:25:00")))
LOCK_AT = f"{LOCK_AT // 3600:02d}:{LOCK_AT % 3600 // 60:02d}:{LOCK_AT % 60:02d}"
gap = (sec(LOCK_AT) - sec(RELEASE)) // 60
assert 0 < gap <= 600, gap
FP = hashlib.sha256(b"r117 rehearsal placeholder: the real fingerprint comes from the real append on the clone").hexdigest()
TOKEN = hashlib.sha256(b"r117 rehearsal: fictitious lock token, not a token of any run").hexdigest()[:32]
(WS / "logs" / "AD-59c-lock.txt").write_text(f"item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken=<masked 16 chars>\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59c-run-begin.out").write_text(f"run lock: item=AD-59\nstarted={TODAY}T{LOCK_AT}\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "lab" / "RUN.lock").write_text(f"run lock: item=AD-59 started={TODAY}T{LOCK_AT} age=0 minutes\ntoken={TOKEN}\n", encoding="utf-8", newline="\n")
(WS / "backup" / "HEAD.txt").write_text(git("rev-parse", PREV) + "\n", encoding="utf-8", newline="\n")
assert (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").startswith(PREV)
(WS / "logs" / "AD-59c-sqlite-1.log").write_text(
    f"tree 3c1f9e2a4b7d uncommitted=6 | AD-59 part one page, targeted tests on SQLite, AMC_TEST_PG unset, started {LOCK_AT[:5]}:10 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected 23 items\n"
    f"tests/test_billing_invoicing.py ........ss........ss\n"
    f"12 passed, 11 skipped in 15.35s\n"
    f"pytest exit=0\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59c-lab-1.log").write_text(
    f"tree 3c1f9e2a4b7d uncommitted=7 | AD-59 part one page, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started {LOCK_AT[:5]}:40 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected 23 items\n"
    f"tests/test_billing_invoicing.py .......................\n"
    f"23 passed in 24.30s\n"
    f"pytest exit=0\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59c-lab-migrate.log").write_text(f"target amc-auto-pg (rehearsal log)\nno migration to apply\nMigrations and releases are current.\n", encoding="utf-8", newline="\n")
os.utime(WS / "logs" / "AD-59c-lab-migrate.log", (time.time(), (NOW.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()) + sec(LOCK_AT) + 45 * 60))  # after the real append of the rehearsal part LAB
(WS / "logs" / "AD-59c-ruff.log").write_text("All checks passed!\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59c-journey-red.log").write_text(
    f"tree 000000000000 uncommitted=0 | browser journey tests/browser_billing.py (two journeys) on the old page {PREV}, AMC_TEST_PG unset (red run on a clone before the lock), started {LOCK_AT[:5]}:00 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected 2 items\n"
    f"tests/browser_billing.py .F\n\n"
    f"=================================== FAILURES ===================================\n"
    f"tests/browser_billing.py::test_admin_rates_issues_and_voids_the_invoice_from_the_hoa_don_section\n"
    f"E   playwright._impl._errors.Error: Timed out 5000ms waiting for expect(locator).to_be_visible()\n"
    f"E   expected locator('[data-section=\"hoa-don\"]') to be visible (the catalogue of the old page names no price)\n"
    f"1 failed, 1 passed in 12.92s\n"
    f"pytest exit=1\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59c-journey-1.log").write_text(
    f"tree 000000000000 uncommitted=0 | browser journey tests/browser_billing.py (two journeys), AMC_TEST_PG unset, started {LOCK_AT[:5]}:55 on {TODAY}\n"
    f"============================= test session starts =============================\n"
    f"collecting ... collected 2 items\n"
    f"tests/browser_billing.py ..\n"
    f"2 passed in 23.22s\n"
    f"pytest exit=0\n", encoding="utf-8", newline="\n")
(WS / "tmp" / "r117-journey-clone.json").write_text(json.dumps({"red": 1, "green": 1, "green_seconds": "23.22"}, indent=2) + "\n", encoding="utf-8", newline="\n")
COLL, PASS, SKIP = 1253, 769, 484
DEFLOG = WS / "logs" / "AD-59c-default-1.log"
if not RUNNING:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n"
        f"...........................................................ss..ss..s.s  [ 92%]\n"
        f".sss.s.................s............................................   [100%]\n"
        f"{PASS} passed, {SKIP} skipped, 43 subtests passed in 446.45s (0:07:26)\n"
        f"pytest exit=0\n", encoding="utf-8", newline="\n")
else:
    DEFLOG.write_text(
        f"tree 000000000000 uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started {LOCK_AT[:5]}:30 on {TODAY}\n"
        f"============================= test session starts =============================\n"
        f"collecting ... collected {COLL} items\n", encoding="utf-8", newline="\n")
os.utime(DEFLOG, (time.time(), (NOW.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()) + sec(LOCK_AT) + 39 * 60))  # the suite ends 39 minutes after the lock
# 5. the fictitious journey observations and pictures of this run (timings and readings as the main session measured on the clone)
screens = WS / "evidence" / "AD-59" / "screens-117"
OLDSTEPS = {"subscribe_to_card_ms": 2104, "grant_to_card_ms": 1843, "change_to_card_ms": 1972, "stale_change_to_card_ms": 3115,
            "cancel_to_card_ms": 2069, "ended_to_card_ms": 2231}
INVSTEPS = {"rate_to_list_ms": 93, "issue_to_list_ms": 110, "stale_issue_to_list_ms": 63, "void_to_list_ms": 94}
(screens / "browser-observations.json").write_text(json.dumps({"steps": OLDSTEPS, "browser": "159.0.8154.6"} | {"readings": {"subscribe": 1, "grant": 2, "change": 1, "cancel": 1}}, indent=2) + "\n", encoding="utf-8", newline="\n")
(screens / "browser-observations-invoices.json").write_text(json.dumps({"steps": INVSTEPS, "browser": "159.0.8154.6"} | {"readings": {"rated": 6, "issued": 6, "read": 6, "voided": 6}}, indent=2) + "\n", encoding="utf-8", newline="\n")
for state in ("rated", "issued", "void"):
    for width in (1440, 820, 390):
        for theme in ("light", "dark"):
            (screens / f"hoa-don-{state}-{width}-{theme}.png").write_bytes(b"r117 rehearsal placeholder picture")
# 6. the agent usage files (placeholders: run 116's real usage under this run's names) and the wrapped ledger
for old, new in (("r116-agent-meta.json", "r117-agent-meta.json"), ("r116-code-agent-meta.json", "r117-code-agent-meta.json"), ("r116-records-agent-meta.json", "r117-records-agent-meta.json")):
    shutil.copyfile(SRC / old, WS / "tmp" / new)
for name in ("r117-ledger-w.txt",):
    shutil.copyfile(SRC / name, WS / "tmp" / name)

# 7. the stub item files (the real app/billing.py of the code clone, plus plausible page and journey stubs)
SSTUB = WS / "stubs-src"
for rel_path in ("app/billing.py", "app/static/billing-desk.js", "app/static/billing-desk.css", "app/static/index.html",
                 "tests/browser_billing.py", "tests/test_billing_invoicing.py"):
    target = SSTUB / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    if rel_path == "app/billing.py":
        shutil.copyfile(CODE_CLONE / rel_path, target)  # the REAL page change of this run
        out.append(f"stub app/billing.py: copied from the code clone $W/tmp/r117-clone (real change)")
        continue
    base = (CLONE / rel_path).read_text(encoding="utf-8")
    if rel_path == "app/static/billing-desk.js":
        base += (
            "\n// r117 rehearsal stub: the Hoa don section of #/billing (fictitious; never shipped).\n"
            "const HOA_DON_LABEL = 'Hóa đơn';\n"
            "const PRICE_LABEL = 'giá giả định của sandbox';\n"
            "const ISSUE_LABEL = 'Phát hành';\n"
            "const VOID_LABEL = 'Vô hiệu';\n"
            "function renderHoaDon() { return HOA_DON_LABEL + ' / ' + PRICE_LABEL; }\n")
    elif rel_path == "app/static/billing-desk.css":
        base += "\n/* r117 rehearsal stub: the Hoa don section (fictitious) */\n.hoa-don { padding: 8px; }\n"
    elif rel_path == "app/static/index.html":
        base += "\n<!-- r117 rehearsal stub: the Hoa don section mounts beside the subscription card (fictitious) -->\n"
    elif rel_path == "tests/browser_billing.py":
        base += (
            "\n\ndef test_admin_rates_issues_and_voids_the_invoice_from_the_hoa_don_section(api, agency, clock, tmp_path):\n"
            '    """r117 rehearsal stub: the Hoa don journey of part one (steps fictitious, names real)."""\n'
            "    out = Path(os.getenv(\"AMC_BILLING_SCREENSHOTS\", tmp_path))\n"
            "    timing = {\"steps\": {}}\n"
            "    started = monotonic()\n"
            "    timing[\"steps\"][\"rate_to_list_ms\"] = round((monotonic() - started) * 1000)\n"
            "    timing[\"steps\"][\"issue_to_list_ms\"] = round((monotonic() - started) * 1000)\n"
            "    timing[\"steps\"][\"stale_issue_to_list_ms\"] = round((monotonic() - started) * 1000)\n"
            "    timing[\"steps\"][\"void_to_list_ms\"] = round((monotonic() - started) * 1000)\n"
            "    readings = {\"rated\": 1, \"issued\": 1, \"read\": 1}\n"
            "    (out / \"browser-observations-invoices.json\").write_text(json.dumps(timing | {\"readings\": readings}, indent=2, ensure_ascii=False) + \"\\n\",\n"
            "                                                   encoding=\"utf-8\", newline=\"\\n\")\n"
            "    assert api is not None and agency is not None and clock is not None\n")
    elif rel_path == "tests/test_billing_invoicing.py":
        base += (
            "\n\n# r117 rehearsal stub: the plan price fields of /plans are checked beside the assertions above (no new function).\n"
            "PRICE_FIELDS_OF_PLANS = (\"price_minor\", \"price_kind\")\n")
    target.write_text(base, encoding="utf-8", newline="\n")
    out.append(f"stub {rel_path}: copy of the committed file + a marked rehearsal block")
out.append(f"fictitious run-begin token (32 hex, not a token of any run) {TOKEN}")
out.append(f"lock of this run: item=AD-59 started {TODAY}T{LOCK_AT} (release of run 116 at {RELEASE}: gap {gap} minutes)")
out.append("default-suite log: " + ("complete, mtime set to the lock + 39 minutes (finished mode)" if not RUNNING else "started only (--suite-running mode)"))
out.append("backup/HEAD.txt: " + (WS / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip())
print("\n".join(out))
print(f"r117-w ready under {WS}")
