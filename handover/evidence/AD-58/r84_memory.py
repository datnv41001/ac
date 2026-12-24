"""Run 84, the memory note: update the compact state bullet, history/order lines, and MEMORY.md index pointer.
Usage: r84_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 83 ("), current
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
assert COUNTS == (84, 12, 2, 18) and FAILED == 1
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"]["OPEN"], FACTS["items"]["tally"]["IN_PROGRESS"], FACTS["items"]["tally"]["BLOCKED-OWNER"])
D = FACTS["default"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = FACTS["collected"], D["passed"], D["skipped"], D["subtests"]
SECONDS = D["seconds"].replace(".", ",")
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-58e-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r84").is_dir()
SPOT = (W / "evidence" / "AD-58" / "spotcheck-84.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-58e`, item `AD-58`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 83 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (eleventh run in a row, runs 74..84): report to owner every run, never create a schedule. "
    f"ITEM IN_PROGRESS: AD-58 (part one of AGY-03 beyond its acceptance signal) — PART ONE COMPLETE: code (`4b4d231`), rival tests & two fixes (`32daaa7`), page `#/quotes` (`46a3240`), and `sent_at` visibility fix + quotes migration v2 RLS + part-one doc `docs/COMMERCIAL-QUOTES.md` (`{CODE}`, {ITEM_FILES} files, +{ITEM_ADDED}/-{ITEM_REMOVED}), records `{HEAD}` ({FILES} files, +{ADDED}/-{REMOVED}). "
    "WHAT RUN 84 DID: (1) Fixed the visual-inspection finding from run 83: a draft quote withdrawn before ever being sent (`sent_at IS NULL`) now stays hidden from `client_viewer` in both `app/quotes.py` (`visible()`) and PostgreSQL RLS via forward migration `migrations/quotes/002_withdrawn_draft_hidden.sql` (`amc_acl.quote_versions` at `[1, 2]`, `apply.py` + `quotes_contract.py` updated), while a sent-then-withdrawn quote remains visible and refuses orders (409). "
    "Red-first regression test failed on old code (SQLite 1 failed, PostgreSQL lab 2 failed); after fix `tests/test_quotes.py` (8 functions, 14 collected) passed SQLite 7/7 and PostgreSQL lab 14/14; `tests/browser_quotes.py` + `tests/browser_commercial.py` passed 3/3 (opened `client-sent-390-dark-r84.png`: withdrawn draft gone). "
    "(2) Wrote `docs/COMMERCIAL-QUOTES.md` (76 lines, 5 sections matching `docs/PR16-ONBOARDING.md`, stating AD-58 remains `IN_PROGRESS` and listing the four owner questions). "
    f"TESTS: default suite on `{CODE}` {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests ({SECONDS} s, floor +1/+1); ruff passed; fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) recorded before lab migrate (`quote_versions=[1, 2]`); lesson 135 (use forward migrations for RLS tightening, never edit applied 001). "
    f"NEXT (run {NEXT}, lock `AD-58`): PART TWO (contract and annex in sandbox): (1) extend AD-58 sheet fields 6, 8 and 10 BEFORE writing code (keep the four owner questions open, never self-decide) + design decisions in archive part B; "
    "(2) open new-table feedback memory, write red-first tests (cross-tenant/client IDOR, identifier inventory if POST has IDs, rival-insertion per `except`), migration (fingerprint before lab migrate), API; "
    "(3) UI + Chromium journey (1440/820/390 px, light/dark, keyboard; import `client` from `tests/browser_c3_content_gate.py`; open 390 px screenshots per role before commit); "
    "(4) docs + AGY-03 rows in `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md`, walk field 10 criteria, «Thách thức dành cho người phản biện», close AD-58 at L3 in lab. "
    "Enforce review-10 caps (<=700 field 10, <=500 field 11 per run; cross-check fields 10/11 against tests by command; only claim defects after a red run on old code). "
    f"After AD-58: AD-57, AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 83 (", f"removed after run {FACTS['run']} (").replace("memory-before-r83/", "memory-before-r84/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: run {NEXT} takes the lock with `AD-58` (IN_PROGRESS: part one complete at `4b4d231`/`32daaa7`/`46a3240`/`{CODE}`, records `{HEAD}`), "
         "opens PART TWO (contract & annex in sandbox): extends AD-58 sheet fields 6/8/10 before code + archive part B decisions (keep owner questions open), then red-first tests + migration (fingerprint before lab migrate) + API, then UI + Chromium journey, then docs + AGY-03 status/traceability rows + close at L3 in lab (keep review-10 caps: <=700 field 10, <=500 field 11); "
         "after AD-58: AD-57, AD-60, AD-59 (review 10; G-10 awaits owner), then AD-61; review 11 at run 90, 32-run review at run 97; report schedule paused if still shown, never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 83 (")]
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
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-58 IN_PROGRESS — PART ONE COMPLETE (`4b4d231` code, `32daaa7` rival tests, `46a3240` `#/quotes` page, `{CODE}` `sent_at` visibility fix + quotes migration v2 RLS `002_withdrawn_draft_hidden.sql` + `docs/COMMERCIAL-QUOTES.md`, records `{HEAD}`; `test_quotes.py` 7/7 SQLite & 14/14 lab, journeys 3/3, `quote_versions=[1, 2]`, fingerprint `{FACTS['fingerprint']}` 200 keys); "
    f"schedule still reports PAUSED (`enabled: 0`) for eleventh run in a row (74..84, {FACTS['gap']} min gap) — report every run, never create a schedule; default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on `{CODE}` (+1/+1); "
    f"review 10 caps active (<=700 field 10, <=500 field 11); review 11 at run 90, 32-run review at run 97; G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-58`): PART TWO (contract & annex) — extend sheet fields 6/8/10 before code + archive part B decisions, then red-first tests/migration/API, then UI/Chromium, then docs + close at L3 in lab; then AD-57, AD-60, AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 10, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 83 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r84-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
