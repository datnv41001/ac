"""Run 77: the code of AD-56 (the webhook receiver) is committed; this script records the run: five fields of the sheet grow, the
section 7 row, the counters, the schedule row, the previous run, the item in progress, the next work, the test floor rows, the
runtime fingerprint row and the checkpoint of the ledger; a journal row, one decision and two measurement rows of the archive;
one lesson. No item file is touched here (they were committed before the guard).
Usage: r77.py <repo> <W> [--dry]"""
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

PREFIX, PREV, CODE, ITEM = "AD-56b", "c0a29bb", "6818319", "AD-56"
EVIDENCE = W / "evidence" / "AD-56"
c = Closing(repo, W, DRY, "r77")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
FILES = ["app/database.py", "app/main.py", "app/webhook_models.py", "app/webhooks.py", "migrations/apply.py", "migrations/registry-runtime.lock.json",
         "migrations/webhooks/001_receiver.sql", "migrations/webhooks_contract.py", "tests/test_webhooks.py"]
NAMES = c.fact(names=["AD-56", "AD-58", "AD-57", "AD-60", "AD-59", "AD-61", "AD-19", "AD-05", "AD-06", "AD-07", "AD-08", "AD-09"],
               tools=["r64.py", "r69.py", "r60_matrix.py", "r76.py", "r77.py", "r75.py", "r42_wrap_generic.py"], steps=[1, 2, 3, 4])["names"]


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
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-56a-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
RED = c.log(f"{PREFIX}-red.log")
assert "ImportError: cannot import name 'webhooks'" in RED and "1 error" in RED, "the red run must be the missing module"
GREEN = {n: verdict(f"{PREFIX}-green-{n}.log") for n in range(1, 6)}
assert [GREEN[n][:2] for n in GREEN] == [("4", None), ("4", None), (None, "3"), (None, "3"), (None, "3")], GREEN
LAB = {n: verdict(f"{PREFIX}-lab-{n}.log") for n in range(1, 4)}
assert [(LAB[n][0], LAB[n][1], LAB[n][2]) for n in LAB] == [("2", "6", "1"), ("1", "7", "1"), (None, "8", "1")], LAB
assert "ObjectDeletedError" in c.log(f"{PREFIX}-lab-1.log") and "RESULT: all character columns hold their longest value" in c.log(f"{PREFIX}-widths-2.log")
assert "1 passed" in c.log(f"{PREFIX}-inventory.log") and "All checks passed!" in c.log(f"{PREFIX}-ruff-3.log")
assert "RESULT: APPROVABLE" in c.log(f"{PREFIX}-lock-check-before.log") and "Migrations and releases are current." in c.log(f"{PREFIX}-migrate-1.log")
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-lock-check-final.log") and c.log(f"{PREFIX}-migrate-1.log").count("schema version 27 ready") >= 1
APPENDS = [datetime.fromtimestamp((W / "logs" / f"{PREFIX}-lock-append{name}.log").stat().st_mtime).strftime("%H:%M") for name in ("", "-2")]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FP12 = c.fact(fingerprints=[KEYS[-1][:12], KEYS[-2][:12]], fingerprint_count=len(KEYS))["fingerprints"][0]
assert len(KEYS) == 195 and len({KEYS[-1], KEYS[-2]}) == 2 and all(len(key) == 64 for key in KEYS[-2:])
D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
assert D["exit"] == 0 and f"ended" in c.log(f"{PREFIX}-default.log"), D
FLOOR = c.fact(floor=[1132, 712, 420, 43], new=[D["passed"], D["skipped"]], growth=[D["passed"] - 712, D["skipped"] - 420])["floor"]
assert (D["passed"] - 712, D["skipped"] - 420) == (3, 6), (D["passed"], D["skipped"])
SECS = c.fact(seconds_comma=D["seconds"].replace(".", ","), collected=D["passed"] + D["skipped"])["seconds_comma"]
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [76, 75, 1, 12, 2, 10], values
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
c.fact(enabled=EN, paused_runs=[RUN - 3, RUN - 2, RUN - 1, RUN])
COUNT_WORD = {3: "ba", 4: "bốn", 5: "năm", 6: "sáu"}
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
MODEL_OLD = "`$W/tmp/r76.py` cho lượt mở một hạng mục bằng phiếu và quyết định thiết kế mà chưa viết mã,"
MODEL_NEW = f"`$W/tmp/r77.py` cho lượt viết mã của một hạng mục đã mở (năm trường của phiếu lớn lên, sàn mới, fingerprint mới, một quyết định và hai số đo), {MODEL_OLD}"
c.fact(tests_file=5, collected=9, sqlite_passed=3, sqlite_skipped=6, lab_passed=8, lab_skipped=1, attempts_sqlite=5, attempts_lab=3, widths=20,
       codes=[42501, 23505], floor_code="c483d65", appends=APPENDS, screen=[1440, 820, 390], server_error=500, lesson_refs=[63, RUN],
       wrapped=len((W / "tmp" / "r77-ledger-wrapped.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")), doc="docs/PR16-ONBOARDING.md")
assert c.values and all(value in c.values for value in ("42501", "23505", "500", "1440", "63"))

# --- the sheet of AD-56 (ledger section 8): five fields grow by what this run measured --------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
FIELDS = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): c.rows[i] for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)] and "Lượt 76 (`AD-56a`) mở hạng mục bằng phiếu này" in FIELDS["1"]
trust_text(*FIELDS.values())
c.brief(HEADING, "9. Technical constraints",
        f"Chốt ở lượt {RUN}: cài đặt giao dịch của module là `amc.webhook_endpoint` (mã điểm nhận được nêu); ngoài ra bộ nhận ký chứng minh giao dịch bằng tên hệ thống `webhook-receiver`, vì một cài đặt giao dịch thì bất kỳ ai viết SQL thô với vai runtime cũng tự đặt được, còn chứng minh HMAC cần khóa của tiến trình API (quyết định ở lưu trữ phần B, lượt {RUN}). Route lập điểm nhận không có trường mã định danh trong thân nên phép thử kiểm kê không nêu route nào cần ghim.")
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY}: chuỗi nghiệm thu và phép thử âm của dòng 5 đạt trên SQLite và PostgreSQL lab (một hàm phép thử); mỗi thao tác ghi của nhân viên có một sự kiện audit, phép thử đỏ khi tắt ghi audit trong bộ nhớ; cổng khởi động đạt trên PostgreSQL lab; phép thử SQL thô đạt trên lab: người chỉ có đăng nhập, thành viên, phiên không có chứng minh, tenant khác, nhà cung cấp khác, điểm nhận đã thu hồi đều bị từ chối (42501), đối chứng dương tính đạt, hiệu ứng thứ hai của một sự kiện bị khóa duy nhất từ chối (23505); ruff đạt; bộ mặc định trên sàn mới; fingerprint mới ghi (`{FP12}`). Chưa làm: giao diện với hành trình duyệt, tài liệu module ghi mức L, dòng mới của ma trận cho dòng 5, phần đóng.")
c.brief(HEADING, "11. Test requirements",
        f"Kết quả lượt {RUN}: `tests/test_webhooks.py` có 5 hàm, 9 phép thử thu thập; SQLite 3 đạt, 6 bỏ qua; PostgreSQL lab 8 đạt, 1 bỏ qua ở lần chạy thứ ba (hai lần đầu đỏ: một lỗi của mã ở nhánh gửi lại, đọc câu trả lời sau commit; một lỗi của phép thử, đối chứng dương tính nhắm sự kiện mà API đã ghi hiệu ứng); bộ mặc định {D['passed'] + D['skipped']} phép thử thu thập trên SQLite ({D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi); phép thử kiểm kê chạy riêng sau khi thêm route: 1 đạt, không có route nào cần ghim.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/evidence/AD-56/` có số đo của lượt; `$W/logs/AD-56b-red.log` (đỏ trước khi có mã), `AD-56b-green-1.log` đến `AD-56b-green-5.log`, `AD-56b-lab-1.log` đến `AD-56b-lab-3.log`, `AD-56b-widths-2.log`, `AD-56b-inventory.log`, `AD-56b-migrate-1.log`, `AD-56b-default.log`; công cụ `$W/tmp/r77.py`, `r77_widths.py`, `r77_rows.py`, `r77_rows2.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã ở `{CODE}`; lượt kế lấy khóa bằng mã `{ITEM}` và làm phần còn lại: giao diện cho đúng người nhận (trang điểm nhận và sự kiện cho nhân viên, hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím), tài liệu của module `docs/WEBHOOK-RECEIVER.md`, dòng mới của ma trận cho dòng 5 (ở bảng các dòng bắt buộc, ngoài mục «Dòng thêm bởi AD-19», vì hàm đọc mục đó chỉ nhận bốn tệp của bốn module), rồi rà tiêu chí và đóng ở mức L3 trong lab.")
GROWN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) - len(FIELDS[re.match(r"^\| (\d+)\. ", c.rows[i]).group(1)])
         for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert max(GROWN.values()) <= 1500, GROWN
c.fact(grown=GROWN)

# --- archive: journal, decision, measures -------------------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-13, {LOCK} đến {AT} | {ITEM} | Mã của bộ nhận webhook đầu tiên trong sandbox (phép thử cháy trước khi có mã: 1 lỗi thu thập). Module: điểm nhận thuộc một tenant và một nhà cung cấp, bí mật ký hiện một lần, chỉ chủ agency lập và thu hồi; bộ nhận `POST /api/webhooks/<provider>` với ba đầu đề (mã điểm nhận, dấu giờ, chữ ký HMAC-SHA256 trên «dấu giờ.chân JSON thô»), cửa sổ năm phút; gửi lại trả về kết quả lần đầu, từ chối thì không ghi gì; sổ ghi hiệu ứng bốn loại có khóa duy nhất theo sự kiện. "
    f"Bộ nhận là tên hệ thống `webhook-receiver` có chứng minh giao dịch ký bằng khóa của tiến trình API (quyết định ở phần B). Dòng migration riêng `migrations/webhooks/001_receiver.sql`, cổng khởi động. Năm hàm phép thử trong `tests/test_webhooks.py`: chuỗi nghiệm thu và phép thử âm của dòng 5, cô lập tenant và vai, audit, SQL thô với đối chứng, cổng khởi động. "
    f"SQLite 3 đạt, 6 bỏ qua; PostgreSQL lab 8 đạt, 1 bỏ qua ở lần chạy thứ ba (hai lần đầu đỏ như ghi ở phần D); phép thử kiểm kê 1 đạt; ruff đạt; fingerprint ghi hai lần trước khi commit ({FP12}); lab migrate một lần. Ứng dụng vẫn báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ tư liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt trước nhả khóa). "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn (506 dòng có nội dung); phiên làm việc đọc các dòng mình sửa. | `{CODE}` (mã, migration, phép thử) và commit sổ của lượt này | bộ mặc định {D['passed'] + D['skipped']} thu thập ({D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest) trên cây `{CODE}`; `$W/evidence/AD-56/`, `$W/logs/AD-56b-*` (không kể tệp chứa token) | Lượt {N['next_run']}: phần còn lại của `{ITEM}` (giao diện, tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab) |")
c.decision(
    f"| {DAY} | Bộ nhận webhook ghi sự kiện và hiệu ứng với tên hệ thống `webhook-receiver`, có chứng minh giao dịch ký bằng khóa của tiến trình API, cùng cài đặt giao dịch `amc.webhook_endpoint`; không dùng hàm SECURITY DEFINER để tra điểm nhận | Một cài đặt giao dịch thì bất kỳ ai viết SQL thô với vai runtime cũng tự đặt được, nên nó chỉ là hàng rào; chứng minh HMAC cần khóa của tiến trình API, nên người chỉ có đăng nhập cơ sở dữ liệu không ghi được sự kiện; việc tra điểm nhận theo mã khi chưa biết tenant cần một chính sách đọc riêng cho tên hệ thống đó (tenant để trống lúc tra); hàm SECURITY DEFINER phụ thuộc đặc quyền của vai chạy migration trên bảng có FORCE RLS, chưa đo | Chỉ dùng cài đặt giao dịch (người chỉ có đăng nhập vẫn ghi được); mượn danh một thành viên (làm một người có mặt trong sổ audit trong khi họ không gửi gì); hàm SECURITY DEFINER tra điểm nhận (phụ thuộc vai migration) | Tên hệ thống là một chuỗi cố định trong chính sách nên đổi tên cần một migration; một tiến trình có khóa chứng minh của API ghi được với tên đó; chưa có phép thử cho hai lần gửi đồng thời thật (chỉ nhánh lỗi khóa duy nhất) | Vòng tự động |")
c.measure(f"| `tests/test_webhooks.py` trên PostgreSQL lab (`AMC_TEST_PG=1`), cây chưa commit `{CODE}`, lượt {AT} ngày {DAY} | {LAB[3][1]} đạt, {LAB[3][2]} bỏ qua (nhánh SQLite của phép thử SQL thô), 0 lỗi ({LAB[3][4]} s theo pytest) ở lần chạy thứ ba; lần thứ nhất: {LAB[1][0]} lỗi, {LAB[1][1]} đạt, {LAB[1][2]} bỏ qua (lỗi của mã: câu trả lời của lần gửi lại được đọc sau commit nên 500; lỗi của phép thử: đối chứng dương tính nhắm sự kiện mà API đã ghi hiệu ứng); lần thứ hai: {LAB[2][0]} lỗi, {LAB[2][1]} đạt. Trên SQLite: {GREEN[5][1]} đạt, {GREEN[5][2]} bỏ qua ở lần thứ ba đến thứ năm; lần thứ nhất và thứ hai: 4 lỗi (thứ tự chèn hiệu ứng trước sự kiện vì hai bảng không có quan hệ ORM; bộ giữ của SQLite từ chối cả lần thu hồi; hai lỗi của phép thử). Lần cháy trước khi có mã trên cây `{PREV}`: 1 lỗi thu thập |")
c.measure(f"| Bộ mặc định trên SQLite, cây `{CODE}`, lượt {AT} ngày {DAY} | {D['passed'] + D['skipped']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({SECS} s). Sàn tăng 3 đạt và 6 bỏ qua: tệp phép thử mới `tests/test_webhooks.py` của AD-56 (5 hàm, 9 phép thử thu thập: ba hàm dùng fixture `api` cho ba đạt và ba bỏ qua, một hàm chỉ có ý nghĩa trên lab cho hai bỏ qua, một hàm kiểm cổng khởi động cho một bỏ qua). Ruff trên bốn thư mục đạt. Fingerprint runtime mới `{FP12}` ({len(KEYS)} fingerprint trong tệp khóa), ghi sau fingerprint `{KEYS[-2][:12]}` của cùng lượt |")

# --- the ledger: section 7, counters, schedule, previous run, item in progress, next work, floors, fingerprint, checkpoint ---------------
c.swap(f"| {ITEM} |", "quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS",
       f"quyết định thiết kế ở lưu trữ phần B. Mã của hạng mục ở `{CODE}` (lượt {RUN}, {AT} ngày {DAY}): bộ nhận, sổ ghi, API quản lý, năm hàm phép thử; còn giao diện, tài liệu module, dòng mới của ma trận và phần đóng | IN_PROGRESS")
c.counters(*NEW_COUNTERS, review_note)
for old, new in (
        (f"ở đầu {COUNT_WORD[values[0] - 73]} lượt {values[0] - 2}, {values[0] - 1} và {values[0]} liên tiếp", f"ở đầu {COUNT_WORD[RUN - 73]} lượt {RUN - 3}, {RUN - 2}, {RUN - 1} và {RUN} liên tiếp"),
        (re.search(r"\(lượt này mở lúc \d\d:\d\d, \d+ phút sau khi lượt \d+ nhả khóa lúc \d\d:\d\d:\d\d\)", lich).group(0), f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE})"),
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):
    c.swap("| Lịch |", old, new)
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-13, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã của bộ nhận webhook đầu tiên trong sandbox (commit `{CODE}`): module, dòng migration riêng, cổng khởi động, bộ nhận `POST /api/webhooks/<provider>` và API quản lý; bộ nhận là tên hệ thống `webhook-receiver` có chứng minh giao dịch (một quyết định mới ở lưu trữ phần B). "
    f"`tests/test_webhooks.py` với 5 hàm: SQLite 3 đạt, 6 bỏ qua; PostgreSQL lab 8 đạt, 1 bỏ qua ở lần chạy thứ ba (lần đầu đỏ vì một lỗi của mã ở nhánh gửi lại); phép thử âm của dòng 5 đạt trên cả hai nhánh. Bộ mặc định trên cây `{CODE}`: {D['passed'] + D['skipped']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({SECS} s); sàn tăng 3 đạt và 6 bỏ qua (lý do ở dòng «Sàn test»). Ruff đạt; fingerprint `{FP12}` ghi. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ tư liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS), mã ở `{CODE}` (lượt {AT} ngày {DAY}): bộ nhận, sổ ghi, API quản lý và năm hàm phép thử đã có; còn giao diện cho đúng người nhận, tài liệu của module, dòng mới của ma trận cho dòng 5, phần đóng ở mức L3 trong lab. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và làm phần còn lại theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
OPENED = re.search(r"`AD-56` \(bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5\) đã mở bằng phiếu ở mục 8 ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, quyết định thiết kế ở lưu trữ phần B; việc kế: lấy khóa bằng mã `AD-56` và viết mã theo phiếu \(phép thử cháy trước, rồi migration, bộ nhận, API quản lý\)\.", vk)
assert OPENED, "the sentence about AD-56 of run 76 must be in the row"
c.swap(VK, OPENED.group(0),
       f"`AD-56` (bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5) đã có mã ở `{CODE}` (lượt {AT} ngày {DAY}): bộ nhận, sổ ghi, API quản lý, năm hàm phép thử đạt trên SQLite và PostgreSQL lab; việc kế: giao diện cho đúng người nhận với hành trình duyệt, tài liệu của module, dòng mới của ma trận cho dòng 5, rồi đóng ở mức L3 trong lab.")
c.swap(VK, MODEL_OLD, MODEL_NEW)
TAILOLD = re.search(r"Việc kế: (?:mở `AD-56` bằng phiếu 15 trường|làm `AD-56` theo phiếu), rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD, "the tail of the next work must be in the row"
c.swap(VK, TAILOLD.group(0), f"Việc kế: phần còn lại của `AD-56` (giao diện, tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab), rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
san = c.rows[c._line("| Sàn test |")]
trust_text(san)
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \((.*)$", san)
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
assert HEAD and (OLDNUM.group(2), OLDNUM.group(3)) == ("712", "420") and HEAD.group(3) == "c483d65", san[:200]
c.replace("| Sàn test |", (
    f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}` (thêm tệp phép thử của AD-56, `tests/test_webhooks.py`: 5 hàm, 9 phép thử thu thập, 3 đạt, 6 bỏ qua): {D['passed'] + D['skipped']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({SECS} s). So với sàn trước đó ({OLDNUM.group(2)} đạt, {OLDNUM.group(3)} bỏ qua): thêm {D['passed'] - int(OLDNUM.group(2))} đạt và {D['skipped'] - int(OLDNUM.group(3))} bỏ qua, đều do tệp phép thử mới (ba hàm dùng fixture `api` cho ba đạt và ba bỏ qua; một hàm chỉ có ý nghĩa trên lab cho hai bỏ qua; một hàm kiểm cổng khởi động cho một bỏ qua); không phép thử nào khác đổi trạng thái. "
    f"Trước đó, lượt {HEAD.group(1)} ngày {HEAD.group(2)} trên cây `{HEAD.group(3)}` ({HEAD.group(4)}"))
kt = c.rows[c._line("| Kiểm thử |")]
trust_text(kt)
KHEAD = re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, cây `[0-9a-f]{7}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09 và AD-19, nay ở lưu trữ phần E\)\.", kt)
assert KHEAD, kt[:200]
c.swap("| Kiểm thử |", KHEAD.group(0), (
    f"Mặc định {D['passed'] + D['skipped']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-56 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09 và AD-19 ở lưu trữ phần E)."))
fp = c.rows[c._line("| Fingerprint runtime |")]
trust_text(fp)
c.swap("| Fingerprint runtime |", "fingerprint mới nhất `17de091a4f70` ghi ở lượt 11:44 ngày 13/12/2026", (
    f"fingerprint mới nhất `{FP12}` ghi ở lượt {APPENDS[1]} ngày {DAY} sau khi sửa nhánh gửi lại của bộ nhận webhook AD-56 (đọc câu trả lời trước khi commit; phát hiện trên PostgreSQL lab), sau một fingerprint khác ở lượt {APPENDS[0]} ngày {DAY} khi thêm module bộ nhận webhook của AD-56 (`app/webhooks.py`, `app/webhook_models.py`, `app/database.py`, `app/main.py`, `migrations/apply.py`, `migrations/webhooks/`, `migrations/webhooks_contract.py`), {len(KEYS)} fingerprint trong tệp khóa; trước đó fingerprint `17de091a4f70` ghi ở lượt 11:44 ngày 13/12/2026"))
c.swap("| Fingerprint runtime |", "193 fingerprint trong tệp khóa;", "193 fingerprint trong tệp khóa lúc đó;")
knext = c.rows[c._line("| Kế tiếp |")]
NEXTOLD = re.search(r"Lượt 76 \(\d\d:\d\d\): mở AD-56 bằng phiếu 15 trường ở mục 8 trước khi viết mã, sáu quyết định thiết kế ở lưu trữ phần B, không viết mã", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-200:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): mã của bộ nhận webhook của AD-56 (`{CODE}`): bộ nhận có chữ ký, sổ ghi hiệu ứng có khóa duy nhất, API quản lý, 5 hàm phép thử đạt trên SQLite và PostgreSQL lab")
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã ở `{CODE}`) và làm phần còn lại theo phiếu ở mục 8, theo thứ tự: "
    "(1) giao diện cho đúng người nhận: trang điểm nhận và sự kiện của webhook cho nhân viên (lập điểm nhận với bí mật hiện đúng một lần, danh sách điểm nhận, thu hồi, danh sách sự kiện) ở `app/static`, đạt ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím, với hành trình Chromium (mẫu: `$W/tmp/r64.py` cho lượt chỉ có giao diện, `r69.py` cho giao diện rồi đóng; trong phép thử duyệt phải import fixture `client` của `tests/browser_c3_content_gate.py`); "
    f"(2) tài liệu của module `docs/WEBHOOK-RECEIVER.md` theo cấu trúc của `docs/PR16-ONBOARDING.md`, ghi mức L đã đạt và phần chưa làm; (3) dòng mới của ma trận cho dòng 5, ở bảng các dòng bắt buộc và ngoài mục «Dòng thêm bởi AD-19» (hàm đọc mục đó chỉ nhận bốn tệp của bốn module), dẫn tới phép thử của `tests/test_webhooks.py`, ghi bằng script riêng giữ CRLF (`$W/tmp/r60_matrix.py` là mẫu); "
    "(4) rà từng tiêu chí của trường 10, viết «Thách thức dành cho người phản biện», đóng ở mức L3 trong lab (phiếu sang lưu trữ phần E); mỗi lần đổi `app/` hay `migrations/`: `auto_runtime_lock.py check` rồi `append --reason` trước khi chạy migrate của lab; commit tệp của hạng mục trước guard. Không gọn trong một lượt thì dừng ở trạng thái nhất quán và để IN_PROGRESS. "
    f"Sau AD-56: AD-58, AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, bảy quyết định mới nhất ở lưu trữ phần B, mã ở `app/webhooks.py` và `tests/test_webhooks.py`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
SCHEDOLD = re.search(r"Lịch: ở đầu (ba|bốn|năm|sáu) lượt [\d, và]+ liên tiếp ứng dụng báo `enabled` \d, `\w+` trong khi cả (ba|bốn|năm|sáu) lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt\. Đầu lượt \d+ nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm\.", REST)
assert SCHEDOLD and REST.count(MODEL_OLD) == 1 and REST.count(" và của PR & Influence ở mức 1; ghi fingerprint") == 1, (bool(SCHEDOLD), REST.count(MODEL_OLD))
REST = REST.replace(SCHEDOLD.group(0), (
    f"Lịch: ở đầu {COUNT_WORD[RUN - 73]} lượt {RUN - 3}, {RUN - 2}, {RUN - 1} và {RUN} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
REST = REST.replace(MODEL_OLD, MODEL_NEW).replace(" và của PR & Influence ở mức 1; ghi fingerprint", ", của PR & Influence ở mức 1 và của bộ nhận webhook ở mức 1; ghi fingerprint")
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson("Một đường trả về mới của một route cũng phải đọc câu trả lời trước khi commit: lượt 77 lặp lại bài học của lượt 63 ở nhánh «gửi lại webhook» (đọc kết quả sau commit nên máy chủ trả 500 trên PostgreSQL lab, còn SQLite xanh vì không có chính sách dòng); và khi hai bảng không có quan hệ ORM, thứ tự chèn trong một giao dịch là của người viết (hiệu ứng trước sự kiện thì vi phạm khóa ngoài). Mỗi đường trả về (lần đầu, gửi lại, lỗi khóa duy nhất) cần phép thử riêng trên lab. Lượt 77.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "code": CODE, "prev": PREV, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "default": D, "green": GREEN, "lab": LAB, "fingerprint": FP12,
             "fingerprints_before": KEYS[-2][:12], "fingerprint_count": len(KEYS), "items": {"total": len(items), "done": DONE, "tally": dict(tally)},
             "gap": GAP, "prev_release": PREV_RELEASE, "grown": GROWN, "appends": APPENDS, "files": sorted(FILES)}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-77.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
