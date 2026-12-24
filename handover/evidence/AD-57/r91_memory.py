"""Run 91, the memory note: update the compact state bullet, history/order lines, add the lab-branch command line, and the
MEMORY.md index pointer.
Usage: r91_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <doc fix commit> <item commit> <commit below it> [--write]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, DOCFIX, CODE, PREV = sys.argv[6:10]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 90 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-4", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, DOCFIX, CODE, PREV] and HEAD == backup, (last, HEAD, DOCFIX, CODE, PREV, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", HEAD).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)
ITEMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
ITEM_FILES = len(ITEMSTAT)
assert FILES == 3 and ITEM_FILES == 3 and git("show", "--name-only", "--format=", DOCFIX).split() == ["docs/SUPPORT-OPERATIONS.md"]

COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (FACTS["run"], 17, 1, 25) and FAILED == 1 and FACTS["tally_delta"] == 0
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0), FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
SQL, LAB, JOUR, DESK, FL = FACTS["sqlite"], FACTS["lab"], FACTS["journey"], FACTS["journey_desk"], FACTS["floor"]
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-57e-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r91").is_dir()
SPOT = (W / "evidence" / "AD-57" / "spotcheck-91.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1

CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-57e`, item `AD-57`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes), {FACTS['gap']} minutes after run 90; app reported `enabled: 1 | status: active` at pre-lock; no BUSY activation arrived. "
    f"AD-57 CLOSED AT L3 IN LAB by a documents-only run: `docs/SUPPORT-OPERATIONS.md` ({FACTS['doc_sections']} sections of `docs/PR16-ONBOARDING.md`), SAA-09 rows in `docs/IMPLEMENTATION_STATUS.md` and `docs/PR9-TRACEABILITY.md` (`{CODE}`, {ITEM_FILES} files); wording fix `{DOCFIX}` (two version-list forms written by hand were wrong; `$W/tmp/r91_docnames.py` then matched {FACTS['names'][0]}/{FACTS['names'][1]} backticked names against the repo); records `{HEAD}` (ledger, archive, lessons; sheet moved to archive part E with «Kết quả» and «Thách thức dành cho người phản biện», lesson 140; model `$W/tmp/r91.py`). "
    f"CHECKS AT CLOSE: field-10 criteria cross-checked by command `$W/tmp/r91_crosscheck.py` ({FACTS['cross'][0]}/{FACTS['cross'][1]}); re-run on the documents-only tree: three support files SQLite {SQL[1]} passed / {SQL[2]} skipped, PostgreSQL lab {LAB[1]} passed; journeys `browser_support_ops.py` {JOUR[1]} passed, `browser_support_desk.py` {DESK[1]} passed; ruff clean; default suite NOT re-run because `git diff --quiet {FACTS['floor_commit']} HEAD -- app tests migrations catalog scripts …` is empty (floor {FL[0]}/{FL[1]}/{FL[2]}/{FL[3]} measured at run 90). "
    f"Fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) unchanged. "
    f"NEXT (run {NEXT}, lock `AD-60`): open AD-60 (MKT-14 outside the acceptance signal: KOL research and choice, media list, press release, outreach letter, scope check, contracts/pricing, event logistics, measurement; connect the brief's hand-off) by a 15-field sheet in section 8 BEFORE code with design decisions in archive part B (model `$W/tmp/r87.py`, `$W/tmp/r80.py`; field 4 leads to `docs/PRODUCT_SPEC_V1.md` line 121 (MKT-14), `docs/AMC-WORK-BREAKDOWN.md`, sheet AD-09 in archive part E; no real KOL, press or spend). "
    f"After AD-60: AD-59, then AD-61; REVIEW 8 #12 at run 98; 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED-OWNER {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
HISTORY = old_history.replace("removed after run 90 (", f"removed after run {FACTS['run']} (").replace("memory-before-r90/", "memory-before-r91/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: AD-57 CLOSED at L3 in lab (`{CODE}` + `{DOCFIX}`: module document and SAA-09 rows; records `{HEAD}`); "
         f"run {NEXT} takes the lock with `AD-60` and opens it by a 15-field sheet before code (model `$W/tmp/r87.py`/`r80.py`); "
         "after AD-60: AD-59, AD-61; REVIEW 8 #12 at run 98, 32-run review at run 97; schedule active (`enabled: 1`), never create a schedule")
LABLINE = ("- Lab branch of selected files (used in run 91, read-only on the repo): run pytest in a subshell that sources the env file with its stderr discarded and never prints it — "
           "`( cd \"$R\"; set -a; . \"$ENVFILE\" 2>/dev/null; rc=$?; set +a; [ $rc -eq 0 ] || exit 9; env AMC_TEST_PG=1 PYTEST_ADDOPTS=--tb=short \"$PY\" -m pytest <files> -q -p no:cacheprovider )` "
           "→ `$W/logs/<label>-lab.log`; the fixture (`tests/agency_fixtures.py`) skips unless `AMC_TEST_PG=1`, `postgres_api()` asserts the engine is PostgreSQL on localhost with a database starting `amc_test`; "
           "`AMC_TEST_PG` alone is not enough: `DATABASE_URL` has to come from the env file. Head every test log with `tree <sha> uncommitted=<n>` and end it with `pytest exit=$?` and an `ended` line.")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 90 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER, LABLINE] + kept[at[0] + 1:]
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
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-57 CLOSED at L3 in lab by a documents-only run (`{CODE}` + `{DOCFIX}`: `docs/SUPPORT-OPERATIONS.md` + SAA-09 rows; records `{HEAD}`; sheet in archive E, lesson 140); "
    f"default-suite floor unchanged: {FL[0]} collected / {FL[1]} passed / {FL[2]} skipped / {FL[3]} subtests on `{FACTS['floor_commit']}` (NOT re-run in run 91: code identical since that commit); fingerprint `{FACTS['fingerprint']}` unchanged; "
    f"**REVIEW 8 #12 AT RUN 98**, 32-run review at run 97; review-10 caps active (<=700 field 10, <=500 field 11); G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-60`): open AD-60 by a 15-field sheet BEFORE code (model `r87.py`/`r80.py`); then AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 90 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r91-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars")
