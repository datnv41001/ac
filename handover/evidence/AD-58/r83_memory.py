"""Run 83, the memory note: update the compact state bullet, history/order lines, and MEMORY.md index pointer.
Usage: r83_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 82 ("), current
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
assert FILES == 3 and ITEM_FILES == 8

COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (83, 12, 1, 17) and FAILED == 1
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"]["OPEN"], FACTS["items"]["tally"]["IN_PROGRESS"], FACTS["items"]["tally"]["BLOCKED-OWNER"])
assert ITEMS == (62, 21, 37, 1, 3)
D, N = FACTS["default"], FACTS["review"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = FACTS["collected"], D["passed"], D["skipped"], D["subtests"]
SECONDS = D["seconds"].replace(".", ",")
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-58d-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r83").is_dir()
SPOT = (W / "evidence" / "AD-58" / "spotcheck-83.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-58d`, item `AD-58`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 82 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (tenth run in a row, runs 74..83), so runs do arrive: report to owner every run, never create a schedule. "
    f"ITEM IN_PROGRESS: AD-58 (part one of AGY-03 beyond its acceptance signal) — CODE (`4b4d231`), RIVAL TESTS & TWO FIXES (`32daaa7`), AND PART-ONE PAGE `#/quotes` (`{CODE}`, {ITEM_FILES} files, +{ITEM_ADDED}/-{ITEM_REMOVED}: `app/static/quote-desk.js`, `quote-desk.css`, `index.html`, `app.js`, `screens.js`, `design-system.css`, `interface-icons.svg`, `tests/browser_quotes.py`), records `{HEAD}` ({FILES} files, +{ADDED}/-{REMOVED}). "
    "WHAT RUN 83 BUILT AND VERIFIED: dedicated `#quote-desk` screen (`#/quotes`, `.quotes-nav`, leaving AD-07's `#commercial-desk` untouched and using a callback for «Mở hợp đồng phạm vi công việc» so `[data-route=\"commercial\"]` stays unique). "
    "Staff (editor+) create/edit service catalog items, create/edit/send/withdraw quotes, write SOW from an order and navigate to `#/commercial`; staff `viewer` reads only; `client_viewer` has no catalog section (never calls `/service-items`), declines or orders by digest + optional PO reference. "
    f"Chromium ({FACTS['browser']}) journey (`tests/browser_quotes.py` + `tests/browser_commercial.py`): 3 passed on committed tree `{CODE}` ({FACTS['journeys']['committed'][4]} s), 18 screenshots at 1440/820/390 px light & dark, {FACTS['samples']} text samples, min contrast {FACTS['ratio']}, 0 contrast failures, 0 running motion, 0 horizontal overflow; step timings create {FACTS['steps']['create_quote_ms']} ms / send {FACTS['steps']['send_quote_ms']} ms / order {FACTS['steps']['client_order_ms']} ms / SOW {FACTS['steps']['order_to_sow_ms']} ms. "
    "VISUAL INSPECTION FINDING (opened 390 px screenshots before commit; lesson 134): on `client-sent-390-dark.png`, a draft quote withdrawn before ever being sent (`sent_at IS NULL`, `state == 'withdrawn'`) appeared in the client contact's list because `app/quotes.py:115` and RLS filter `state != 'draft'` without requiring `sent_at IS NOT NULL` — logged for red-first fix in run 84 before closing AD-58. "
    f"TESTS: default suite on `{CODE}` {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests ({SECONDS} s, floor unchanged); ruff passed; runtime lock `APPROVED` (no new fingerprint; `{FACTS['fingerprint']}`, {FACTS['fingerprint_count']} keys). "
    f"NEXT (run {NEXT}, lock `AD-58`): (1) fix the `sent_at IS NOT NULL` visibility filter for `client_viewer` in `app/quotes.py` and PostgreSQL RLS (red-first test on SQLite + lab; record fingerprint before lab migrate); (2) write part-one doc (`docs/COMMERCIAL-QUOTES.md`, `docs/PR16-ONBOARDING.md` structure, state L level and gaps); (3) contract & annex (extend sheet before code; keep owner questions open); (4) walk field 10 criteria, «Thách thức dành cho người phản biện», close at L3 in lab. "
    "Enforce review-10 caps (<=700 chars field 10, <=500 chars field 11 per run; cross-check fields 10/11 against tests by command; only claim defects after a red run on old code). "
    f"After AD-58: AD-57, AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 82 (", f"removed after run {FACTS['run']} (").replace("memory-before-r82/", "memory-before-r83/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: run {NEXT} takes the lock with `AD-58` (IN_PROGRESS: code `4b4d231`, rival tests `32daaa7`, page `#/quotes` `{CODE}`, records `{HEAD}`), "
         "(1) fixes `client_viewer` visibility so a draft withdrawn before ever being sent (`sent_at IS NULL`) is hidden (red-first test on SQLite + PostgreSQL lab; record fingerprint before lab migrate), "
         "(2) writes part-one doc (`docs/PR16-ONBOARDING.md` structure), (3) extends sheet before code for contract & annex, (4) closes AD-58 at L3 in lab (keep review-10 caps: <=700 field 10, <=500 field 11); "
         "after AD-58: AD-57, AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97; report schedule paused if still shown, never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 82 (")]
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
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-58 IN_PROGRESS — part one code (`4b4d231`), rival tests (`32daaa7`) AND `#/quotes` page (`{CODE}`, records `{HEAD}`: Chromium 3/3 passed with `browser_commercial.py`, 18 screenshots at 1440/820/390 px light/dark, min contrast {FACTS['ratio']}; visual check of 390 px screenshot found withdrawn-before-sent drafts leak to `client_viewer` because `visible()`/RLS lack `sent_at IS NOT NULL` — fix in run 84); "
    f"schedule still reports PAUSED (`enabled: 0`) for tenth run in a row (74..83, {FACTS['gap']} min gap) — report every run, never create a schedule; default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on `{CODE}` (unchanged); "
    f"review 10 caps active (<=700 field 10, <=500 field 11); review 11 at run 90, 32-run review at run 97; G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-58`): fix `sent_at IS NOT NULL` filter (SQLite + lab RLS), write part-one doc, then contract & annex, then close at L3; then AD-57, AD-60, AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 82 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r83-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
