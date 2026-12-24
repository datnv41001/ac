"""Run 51: the rest of matrix row 8 closed by three tests in tests/test_error_response_hygiene.py. Every number comes from the test logs, the
default-suite log, the inventory file or the ledger row it replaces.
Usage: r51.py <repo> <W> [--dry]"""
import json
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
CODE, PREFIX = "4821b76", "AD-05af"
c = Closing(repo, W, DRY, "r51")
T = c.clock()
AT, TODAY = T["at"], "12/12/2026"


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


D = c.pytest_log("AD-05af-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
assert D["xfail"] == 0, D
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
S = c.fact(sqlite=log("AD-05af-sqlite.log"), lab=log("AD-05af-postgres.log"), mutation=log("AD-05af-mutation-validation-tuple.log"))
assert D["exit"] == 0 and D["skipped"] == 392 and D["passed"] == 689 and D["subtests"] == 43, D
assert (S["sqlite"]["passed"], S["sqlite"]["skipped"], S["lab"]["passed"]) == (16, 15, 31), S
assert (S["mutation"]["failed"], S["mutation"]["passed"], S["mutation"]["skipped"]) == (4, 12, 15), S
I = c.fact(**json.loads((W / "tmp" / "row8-rest-inventory.json").read_text(encoding="utf-8")))
assert (I["read_at_commit"], I["routes_with_body"], I["routes_with_a_secret_field"], I["secret_routes_tested"]) == (CODE, 69, 6, 6), I
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt 19:05 ngày 12/12/2026 trên cây `c6b89d3` \(thêm 1 phép thử của `tests/test_vocabulary_identifier_scope.py`, không đổi tệp dưới `app/`\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)\.", floor_row)
assert old, floor_row[:400]
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
N = c.fact(
    run=51, next_run=52, review7_run=58, next_review_no=7, review_no=6, over=0, http=[200, 400, 401, 403, 404, 422],
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(1)), old_passed=int(old.group(2)), old_skipped=int(old.group(3)), old_subtests=int(old.group(4)),
    added_passed=passed - int(old.group(2)), added_skipped=skipped - int(old.group(3)), added_collected=collected - int(old.group(1)),
    added_functions=3, api_variants=5, prefix=PREFIX, code=CODE, tools=[51],
)
assert (N["collected"], N["passed"], N["skipped"], N["added_passed"], N["added_skipped"], N["added_collected"]) == (1081, 689, 392, 6, 5, 11), N
assert N["old_collected"] == 1070 and N["old_passed"] == 683 and N["old_skipped"] == 387, N
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
N.update(c.fact(unswept=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 1, unchecked=int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1)),
                studio=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 2, routers_in_main=I["routers_included_in_main"],
                without_session=len(I["body_routes_without_session"]), outside=len(I["routers_included_outside_main"]), mounts=len(I["mounts"])))
assert (N["unswept"], N["studio"], N["unchecked"], N["without_session"]) == (6, 5, 3, 2), N
rows_at_head = c.rows
COUNTERS = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
            "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
values = [int([r for r in rows_at_head if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in COUNTERS]
assert values == [50, 50, 0, 12, 0, 17], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05af-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation("AD-05af-automation-check.log")["app"]
c.tally_folded()
H = c.head()
# The backup still holds the previous records commit, the parent of the test commit; it is rewritten after this run's records commit.
parent = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD^"], capture_output=True, text=True).stdout.strip()
assert H["head"] == CODE and H["backup"] == parent, (H, parent)
c.fact(rows=[1, 2, 3, 4, 6, 7, 8, 9], review8=8, g=[7, 8, 9], m=[1, 2, 3], test_number=[21, 25, 26])
def d(value):
    """Seconds with a decimal comma; the shared library hands over the suite seconds as a string."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")
UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def words(value):
    """A count in words, lower case (12 → «mười hai», 51 → «năm mươi mốt»)."""
    if value < 10:
        return UNITS[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + UNITS[value % 10])
    unit = "mốt" if value % 10 == 1 else UNITS[value % 10]
    return UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(values[3])) == ("năm mươi mốt", "mười hai"), (words(N["run"]), words(values[3]))


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


TEST = "`tests/test_error_response_hygiene.py`"
WHAT = (f"phần dở của dòng 8 đóng với {N['added_functions']} phép thử trong {TEST} (`{CODE}`): (c) bốn route có đăng nhập mà thân mang mật khẩu hoặc mã thông báo "
        f"(xác minh email, xem liên kết lời mời, nhận lời mời, xác thực lại) trả {N['http'][5]} chung chung, không lặp lại bí mật hay giá trị gửi, đối chứng là thân đúng dạng tới được route; "
        f"(a) router duy nhất xếp ngoài `app/main.py` và điểm gắn `/static` trả lời qua bộ xử lý của ứng dụng, không có vết lỗi")
MUTATION = (f"bỏ bốn route có đăng nhập khỏi danh sách của bộ xử lý `RequestValidationError` thì {S['mutation']['failed']} phép thử đỏ đúng chỗ "
            f"({d(S['mutation']['seconds'])} s: câu trả lời về dạng mặc định của FastAPI, nêu tên trường và giá trị gửi vào), các phép thử khác của tệp còn xanh")
LEFT = f"{N['unswept']} thao tác của dòng 3 ({N['studio']} thao tác sản xuất studio và 1 route mới của kiểm kê ba), {N['unchecked']} trường `distribution.*`, nhánh «khối đúng được chấp nhận», các đường còn lại của dòng 1, 2, 4, 7"

# --- section 0 --------------------------------------------------------------------------------------------------------------
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: {WHAT}. Kiểm kê bằng script: {I['routes_with_body']} route nhận thân, "
          f"{I['routes_with_a_secret_field']} route có trường bí mật, cả {I['secret_routes_tested']} có phép thử. Không sửa mã sản phẩm. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}. "
          "Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 51 theo thứ tự mới của review lần thứ 6: ", "viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao."
head = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1
trust("| Việc kế |")
START, END = "Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON", "chạy `--dry` và đọc bản xem trước rồi mới ghi."
tools_old = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(tools_old) == 1 and "mẫu `$W/tmp/r49.json`" in tools_old
c.swap("| Việc kế |", tools_old,
       "Khâu chốt: một script mỗi lượt dùng thẳng lớp `Closing` của `$W/tmp/run_close.py` (mẫu mới nhất `$W/tmp/r51.py`: số lấy từ log, bộ đếm đọc từ sổ rồi cộng một, nhãn giờ là giờ ghi thật, ma trận ghi bằng script riêng giữ CRLF như "
       "`$W/tmp/r51_matrix.py`); `$W/tmp/test_run_close.py` với tệp JSON vẫn dùng được cho nhóm trường của dòng 3 (mẫu `$W/tmp/r49.json`); đếm ô của từng dòng bảng bằng `$W/tmp/r38_check_preview.py`; chạy `--dry` và đọc bản xem trước rồi mới ghi.")
c.swap("| Việc kế |", head,
       f"`AD-05`, từ lượt {N['next_run']}: (1) nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context` (ở cấp SQL, chỉ PostgreSQL; phép thử có sẵn ở `tests/test_review_plan_context_policy.py`); "
       f"(2) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant; (3) dựng một lần đường ống cần run thật cho nhóm còn lại của dòng 3 ({N['studio']} thao tác sản xuất studio dưới "
       f"`…/deliverables/<did>/studio/production/` và {N['unchecked']} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition`) và các đường workforce còn lại của dòng 4 và dòng 7: đọc trước phép thử có sẵn của các route này; "
       f"nếu cần mô hình thì ghi ngân sách ở trường 9 trước khi gọi. Dòng 8 hết phần thiếu từ lượt {N['run']}. Sau (1) đến (3): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao.")
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). {WHAT[0].upper() + WHAT[1:]}. Kiểm kê bằng script: "
          f"{I['routes_with_body']} route nhận thân, {I['routes_with_a_secret_field']} route có trường bí mật, cả {I['secret_routes_tested']} có phép thử. Kiểm đột biến trên SQLite, đã hoàn nguyên (1 lần chạy): "
          f"{MUTATION}. Không sửa mã sản phẩm. Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt "
          f"({d(N['seconds'])} s); phép thử của tệp: SQLite {S['sqlite']['passed']} đạt ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s) |")
trust("| Lịch |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 12/12/2026 lúc {APP['checked']}). Ứng dụng báo `enabled` {APP['enabled']}, trạng thái `{APP['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 19:40 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, "Sau review quản trị lần thứ 6; review gần nhất ở đầu lượt 19:40 ngày 12/12/2026")
c.items(55, 13)
# The floor row holds one head sentence, one comparison with the floor before it and the closing sentence; all three belong to the latest run.
KEEP = "Lý do ghi ở trường 11 của phiếu AD-05."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
assert floor_row[old.start():second].count("So với sàn trước đó") == 1 and floor_row[old.start():second].startswith("chạy lại ở lượt 19:05"), floor_row[old.start():second]
span = floor_row[old.start():second]
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày 12/12/2026 trên cây `{CODE}` (thêm {N['added_passed']} phép thử của {TEST}, không đổi tệp dưới `app/`): {N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
       f"{N['subtests']} subtest đạt ({d(N['seconds'])} s). So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua của tệp; phép thử bỏ qua là nhánh PostgreSQL của năm phép thử dùng fixture `api`, "
       f"bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({S['lab']['passed']} đạt); phép thử của điểm gắn `/static` chạy một lần, không phụ thuộc cơ sở dữ liệu. Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt 19:05 ngày 12/12/2026, cây `c6b89d3`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày 12/12/2026, cây `{CODE}`;")
c.swap("| AD-05 |", "các đường workforce của dòng 4, dòng 7 | IN_PROGRESS",
       f"các đường workforce của dòng 4, dòng 7; lượt {AT} ngày 12/12/2026: {WHAT}, đạt trên SQLite và PostgreSQL lab; còn {N['unswept']} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({N['studio']} thao tác sản xuất studio và 1 route mới của kiểm kê ba), "
       f"{N['unchecked']} trường chưa đối chiếu với phép thử ({N['unchecked']} trường `distribution.*` còn mở của route sửa storyboard); phần còn lại của dòng 3 đều cần đường ống cần run thật | IN_PROGRESS")
c.swap("| Chín dòng thiếu của ma trận", "dòng 8 có phép thử cho ba trường hợp đầu;",
       f"dòng 8 hết phần thiếu (ba trường hợp đầu từ lượt 00:46 ngày 12/12/2026, bốn route nhận bí mật có đăng nhập, router xếp ngoài `app/main.py` và điểm gắn `/static` từ lượt {AT} ngày 12/12/2026, lượt {N['run']});")
c.swap("| Chín dòng thiếu của ma trận", "số của dòng 3 cập nhật ở lượt 49 (lượt 19:05);", f"số của dòng 3 cập nhật ở lượt 49 (lượt 19:05), dòng 8 đóng phần còn thiếu ở lượt {N['run']} (lượt {AT});")
c.swap("| Kế tiếp |", "(phần dở của dòng 8 làm trước, rồi nhánh «khối đúng được chấp nhận»", "(nhánh «khối đúng được chấp nhận» trước")
c.pipe("| Kế tiếp |", f"Lượt {N['run']} ({AT}): phần dở của dòng 8 có phép thử trong {TEST} (`{CODE}`); dòng 8 hết phần thiếu")


def brief(field, text):
    """Append to one field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: {WHAT}. Kiểm kê bằng script (`$W/evidence/AD-05/row8-rest-inventory.json`): {I['routes_with_body']} route nhận thân, {I['routes_with_a_secret_field']} route có trường bí mật, "
     f"{N['without_session']} route nhận thân không cần phiên, {N['outside']} router xếp ngoài `app/main.py`, {N['mounts']} điểm gắn. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: dòng 8 hết phần thiếu; chưa đạt tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}.")
brief("11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {AT} và kết quả đột biến: {N['api_variants']} biến thể nhánh PostgreSQL của {TEST} bỏ qua khi `AMC_TEST_PG` không đặt, đo riêng trên lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s; "
     f"SQLite {S['sqlite']['passed']} đạt, {d(S['sqlite']['seconds'])} s); {MUTATION} (1 lần chạy, đã hoàn nguyên).")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ `row8-rest-inventory.json`, `r51-mutation-validation-tuple.json` và bản sao của `r51_row8_inventory.py`, `r51_matrix.py`, `r51.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-05 giữ IN_PROGRESS; lượt {N['next_run']} làm nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context` (cấp SQL, chỉ PostgreSQL), không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}); "
     f"lab đang chạy, container mô hình không chạy.")
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context` theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Lượt kế không mở đầu bằng review "
          f"(lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}). Bắt đầu bằng: dòng «Việc kế\", `tests/test_review_plan_context_policy.py` (phép thử âm ở cấp SQL có từ lượt 01:53: hai đối chứng được chấp nhận, năm khối sai bị từ chối), migration 027, "
          f"trường «(4)» của tiêu chí M3 ở mục 9. Bước đầu: đọc chính sách và phép thử có sẵn, xếp nhánh còn thiếu («khối đúng được chấp nhận») thành một phép thử dương ở cấp SQL với đối chứng âm đã có; nếu nhánh này đã được phép thử hiện có che thì ghi lý do vào ma trận. "
          f"Việc dang: {N['unswept']} thao tác của dòng 3 và {N['unchecked']} trường `distribution.*` chờ đường ống cần run thật (chưa biết có cần ngân sách mô hình không); cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r51.py` là mẫu mới nhất cho lượt có phép thử "
          f"(dùng thẳng lớp `Closing` của `run_close.py`, số lấy từ log; `$W/tmp/test_run_close.py` với tệp JSON vẫn dùng được); ma trận ghi bằng script riêng giữ CRLF (`$W/tmp/r51_matrix.py`); chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; "
          f"tham số đường dẫn viết dạng `<role>`; đột biến: `$W/tmp/code_mutate.py` chỉ chạy SQLite và mỏ neo của nó là dòng `def` của hàm, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG`; còn xanh thì ghi «lớp khác giữ», không bỏ thêm lớp, không viết thăm dò mới; chạy trước bộ mặc định. "
          f"Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. "
          f"Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")

# --- the archive -------------------------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | `AD-05` giữ IN_PROGRESS. {WHAT[0].upper() + WHAT[1:]}, đạt trên SQLite và PostgreSQL lab. Kiểm kê bằng script: {I['routes_with_body']} route nhận thân, "
          f"{I['routes_with_a_secret_field']} route có trường bí mật, cả {I['secret_routes_tested']} có phép thử. Kiểm đột biến trên SQLite, đã hoàn nguyên (1 lần chạy): {MUTATION}. Không sửa mã sản phẩm. "
          f"Không gọi mô hình (container mô hình không chạy). | `{CODE}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"phép thử của tệp: SQLite {S['sqlite']['passed']} đạt ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`, không mở đầu bằng review |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày 12/12/2026 | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. {TEST} SQLite {S['sqlite']['passed']} đạt ({d(S['sqlite']['seconds'])} s), "
          f"với `AMC_TEST_PG=1` trên lab: {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); 1 lần chạy đột biến trên SQLite: {S['mutation']['failed']} phép thử đỏ đúng chỗ |")
c.lesson("Mỏ neo `after` của `$W/tmp/code_mutate.py` phải là dòng `def` (hoặc `class`) của khối bị đột biến, không phải dòng trang trí ngay trên nó: khối tính từ mỏ neo tới định nghĩa kế tiếp, nên mỏ neo là dòng trang trí thì khối chỉ còn một dòng "
         f"và đặc tả gãy ở assert trước khi pytest chạy (lượt {N['run']}, một lần gọi hỏng).")
assert "before: 0" in (W / "logs" / "AD-05af-model-before.txt").read_text(encoding="utf-8")
print(c.write())
