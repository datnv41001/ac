"""Run 79, the memory note. (1) One new compact state bullet replaces the bullet of run 78; its part about owner decisions, open
items, housekeeping, known inconsistencies and standing hazards is carried over verbatim. (2) The history line and the order line
of the run before are written again. (3) The index pointer moves to run 79; its standing part is carried over verbatim (one model
sentence grows). Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r79_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <item commit> <previous records commit> [--write]"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, CODE, PREV = sys.argv[6:9]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 78 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, CODE, PREV] and HEAD == backup and len({HEAD, CODE, PREV}) == 3, (last, HEAD, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (79, 12, 5, 13) == tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters_after"][2] and FACTS["counters_before"] == [78, 77, 1, 12, 4, 12], (FAILED, FACTS["counters_before"])
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục \(AD-00 đến (AD-\d+)\): DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
assert items and (items.group(1), items.group(2), items.group(6)) == ("62", "AD-61", "3"), items.group(0)
ITEMS = (int(items.group(1)), int(items.group(3)), int(items.group(4)), int(items.group(5)), int(items.group(6)))
assert ITEMS == (62, 21, 38, 0, 3) and not re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M), ITEMS
assert any(line.startswith("| AD-56 |") and line.endswith("| DONE |") and f"hai phép thử hồi quy ở `{CODE}`" in line for line in LEDGER.split("\n"))
assert not any(line.startswith("### AD-56 · ") for line in LEDGER.split("\n")) and FACTS["run"] == 79 and FACTS["code"] == CODE and FACTS["prev"] == PREV
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại", schedule).groups())
last_review = int(re.search(r"\(lần thứ (\d+)\), lần thứ \d+ mở ở đầu lượt", schedule).group(1))
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (last_review, review_no, review_run, next_r32) == (9, 10, 82, 97), (last_review, review_no, review_run, next_r32)
D, CALLS, N, FPF = FACTS["default"], FACTS["calls"]["calls"], FACTS["review"], FACTS["fingerprints"]
LASTS, TRIPS = FACTS["last"], FACTS["trips"]
assert (D["passed"], D["skipped"], D["subtests"], D["exit"]) == (716, 429, 43, 0) and CALLS["used"] == 0 and FACTS["collected"] == 1145, (D, FACTS["collected"])
assert (LASTS["sqlite"]["passed"], LASTS["sqlite"]["skipped"], LASTS["lab"]["passed"], LASTS["lab"]["skipped"]) == (4, 9, 11, 2) and len(TRIPS) == 3, LASTS
assert FACTS["doc"]["functions"] == 7 and len(FACTS["matrix_cites"]) == 6 and len(FACTS["doc"]["cites"]) == 9, (FACTS["doc"]["functions"], len(FACTS["matrix_cites"]))
assert len(FPF["last"]) == 12 and FPF["count"] == 197 and FPF["first"] != FPF["last"] and "`enabled` 0, trạng thái `paused`" in schedule
assert "ở đầu sáu lượt 74, 75, 76, 77, 78 và 79 liên tiếp" in schedule and FACTS["gap"] == 6 and "Bảy mươi chín lượt định kỳ có khóa" in schedule
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and LABELS["AT"] == FACTS["at"], (LABELS, FACTS["at"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-56d-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"], (STARTED_FULL, LABELS["STARTED"])
assert (datetime.strptime(LABELS["DAY"], "%Y-%m-%d") + timedelta(days=1)).strftime("%d/%m/%Y") == FACTS["day"], "the run closed on the day after its lock"
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") + timedelta(days=1) - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 10 <= held <= 60, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert [int(line.split(".")[0]) for line in lesson_rows if re.match(r"^\d+\. ", line)][-1] == 127, "run 79 added no lesson to the project file"
assert (W / "tmp" / "r79_lessons.py").exists() and (W / "logs" / "memory-before-r79").is_dir(), "back the memory directory up before writing"
NEXT = FACTS["run"] + 1
assert NEXT == 80 and N["next_run"] == 80


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.rstrip().endswith("no model calls unless a budget is written first"), OLD_STATE[-120:]
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
SECS = D["seconds"].replace(".", ",")
TRIP_SECONDS = ", ".join(f"{trip['seconds']:.2f}".replace(".", ",") for trip in TRIPS)
STATE = (
    f"- Current state after run 79 ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 79 (`AD-56d`, item `AD-56`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 78 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (sixth run in a row), so runs do arrive: "
    "reported to the owner again (section 10 of the ledger keeps the owner's row «Bật lại lịch tự động trên trang Automations» and, under its table, the note that this row was done once — the schedule was on before the check of 11/12/2026 at 10:48; the pause is reported again since run 74); never create a schedule; keep recording it on the «Lịch» row and reporting it each run. "
    f"NO ITEM IS IN_PROGRESS: AD-56 IS CLOSED at L3 in the lab — item commit `{CODE}` ({FILES} files, +{ADDED}/-{REMOVED}), records `{HEAD}`; code `6818319`, page `9fa285f`. "
    "WHAT RUN 79 DID: (1) the module document `docs/WEBHOOK-RECEIVER.md` (Vietnamese, the five parts of `docs/PR16-ONBOARDING.md`, 9 test citations, the level L3 in the lab and what is not done); "
    "(2) the matrix `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`: a NEW row for mandatory row 5 right under the original row of the mandatory table (the eight original rows unchanged; the new row cites six tests of `tests/test_webhooks.py` and `tests/browser_webhooks.py`) and one status paragraph after the table, written with `$W/tmp/r79_matrix.py` (CRLF kept); row 5 of `docs/AMC-THREAT-MODEL-STAGE3.md` now cites the webhook test; "
    "(3) TWO REAL DEFECTS of the receiver, found by running the journey again at the head of the run (1 failed: two neighbouring events swapped) and fixed before the closing, each with a regression test that was red first: "
    f"(a) the list is ordered by the stamp and then by the random id, and `utcnow()` on this machine moves in steps of a few milliseconds ({N['distinct']} distinct values in {N['calls']} calls in 0,2 s), so two deliveries in a row can share a stamp — the receiver now stamps each event after the newest one of its endpoint (`select(func.max(Received.created_at))`, readable under the `event_receiver_read` policy); "
    "(b) the race branch (`except IntegrityError`) answered 500 on PostgreSQL: after `db.rollback()` it read `endpoint.id` of an expired object in a transaction that had lost the receiver's proof (`ObjectDeletedError`) and read `first_result` after `commit()` — it now keeps `endpoint_id, tenant_id` in locals read before the write and reads the answer before the commit; its test is PostgreSQL only and injects the rival through another connection inside a patched `webhooks.clock` (the clock is read between the lookup and the insert). "
    "PROCEDURE THAT WORKED: the sheet's field 10 was written BEFORE each code change (`$W/tmp/r79_sheet.py`, `r79_sheet2.py`: a `Closing` with its own tag that trusts the numbers the sheet already carries), then the red run, the change, `auto_runtime_lock.py check` (APPROVABLE) then `append --reason` (APPROVED), then the green runs. "
    f"RUNTIME LOCK: two fingerprints appended in one run — `{FPF['first']}` at {FPF['at'][0]} and `{FPF['last']}` at {FPF['at'][1]} ({FPF['count']} entries). "
    f"TESTS: `tests/test_webhooks.py` has {FACTS['doc']['functions']} functions — SQLite {LASTS['sqlite']['passed']} passed / {LASTS['sqlite']['skipped']} skipped, lab {LASTS['lab']['passed']} passed / {LASTS['lab']['skipped']} skipped; journey `tests/browser_webhooks.py` green {len(TRIPS)} times in a row after the fixes ({TRIP_SECONDS} s); the reading tests of the matrix 2 passed on SQLite and lab; "
    f"default suite {FACTS['collected']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests on tree `{CODE}` ({SECS} s; the two new functions add one passed and three skipped). "
    "The full PostgreSQL suite was last measured in run 73 on tree `3f627c5` (1123 passed, 3 known AD-44 failures, 4 skipped) and has not been re-run since the webhook migration was installed. "
    "TEST-WRITING TRAPS of run 79: a test that pins constant ids meets the rows its own earlier red run left in the lab database (the lab is not cleaned between runs — use a random prefix per run); `ids.pop(0)` empties the list, so keep the expected ids apart; a verdict helper must not compare the exit code of a log with `None`; the number formatter must accept seconds given as a string; the diff tool cuts its window at the changed word, so count the phrases of a preview with a script (`r79_check.py` caught a count taken before the run instead of after it). "
    "CLOSING TOOLS OF RUN 79: `$W/tmp/r79.py` (the model of a run that closes an opened item which already has code and a page: six sheet fields grow with `c.brief`, the sheet moves to archive part E with «Kết quả» and «Thách thức dành cho người phản biện» (11 points), section 7 goes to DONE, the rows of sections 9, 11, 12 and 0, the checkpoint, one decision, three measures; the default suite may run while only the ledger is uncommitted — its log then names the uncommitted file), `r79_check.py`, `r79_matrix.py`, `r79_sheet.py`, `r79_spotcheck.py` (52 checks), `r79_lines.py`, `r79_labels.py` (the needle reads «(đóng)» for a closing run), `r79_clock.py`; the closing library is `$W/tmp/run_close.py`. "
    "LESSONS NOT YET IN THE PROJECT FILE: two lessons are drafted in `$W/tmp/r79_lessons.py` (ordering under a coarse clock; ORM objects expire at rollback); `r72_guard.py` requires the ledger and the archive among the changed files, so lessons go through `c.lesson` inside a records write BEFORE the release — add them in the records write of the next run. "
    "OWED CORRECTION: the head of the «Sàn test» row written by run 79 replaced the sentence that named the floor of run 78 (tree `9fa285f`); the number is still in archive part D and in field 11 of the sheet of AD-56 — at the next records write put back «Trước đó, lượt 23:51 ngày 13/12/2026 trên cây `9fa285f`: 1141 phép thử thu thập, 715 đạt, 426 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (364,44 s).» before «Trước đó, lượt 23:08 ngày 13/12/2026 trên cây `6818319`». "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    f"NEXT: run {NEXT} takes the lock with `AD-58` and OPENS it by a fifteen-field sheet in section 8 BEFORE any code (model `$W/tmp/r76.py`: `c.add_brief(lines)`, design decisions in archive part B, no code): AD-58 is the part of AGY-03 (commercial, sandbox) beyond its acceptance signal — read the `| AD-58 |` row of section 7, the closed sheet of AD-07 in archive part E, `app/commercial.py`, `migrations/commercial/`, `tests/test_commercial.py`; if time is left after the sheet, work per the sheet; "
    f"after AD-58: AD-57, AD-60, AD-59 (review 9; proposal G-10 awaits the owner); AD-61 comes after that group unless the owner changes it; review 10 opens at the head of run {review_run} (each failed or lock-less run shifts it by one); the next 32-run review at the head of run {next_r32}. "
    "STYLE DEBT of runs 78 and 79: the measurement row of archive part D writes the fingerprint without code marks; the «Sàn test» chain skips the floor of run 78 (owed correction above). "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert "removed after run 78 (" in old_history and "memory-before-r78/" in old_history, old_history[:200]
HISTORY = old_history.replace("removed after run 78 (", "removed after run 79 (").replace("memory-before-r78/", "memory-before-r79/")
ORDER = (f"- Next run order written in the ledger after run 79: run {NEXT} takes the lock with `AD-58` (no item IN_PROGRESS; AD-56 closed at L3 in the lab: code `6818319`, page `9fa285f`, closing `{CODE}`) and opens AD-58 by a fifteen-field sheet in section 8 before any code (AGY-03 beyond its acceptance signal; model `$W/tmp/r76.py`); "
         "in the same records write add the two lessons drafted in `$W/tmp/r79_lessons.py` and restore the floor of run 78 in the «Sàn test» chain; "
         f"after AD-58: AD-57, AD-60, AD-59 (review 9; G-10 awaits the owner), then AD-61; review 10 opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}; "
         "if the app still reports the schedule paused at the head of the run, record it and report, never create a schedule")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 78 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger after run ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "} '" not in STATE and "{{" not in STATE
assert not re.search(r"\{[A-Za-z_][A-Za-z_0-9]*\[|\{[A-Z_]+\}|\{len\(|\{FILES\}|\{SECS\}", STATE), "a segment of the state bullet lost its f prefix"
assert f"{N['distinct']} distinct values" in STATE and f"+{ADDED}/-{REMOVED}" in STATE and f"{SECS} s" in STATE
itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1, iline
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
assert re.match(r" state after run 78 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\): ", old_pointer), old_pointer[:120]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
assert "ledger section 10 is protected as a whole" in kept_pointer and "items 62, DONE 20 " in kept_pointer
kept_pointer = swap_once(kept_pointer, "`r78.py` of a run that only adds the page of an opened item)",
                         "`r78.py` of a run that only adds the page of an opened item; `r79.py` of a run that closes an opened item after its code and page, with fixes found on re-run)")
kept_pointer = swap_once(kept_pointer, "items 62, DONE 20 ", "items 62, DONE 21 ")
POINTER = (
    f" state after run 79 ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): NO item IN_PROGRESS — AD-56 (the first webhook receiver of the sandbox and the negative test of row 5) CLOSED at L3 in the lab: code `6818319`, page `9fa285f`, module doc `docs/WEBHOOK-RECEIVER.md`, the new matrix row for row 5, two receiver fixes found on re-run (event order under equal clock stamps; the race branch answered 500 on PostgreSQL), closing `{CODE}`; journey green three times after the fixes; "
    f"the app still reports the schedule PAUSED (`enabled: 0`) while runs arrive (sixth run in a row, {FACTS['gap']} minutes after the previous release) — report it every run, never create a schedule; default suite {FACTS['collected']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests on tree `{CODE}`; fingerprints `{FPF['first']}` then `{FPF['last']}` ({FPF['count']} entries); review 10 at the head of run {review_run}, 32-run review at run {next_r32}; proposal G-10 awaits the owner. "
    f"Run {NEXT} (lock item `AD-58`): open AD-58 by a fifteen-field sheet before any code (AGY-03 beyond its acceptance signal), and in the same records write add the two lessons drafted in `$W/tmp/r79_lessons.py` and restore the floor of run 78 in the «Sàn test» chain; then AD-57, AD-60, AD-59, then AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32; " + kept_pointer
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 79 ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 78 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r79-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars (carried part {len(CARRIED)}) at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
