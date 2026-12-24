"""Run 74, the memory note. (1) One new compact state bullet replaces the bullet of run 73; its part about owner decisions, open
items, housekeeping, known inconsistencies and standing hazards is carried over from the old bullet verbatim (two sentences
changed, one added). (2) The history line and the order line of the run before are written again. (3) The index pointer moves to
run 74; its standing part is carried over from the old pointer verbatim (three pieces changed). Numbers come from the closing
facts, the ledger rows, the lessons file, the labels file and Git.
Usage: r74_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <item commit> <previous records commit> [--write]"""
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
HEAD, ITEM, PREV = sys.argv[6:9]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 73 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
# The three newest commits: the records of run 74, the item's files, then the records of run 73.
assert last == [HEAD, ITEM, PREV] and HEAD == backup and len({HEAD, ITEM, PREV}) == 3, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (74, 12, 0, 8) == tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters_after"][2] and FACTS["counters_before"] == [73, 72, 1, 12, 6, 7], (FAILED, FACTS["counters_before"])
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (61, 19, 38, 1, 3), ITEMS
assert re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-19"]
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại", schedule).groups())
last_review = int(re.search(r"\(lần thứ (\d+)\), lần thứ \d+ mở ở đầu lượt", schedule).group(1))
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (last_review, review_no, review_run, next_r32) == (9, 10, 82, 97), (last_review, review_no, review_run, next_r32)
D, N, G, APP = FACTS["default"], FACTS["review"], FACTS["doc"], FACTS["app"]
assert (D["passed"], D["skipped"], D["subtests"], D["exit"], FACTS["collected"]) == (711, 420, 43, 0, 1131), D
assert (G["operations"], G["threats"], G["gaps"]) == (26, 8, 9) and N["gap"] == 344 and N["first_window_run"] == 67 and (APP["enabled"], APP["status"]) == (0, "paused"), (G, N["gap"], APP)
assert "`enabled` 0, trạng thái `paused`" in schedule and "1123 đạt, 3 lỗi" in LEDGER, "the ledger must still carry both facts"
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and FACTS["run"] == 74, (LABELS, FACTS["run"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-19b-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"]
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 20 <= held <= 60, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
numbered = [line for line in lesson_rows if re.match(r"^\d+\. ", line)]
assert [int(line.split(".")[0]) for line in numbered[-3:]] == [122, 123, 124] and "Mục 10 của sổ được bảo vệ trọn phần" in numbered[-1], numbered[-1][:60]
NEXT = FACTS["run"] + 1
assert NEXT == 75 and (W / "logs" / "memory-before-r74").is_dir(), "back the memory directory up before writing"


def swap_once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def insert_before(text, anchor, sentence):
    assert text.count(anchor) == 1 and text[text.index(anchor) - 1] == " ", anchor
    return text[:text.index(anchor)] + sentence + " " + text[text.index(anchor):]


# The part of the old bullet about owner decisions, open items, housekeeping, known inconsistencies and standing hazards is carried verbatim.
CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.rstrip().endswith("no model calls unless a budget is written first"), OLD_STATE[-120:]
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
CARRIED = swap_once(CARRIED, "G-7, G-8, G-9;", "G-7, G-8, G-9, G-10;")
CARRIED = swap_once(CARRIED, "review 9 is fixed at run 74 after six progress runs, not eight.", "review 9 was held at run 74 after six productive runs, not eight (the review states it).")
CARRIED = insert_before(CARRIED, "Known ledger inconsistencies", "Run 74 printed its dry runs, the real write, the shape check and the guard to the console only (no log file holds them; its summary lines say so).")
STATE = (
    f"- Current state after run 74 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 74 (`AD-19b`, item `AD-19`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes, no stall) AFTER A GAP: no run arrived from 15:21 (end of run 73) to 21:05 "
    f"({N['gap']} minutes), and at the head of the run the app reported the schedule `enabled: 0 | status: paused` while the run was still activated — reported to the owner, no new schedule created; a later run that sees the same records it on the «Lịch» row and reports again. "
    f"The run OPENED WITH MANAGEMENT REVIEW 9 (archive part A above review 8; scripts `$W/tmp/r74_review_facts.py` for the numbers and `$W/tmp/r74.py` for the records; written after six productive runs and one failed run as the ledger had fixed after review 8, the deviation is stated in the review; "
    f"the counter of a review run resets to 0 and the next review opens at the head of run «review run + 8», as it did at review 8): ranking after AD-19 and AD-56 is AD-58, then AD-57, then AD-60, then AD-59 (decision in archive part B); review 10 opens at the head of run {review_run} (each failed or lock-less run shifts it by one); the next 32-run review opens at the head of run {next_r32}. "
    f"WORK OF AD-19 (IN_PROGRESS, still open): `docs/AMC-THREAT-MODEL-STAGE3.md` (assets, subjects, trust boundaries, {G['operations']} operations with roles and the two layers, audit events, the eight mandatory rows mapped, {G['threats']} module threats, {G['gaps']} gaps with levels; "
    f"numbers from the lab catalogs: 14 tables, 13 with row security forced, 33 policies, 15 triggers, `$W/evidence/AD-19/catalog.json`) and `tests/test_threat_model_stage3.py` (one function, no database fixture; red before the document existed, red three more times on its content, then green; green with `AMC_TEST_PG=1`) committed `{ITEM}`; records commit `{HEAD}`; local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    "Three gaps without an item are rows of ledger section 11: T-01 (medium: the database layer of the support desk does not require the incident owner to be staff), T-07 and T-09 (low). "
    "Proposal G-10 in archive part G awaits the owner: an item on the output quality of the AI roles before AD-58, AD-57, AD-60, AD-59 (G-7 to G-9 still await too). "
    f"Default floor: {FACTS['collected']} collected, {D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests (tree `{ITEM}`, {D['seconds'].replace('.', ',')} s; +1 for the reading test); the full PostgreSQL suite was last measured in run 73 on tree `3f627c5` (1123 passed, 3 known AD-44 failures, 4 skipped); runtime fingerprint `17de091a4f70`. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]} (AD-19), BLOCKED {ITEMS[4]}. "
    f"NEXT: run {NEXT} (lock item `AD-19`): (1) matrix rows for the four modules in `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` by a CRLF-keeping script (model `$W/tmp/r60_matrix.py`; a section «Dòng thêm bởi AD-19» before «## Kiểm lại»; results taken from the logs of the runs that opened the modules); "
    "(2) decide gaps T-03 and T-06 of the document (raw-SQL tests for the revision pointer and database-set times, a row-3 sweep for every route, error bodies and markup: inside AD-19 if each fits one run, else a separate item at closing, written in field 15); "
    "(3) check field 10 and close AD-19 at L3 in the lab (sheet to archive part E with «Kết quả» and «Thách thức dành cho người phản biện»; the item's files are committed on their own BEFORE the guard; the three section-11 rows stay open and are named in field 15); "
    "(4) with time left, open AD-56 with a 15-field sheet; then AD-56, AD-58, AD-57, AD-60, AD-59; if the owner approves G-10, that item comes right after AD-56. "
    "LESSONS OF RUN 74 (`docs/AMC-AUTO-DEV-LESSONS.md` 122 to 124): write the test that reads a document before the document; the ruff scope behind «Ruff đạt» is the four CI folders `app tests migrations scripts` (`ruff check .` shows errors in `engineering/ops-cloud`, outside scope); "
    "ledger section 10 is protected as a whole: the guard refuses a NEW row there too, so a question for the owner goes to archive part G as proposal G-n and into the report. "
    "TOOLS OF RUN 74: `$W/tmp/r74_review_facts.py` (numbers of a review from the run table, Git and the ledger at two commits), `$W/tmp/r74_catalog.py` (lab catalogs to counts), `$W/tmp/r74_preview_diff.py` (a dry-run preview as an old/new diff of every edited row: it caught four faults the lint cannot see), `$W/tmp/r74.py` (records of a review run with item work), `$W/tmp/r74_spotcheck.py`, `$W/tmp/r74_lines.py`, `$W/tmp/r74_memory.py`; the closing library is `$W/tmp/run_close.py` (snapshot `run_close-r74.py`). "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert "removed after run 73 (" in old_history and "memory-before-r73/" in old_history, old_history[:200]
HISTORY = old_history.replace("removed after run 73 (", "removed after run 74 (").replace("memory-before-r73/", "memory-before-r74/")
ORDER = (f"- Next run order written in the ledger after run 74: run {NEXT} takes the lock with `AD-19` and closes the item if the criteria hold (matrix rows by a CRLF-keeping script; decision on gaps T-03 and T-06: inside AD-19 if each fits one run, else a separate item at closing; sheet to archive part E), "
         f"then opens AD-56 with a 15-field sheet; after AD-56: AD-58, AD-57, AD-60, AD-59 (review 9; G-10 awaits the owner); review 10 opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}; "
         "if the app still reports the schedule paused at the head of the run, record it and report, never create a schedule")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 73 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "} '" not in STATE
itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1, iline
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
assert re.match(r" state after run 73 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\): ", old_pointer), old_pointer[:120]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
kept_pointer = swap_once(kept_pointer, "because `run_guard.py` still assumes zero failed runs; ",
                         "because `run_guard.py` still assumes zero failed runs, and ledger section 10 is protected as a whole (a new row is refused too: a question for the owner goes to archive part G as proposal G-n); ")
kept_pointer = swap_once(kept_pointer, "runs in the background with `-rs` and", "runs in the background with `-rfEs` and")
kept_pointer = swap_once(kept_pointer, "(`r73.py --dry --provisional`)", "(`r73.py --dry --provisional`; `r74.py` is the model of a review run with item work)")
POINTER = (
    f" state after run 74 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): run 74 opened with management review 9 after a {N['gap']}-minute gap with no run and with the app reporting the schedule PAUSED (`enabled: 0`) while the run was still activated (reported, no new schedule); "
    f"AD-19 still IN_PROGRESS: threat model `docs/AMC-THREAT-MODEL-STAGE3.md` + its reading test committed `{ITEM}` (default suite {FACTS['collected']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests); ranking after AD-56: AD-58, AD-57, AD-60, AD-59; counter «từ review 8» reset, review 10 at the head of run {review_run}; "
    "proposal G-10 (an item on the output quality of the AI roles) awaits the owner; gaps T-01 (medium), T-07, T-09 are rows of ledger section 11. "
    f"Run {NEXT} (lock item `AD-19`): matrix rows by a CRLF-keeping script, decide T-03 and T-06, close AD-19 at L3 in the lab, then open AD-56; then AD-56, AD-58, AD-57, AD-60, AD-59; the next 32-run review opens at run {next_r32}; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32; " + kept_pointer
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 74 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 73 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r74-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars (carried part {len(CARRIED)}) at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
