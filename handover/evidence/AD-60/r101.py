"""Run 101: the page of AD-60, part two (drafts in the execution panel of a handed-over brief), committed on its own before this
script runs. No Python under app/ or migrations/ changed, so the fingerprint stays. The script appends to four fields of the sheet of
AD-60 (within the caps of review 12), records the design of the drafts block as a decision, the journal row, three measurements and one
lesson; the default suite ran on the clean tree of the item commit and the floor keeps its numbers.
Usage: r101.py <repo> <W> [--dry] [--provisional]"""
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
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, CODE, ITEM, PAGE1 = "AD-60j", "adc6999", "1843293", "AD-60", "152d649"
DLOG = f"{PREFIX}-default-provisional.log" if PROV else f"{PREFIX}-default.log"
FILES = ["app/static/influence-desk.css", "app/static/influence-desk.js", "tests/browser_influence_execution.py"]
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r101")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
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
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60i-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-1.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-pre.log")
DT = c.log(DLOG)
D = c.pytest_log(DLOG, tree=CODE)["pytest"]
assert D["exit"] == 0 and DT.rstrip().split("\n")[-1].startswith("suite end "), D
FLOOR = c.fact(floor=[D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]])["floor"]
assert FLOOR == [1232, 758, 474, 43], FLOOR
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","), collected=D["passed"] + D["skipped"])["seconds_comma"]
# The drafts journey: red on the committed page (the panel held the prospects block only); runs 1 and 2 of the new page with the
# drafts journey alone, runs 3 and 4 with both journeys of the file; run 4 is the one that took the pictures.
RED = verdict(f"{PREFIX}-journey-red.log")
FIRST, BOTH = verdict(f"{PREFIX}-journey-2.log"), verdict(f"{PREFIX}-journey-4.log")
RUNS = c.fact(runs={n: verdict(f"{PREFIX}-journey-{n}.log") for n in range(1, 5)})["runs"]
assert (RED[0], RED[1]) == ("1", None) and "bản thảo nào" in c.log(f"{PREFIX}-journey-red.log"), RED
assert [(RUNS[n][0], RUNS[n][1]) for n in range(1, 5)] == [("1", None), (None, "1"), ("1", "1"), (None, "2")], RUNS
assert "NameError" in c.log(f"{PREFIX}-journey-red0-refactor.log"), "the run before the red one stopped on the test file itself"
assert (FIRST[0], FIRST[1]) == (None, "1") and (BOTH[0], BOTH[1]) == (None, "2"), (FIRST, BOTH)
OLD = verdict(f"{PREFIX}-journey-old.log")
assert (OLD[0], OLD[1]) == (None, "1"), OLD
SCREENS = W / "evidence" / "AD-60" / "screens-101"
shots = sorted(p.name for p in SCREENS.glob("*.png"))
assert len(shots) == 42, shots[:3]
OBS1 = json.loads((SCREENS / "browser-observations.json").read_text(encoding="utf-8"))
OBS = json.loads((SCREENS / "browser-observations-drafts.json").read_text(encoding="utf-8"))
assert OBS1.get("browser") == OBS.get("browser") and len(OBS1["readings"]) == 24 and len(OBS["readings"]) == 18, (len(OBS1["readings"]), len(OBS["readings"]))
STAGES = sorted({r["stage"] for r in OBS1["readings"] + OBS["readings"]})
assert len(STAGES) == 7 and len({(r["stage"], *r["viewport"], r["theme"]) for r in OBS1["readings"] + OBS["readings"]}) == 42, STAGES
MEAS = c.fact(steps=OBS["steps"], stages=len(STAGES), shots=len(shots), readings=len(OBS["readings"]), readings_all=len(OBS["readings"]) + len(OBS1["readings"]))
STEP = MEAS["steps"]
c.fact(browser=OBS.get("browser"))
assert set(STEP) == {"add_draft_to_card_ms", "scope_check_to_card_ms", "stale_revise_to_card_ms"}, STEP
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [100, 98, 2, 27, 1, 1], values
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
           counters=values, pg_run=73, lines=496, agent_tokens=562451, agent_tool_uses=12, agent_seconds=349)
T = c.fact(routes=29, staff=16, client=2, reads=11, part=2, journey_runs=4, red_runs=2, page_defects=0, test_faults=2, screen=[1440, 820, 390],
           cap10=700, cap11=500, draft_routes=6, draft_writes=4, design_run=94, ruff_repo=285)
AT100 = dict(line.split("=", 1) for line in (EVIDENCE / "labels-100.txt").read_text(encoding="utf-8").split("\n") if "=" in line)["AT"]
# --- the sheet of AD-60 (ledger section 8): four fields grow by what this run measured, within the caps of review 12 -----------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
BEFORE = {n: len(row) for n, row in FIELDS.items()}
assert BEFORE == {"1": 256, "2": 1741, "3": 1081, "4": 1169, "5": 264, "6": 2660, "7": 773, "8": 1776, "9": 3900, "10": 3985, "11": 2760, "12": 853, "13": 427, "14": 2206, "15": 3145}, BEFORE
trust_text(FIELDS["10"], FIELDS["11"], FIELDS["14"], FIELDS["15"])  # the numbers already in the four fields stay trusted
c.brief(HEADING, "10. Acceptance criteria", f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): giao diện phần hai (bản thảo của brief đã bàn giao) có hành trình Chromium đạt: nhân viên thêm bản thảo, lập phiên bản mới từ digest đã đọc, kiểm phạm vi nêu đúng trích dẫn và số liệu không có trong nội dung khách đã duyệt, đánh dấu đã kiểm chỉ khi bản hiện tại trong phạm vi; sửa bản thì lần kiểm và dấu đã kiểm cũ không còn tính; người liên hệ của khách chỉ đọc. Chưa làm: giao diện phần ba đến năm, tài liệu module và đóng L3.")
c.brief(HEADING, "11. Test requirements", f"Lượt {RUN}: `tests/browser_influence_execution.py` (ngoài bộ mặc định) hai hành trình, {BOTH[1]} đạt ở lần chạy lấy ảnh, hành trình bản thảo đỏ trên trang cũ; `tests/browser_influence.py` chạy lại {OLD[1]} đạt; bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn không đổi số; ruff đạt trên tệp đã đổi; không có fingerprint mới (tệp dưới `app/static`).")
c.brief(HEADING, "14. Required evidence", f"Thêm lượt {RUN}: `$W/logs/AD-60j-journey-red.log`, `AD-60j-journey-1.log` đến `AD-60j-journey-4.log`, `AD-60j-journey-old.log`, `AD-60j-default.log`; ảnh và hai tệp số đo ở `$W/evidence/AD-60/screens-101/`; công cụ `$W/tmp/r101.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {RUN}: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần ba (hồ sơ thỏa thuận) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt {N['prev']}), thêm hành trình vào `tests/browser_influence_execution.py` bằng hàm `tools` của tệp ấy, rồi giao diện phần bốn, năm; sau đó tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab. Câu hỏi thiết kế còn nợ giữ nguyên: chưa có đường sửa một số khai đã ghi nhưng chưa đối soát; ngày giờ, địa chỉ và số điện thoại trong thư vẫn bị luật kiểm đếm là số liệu (trang nêu đúng chuỗi tìm thấy).")
FIELDS2 = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", c.rows[i])}
GROWN = c.fact(grown={n: len(FIELDS2[n]) - BEFORE[n] for n in FIELDS})["grown"]
assert GROWN["10"] <= T["cap10"] and GROWN["11"] <= T["cap11"] and GROWN["10"] > 0 and GROWN["11"] > 0, GROWN
# --- archive: decision, journal, measurements ---------------------------------------------------------------------------------------------------
c.decision(f"| 2026-12-14 | Khối bản thảo trong panel thực thi của trang `#/influence` ({T['draft_routes']} route phần hai: {T['draft_writes']} ghi của nhân viên từ vai editor và hai lần đọc), đọc từ mã server của `app/influence_execution.py`: thẻ bản thảo nêu số phiên bản và digest, nguyên văn hiện tại, lịch sử phiên bản và lịch sử kiểm (mới nhất trước); dòng kiểm phạm vi lấy lần kiểm mới nhất của bản hiện tại; ngoài phạm vi thì liệt kê đúng từng trích dẫn và số liệu tìm thấy; nút «Đánh dấu đã kiểm» chỉ hiện khi bản hiện tại trong phạm vi và chưa được đánh dấu; «Lập phiên bản mới» gửi số phiên bản và digest đang thấy; hai danh sách (ứng viên, bản thảo) đọc lần lượt; mỗi phần một khối, tiêu đề panel chỉ còn «Pha thực thi» "
           f"| Người dùng cần thấy vì sao một bản chưa thể đánh dấu đã kiểm và cần sửa từ đúng bản đã đọc; cơ sở dữ liệu tệp của hành trình nhận một yêu cầu mỗi lần "
           f"| Đọc hai danh sách song song (nhanh hơn một chút nhưng đưa vào trang một kiểu gọi song song chưa đo trên cơ sở dữ liệu tệp); một trang riêng cho bản thảo (mất ngữ cảnh của brief) "
           f"| Trang tin máy chủ: nếu luật kiểm đổi, tên «Trích dẫn» và «Số liệu» vẫn theo loại mà máy chủ trả; chuỗi ngày giờ, địa chỉ, số điện thoại hiện dưới nhãn «Số liệu» (câu hỏi thiết kế của lượt {T['design_run']} còn nợ) "
           f"| Vòng tự động (quyết định kỹ thuật, đảo ngược được; chủ dự án có thể bác) |")
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Giao diện phần hai của AD-60 (`{CODE}`): khối bản thảo trong panel «Pha thực thi» của thẻ brief đã bàn giao. Nhân viên thêm bản thảo (loại, tiêu đề, nội dung), lập phiên bản mới từ số phiên bản và digest đang thấy, kiểm phạm vi, đánh dấu đã kiểm chỉ khi bản hiện tại trong phạm vi; người liên hệ của khách chỉ đọc nguyên văn và kết quả kiểm. "
    f"Hành trình Chromium của phần hai trong `tests/browser_influence_execution.py`: đỏ trên trang cũ (panel chưa có khối bản thảo); trên trang mới {T['journey_runs']} lần chạy, {T['red_runs']} đỏ (0 lỗi của trang, {T['test_faults']} lỗi của phép thử: đọc chữ trong ô đóng bằng `inner_text`, khẳng định khối đặt trước khi mở panel), lần thứ {T['journey_runs']} đạt với cả hai hành trình ({BOTH[1]} đạt, {BOTH[4]} s); {MEAS['stages']} màn × ba độ rộng × sáng tối, {MEAS['readings_all']} lần đọc tương phản đạt; hành trình brief có sẵn chạy lại {OLD[1]} đạt. "
    f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({SECS} s), sàn không đổi số; ruff đạt trên tệp đã đổi (cả cây còn {T['ruff_repo']} cảnh báo ruff ở thư mục lượt này không chạm); không đổi tệp Python dưới `app/` hay `migrations/`, không fingerprint mới. Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc). Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười ba liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt {N['prev']} nhả khóa). "
    f"| `{CODE}` (trang `app/static/influence-desk.js`, `app/static/influence-desk.css`, hành trình) và commit sổ của lượt này | hai hành trình {BOTH[1]} đạt, {MEAS['shots']} ảnh và hai tệp số đo ở `$W/evidence/AD-60/screens-101/`; bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest) trên cây `{CODE}`; `$W/logs/AD-60j-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: giao diện phần ba (hồ sơ thỏa thuận) của trang `#/influence` |")
c.measure(f"| Hai hành trình của `tests/browser_influence_execution.py` (Chromium {OBS.get('browser', '')}, ngoài bộ mặc định), cây `{CODE}`, lượt {AT} ngày {DAY} | {BOTH[1]} đạt, 0 lỗi ({BOTH[4]} s theo pytest) ở lần chạy lấy ảnh; hành trình phần hai trên trang đã commit: {RED[0]} lỗi ở bước một (panel chưa có khối bản thảo); trên trang mới {T['journey_runs']} lần chạy ({RUNS[1][0]} lỗi và {RUNS[3][0]} lỗi ở hai lần đỏ, rồi {FIRST[1]} đạt ở lần hai và {BOTH[1]} đạt ở lần bốn). "
          f"{MEAS['stages']} màn (bốn của phần một, ba của phần hai: ngoài phạm vi, đã kiểm, người liên hệ đọc) × {T['screen'][0]} px, {T['screen'][1]} px, {T['screen'][2]} px × sáng và tối: {MEAS['readings_all']} lần đọc tương phản, 0 lỗi, tràn ngang 0, animation đang chạy 0; {MEAS['shots']} ảnh. Thời gian từ bấm tới thẻ đổi (ms, dữ liệu tổng hợp, phần hai): thêm bản thảo {STEP['add_draft_to_card_ms']}, kiểm phạm vi {STEP['scope_check_to_card_ms']}, lập bản từ digest đã cũ tới lúc đọc lại {STEP['stale_revise_to_card_ms']} |")
c.measure(f"| `tests/browser_influence.py` (hành trình brief có sẵn) chạy lại trên cây `{CODE}`, lượt {AT} ngày {DAY} | {OLD[1]} đạt ({OLD[4]} s): thẻ brief đã bàn giao vẫn không đưa nút nào cho tới khi panel thực thi được mở |")
c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của ba tệp hạng mục), lượt {AT} ngày {DAY} | {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s). So với sàn trước đó: không đổi số; tệp hành trình mới không thuộc bộ mặc định (AD-38) |")
# --- the ledger: section 7, section 0, floors, next work, checkpoint --------------------------------------------------------------------------
row60 = c.rows[c._line(f"| {ITEM} |")]
TAIL60 = re.search(r"giao diện phần một ở `" + PAGE1 + r"` \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}: panel thực thi, khối ứng viên, hành trình Chromium 1 đạt\); còn giao diện phần hai đến năm, tài liệu và đóng L3 \| IN_PROGRESS \|$", row60)
assert TAIL60, row60[-260:]
c.swap(f"| {ITEM} |", TAIL60.group(0), f"giao diện phần một ở `{PAGE1}`, phần hai ở `{CODE}` (lượt {AT} ngày {DAY}: khối bản thảo trong panel thực thi, hai hành trình Chromium {BOTH[1]} đạt); còn giao diện phần ba đến năm, tài liệu và đóng L3 | IN_PROGRESS |")
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt 99 và lượt 100 \(lượt 100 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 99 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười hai liên tiếp báo hoạt động trở lại", lich)
assert ACTIVE
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ mười ba liên tiếp báo hoạt động trở lại"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
assert words(RUN) == "một trăm một" and words(values[1] + 1) == "chín mươi chín"
k = c._line("| Sàn test |")
trust_text(c.rows[k])
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây sạch `" + PAGE1 + r"` \(", c.rows[k])
assert HEADM and c.rows[k].count(HEADM.group(0)) == 1
c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây sạch `{CODE}` (giao diện phần hai của AD-60: `app/static/influence-desk.js`, `app/static/influence-desk.css` và tệp hành trình `tests/browser_influence_execution.py` mà bộ mặc định không thu thập (AD-38); lượt này không đổi tệp mã Python dưới `app/` hay `migrations/`): "
       f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({SECS} s). So với sàn trước đó ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua): không đổi số. Trước đó, lượt ")
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KT = re.search(r"lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `" + PAGE1 + "`", kt)
assert KT and kt.count(KT.group(0)) == 1
c.swap("| Kiểm thử |", KT.group(0), f"lượt {AT} ngày {DAY}, cây `{CODE}`")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Giao diện phần hai của hạng mục ở `{CODE}`: khối bản thảo trong panel «Pha thực thi» của thẻ brief đã bàn giao (thêm bản thảo, lập phiên bản từ digest đã đọc, kiểm phạm vi nêu đúng trích dẫn và số liệu, đánh dấu đã kiểm chỉ khi bản hiện tại trong phạm vi; người liên hệ của khách chỉ đọc). "
    f"Hành trình Chromium của phần hai đỏ trên trang cũ; trên trang mới {T['journey_runs']} lần chạy, {T['red_runs']} đỏ ({T['page_defects']} lỗi của trang, {T['test_faults']} lỗi của phép thử), rồi hai hành trình của tệp {BOTH[1]} đạt; hành trình brief có sẵn chạy lại {OLD[1]} đạt. "
    f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, sàn không đổi số; ruff đạt trên tệp đã đổi. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười ba liên tiếp |"))
DL = "| Hạng mục đang làm |"
DONE1 = re.search(r"giao diện phần một \(ứng viên của brief đã bàn giao\) ở `" + PAGE1 + r"` từ lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}; còn giao diện phần hai đến năm,", c.rows[c._line(DL)])
assert DONE1
c.swap(DL, DONE1.group(0), f"giao diện phần một (ứng viên) ở `{PAGE1}`, phần hai (bản thảo) ở `{CODE}` từ lượt {AT} ngày {DAY}; còn giao diện phần ba đến năm,")
NEXT_OLD = f"Việc kế: lượt {RUN} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần hai (bản thảo) của trang `#/influence`"
NEXT_NEW = f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và dựng giao diện phần ba (hồ sơ thỏa thuận) của trang `#/influence`"
c.swap(DL, NEXT_OLD, NEXT_NEW)
c.swap(DL, "(quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi các phần ba đến năm, tài liệu", "(quyết định của lượt 100; thứ tự của review 8 lần thứ 12), rồi các phần bốn, năm, tài liệu")
VK = "| Việc kế |"
c.swap(VK, NEXT_OLD, NEXT_NEW)
c.swap(VK, f"theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `{PAGE1}`), rồi giao diện phần ba đến năm (mã phần một ở `7f27941`",
       f"theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (giao diện phần một ở `{PAGE1}`, phần hai ở `{CODE}`), rồi giao diện phần bốn, năm (mã phần một ở `7f27941`")
trust_text(c.rows[c._line("| Kế tiếp |")])
c.tail("| Kế tiếp |", f"; Lượt {N['prev']} ({AT100}): giao diện phần một của AD-60 (ứng viên của brief đã bàn giao, hành trình Chromium 1 đạt, bảng màn hình ↔ route ↔ vai cho 29 route, `{PAGE1}`)",
       f"; Lượt {N['prev']} ({AT100}): giao diện phần một của AD-60 (ứng viên của brief đã bàn giao, hành trình Chromium 1 đạt, bảng màn hình ↔ route ↔ vai cho 29 route, `{PAGE1}`); Lượt {RUN} ({AT}): giao diện phần hai của AD-60 (bản thảo: thêm, lập phiên bản theo digest, kiểm phạm vi, đánh dấu đã kiểm; hai hành trình Chromium {BOTH[1]} đạt, `{CODE}`)")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
assert CP.count("(1) TRƯỚC khi vẽ mỗi phần:") == 1 and CP.count("(2) mỗi phần:") == 1 and CP.count("Việc ưu tiên:") == 1
b2 = CP.index("(2) mỗi phần:")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`, `influence_versions=[1, 2, 3, 4, 5, 6]`; giao diện phần một ở `{PAGE1}`, phần hai ở `{CODE}`) và dựng giao diện phần ba (hồ sơ thỏa thuận) của trang `#/influence` theo bảng màn hình ↔ route ↔ vai ở lưu trữ phần B (quyết định của lượt 100; mẫu: `$W/tmp/r101.py` cho lượt thêm một phần trang của một hạng mục đã mở, `$W/tmp/r100.py` cho phần đầu của trang). "
    f"Thứ tự: (0) Bài học lượt {N['prev'] - 2} giữ hiệu lực: đọc `date` ngay sau khi lấy khóa, sau mỗi bước và ngay khi một tác tử chạy nền trả lời; khóa tới sáu mươi phút mà còn việc thì dừng ở trạng thái nhất quán (một phần trang một lượt là đủ tiến triển). "
    f"(1) TRƯỚC khi vẽ mỗi phần: đọc route của phần đó ở `app/influence_execution.py` (bảng đủ ở lưu trữ phần B), thêm hành trình vào `tests/browser_influence_execution.py` bằng hàm `tools` của tệp ấy (mẫu của phần hai: `reveal`, `history`; biến của `with` như `origin` truyền vào hàm), viết bước mới, chạy đỏ trên trang cũ rồi vẽ; khẳng định về khối trong panel đặt sau khi panel mở và sau phép thử chờ nạp; chữ trong `<details>` đóng đọc bằng `text_content` (lỗi của lượt {RUN}); nút nằm trong `<details>` đóng không được tính là đang hiện khi trả tiêu điểm (lỗi của lượt {N['prev']}). "
)
REST = CP[b2:]
QOLD = "Câu hỏi mang theo từ phần hai (xem lại khi làm giao diện): ngày giờ, địa chỉ và số điện thoại trong thư cũng bị coi là số liệu của phép kiểm phạm vi (quyết định của lượt 94 ở lưu trữ phần B)."
assert REST.count(QOLD) == 1
REST = REST.replace(QOLD, f"Câu hỏi mang theo từ phần hai (giao diện phần hai đã vẽ ở lượt {RUN}: trang nêu đúng chuỗi tìm thấy dưới nhãn «Số liệu»; vẫn chờ quyết của chủ dự án hoặc lần rà 32 kế): ngày giờ, địa chỉ và số điện thoại trong thư cũng bị coi là số liệu của phép kiểm phạm vi (quyết định của lượt 94 ở lưu trữ phần B).")
SCHEDOLD = f"Lịch: ứng dụng báo `enabled` 1, `active` ở đầu lượt {N['prev'] - 1} và lượt {N['prev']} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
assert REST.count(SCHEDOLD) == 1
REST = REST.replace(SCHEDOLD, f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {N['prev']} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới.")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Chữ nằm trong `<details>` đóng đọc bằng `text_content()`: `inner_text()` trả chuỗi rỗng vì phần tử chưa được dựng ra (lượt {RUN} đỏ một lần vì thế). Khẳng định về khối trong panel đặt sau khi panel mở và sau phép thử chờ nạp: đặt trước `open_panel` thì khối chưa tồn tại (lượt {RUN} đỏ thêm một lần ở hành trình phần một). Khi gom helper của nhiều hành trình về một hàm, biến lấy từ `with` (`origin`) phải thành tham số; chạy đỏ trước khi vẽ thì lỗi đó lộ ra ngay và lần chạy ấy không tính là bằng chứng đỏ của trang. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "page part two (no Python change)", "code": CODE, "prev": PREV, "page1": PAGE1, "lock": LOCKFULL.group(2), "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "floor": FLOOR, "journey": {"red": RED, "first": FIRST, "both": BOTH, "old": OLD, "runs": RUNS},
             "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE, "files": sorted(FILES), "steps": STEP, "shots": len(shots),
             "readings": len(OBS["readings"]), "readings_all": MEAS["readings_all"], "grown": GROWN, "sheet_before": BEFORE, "facts": T}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
