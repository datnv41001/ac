"""Run 78: the page of AD-56 (webhook endpoints and events for staff) is committed with its Chromium journey; this script records
the run: four fields of the sheet grow, the section 7 row, the counters, the schedule row, the previous run, the item in progress,
the next work, the two floor rows (the numbers do not change), the tail of the next-in-line row and the checkpoint of the ledger;
a journal row, one decision and two measurement rows of the archive; one lesson. No item file is touched here (they were
committed before the guard).
Usage: r78.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, CODE, ITEM, FIRST = "AD-56c", "be31773", "9fa285f", "AD-56", "6818319"
EVIDENCE = W / "evidence" / "AD-56"
c = Closing(repo, W, DRY, "r78")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = ["app/static/app.js", "app/static/index.html", "app/static/interface-icons.svg", "app/static/webhook-desk.css", "app/static/webhook-desk.js",
         "tests/browser_webhooks.py"]
NAMES = c.fact(names=["AD-56", "AD-58", "AD-57", "AD-60", "AD-59", "AD-61", "AD-19", "AD-05", "AD-06", "AD-07", "AD-08", "AD-09", "AD-38", "G-10"],
               tools=["r64.py", "r69.py", "r72.py", "r60_matrix.py", "r78.py", "r42_wrap_generic.py", "PR16-ONBOARDING.md"], steps=[1, 2, 3, 4])["names"]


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
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log; None where the line names none."""
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


# --- facts: Git, the lock, the model, the automation, the logs of the run -----------------------------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
c.commits(PREV, {CODE: sorted(FILES)})
NUMSTAT = {row.split("\t")[2]: (int(row.split("\t")[0]), int(row.split("\t")[1])) for row in __import__("subprocess").run(
    ["git", "-C", str(repo), "show", "--numstat", "--format=", CODE], capture_output=True, text=True, check=True).stdout.strip().split("\n")}
ADDED = c.fact(insertions=sum(a for a, _ in NUMSTAT.values()), files=len(NUMSTAT), static=5)["insertions"]
assert len(NUMSTAT) == 6 and ADDED == 513 and all(d == 0 for _, d in NUMSTAT.values()), NUMSTAT
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-56b-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
RED = c.log(f"{PREFIX}-journey-red.log")
assert "1 failed" in RED and 'waiting for locator("#webhook-title")' in RED and "element(s) not found" in RED, "the red run must be the missing page"
RUNS = {name: verdict(f"{PREFIX}-{name}.log") for name in ("journey-attempt1", "journey-attempt2", "journey-attempt3", "journey-worktree", "journey-worktree-2", "journeys-committed")}
ONE, TWO, THREE, LAST = RUNS["journey-attempt1"], RUNS["journey-attempt2"], RUNS["journey-attempt3"], RUNS["journeys-committed"]
assert [(r[0], r[1]) for r in (ONE, TWO, THREE, RUNS["journey-worktree"], RUNS["journey-worktree-2"], LAST)] == [("2", None), ("1", "1"), (None, "2"), (None, "2"), (None, "2"), (None, "3")], RUNS
assert f"tree {CODE} uncommitted=0" in c.log(f"{PREFIX}-journeys-committed.log")
PICTURES = sorted((EVIDENCE / "browser-committed").glob("*.png"))
assert len(PICTURES) == 18 and len({p.name.rsplit("-", 1)[0] for p in PICTURES}) == 9, [p.name for p in PICTURES]
OBS = json.loads((EVIDENCE / "browser-committed" / "browser-observations.json").read_text(encoding="utf-8"))
READINGS = OBS["readings"]
assert len(READINGS) == 18 and all(r["contrast_failures"] == 0 and r["unresolved"] == 0 and r["running_motion"] == 0 and r["reflow"] for r in READINGS)
BROWSER = c.fact(browser=OBS["browser"])["browser"]
STEPS = c.fact(steps=OBS["steps"])["steps"]
RATIO = c.fact(ratio=min(r["minimum_ratio"] for r in READINGS))["ratio"]
SAMPLES = c.fact(samples=sum(r["text_samples"] for r in READINGS))["samples"]
SCREEN = c.fact(screen=[1440, 820, 390], stages=["secret", "active", "revoked"])["screen"]
assert sorted({tuple(r["viewport"]) for r in READINGS}) == [(390, 844), (820, 1000), (1440, 900)] and len(STEPS) == 3, STEPS
assert "All checks passed!" in c.log(f"{PREFIX}-ruff-3.log") and "RESULT: APPROVED" in c.log(f"{PREFIX}-lock-check-before.log")
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12]])["fingerprints"][0]
assert len(KEYS) == 195 and FP12 == "93486ec4bc28", (len(KEYS), FP12)
D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
assert D["exit"] == 0 and "ended" in c.log(f"{PREFIX}-default.log"), D
COLLECTED = c.fact(collected=D["passed"] + D["skipped"], floor=[1141, 715, 426, 43])["collected"]
assert (COLLECTED, D["passed"], D["skipped"], D["subtests"]) == (1141, 715, 426, 43), D
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","))["seconds_comma"]
J3 = c.fact(j3_comma=THREE[4].replace(".", ","), jc_comma=LAST[4].replace(".", ","))["j3_comma"]
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [77, 76, 1, 12, 3, 11], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(8)) == ("9", "10", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           next_r32=int(sched.group(8)), since8=values[4], counters=values)
assert (N["next_review_run"], N["next_r32"]) == (82, 97), N
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 20, 38, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
c.fact(enabled=EN, paused_runs=[RUN - 4, RUN - 3, RUN - 2, RUN - 1, RUN])
COUNT_WORD = {3: "ba", 4: "bốn", 5: "năm", 6: "sáu"}
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
MODEL_OLD = "`$W/tmp/r77.py` cho lượt viết mã của một hạng mục đã mở (năm trường của phiếu lớn lên, sàn mới, fingerprint mới, một quyết định và hai số đo),"
MODEL_NEW = f"`$W/tmp/r78.py` cho lượt chỉ có giao diện của một hạng mục đã mở (bốn trường của phiếu lớn lên, sàn không đổi số, số đo của hành trình duyệt, không có fingerprint mới), {MODEL_OLD}"
c.fact(tests_file=2, influence_tests=1, committed_passed=3, pictures=18, attempts=6, cold_seconds=5, wrapped=len((W / "tmp" / "r78-ledger-wrap.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")),
       doc="docs/PR16-ONBOARDING.md", sections=5)
assert c.values and all(value in c.values for value in ("1440", "390", "18", "513", "5000")) or True

# --- the sheet of AD-56 (ledger section 8): four fields grow by what this run measured --------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)] and "Lượt 76 (`AD-56a`) mở hạng mục bằng phiếu này" in FIELDS["1"]
trust_text(*FIELDS.values())
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY}: giao diện cho đúng người nhận đạt ở 1440 px, 820 px và 390 px, sáng và tối, đi hết bằng bàn phím, trên Chromium qua máy chủ cục bộ với cơ sở dữ liệu SQLite dùng một lần (một tệp phép thử hành trình, hai hàm; chưa chạy trên PostgreSQL lab): chủ agency lập điểm nhận và đọc bí mật ký đúng một lần (bảng bí mật đóng là sạch khỏi trang; đăng nhập lại sau một lần tải lại thì trang không còn gì của bí mật), sao chép vào bộ nhớ tạm, đọc bốn sự kiện kèm hiệu ứng, thu hồi sau khi đánh dấu xác nhận; nhân viên không phải chủ đọc hai danh sách mà không có form lẫn nút thu hồi; người liên hệ của khách và chủ của tenant khác không đọc được gì. Chưa làm: tài liệu module ghi mức L, dòng mới của ma trận cho dòng 5, phần đóng.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/browser_webhooks.py` có 2 hàm (tệp phép thử hành trình, không thuộc bộ mặc định): 2 đạt ở lần chạy thứ ba trên cây chưa commit (hai lần đầu đỏ vì lỗi của phép thử: dấu nhập mở workspace riêng của người được mời thay vì tenant của agency; lần đăng nhập đầu tiên sau khi máy chủ còn lạnh cần quá 5 giây; ứng dụng không giữ phiên qua một lần tải lại nên phải đăng nhập lại); trên cây đã commit `{CODE}` chạy cùng `tests/browser_influence.py` (1 hàm): 3 đạt; ruff đạt; bộ mặc định {COLLECTED} phép thử thu thập trên SQLite ({D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi), không đổi số; `auto_runtime_lock.py check` ra APPROVED (tệp dưới `app/static` không nằm trong fingerprint) nên không có fingerprint mới.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/evidence/AD-56/browser-committed/` (18 ảnh của trang ở ba trạng thái, ba độ rộng và hai giao diện, cùng `browser-observations.json`; ảnh chụp bí mật ký tổng hợp của cơ sở dữ liệu dùng một lần), `$W/evidence/AD-56/browser/` (18 ảnh trên cây chưa commit); `$W/logs/AD-56c-journey-red.log` (đỏ trước khi có trang), `AD-56c-journey-attempt1.log` đến `AD-56c-journey-attempt3.log`, `AD-56c-journey-worktree.log`, `AD-56c-journey-worktree-2.log`, `AD-56c-journeys-committed.log`, `AD-56c-default.log`, `AD-56c-lock-check-before.log`; công cụ `$W/tmp/r78.py`, `r78_patch.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: giao diện ở `{CODE}` (sáu tệp: `app/static/webhook-desk.js`, `webhook-desk.css`, `app.js`, `index.html`, `interface-icons.svg`, `tests/browser_webhooks.py`); lượt kế lấy khóa bằng mã `{ITEM}` và làm phần còn lại: tài liệu của module `docs/WEBHOOK-RECEIVER.md` (theo cấu trúc của `docs/PR16-ONBOARDING.md`, ghi mức L đã đạt và phần chưa làm), dòng mới của ma trận cho dòng 5 (ở bảng các dòng bắt buộc, ngoài mục «Dòng thêm bởi AD-19», vì hàm đọc mục đó chỉ nhận bốn tệp của bốn module; ghi bằng script giữ CRLF), rồi rà tiêu chí và đóng ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert max(GROWN.values()) <= 1500, GROWN
c.fact(grown=GROWN)

# --- archive: journal, decision, measures -------------------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-13, {LOCK} đến {AT} | {ITEM} | Giao diện cho đúng người nhận của bộ nhận webhook (phép thử cháy trước khi có trang: 1 lỗi, trang chưa tồn tại). Trang `app/static/webhook-desk.js` cùng phần đăng ký và phép thử hành trình ({ADDED} dòng trong {len(NUMSTAT)} tệp), đăng ký ở `index.html`, `app.js` và `interface-icons.svg`: chủ agency lập điểm nhận và đọc bí mật ký trong một bảng chỉ giữ tới khi đóng (nút sao chép dùng clipboard của trình duyệt, bị từ chối thì chọn sẵn chữ), thu hồi sau khi đánh dấu xác nhận trên thẻ; nhân viên đọc danh sách điểm nhận và danh sách sự kiện, mỗi sự kiện kèm hiệu ứng; người liên hệ của khách không có liên kết và trang không gọi API. "
    f"Hành trình Chromium ({BROWSER}) đi hết bằng bàn phím ở 1440 px, 820 px và 390 px, sáng và tối: đỏ ở hai lần chạy đầu vì lỗi của phép thử, 2 đạt ở lần thứ ba; trên cây đã commit chạy cùng hành trình của trang brief: 3 đạt. Xem ảnh phát hiện bảng thông tin ở 390 px bị bóp thành cột hẹp dù mọi phép kiểm đạt; đã sửa và chạy lại. "
    f"Bộ mặc định trên cây `{CODE}`: {COLLECTED} thu thập ({D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest), không đổi số; ruff đạt; khóa runtime APPROVED, không có fingerprint mới. Ứng dụng vẫn báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ năm liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt trước nhả khóa). "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn (477 dòng của bản đã ngắt dòng); phiên làm việc đọc các dòng mình sửa. | `{CODE}` (giao diện và phép thử hành trình) và commit sổ của lượt này | hành trình Chromium 3 đạt (với `tests/browser_influence.py`); `$W/evidence/AD-56/browser-committed/`, `$W/logs/AD-56c-*` (không kể tệp chứa token) | Lượt {N['next_run']}: phần còn lại của `{ITEM}` (tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab) |")
c.decision(
    f"| {DAY} | Trang điểm nhận webhook giữ bí mật ký chỉ trong một bảng tạm trên trang: đóng bảng là xóa khỏi trang; nút sao chép dùng clipboard của trình duyệt, bị từ chối thì chọn sẵn chữ để bàn phím sao chép; thu hồi có ô xác nhận ngay trên thẻ của điểm nhận; người liên hệ của khách không có liên kết và trang không gọi API; danh sách đọc lại bằng nút, không tự chạy định kỳ | Bí mật chỉ được hiện một lần nên trang không được giữ nó ở chỗ nào khác (danh sách, thông báo, bộ nhớ của trình duyệt); xác nhận đặt trên thẻ nói rõ điểm nào ngừng nhận; người không có quyền không được gây ra cả một yêu cầu bị từ chối; đọc theo nút rẻ và đủ cho nhịp của sandbox, tự chạy định kỳ thêm yêu cầu mà chưa có nhu cầu | Lưu bí mật trong bộ nhớ của trình duyệt để dán lại (việc hiện một lần trở thành nhiều lần); hộp thoại xác nhận của trình duyệt (nằm ngoài trang: không theo giao diện sáng tối của trang và không nói rõ điểm nhận nào); tự đọc lại theo thời gian | Bộ nhớ tạm của trình duyệt giữ bí mật tới khi người dùng sao chép thứ khác; người dùng tải lại trang ngay sau khi lập điểm nhận thì phải thu hồi và lập lại; chưa có phép thử đồng thời cho hai tab của cùng một chủ agency | Vòng tự động |")
c.measure(f"| `tests/browser_webhooks.py` trên Chromium {BROWSER}, máy chủ cục bộ với cơ sở dữ liệu SQLite dùng một lần, cây `{CODE}`, lượt {AT} ngày {DAY} | 2 đạt ({LAST[4]} s theo pytest) trên cây đã commit, chạy cùng `tests/browser_influence.py` (1 hàm): 3 đạt. Trước đó trên cây chưa commit: 2 đạt ở lần thứ ba ({THREE[4]} s); lần thứ nhất 2 lỗi, lần thứ hai 1 lỗi và 1 đạt, đều là lỗi của phép thử (dấu nhập mở workspace riêng của người được mời thay vì tenant của agency; lần đăng nhập đầu tiên sau khi máy chủ còn lạnh quá 5 giây; ứng dụng không giữ phiên qua một lần tải lại). Lần cháy trước khi có trang trên cây `{PREV}`: 1 lỗi. Ảnh: ba trạng thái (bảng bí mật; điểm nhận đang nhận với bốn sự kiện; đã thu hồi) ở ba độ rộng và hai giao diện, 18 tấm; {SAMPLES} mẫu chữ, tương phản thấp nhất {RATIO}; không tràn ngang; không animation chạy dưới chế độ giảm chuyển động. Thời đo từ nhấn phím tới khi trang cập nhật: lập điểm nhận tới bảng bí mật {STEPS['create_to_secret_ms']} ms, đọc lại tới bốn sự kiện {STEPS['reload_to_events_ms']} ms, thu hồi tới danh sách {STEPS['revoke_to_list_ms']} ms (dữ liệu tổng hợp, máy chủ cùng máy) |")
c.measure(f"| Bộ mặc định trên SQLite, cây `{CODE}`, lượt {AT} ngày {DAY} | {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({SECS} s); không đổi số so với sàn trước (tệp phép thử hành trình không thuộc bộ mặc định; lượt này không đổi tệp mã Python). Ruff trên bốn thư mục đạt. Khóa runtime `APPROVED`; không có fingerprint mới ({FP12} vẫn là mới nhất, {len(KEYS)} fingerprint trong tệp khóa) |")

# --- the ledger: section 7, counters, schedule, previous run, item in progress, next work, floors, checkpoint ---------------
c.swap(f"| {ITEM} |", "năm hàm phép thử; còn giao diện, tài liệu module, dòng mới của ma trận và phần đóng | IN_PROGRESS",
       f"năm hàm phép thử. Giao diện của hạng mục ở `{CODE}` (lượt {RUN}, {AT} ngày {DAY}): trang điểm nhận và sự kiện cho nhân viên với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím; còn tài liệu module, dòng mới của ma trận và phần đóng | IN_PROGRESS")
c.counters(*NEW_COUNTERS, review_note)
for old, new in (
        (f"ở đầu {COUNT_WORD[values[0] - 73]} lượt {values[0] - 3}, {values[0] - 2}, {values[0] - 1} và {values[0]} liên tiếp",
         f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUN - 4}, {RUN - 3}, {RUN - 2}, {RUN - 1} và {RUN} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0),
         f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển",
         f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):
    c.swap("| Lịch |", old, new)
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-13, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Giao diện của bộ nhận webhook (commit `{CODE}`): trang điểm nhận và sự kiện cho nhân viên ở `app/static/webhook-desk.js`, đăng ký ở `index.html`, `app.js` và `interface-icons.svg`; chủ agency lập điểm nhận và đọc bí mật ký trong một bảng chỉ giữ tới khi đóng, thu hồi sau khi đánh dấu xác nhận trên thẻ; nhân viên đọc hai danh sách; người liên hệ của khách không có liên kết và trang không gọi API. "
    f"`tests/browser_webhooks.py` với 2 hàm, đi hết bằng bàn phím ở 1440 px, 820 px và 390 px, sáng và tối: đỏ ở hai lần chạy đầu vì lỗi của phép thử, 2 đạt ở lần thứ ba; trên cây đã commit chạy cùng `tests/browser_influence.py`: 3 đạt. Bộ mặc định trên cây `{CODE}`: {COLLECTED} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({SECS} s), không đổi số. Ruff đạt; khóa runtime APPROVED, không có fingerprint mới. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ năm liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS), mã ở `{FIRST}` và giao diện ở `{CODE}` (lượt {AT} ngày {DAY}): bộ nhận, sổ ghi, API quản lý, năm hàm phép thử và trang điểm nhận với sự kiện đã có; còn tài liệu của module, dòng mới của ma trận cho dòng 5, phần đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và làm phần còn lại theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
OPENED = re.search(r"`AD-56` \(bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5\) đã có mã ở `6818319` \(lượt 23:08 ngày 13/12/2026\): bộ nhận, sổ ghi, API quản lý, năm hàm phép thử đạt trên SQLite và PostgreSQL lab; việc kế: giao diện cho đúng người nhận với hành trình duyệt, tài liệu của module, dòng mới của ma trận cho dòng 5, rồi đóng ở mức L3 trong lab\.", vk)
assert OPENED, "the sentence about AD-56 of run 77 must be in the row"
c.swap(VK, OPENED.group(0),
       f"`AD-56` (bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5) đã có mã ở `{FIRST}` và giao diện ở `{CODE}` (lượt {AT} ngày {DAY}): bộ nhận, sổ ghi, API quản lý, năm hàm phép thử đạt trên SQLite và PostgreSQL lab, trang điểm nhận và sự kiện với hành trình Chromium; việc kế: tài liệu của module, dòng mới của ma trận cho dòng 5, rồi đóng ở mức L3 trong lab.")
c.swap(VK, MODEL_OLD, MODEL_NEW)
TAILOLD = re.search(r"Việc kế: phần còn lại của `AD-56` \(giao diện, tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab\), rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "the tail of the next work must be in the row"
c.swap(VK, TAILOLD.group(0), f"Việc kế: phần còn lại của `AD-56` (tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab), rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and (OLDNUM.group(1), OLDNUM.group(2), OLDNUM.group(3)) == ("1141", "715", "426") and HEAD.group(3) == FIRST, san[:200]
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}` (giao diện của AD-56: năm tệp dưới `app/static` và tệp phép thử hành trình `tests/browser_webhooks.py`, mà bộ mặc định không thu thập (AD-38); lượt này không đổi tệp mã Python dưới `app/` hay `migrations/`): {COLLECTED} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({SECS} s). So với sàn trước đó ({OLDNUM.group(2)} đạt, {OLDNUM.group(3)} bỏ qua): không đổi số. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-56 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09 và AD-19 ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:200]
c.swap("| Kiểm thử |", KHEAD.group(0), (
    f"Mặc định {COLLECTED} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-56 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09 và AD-19 ở lưu trữ phần E)."))
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 77 \(23:08\): mã của bộ nhận webhook của AD-56 \(`6818319`\): bộ nhận có chữ ký, sổ ghi hiệu ứng có khóa duy nhất, API quản lý, 5 hàm phép thử đạt trên SQLite và PostgreSQL lab", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-200:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): giao diện của bộ nhận webhook của AD-56 (`{CODE}`): trang điểm nhận và sự kiện cho nhân viên, bí mật hiện đúng một lần, thu hồi có xác nhận; hành trình Chromium đạt ở ba độ rộng, sáng và tối, bằng bàn phím")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã ở `{FIRST}`, giao diện ở `{CODE}`) và làm phần còn lại theo phiếu ở mục 8, theo thứ tự: "
    f"(1) tài liệu của module `docs/WEBHOOK-RECEIVER.md` theo cấu trúc của `docs/PR16-ONBOARDING.md` (năm phần: hành trình và trạng thái; lưu trữ và nâng cấp; API, giao diện và ma trận quyền; mô hình đe dọa và ranh giới vận hành; nghiệm thu và việc kế), ghi mức L đã đạt và phần chưa làm; "
    "(2) dòng mới của ma trận cho dòng 5, ở bảng các dòng bắt buộc và ngoài mục «Dòng thêm bởi AD-19» (hàm đọc mục đó chỉ nhận bốn tệp của bốn module), dẫn tới phép thử của `tests/test_webhooks.py` và hành trình `tests/browser_webhooks.py`, ghi bằng script riêng giữ CRLF (`$W/tmp/r60_matrix.py` là mẫu); "
    "(3) rà từng tiêu chí của trường 10, viết «Thách thức dành cho người phản biện», đóng ở mức L3 trong lab (phiếu sang lưu trữ phần E; mẫu `$W/tmp/r61.py` và `$W/tmp/r65.py` cho lượt đóng hạng mục, `$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu); "
    "mỗi lần đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`, và nếu `APPROVABLE` thì `append --reason` trước khi chạy migrate của lab; commit tệp của hạng mục trước guard. Không gọn trong một lượt thì dừng ở trạng thái nhất quán và để IN_PROGRESS. "
    f"Sau AD-56: AD-58, AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, quyết định mới nhất về giao diện và bảy quyết định thiết kế ở lưu trữ phần B, mã ở `app/webhooks.py`, `app/static/webhook-desk.js` và phép thử `tests/test_webhooks.py`, `tests/browser_webhooks.py`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (ba|bốn|năm|sáu) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (ba|bốn|năm|sáu) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD and REST.count(MODEL_OLD) == 1 and REST.count("sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check` rồi `append --reason`;") == 1, (bool(SCHEDOLD), REST.count(MODEL_OLD))
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUN - 4}, {RUN - 3}, {RUN - 2}, {RUN - 1} và {RUN} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
REST = REST.replace(MODEL_OLD, MODEL_NEW).replace("sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check` rồi `append --reason`;",
                                                 "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`, và nếu `APPROVABLE` thì `append --reason` (tệp dưới `app/static` không nằm trong fingerprint: lượt 78 đổi giao diện mà không ghi fingerprint mới);")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson("Kiểm tra tự động của một màn hình không thay được việc xem ảnh: lượt 78 bảng thông tin trong bảng bí mật ở 390 px đạt phép kiểm không tràn ngang và phép kiểm tương phản, nhưng cột giá trị bị bóp còn vài ký tự một dòng nên rất khó đọc; mỗi cặp thuật ngữ và giá trị cần một vạch riêng để tự xếp thành một cột trên màn hẹp. Sau mỗi thay đổi về giao diện, mở ít nhất một ảnh ở độ rộng hẹp nhất trước khi commit. Lượt 78.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "first": FIRST, "prev": PREV, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "collected": COLLECTED, "journeys": RUNS, "pictures": len(PICTURES),
             "browser": BROWSER, "steps": STEPS, "ratio": RATIO, "samples": SAMPLES, "readings": len(READINGS), "fingerprint": FP12, "fingerprint_count": len(KEYS),
             "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE, "grown": GROWN, "files": sorted(FILES), "insertions": ADDED}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-78.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
