"""Run 72, the memory note. (1) One new compact state bullet replaces the bullet of run 71. (2) The order line and the history line
of the run before are removed and written again. (3) The index pointer moves to run 72. Numbers come from the closing facts, the
ledger rows, the lessons file, the labels file and Git.
Usage: r72_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <docs commit> <code commit> <previous records commit> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, DOCS, CODE, PREV = sys.argv[6:10]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 71 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-4", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
# The four newest commits: the records of run 72, its module docs, its page, then the records of run 71.
assert last == [HEAD, DOCS, CODE, PREV] and HEAD == backup and len({HEAD, DOCS, CODE, PREV}) == 4, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (72, 12, 5, 6) == tuple(FACTS["counters"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters"][2], FAILED
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (58, 19, 36, 0, 3), ITEMS
assert not re.findall(r"^\| (?:AD|XD)-\d+ \|.*\| IN_PROGRESS \|$", LEDGER, re.M) and re.search(r"^\| AD-09 \|.*\| DONE \|$", LEDGER, re.M)
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (review_no, review_run, next_r32) == (9, 74, 97), (review_no, review_run, next_r32)
FULL_CLOCK = int(re.search(r"(\d+) s theo đồng hồ", LEDGER).group(1))
assert FULL_CLOCK == 2830, FULL_CLOCK
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and FACTS["run"] == 72, (LABELS, FACTS["run"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-09c-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"]
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
numbered = [line for line in lesson_rows if re.match(r"^\d+\. ", line)]
L1 = int(numbered[-1].split(".")[0])
assert L1 == 120 and [int(line.split(".")[0]) for line in numbered[-3:]] == [118, 119, 120] and "Kiểm từng yêu cầu của lời bàn giao" in numbered[-1], (L1, numbered[-1][:60])
UI = FACTS["ui"]
assert (UI["readings"], UI["stages_count"], UI["min_ratio_text"], FACTS["attempts"]["attempts"]) == (24, 4, "6,923", 9), (UI["readings"], FACTS["attempts"])
NEXT = COUNTS[0] + 1

STATE = (
    f"- Current state after run 72 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 72 (`AD-09c`, item `AD-09`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} (32 minutes, no stall): the communication-brief page of MKT-14 is in the workspace for staff (create a brief for a client and an optional brand, add items of three kinds, revise an item, hand over once every item is approved at its current revision) and for the client contact (read every revision in the history, approve the current one by its digest with a checkbox and a button); Chromium journey `tests/browser_influence.py` green at 1440/820/390 px light and dark by keyboard ({UI['stages_count']} stages, {UI['readings']} contrast readings, minimum ratio {UI['min_ratio_text']}) after {FACTS['attempts']['attempts']} attempts (two page defects, six test defects); then the six stage criteria were checked and AD-09 was CLOSED at L3 in the lab (sheet in archive part E with «Kết quả» and «Thách thức dành cho người phản biện»; the two module docs state the level, what is not done and the owner's decisions). "
    f"Commits: `{CODE}` (page, 8 files), `{DOCS}` (two module docs), `{HEAD}` (records); local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}: all four modules of the sandbox stage (AD-06 to AD-09) are closed. "
    f"Default floor (run 72, tree `{CODE}`): {FACTS['default']['passed']} passed, {FACTS['default']['skipped']} skipped, {FACTS['default']['subtests']} subtests, {FACTS['collected']} collected; runtime fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprints']}); lab measure of the four module test files: {FACTS['lab']['passed']} passed (run 70). "
    f"NEXT: run {NEXT} (lock item `AD-19`, no review at its head) ENDS THE STAGE: right after the full ledger read start the default suite with `AMC_TEST_PG=1` on the PG lab in the background (last time {FULL_CLOCK} s by the clock; `auto_runtime_lock.py check` first, migrate if the lab restarted), meanwhile open the 15-field sheet of AD-19 (threat model for the four new modules of stage 3) in ledger section 8 and draft the stage report for archive part A (what each module still lacks and why, against the six criteria; the suite's numbers go to the row «Bộ đầy đủ có PostgreSQL»); when the suite ends record the numbers, write the report, commit; start AD-19 itself if time allows; then AD-56. "
    f"The next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}. "
    "TOOLS OF RUN 72: `$W/tmp/r72_patch.py` (wiring of a page both staff and a client contact use: five static files, line endings kept), `$W/tmp/r72.py` + `r72_docs.py` + `r72_guardnote.py` (closing a page run that also closes the item), `$W/tmp/r72_guard.py` (the guard that knows the failed counter: repo, lock, then eight numbers: lock runs, progressed, failed, no lock, since review 8, since review 32, items, DONE) — `run_guard.py` still asserts that the third counter is zero; the two module docs are committed on their own BEFORE the guard (the guard accepts ledger, archive and lessons only). Count line endings with Python bytes, not with `grep -c $'\\r$'` of Git Bash (it reports a CR at every line of an LF file). "
    f"LESSONS OF RUN 72 (`docs/AMC-AUTO-DEV-LESSONS.md` {L1}): a select wrapped in its label gets an accessible name that includes its option texts (an option «Cả khách hàng» made `get_by_label(\"Khách hàng\")` match two selects: name options so that no option text contains another label's words); in a journey with several parties every successful action re-reads the list, so a «stale action refused» step must come right after the other party's change and before any action of the same page; check each requirement of a handoff with a read at the end state of the journey. "
    "Owner decisions still open: for MKT-14 who approves in a tenant without client contacts (in-house), whether an internal agency approval step is needed, who approves statement templates and «giữ đúng phạm vi», the consent form for image rights per market; for AGY-03 who may sign on the agency side, the fields of a legally valid statement of work, tax and currency; for SAA-09 the committed SLA level and who confirms recovery in a one-staff tenant; for SAA-05 when a plan change takes effect and how proration works with a PSP, which dispatch paths must pass the work gate and what a tenant without a subscription means, the limits and prices of real plans; whether the schedule may skip an activation while the conversation already runs a turn (section 11). "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`; the fingerprint table of archive part D stopped at its seventh row; parts of AGY-03, SAA-05 and MKT-14 outside their acceptance signals need their own items; two ledger rows still say the full PostgreSQL suite takes «khoảng 43 phút» while the latest run measured 2830 s; `run_guard.py` needs its counter model brought up to date (until then use `$W/tmp/r72_guard.py`); the 39 other `tests/browser_*.py` journeys were not run again after the shared static files changed (precedent of runs 64 to 69: only the module journeys and the default suite). "
    "Known ledger inconsistencies (reported, not fixed): «Blocker | Không» against open rows in the section-11 table; AD-51 and AD-52 OPEN though they wait for the owner; AD-36 close time 00:11 against 00:10; archive part B mixes dd/mm/yyyy and ISO dates; the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only; stale cells of the section-10 table against its own notes; AD-35 token totals differ between two rows. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes, the state bullets labelled superseded and the history lines of earlier runs were "
           f"removed after run 72 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r72/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 72: run {NEXT} (lock item `AD-19`, no review at its head) ends the four-module stage — start the default suite with `AMC_TEST_PG=1` on the PG lab in the background right after the ledger read, "
         "open the 15-field sheet of AD-19 in ledger section 8 meanwhile, draft the stage report for archive part A (what each module still lacks and why, against the six criteria), record the suite's numbers in the row «Bộ đầy đủ có PostgreSQL» when it ends, commit; start AD-19 itself if time allows; "
         f"then AD-56; the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
assert sum(line.startswith("- History kept below: ") for line in removed) == 1 and "removed after run 71 (" in next(line for line in removed if line.startswith("- History kept below: ")), [line[:60] for line in removed if line.startswith("- History")]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 71 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1, amc
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert re.search(r"state after run 71 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\)", line[start:end]), line[start:end][:140]
POINTER = (
    f" state after run 72 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-09 (MKT-14 PR & Influence in the sandbox) CLOSED at L3 in the lab in the page run (page for staff and for the approving client contact, Chromium journey green at three widths; sheet in archive part E; commits `{CODE}` page, `{DOCS}` module docs); all four modules of the sandbox stage (AD-06 to AD-09) are closed and no item is IN_PROGRESS; "
    f"run {NEXT} (lock item `AD-19`, no review at its head) ENDS THE STAGE: start the full PG suite (`AMC_TEST_PG=1`, about three quarters of an hour, in the background) right after the ledger read, meanwhile open the sheet of AD-19 and draft the stage report for archive part A; then AD-19, then AD-56; the next eight-run review opens at run {review_run}, the next 32-run review at run {next_r32}; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32; "
    "READ `date` RIGHT AFTER TAKING THE LOCK and before each write: scheduled activations can stall a running turn while the lock ages; before the first lab run of a new module: OPEN the feedback memory on new tables, record the runtime fingerprint BEFORE `auto_lab.py migrate`, run the identifier inventory test alone, no parent-row lock on a client write path, a row policy cannot name OLD or NEW (use a trigger), a proof of identity lasts one transaction, size varchar columns by the longest value; "
    "CLOSING A RUN: the two module docs are committed on their own BEFORE the guard, and the guard is `$W/tmp/r72_guard.py` (eight numbers) because `run_guard.py` still assumes zero failed runs; "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 72 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
