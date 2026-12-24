"""Run 83: the part-one quotes page of AD-58 is committed with its Chromium journey (46a3240); this script records the run:
four fields of the sheet grow (strictly within the review-10 caps: <=700 chars field 10, <=500 chars field 11), section 7,
counters, schedule row (10th consecutive paused report), previous run, item in progress, next work, test-floor rows (numbers
unchanged because browser_*.py is outside the default suite), tail of Kế tiếp, checkpoint; one journal row, one design decision,
two measurement rows in archive; one lesson (134). No item file is touched here (committed at 46a3240 before the guard).
Usage: r83.py <repo> <W> [--dry] [--provisional]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROVISIONAL = "--provisional" in sys.argv[3:]
assert not (PROVISIONAL and not DRY), "provisional is only allowed with --dry"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, CODE, ITEM = "AD-58d", "6c176b8", "46a3240", "AD-58"
FIRST, SECOND = "4b4d231", "32daaa7"
EVIDENCE = W / "evidence" / "AD-58"
c = Closing(repo, W, DRY, "r83")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = ["app/static/app.js", "app/static/design-system.css", "app/static/index.html", "app/static/interface-icons.svg",
         "app/static/quote-desk.css", "app/static/quote-desk.js", "app/static/screens.js", "tests/browser_quotes.py"]
NAMES = c.fact(names=["AD-58", "AD-57", "AD-60", "AD-59", "AD-61", "AD-07", "AD-38", "AD-35", "AD-49", "AGY-03", "G-10"],
               tools=["r78.py", "r82.py", "r83.py", "r64.py", "PR16-ONBOARDING.md"], steps=[1, 2, 3, 4],
               status=[403, 404, 409, 422])["names"]


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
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
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


# --- facts: Git, lock, model, automation, browser journeys, default suite -----------------------------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in subprocess.run(
    ["git", "-C", str(repo), "show", "--numstat", "--format=", CODE], capture_output=True, text=True, check=True).stdout.strip().split("\n")}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), deletions=sum(d for _, d in NUMSTAT.values()), files=len(NUMSTAT), static=7)["insertions"]
assert len(NUMSTAT) == 8 and ADDED == 845, NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-before.txt" if PROVISIONAL else f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-58c-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
RED = verdict(f"{PREFIX}-journey-red.log")
assert (RED[0], RED[1]) == ("1", None), RED
J1 = verdict(f"{PREFIX}-journey-1.log")
J2 = verdict(f"{PREFIX}-journey-2.log")
JC = verdict(f"{PREFIX}-journeys-committed.log")
assert (J1[0], J1[1]) == ("1", "1") and "assert 404 == 403" in c.log(f"{PREFIX}-journey-1.log"), J1
assert (J2[0], J2[1]) == (None, "3") and (JC[0], JC[1]) == (None, "3") and f"tree {CODE} uncommitted=0" in c.log(f"{PREFIX}-journeys-committed.log"), (J2, JC)
PICTURES = sorted((EVIDENCE / "browser-committed").glob("*.png"))
assert len(PICTURES) == 18 and len({p.name.rsplit("-", 1)[0] for p in PICTURES}) == 9, [p.name for p in PICTURES]
OBS = json.loads((EVIDENCE / "browser-committed" / "browser-observations.json").read_text(encoding="utf-8"))
READINGS = OBS["readings"]
assert len(READINGS) == 18 and all(r["contrast_failures"] == 0 and r["unresolved"] == 0 and r["running_motion"] == 0 and r["reflow"] for r in READINGS)
BROWSER = c.fact(browser=OBS["browser"])["browser"]
STEPS = c.fact(steps=OBS["steps"])["steps"]
RATIO = c.fact(ratio=min(r["minimum_ratio"] for r in READINGS))["ratio"]
SAMPLES = c.fact(samples=sum(r["text_samples"] for r in READINGS))["samples"]
SCREEN = c.fact(screen=[1440, 820, 390], stages=["staff", "client-sent", "ordered-sow"])["screen"]
assert sorted({tuple(r["viewport"]) for r in READINGS}) == [(390, 844), (820, 1000), (1440, 900)] and len(STEPS) == 4, STEPS
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-1.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-lock-check-1.log")
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12]], fingerprint_count=len(KEYS))["fingerprints"][0]
assert len(KEYS) == 199 and FP12 == "2c5a2fe24b9a", (len(KEYS), FP12)
if PROVISIONAL:
    D = c.fact(provisional_default={"passed": 722, "skipped": 435, "subtests": 43, "seconds": "375.00", "exit": 0, "line": "722 passed, 435 skipped, 43 subtests passed in 375.00s"})["provisional_default"]
else:
    D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
    assert D["exit"] == 0 and "ended" in c.log(f"{PREFIX}-default.log"), D
COLLECTED = c.fact(collected=D["passed"] + D["skipped"], floor=[1157, 722, 435, 43])["collected"]
assert (COLLECTED, D["passed"], D["skipped"], D["subtests"]) == (1157, 722, 435, 43), D
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
JC_SECS = c.fact(jc_comma=JC[4].replace(".", ","), j2_comma=J2[4].replace(".", ","), j1_comma=J1[4].replace(".", ","))["jc_comma"]
LINES_READ = c.fact(lines_read=sum(1 for row in (W / "tmp" / "r83-ledger-wrap.txt").read_text(encoding="utf-8").split("\n") if row.strip()))["lines_read"]
T = c.fact(quote_funcs=2, commercial_funcs=1, committed_passed=3, pictures=18, readings=18, field10_cap=700, field11_cap=500, ledger_lines=493, total_minor=14000000)

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [82, 81, 1, 12, 0, 16], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("10", "11", "90", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           next_r32=int(sched.group(8)), since8=values[4], counters=values)
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 21, 37, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
PAUSED = c.fact(enabled=EN, paused_runs=list(range(74, RUN + 1)))["paused_runs"]
COUNT_WORD = {8: "tám", 9: "chín", 10: "mười", 11: "mười một"}
RUNLIST = ", ".join(str(x) for x in PAUSED[:-1]) + f" và {PAUSED[-1]}"
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]

# --- the sheet of AD-58 (ledger section 8): four fields grow strictly within review-10 caps (<=700 / <=500) ------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)]
trust_text(*FIELDS.values())
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY}: trang phần một (`#/quotes`, `{CODE}`) đạt ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím trên Chromium (nhân viên lập/sửa biểu giá, lập/sửa/gửi/rút báo giá, lập SOW từ đơn hàng và mở `#/commercial`; người liên hệ khách không thấy biểu giá, từ chối hoặc đặt hàng theo digest kèm PO; viewer chỉ đọc; khách/tenant khác cách ly). Phát hiện khi xem ảnh 390 px: báo giá nháp bị rút trước khi gửi (`sent_at` trống) vẫn hiện với khách vì `visible()` và RLS mới lọc `state != 'draft'` — sửa trước khi đóng. Chưa làm: tài liệu phần một, hợp đồng và phụ lục, sửa lọc báo giá rút chưa gửi, phần đóng.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/browser_quotes.py` (2 hàm) + `tests/browser_commercial.py` (1 hàm) đạt 3/3 trên cây `{CODE}` (số đo chi tiết ở lưu trữ phần D); ruff đạt; bộ mặc định {COLLECTED} thu thập ({D['passed']} đạt, {D['skipped']} bỏ qua, không đổi số); khóa runtime `APPROVED` (không fingerprint mới).")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/evidence/AD-58/browser-committed/` (18 ảnh và `browser-observations.json`); `$W/logs/AD-58d-journey-red.log`, `AD-58d-journey-1.log`, `AD-58d-journey-2.log`, `AD-58d-journeys-committed.log`, `AD-58d-ruff-1.log`, `AD-58d-lock-check-1.log`, `AD-58d-default.log`; công cụ `$W/tmp/r83.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: trang phần một ở `{CODE}`; lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` để (1) viết tài liệu phần một theo cấu trúc `docs/PR16-ONBOARDING.md` (ghi mức L và phần chưa làm), (2) sửa lọc `sent_at` cho báo giá nháp bị rút trước khi gửi (phép thử cháy trước trên SQLite và PostgreSQL lab), rồi (3) mở rộng phiếu trước mã cho hợp đồng và phụ lục và (4) rà tiêu chí, đóng ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert GROWN["10"] <= T["field10_cap"] and GROWN["11"] <= T["field11_cap"] and max(GROWN.values()) <= T["field10_cap"], GROWN
c.fact(grown=GROWN)

# --- archive: journal, one decision, two measurements ------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Trang phần một của AD-58 (`#/quotes`, `{CODE}`, {ADDED} dòng thêm trong {len(NUMSTAT)} tệp; phép thử cháy trước khi có trang: 1 lỗi). `app/static/quote-desk.js` và `quote-desk.css`, đăng ký ở `index.html`, `app.js`, `screens.js`, `design-system.css`, `interface-icons.svg`, giữ nguyên `#commercial-desk` của AD-07: nhân viên từ vai editor lập và sửa biểu giá dịch vụ, lập/sửa/gửi/rút báo giá, lập SOW từ đơn hàng và mở liên kết sang `#/commercial`; nhân viên vai viewer chỉ đọc; người liên hệ của khách không có khối biểu giá (không gọi `/service-items`), từ chối hoặc đặt hàng theo mã bản (digest) kèm số PO. "
    f"Hành trình Chromium ({BROWSER}) đi hết bằng bàn phím ở 1440 px, 820 px và 390 px, sáng và tối: lần chạy đầu trên cây chưa commit 1 đạt, 1 lỗi ở dòng cuối của phép thử (kỳ vọng sai mã 403 thay vì 404 khi viewer gọi rút báo giá); lần thứ hai và trên cây đã commit `{CODE}` chạy cùng `tests/browser_commercial.py`: 3 đạt ({JC_SECS} s), 18 ảnh, {SAMPLES} mẫu chữ, tương phản thấp nhất {RATIO}, không tràn ngang. Xem ảnh 390 px phát hiện báo giá nháp bị rút trước khi gửi (`sent_at` trống) vẫn hiện với khách vì `visible()` và RLS mới lọc `state != 'draft'` — ghi lại để sửa trước khi đóng. "
    f"Bộ mặc định trên cây `{CODE}`: {COLLECTED} thu thập ({D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest, {SECS} s), không đổi số; ruff đạt; khóa runtime `APPROVED`, không có fingerprint mới. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười liên tiếp ({GAP} phút sau khi lượt trước nhả khóa). Sổ do một tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc không trống); phiên chính đọc các dòng sửa. | `{CODE}` (giao diện phần một và hành trình Chromium) và commit sổ của lượt này | hành trình Chromium 3 đạt (`browser_quotes.py` + `browser_commercial.py`); bộ mặc định {COLLECTED} thu thập ({D['passed']} đạt, {D['skipped']} bỏ qua); `$W/evidence/AD-58/browser-committed/`, `$W/logs/AD-58d-*` | Lượt {N['next_run']}: tài liệu phần một `AD-58`, sửa lọc báo giá rút chưa gửi, rồi hợp đồng và phụ lục, đóng ở mức L3 trong lab |")
c.decision(
    f"| {DAY} | Trang biểu giá và báo giá phần một đặt ở màn hình riêng `#/quotes` (`#quote-desk`, lớp `quotes-nav` mở cho cả nhân viên và người liên hệ khách) thay vì ghép vào `#commercial-desk` của AD-07; liên kết «Mở hợp đồng phạm vi công việc» dùng callback điều hướng thay vì gắn thuộc tính `data-route=\"commercial\"` | Giữ nguyên màn hình và hành trình đã đóng của AD-07 (`tests/browser_commercial.py` chọn đúng một phần tử `[data-route=\"commercial\"]` ở chế độ nghiêm ngặt); người liên hệ khách ẩn hẳn cột biểu giá và không gọi API `/service-items`; mọi nội dung ghi bằng `textContent` và đơn giá đổi từ chuỗi thập phân sang đơn vị nhỏ nguyên không dùng số thực | Ghép biểu giá và báo giá vào `#commercial-desk` (làm phình màn hình SOW và tăng nguy cơ vỡ hành trình đã đóng của AD-07); gắn `data-route=\"commercial\"` trên thẻ báo giá (gây hai nút trùng selector cho hành trình của AD-07) | Báo giá nháp bị rút trước khi gửi (`sent_at` trống) vẫn hiển thị cho người liên hệ khách do lớp lọc ở `app/quotes.py` và RLS chỉ kiểm `state != 'draft'`; ghi vào bàn giao để sửa kèm phép thử cháy trước khi đóng AD-58 | Vòng tự động |")
c.measure(
    f"| `tests/browser_quotes.py` trên Chromium {BROWSER}, máy chủ cục bộ với cơ sở dữ liệu SQLite dùng một lần, cây `{CODE}`, lượt {AT} ngày {DAY} | 2 hàm đạt trên cây đã commit `{CODE}`, chạy cùng `tests/browser_commercial.py` (1 hàm): 3 đạt ({JC_SECS} s theo pytest). Trước đó trên cây chưa commit: lần thứ nhất 1 đạt, 1 lỗi ({J1[4]} s, lỗi kỳ vọng của phép thử: mong 403 thay vì 404 khi `viewer` gọi rút báo giá); lần thứ hai 3 đạt ({J2[4]} s). Lần cháy trước khi có trang trên cây `{PREV}`: 1 lỗi (không thấy `#quote-title`). Ảnh: ba trạng thái (nhân viên với biểu giá và báo giá; người liên hệ khách trước khi đặt; sau khi lập SOW từ đơn hàng) ở ba độ rộng và hai giao diện, 18 tấm; {SAMPLES} mẫu chữ, tương phản thấp nhất {RATIO}; không tràn ngang; không animation chạy dưới chế độ giảm chuyển động. Thời đo từ nhấn phím tới khi trang cập nhật: lập báo giá {STEPS['create_quote_ms']} ms, gửi {STEPS['send_quote_ms']} ms, khách đặt hàng {STEPS['client_order_ms']} ms, lập SOW từ đơn hàng {STEPS['order_to_sow_ms']} ms (dữ liệu tổng hợp, máy chủ cùng máy) |")
c.measure(
    f"| Bộ mặc định trên SQLite, cây `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({SECS} s); không đổi số so với sàn trước (tệp phép thử hành trình không thuộc bộ mặc định; lượt này không đổi tệp mã Python dưới `app/` hay `migrations/`). Ruff trên bốn thư mục đạt. Khóa runtime `APPROVED`; không có fingerprint mới (`{FP12}` vẫn là mới nhất, {len(KEYS)} fingerprint trong tệp khóa) |")

# --- the ledger: section 7, counters, schedule, previous run, item in progress, next work, floors, checkpoint ---------------
c.swap(f"| {ITEM} |", "phép thử chèn đối thủ cho từng nhánh bắt lỗi và hai sửa đổi (`32daaa7`); còn trang, tài liệu của phần, hợp đồng và phụ lục, phần đóng | IN_PROGRESS",
       f"phép thử chèn đối thủ cho từng nhánh bắt lỗi và hai sửa đổi (`32daaa7`); lượt {RUN}: trang phần một `#/quotes` và hành trình Chromium (`{CODE}`); còn tài liệu phần một, sửa lọc báo giá rút chưa gửi, hợp đồng và phụ lục, phần đóng | IN_PROGRESS")
c.counters(*NEW_COUNTERS, review_note)
PAUSEDOLD = re.search(r"ở đầu (ba|bốn|năm|sáu|bảy|tám|chín|mười) lượt ([\d, ]+) và (\d+) liên tiếp", lich)
assert PAUSEDOLD and [int(x) for x in re.findall(r"\d+", PAUSEDOLD.group(0))] == PAUSED[:-1], (PAUSEDOLD and PAUSEDOLD.groups())
for old, new in (
        (PAUSEDOLD.group(0), f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0), f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):
    c.swap("| Lịch |", old, new)
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Trang phần một `#/quotes` (`{CODE}`): biểu giá dịch vụ và báo giá cho nhân viên (từ vai editor: lập/sửa/gửi/rút, lập SOW từ đơn hàng và mở `#/commercial`; viewer chỉ đọc); người liên hệ khách ẩn biểu giá, từ chối hoặc đặt hàng theo digest kèm PO. "
    f"Hành trình Chromium (`tests/browser_quotes.py` + `tests/browser_commercial.py`): 3 đạt ({JC_SECS} s), 18 ảnh ở 1440/820/390 px sáng/tối, {SAMPLES} mẫu chữ, tương phản thấp nhất {RATIO}, không tràn ngang; xem ảnh 390 px phát hiện báo giá nháp bị rút trước khi gửi vẫn hiện với khách (ghi lại để sửa trước khi đóng). Bộ mặc định trên `{CODE}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({SECS} s), không đổi số. Ruff đạt; khóa runtime APPROVED. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS), mã phần một ở `{FIRST}`, phép thử chèn đối thủ và hai sửa đổi ở `{SECOND}`, trang phần một ở `{CODE}` (lượt {AT} ngày {DAY}): biểu giá, báo giá, đơn hàng, thao tác lập SOW và trang `#/quotes` với hành trình Chromium đã có; còn tài liệu phần một, sửa lọc báo giá nháp rút trước khi gửi, hợp đồng và phụ lục, phần đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` viết tài liệu phần một và sửa lọc báo giá rút chưa gửi. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
OPENED = re.search(r"đã có mã phần một ở `4b4d231` \(lượt 01:58 ngày 14/12/2026\) và từ lượt \d\d:\d\d ngày 14/12/2026 phép thử chèn đối thủ cho từng nhánh bắt lỗi với hai sửa đổi ở `32daaa7`; 7 hàm phép thử đạt trên SQLite và PostgreSQL lab, 6 đột biến bị bắt\.", vk)
assert OPENED, "the sentence about AD-58 of run 82 must be in the row"
c.swap(VK, OPENED.group(0), f"đã có mã phần một ở `{FIRST}`, phép thử chèn đối thủ và hai sửa đổi ở `{SECOND}` (7 hàm đạt, 6 đột biến bị bắt), và từ lượt {AT} ngày {DAY} trang phần một `#/quotes` ở `{CODE}` với hành trình Chromium đạt ở ba độ rộng, sáng và tối.")
TAILOLD = re.search(r"Việc kế: trang của phần một của `AD-58` \(hành trình Chromium\), rồi tài liệu của phần, hợp đồng và phụ lục, đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "the tail of the next work must be in the row"
c.swap(VK, TAILOLD.group(0), f"Việc kế: tài liệu phần một của `AD-58` và sửa lọc báo giá nháp rút chưa gửi, rồi hợp đồng và phụ lục, đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and (OLDNUM.group(1), OLDNUM.group(2), OLDNUM.group(3)) == ("1157", "722", "435") and HEAD.group(3) == SECOND, san[:200]
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}` (trang phần một của AD-58: bảy tệp dưới `app/static` và tệp hành trình `tests/browser_quotes.py`, mà bộ mặc định không thu thập (AD-38); lượt này không đổi tệp mã Python dưới `app/` hay `migrations/`): {COLLECTED} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({SECS} s). So với sàn trước đó ({OLDNUM.group(2)} đạt, {OLDNUM.group(3)} bỏ qua): không đổi số. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-58 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19 và AD-56 ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:200]
c.swap("| Kiểm thử |", KHEAD.group(0), KHEAD.group(0).replace(re.search(r"lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`", KHEAD.group(0)).group(0), f"lượt {AT} ngày {DAY}, cây `{CODE}`"))
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 82 \(\d\d:\d\d\): review quản trị lần thứ 10, kiểm lại số của lưu trữ bằng script \(0 sai\), phép thử chèn đối thủ cho từng nhánh bắt lỗi của báo giá với hai sửa đổi \(`32daaa7`\), ba dòng lỗi thời của mục 0 sửa lại", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-220:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): trang phần một `#/quotes` của AD-58 (`{CODE}`): biểu giá, báo giá, đặt hàng theo digest, lập SOW từ đơn hàng; hành trình Chromium 3 đạt ở ba độ rộng, sáng và tối, bằng bàn phím")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã `{FIRST}`, phép thử chèn đối thủ và hai sửa đổi `{SECOND}`, trang phần một `{CODE}`) và làm tiếp theo phiếu ở mục 8: "
    "(1) sửa lọc hiển thị cho `client_viewer` để báo giá nháp bị rút trước khi gửi (`sent_at` trống) không lộ cho khách: phép thử cháy trước trên SQLite và PostgreSQL lab, sửa `app/quotes.py` và chính sách đọc RLS (nếu đổi `app/` hay `migrations/` thì ghi fingerprint mới trước khi chạy `migrate` của lab); "
    "(2) tài liệu phần một (ví dụ `docs/COMMERCIAL-QUOTES.md`) theo cấu trúc `docs/PR16-ONBOARDING.md`, ghi rõ mức L đã đạt và phần chưa làm; "
    "(3) hợp đồng và phụ lục: bổ sung phiếu ở trường 6, trường 8 và trường 10 trước khi viết mã (câu hỏi chủ dự án giữ nguyên ở dòng «Chờ chủ dự án» và trường 15; không tự quyết), rồi phép thử cháy trước, migration, API; "
    "(4) rà từng tiêu chí của trường 10, viết «Thách thức dành cho người phản biện», đóng ở mức L3 trong lab (phiếu sang lưu trữ phần E). "
    f"Giữ quy định review lần thứ {N['review_no']}: tối đa {T['field10_cap']} ký tự ở trường 10 và {T['field11_cap']} ký tự ở trường 11 mỗi lượt; đối chiếu trường 10 và trường 11 với tệp phép thử bằng lệnh trước khi viết «Chưa làm»; chỉ ghi «có lỗi» sau khi phép thử đỏ trên mã cũ. "
    f"Sau AD-58: AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, `app/quotes.py`, `migrations/quotes/001_catalog.sql`, `app/static/quote-desk.js`, `tests/test_quotes.py` và `tests/browser_quotes.py`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (ba|bốn|năm|sáu|bảy|tám|chín|mười) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (ba|bốn|năm|sáu|bảy|tám|chín|mười) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD, "schedule sentence missing in checkpoint"
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUNLIST} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Mở ảnh chụp màn hình hẹp nhất trước khi commit không chỉ bắt lỗi bố cục mà còn lộ rò trạng thái nghiệp vụ: khi xem ảnh 390 px của người liên hệ khách ở lượt {RUN}, một báo giá nháp bị rút trước khi từng gửi vẫn xuất hiện trong danh sách khách vì bộ lọc phía máy chủ và RLS mới kiểm `state != 'draft'` mà chưa kiểm `sent_at IS NOT NULL`. Luôn rà ảnh giao diện của từng vai người nhận (không chỉ ảnh của nhân viên) để đối chiếu những bản ghi nào họ thật sự nhìn thấy. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "first": FIRST, "second": SECOND, "prev": PREV, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "collected": COLLECTED, "red": RED, "journeys": {"j1": J1, "j2": J2, "committed": JC},
             "pictures": len(PICTURES), "browser": BROWSER, "steps": STEPS, "ratio": RATIO, "samples": SAMPLES, "readings": len(READINGS), "fingerprint": FP12, "fingerprint_count": len(KEYS),
             "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE, "grown": GROWN, "files": sorted(FILES), "insertions": ADDED, "lines_read": LINES_READ}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-83.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
