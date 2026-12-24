"""Run 73, the memory note. (1) One new compact state bullet replaces the bullet of run 72. (2) The order line and the history line
of the run before are removed and written again. (3) The index pointer moves to run 73. Numbers come from the closing facts, the
ledger rows, the lessons file, the labels file and Git.
Usage: r73_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <sheet commit> <previous records commit> [--write]"""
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
HEAD, BRIEF, PREV = sys.argv[6:9]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 72 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
# The three newest commits: the records of run 73, the sheet of AD-19, then the records of run 72.
assert last == [HEAD, BRIEF, PREV] and HEAD == backup and len({HEAD, BRIEF, PREV}) == 3, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (73, 12, 6, 7) == tuple(FACTS["counters"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters"][2], FAILED
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (61, 19, 38, 1, 3) and FACTS["items"]["total"] == ITEMS[0] and FACTS["items"]["done"] == ITEMS[1], ITEMS
assert re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-19"] and re.search(r"^\| AD-09 \|.*\| DONE \|$", LEDGER, re.M)
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (review_no, review_run, next_r32) == (9, 74, 97), (review_no, review_run, next_r32)
FR = FACTS["full_run"]
P, FA, SK, SU, WALL, EXIT = FR["counts"]["passed"], FR["counts"]["failed"], FR["counts"]["skipped"], FR["counts"]["subtests"], FR["wall_seconds"], FR["exit"]
FULL_CLOCK = int(re.search(r"(\d+) s theo đồng hồ", LEDGER).group(1))
assert FULL_CLOCK == WALL and not FR["new_failures"] and len(FR["failed"]) == 3, (FULL_CLOCK, WALL, FR["new_failures"], FR["failed"])
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and FACTS["run"] == 73, (LABELS, FACTS["run"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-19a-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"]
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 40 <= held <= 120, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
numbered = [line for line in lesson_rows if re.match(r"^\d+\. ", line)]
L1 = int(numbered[-1].split(".")[0])
assert L1 == 121 and [int(line.split(".")[0]) for line in numbered[-3:]] == [119, 120, 121] and "-rs" in numbered[-1], (L1, numbered[-1][:60])
NEXT = COUNTS[0] + 1
SECS = f"{float(FR['seconds']):.0f}"
STATE = (
    f"- Current state after run 73 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 73 (`AD-19a`, item `AD-19`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes, no stall): the four-module sandbox stage (AD-06 to AD-09) is ENDED — the default suite with `AMC_TEST_PG=1` ran on the PG lab on tree `{FR['tree']}` ({FR['started'][:5]} to {FR['ended'][:5]}): {P} passed, {FA} failed (the three known AD-44 tests, no new failure), {SK} skipped (each named by file and line because the suite ran with `-rs`), {SU} subtests, about {SECS} s by pytest, {WALL} s by the clock, exit {EXIT}; the stage report is in archive part A right above the M3 report (six criteria with evidence, what each module still lacks and why, cost, reviewer challenges); three items were opened for the parts outside the acceptance signals: AD-58 (AGY-03), AD-59 (SAA-05), AD-60 (MKT-14); AD-19 (threat model for the four modules) was opened with its 15-field sheet in ledger section 8 and is IN_PROGRESS — its own work (document, reading test, matrix rows) has NOT started. "
    f"Commits: `{BRIEF}` (sheet of AD-19), `{HEAD}` (records); local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]} (AD-19), BLOCKED {ITEMS[4]}. "
    f"Default floor unchanged (run 72, tree `652e8fa`: 710 passed, 420 skipped, 43 subtests, 1130 collected; not re-run in 73 because no code changed); runtime fingerprint `17de091a4f70` (193 fingerprints). "
    f"NEXT: run {NEXT} (lock item `AD-19`) OPENS WITH MANAGEMENT REVIEW 9 (archive part A, above review 8, model `$W/tmp/r66.py`; reset the counter «từ review 8» — the ledger fixes this review at run 74 after {COUNTS[2]} progress runs since review 8 at the head of run 66; if the review reads that eight runs are required it defers itself and says why); the review ranks AD-19, AD-56 and AD-57..AD-60; then the work of AD-19 per fields 6 and 8 of its sheet: `docs/AMC-THREAT-MODEL-STAGE3.md` (assets, subjects, trust boundaries, each of the 26 endpoints with the application layer, the database layer, the audit event and the proving test; template section «Threat model and operational boundaries» in `docs/PR16-ONBOARDING.md`), `tests/test_threat_model_stage3.py` (reads the document; no DB fixture, so the floor grows by one), new rows of `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (write it with a script that keeps CRLF); count tables and policies on the lab from the catalog, never by regex (the regex counts in `$W/evidence/AD-19/inventory.json` are not to be cited); commit the item's files on their own BEFORE the guard; then AD-56. "
    f"The next 32-run review opens at the head of run {next_r32}. "
    "TOOLS OF RUN 73: `$W/tmp/r73_inventory.py` (what the four modules have: tables, policies, triggers, routes, audit events, tests), `r73_brief.py` (the sheet), `r73.py` (closing a stage-end run: suite numbers into the ledger, stage report, new items, checkpoint; `--dry --provisional` tests the anchors with placeholder facts before a long suite ends — never with a real write), `r62_parse.py` (suite log to `full-run.json`), `r72_guard.py` (eight numbers) is still the guard before the records commit. "
    f"LESSONS OF RUN 73 (`docs/AMC-AUTO-DEV-LESSONS.md` {L1}): run the full PostgreSQL suite with `-rs` so every skipped test is named; a stage-end run can hold the lock while the suite runs in the background when the suite starts right after the ledger read and everything else is done meanwhile. "
    "Owner decisions still open: for MKT-14 who approves in a tenant without client contacts (in-house), whether an internal agency approval step is needed, who approves statement templates and «giữ đúng phạm vi», the consent form for image rights per market; for AGY-03 who may sign on the agency side, the fields of a legally valid statement of work, tax and currency; for SAA-09 the committed SLA level and who confirms recovery in a one-staff tenant; for SAA-05 when a plan change takes effect and how proration works with a PSP, which dispatch paths must pass the work gate and what a tenant without a subscription means, the limits and prices of real plans; for AD-19 who an independent security reviewer is and whether the document counts for the «threat model» cell of the release gate; whether the schedule may skip an activation while the conversation already runs a turn (section 11). "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red (still red in the run of stage end). "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`; the fingerprint table of archive part D stopped at its seventh row; `run_guard.py` needs its counter model brought up to date (until then use `$W/tmp/r72_guard.py`); the other `tests/browser_*.py` journeys were not run again after the shared static files changed (precedent of runs 64 to 69). "
    "Known ledger inconsistencies (reported, not fixed): «Blocker | Không» against open rows in the section-11 table; AD-51 and AD-52 OPEN though they wait for the owner; AD-36 close time 00:11 against 00:10; archive part B mixes dd/mm/yyyy and ISO dates; the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only; the AD-57 row lists «connector» while the module doc of SAA-09 lists «ticket, thông báo quá hạn»; review 9 is fixed at run 74 after six progress runs, not eight. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes, the state bullets labelled superseded and the history lines of earlier runs were "
           f"removed after run 73 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r73/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 73: run {NEXT} opens with management review 9 (archive part A above review 8; reset the counter «từ review 8»), which ranks AD-19, AD-56 and AD-57..AD-60; "
         "then the work of AD-19 per fields 6 and 8 of its sheet (threat-model document, reading test, matrix rows; the item's files are committed on their own before the guard); then AD-56; "
         f"the next 32-run review opens at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
assert sum(line.startswith("- History kept below: ") for line in removed) == 1 and "removed after run 72 (" in next(line for line in removed if line.startswith("- History kept below: ")), [line[:60] for line in removed if line.startswith("- History")]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 72 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "} '" not in STATE and f"tree `{FR['tree']}'" not in STATE
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1, amc
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert re.search(r"state after run 72 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\)", line[start:end]), line[start:end][:140]
POINTER = (
    f" state after run 73 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): the four-module sandbox stage (AD-06 to AD-09) is ENDED — full PG suite with `AMC_TEST_PG=1` on tree `{FR['tree']}`: {P} passed, {FA} failed (the three known AD-44 tests), {SK} skipped, {SU} subtests, {WALL} s by the clock; stage report in archive part A above the M3 report; items AD-58 (AGY-03), AD-59 (SAA-05), AD-60 (MKT-14) opened for the parts outside the acceptance signals; AD-19 (threat model) is IN_PROGRESS with its sheet committed (`{BRIEF}`), its own work NOT started; "
    f"run {NEXT} (lock item `AD-19`) OPENS WITH MANAGEMENT REVIEW 9 (archive part A above review 8; reset the counter «từ review 8»; the ledger fixes it at run 74 after {COUNTS[2]} progress runs — if the review reads that eight are required, defer and say so), ranks AD-19, AD-56 and AD-57..AD-60, then works AD-19 per fields 6 and 8 of its sheet (threat-model document, reading test, matrix rows; count on the lab from the catalog, not by regex); then AD-56; the next 32-run review opens at run {next_r32}; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32; "
    "READ `date` RIGHT AFTER TAKING THE LOCK and before each write: scheduled activations can stall a running turn while the lock ages; before the first lab run of a new module: OPEN the feedback memory on new tables, record the runtime fingerprint BEFORE `auto_lab.py migrate`, run the identifier inventory test alone, no parent-row lock on a client write path, a row policy cannot name OLD or NEW (use a trigger), a proof of identity lasts one transaction, size varchar columns by the longest value; "
    "CLOSING A RUN: item files (code, module docs) are committed on their own BEFORE the guard, and the guard is `$W/tmp/r72_guard.py` (eight numbers) because `run_guard.py` still assumes zero failed runs; a long suite runs in the background with `-rs` and the closing script can be tested against placeholder facts (`r73.py --dry --provisional`); "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 73 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
