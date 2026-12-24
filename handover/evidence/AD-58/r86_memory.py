"""Run 86, the memory note: update the compact state bullet, history/order lines, and MEMORY.md index pointer.
Usage: r86_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 85 ("), current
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
assert FILES == 3 and ITEM_FILES == 17

COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (86, 12, 4, 20) and FAILED == 1
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0), FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
D = FACTS["default"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = FACTS["collected"], D["passed"], D["skipped"], D["subtests"]
SECONDS = D["seconds"].replace(".", ",")
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-58g-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r86").is_dir()
SPOT = (W / "evidence" / "AD-58" / "spotcheck-86.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-58g`, item `AD-58`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 85 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (thirteenth run in a row, runs 74..86): report to owner every run, never create a schedule. "
    f"CLOSED AT L3 IN LAB: `AD-58` (AGY-03 beyond its acceptance signal in sandbox — service catalog, quotes, client orders to SOW, commercial contracts from signed SOWs, numbered annexes, deterministic printable view; commits `4b4d231`, `32daaa7`, `46a3240`, `b6b84ef`, `2882088`, `{CODE}` [{ITEM_FILES} files, +{ITEM_ADDED}/-{ITEM_REMOVED}], records `{HEAD}` [{FILES} files, +{ADDED}/-{REMOVED}]; sheet + «Kết quả» + «Thách thức dành cho người phản biện» moved to Archive part E). "
    "WHAT RUN 86 DID: (1) Confirmed and fixed a REAL raw-SQL bug in `amc_acl.quote_step()` (`001_catalog.sql`): red-first PostgreSQL lab test (`AD-58g-quote-step-red-lab.log`) proved `UPDATE quotes SET state='draft'` on an `ordered` quote returned `None` instead of `42501` because `wanted = 'nobody'` was omitted; fixed via forward migration `migrations/quotes/004_quote_step_nobody.sql` (`amc_acl.quote_versions=[1, 2, 3, 4]`, `apply.py`, `quotes_contract.py`), fingerprint recorded BEFORE `auto_lab.py migrate`. "
    "(2) Built part-two UI `#/contracts` (`app/static/contract-desk.{js,css}` + 5 static wiring files) and Chromium journey `tests/browser_contracts.py` (red-first `AD-58g-browser-red.log`): staff draft from signed SOW, edit draft by digest, send, add/withdraw annexes, terminate, open printable; client sees only own sent contracts (`sent_at IS NOT NULL`), signs contract & annex by digest, opens printable merging signed annexes; viewer/other-client/other-tenant isolated; 5/5 passed with `browser_quotes.py` + `browser_commercial.py` (18 screenshots 1440/820/390 light/dark, min contrast " + f"{FACTS['min_light']:.3f}/{FACTS['min_dark']:.3f}" + ", inspected 390 px per role before commit). "
    "(3) Updated `docs/COMMERCIAL-QUOTES.md` (full parts 1 & 2, L3 in lab) and AGY-03 rows in `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md`, keeping acceptance counters untouched and the four owner questions open. "
    f"TESTS: `test_quotes.py` + `test_contracts.py` SQLite 13/13, PostgreSQL lab 26/26; Chromium journeys 5/5; default suite on clean `{CODE}` {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests ({SECONDS} s, floor unchanged); ruff passed; fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) recorded before lab migrate (`quote_versions=[1, 2, 3, 4]`); lesson 137. "
    f"NEXT (run {NEXT}, lock `AD-57`): No IN_PROGRESS item; open `AD-57` (SAA-09 beyond its acceptance signal in sandbox: help center, feature flag, model config, connector, internal pricing — split cleanly into sandbox-safe parts, no secrets/external writes) with a 15-field sheet in ledger section 8 BEFORE writing code + design decisions in archive part B (model `r80.py`/`r76.py`). "
    "Enforce review-10 caps (<=700 field 10, <=500 field 11 per run; cross-check fields 10/11 against tests by command; only claim defects after a red run on old code). "
    f"After AD-57: AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 85 (", f"removed after run {FACTS['run']} (").replace("memory-before-r85/", "memory-before-r86/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: AD-58 CLOSED at L3 in lab (`{CODE}`, records `{HEAD}`, sheet in Archive E); "
         f"run {NEXT} takes the lock with `AD-57` (SAA-09 beyond its acceptance signal in sandbox) and opens it with a 15-field sheet in section 8 BEFORE writing code + archive part B design decisions (model `r80.py`/`r76.py`; keep review-10 caps <=700 field 10, <=500 field 11); "
         "after AD-57: AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97; report schedule paused if still shown, never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 85 (")]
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
kept_pointer = re.sub(r"items \d+, DONE \d+", f"items {ITEMS[0]}, DONE {ITEMS[1]}", kept_pointer)
POINTER = (
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-58 CLOSED AT L3 IN LAB (`4b4d231`/`32daaa7`/`46a3240`/`b6b84ef`/`2882088`/`{CODE}`, records `{HEAD}`, sheet moved to Archive E; `#/contracts` UI + `browser_contracts.py` 5/5 journeys, `004_quote_step_nobody.sql` v4 trigger fix, `test_quotes.py`+`test_contracts.py` 13/13 SQLite & 26/26 lab, `docs/COMMERCIAL-QUOTES.md` + AGY-03 rows, `quote_versions=[1, 2, 3, 4]`, fingerprint `{FACTS['fingerprint']}` 204 keys); "
    f"schedule still reports PAUSED (`enabled: 0`) for thirteenth run in a row (74..86, {FACTS['gap']} min gap) — report every run, never create a schedule; default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on clean `{CODE}` (unchanged); "
    f"review 10 caps active (<=700 field 10, <=500 field 11); review 11 at run 90, 32-run review at run 97; G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-57`): no IN_PROGRESS item — open `AD-57` (SAA-09 beyond acceptance signal in sandbox) by 15-field sheet in section 8 before code + archive part B decisions; then AD-60, AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 85 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r86-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
