"""Run 82, the memory note. (1) One new compact state bullet replaces the bullet of run 81; its part about owner decisions, open
items, housekeeping, known inconsistencies and standing hazards is carried over verbatim. (2) The history line and the order line
are updated. (3) The index pointer moves to run 82; its standing part is carried over verbatim (model list gains r82.py).
Usage: r82_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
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
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 81 ("), current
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
assert FILES == 3 and ITEM_FILES == len(FACTS["files"]) == 4 and sorted(row[2] for row in ITEMSTAT) == sorted(FACTS["files"])


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (82, 12, 0, 16) == tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters_after"][2] and FACTS["counters_before"] == [81, 80, 1, 12, 7, 15], (FAILED, FACTS["counters_before"])
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục \(AD-00 đến (AD-\d+)\): DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
assert items and (items.group(1), items.group(2), items.group(6)) == ("62", "AD-61", "3"), items.group(0)
ITEMS = (int(items.group(1)), int(items.group(3)), int(items.group(4)), int(items.group(5)), int(items.group(6)))
assert ITEMS == (62, 21, 37, 1, 3) and re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-58"], ITEMS
assert any(line.startswith("### AD-58 · ") for line in LEDGER.split("\n")) and FACTS["run"] == 82 and FACTS["item"] == "AD-58" and CODE == "32daaa7" and PREV == "082a2e1"
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại", schedule).groups())
last_review = int(re.search(r"\(lần thứ (\d+)\), lần thứ \d+ mở ở đầu lượt", schedule).group(1))
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (last_review, review_no, review_run, next_r32) == (10, 11, 90, 97), (last_review, review_no, review_run, next_r32)
N, CALLS, D = FACTS["review"], FACTS["calls"]["calls"], FACTS["default"]
assert CALLS["used"] == 0 and FACTS["counters_after"] == [82, 81, 1, 12, 0, 16] and D["exit"] == 0 and (D["passed"], D["skipped"], D["subtests"]) == (722, 435, 43)
assert FACTS["lab"][1] == "12" and FACTS["red"]["3"][1:3] == ["6", "6"] and FACTS["mutations"] == 6 and FACTS["fingerprint_count"] == 199
assert "`enabled` 0, trạng thái `paused`" in schedule and f"ở đầu chín lượt 74, 75, 76, 77, 78, 79, 80, 81 và {FACTS['run']} liên tiếp" in schedule and FACTS["gap"] == 11
san = next(line for line in LEDGER.split("\n") if line.startswith("| Sàn test |"))
FLOOR = re.search(r"trên cây `([0-9a-f]{7})` \(thêm hai hàm phép thử của AD-58[^)]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtests? đạt \(([\d,]+) s\)", san)
assert FLOOR and FLOOR.group(1) == CODE and "Trước đó, lượt 01:58 ngày 14/12/2026 trên cây `4b4d231`" in san, (FLOOR and FLOOR.groups())
COLLECTED, PASSED, SKIPPED, SUBTESTS, SECONDS = FLOOR.group(2), FLOOR.group(3), FLOOR.group(4), FLOOR.group(5), FLOOR.group(6)
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-58c-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"]
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 10 <= held <= 60, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert [int(line.split(".")[0]) for line in lesson_rows if re.match(r"^\d+\. ", line)][-1] == 133
assert (W / "logs" / "memory-before-r82").is_dir(), "back the memory directory up before writing"
SPOT = (W / "evidence" / "AD-58" / "spotcheck-82.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
NEXT = FACTS["run"] + 1
assert NEXT == 83 == N["next_run"]
FP = FACTS["fingerprint"]
RV = FACTS["review_facts"]


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.rstrip().endswith("no model calls unless a budget is written first"), OLD_STATE[-120:]
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-58c`, item `AD-58`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 81 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (ninth run in a row), so runs do arrive: "
    "reported to the owner again (never create a schedule; keep recording it on the «Lịch» row and reporting it each run). "
    f"REVIEW {last_review} DONE AT THE HEAD OF RUN {FACTS['run']} (after eight productive runs 74..81, {RV['minutes_total']} minutes with the lock, 0 failed/lock-less in between): "
    f"`$W/tmp/r82_archive_recheck.py` re-checked {FACTS['recheck'][0]} test counts of the archive and ledger ({FACTS['recheck'][1]} of rows written before run 80) against real log verdicts: 80/80 verified, 0 wrong (limit: only test counts, not minutes/counters/sizes of old rows); "
    "three stale section-0 rows found by the read-only ledger reader were corrected («Milestone», «Lab» read by command: six migration lines each at level 1, «Chờ chủ dự án» now lists four proposals including G-10); "
    "NEW RECORD DISCIPLINE FROM RUN 83 (archive part B): add at most 700 chars to field 10 and 500 chars to field 11 per run (keep numbers in part D), check fields 10 and 11 against the test file by script before writing «Chưa làm», and only claim a defect after a red run on the old code. "
    f"ITEM IN_PROGRESS: AD-58 (part one of AGY-03 beyond its acceptance signal) — CODE IN `4b4d231` (run 81) + RIVAL TESTS AND TWO FIXES IN `{CODE}` ({ITEM_FILES} files, +{ITEM_ADDED}/-{ITEM_REMOVED}: `app/quotes.py`, `app/quote_models.py`, `migrations/registry-runtime.lock.json`, `tests/test_quotes.py`), committed before the guard; records commit `{HEAD}` ({FILES} files, +{ADDED}/-{REMOVED}). "
    "WHAT RUN 82 FOUND AND FIXED: writing the rival-insertion tests owed from run 81 for all five `except` branches of `app/quotes.py` exposed two real defects: (1) `create_quote`'s first quote write stood outside the `try ... except IntegrityError` block, causing a 500 instead of 409 on a concurrent replay with the same request key; (2) the SQLite `GUARDS` lacked the «A closed quote is not changed again» rule of PostgreSQL's `quote_step`, so a second decline returned 200 on SQLite instead of 409 (`quote_closed_kept` added; run 81's overbroad SQLite-mirror claim corrected in field 9). "
    "Also added a pinning test that blank/whitespace-only strings return 422 (passed on the old code because the models have `str_strip_whitespace=True`; my initial claim from reading field defs was withdrawn in the same run). "
    f"TESTS of run {FACTS['run']}: `tests/test_quotes.py` now 7 functions, 12 collected — SQLite 6 passed / 6 skipped (3 runs: two reds exposed the two defects); PostgreSQL lab 12 passed at the first run; 6 of 6 mutations killed (`r82_mutate.py`: 5 `except` branches + 1 SQLite guard); "
    f"default-suite floor NOW {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on tree `{FLOOR.group(1)}` ({SECONDS} s; measured with the ledger alone uncommitted); "
    f"fingerprint `{FP}` ({FACTS['fingerprint_count']} keys), recorded before the lab migrate; lessons 132 (only claim a defect after a red run on old code; check fields 10/11 by script) and 133 (list SQLite trigger mirrors rule by rule). "
    f"The full PostgreSQL suite was last measured in run 73 on tree `3f627c5` (1123 passed, 3 known AD-44 failures, 4 skipped). "
    f"NEXT (run {NEXT}, lock `AD-58`): (1) the page of part one for the right recipients in `app/static` — staff (from editor) see the catalog, draft quotes, edit, send, withdraw and «lập SOW từ đơn hàng»; a client contact sees only the sent quotes of their client, declines or orders with the digest and the purchase-order reference; 1440, 820 and 390 px, light and dark, by keyboard, with a Chromium journey (models `$W/tmp/r78.py`, `r64.py`; import the `client` fixture of `tests/browser_c3_content_gate.py`; print accessible names of controls before writing expectations); "
    "(2) the document of the part with the structure of `docs/PR16-ONBOARDING.md`; (3) contract and annex: extend the sheet in fields 6, 8 and 10 BEFORE code (owner questions in «Chờ chủ dự án» and field 15; never decide them); (4) walk field 10 criteria, write «Thách thức dành cho người phản biện», close at L3 in the lab. "
    f"After AD-58: AD-57, AD-60, AD-59 (review {last_review}; proposal G-10 awaits the owner); AD-61 after that group; review {review_no} at the head of run {review_run}; next 32-run review at the head of run {next_r32}. "
    f"CLOSING TOOLS OF RUN {FACTS['run']}: `$W/tmp/r82.py` (model of a review-8 run with item work, archive re-check and stale section-0 fixes), `r82_review_facts.py`, `r82_archive_recheck.py`, `r82_mutate.py`, `r82_rows_lab.py`, `r82_check.py` (149 checks, proven by `r82_seed.py`), `r82_spotcheck.py`, `r82_labels.py`, `r82_evidence.py`; evidence `$W/evidence/AD-58/`. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review {last_review}, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert "removed after run 81 (" in old_history and "memory-before-r81/" in old_history, old_history[:200]
HISTORY = old_history.replace("removed after run 81 (", f"removed after run {FACTS['run']} (").replace("memory-before-r81/", "memory-before-r82/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: run {NEXT} takes the lock with `AD-58` (IN_PROGRESS: part one code in `4b4d231`, rival tests and two fixes in `{CODE}`, records `{HEAD}`), "
         "builds the page of part one in `app/static` with a Chromium journey at 1440/820/390 px, light/dark, keyboard (import the `client` fixture of `tests/browser_c3_content_gate.py`; models `r78.py`, `r64.py`; enforce review-10 caps: <=700 chars field 10, <=500 chars field 11), "
         "then the document of the part (`docs/PR16-ONBOARDING.md` structure), then contract and annex (extend the sheet before code), then close at L3 in the lab; "
         f"after AD-58: AD-57, AD-60, AD-59 (review {last_review}; G-10 awaits the owner), then AD-61; review {review_no} at the head of run {review_run}, next 32-run review at the head of run {next_r32}; "
         "if the app still reports the schedule paused at the head of the run, record it and report, never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 81 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger after run ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "} '" not in STATE and "{{" not in STATE
assert not re.search(r"\{[A-Za-z_][A-Za-z_0-9]*\[|\{[A-Z_]+\}|\{len\(|\{FILES\}|\{SECONDS\}", STATE), "a segment of the state bullet lost its f prefix"
assert f"{COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests" in STATE and f"+{ADDED}/-{REMOVED}" in STATE and f"`{FP}`" in STATE

itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1, iline
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
assert re.match(r" state after run 81 \(" + re.escape(FACTS["day"]) + r" \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\): ", old_pointer), old_pointer[:120]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
assert "ledger section 10 is protected as a whole" in kept_pointer and "items 62, DONE 21 " in kept_pointer
kept_pointer = swap_once(kept_pointer, "`r81.py` of a code run whose sheet was amended before the code in the same run, with the new floor and one fingerprint)",
                         "`r81.py` of a code run whose sheet was amended before the code in the same run, with the new floor and one fingerprint; `r82.py` of a review-8 run with archive re-check, stale section-0 fixes and item work)")
POINTER = (
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): review {last_review} DONE (80/80 archive test counts verified, 69 pre-run-80; three stale section-0 rows fixed; from run 83: <=700 chars field 10 / <=500 chars field 11 per run, check fields 10/11 against test file by script, only claim defects after a red run on old code); "
    f"AD-58 IN_PROGRESS — part one code (`4b4d231`) + rival tests for all 5 `except` branches and 2 fixes (`{CODE}`, records `{HEAD}`: `create_quote` first write inside try/except; SQLite `quote_closed_kept` guard; 6/6 mutations killed; 12 passed on lab); "
    f"the app still reports the schedule PAUSED (`enabled: 0`) while runs arrive (ninth run in a row, {FACTS['gap']} minutes after the previous release) — report it every run, never create a schedule; default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on tree `{FLOOR.group(1)}` (run {FACTS['run']}); "
    f"review {review_no} at the head of run {review_run}, 32-run review at run {next_r32}; proposal G-10 awaits the owner. "
    f"Run {NEXT} (lock `AD-58`): the page of part one with a Chromium journey (import the `client` fixture of `tests/browser_c3_content_gate.py`; models `r78.py`, `r64.py`), then the document of the part, then contract and annex, then close at L3 in lab; then AD-57, AD-60, AD-59, then AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review {last_review}, {COUNTS[3]} since review 32; " + kept_pointer
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 81 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r82-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars (carried part {len(CARRIED)}) at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
