"""Run 89, the memory note: update the compact state bullet, history/order lines, and MEMORY.md index pointer.
Usage: r89_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, BELOW = sys.argv[6:8]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 88 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
CODE, PREV = FACTS["code"], FACTS["prev"]
assert last == [HEAD, BELOW, PREV] and BELOW == CODE and HEAD == backup, (last, HEAD, BELOW, CODE, PREV, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", HEAD).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)
ITEMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
ITEM_FILES, ITEM_ADDED, ITEM_REMOVED = len(ITEMSTAT), sum(int(row[0]) for row in ITEMSTAT), sum(int(row[1]) for row in ITEMSTAT)
assert FILES == 2 and ITEM_FILES == 10

COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (89, 15, 7, 23) and FAILED == 1
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0), FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
D = FACTS["default"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = FACTS["collected"], D["passed"], D["skipped"], D["subtests"]
SECONDS = D["seconds"].replace(".", ",")
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-57c-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r89").is_dir()
SPOT = (W / "evidence" / "AD-57" / "spotcheck-89.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-57c`, item `AD-57`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 88 released its lock; the app reported the schedule back to `enabled: 1 | status: active` (ending the 15-run streak 74..88 of reporting paused). "
    f"ITEM IN_PROGRESS: `AD-57` (SAA-09 beyond acceptance signal in sandbox) — PART ONE CODE (`7ec5e98`) AND PART TWO CODE (`{CODE}`, {ITEM_FILES} files, +{ITEM_ADDED}/-{ITEM_REMOVED}; records `{HEAD}`, {FILES} files, +{ADDED}/-{REMOVED}) BOTH COMPLETE. "
    "WHAT RUN 89 DID: Updated AD-57 field 8 before code (`r89_sheet.py`) and implemented Part Two — Tenant Feature Flags (`support_feature_flags`, `support_feature_flag_events`): "
    "red-first `tests/test_support_flags.py` (3 failed, 4 skipped) → forward migration `migrations/support_desk/003_feature_flags.sql` (`amc_acl.support_versions=[1, 2, 3]`, RLS hiding `client_viewer`, `admin`/`owner` write only, triggers enforcing `version = OLD.version + 1` and append-only history), `migrations/apply.py`, `migrations/support_contract.py`, `app/support_flags_models.py` (4 SQLite guards), `app/support_flags.py` (4 routes, mandatory `reason`, optimistic `expected_version`), updated v3 startup gates in `test_support_desk.py` and `test_support_ops.py`. "
    f"TESTS: 11 varchar widths SQL==ORM & 0 narrow; inventory 1 passed; `test_support_flags.py` + `test_support_ops.py` + `test_support_desk.py` SQLite 12 passed / 14 skipped, PostgreSQL lab 26 passed (0 failed, 0 regressions); 4/4 mutations killed (`r89_mutate.py`); ruff passed; fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) recorded before lab migrate (`support_versions=[1, 2, 3]`); default SQLite suite on `{CODE}` (ledger only uncommitted): {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests ({SECONDS} s, floor +3/+4). "
    f"NEXT (run {NEXT}, lock `AD-57`): OPENS WITH **REVIEW 8 #11** (model `$W/tmp/r82.py`, script-measured window runs 82..89, resets review-8 counter), then builds `#/support-ops` UI (Help Center, Support Tickets, Feature Flags; keep AD-06 `#/support` untouched!) + Chromium journey `tests/browser_support_ops.py` (1440/820/390 px, light/dark, keyboard; import `client` from `tests/browser_c3_content_gate.py`; open 390 px screenshots per role before commit) + `docs/SUPPORT-OPERATIONS.md` + SAA-09 rows + close `AD-57` at L3 in lab (split close to run 91 if time warrants). "
    "Enforce review-10 caps (<=700 field 10, <=500 field 11 per run). "
    f"After AD-57: AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 88 (", f"removed after run {FACTS['run']} (").replace("memory-before-r88/", "memory-before-r89/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: AD-57 PART ONE (`7ec5e98`) & PART TWO (`{CODE}`, records `{HEAD}`, `support_versions=[1, 2, 3]`, 26/26 PG lab, 4/4 mutations killed) CODE COMPLETE; "
         f"run {NEXT} takes the lock with `AD-57`, opens with **REVIEW 8 #11** (window runs 82..89, script-measured, resets review-8 counter), then builds `#/support-ops` UI + Chromium journey (open 390 px per role) + `docs/SUPPORT-OPERATIONS.md` + SAA-09 rows + closes `AD-57` at L3 in lab (or splits close to run 91); "
         "after AD-57: AD-60, AD-59, AD-61; 32-run review at run 97; schedule back to active (`enabled: 1`), never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 88 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)

itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
POINTER = (
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-57 IN_PROGRESS — PART ONE (`7ec5e98`) & PART TWO (`{CODE}` Tenant Feature Flags, migration v3 `003_feature_flags.sql`, `support_versions=[1, 2, 3]`, `app/support_flags.py`, `app/support_flags_models.py`, records `{HEAD}`; 12/14 SQLite & 26/26 PG lab, 4/4 mutations killed, 11 widths ok, fingerprint `{FACTS['fingerprint']}` 206 keys) CODE COMPLETE; "
    f"schedule back to ACTIVE (`enabled: 1`, ending 15-run paused streak 74..88); default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on `{CODE}` (+3/+4); "
    f"review 10 caps active (<=700 field 10, <=500 field 11); **REVIEW 11 OPENS AT RUN 90**, 32-run review at run 97; G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-57`): REVIEW 8 #11 (runs 82..89, script-measured) + `#/support-ops` UI & Chromium (open 390 px per role) + `docs/SUPPORT-OPERATIONS.md` + SAA-09 rows + close `AD-57` at L3 (split close to run 91 if needed); then AD-60, AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 88 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r89-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
