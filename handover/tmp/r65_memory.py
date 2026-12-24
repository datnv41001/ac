"""Run 65, the memory note. (1) One new compact state bullet replaces the bullet of run 64. (2) Lines that record finished
work are removed: the state bullets labelled superseded, the order lines of runs that are over, the «DONE in run» notes;
their content lives in the archive of the repo. The per-run notes and lessons of runs 3 to 59 stay. (3) One order bullet.
(4) The index pointer moves to run 65. Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r65_memory.py <memory dir> <W> <evidence json> <ledger> <labels file> <records commit> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD = sys.argv[6]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 64 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, last[1], FACTS["head"]] and HEAD == backup and len(set(last)) == 3, (last, HEAD, backup, FACTS["head"])
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (65, 12, 7, 0), COUNTS
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (58, 16, 39, 0, 3), ITEMS
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).group(1))
assert (review_no, review_run, next_r32) == (COUNTS[3] + 8, COUNTS[0] + 1, COUNTS[0] + 32), (review_no, review_run, next_r32)
D, LAB, FP, M = FACTS["default"], FACTS["lab"]["lab"], FACTS["fingerprint"], FACTS["mutation"]["mutation"]
assert (D["failed"], D["exit"], LAB["failed"], M["failed"]) == (0, 0, 0, 1), (D["exit"], LAB["failed"], M["failed"])
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and HEAD != FACTS["head"]
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-06c-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"], (STARTED_FULL, LABELS["STARTED"])

STATE = (
    f"- Current state after run 65 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"lock of run 65 (`AD-06c`, item `AD-06`) taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}; commits `{last[2]}` (audit test of the support desk: one audit event "
    f"per staff write, none for a client contact write; red with the audit write silenced in memory), `{last[1]}` (SAA-09 lines of the two module docs) and `{HEAD}` (records); local `main` only, "
    f"nothing pushed ({AHEAD} ahead of origin/main). AD-06 (SAA-09 Support/Admin in the sandbox) is DONE at L3 in the lab: its sheet is in archive part E with «Kết quả» and «Thách thức dành cho người "
    f"phản biện» (six stage criteria of ledger section 9, each with its evidence). The second 32-run review is written (archive part A; roadmap order kept: AD-07 to AD-09, then AD-56; "
    f"{FACTS['review']['items']['AD-05']} of {FACTS['review']['run_rows_window']} runs had gone into the negative tests of M3; the AI capability did not move while XD-02 waits). "
    f"Default suite on `{FACTS['head']}`: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests; `tests/test_support_desk.py` on the PostgreSQL lab: {LAB['passed']} passed; "
    f"runtime fingerprint `{FP['fp_short']}` APPROVED ({FP['fingerprints']} fingerprints). "
    f"NEXT: run {COUNTS[0] + 1} (lock item `AD-07`) opens with the eighth eight-run review (`$W/tmp/r58.py` is the template), then opens AD-07 (AGY-03 Commercial in the sandbox): the 15-field sheet "
    "in ledger section 8 committed before any code, the inventory of the module's existing code by script, the six stage criteria of section 9; templates `$W/tmp/r63_brief.py` and `$W/tmp/r63.py` "
    "(opening a module with code), `$W/tmp/r64.py` (a page and a browser journey), `$W/tmp/r65.py` (closing an item and the 32-run review); then AD-08, AD-09, then AD-56; the full PostgreSQL suite "
    f"runs again only at the end of the stage; the next 32-run review opens at the head of run {next_r32}. "
    "Lessons of run 65: a review window ends at the records commit of the previous run, not at HEAD (HEAD already holds the review run's own code commit); before the first dry run print, from the "
    "real file, every row the closing script will edit (an anchor quoted in a summary may be stale); the closing library does not count the cells of decision and measurement rows, so count them "
    "(run 65 wrote a seven-cell decision row; the read-back caught it); `run_guard.py` accepts only the ledger, the archive, the lessons and a few docs as uncommitted changes, so the module docs "
    "go in their own commit before the guard. "
    "Owner decisions still open for SAA-09: the SLA level committed per plan; who confirms recovery conditions in a one-staff tenant; the rest of the module stays in AD-57. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls "
    "unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes and the state bullets labelled "
           "superseded were removed after run 65 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r65/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 65: run {COUNTS[0] + 1} (lock item `AD-07`) opens with the eighth eight-run review ({COUNTS[2]} productive runs since review "
         f"{review_no - 1}, the review run is the eighth), then opens AD-07 (AGY-03 Commercial in the sandbox): the 15-field sheet in ledger section 8 committed before any code, the inventory of "
         "the module's existing code by script, the six stage criteria of section 9; templates `$W/tmp/r63_brief.py`, `$W/tmp/r63.py`, `$W/tmp/r64.py`, `$W/tmp/r58.py`; then AD-08, AD-09, "
         f"then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next 32-run review opens at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 64 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and not any(line.startswith(DROP) for line in new_lines if line != ORDER)
assert f"taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1, amc
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert "state after run 64 (2026-12-13 03:39, HEAD `fba91e6`)" in line[start:end], line[start:end][:140]
POINTER = (
    f" state after run 65 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-06 (SAA-09 Support/Admin in the sandbox) DONE at L3 in the lab (sheet in archive part E); the second 32-run review kept the "
    f"roadmap order; run {COUNTS[0] + 1} (lock item `AD-07`) opens with the eighth eight-run review, then opens AD-07 (AGY-03 Commercial in the sandbox) with a 15-field sheet before any code, then AD-08, "
    f"AD-09, then AD-56; the next 32-run review opens at run {next_r32}; counters {COUNTS[0]} productive, {COUNTS[1]} without lock, {COUNTS[2]} since review {review_no - 1}, {COUNTS[3]} since review 32; "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 65 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext
assert itext.count("\n") == index.decode("utf-8").count("\n")
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
