"""Run 85, the memory note: update the compact state bullet, history/order lines, and MEMORY.md index pointer.
Usage: r85_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 84 ("), current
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
assert FILES == 3 and ITEM_FILES == 10

COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (85, 12, 3, 19) and FAILED == 1
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"]["OPEN"], FACTS["items"]["tally"]["IN_PROGRESS"], FACTS["items"]["tally"]["BLOCKED-OWNER"])
D = FACTS["default"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = FACTS["collected"], D["passed"], D["skipped"], D["subtests"]
SECONDS = D["seconds"].replace(".", ",")
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-58f-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r85").is_dir()
SPOT = (W / "evidence" / "AD-58" / "spotcheck-85.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-58f`, item `AD-58`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 84 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (twelfth run in a row, runs 74..85): report to owner every run, never create a schedule. "
    f"ITEM IN_PROGRESS: AD-58 (AGY-03 beyond its acceptance signal) — PART ONE COMPLETE (`4b4d231`, `32daaa7`, `46a3240`, `b6b84ef`) and PART TWO CODE COMPLETE (`{CODE}`, {ITEM_FILES} files, +{ITEM_ADDED}/-{ITEM_REMOVED}), records `{HEAD}` ({FILES} files, +{ADDED}/-{REMOVED}). "
    "WHAT RUN 85 DID: (1) Extended AD-58 sheet fields 6, 8 and 10 BEFORE writing code (`r85_sheet.py`, keeping the four owner questions open) + archive part B decision. "
    "(2) Implemented commercial contracts from signed effective SOWs + numbered annexes + deterministic printable view: forward migration `migrations/quotes/003_contracts.sql` (`commercial_contracts`, `commercial_annexes`, RLS with `sent_at IS NOT NULL` from the start, triggers `contract_step` & `annex_step`, `amc_acl.quote_versions=[1, 2, 3]`), `app/contract_models.py` (7 SQLite guards), `app/contracts.py` (11 routes, policy `commercial-contract-annex/1`), `tests/test_body_identifier_inventory.py` pin (`POST .../contracts`), and `tests/test_contracts.py` (7 functions, 12 collected, red-first). "
    "(3) PostgreSQL lab caught TWO real bugs that were fixed before commit: missing `wanted = 'nobody'` in `contract_step()`/`annex_step()` (carry note for run 86: check `quote_step()` in `001_catalog.sql` too!) and parent `FOR UPDATE` in `create_annex` blocking concurrent child `INSERT` via FK `FOR KEY SHARE`. "
    f"TESTS: `test_contracts.py` SQLite 6/6, PostgreSQL lab 12/12; `test_quotes.py` + `test_commercial.py` lab 24/24; 4/4 mutations killed on lab (`r85_mutate.py`); widths 26 cols / 0 narrow; inventory 1 passed; default suite on `{CODE}` {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests ({SECONDS} s, floor +6/+6); ruff passed; fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys, 3 appends) recorded before lab migrate (`quote_versions=[1, 2, 3]`); lesson 136. "
    f"NEXT (run {NEXT}, lock `AD-58`): FINISH & CLOSE AD-58 at L3 in lab: "
    "(1) UI for contracts & annexes (`app/static`) + Chromium journey (1440/820/390 px, light/dark, keyboard; import `client` from `tests/browser_c3_content_gate.py`; open 390 px screenshots per role before commit); "
    "(2) check `quote_step()` in `001_catalog.sql` for missing `wanted = 'nobody'` (if confirmed red-first, fix via forward migration v4); "
    "(3) part-two docs + update AGY-03 rows in `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md`, walk field 10 criteria, write «Thách thức dành cho người phản biện», close AD-58 at L3 in lab (move sheet to archive part E). "
    "Enforce review-10 caps (<=700 field 10, <=500 field 11 per run; cross-check fields 10/11 against tests by command; only claim defects after a red run on old code). "
    f"After AD-58: AD-57, AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 84 (", f"removed after run {FACTS['run']} (").replace("memory-before-r84/", "memory-before-r85/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: run {NEXT} takes the lock with `AD-58` (IN_PROGRESS: part one complete at `4b4d231`/`32daaa7`/`46a3240`/`b6b84ef`, part two code at `{CODE}`, records `{HEAD}`), "
         "builds part-two UI (contracts & annexes) + Chromium journey (1440/820/390 px, light/dark, keyboard, open 390 px screenshots per role), checks `quote_step()` `wanted = 'nobody'` in `001_catalog.sql` (v4 forward migration if red-first confirms), writes part-two docs + updates AGY-03 rows in `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md`, walks field 10 criteria, writes «Thách thức dành cho người phản biện», and closes `AD-58` at L3 in lab (move sheet to archive part E; keep review-10 caps); "
         "after AD-58: AD-57, AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97; report schedule paused if still shown, never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 84 (")]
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
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-58 IN_PROGRESS — PART ONE COMPLETE (`4b4d231`/`32daaa7`/`46a3240`/`b6b84ef`) + PART TWO CODE COMPLETE (`{CODE}` contracts from signed SOWs + numbered annexes + printable view, migration v3 `003_contracts.sql`, `app/contract_models.py`, `app/contracts.py`, inventory pin, records `{HEAD}`; `test_contracts.py` 6/6 SQLite & 12/12 lab, `test_quotes.py`+`test_commercial.py` 24/24 lab, 4/4 mutations killed, `quote_versions=[1, 2, 3]`, fingerprint `{FACTS['fingerprint']}` 203 keys); "
    f"schedule still reports PAUSED (`enabled: 0`) for twelfth run in a row (74..85, {FACTS['gap']} min gap) — report every run, never create a schedule; default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on `{CODE}` (+6/+6); "
    f"review 10 caps active (<=700 field 10, <=500 field 11); review 11 at run 90, 32-run review at run 97; G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-58`): PART TWO UI + Chromium (open 390 px per role), check `quote_step()` `wanted = 'nobody'` in `001_catalog.sql` (v4 if red-first), part-two docs + AGY-03 rows, «Thách thức», close AD-58 at L3 in lab; then AD-57, AD-60, AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 84 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r85-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
