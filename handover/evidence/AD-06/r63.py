"""Run 63: open AD-06 (SAA-09 Support/Admin in the sandbox) and build its data and API part with tests; the sheet, the stage criteria
and AD-57 were written and committed first. The records are short (decision of the seventh review): the work is described once,
in the journal row; every other row gets one sentence. Every number comes from the test logs, the lock logs, the lock file, the
migration files or the ledger row it replaces; the day is read from the clock at write time.
Usage: r63.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
PREFIX, BRIEF_COMMIT, CODE, PREV = "AD-06a", "fd33159", "3740781", "7cbfb24"
BRIEF = "### AD-06 · SAA-09 Support/Admin trong sandbox"
FIELDS = ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
c = Closing(repo, W, DRY, "r63")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 63 → «sáu mươi ba»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
S = c.fact(sqlite=log(f"{PREFIX}-sqlite.log"), lab=log(f"{PREFIX}-lab.log"))
assert (S["sqlite"]["failed"], S["lab"]["failed"], S["lab"]["passed"], S["lab"]["skipped"]) == (0, 0, 65, 2), S
assert D["exit"] == 0 and D["failed"] == 0 and D["xfail"] == 0 and D["subtests"] == 43, D
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
RED = c.log(f"{PREFIX}-red.log")
assert "No module named 'app.support_desk'" in RED and "pytest exit=2" in RED, RED[-400:]
R = c.fact(red=int(re.search(r"(\d+) error in ([\d.]+)s", RED).group(1)), red_seconds=float(re.search(r"(\d+) error in ([\d.]+)s", RED).group(2)),
           red_tree=re.search(r"tree ([0-9a-f]{7}) uncommitted=(\d+)", RED).group(1))
assert R["red"] == 1, R
TRIES = c.fact(lab_tries=len(list((W / "logs").glob(f"{PREFIX}-lab-try*.log"))))
assert TRIES["lab_tries"] == 5, TRIES
T1, T2, T4 = log(f"{PREFIX}-lab-try1.log"), log(f"{PREFIX}-lab-try2.log"), log(f"{PREFIX}-lab-try4.log")
c.fact(try_failed=[T1["failed"], T2["failed"], T4["failed"]])
assert (T1["failed"], T2["failed"], T4["failed"]) == (2, 1, 1) and "pytest exit=4" in c.log(f"{PREFIX}-lab-try3.log")
assert log(f"{PREFIX}-lab-try5.log")["failed"] == 0
REM = re.search(r"\{'public\.support_incident_events': (\d+), 'public\.support_recovery_conditions': (\d+), 'public\.support_incidents': (\d+)\}", c.log(f"{PREFIX}-lab-reinstall.log"))
X = c.fact(removed=[int(REM.group(k)) for k in (3, 2, 1)])
M1 = c.log(f"{PREFIX}-lab-migrate.log")
assert "AMC schema version 27 ready" in M1 and "Unsupported adapter, role or skill version for director" in M1 and "Command failed" in M1
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-2.log") and "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate-3.log")
LOCK = c.log(f"{PREFIX}-lock-check-final.log")
FP = re.search(r"fingerprint\s+: ([0-9a-f]{64})", LOCK).group(1)
FIRST = re.search(r"fingerprint\s+: ([0-9a-f]{64})", c.log(f"{PREFIX}-lock-check-1.log")).group(1)
assert "RESULT: APPROVED" in LOCK and re.search(r"already recorded\s+: True", LOCK) and FP != FIRST
lock = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
L = c.fact(fingerprints=len(lock), fp=FP, fp_short=FP[:12], first_short=FIRST[:12], appends=len(list((W / "logs").glob(f"{PREFIX}-lock-append*.log"))))
assert L["fingerprints"] == 187 and L["appends"] == 2 and FP in lock and FIRST in lock and list(lock)[-1] == FP, L
SQL = (repo / "migrations" / "support_desk" / "001_incidents.sql").read_text(encoding="utf-8")
APP = (repo / "app" / "support_desk.py").read_text(encoding="utf-8")
MODELS = (repo / "app" / "support_models.py").read_text(encoding="utf-8")
TEST = (repo / "tests" / "test_support_desk.py").read_text(encoding="utf-8")
INV = (repo / "tests" / "test_body_identifier_inventory.py").read_text(encoding="utf-8")
C = c.fact(tables=SQL.count("CREATE TABLE public.support_"), policies=SQL.count("CREATE POLICY"), pg_triggers=SQL.count("CREATE TRIGGER"), guards=MODELS.count("CREATE TRIGGER IF NOT EXISTS"),
           operations=len(re.findall(r"^@router\.", APP, re.M)), tests=len(re.findall(r"^def test_", TEST, re.M)), api_tests=len(re.findall(r"^def test_.*\((api|.* api)", TEST, re.M)),
           pins=INV.count("/api/tenants/{tenant_id}/support/"), sql_refused="42501", width=24, files=7, folders=4, schema=27, schema_next=28, next_marker="028",
           sla=(30, 240, 240, 1440, 1440, 4320), severities=(1, 2, 3), widths=(1440, 820, 390), version=1)
assert (C["tables"], C["policies"], C["pg_triggers"], C["operations"], C["tests"], C["api_tests"], C["pins"], C["guards"]) == (3, 7, 3, 8, 3, 2, 2, 8), C
assert 'kind varchar(24) NOT NULL' in SQL and "GRANT UPDATE (owner_id, status, acknowledged_at, resolved_at)" in SQL
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_day=old.group(2), floor_code=old.group(3))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
LESSONS = len([r for r in c.lesson_rows if re.match(r"^\d+\. ", r)])
N = c.fact(
    run=63, prev=62, next_run=64, review8_run=66, review32_run=65, review_no=7, next_review_no=8, prefix=PREFIX, code=CODE, brief_commit=BRIEF_COMMIT,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)), lesson_flake=LESSONS + 1,
)
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2)) == (1097, 694, 403, 43, "41a79b9", "13/12/2026"), N
# Two new test functions use the two-branch fixture and one is pure: two passed and two skipped variants more, plus the pure one.
assert (N["added_passed"], N["added_skipped"], N["added_collected"]) == (C["api_tests"] + 1, C["api_tests"], 2 * C["api_tests"] + 1), N
assert N["passed"] == N["old_passed"] + N["added_passed"] and N["skipped"] == N["old_skipped"] + N["added_skipped"], N
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [62, 62, 0, 12, 4, 29], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 62, two commits below HEAD (the sheet, the code); it is rewritten after this run's records commit.
assert H["head"] == CODE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {BRIEF_COMMIT: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted([
    "app/database.py", "app/main.py", "app/support_desk.py", "app/support_models.py", "migrations/apply.py", "migrations/registry-runtime.lock.json",
    "migrations/support_desk/001_incidents.sql", "tests/test_body_identifier_inventory.py", "tests/test_support_desk.py"])})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
before_fields = {field: len(c.rows[next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))]) for field in FIELDS}
assert (words(N["run"]), words(values[3])) == ("sáu mươi ba", "mười hai"), (words(N["run"]), words(values[3]))
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"tệp AD-06 và sáu tệp liên quan trên PostgreSQL lab: {S['lab']['passed']} đạt, {S['lab']['skipped']} bỏ qua ({d(S['lab']['seconds'])} s)")
FP = L["fp_short"]

# --- section 0: one sentence per row -----------------------------------------------------------------------------------------------------
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-06` đang làm (IN_PROGRESS) từ lượt 02:19 ngày {DAY['day']}. Lượt này: phần dữ liệu và API của SAA-09 có mã và phép thử đạt trên SQLite và PostgreSQL lab (`{CODE}`); "
          f"còn giao diện, phép thử cổng khởi động và tài liệu của module. Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
OPEN = "`AD-06` (SAA-09 Support/Admin, sandbox),"
assert c.rows[c._line("| Việc kế |")].count(OPEN) == 1
c.swap("| Việc kế |", OPEN, f"`AD-06` (SAA-09 Support/Admin, sandbox; mở ở lượt {N['run']} với phần dữ liệu và API đã có phép thử: còn giao diện, phép thử cổng khởi động và tài liệu của module rồi đóng hạng mục, xem trường 15 của phiếu),")
c.swap("| Việc kế |", "(mẫu: `$W/tmp/r60.py` cho lượt có phép thử, `$W/tmp/r61.py` cho lượt đóng hạng mục hay milestone, `$W/tmp/r58.py` cho lượt review)",
       f"(mẫu: `$W/tmp/r{N['run']}.py` và `$W/tmp/r{N['run']}_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r{N['prev']}.py` cho lượt đo và đóng hạng mục, `$W/tmp/r60.py` cho lượt có phép thử, `$W/tmp/r58.py` cho lượt review)")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {started} đến {AT}: `AD-06` (IN_PROGRESS), không gọi mô hình. Lập phiếu, ghi tiêu chí của giai đoạn bốn module ở mục 9 và thêm AD-57 (`{BRIEF_COMMIT}`); "
          f"phần dữ liệu và API của module SAA-09 với phép thử (`{CODE}`), mô tả ở bảng lượt. {RESULTS} |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 23:07 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt 23:07 ngày 12/12/2026")
c.items(58, 15)
WAIT = "nếu có thì cần quyết ai được đặt và thao tác nào bị từ chối."
c.tail("| Chờ chủ dự án |", WAIT, f"{WAIT} Thêm từ lượt {AT} ngày {DAY['day']} (AD-06): mức SLA của module hỗ trợ ở sandbox là giả định kỹ thuật (p1: {C['sla'][0]} phút tiếp nhận và {C['sla'][1]} phút khôi phục; p2: {C['sla'][2]} và {C['sla'][3]}; p3: {C['sla'][4]} và {C['sla'][5]}); "
                                        f"cần quyết mức cam kết theo gói, và ai được xác nhận điều kiện khôi phục ở tenant chỉ có một nhân viên (hiện là người báo sự cố hoặc admin, chủ tenant).")
KEEP = "Lý do ghi ở trường 11 của phiếu AD-05."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1 and span.count(KEEP) == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (thêm {N['added_collected']} phép thử thu thập: {C['tests']} hàm phép thử của AD-06, {C['api_tests']} trong đó có hai nhánh; có đổi tệp dưới `app/` và `migrations/`): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là nhánh PostgreSQL lab của {C['api_tests']} phép thử dùng fixture `api`, "
       f"bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab. Lý do ghi ở trường 11 của phiếu AD-06.")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Sau thay đổi của lượt {AT} (AD-06: có đổi tệp dưới `app/` và `migrations/`) bộ này chưa chạy lại; nhánh PostgreSQL lab của {C['files']} tệp liên quan chạy lại trên cây `{CODE}`: {S['lab']['passed']} đạt, {S['lab']['skipped']} bỏ qua ({d(S['lab']['seconds'])} s)")
c.replace("| Fingerprint runtime |",
          f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP}` ghi ở lượt {AT} ngày {DAY['day']} sau khi thêm phần dữ liệu và API của AD-06 (`app/support_desk.py`, `app/support_models.py`, `app/main.py`, `app/database.py`, `migrations/apply.py`, `migrations/support_desk/`), "
          f"{L['fingerprints']} fingerprint trong tệp khóa; bảng đầy đủ ở lưu trữ phần D |")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: tiếp `AD-06` (IN_PROGRESS): giao diện của module hỗ trợ cho hai người nhận (người báo và owner), phép thử cổng khởi động, tài liệu của module rồi đóng hạng mục; khóa lượt kế lấy bằng mã `AD-06`. "
          f"Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}; lần rà 32 ở lượt {N['review32_run']}). "
          f"Bắt đầu bằng: trường 15 của phiếu AD-06 ở mục 8, `app/support_desk.py`, `tests/test_support_desk.py`, đoạn «Tiêu chí của giai đoạn bốn module» ở mục 9. Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. "
          f"Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` (mẫu: `$W/tmp/r{N['run']}.py` và `$W/tmp/r{N['run']}_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r{N['prev']}.py` cho lượt đo và đóng hạng mục, `$W/tmp/r60.py` cho lượt có phép thử, `$W/tmp/r58.py` cho lượt review); "
          f"sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check` rồi `append --reason` trước cả bước `migrate` của lab (bước phát hành registry từ chối khi fingerprint chưa ghi lại); nhánh SQLite không có chính sách dòng nên phải chạy nhánh PostgreSQL lab của tệp mới trước khi tin kết quả; "
          f"chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; nhãn giờ và ngày lấy từ giờ ghi thật. "
          f"Lab: `amc-auto-pg` đang chạy (lược đồ {C['schema']} cộng dòng migration của support desk ở mức {C['version']}), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. "
          f"Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. "
          f"Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.swap("| AD-06 |", " | IN_PROGRESS",
       f"; lượt {AT} ngày {DAY['day']}: mở hạng mục (phiếu, tiêu chí giai đoạn ở mục 9, AD-57; `{BRIEF_COMMIT}`); phần dữ liệu và API của SAA-09 có {C['tables']} bảng với {C['policies']} chính sách dòng, {C['operations']} thao tác API và {C['tests']} hàm phép thử đạt trên SQLite và PostgreSQL lab (`{CODE}`), xem bảng lượt; còn giao diện, phép thử cổng khởi động và tài liệu | IN_PROGRESS")
c.after("| Nhiều văn bản điều hành", [
    f"| SAA-09 ở sandbox (AD-06): mức SLA là giả định kỹ thuật; người liên hệ của khách không gọi được brand khi báo sự cố vì chính sách đọc của bảng `brands` chỉ cho nhân viên; chưa có giao diện, chưa có thông báo khi vỡ hạn "
    f"| Khách có thể đọc mức sandbox là cam kết; báo sự cố của người liên hệ không gắn được với brand | Vòng tự động (AD-06); chủ dự án quyết mức SLA cam kết | Mở từ lượt {AT} ngày {DAY['day']} |"])


def brief(field, text):
    """Append one sentence to a field of the AD-06 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT}: phần (1), (2), (3) và (4) có mã (`{CODE}`), mô tả ở bảng lượt; chưa có giao diện và tài liệu của module.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: chuỗi nghiệm thu và phép thử âm đạt trên SQLite và PostgreSQL lab; ruff đạt; bộ mặc định trên sàn mới; fingerprint `{FP}` ghi; còn giao diện, tài liệu và phép thử cổng khởi động, nên giữ IN_PROGRESS.")
brief("11. Test requirements", f"Lượt {AT}: {C['tests']} hàm phép thử, {C['api_tests']} trong đó dùng fixture `api` nên bộ mặc định thêm {N['added_skipped']} phép thử bỏ qua; đo riêng trên lab: tệp AD-06 cùng sáu tệp liên quan {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s).")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/evidence/AD-06/` (số liệu chốt sổ, bản trích log, các công cụ của lượt); `$W/logs/{PREFIX}-*` (không kể tệp chứa token).")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: lượt {N['next_run']} làm giao diện của module cho hai người nhận (người báo: danh sách và biểu mẫu; owner: tiếp nhận, điều kiện, đóng), kiểm ở {C['widths'][0]} px, {C['widths'][1]} px và {C['widths'][2]} px, sáng và tối, bằng bàn phím; thêm phép thử cổng khởi động từ chối khi dòng support desk thiếu; "
                                      f"cập nhật dòng SAA-09 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`; rồi đóng AD-06 và sang AD-07. Lab đã cài dòng migration này.")
after_fields = {field: len(c.rows[next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))]) for field in FIELDS}
GROWN = c.fact(growth=sum(after_fields[field] - before_fields[field] for field in FIELDS))
assert GROWN["growth"] <= 1500, GROWN

# --- section 12 ------------------------------------------------------------------------------------------------------------------------------
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`;")
OLD_WHY = "trường 11 của phiếu AD-05, nay ở lưu trữ phần E)"
assert c.rows[c._line("| Kiểm thử |")].count(OLD_WHY) == 1
c.swap("| Kiểm thử |", OLD_WHY, "trường 11 của phiếu AD-05, nay ở lưu trữ phần E; lý do lần tăng gần nhất ở trường 11 của phiếu AD-06)")
c.tail("| Kế tiếp |", "4 bỏ qua", f"4 bỏ qua; Lượt {N['run']} ({AT}): mở AD-06 với phiếu và tiêu chí của giai đoạn bốn module ở mục 9 (`{BRIEF_COMMIT}`); phần dữ liệu và API của SAA-09 với {C['tests']} hàm phép thử đạt trên SQLite và PostgreSQL lab (`{CODE}`); thêm AD-57")

# --- the archive: the one full description, a short measurement row, two decisions, one lesson ------------------------------------------------
c.journal(f"| 2026-12-13, {started} đến {AT} | AD-06 | `AD-06` mở và giữ IN_PROGRESS. Trước khi viết mã: lập phiếu 15 trường, ghi tiêu chí của giai đoạn bốn module vào mục 9 (mục 9 đã đòi ghi trước khi bắt đầu) và thêm AD-57 cho phần của SAA-09 ngoài tín hiệu nghiệm thu (`{BRIEF_COMMIT}`). "
          f"Phần dữ liệu và API của SAA-09: {C['tables']} bảng trong dòng migration riêng `migrations/support_desk/001_incidents.sql` (bảng phiên bản `amc_acl.support_versions`, số lược đồ lõi giữ nguyên): {C['policies']} chính sách dòng (nhân viên thấy mọi sự cố của tenant; người liên hệ của khách chỉ thấy và báo cho khách mình; người ngoài tenant không có scope nào), "
          f"trigger chuyển trạng thái, lịch sử chỉ nhận chèn; nhánh SQLite nhận {C['guards']} trigger giữ cùng luật. API: {C['operations']} thao tác dưới `/api/tenants/<tenant_id>/support/incidents`: báo sự cố (gửi lại cùng khóa trả lại chính sự cố), đọc danh sách và đọc một sự cố, gọi tên owner (chỉ admin hay chủ tenant; owner phải là nhân viên của tenant), tiếp nhận (chỉ owner), nêu điều kiện khôi phục, "
          f"xác nhận điều kiện (người báo hay admin, chủ tenant; một lần), đóng sự cố (chỉ owner, sau khi tiếp nhận và khi mọi điều kiện đã xác nhận); thời hạn SLA tính từ mức độ lúc báo và lưu vào sự cố, trạng thái SLA tính lúc đọc (`{CODE}`). "
          f"Phép thử `tests/test_support_desk.py`: {C['tests']} hàm, gồm một hàm thuần đo trạng thái SLA bằng đồng hồ đặt được, một hàm đi hết tín hiệu nghiệm thu, một hàm đo cô lập tenant và khách ở API (mỗi lần từ chối gửi hai lần, không ghi gì, có đối chứng) và ở SQL thô trên PostgreSQL (báo sự cố thô của người ngoài scope bị chính sách từ chối `{C['sql_refused']}`; tiếp nhận thô của nhân viên không phải owner bị trigger từ chối `{C['sql_refused']}`). "
          f"Bảng ghim route thêm {C['pins']} route với ba trường mã, mỗi trường có phép thử âm dùng bản ghi thật ở scope khác. "
          f"Phát hiện ở nhánh PostgreSQL mà SQLite không bắt được: đọc lại dòng sau commit thì mất chữ ký của phiên (sửa: dựng câu trả lời trước khi commit); người liên hệ của khách không đọc được bảng `brands` (sửa: họ báo cho khách của mình, không gọi brand); cột `kind` của lịch sử ngắn quá (sửa: {C['width']} ký tự, gỡ bản nháp của dòng migration trong lab rồi cài lại: bỏ {X['removed'][0]} sự cố, {X['removed'][1]} điều kiện, {X['removed'][2]} sự kiện của các lần chạy thử). "
          f"Lượt bỏ qua của bộ mặc định tăng {N['added_skipped']} vì {C['api_tests']} hàm phép thử dùng fixture `api`. Bước `migrate` của lab từ chối phát hành registry cho tới khi fingerprint được ghi lại, nên ghi hai lần trong lượt (bản đầu `{L['first_short']}`, bản cuối `{FP}`). "
          f"Chưa có: giao diện, thông báo khi vỡ hạn, phép thử cổng khởi động, tài liệu của module. | `{BRIEF_COMMIT}` (phiếu, tiêu chí, AD-57), `{CODE}` (mã, phép thử, tệp khóa runtime), commit ghi sổ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | Lượt {N['next_run']}: giao diện của module, phép thử cổng khởi động, tài liệu, rồi đóng AD-06 |")
c.decision(f"| {DAY['day']} | Dòng migration riêng `migrations/support_desk/` với bảng phiên bản `amc_acl.support_versions`; không nâng số lược đồ lõi lên {C['schema_next']} | Số lược đồ là cổng khởi động và cổng của công cụ migration (AD-45); nâng số làm đổi mọi câu «lược đồ 27» và điều kiện của ba phép thử AD-44, trong khi module nghiệp vụ không chạm lược đồ lõi; dòng business workspace và dòng C3 đã làm theo cách này | Thêm migration {C['next_marker']} vào dãy lõi | Lớp không đánh số lớn dần; mỗi dòng phải có cổng khởi động riêng (dòng này có) | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.decision(f"| {DAY['day']} | Mức SLA sandbox của SAA-09: p1 tiếp nhận {C['sla'][0]} phút và khôi phục {C['sla'][1]} phút; p2 {C['sla'][2]} và {C['sla'][3]}; p3 {C['sla'][4]} và {C['sla'][5]}, theo giờ đồng hồ; điều kiện khôi phục do người báo sự cố hoặc admin, chủ tenant xác nhận; người liên hệ của khách không gọi brand khi báo | Chưa có mức nào trong repo; khách và agency cần thấy hạn ngay từ sandbox; người sửa không tự xác nhận; người liên hệ của khách không đọc được bảng `brands` | Lấy mức theo gói (chưa có mô hình gói; AD-08 chưa làm); chỉ nhân viên xử lý và tự xác nhận; cho người liên hệ gọi brand qua hàm tra vượt chính sách dòng | Mức này có thể bị đọc là cam kết; tenant chỉ có một nhân viên phải nhờ admin xác nhận | Giả định kỹ thuật của vòng tự động; mức cam kết do chủ dự án quyết |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. Tệp AD-06 và sáu tệp liên quan: SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s); PostgreSQL lab {S['lab']['passed']} đạt, {S['lab']['skipped']} bỏ qua ({d(S['lab']['seconds'])} s). "
          f"Lần cháy trước khi có mã, cây `{R['red_tree']}`: {R['red']} lỗi thu thập ({d(R['red_seconds'])} s); năm lần chạy thử trên lab trước lần đạt (lần thứ nhất hai phép thử lỗi, lần thứ hai một, lần thứ ba lỗi thu thập sau một lần sửa dở, lần thứ tư một). Ruff trên bốn thư mục đạt. Fingerprint runtime `{FP}` ghi sau khi thêm phần dữ liệu và API của AD-06 |")
c.lesson("Trước khi tra một bảng cho vai khách, đọc chính sách đọc của bảng đó trên PostgreSQL: `brands` chỉ cho nhân viên, nên một tra cứu đạt ở SQLite trả rỗng ở lab. Và không đọc lại dòng sau `commit`: chữ ký của phiên gắn với giao dịch, nên câu trả lời phải được dựng trong giao dịch đã ghi.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line or "(00:58)" in line for line in fresh), "a dict repr or the time of a scratch run leaked into a new line"
if not DRY:
    facts = {"head": H["head"], "at": AT, "day": DAY["day"], "run": N["run"], "default": D, "sqlite": S["sqlite"], "lab": S["lab"], "code": C, "fingerprint": FP, "first_fingerprint": L["first_short"],
             "fingerprints": L["fingerprints"], "removed": X["removed"], "growth": GROWN["growth"]}
    (W / "evidence" / "AD-06").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-06" / "closing-facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(c.write())
