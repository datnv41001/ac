"""Run 100: the page of AD-60, part one (the execution panel of a handed-over brief: prospects), committed on its own before this
script runs. No Python under app/ or migrations/ changed, so the fingerprint stays. The script appends to four fields of the sheet of
AD-60 (within the caps of review 10), records the screen-route-role table as a decision, the journal row, three measurements and one
lesson; the default suite ran on the clean tree of the item commit and the floor keeps its numbers.
Usage: r100.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROV = "--provisional" in sys.argv[3:]  # a dry run may read a placeholder of the default-suite log
assert not PROV or DRY, "the provisional placeholder is for dry runs only"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, summary_of  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-60i", "dea3af6", "152d649", "AD-60"
DLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"
FILES = ["app/static/influence-desk.css", "app/static/influence-desk.js", "tests/browser_influence_execution.py"]
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r100")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value == 100:
        return "một trăm"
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


def verdict(name):
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log; None where the line names none."""
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


# --- facts: Git, the lock, the model, the automation, the suites and the journeys of the run -------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(FILES)})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LOCK = c.fact(lock_at=LOCKFULL.group(2)[:5])["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60h-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-1.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-pre.log")
DT = c.log(DLOG)
D = c.pytest_log(DLOG, tree=CODE)["pytest"]
assert D["exit"] == 0 and DT.rstrip().split("\n")[-1].startswith("suite end "), D
FLOOR = c.fact(floor=[D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]])["floor"]
assert FLOOR == [1232, 758, 474, 43], FLOOR
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","), collected=D["passed"] + D["skipped"])["seconds_comma"]
RED = verdict(f"{PREFIX}-journey-red.log")
LAST, EVID, OLD = verdict(f"{PREFIX}-journey-8.log"), verdict(f"{PREFIX}-journey-9.log"), verdict(f"{PREFIX}-journey-old.log")
RUNS = c.fact(runs={n: verdict(f"{PREFIX}-journey-{n}.log") for n in range(1, 9)})["runs"]
assert (RED[0], RED[1]) == ("1", None) and "Pha thực thi" in c.log(f"{PREFIX}-journey-red.log"), RED
assert [(RUNS[n][0], RUNS[n][1]) for n in range(1, 9)] == [("1", None), ("1", None), ("1", None), ("1", None), ("1", None), ("1", None), ("1", None), (None, "1")], RUNS
assert (LAST[0], LAST[1]) == (None, "1") and (EVID[0], EVID[1]) == (None, "1") and (OLD[0], OLD[1]) == (None, "1"), (LAST, EVID, OLD)
SCREENS = W / "evidence" / "AD-60" / "screens-100"
shots = sorted(p.name for p in SCREENS.glob("*.png"))
assert len(shots) == 24 and len({s.split("-")[0] for s in shots}) == 4, shots[:3]
OBS = json.loads((SCREENS / "browser-observations.json").read_text(encoding="utf-8"))
MEAS = c.fact(steps=OBS["steps"], stages=len({s.split("-")[0] for s in shots}), shots=len(shots), readings=len(OBS["readings"]))
STEP = MEAS["steps"]
c.fact(browser=OBS.get("browser"))
assert set(STEP) == {"add_to_list_ms", "shortlist_to_list_ms", "stale_decide_to_list_ms", "decide_to_list_ms", "contacted_to_list_ms"}, STEP
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [99, 97, 2, 27, 0, 0], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("12", "13", "107"), sched and sched.groups()
assert "lần rà 32 gần nhất ở đầu lượt 22:04 ngày 14/12/2026 (lần thứ ba), lần kế ở đầu lượt 131 " in lich
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 23, 35, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
TALLY = c.tally_folded()["tally"]
assert TALLY == values[3] == 27, TALLY
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_run=int(sched.group(5)), next_r32=131, since8=values[4], since32=values[5],
           counters=values, review_run=99, pg_run=73, lines=493, failed_run=98, agent_tokens=205052, agent_tool_uses=9)
T = c.fact(routes=29, staff=16, client=2, reads=11, parts=[4, 4, 3, 3, 2], journey_runs=8, red_runs=7, page_defects=2, test_faults=3, screen=[1440, 820, 390],
           cap10=700, cap11=500, line_cap=60, status=[404, 409], old_reviews=[10, 11], part=1, parts_left=[2, 3, 4, 5], items=26, versions=6)
# --- the sheet of AD-60 (ledger section 8): four fields grow by what this run measured, within the caps of review 10 -----------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
BEFORE = {n: len(row) for n, row in FIELDS.items()}
c.swap("Ưu tiên bậc 3, phần ngoài tín hiệu nghiệm thu của MKT-14", "thứ tự của review 8 lần thứ 11 (sau `AD-57`: AD-60, rồi AD-59)", f"thứ tự của review 8 lần thứ {N['review_no']} (AD-60, rồi AD-59)")
trust_text(FIELDS["10"], FIELDS["11"], FIELDS["14"], FIELDS["15"])  # the numbers already in the four fields stay trusted
c.brief(HEADING, "10. Acceptance criteria", f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): giao diện phần một (ứng viên của brief đã bàn giao) có hành trình Chromium đạt: nhân viên thêm, sửa, chuyển danh sách; người liên hệ của khách quyết định theo phiên bản và digest; quyết định trên bản cũ bị từ chối rồi trang đọc lại; từ chối có lý do và không còn tính sau khi sửa; ghi kết quả ngoài hệ thống chỉ trên ứng viên được chấp thuận ở nội dung hiện tại; {T['screen'][0]} px, {T['screen'][1]} px và {T['screen'][2]} px, sáng và tối, bằng bàn phím. Chưa làm: giao diện phần hai đến năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements", f"Lượt {RUN}: `tests/browser_influence_execution.py` (ngoài bộ mặc định) {EVID[1]} đạt ở lần chạy cuối, đỏ trên trang cũ; `tests/browser_influence.py` chạy lại {OLD[1]} đạt; bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn không đổi số; ruff đạt; không có fingerprint mới (tệp dưới `app/static`).")
c.brief(HEADING, "14. Required evidence", f"Thêm lượt {RUN}: `$W/logs/AD-60i-journey-red.log`, `AD-60i-journey-1.log` đến `AD-60i-journey-9.log`, `AD-60i-journey-old.log`, `AD-60i-default.log`; ảnh và số đo ở `$W/evidence/AD-60/screens-100/`; bảng route đọc bằng `$W/tmp/r100_routes.py`; công cụ `$W/tmp/r100.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {RUN}: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần hai (bản thảo) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt {RUN}), rồi giao diện phần ba đến năm, mỗi lượt một phần nếu gọn; sau đó tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Câu hỏi thiết kế còn nợ giữ nguyên: chưa có đường sửa một số khai đã ghi nhưng chưa đối soát.")
FIELDS2 = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
GROWN = c.fact(grown={n: len(FIELDS2[n]) - BEFORE[n] for n in FIELDS})["grown"]
assert GROWN["10"] <= T["cap10"] and GROWN["11"] <= T["cap11"] and GROWN["10"] > 0 and GROWN["11"] > 0, GROWN
# --- archive: decision, journal, measurements ---------------------------------------------------------------------------------------------------
c.decision(f"| {DAY} | Bảng màn hình ↔ route ↔ vai của phần thực thi brief trên trang `#/influence`, đọc từ mã server (`$W/tmp/r100_routes.py`, {T['routes']} route của `app/influence_execution.py`): (1) mọi thành viên đọc được brief đọc {T['reads']} route GET (danh sách và chi tiết ứng viên, bản thảo, hồ sơ thỏa thuận, việc của sự kiện, đo lường và tổng hợp); "
           f"(2) nhân viên từ vai editor ghi {T['staff']} route (ứng viên {T['parts'][0]}: thêm, sửa, chuyển danh sách, ghi kết quả ngoài hệ thống; bản thảo {T['parts'][1]}: thêm, lập bản, kiểm phạm vi, đánh dấu đã kiểm; hồ sơ thỏa thuận {T['parts'][2]}: thêm dòng, lập bản, ghi bước hợp đồng; việc {T['parts'][3]}: thêm, đổi người phụ trách, hoàn thành; đo lường {T['parts'][4]}: thêm, ghi biên lai); "
           f"(3) chỉ người liên hệ của khách quyết định {T['client']} route (quyết định ứng viên, duyệt hồ sơ thỏa thuận), vai khác nhận 404. Panel thực thi nằm trong thẻ brief đã bàn giao, mỗi phần một khối; mỗi hành động chỉ hiện với vai mà API nhận; từ chối 409 thì đọc lại danh sách trước khi thử lại "
           f"| Thêm {T['routes']} route đã có mã mà chưa có trang nào; bảng dựng trước khi vẽ giữ đúng vai ở cả năm phần (quy định (f) của review 11, quyết định của review 8 lần thứ 12) "
           f"| Một trang riêng cho phần thực thi (đổi hướng khỏi trang brief; mất ngữ cảnh «pha thực thi mở ra từ lượt bàn giao»); mỗi phần tự dựng mà không có bảng chung | Bảng đọc từ câu lệnh `require_tenant` của từng route có thể sót một điều kiện nằm trong hàm (ví dụ brief phải đã bàn giao): hành trình của từng phần phải chạm cả câu từ chối | Vòng tự động (quyết định kỹ thuật, đảo ngược được; chủ dự án có thể bác) |")
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Giao diện phần một của AD-60 (`{CODE}`): panel «Pha thực thi» trong thẻ brief đã bàn giao, khối ứng viên. Nhân viên thêm ứng viên (mười trường), sửa nội dung từ phiên bản đã đọc, chuyển danh sách, ghi kết quả ngoài hệ thống; người liên hệ của khách chấp thuận hoặc từ chối (có lý do) theo phiên bản và digest đang thấy; từ chối 409 thì đọc lại danh sách. "
    f"Hành trình Chromium `tests/browser_influence_execution.py`: đỏ trên trang cũ ở bước một, {T['journey_runs']} lần chạy trên trang mới ({T['red_runs']} đỏ: {T['page_defects']} lỗi của trang (ô lý do bị bắt buộc cả khi chấp thuận; tiêu điểm rơi vào nút trong ô đóng), {T['test_faults']} lỗi của phép thử), lần thứ {T['journey_runs']} đạt; chạy lại để lấy ảnh: {EVID[1]} đạt ({EVID[4]} s); {MEAS['stages']} màn × ba độ rộng × sáng tối, {MEAS['readings']} lần đọc tương phản đạt; hành trình brief có sẵn chạy lại {OLD[1]} đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({SECS} s), sàn không đổi số; ruff đạt; không đổi tệp Python dưới `app/` hay `migrations/`, không fingerprint mới. Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười hai liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt {N['prev']} nhả khóa). "
    f"| `{CODE}` (trang `app/static/influence-desk.js`, `app/static/influence-desk.css`, hành trình) và commit sổ của lượt này | hành trình {EVID[1]} đạt, {MEAS['shots']} ảnh và `browser-observations.json` ở `$W/evidence/AD-60/screens-100/`; bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest) trên cây `{CODE}`; `$W/logs/AD-60i-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: giao diện phần hai (bản thảo) của trang `#/influence` |")
c.measure(f"| Hành trình `tests/browser_influence_execution.py` (Chromium {OBS.get('browser', '')}, ngoài bộ mặc định), cây `{CODE}`, lượt {AT} ngày {DAY} | {EVID[1]} đạt, 0 lỗi ({EVID[4]} s theo pytest) ở lần chạy lấy ảnh; trước đó trên trang đã commit: {RED[0]} lỗi ở bước một (thẻ brief đã bàn giao chưa có «Pha thực thi»); trên trang mới {T['journey_runs']} lần chạy, {T['red_runs']} đỏ rồi {LAST[1]} đạt ({LAST[4]} s). "
          f"{MEAS['stages']} màn (đang nghiên cứu, đã chấp thuận, đã sửa, đã thỏa thuận) × {T['screen'][0]} px, {T['screen'][1]} px, {T['screen'][2]} px × sáng và tối: {MEAS['readings']} lần đọc tương phản, 0 lỗi, tràn ngang 0, animation đang chạy 0; {MEAS['shots']} ảnh. Thời gian từ bấm tới danh sách đổi (ms, dữ liệu tổng hợp): thêm {STEP['add_to_list_ms']}, chuyển danh sách {STEP['shortlist_to_list_ms']}, quyết định trên bản cũ tới lúc đọc lại {STEP['stale_decide_to_list_ms']}, quyết định tới danh sách {STEP['decide_to_list_ms']}, ghi đã liên hệ {STEP['contacted_to_list_ms']} |")
c.measure(f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`, lượt {AT} ngày {DAY} | {OLD[1]} đạt ({OLD[4]} s): thẻ brief đã bàn giao vẫn không đưa nút nào cho tới khi panel thực thi được mở |")
c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của ba tệp hạng mục), lượt {AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s). So với sàn trước đó: không đổi số; tệp hành trình mới không thuộc bộ mặc định (AD-38) |")
# --- the ledger: section 7, section 0, floors, next work, checkpoint --------------------------------------------------------------------------
row60 = c.rows[c._line(f"| {ITEM} |")]
TAIL60 = re.search(r"còn giao diện phần một đến năm, tài liệu và đóng L3 \| IN_PROGRESS \|$", row60)
assert TAIL60, row60[-200:]
c.swap(f"| {ITEM} |", TAIL60.group(0), f"giao diện phần một ở `{CODE}` (lượt {AT} ngày {DAY}: panel thực thi, khối ứng viên, hành trình Chromium {EVID[1]} đạt); còn giao diện phần hai đến năm, tài liệu và đóng L3 | IN_PROGRESS |")
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt 98 và lượt 99 \(lượt 99 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 98 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười một liên tiếp báo hoạt động trở lại", lich)
assert ACTIVE
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ mười hai liên tiếp báo hoạt động trở lại"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
assert words(RUN) == "một trăm" and words(values[1] + 1) == "chín mươi tám"
k = c._line("| Sàn test |")
trust_text(c.rows[k])
HEAD = "Mặc định (SQLite): chạy lại ở lượt 18:37 ngày 14/12/2026 trên cây sạch `26253da` ("
assert c.rows[k].count(HEAD) == 1
c.swap("| Sàn test |", HEAD, f"Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (giao diện phần một của AD-60: `app/static/influence-desk.js`, `app/static/influence-desk.css` và tệp hành trình `tests/browser_influence_execution.py` mà bộ mặc định không thu thập (AD-38); lượt này không đổi tệp mã Python dưới `app/` hay `migrations/`): "
       f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s). So với sàn trước đó (758 đạt, 474 bỏ qua): không đổi số. Trước đó, lượt 18:37 ngày 14/12/2026 trên cây sạch `26253da` (")
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KT = re.search(r"lượt 18:37 ngày 14/12/2026, cây `26253da`", kt)
assert KT and kt.count(KT.group(0)) == 1, bool(KT)
c.swap("| Kiểm thử |", KT.group(0), f"lượt {AT} ngày {DAY}, cây `{CODE}`")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Giao diện phần một của hạng mục ở `{CODE}`: panel «Pha thực thi» trong thẻ brief đã bàn giao, khối ứng viên (thêm, sửa, chuyển danh sách, khách quyết định theo phiên bản và digest, ghi kết quả ngoài hệ thống). "
    f"Hành trình Chromium mới {EVID[1]} đạt sau {T['red_runs']} lần đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử), đỏ trên trang cũ; hành trình brief có sẵn chạy lại {OLD[1]} đạt. Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, sàn không đổi số; ruff đạt. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười hai liên tiếp |"))
DL = "| Hạng mục đang làm |"
c.swap(DL, "còn giao diện phần một đến năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab.",
       f"giao diện phần một (ứng viên của brief đã bàn giao) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần hai đến năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab.")
c.swap(DL, "Việc kế: lượt 100 lấy khóa bằng mã `AD-60` và làm trang `#/influence` của cả năm phần theo bảng màn hình ↔ route ↔ vai (review 8 lần thứ 12), rồi tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab.",
       f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần hai (bản thảo) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt {RUN}; thứ tự của review 8 lần thứ {N['review_no']}), rồi các phần ba đến năm, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab.")
VK = "| Việc kế |"
c.swap(VK, "Việc kế: lượt 100 lấy khóa bằng mã `AD-60` và làm trang `#/influence` của cả năm phần (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`), rồi tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ), rồi AD-59 theo review 8 lần thứ 12;",
       f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần hai (bản thảo) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `{CODE}`), rồi giao diện phần ba đến năm (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`), tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `{ITEM}` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ), rồi AD-59 theo review 8 lần thứ 12;")
knext = c.rows[c._line("| Kế tiếp |")]
trust_text(knext)
c.tail("| Kế tiếp |", "; Lượt 99 (22:04): review quản trị lần thứ 12 và lần rà 32 lần thứ ba, tám dòng lỗi thời của sổ sửa lại",
       f"; Lượt 99 (22:04): review quản trị lần thứ 12 và lần rà 32 lần thứ ba, tám dòng lỗi thời của sổ sửa lại; Lượt {RUN} ({AT}): giao diện phần một của AD-60 (ứng viên của brief đã bàn giao, hành trình Chromium {EVID[1]} đạt, bảng màn hình ↔ route ↔ vai cho {T['routes']} route, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("(3) tài liệu `docs/INFLUENCE-OPERATIONS.md`")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`, `influence_versions=[1, 2, 3, 4, 5, 6]`; giao diện phần một ở `{CODE}`) và dựng giao diện phần hai (bản thảo) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt {RUN}; mẫu: `$W/tmp/r100.py` cho lượt chỉ có giao diện của một hạng mục đã mở). "
    f"Thứ tự: (0) Bài học lượt {N['prev'] - 1} giữ hiệu lực: đọc `date` ngay sau khi lấy khóa, sau mỗi bước và ngay khi một tác tử chạy nền trả lời; khóa tới sáu mươi phút mà còn việc thì dừng ở trạng thái nhất quán (một phần trang một lượt là đủ tiến triển). "
    f"(1) TRƯỚC khi vẽ mỗi phần: đọc route của phần đó ở `app/influence_execution.py` (bảng đủ ở lưu trữ phần B), mở `tests/browser_influence_execution.py` (mẫu của phần một: `named`, `open_panel`, `audit`), viết bước mới vào đúng tệp ấy, chạy đỏ trên trang cũ rồi vẽ; nút nằm trong `<details>` đóng không được tính là đang hiện khi trả tiêu điểm (lỗi của lượt {RUN}). "
    f"(2) mỗi phần: hành trình Chromium ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím; import fixture `client` của `tests/browser_c3_content_gate.py`; đợi hết animation ở chế độ giảm chuyển động; nhân viên từ vai editor mới thấy form ghi, người liên hệ của khách chỉ thấy form quyết định. "
)
REST = CP[a1:]
SCHEDOLD = "Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt 98 và lượt 99 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 100, không tự tạo lịch mới."
assert REST.count(SCHEDOLD) == 1
REST = REST.replace(SCHEDOLD, f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới.")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Trong Chromium một nút nằm trong `<details>` đóng vẫn có `offsetParent`, nên «đang hiện» phải hỏi có tổ tiên `details` chưa mở hay không trước khi trả tiêu điểm: lượt {RUN} đặt tiêu điểm vào nút không thấy và không có gì được tập trung. Mỗi trường do hàm dựng biểu mẫu đã `required`: trường chỉ bắt buộc theo điều kiện phải đặt lại `required=false` ngay khi dựng (ô lý do từ chối chặn cả quyết định chấp thuận). Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "page part one (no Python change)", "code": CODE, "prev": PREV, "lock": LOCKFULL.group(2), "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "floor": FLOOR, "journey": {"red": RED, "last": LAST, "evidence": EVID, "old": OLD, "runs": RUNS},
             "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE, "files": sorted(FILES), "steps": STEP, "shots": len(shots),
             "readings": len(OBS["readings"]), "grown": GROWN, "sheet_before": BEFORE, "facts": T}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-100.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
