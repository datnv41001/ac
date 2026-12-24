"""Run 52: the SQL-level acceptance test of the plan context insert policy (matrix row 9, the «correct block accepted» branch and the five
bound fields) in tests/test_review_plan_context_policy.py. Every number comes from the test logs, the mutation logs, the default-suite log
or the ledger row it replaces.
Usage: r52.py <repo> <W> [--dry]"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402
from run_docs_lib import num  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
CODE, PREFIX = "0b6dd1f", "AD-05ag"
c = Closing(repo, W, DRY, "r52")
T = c.clock()
AT, TODAY = T["at"], "12/12/2026"


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


D = c.pytest_log("AD-05ag-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
assert D["xfail"] == 0, D
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
S = c.fact(sqlite=log("AD-05ag-sqlite.log"), lab=log("AD-05ag-postgres.log"), mutated=log("AD-05ag-mutation-digest-2-mutated.log"),
           restored=log("AD-05ag-mutation-digest-2-restored.log"))
assert D["exit"] == 0 and D["skipped"] == 393 and D["passed"] == 689 and D["subtests"] == 43, D
assert (S["sqlite"]["skipped"], S["sqlite"]["passed"], S["lab"]["passed"], S["lab"]["skipped"]) == (2, 0, 2, 0), S
assert (S["mutated"]["failed"], S["mutated"]["passed"], S["restored"]["passed"], S["restored"]["failed"]) == (1, 0, 1, 0), S
REPORT = (W / "logs" / "AD-05ag-mutation-digest-2.log").read_text(encoding="utf-8")
assert "('another digest', 'None')" in REPORT and "definition restored equal: True" in REPORT and "MUTATION red as expected | restored run green" in REPORT, REPORT
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt 20:06 ngày 12/12/2026 trên cây `4821b76` \(thêm 6 phép thử của `tests/test_error_response_hygiene.py`, không đổi tệp dưới `app/`\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)\.", floor_row)
assert old, floor_row[:400]
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
N = c.fact(
    run=52, next_run=53, review7_run=58, next_review_no=7, review_no=6, refused=42501, fields=6, bound_fields=5,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(1)), old_passed=int(old.group(2)), old_skipped=int(old.group(3)), old_subtests=int(old.group(4)),
    added_passed=passed - int(old.group(2)), added_skipped=skipped - int(old.group(3)), added_collected=collected - int(old.group(1)),
    added_functions=1, prefix=PREFIX, code=CODE, tools=[52], policy_runs=[26, 52],
)
assert (N["collected"], N["passed"], N["skipped"], N["added_passed"], N["added_skipped"], N["added_collected"]) == (1082, 689, 393, 0, 1, 1), N
assert N["old_collected"] == 1081 and N["old_passed"] == 689 and N["old_skipped"] == 392, N
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
N.update(c.fact(unswept=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 1, unchecked=int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1)),
                studio=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 2))
assert (N["unswept"], N["studio"], N["unchecked"]) == (6, 5, 3), N
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [51, 51, 0, 12, 1, 18], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05ag-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation("AD-05ag-automation-check.log")["app"]
c.tally_folded()
H = c.head()
# The backup still holds the previous records commit, the parent of the test commit; it is rewritten after this run's records commit.
parent = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD^"], capture_output=True, text=True).stdout.strip()
assert H["head"] == CODE and H["backup"] == parent, (H, parent)
c.fact(rows=[1, 2, 3, 4, 6, 7, 8, 9], review8=8, g=[7, 8, 9], m=[1, 2, 3])


def d(value):
    """Seconds with a decimal comma; the shared library hands the suite seconds over as a string."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def words(value):
    """A count in words, lower case (12 → «mười hai», 52 → «năm mươi hai»)."""
    if value < 10:
        return UNITS[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + UNITS[value % 10])
    unit = "mốt" if value % 10 == 1 else UNITS[value % 10]
    return UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(values[3])) == ("năm mươi hai", "mười hai"), (words(N["run"]), words(values[3]))


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


TEST = "`tests/test_review_plan_context_policy.py`"
WHAT = (f"nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context` có phép thử ở cấp SQL trong {TEST} (`{CODE}`): bản chép qua SQL thô của một bản chia sẻ lên tài liệu có run được tạo từ kế hoạch đã duyệt "
        f"được chấp nhận khi khối kế hoạch đúng là commission của run, và bị từ chối {N['refused']} khi lệch một trong {N['bound_fields']} trường bị ràng buộc (mã kế hoạch, phiên bản, digest, kết quả mục tiêu, thời hạn); "
        f"cùng khối đó bị từ chối khi tài liệu chưa có run như vậy")
LIMIT = "hàng run do phép thử ghi theo cách ghi của đường xếp việc và của worker, không phải bằng đường xếp việc thật"
MUTATION = (f"bỏ phép so digest khỏi chính sách `review_plan_context` trên cơ sở dữ liệu lab thì phép thử mới đỏ đúng ở cặp «digest khác» ({d(S['mutated']['seconds'])} s: khối đó được chấp nhận thay cho {N['refused']}), "
            f"sau khi hoàn nguyên bằng tệp migration 027 thì định nghĩa giống hệt và phép thử xanh lại ({d(S['restored']['seconds'])} s)")
LEFT = (f"{N['unswept']} thao tác của dòng 3 ({N['studio']} thao tác sản xuất studio và 1 route mới của kiểm kê ba), {N['unchecked']} trường `distribution.*`, các đường còn lại của dòng 1, 2, 4, 7")
ORDER = (f"`AD-05`, từ lượt {N['next_run']}: (1) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant; (2) dựng một lần đường ống cần run thật cho nhóm còn lại của dòng 3 ({N['studio']} thao tác sản xuất studio dưới "
         f"`…/deliverables/<did>/studio/production/` và {N['unchecked']} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition`) và các đường workforce còn lại của dòng 4 và dòng 7: đọc trước phép thử có sẵn của các route này; "
         f"việc đã đo ở lượt {N['run']}: fixture `commission_lab` của `tests/strategy_runtime_fixtures.py` dựng được một run thật có tài liệu đã duyệt trên PostgreSQL mà không gọi mô hình (run không có commission), nên thử năm route sản xuất studio "
         f"trên tài liệu của hai `commission_lab` (tenant này và tenant khác) trước khi tính đến ngân sách mô hình; nếu vẫn cần mô hình thì ghi ngân sách ở trường 9 trước khi gọi. Dòng 8 hết phần thiếu từ lượt 51; dòng 9 có phép thử ở cấp SQL cho cả hai nhánh từ lượt {N['run']}. "
         f"Sau (1) và (2): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao.")

# --- section 0 --------------------------------------------------------------------------------------------------------------
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: {WHAT}. {LIMIT[0].upper() + LIMIT[1:]}. Không sửa mã sản phẩm. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}. "
          "Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 52: ", "viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao."
head = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1 and head.count("(3) dựng một lần đường ống cần run thật") == 1, head[:200]
trust("| Việc kế |")
c.swap("| Việc kế |", "`$W/tmp/r51.py`", "`$W/tmp/r52.py`")
c.swap("| Việc kế |", "`$W/tmp/r51_matrix.py`", "`$W/tmp/r52_matrix.py`")
c.swap("| Việc kế |", head, ORDER)
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). {WHAT[0].upper() + WHAT[1:]}; {LIMIT}. Kiểm đột biến trên cơ sở dữ liệu lab, đã hoàn nguyên (1 lần chạy): "
          f"{MUTATION}. Không sửa mã sản phẩm. Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"phép thử của tệp: SQLite {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s) |")
trust("| Lịch |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 12/12/2026 lúc {APP['checked']}). Ứng dụng báo `enabled` {APP['enabled']}, trạng thái `{APP['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 19:40 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, "Sau review quản trị lần thứ 6; review gần nhất ở đầu lượt 19:40 ngày 12/12/2026")
c.items(55, 13)
# The floor row holds one head sentence, one comparison with the floor before it and the closing sentence; all three belong to the latest run.
KEEP = "Lý do ghi ở trường 11 của phiếu AD-05."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
assert floor_row[old.start():second].count("So với sàn trước đó") == 1, floor_row[old.start():second]
span = floor_row[old.start():second]
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày 12/12/2026 trên cây `{CODE}` (thêm {N['added_functions']} phép thử của {TEST}, không đổi tệp dưới `app/`): {N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
       f"{N['subtests']} subtest đạt ({d(N['seconds'])} s). So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_skipped']} phép thử bỏ qua của tệp; phép thử mới chỉ có ở PostgreSQL (chính sách theo dòng không có ở SQLite), "
       f"bỏ qua khi `AMC_TEST_PG` không đặt như phép thử còn lại của tệp, và đo riêng trên lab ({S['lab']['passed']} đạt); không thêm phép thử nào chạy trên SQLite. Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt 20:06 ngày 12/12/2026, cây `4821b76`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày 12/12/2026, cây `{CODE}`;")
c.swap("| AD-05 |", "phần còn lại của dòng 3 đều cần đường ống cần run thật | IN_PROGRESS",
       f"phần còn lại của dòng 3 đều cần đường ống cần run thật; lượt {AT} ngày 12/12/2026: {WHAT}, đạt trên PostgreSQL lab, nhánh SQLite không áp dụng; {LIMIT}; còn {N['unswept']} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({N['studio']} thao tác sản xuất studio và 1 route mới của kiểm kê ba), "
       f"{N['unchecked']} trường chưa đối chiếu với phép thử ({N['unchecked']} trường `distribution.*` còn mở của route sửa storyboard); phần còn lại của dòng 3 đều cần đường ống cần run thật | IN_PROGRESS")
c.swap("| Chín dòng thiếu của ma trận", "phép thử ở cấp SQL cho chính sách chèn `review_plan_context` đã có, còn nhánh «khối đúng được chấp nhận»;",
       f"phép thử ở cấp SQL cho chính sách chèn `review_plan_context` đã có cho cả hai nhánh (khối sai bị từ chối từ lượt 01:53 ngày 12/12/2026, khối đúng được chấp nhận từ lượt {AT} ngày 12/12/2026);")
c.swap("| Chín dòng thiếu của ma trận", "dòng 8 đóng phần còn thiếu ở lượt 51 (lượt 20:06); trước đó nó mô tả",
       f"dòng 8 đóng phần còn thiếu ở lượt 51 (lượt 20:06), nhánh «khối đúng được chấp nhận» của dòng 9 đóng ở lượt {N['run']} (lượt {AT}); trước đó nó mô tả")
c.swap("| Chính sách chèn `review_plan_context` của PostgreSQL mới có đường dương được kiểm", "Chưa có phép thử âm ở cấp SQL; script thăm dò ngày 13:55 lỗi công cụ.",
       f"Lúc phát hiện chưa có phép thử âm ở cấp SQL (có từ lượt {N['policy_runs'][0]}, đủ hai nhánh từ lượt {N['policy_runs'][1]}); script thăm dò ngày 13:55 lỗi công cụ.")
c.swap("| Chính sách chèn `review_plan_context` của PostgreSQL mới có đường dương được kiểm", "chưa có phép thử âm ở cấp SQL cho khối sai |",
       f"phép thử âm ở cấp SQL cho khối sai có từ lượt 01:53 ngày 12/12/2026 (lượt {N['policy_runs'][0]}), cho nhánh khối đúng và năm trường bị ràng buộc từ lượt {AT} ngày 12/12/2026 (lượt {N['run']}, {LIMIT}) |")
c.swap("| Kế tiếp |", "(nhánh «khối đúng được chấp nhận» trước, rồi các đường còn lại của dòng 1, 2, 4, 7;", "(các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant trước, rồi các đường còn lại của dòng 1, 4, 7;")
c.pipe("| Kế tiếp |", f"Lượt {N['run']} ({AT}): nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context` có phép thử ở cấp SQL trong {TEST} (`{CODE}`); dòng 9 có phép thử ở cấp SQL cho cả hai nhánh")


def brief(field, text):
    """Append to one field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: {WHAT}; {LIMIT}. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: dòng 9 có phép thử ở cấp SQL cho cả hai nhánh, tiêu chí (4) giữ đạt; chưa đạt tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}.")
brief("11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {AT} và kết quả đột biến: {N['added_functions']} phép thử của {TEST} chỉ chạy trên PostgreSQL nên bỏ qua khi `AMC_TEST_PG` không đặt, đo riêng trên lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s; SQLite {S['sqlite']['skipped']} bỏ qua, {d(S['sqlite']['seconds'])} s); {MUTATION}; một lần chạy, đã hoàn nguyên.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ bản sao của `r52_mutate.py`, `r52_matrix.py`, `r52.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-05 giữ IN_PROGRESS; lượt {N['next_run']} làm các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant, rồi đường ống run thật cho nhóm còn lại của dòng 3, không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}); "
     "lab đang chạy, container mô hình không chạy.")
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Lượt kế không mở đầu bằng review "
          f"(lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}). Bắt đầu bằng: dòng «Việc kế», hai phép thử có sẵn của dòng 2 (`tests/test_client_decision_scope.py`) và của dòng 1 (`tests/test_cross_tenant_resource_sweep.py`), rồi đọc handler của các đường duyệt kế hoạch và duyệt bàn giao "
          f"để xếp trường mã theo loại tham chiếu trước khi viết; phần ghi tri thức giữa hai tenant cần một thân yêu cầu hợp lệ. Việc dang: {N['unswept']} thao tác của dòng 3 và {N['unchecked']} trường `distribution.*` chờ đường ống cần run thật (việc đã đo ở lượt {N['run']}: `commission_lab` dựng được run thật có tài liệu đã duyệt mà không gọi mô hình, "
          f"nhưng không có commission và ở workspace nội bộ); cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r52.py` là mẫu mới nhất cho lượt có phép thử (dùng thẳng lớp `Closing` của `run_close.py`, số lấy từ log; `$W/tmp/test_run_close.py` với tệp JSON vẫn dùng được); ma trận ghi bằng script riêng giữ CRLF (`$W/tmp/r52_matrix.py`); "
          f"chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; tham số đường dẫn viết dạng `<role>`; đột biến của chính sách trong cơ sở dữ liệu dùng `$W/tmp/r52_mutate.py` (đổi chính sách trên lab, chạy phép thử, hoàn nguyên bằng tệp migration, so định nghĩa); "
          f"đột biến bằng tệp: `$W/tmp/code_mutate.py` chỉ chạy SQLite và mỏ neo của nó là dòng `def` của hàm, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG`; còn xanh thì ghi «lớp khác giữ», không bỏ thêm lớp, không viết thăm dò mới; chạy trước bộ mặc định. "
          f"Khi phép thử tự ghi vào bảng có RLS thì khẳng định số dòng bị đổi và lấy tenant của dòng bị ghi cho bối cảnh phiên. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. "
          f"Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")

# --- the archive -------------------------------------------------------------------------------------------------------------
# The migration number named by the mutation sentence is already on the AD-05 test-requirements row (the AD-35 sheet has a row of the same name).
at11 = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith("| 11. Test requirements |"))
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at11]))
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | `AD-05` giữ IN_PROGRESS. {WHAT[0].upper() + WHAT[1:]}, đạt trên PostgreSQL lab, nhánh SQLite không áp dụng; {LIMIT}. Kiểm đột biến trên cơ sở dữ liệu lab, đã hoàn nguyên (1 lần chạy): {MUTATION}. "
          f"Không sửa mã sản phẩm. Không gọi mô hình (container mô hình không chạy). | `{CODE}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"phép thử của tệp: SQLite {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant, không mở đầu bằng review |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày 12/12/2026 | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. {TEST} SQLite {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), "
          f"với `AMC_TEST_PG=1` trên lab: {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); 1 lần chạy đột biến trên cơ sở dữ liệu lab: {S['mutated']['failed']} phép thử đỏ đúng chỗ |")
c.lesson("Khi phép thử tự ghi vào bảng có RLS, khẳng định số dòng bị đổi (`rowcount`) và lấy tenant của dòng bị ghi làm bối cảnh phiên, không lấy trường `tenant` của tài khoản: câu cập nhật không thấy dòng nào không báo lỗi, "
         f"phép thử chỉ đỏ ở khâu sau với lý do lệch khỏi chỗ cần sửa (lượt {N['run']}: một lần chạy chẩn đoán vì phiên của editor dùng tenant của tài khoản, không dòng nào đổi).")
assert "before: 0" in (W / "logs" / "AD-05ag-model-before.txt").read_text(encoding="utf-8")
print(c.write())
