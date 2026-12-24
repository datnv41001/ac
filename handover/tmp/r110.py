"""Run 110 (AD-60q, item AD-60): the page button «Rút lại» of #/influence with its journey step. Two commits exist before this script:
the sheet commit (fields 8 and 11 written before the code) and the item commit (page script + journey). The sheet grows (fields 10,
11, 14, 15; the caps of review 12 are measured against the ledger of the run before), the section 7 row names the button, the
«Lab» row gets the migration measurement of run 109, the schedule row is updated, the checkpoint drops «mức 6» for the level 7
of the lab; when the default suite finished, the floor row gets a new head with the numbers unchanged; the journal row, two
measure rows and one lesson are added. When the suite did not finish, the floor and «Kiểm thử» stay as they are and the next run
runs the suite first.
Usage: r110.py <repo> <W> [--dry] [--provisional]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROV = "--provisional" in sys.argv[3:]  # a dry run may read a marked placeholder of the suite log while the suite still runs
assert not PROV or DRY, "the provisional placeholder is for dry runs only"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, SHEET, CODE, ITEM = "AD-60q", "4c389db", "3831068", "4161326", "AD-60"
FILES = ["app/static/influence-desk.js", "tests/browser_influence_execution.py"]
DLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"
c = Closing(repo, W, DRY, "r110")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
AGENT = Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949\agent_3970fc18-d261-4336-a07e-81ef5dcc0b52")
JOURNEY = "test_staff_declare_outcomes_and_reconcile_one_with_a_receipt_from_the_page"
SCREENS = W / "evidence" / "AD-60" / "screens-110"
UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def words(value):
    """A number below 1000 in words, the way the ledger writes it («một trăm bảy», «hai mươi mốt», «một trăm mười»)."""
    def tens(v):
        if v < 10:
            return UNITS[v]
        if v < 20:
            return "mười" + ("" if v == 10 else " " + UNITS[v % 10])
        unit = "mốt" if v % 10 == 1 else ("lăm" if v % 10 == 5 else UNITS[v % 10])
        return UNITS[v // 10] + " mươi" + ("" if v % 10 == 0 else " " + unit)

    if value < 100:
        return tens(value)
    rest = value % 100
    return UNITS[value // 100] + " trăm" + ("" if rest == 0 else " " + tens(rest))


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def verdict(name):
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log; None where the line names none."""
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


def end_hour(name):
    last = c.log(name).rstrip().split("\n")[-1]
    found = re.search(r"^suite end (\d\d:\d\d):\d\d$", last)
    assert found, last
    return c.fact(**{name + "_end": found.group(1)})[name + "_end"]


# --- facts: Git, the lock, the model, the automation, the journeys, the suite ----------------------------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60p-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 90, GAP
PAGE = (repo / "app" / "static" / "influence-desk.js").read_text(encoding="utf-8")
TESTFILE = (repo / "tests" / "browser_influence_execution.py").read_text(encoding="utf-8")
PAGEF = c.fact(page_withdraw=PAGE.count("+'/withdraw'"), page_part=PAGE.count("'influence-outcome-withdraw'"), page_withdrawn=PAGE.count("'Đã rút lại'"),
               test_steps=TESTFILE.count("def open_undo(block):"), test_timing_keys=TESTFILE.count('"stale_withdraw_to_card_ms"'))
assert PAGEF["page_withdraw"] == 1 and PAGEF["page_part"] == 1 and PAGEF["page_withdrawn"] == 1 and PAGEF["test_steps"] == 1 and PAGEF["test_timing_keys"] == 1, PAGEF
RED, J1, ALL, BRIEF = (tuple(v[:4]) + (v[4].replace(".", ","),) for v in (verdict(f"{PREFIX}-{name}.log") for name in ("journey-red", "journey-1", "journeys-all-1", "journey-brief")))  # seconds with a comma, as the ledger writes them
assert (RED[0], RED[1]) == ("1", None) and 'expected to have count' in c.log(f"{PREFIX}-journey-red.log") and ".influence-outcome-withdraw" in c.log(f"{PREFIX}-journey-red.log"), RED
assert J1[0] is None and J1[1] == "1" and ALL[0] is None and ALL[1] == "5" and BRIEF[0] is None and BRIEF[1] == "1", (J1, ALL, BRIEF)
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
OBS = json.loads((SCREENS / "browser-observations-outcomes.json").read_text(encoding="utf-8"))["steps"]
TIM = c.fact(add_ms=OBS["add_outcome_to_card_ms"], reconcile_ms=OBS["reconcile_to_card_ms"], stale_reconcile_ms=OBS["stale_reconcile_to_card_ms"],
             withdraw_ms=OBS["withdraw_to_card_ms"], stale_withdraw_ms=OBS["stale_withdraw_to_card_ms"])
PICS = c.fact(pictures=len(list(SCREENS.glob("*.png"))))["pictures"]
# the three outcome cards are captured at three widths in both themes; four of those pictures were opened and read in this run
OUTCOME_PICS = c.fact(outcome_pictures=len(list(SCREENS.glob("outcome-*.png"))), opened=4)["outcome_pictures"]
assert OUTCOME_PICS == 18 and sorted(p.name for p in SCREENS.glob("outcome-*.png")) == sorted(f"outcome-{state}-{width}-{theme}.png" for state in ("declared", "reconciled", "withdrawn") for width in (1440, 820, 390) for theme in ("light", "dark")), sorted(p.name for p in SCREENS.glob("outcome-*.png"))
assert PICS == 90 and set(OBS) == {"add_outcome_to_card_ms", "reconcile_to_card_ms", "stale_reconcile_to_card_ms", "withdraw_to_card_ms", "stale_withdraw_to_card_ms"}, (PICS, sorted(OBS))  # 15 stages of the five journeys, six pictures each
for value in (RED, J1, ALL, BRIEF):
    c.fact(**{f"seconds_{value[4]}": value[4].replace(".", ",")})  # the seconds the rows print with a comma
LEVELS = c.log("AD-60p-lab-versions.log")
assert "influence versions: [(1,), (2,), (3,), (4,), (5,), (6,), (7,)]" in LEVELS
LEVEL = c.fact(influence_level=7)["influence_level"]
# --- the default suite: finished (a «suite end» line) or stopped -----------------------------------------------------------------------
DT = c.log(DLOG)
DONE = c.fact(suite_finished=bool(re.search(r"^suite end ", DT, re.M)))["suite_finished"]
FLOOR_OLD = [1238, 761, 477, 43]  # the floor written by run 109; measured again below from the floor row of the ledger
if DONE:
    A = c.pytest_log(DLOG, tree=CODE)["pytest"]
    assert DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and A["exit"] == 0, DT.split("\n")[0]
    FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
    SUITE_AT = end_hour(DLOG)
    PARTIAL = c.fact(partial_tests=None)["partial_tests"]
else:
    A = None
    FLOOR = c.fact(floor=None)["floor"]
    SUITE_AT = None
    progress = "".join(m.group(1) for m in re.finditer(r"^([.sFExX]+)(?:\s+\[\s*\d+%\])?$", DT, re.M))
    PARTIALS = c.fact(partial_tests=len(progress), partial_failed=progress.count("F") + progress.count("E"))
    PARTIAL, PFAILED = PARTIALS["partial_tests"], PARTIALS["partial_failed"]
    assert "pytest exit=" not in DT, "a suite log with an exit line but no end line"
k = c._line("| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
assert HEADM and HEADM.group(3) == "aa8953a" and [int(x) for x in HEADM.group(5, 6, 7, 8)] == FLOOR_OLD, HEADM and HEADM.groups()
if DONE:
    assert FLOOR == FLOOR_OLD, (FLOOR, FLOOR_OLD)  # the journey file is outside the default suite: the numbers do not move
    SECS = c.fact(seconds_comma=A["seconds"].replace(".", ","))["seconds_comma"]
# --- the reader ---------------------------------------------------------------------------------------------------------------------------
meta = json.loads((AGENT / "metadata.json").read_text(encoding="utf-8"))
AGENTAGE = c.fact(agent_age=int((AGENT / "output.txt").stat().st_mtime - datetime(*map(int, LOCKFULL.group(1).split("-")), *map(int, LOCKFULL.group(2).split(":"))).timestamp()) // 60)["agent_age"]
AG = c.fact(agent_tokens=meta["totalTokens"], agent_tool_uses=meta["totalToolUseCount"], agent_seconds=round(meta["totalDurationMs"] / 1000))
WRAPPED = (W / "tmp" / "r110-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
REPORT = (W / "tmp" / "r110-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:40], len(WRAPPED))
# --- counters, schedule ---------------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [109, 107, 2, 27, 2, 10], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("13", "14", "115") and "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
NEXT = RUN + 1
MIGRUN = values[0]  # the run that wrote the withdrawal migration (109 = the last run with progress): its measurement goes into the «Lab» row
REVIEW_RUN = int(sched.group(5)) - 8  # the run that opened with review 13 (the next review opens eight runs later)
assert MIGRUN == 109 and REVIEW_RUN == 107 and REVIEW_RUN == MIGRUN - 2, (MIGRUN, REVIEW_RUN)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]


def since_review(run):
    """The counter of runs with progress since review 13, read from the records commit of that run (never typed)."""
    commit = subprocess.run(["git", "-C", str(repo), "log", "--format=%h", "-1", f"--grep=^AD-60 run {run} records"], capture_output=True, text=True, check=True).stdout.strip()
    text = subprocess.run(["git", "-C", str(repo), "show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout
    return int([line for line in text.splitlines() if line.startswith("| Lượt có tiến triển từ review 8 gần nhất |")][0].split("|")[2].strip())


# review 13 opened at the start of run 107 while the counter read 7 after run 106; the review run itself has no progress
SINCE = c.fact(since_review={run: since_review(run) for run in (REVIEW_RUN - 1, REVIEW_RUN, REVIEW_RUN + 1, MIGRUN)})["since_review"]
assert SINCE == {106: 7, 107: 0, 108: 1, 109: 2} and SINCE[MIGRUN] == values[4], SINCE
SEVEN, FOUR = SINCE[REVIEW_RUN - 1], SINCE[REVIEW_RUN - 1] - NEW_COUNTERS[4]  # the reading that opens a review; the runs with progress still needed
assert (SEVEN, FOUR) == (7, 4) and RUN + FOUR + 1 == int(sched.group(5)), (SEVEN, FOUR)
c.fact(review_run=REVIEW_RUN, seven=SEVEN, four=FOUR)
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = __import__("collections").Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE_ITEMS = tally["DONE"]
assert (len(items), DONE_ITEMS, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3), (len(items), tally)
c.items(len(items), DONE_ITEMS)
c.fact(tally=dict(tally))
TALLY = c.tally_folded()["tally"]
assert TALLY == values[3] == 27, TALLY
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
N = c.fact(run=RUN, prev=values[0], next_run=NEXT, review_no=int(sched.group(3)), next_review_run=int(sched.group(5)), next_r32=131, ordinal="hai mươi hai", lines=len(WRAPPED), agent=AG,
           agent_age=AGENTAGE, level=LEVEL, pictures=PICS, **{f"obs_{key}": value for key, value in OBS.items()})
assert words(RUN) == "một trăm mười" and words(values[1] + 1) == "một trăm tám"
SUITE_FIRST = "" if DONE else f" bộ mặc định trên cây sạch `{CODE}` chưa chạy xong ở lượt {RUN} (máy quá tải): chạy lại trước khi sửa mã;"
SUITE_TEXT = (f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({SECS} s); sàn không đổi số." if DONE else
              f"Bộ mặc định trên cây sạch `{CODE}` chưa chạy xong trong lượt {RUN} (dừng ở {PARTIAL} phép thử đã chạy, {PFAILED} lỗi trong phần đã chạy; máy bị chiếm bởi các tiến trình dựng video của một phiên khác): sàn giữ số của lượt {values[0]}; lượt {NEXT} chạy lại trước khi sửa mã.")
# --- section 8: fields 10, 11, 14 and 15 of the AD-60 sheet grow; the caps are measured against the ledger of the run before -------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "Thêm ở lượt 110, trước khi viết mã của trang:" in ROW8 and "Lượt 110 (trang, trước mã):" in ROW11
trust_text(*(c.rows[i] for i in range(start, end)))
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
PRE_GROWN = c.fact(pre_code_growth={n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in ("8", "11")})["pre_code_growth"]
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): nút «Rút lại» của trang `#/influence` có hành trình Chromium đạt (nhân viên mở «Rút lại kết quả đo» từ bàn phím, ghi lý do, gửi kèm phiên bản đang thấy; thẻ hiện «Đã rút lại» kèm lý do, giờ và người rút, không còn nút; tổng «đã khai» về 0; trang thứ hai còn giữ phiên bản cũ bị từ chối rồi đọc lại; khai lại cùng chủ đề; khách đọc thẻ đã rút mà không thấy nút; ảnh chụp ở 1440 px, 820 px, 390 px, sáng và tối, trong đó bốn ảnh đã mở xem). "
        + ("Bộ mặc định đạt, sàn không đổi số. " if DONE else "Bộ mặc định chưa chạy xong trong lượt này (máy quá tải): chạy lại ở lượt kế. ")
        + "Chưa làm: cập nhật tài liệu module cho lối rút lại, dòng MKT-14 ở hai tệp trạng thái và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt 110: hành trình đo lường thêm bước rút lại, đỏ ở phần rút trên trang cũ rồi đạt; cả năm hành trình đạt; ruff đạt" + ("; bộ mặc định đạt." if DONE else "."))
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60q-*` (không kể tệp chứa token); ảnh và số đo ở `$W/evidence/AD-60/screens-110/`; công cụ `$W/tmp/r110.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: nút «Rút lại» của trang ở `{CODE}` (phiếu bổ sung ở `{SHEET}` trước khi viết mã). Lượt {NEXT} lấy khóa bằng mã `AD-60`{SUITE_FIRST} và cập nhật `docs/INFLUENCE-OPERATIONS.md` cho lối rút lại (30 route, bảy migration, trạng thái `withdrawn`, bảng node id) bằng script đối chiếu tên; sau đó cập nhật dòng MKT-14 ở hai tệp trạng thái và đóng ở mức L3 trong lab. "
        "Giới hạn mang theo không đổi: chưa có API liệt kê nhân viên của tenant cho editor.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500 and max(TOTAL.values()) <= 900, (TOTAL, GROWN)  # the caps of review 12 count the whole run
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("10", "11", "14", "15")), GROWN
# --- section 7: the row of AD-60 names the button -------------------------------------------------------------------------------------------
TAIL = "; còn nút «Rút lại» của trang, cập nhật tài liệu module, dòng MKT-14 và đóng L3 | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(TAIL)
c.swap(f"| {ITEM} |", TAIL, f"; nút «Rút lại» của trang ở `{CODE}` (lượt {AT} ngày {DAY}: hành trình đo lường đạt, năm hành trình đạt); còn cập nhật tài liệu module, dòng MKT-14 và đóng L3 | IN_PROGRESS |")
# --- archive: journal, measures ----------------------------------------------------------------------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Nút «Rút lại» của trang `#/influence` (`{CODE}`; phiếu bổ sung trước mã ở `{SHEET}`): trên thẻ kết quả đang `declared`, nhân viên mở «Rút lại kết quả đo» từ bàn phím, ghi lý do rồi gửi kèm phiên bản đang thấy tới route `PUT …/outcomes/<id>/withdraw`; trang đọc lại; thẻ hiện «Đã rút lại» kèm lý do, giờ và người rút, không còn nút; thẻ đã đối soát không có phần rút; câu chú thích dưới form ghi nói rõ rút lại rồi ghi kết quả mới. "
    f"Hành trình đo lường (`tests/browser_influence_execution.py::{JOURNEY}`) thêm ba bước (rút, trang cũ bị từ chối, khai lại) và phần khách đọc thẻ đã rút: đỏ trên trang cũ ở phần rút ({RED[0]} lỗi), đạt với nút ({J1[1]} đạt, {J1[4]} s); cả năm hành trình {ALL[1]} đạt ({ALL[4]} s); hành trình brief {BRIEF[1]} đạt ({BRIEF[4]} s); ruff đạt. Ảnh thẻ khai, thẻ đối soát và thẻ đã rút chụp ở ba bề rộng, sáng và tối ({OUTCOME_PICS} ảnh), trong đó bốn ảnh đã mở xem. "
    f"{SUITE_TEXT} "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc; tác tử trả lời khi khóa mới {AGENTAGE} phút, {AG['agent_tokens']} token). Sáu nhận xét của bản đọc kiểm bằng lệnh: một đúng và đã sửa ở hai chỗ (checkpoint còn ghi dòng PR & Influence ở mức 6 trong khi lab ở mức {LEVEL} từ lượt {MIGRUN}; dòng «Lab» thiếu phép đo migrate của lượt {MIGRUN}); "
    f"hai không phải lỗi (vị trí review 8 lần thứ 14: review 13 mở ở đầu lượt {REVIEW_RUN} khi bộ đếm đọc {SEVEN} sau lượt {REVIEW_RUN - 1}; lượt review không có tiến triển nên bộ đếm về {SINCE[REVIEW_RUN]} sau lượt ấy, rồi {SINCE[REVIEW_RUN + 1]} sau lượt {REVIEW_RUN + 1} và {SINCE[MIGRUN]} sau lượt {MIGRUN}; {FOUR} lượt có tiến triển nữa đưa nó tới {SEVEN} nên lần thứ 14 mở ở đầu lượt {N['next_review_run']} như dòng «Lịch» ghi; hai câu «Chưa có người chấm.» ở dòng chất lượng là hai phép đo, mỗi phép một câu); ba đã biết và để nguyên (AD-52 ghi `OPEN` trong khi chờ chủ dự án quyết; quy tắc sáu mươi phút và mẫu `$W/tmp/r90.py` đứng hai lần trong checkpoint; số trung bình của bản rà 32 ở lưu trữ). "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp, mở {GAP} phút sau khi lượt {values[0]} nhả khóa. "
    f"| `{SHEET}` (sổ: trường 8 và 11 của phiếu trước mã), `{CODE}` (trang và hành trình) và commit sổ của lượt này | hành trình đo lường {J1[1]} đạt, năm hành trình {ALL[1]} đạt, hành trình brief {BRIEF[1]} đạt; {PICS} ảnh và số đo ở `$W/evidence/AD-60/screens-110/`; "
    + (f"bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi) trên cây `{CODE}`; " if DONE else "bộ mặc định chưa xong; ") + "`$W/logs/AD-60q-*` (không kể tệp chứa token) "
    f"| Lượt {NEXT}: cập nhật tài liệu module cho lối rút lại" + ("" if DONE else "; chạy lại bộ mặc định trước") + " |")
c.measure(f"| Hành trình Chromium của nút «Rút lại» (mã lối rút lại ở `aa8953a`, nút ở `{CODE}`) | hành trình đo lường thêm bước rút: đỏ trên trang cũ ({RED[0]} lỗi ở phần rút, {RED[4]} s), đạt với nút ({J1[1]} đạt, {J1[4]} s); cả năm hành trình của tệp: {ALL[1]} đạt ({ALL[4]} s); hành trình brief: {BRIEF[1]} đạt ({BRIEF[4]} s); "
          f"nhận-đến-thẻ ghi kết quả {TIM['add_ms']} ms, đối soát {TIM['reconcile_ms']} ms, rút lại {TIM['withdraw_ms']} ms, trang cũ bị từ chối {TIM['stale_reconcile_ms']} ms (đối soát) và {TIM['stale_withdraw_ms']} ms (rút lại); {PICS} ảnh ở `$W/evidence/AD-60/screens-110/` |")
if DONE:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của trang và hành trình), xong lúc {SUITE_AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s); sàn không đổi số (tệp hành trình nằm ngoài bộ mặc định) |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của trang và hành trình) | chưa chạy xong trong lượt {RUN}: dừng sau {PARTIAL} phép thử đã chạy; máy bị chiếm bởi các tiến trình dựng video của một phiên khác (ba tiến trình cùng lúc); sàn giữ số của lượt {values[0]} ({FLOOR_OLD[0]}, {FLOOR_OLD[1]}, {FLOOR_OLD[2]}, {FLOOR_OLD[3]}); lượt {NEXT} chạy lại trước khi sửa mã |")
# --- the ledger: counters, schedule, lab row, floors, previous run, rows, checkpoint -----------------------------------------------------
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), (TOTALS and TOTALS.groups())
ACTIVE = re.search(r"ở đầu lượt (\d+) và lượt (\d+) \(lượt \d+ mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ [\w ]+? liên tiếp", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2)) == (str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.group(0)
CHECKED = re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0)
for old, new in (
        (CHECKED, f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    assert lich.count(old) == 1, old[:60]
    c.swap("| Lịch |", old, new)
NEW_LICH = c.rows[c._line("| Lịch |")]
assert (f"`active` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp" in NEW_LICH
        and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH), NEW_LICH[-600:]
# the lab row: the migration measurement of run 109, which that run did not write here
LAB97 = "Lượt 97 (AD-60): `auto_lab.py migrate` đạt ở lần đầu ("
assert sum(r.count(LAB97) for r in c.rows) == 1 and "Lượt 109 (AD-60): `auto_lab.py migrate`" not in "".join(c.rows)
c.swap("| Lab |", LAB97, f"Lượt {MIGRUN} (AD-60): `auto_lab.py migrate` đạt hai lần (`$W/logs/AD-60p-lab-migrate.log` cài bản nháp mức {LEVEL}; `$W/logs/AD-60p-lab-migrate-2.log` cài lại bản đã sửa sau khi gỡ các đối tượng nháp bằng `$W/tmp/r109_reinstall.py`; đọc lại bằng lệnh: `amc_acl.influence_versions=[1, 2, 3, 4, 5, 6, {LEVEL}]` ở `$W/logs/AD-60p-lab-versions.log`); fingerprint được ghi trước mỗi lần migrate (`$W/logs/AD-60p-fp-append.out`, `$W/logs/AD-60p-fp-append-2.out`). Về lượt 97 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (")
if DONE:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {DAY} trên cây sạch `{CODE}` (nút «Rút lại» của trang `#/influence`: `app/static/influence-desk.js`, `tests/browser_influence_execution.py` ngoài bộ mặc định): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s); sàn không đổi số. " + EARLIER)
    assert c.rows[k].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEAD = f"Mặc định {FLOOR_OLD[0]} phép thử trên SQLite: {FLOOR_OLD[1]} đạt, {FLOOR_OLD[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR_OLD[3]} subtest đạt (lần đạt sàn gần nhất: lượt 09:14 ngày 15/12/2026, cây `aa8953a`, sàn mới sau khi thêm lối rút lại; "
    assert kt.count(KHEAD) == 1, kt[:400]
    c.swap("| Kiểm thử |", KHEAD, f"Mặc định {FLOOR_OLD[0]} phép thử trên SQLite: {FLOOR_OLD[1]} đạt, {FLOOR_OLD[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR_OLD[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {DAY}, cây `{CODE}`, sàn không đổi số; lượt 09:14 ngày 15/12/2026, cây `aa8953a`, sàn mới sau khi thêm lối rút lại; ")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Nút «Rút lại» của trang `#/influence` (`{CODE}`; phiếu bổ sung trước mã ở `{SHEET}`): hành trình đo lường thêm bước rút, đỏ trên trang cũ rồi đạt, năm hành trình đạt, hành trình brief đạt; ruff đạt. "
    f"{SUITE_TEXT} Sửa hai chỗ theo bản đọc trọn sổ (checkpoint: dòng PR & Influence ở mức {LEVEL}; dòng «Lab»: phép đo migrate của lượt {MIGRUN}). Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời khi khóa mới {AGENTAGE} phút. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
HD1 = "; còn nút «Rút lại» của trang, cập nhật tài liệu module và đóng ở mức L3 trong lab. Quyết định thiết kế"
HD2 = f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang `#/influence`, thêm bước vào hành trình đo lường, cập nhật tài liệu module cho lối rút lại; câu hỏi số khai sai"
for old in (HD1, HD2):
    assert c.rows[c._line(HD)].count(old) == 1, old[:50]
c.swap(HD, HD1, f"; nút «Rút lại» của trang ở `{CODE}` từ lượt {AT} ngày {DAY}; còn cập nhật tài liệu module, dòng MKT-14 và đóng ở mức L3 trong lab. Quyết định thiết kế")
c.swap(HD, HD2, f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-60`{SUITE_FIRST} và cập nhật tài liệu module cho lối rút lại, rồi dòng MKT-14 ở hai tệp trạng thái và đóng L3; câu hỏi số khai sai")
VK1 = f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và vẽ nút «Rút lại» của trang cùng cập nhật tài liệu module (tài liệu module ở `6af8fca`, chưa nói lối rút lại;"
VK2 = "phần năm ở `0a26104`; câu hỏi số khai sai đã quyết ở lượt 106"
VK3 = "`$W/tmp/r109.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới (sàn mới, fingerprint mới, không có dòng quyết định), "
vk = c.rows[c._line(VK)]
trust_text(vk)
for old in (VK1, VK2, VK3):
    assert vk.count(old) == 1, (old[:50], vk.count(old))
c.swap(VK, VK1, f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-60` và cập nhật tài liệu module cho lối rút lại (tài liệu module ở `6af8fca`, chưa nói lối rút lại;")
c.swap(VK, VK2, f"phần năm ở `0a26104`, nút «Rút lại» ở `{CODE}`; câu hỏi số khai sai đã quyết ở lượt 106")
c.swap(VK, VK3, "`$W/tmp/r110.py` cho lượt thêm một nút và một bước hành trình vào trang đã có (không migration, không fingerprint mới), " + VK3)
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): nút «Rút lại» của trang `#/influence` (`{CODE}`; phiếu trước mã ở `{SHEET}`): hành trình đo lường thêm bước rút, đỏ trên trang cũ rồi đạt, năm hành trình đạt" + (", bộ mặc định đạt, sàn không đổi số" if DONE else f", bộ mặc định chưa chạy xong ({PARTIAL} phép thử đã chạy)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
CP_SWAPS = [
    (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* Việc ưu tiên: lượt 110 lấy khóa bằng mã `AD-60` \(đang IN_PROGRESS; ", cp).group(0),
     f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;{SUITE_FIRST} "),
    ("phần năm ở `0a26104`) và vẽ nút «Rút lại» của trang `#/influence` trên kết quả đang `declared` (route `PUT …/outcomes/<id>/withdraw`: lý do 1 đến 240 ký tự, gửi kèm phiên bản đang thấy; đọc lại sau khi rút), thêm bước vào hành trình đo lường và cập nhật tài liệu module cho lối rút lại (quyết định",
     f"phần năm ở `0a26104`, nút «Rút lại» ở `{CODE}`) và cập nhật tài liệu module cho lối rút lại (quyết định"),
    ("mã lối rút lại viết ở lượt 109: mẫu `$W/tmp/r109.py` cho lượt viết mã của một phần",
     f"mã lối rút lại viết ở lượt {MIGRUN}, nút «Rút lại» ở lượt {RUN}: mẫu `$W/tmp/r110.py` cho lượt thêm một nút và một bước hành trình vào trang đã có (không migration, không fingerprint mới), `$W/tmp/r109.py` cho lượt viết mã của một phần"),
    ("(3) sau nút «Rút lại» và bản cập nhật của tài liệu module (mã lối rút lại ở `aa8953a` từ lượt 109; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): cập nhật dòng MKT-14 và đóng",
     f"(3) sau bản cập nhật của tài liệu module cho lối rút lại (mã lối rút lại ở `aa8953a` từ lượt {MIGRUN}, nút «Rút lại» ở `{CODE}` từ lượt {RUN}; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): cập nhật dòng MKT-14 và đóng"),
    (f"`docs/INFLUENCE-OPERATIONS.md` (cần cập nhật cho lối rút lại), route `withdraw_outcome` ở `app/influence_execution.py`, ",
     f"`docs/INFLUENCE-OPERATIONS.md` (cần cập nhật cho lối rút lại: 29 route thành 30, sáu migration thành bảy, trạng thái `withdrawn`, bảng node id), `$W/tmp/r108_doccheck.py` (mẫu kiểm tên và khẳng định của tài liệu bằng lệnh), route `withdraw_outcome` ở `app/influence_execution.py`, "),
    (f"Lịch: ứng dụng báo `enabled` {EN}, `active` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"Lịch: ứng dụng báo `enabled` {EN}, `active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
    (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới.", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
    ("của PR & Influence ở mức 6, của bộ nhận webhook ở mức 1", f"của PR & Influence ở mức {LEVEL}, của bộ nhận webhook ở mức 1"),
]
for old, new in CP_SWAPS:
    assert cp.count(old) == 1, (old[:70], cp.count(old))
    c.swap(CP, old, new)
NEWCP = c.rows[c._line(CP)]
assert f"Lần review 8 kế (lần thứ 14) ở đầu lượt {N['next_review_run']}" in NEWCP and "ở đầu lượt 131" in NEWCP and "ở mức 6, của bộ nhận" not in NEWCP
c.lesson(f"Thêm một trạng thái mới vào model thì rà mọi phép so sánh hai trạng thái của trang: nhãn thẻ kết quả coi mọi thứ không phải `reconciled` là «đã khai», nên trạng thái `withdrawn` sẽ hiện sai nếu chỉ thêm nút (lượt {RUN}: sửa nhãn cùng lượt với nút). Một phiên khác trên cùng máy chiếm ba tiến trình dựng video thì bộ mặc định chạy chậm mấy lần: đo nhịp ngay ở 5% đầu và tính giờ giữ khóa theo đó, không kết thúc phiên khi còn giữ khóa.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "page button and journey step (no migration, no fingerprint)", "code": CODE, "sheet": SHEET, "prev": PREV, "lock": LOCKFULL.group(0), "lock_day": LOCKDAY,
             "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "facts": N, "default": A, "suite_finished": DONE, "floor": FLOOR, "old_floor": FLOOR_OLD, "partial": PARTIAL, "suite_at": SUITE_AT,
             "tests": {"red": RED, "journey": J1, "all": ALL, "brief": BRIEF, "pictures": PICS, "timing": OBS, "page": PAGEF}, "level": LEVEL,
             "pre_code_growth": PRE_GROWN, "grown": GROWN, "total_growth": TOTAL, "items": {"total": len(items), "done": DONE_ITEMS, "tally": dict(tally)},
             "gap": GAP, "prev_release": PREV_RELEASE, "files": sorted(FILES), "agent": AG, "lines": len(WRAPPED)}
    (W / "evidence" / "AD-60" / f"closing-facts-{RUN}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
