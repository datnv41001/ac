"""Run 90, the memory note: update the compact state bullet, history/order lines, and MEMORY.md index pointer.
Usage: r90_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <fix commit> <item commit> <commit below it> [--write]"""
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
HEAD, FIX, CODE, PREV = sys.argv[6:10]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 89 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-4", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, FIX, CODE, PREV] and HEAD == backup, (last, HEAD, FIX, CODE, PREV, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", HEAD).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)
ITEMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
ITEM_FILES, ITEM_ADDED, ITEM_REMOVED = len(ITEMSTAT), sum(int(row[0]) for row in ITEMSTAT), sum(int(row[1]) for row in ITEMSTAT)
assert FILES == 3 and ITEM_FILES == 7 and git("show", "--name-only", "--format=", FIX).split() == ["tests/test_webhooks.py"]

COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (90, 17, 0, 24) and FAILED == 1 and FACTS["tally_delta"] == 2
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0), FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
D, D1, D2, SH, JR = FACTS["default"], FACTS["default_first"], FACTS["default_second"], FACTS["shots"], FACTS["journey"]["runs"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = FACTS["collected"], D["passed"], D["skipped"], D["subtests"]
SECONDS = D["seconds"].replace(".", ",")
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-57d-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r90").is_dir()
SPOT = (W / "evidence" / "AD-57" / "spotcheck-90.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-57d`, item `AD-57`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes), {FACTS['gap']} minutes after run 89; app reported `enabled: 1 | status: active` at pre-lock. "
    f"ITEM IN_PROGRESS: `AD-57` — PART ONE (`7ec5e98`), PART TWO (`5058d5b`) and PART THREE UI (`{CODE}`, {ITEM_FILES} files, +{ITEM_ADDED}/-{ITEM_REMOVED}: `#/support-ops` = help center, support tickets, feature flags; `app/static/support-ops.{{js,css}}`, wiring in `index.html`/`app.js`/`screens.js`/`design-system.css`; records `{HEAD}`, {FILES} files incl. lessons, +{ADDED}/-{REMOVED}) ALL CODE COMPLETE; still owed: `docs/SUPPORT-OPERATIONS.md`, SAA-09 rows, close at L3. "
    f"JOURNEY `tests/browser_support_ops.py`: final 2 passed, {SH['shots']} screenshots (`$W/evidence/AD-57/browser-support-ops/`), min contrast {SH['ratio']}; it took {JR['journey_runs']} runs before the commit — {JR['page_failures']} page-side defects (ticket for nobody invisible to the client → optional customer select; that select carried `required`; empty action block on closed cards; a `replace_all` of mine broke the article card; flags tab hidden from viewer/editor although the server lets them read) and {JR['test_failures']} test-side errors. "
    f"DEFAULT SUITE: run 1 on `{CODE}` was RED — {D1[0]} failed / {D1[1]} passed / {D1[2]} skipped: `tests/test_webhooks.py` window test sends `int(time.time()) + 301` and the receiver compares a fractional clock, so the stamp is accepted whenever the check crosses the next whole second; probe `$W/tmp/r90_probe_window.py` (pinned receiver clock: 401 before the next second, 201 from it); test-only fix `{FIX}` pins the receiver clock (`standing_clock`, `monkeypatch.context`); `tests/test_webhooks.py` PG lab {FACTS['webhooks_lab'][1]} passed / {FACTS['webhooks_lab'][2]} skipped; run 2 on `{FIX}` with `-rfEs` {D2[1]} passed / {D2[2]} skipped (pytest prints the subtest count ONLY in `-q` mode); run 3 on `{FIX}` (clean tree, the ledger's section-5 command `env -u AMC_TEST_PG … -q -p no:cacheprovider`): {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests ({SECONDS} s), floor unchanged. Fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) unchanged. "
    f"REVIEW 8 #11 WRITTEN (window runs 82..89, {FACTS['review_facts']['minutes_total']} min, {FACTS['review_facts']['productive_runs']} productive runs; review-8 counter reset to 0; caps measured between consecutive ledger commits: run 82's own field-11 growth 692 exceeded 500 before the rule applied from run 83). "
    f"NEXT (run {NEXT}, lock `AD-57`): write `docs/SUPPORT-OPERATIONS.md` (5-section template of `docs/PR16-ONBOARDING.md`), SAA-09 rows in `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md` (model: AGY-03 rows of run 86, `$W/tmp/r86.py`), cross-check field 10 by command, write «Thách thức dành cho người phản biện» (flags are a stored per-tenant config no product code reads yet; assignee picker has no member-list API; full PG suite last at `3f627c5`; ledger read by a read-only subagent), close `AD-57` at L3 in lab (sheet → archive E, DONE 23). "
    "Enforce review-10 caps (<=700 field 10, <=500 field 11 per run; field 11 hit 531 this run and was trimmed). "
    f"After AD-57: AD-60, AD-59, AD-61; REVIEW 8 #12 at run 98; 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED-OWNER {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 89 (", f"removed after run {FACTS['run']} (").replace("memory-before-r89/", "memory-before-r90/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: AD-57 PART ONE (`7ec5e98`) & PART TWO (`5058d5b`) & PART THREE UI (`{CODE}` `#/support-ops`, journey 2 passed, records `{HEAD}`; test-only fix `{FIX}`) CODE COMPLETE; "
         f"run {NEXT} takes the lock with `AD-57` and closes the item: `docs/SUPPORT-OPERATIONS.md`, SAA-09 rows, field-10 cross-check, «Thách thức dành cho người phản biện», L3 in lab (model `$W/tmp/r86.py`); "
         "after AD-57: AD-60, AD-59, AD-61; REVIEW 8 #12 at run 98, 32-run review at run 97; schedule active (`enabled: 1`), never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 89 (")]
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
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-57 IN_PROGRESS — PART ONE (`7ec5e98`) & PART TWO (`5058d5b`) & PART THREE UI (`{CODE}` `#/support-ops`, journey 2 passed, records `{HEAD}`; test-only fix `{FIX}`: webhook window test now pins the receiver clock) CODE COMPLETE; "
    f"default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on `{FIX}` (unchanged; run 1 on `{CODE}` was red by that flaky test); fingerprint `{FACTS['fingerprint']}` unchanged; "
    f"REVIEW 8 #11 WRITTEN at run 90 (counter reset), **REVIEW 8 #12 AT RUN 98**, 32-run review at run 97; review-10 caps active (<=700 field 10, <=500 field 11); G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-57`): `docs/SUPPORT-OPERATIONS.md` + SAA-09 rows + field-10 cross-check + «Thách thức dành cho người phản biện» + close `AD-57` at L3; then AD-60, AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 89 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r90-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
