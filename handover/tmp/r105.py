"""Run 105 (AD-60l, item AD-60): page part four (event tasks) of #/influence, committed on its own before this script runs; its
Chromium journey was red on the old page, then green; the three earlier journeys and the brief journey pass on the new page.
The default suite ran once, on the clean tree of the item commit (the floor keeps its numbers: no Python changed).
Five fields of the AD-60 sheet grow (6, 10, 11, 14, 15; growth of field 10 <= 700 and of field 11 <= 500 characters); the section 7
row and the MKT-14 risk row of section 11 get the page commit; the dashboard keeps its numbers; the counters, the schedule, the
head of the floor row (the earlier head demoted behind the whole «Trước đó» link), the head of «Kiểm thử», «Lượt trước»,
«Hạng mục đang làm», «Việc kế», «Kế tiếp» and the checkpoint are updated. Two rows that kept a doubled phrase since run 104
(«dựng giao diện phần bốn dựng giao diện phần bốn», found by the full read of this run) are repaired by counted swaps.
The archive gains the journal row and two measurement rows; one lesson is added.
Usage: r105.py <repo> <W> [--dry] [--provisional]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROV = "--provisional" in sys.argv[3:]  # a dry run may read a marked placeholder of the suite log while the suite still runs
assert not PROV or DRY, "the provisional placeholder is for dry runs only"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402
from run_docs_lib import summary_of  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-60l", "37be710", "e7c2ee0", "AD-60"
FILES = ["app/static/influence-desk.css", "app/static/influence-desk.js", "tests/browser_influence_execution.py"]
EVIDENCE = W / "evidence" / "AD-60"
DLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"
AGENT_DIR = Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949\agent_fae3b60d-f66e-4aee-968a-cf8024fc694f")
c = Closing(repo, W, DRY, "r105")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
DUP = "và dựng giao diện phần bốn dựng giao diện phần bốn"


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value == 101:
        return "một trăm lẻ một"  # the ledger's own wording («một trăm lẻ một» for 101, «một trăm hai» for 102)
    if 100 <= value < 110:
        return "một trăm" + ("" if value == 100 else " " + units[value - 100])
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def comma(value):
    return value.replace(".", ",")


def end_hour(name):
    """The hour a suite log ends («suite end HH:MM:SS», its last line)."""
    last = c.log(name).rstrip().split("\n")[-1]
    found = re.search(r"^suite end (\d\d:\d\d):\d\d$", last)
    assert found, last
    return c.fact(**{name + "_end": found.group(1)})[name + "_end"]


# --- facts: Git, the lock, the model, the automation, the fingerprint, the journeys, the suite ---------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(FILES)})
# Only the page and its journey file changed: nothing that the runtime fingerprint covers.
assert all(f.startswith("app/static/") or f.startswith("tests/browser_") for f in FILES), FILES
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y") and datetime.fromtimestamp((W / "logs" / f"{PREFIX}-automation.log").stat().st_mtime).strftime("%Y-%m-%d") == LOCKDAY, DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-54b-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 60, GAP
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPN = c.fact(fingerprints=[KEYS[-1][:12]], fingerprint_count=len(KEYS))
assert FPN["fingerprint_count"] == 214 and FPN["fingerprints"] == ["259476d9cfb0"], FPN
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check.out")
def journey(name):
    """The verdict of one journey log (pytest -q; a red log has no «passed»): exit code, line, seconds, passed, failed, skipped."""

    def count(word):
        return int((re.search(rf"(\d+) {word}", line) or re.search(r"(0) nothing", "0 nothing")).group(1))

    line, secs = summary_of(c.log(name))
    key = name.replace("-", "_")
    return c.fact(**{key: {"exit": int(re.search(r"pytest exit=(\d+)", c.log(name)).group(1)), "line": line, "seconds": comma(secs), "passed": count("passed"), "failed": count("failed"), "skipped": count("skipped")}})[key]


RED, J1, J2, ALL, BRIEF = (journey(f"{PREFIX}-{name}.log") for name in ("journey-red", "journey-1", "journey-2", "journeys-all-1", "journey-brief"))
assert RED["failed"] == 1 and RED["exit"] == 1 and "Chưa có việc nào." in c.log(f"{PREFIX}-journey-red.log"), RED
assert J1["failed"] == 1 and J1["exit"] == 1 and "20/12/2026" in c.log(f"{PREFIX}-journey-1.log"), J1  # the expectation of the date format, typed from memory
assert J2["passed"] == 1 and J2["exit"] == 0 and ALL["passed"] == 4 and ALL["exit"] == 0 and BRIEF["passed"] == 1 and BRIEF["exit"] == 0, (J2, ALL, BRIEF)
assert J2["failed"] == ALL["failed"] == BRIEF["failed"] == 0 and "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
SCREENS = EVIDENCE / "screens-105"
OBS = json.loads((SCREENS / "browser-observations-tasks.json").read_text(encoding="utf-8"))
STEPS = c.fact(steps=OBS["steps"])["steps"]
WIDTHS = [int(v[0]) for v in OBS["viewports"]]  # the order of the file: wide, medium, narrow
assert WIDTHS == [1440, 820, 390] and OBS["themes"] == ["light", "dark"] and OBS["synthetic"] is True, (WIDTHS, OBS["themes"])
assert sorted({r["stage"] for r in OBS["readings"]}) == ["task-done", "task-todo"], sorted({r["stage"] for r in OBS["readings"]})
READING = c.fact(reading={
    "count": len(OBS["readings"]), "pictures": len(list(SCREENS.glob("*.png"))), "files": len(list(SCREENS.glob("browser-observations*.json"))), "browser": OBS["browser"], "widths": WIDTHS,
    "ratios": {mode: round(min(r["minimum_ratio"] for r in OBS["readings"] if r["theme"] == mode), 2) for mode in OBS["themes"]}})["reading"]
assert READING["pictures"] == 72 and READING["files"] == 4 and READING["count"] == 12, READING
assert all(r["contrast_failures"] == 0 and r["unresolved"] == 0 and r["running_motion"] == 0 and r["reflow"] for r in OBS["readings"]), READING
assert {(r["stage"], tuple(r["viewport"]), r["theme"]) for r in OBS["readings"]} == {(s, tuple(v), t) for s in ("task-todo", "task-done") for v in OBS["viewports"] for t in OBS["themes"]}, "every stage at every width in both themes, once"


def ratio(value):
    """A ratio with two decimals and a comma, as the facts register it."""
    return f"{value:.2f}".replace(".", ",")
meta = json.loads((AGENT_DIR / "metadata.json").read_text(encoding="utf-8"))
AGENT = c.fact(agent_tokens=meta["totalTokens"], agent_tool_uses=meta["totalToolUseCount"], agent_seconds=round(meta["totalDurationMs"] / 1000))
WRAPPED = (W / "tmp" / "r105-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
REPORT = (W / "tmp" / "r105-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "duplicated words" in REPORT, (REPORT[:60], len(WRAPPED))
DT = c.log(DLOG)
A = c.pytest_log(DLOG, tree=CODE)["pytest"]
assert DT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and A["exit"] == 0 and "failed" not in A["line"], DT.split("\n")[0]
FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
assert FLOOR == [1234, 759, 475, 43], FLOOR
SUITE_AT = end_hour(DLOG)
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [104, 102, 2, 27, 5, 5], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("12", "13", "107"), sched and sched.groups()
assert "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-60$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, next_review_run=int(sched.group(5)), next_r32=131, counters=values, lines=len(WRAPPED), agent=AGENT,
           fields=15, ordinal="mười bảy")
SECS = c.fact(secs={"suite": comma(str(A["seconds"])), "red": comma(str(RED["seconds"])), "first": comma(str(J1["seconds"])), "all": comma(str(ALL["seconds"])), "brief": comma(str(BRIEF["seconds"])), "solo": comma(str(J2["seconds"]))})["secs"]
RED_N = c.fact(red_failed=RED["failed"], first_failed=J1["failed"])
assert RED_N == {"red_failed": 1, "first_failed": 1} and SECS["solo"] == comma(str(J2["seconds"])), (RED_N, SECS)
# --- section 8: five fields of the AD-60 sheet grow --------------------------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)] and len(BEFORE_LEN) == N["fields"]
trust_text(*(c.rows[i] for i in range(start, end)))
WHAT = ("nhân viên thêm việc với tên, hạn (ghi theo múi giờ của trình duyệt) và người phụ trách, việc quá hạn hiện đúng ở lần đọc, đổi người phụ trách theo phiên bản đang thấy, "
        "ghi hoàn thành một lần rồi việc không nhận thay đổi nữa; ghi hoàn thành từ trang còn giữ phiên bản cũ bị từ chối rồi việc được đọc lại; người liên hệ của khách chỉ đọc")
LIMIT = ("Chưa có API liệt kê nhân viên của tenant cho editor, nên ô người phụ trách chỉ chọn trong những người brief đã nhắc tên hoặc nhận mã nhân viên "
         "(ghi ở trường 15 và ở checkpoint)")
c.brief(HEADING, "6. Scope", f"Tiến độ lượt {AT} ngày {DAY}: giao diện phần bốn (việc của sự kiện) của trang `#/influence` ở `{CODE}`: thêm việc với hạn và người phụ trách, đổi người phụ trách theo phiên bản đã đọc, ghi hoàn thành một lần; hành trình Chromium.")
c.brief(HEADING, "10. Acceptance criteria", f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): giao diện phần bốn (việc của sự kiện của brief đã bàn giao) có hành trình Chromium đạt: {WHAT}. Chưa làm: giao diện phần năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: `tests/browser_influence_execution.py` (ngoài bộ mặc định) bốn hành trình, {ALL['passed']} đạt ở lần chạy lấy ảnh, hành trình việc của sự kiện đỏ trên trang cũ; `tests/browser_influence.py` chạy lại {BRIEF['passed']} đạt; "
        f"bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn không đổi số; ruff đạt trên tệp hành trình; không có fingerprint mới (tệp dưới `app/static`).")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-60l-journey-red.log`, `AD-60l-journey-1.log` (kỳ vọng sai định dạng giờ của chính hành trình), `AD-60l-journey-2.log`, `AD-60l-journeys-all-1.log`, `AD-60l-journey-brief.log`, `AD-60l-default.log`; "
        f"{READING['pictures']} ảnh và {READING['files']} tệp số đo ở `$W/evidence/AD-60/screens-105/`; công cụ `$W/tmp/r105.py`, `r105_patch_test.py`, `r105_patch_test2.py`, `r105_patch_page.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần năm (đo lường kết quả) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt 100), thêm hành trình vào `tests/browser_influence_execution.py` bằng hàm `tools` của tệp ấy (hằng số mới không trùng tên hằng số sẵn có); "
        f"quyết câu hỏi thiết kế còn nợ (sửa một số khai đã ghi nhưng chưa đối soát) trước khi vẽ, sửa phiếu trước mã nếu thêm route; sau đó tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Giới hạn mang theo: {LIMIT}.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
# --- section 7 and section 11 --------------------------------------------------------------------------------------------------------------
R60 = c.rows[c._line(f"| {ITEM} |")]
TAIL60 = "; giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4` (lượt 02:43 ngày 15/12/2026: khối hồ sơ thỏa thuận trong panel thực thi, ba hành trình Chromium 3 đạt); còn giao diện phần bốn, năm, tài liệu và đóng L3 | IN_PROGRESS |"
assert R60.endswith(TAIL60), R60[-260:]
c.swap(f"| {ITEM} |", TAIL60, f"; giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4` (lượt 02:43 ngày 15/12/2026: khối hồ sơ thỏa thuận trong panel thực thi, ba hành trình Chromium 3 đạt), phần bốn ở `{CODE}` (lượt {AT} ngày {DAY}: khối việc của sự kiện trong panel thực thi, bốn hành trình Chromium {ALL['passed']} đạt); còn giao diện phần năm, tài liệu và đóng L3 | IN_PROGRESS |")
risk_rows = [i for i, r in enumerate(c.rows) if r.startswith("| ") and "MKT-14 ở sandbox (AD-09" in r]
assert len(risk_rows) == 1 and c.rows[risk_rows[0]].count("ở `26253da` từ lượt 18:37 ngày 14/12/2026; quyết định của khách gắn với") == 1, risk_rows
c.swap(c.rows[risk_rows[0]][:24], "ở `26253da` từ lượt 18:37 ngày 14/12/2026; quyết định của khách gắn với",
       f"ở `26253da` từ lượt 18:37 ngày 14/12/2026; giao diện phần một, hai, ba và bốn của trang `#/influence` ở `152d649`, `1843293`, `68762f4` và `{CODE}` (trang đọc các phần đã có mã, từ phần ứng viên đến phần việc của sự kiện); quyết định của khách gắn với")
# --- archive: journal and two measurements ------------------------------------------------------------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Giao diện phần bốn (việc của sự kiện của brief đã bàn giao) của trang `#/influence` ở `{CODE}`: khối thứ tư trong panel thực thi — {WHAT}. "
    f"Hành trình Chromium `test_staff_plan_event_tasks_and_finish_them_from_the_page` đỏ trên trang cũ ({RED_N['red_failed']} lỗi, không có khối việc), xanh trên trang mới; một lần chạy đỏ vì kỳ vọng định dạng giờ gõ từ trí nhớ ({RED_N['first_failed']} lỗi ở `AD-60l-journey-1.log`); cả bốn hành trình của tệp {ALL['passed']} đạt ({SECS['all']} s), hành trình brief chạy lại {BRIEF['passed']} đạt ({SECS['brief']} s). "
    f"Ảnh: {READING['pictures']} tệp của bốn hành trình ở {READING['widths'][0]} px, {READING['widths'][1]} px và {READING['widths'][2]} px, sáng và tối, bằng bàn phím, trong đó {READING['count']} tệp của hành trình này (hai trạng thái: «cần làm» và «đã hoàn thành»); tỷ lệ tương phản thấp nhất của hành trình này {ratio(READING['ratios']['light'])} (sáng) và {ratio(READING['ratios']['dark'])} (tối); nhấn-đến-thẻ {STEPS['add_task_to_card_ms']} / {STEPS['stale_finish_to_card_ms']} / {STEPS['finish_to_card_ms']} ms (thêm việc, ghi hoàn thành bị từ chối, ghi hoàn thành), trình duyệt `{READING['browser']}`. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({SECS['suite']} s); sàn không đổi số; không có fingerprint mới. "
    f"Sửa hai dòng bị lặp chữ từ lượt {N['prev']} («dựng giao diện phần bốn dựng giao diện phần bốn» ở «Hạng mục đang làm» và «Việc kế»; bản đọc trọn sổ của lượt này bắt được) và cập nhật dòng rủi ro MKT-14 ở mục 11 (thiếu các commit giao diện). "
    f"Sổ do một tác tử chỉ đọc đọc trọn ({N['lines']} dòng bọc); phiên chính không đọc trọn sổ, đối chiếu bằng delta và đọc từng dòng cần sửa. Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt; lượt thứ {N['ordinal']} liên tiếp báo hoạt động trở lại, mở {GAP} phút sau khi lượt {N['prev']} nhả khóa. "
    f"| `{CODE}` (`app/static/influence-desk.js`, `app/static/influence-desk.css`, `tests/browser_influence_execution.py`) và commit sổ của lượt này | bốn hành trình {ALL['passed']} đạt; hành trình brief {BRIEF['passed']} đạt; bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest) trên cây `{CODE}`; `$W/logs/AD-60l-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: giao diện phần năm (đo lường kết quả) của trang `#/influence` |")
c.measure(f"| Hành trình Chromium của giao diện phần bốn (AD-60), cây `{CODE}` | một hành trình đỏ trên trang cũ ({RED_N['red_failed']} lỗi, {SECS['red']} s); một lần chạy đỏ vì kỳ vọng định dạng giờ của chính hành trình ({RED_N['first_failed']} lỗi, {SECS['first']} s); xanh trên trang mới ({J2['passed']} đạt, {SECS['solo']} s); cả bốn hành trình của tệp: {ALL['passed']} đạt ({SECS['all']} s); hành trình brief: {BRIEF['passed']} đạt ({SECS['brief']} s); "
          f"{READING['pictures']} ảnh của bốn hành trình, {READING['count']} lần đọc tương phản của hành trình việc của sự kiện, không lỗi tương phản, không phép đo nào bỏ ngỏ; nhấn-đến-thẻ thêm việc {STEPS['add_task_to_card_ms']} ms, ghi hoàn thành bị từ chối {STEPS['stale_finish_to_card_ms']} ms, ghi hoàn thành {STEPS['finish_to_card_ms']} ms |")
c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của ba tệp hạng mục), xong lúc {SUITE_AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS['suite']} s); sàn không đổi số |")
# --- section 0: counters, schedule, floor head, test head, previous run, current work, next work, checkpoint ---------------------------
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt \d+ và lượt 104 \(lượt 104 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 103 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười sáu liên tiếp", lich)
assert ACTIVE, lich[-900:]
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp"),
        ("Một trăm bốn lượt định kỳ có khóa tính đến lượt này; trong đó một trăm hai lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
assert words(RUN) == "một trăm năm" and words(values[1] + 1) == "một trăm ba"
# The head of the floor row (the run before this one, on the tree of the root fix) is demoted: the new text ENDS with the whole earlier head.
k = c._line("| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `6dac3ab` \(", c.rows[k])
assert HEADM and c.rows[k].count(HEADM.group(0)) == 1, HEADM
EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {DAY} trên cây sạch `{CODE}` (giao diện phần bốn của {ITEM}: `app/static/influence-desk.js`, `app/static/influence-desk.css` và tệp hành trình `tests/browser_influence_execution.py` mà bộ mặc định không thu thập (AD-38); "
                                      f"lượt này không đổi tệp mã Python dưới `app/` ngoài `app/static` hay `migrations/`): {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS['suite']} s); sàn không đổi số. " + EARLIER)
assert c.rows[k].count(EARLIER) == 1
KHEAD = re.search(r"\(lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, sàn mới sau khi sửa gốc; lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây `[0-9a-f]{7}` dưới sàn 1 đạt;", c.rows[c._line("| Kiểm thử |")])
assert KHEAD, c.rows[c._line("| Kiểm thử |")][:400]
KHEAD3 = re.search(r"\(lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, sàn mới sau khi sửa gốc;", KHEAD.group(0))  # only the first clause is rewritten
c.swap("| Kiểm thử |", KHEAD3.group(0), f"(lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {DAY}, cây `{CODE}`, sàn không đổi số; lượt {KHEAD3.group(1)} ngày {KHEAD3.group(2)} trên cây `{KHEAD3.group(3)}`: sàn mới sau khi sửa gốc;")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Giao diện phần bốn (việc của sự kiện của brief đã bàn giao) của trang `#/influence` ở `{CODE}`: khối thứ tư trong panel thực thi — {WHAT}. "
    f"Hành trình Chromium đỏ trên trang cũ, xanh trên trang mới; một lần chạy đỏ vì kỳ vọng định dạng giờ gõ từ trí nhớ; cả bốn hành trình của tệp {ALL['passed']} đạt, hành trình brief chạy lại {BRIEF['passed']} đạt; {READING['pictures']} ảnh của bốn hành trình ở ba bề rộng, sáng và tối, bằng bàn phím. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt; sàn không đổi số; ruff đạt; không có fingerprint mới. "
    f"Sửa hai dòng bị lặp chữ từ lượt {N['prev']} («Hạng mục đang làm», «Việc kế») và dòng rủi ro MKT-14 ở mục 11. Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp. |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
# The doubled phrase left by run 104 (the change tool cut it away as the common suffix): repaired in both rows before anything else.
assert c.rows[c._line(HD)].count(DUP) == 1 and c.rows[c._line(VK)].count(DUP) == 1, (c.rows[c._line(HD)].count(DUP), c.rows[c._line(VK)].count(DUP))
# The doubled phrase came with the records of the run before this one: it is in the ledger of that commit and in that of no commit before it.
DUP_ORIGIN = c.fact(dup_origin=values[0] if (git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").count(DUP) == 2 and git(repo, "show", f"{PREV}~1:docs/AMC-AUTO-DEV-LEDGER.md").count(DUP) == 0) else 0)["dup_origin"]
assert DUP_ORIGIN == N["prev"] and sum(r.count(DUP) for r in c.rows) == 2, (DUP_ORIGIN, sum(r.count(DUP) for r in c.rows))
c.swap(HD, DUP, "và dựng giao diện phần bốn")
c.swap(VK, DUP, "và dựng giao diện phần bốn")
assert sum(r.count(DUP) for r in c.rows) == 0, "no doubled phrase left in the ledger"
c.swap(HD, "phần ba (hồ sơ thỏa thuận) ở `68762f4` từ lượt 02:43 ngày 15/12/2026; còn giao diện phần bốn, năm, tài liệu",
       f"phần ba (hồ sơ thỏa thuận) ở `68762f4` từ lượt 02:43 ngày 15/12/2026, phần bốn (việc của sự kiện) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần năm, tài liệu")
PLAN5 = f"lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần năm (đo lường kết quả; quyết câu hỏi thiết kế còn nợ về sửa một số khai trước khi vẽ)"
c.swap(HD, "Việc kế: lượt 105 lấy khóa bằng mã `AD-60` và dựng giao diện phần bốn (việc của sự kiện) của trang",
       f"Việc kế: {PLAN5} của trang")
c.swap(VK, "Việc kế: lượt 105 lấy khóa bằng mã `AD-60` và dựng giao diện phần bốn (việc của sự kiện) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4`), rồi giao diện phần năm (mã phần một ở",
       f"Việc kế: {PLAN5} của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `152d649`, phần hai ở `1843293`, phần ba ở `68762f4`, phần bốn ở `{CODE}`); sau phần năm, với mã của năm phần (phần một ở")
c.swap(HD, "(quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi giao diện phần năm, tài liệu", "(quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi tài liệu")
KE = "| Kế tiếp |"
KE_OLD = "bộ mặc định không chạy lại vì mã không đổi) |"
assert c.rows[c._line(KE)].count(KE_OLD) == 1 and c.rows[c._line(KE)].endswith(KE_OLD)
c.swap(KE, KE_OLD, f"bộ mặc định không chạy lại vì mã không đổi); Lượt {RUN} ({AT}): giao diện phần bốn (việc của sự kiện) của AD-60 (`{CODE}`): hành trình đỏ trên trang cũ rồi bốn hành trình {ALL['passed']} đạt, hành trình brief {BRIEF['passed']} đạt, bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn không đổi số; sửa hai dòng bị lặp chữ từ lượt {N['prev']} |")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        ("Việc ưu tiên: lượt 105 lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;", f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;"),
        ("phần ba ở `68762f4`) và dựng giao diện phần bốn (việc của sự kiện) của trang", f"phần ba ở `68762f4`, phần bốn ở `{CODE}`) và dựng giao diện phần năm (đo lường kết quả) của trang"),
        ("`$W/tmp/r103.py` cho lượt sửa gốc một rủi ro đã ghi ở mục 11 bằng phép thử hồi quy tất định, `$W/tmp/r101.py`",
         "`$W/tmp/r103.py` cho lượt sửa gốc một rủi ro đã ghi ở mục 11 bằng phép thử hồi quy tất định, `$W/tmp/r105.py` cho lượt thêm một phần trang, sửa hai dòng bị lặp chữ và cập nhật dòng rủi ro, `$W/tmp/r101.py`"),
        ("chạy đỏ trên trang cũ rồi vẽ; chỉ chạy lại sau khi script vá thoát 0", f"chạy đỏ trên trang cũ rồi vẽ (lỗi của lượt {RUN}: một kỳ vọng về định dạng giờ gõ từ trí nhớ; đọc định dạng ấy ở một thẻ đã có của trang); chỉ chạy lại sau khi script vá thoát 0"),
        ("người liên hệ của khách chỉ thấy form quyết định. (3) tài liệu", f"người liên hệ của khách chỉ thấy form quyết định. {LIMIT}. (3) tài liệu"),
        ("tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 105", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}"),
        ("`active` ở đầu lượt 103 và lượt 104 (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert "`$W/tmp/r105.py` cho lượt thêm một phần trang, sửa hai dòng bị lặp chữ và cập nhật dòng rủi ro" in c.rows[c._line(CP)], "the model of this run is named in the priority list of the checkpoint"
c.lesson(f"Một phép thay có đếm vẫn có thể để lại chữ lặp: công cụ xem trước cắt tiền tố và hậu tố chung, nên khi chữ mới kết thúc đúng bằng những chữ mở đầu phần giữ lại thì chỗ lặp nằm ngoài phần in, nên phải đọc thêm mấy chữ hai bên phần giữa (lượt {N['prev']}: «dựng giao diện phần bốn dựng giao diện phần bốn» ở hai dòng, spot check của lượt đó không bắt được; bản đọc trọn sổ của lượt {RUN} bắt được). "
         f"Khi viết kỳ vọng về định dạng giờ, đọc định dạng ấy ở một thẻ đã có của trang (lượt {RUN}: «09:30 20/12/26»), không gõ từ trí nhớ. Lượt {RUN}.")
FACTS = {"run": RUN, "head": H, "code": CODE, "calls": CALLS, "app": APPF, "lock": LOCKFULL.group(0), "gap": GAP, "floor": FLOOR, "suite": A, "journeys": {"red": RED, "first": J1, "solo": J2, "all": ALL, "brief": BRIEF},
         "steps": STEPS, "screens": READING, "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": dict(tally)},
         "agent": AGENT, "grown": GROWN}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())
