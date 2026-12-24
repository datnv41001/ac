"""Run 88, the memory note: update the compact state bullet, history/order lines, and MEMORY.md index pointer.
Usage: r88_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 87 ("), current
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
assert COUNTS == (88, 15, 6, 22) and FAILED == 1
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0), FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
D = FACTS["default"]
COLLECTED, PASSED, SKIPPED = FACTS["collected"], D["passed"], D["skipped"]
SECONDS = D["seconds"].replace(".", ",")
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-57b-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r88").is_dir()
SPOT = (W / "evidence" / "AD-57" / "spotcheck-88.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-57b`, item `AD-57`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 87 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (fifteenth run in a row, runs 74..88): report to owner every run, never create a schedule. "
    f"ITEM IN_PROGRESS: `AD-57` (SAA-09 beyond acceptance signal in sandbox) — PART ONE CODE COMPLETE (`{CODE}`, {ITEM_FILES} files, +{ITEM_ADDED}/-{ITEM_REMOVED}; records `{HEAD}`, {FILES} files, +{ADDED}/-{REMOVED}). "
    "WHAT RUN 88 DID: Implemented Part One of AD-57 (Help Center `support_articles` + Support Tickets `support_tickets`/`support_ticket_replies` + idempotent escalation to AD-06 incident via `request_key = 'ticket:' + ticket_id`): "
    "red-first `tests/test_support_ops.py` (5 failed, 6 skipped) → forward migration `migrations/support_desk/002_help_tickets.sql` (`amc_acl.support_versions=[1, 2]`, RLS filtering `published_at IS NOT NULL AND audience='client_visible'` and `visibility='public'` for `client_viewer`, triggers with `IF wanted = 'nobody' OR (...)`), `migrations/apply.py`, `migrations/support_contract.py`, `app/support_ops_models.py` (8 SQLite guards), `app/support_ops.py` (13 routes, no parent `FOR UPDATE` on child/client write paths, `viewer` read-only matching `audit_append`), pinned 2 POST routes in `tests/test_body_identifier_inventory.py`, updated `tests/test_support_desk.py` v2 gate. "
    f"TESTS: 27 varchar widths SQL==ORM & 0 narrow (`r88_widths.py`); inventory 1 passed; `test_support_ops.py` + `test_support_desk.py` SQLite 9 passed / 10 skipped, PostgreSQL lab 19 passed (0 failed, 0 AD-06 regressions); 6/7 mutations killed + 1/7 held by transition clause (`r88_mutate.py`: 5/5 PG `except` branches + 1 SQLite filter killed, 1 SQLite guard held by transition clause); ruff passed; fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) recorded before lab migrate (`support_versions=[1, 2]`); default SQLite suite on clean `{CODE}`: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped ({SECONDS} s, floor +5/+6). "
    f"NEXT (run {NEXT}, lock `AD-57`): PART TWO CODE — Tenant Feature Flags (`support_feature_flags`, `support_feature_flag_events`; `003_feature_flags.sql` v3, `admin`/`owner` with mandatory `reason` + `expected_version`, `viewer`/`editor` read-only, `client_viewer` 404 & 0 RLS rows, append-only history, red-first `tests/test_support_flags.py`, widths, fingerprint before lab migrate, mutations, ruff, default suite); then run 90 opens with **review 8 #11** + `#/support-ops` UI & Chromium journeys + `docs/SUPPORT-OPERATIONS.md` + SAA-09 rows + close `AD-57` at L3 in lab. "
    "Enforce review-10 caps (<=700 field 10, <=500 field 11 per run). "
    f"After AD-57: AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 87 (", f"removed after run {FACTS['run']} (").replace("memory-before-r87/", "memory-before-r88/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: AD-57 PART ONE CODE COMPLETE (`{CODE}`, records `{HEAD}`, `support_versions=[1, 2]`, `test_support_ops`+`test_support_desk` 19/19 PG lab, 6/7 mutations killed + 1 held by transition clause); "
         f"run {NEXT} takes the lock with `AD-57` and implements PART TWO CODE (Tenant Feature Flags `support_feature_flags`/`support_feature_flag_events`, forward migration `003_feature_flags.sql` v3, red-first tests, widths, fingerprint before lab migrate, PG lab, mutations, ruff, default suite); "
         "run 90 opens with review 8 #11, then `#/support-ops` UI + Chromium + `docs/SUPPORT-OPERATIONS.md` + SAA-09 rows + close AD-57 at L3 in lab; after AD-57: AD-60, AD-59, AD-61; 32-run review at run 97; report schedule paused if still shown, never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 87 (")]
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
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-57 IN_PROGRESS — PART ONE CODE COMPLETE (`{CODE}` Help Center + Support Tickets + AD-06 escalation, migration v2 `002_help_tickets.sql`, `support_versions=[1, 2]`, `app/support_ops.py`, `app/support_ops_models.py`, inventory pin, records `{HEAD}`; `test_support_ops`+`test_support_desk` 9/10 SQLite & 19/19 lab, 6/7 mutations killed + 1 held by transition clause, 27 widths ok, fingerprint `{FACTS['fingerprint']}` 205 keys); "
    f"schedule still reports PAUSED (`enabled: 0`) for fifteenth run in a row (74..88, {FACTS['gap']} min gap) — report every run, never create a schedule; default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped on clean `{CODE}` (+5/+6); "
    f"review 10 caps active (<=700 field 10, <=500 field 11); review 11 at run 90, 32-run review at run 97; G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-57`): PART TWO CODE (Tenant Feature Flags `003_feature_flags.sql` v3, red-first `tests/test_support_flags.py`, widths, fingerprint before lab migrate, PG lab, mutations, ruff, default suite); then run 90 review 8 #11 + UI/docs + close AD-57 at L3; then AD-60, AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 87 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r88-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
