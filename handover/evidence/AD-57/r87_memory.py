"""Run 87, the memory note: update the compact state bullet, history/order lines, and MEMORY.md index pointer.
Usage: r87_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 86 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-2", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
PREV = FACTS["prev"]
assert last == [HEAD, BELOW] and BELOW == PREV and HEAD == backup, (last, HEAD, BELOW, PREV, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", HEAD).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)
assert FILES == 2

COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (87, 12, 5, 21) and FAILED == 1
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0), FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-57a-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r87").is_dir()
SPOT = (W / "evidence" / "AD-57" / "spotcheck-87.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-57a`, item `AD-57`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 86 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (fourteenth run in a row, runs 74..87): report to owner every run, never create a schedule. "
    f"ITEM IN_PROGRESS: `AD-57` (SAA-09 beyond its acceptance signal in sandbox) — OPENED BY 15-FIELD SHEET BEFORE CODE (`{HEAD}`, {FILES} files, +{ADDED}/-{REMOVED}, no code changed, default-suite floor unchanged at 1171/729/442/43 on `424b4f4`). "
    "WHAT RUN 87 DID: (1) Inventoried SAA-09 charter lines and existing AD-06 support_desk baseline (`r87_inventory.py`: 8 routes, 3 tables, 7 RLS policies; 0 existing help-center/ticket/feature-flag routes or tables). "
    "(2) Opened `AD-57` 15-field sheet in ledger section 8 with 5 design decisions in archive part B and 3 sources in part C: Part One = Help Center (`support_articles` with `audience` and `published_at IS NOT NULL` in RLS) + Support Tickets (`support_tickets`, `support_ticket_replies` with `visibility = 'staff_only'` hidden in RLS, sequential `seq`, idempotent escalation to AD-06 incident via `request_key = 'ticket:' + ticket_id`); Part Two = Tenant Feature Flags (`support_feature_flags`, `support_feature_flag_events`, `admin`/`owner` only with mandatory `reason`, hidden 404 from `client_viewer`); forward-migrating `migrations/support_desk/` (`amc_acl.support_versions` v2 then v3, core schema stays 27); keeping live model config (XD-02), external connector OAuth/writes, real internal pricing, outbound alerts, and cross-tenant Platform Super Admin console owner-gated. "
    f"NEXT (run {NEXT}, lock `AD-57`): WRITE PART ONE CODE (`app/support_ops_models.py`, `app/support_ops.py`, `migrations/support_desk/002_help_tickets.sql` v2, `migrations/apply.py`, `migrations/support_contract.py`, `tests/test_support_ops.py` + `tests/test_support_desk.py` v2 gate + inventory pin): "
    "open new-table feedback memory BEFORE writing code, write red-first tests, check varchar widths, run inventory test alone, record runtime fingerprint BEFORE `auto_lab.py migrate`, write `IF wanted = 'nobody' OR (...)` in every state trigger, never hold parent `FOR UPDATE` on child/client write paths, run SQLite + PostgreSQL lab + mutations + ruff + default suite. "
    "Enforce review-10 caps (<=700 field 10, <=500 field 11 per run). "
    f"After AD-57: AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 86 (", f"removed after run {FACTS['run']} (").replace("memory-before-r86/", "memory-before-r87/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: AD-57 OPENED by 15-field sheet before code (`{HEAD}`, 5 decisions in archive B, 3 sources in archive C); "
         f"run {NEXT} takes the lock with `AD-57` and implements PART ONE code (Help Center `support_articles` + Support Tickets `support_tickets`/`support_ticket_replies` + idempotent escalation to AD-06 incident; forward migration `migrations/support_desk/002_help_tickets.sql` v2; open new-table feedback memory first, red-first tests, fingerprint before lab migrate, `wanted = 'nobody'` in triggers, no parent `FOR UPDATE` on child/client writes, mutations, ruff, default suite); "
         "then part-one UI + part-two feature flags + docs + close AD-57 at L3 in lab; after AD-57: AD-60, AD-59, AD-61; review 11 at run 90, 32-run review at run 97; report schedule paused if still shown, never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 86 (")]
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
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-57 IN_PROGRESS — OPENED BY 15-FIELD SHEET BEFORE CODE (records `{HEAD}`, 5 design decisions in Archive B, 3 sources in Archive C; Part One = Help Center + Support Tickets with idempotent escalation to AD-06 incident via `migrations/support_desk/002_help_tickets.sql` v2; Part Two = Tenant Feature Flags via `003_feature_flags.sql` v3; live model/connector/pricing/super-admin owner-gated); AD-58 CLOSED at L3 in lab (`424b4f4`/`b54fc51`); "
    f"schedule still reports PAUSED (`enabled: 0`) for fourteenth run in a row (74..87, {FACTS['gap']} min gap) — report every run, never create a schedule; default-suite floor unchanged: 1171 collected / 729 passed / 442 skipped / 43 subtests on `424b4f4`; "
    f"review 10 caps active (<=700 field 10, <=500 field 11); review 11 at run 90, 32-run review at run 97; G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-57`): PART ONE CODE (open new-table feedback memory first; red-first `tests/test_support_ops.py`, `002_help_tickets.sql` v2, `app/support_ops_models.py`, `app/support_ops.py`, inventory pin, widths, fingerprint before lab migrate, lab tests, mutations, ruff, default suite); then UI + Part Two feature flags + docs + close at L3; then AD-60, AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 86 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r87-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
