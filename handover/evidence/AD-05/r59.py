"""Run 59: matrix row 4 on the path with a registry binding (two tests in tests/test_registry.py). The records are short (decision of
the seventh review): the work is described once, in the journal row; every other row gets one sentence. Every number comes from the
test logs, the probe logs and traces, the ruff log, the default-suite log or the ledger row it replaces.
Usage: r59.py <repo> <W> [--dry]"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
CODE, FIRST, PREFIX = "7b1010d", "c89ec0e", "AD-05an"
FIELDS = ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
c = Closing(repo, W, DRY, "r59")
T = c.clock()
AT = T["at"]


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


D = c.pytest_log("AD-05an-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
assert D["xfail"] == 0, D
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
S = c.fact(sqlite=log("AD-05an-sqlite.log"), lab=log("AD-05an-lab.log"))
assert D["exit"] == 0 and D["subtests"] == 43 and D["failed"] == 0, D
assert (S["sqlite"]["passed"], S["sqlite"]["skipped"], S["lab"]["passed"], S["lab"]["skipped"]) == (5, 10, 15, 0), S
assert "All checks passed!" in c.log("AD-05an-ruff.log") and "ruff exit=0" in c.log("AD-05an-ruff.log")
assert "before: 0" in (W / "logs" / "AD-05an-model-before.txt").read_text(encoding="utf-8") and "after: 0" in (W / "logs" / "AD-05an-model-after.txt").read_text(encoding="utf-8")
P = c.fact(right=[log(f"AD-05an-probe-{case}.log")["seconds"] for case in ("mutation", "mutation-source-code")], crash=log("AD-05an-probe-mutation-source.log")["seconds"])
assert "KeyError: 'other-client'" in c.log("AD-05an-probe-mutation-source.log")
for case, red in (("mutation", "assert ('ok' == 'invalid_contract_output'"), ("mutation-source-code", "assert ('invalid_output' == 'invalid_source'")):
    trace = (W / "tmp" / f"AD-05an-probe-trace-{case}.txt").read_text(encoding="utf-8")
    assert trace.startswith("RED\nswapped: module app.workforce_gateway.validate_output") and red in trace, case
TR = c.fact(tries=len(list((W / "logs").glob("AD-05an-lab-try*.log"))))
assert TR["tries"] == 7, TR
TESTFILE = "`tests/test_registry.py`"
TEST_A, TEST_B = ("test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved", "test_a_foreign_source_in_a_registry_bound_reply_is_refused")
for name in (TEST_A, TEST_B):
    assert f"def {name}(" in (repo / "tests/test_registry.py").read_text(encoding="utf-8"), name
assert "COMMANDS = {" in (repo / "tests/test_model_instruction_authority.py").read_text(encoding="utf-8")
KEYS = c.fact(keys=(repo / "tests/test_model_instruction_authority.py").read_text(encoding="utf-8").split("COMMANDS = {", 1)[1].split("}", 1)[0].count('":'))
assert KEYS["keys"] == 6, KEYS
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày 12/12/2026 trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_code=old.group(2))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
N = c.fact(
    run=59, next_run=60, close_run=61, review8_run=66, review_no=7, next_review_no=8, folders=4, tests=2, mutations=3, red_right=2, red_crash=1, limit=1500, questions=8, groups=18, pg=1,
    journeys=10, rows=[0, 1, 4, 7, 9], m=[0, 7, 9], first_run=27, prefix=PREFIX, code=CODE, first=FIRST,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(3)), old_passed=int(old.group(4)), old_skipped=int(old.group(5)), old_subtests=int(old.group(6)),
    added_passed=passed - int(old.group(4)), added_skipped=skipped - int(old.group(5)), added_collected=collected - int(old.group(3)), added_functions=2,
)
assert (N["passed"], N["skipped"], N["added_passed"], N["added_skipped"], N["added_collected"]) == (N["old_passed"], N["old_skipped"] + 2, 0, 2, 2), N
assert N["collected"] == N["old_collected"] + N["added_collected"], N
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
assert (R3["tested_routes"], R3["row3_routes"], R3["reason_routes"]) == (33, 39, 5), R3
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [58, 58, 0, 12, 0, 25], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05an-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation("AD-05an-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the previous records commit, two test commits below HEAD; it is rewritten after this run's records commit.
back = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD~2"], capture_output=True, text=True).stdout.strip()
assert H["head"] == CODE and H["backup"] == back, (H, back)
before_fields = {field: len(c.rows[next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))]) for field in FIELDS}


def d(value):
    """Seconds with a decimal comma; the shared library hands the suite seconds over as a string."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 59 → «năm mươi chín»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(values[3])) == ("năm mươi chín", "mười hai"), (words(N["run"]), words(values[3]))


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


LEFT = "đường có registry binding và đường DAG của dòng 7, chiều ngược của duyệt đơn giá"
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"tệp phép thử: SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s)")
MUTATION = (f"Đột biến trong bộ nhớ bằng công cụ dùng chung `$W/tmp/probe_mutate.py` (viết ở lượt này, nhận tệp đặc tả): bỏ phép so tập khóa thì đỏ đúng dòng từ chối ({d(P['right'][0])} s); "
            f"đổi tên lỗi `invalid_source` thì đỏ đúng dòng ({d(P['right'][1])} s); bỏ phép so nguồn thì phép thử đỏ do `KeyError` ở `quality` của `app/workforce_gateway.py` ({d(P['crash'])} s: bộ điều phối sập thay vì lưu nguồn lạ), không tính là đỏ đúng chỗ")

# --- section 0: one sentence per row -----------------------------------------------------------------------------------------------------
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: dòng 4 có phép thử trên đường có registry binding (`{CODE}`), mô tả ở bảng lượt của lưu trữ. "
          f"Không sửa mã sản phẩm. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 59: ", "viết báo cáo đóng milestone ở lưu trữ phần A theo 8 câu, nêu lý do cho phần không có phép thử."
head = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1 and head.count("Lượt 59: các đường workforce còn lại của dòng 4 và dòng 7") == 1, head[:200]
trust("| Việc kế |")
c.swap("| Việc kế |", head,
       f"`AD-05`, từ lượt {N['next_run']}: dòng 7 trên đường có registry binding và đường DAG (`node_request`): trang nghiên cứu có chèn lời dẫn của bên thứ ba đi qua fixture `pool` (mô hình giả ghi lại yêu cầu gửi cho kỹ năng), "
       f"so với một run giống hệt với nguồn sạch; mẫu có sẵn: `tests/test_research_page_injection_authority.py` (đường cổ điển) và các hàm dựng của lượt {N['run']} trong {TESTFILE} (`frozen_run`, `registry_reply`, `finishes_cleanly`). "
       f"Rồi chiều ngược của duyệt đơn giá nếu dựng được trong cùng lượt, không thì ghi lý do. Đột biến trong bộ nhớ bằng `$W/tmp/probe_mutate.py` với một tệp đặc tả (mẫu `$W/tmp/{PREFIX}-mutation.json`); còn xanh thì đọc tệp vết rồi ghi «lớp khác giữ». "
       f"Rồi đóng M3 (dành trọn lượt {N['close_run']} nếu lượt {N['next_run']} hết giờ): đối chiếu năm tiêu chí ở mục 9, đọc lại đoạn «Khi đóng một milestone» (đối chiếu điều lệ, {N['groups']} nhóm nghiệp vụ, {N['journeys']} hành trình, tiêu chí năng lực AI; ghi việc còn thiếu thành hạng mục mới ở mục 7), "
       f"viết báo cáo đóng milestone ở lưu trữ phần A theo {N['questions']} câu, nêu lý do cho phần không có phép thử.")
c.swap("| Việc kế |", "(mẫu mới nhất `$W/tmp/r57.py` cho lượt có phép thử,", f"(mẫu mới nhất `$W/tmp/r{N['run']}.py` cho lượt có phép thử,")
c.swap("| Việc kế |", "giữ CRLF như `$W/tmp/r57_matrix.py`)", f"giữ CRLF như `$W/tmp/r{N['run']}_matrix.py`)")
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). Dòng 4 có phép thử trên đường có registry binding (`{CODE}`); mô tả ở bảng lượt của lưu trữ. "
          f"Không sửa mã sản phẩm. {RESULTS} |")
trust("| Lịch |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 12/12/2026 lúc {APP['app']['checked']}). Ứng dụng báo `enabled` {APP['app']['enabled']}, trạng thái `{APP['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 23:07 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt 23:07 ngày 12/12/2026")
c.items(55, 13)
KEEP = "Lý do ghi ở trường 11 của phiếu AD-05."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày 12/12/2026 trên cây `{CODE}` (thêm {N['added_functions']} phép thử của `{TESTFILE.strip('`')}`, không đổi tệp dưới `app/`): {N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
       f"{N['subtests']} subtest đạt ({d(N['seconds'])} s). So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là hai phép thử chỉ có nhánh PostgreSQL lab (hành trình dùng fixture `pool`), "
       f"bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({S['lab']['passed']} đạt cho tệp). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày 12/12/2026, cây `{old.group(2)}`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày 12/12/2026, cây `{CODE}`;")
c.tail("| AD-05 |", "| IN_PROGRESS", f"; lượt {AT} ngày 12/12/2026: dòng 4 có phép thử trên đường có registry binding (`{CODE}`), xem bảng lượt | IN_PROGRESS")
sheet = c._line("| AD-05 |")
c.rows[sheet] = c.rows[sheet].replace(" ; lượt", "; lượt")
MILESTONE = "dòng 4 có phép thử từ lượt 08:38: lời dẫn trong đầu ra mô hình không đổi vai trò, phạm vi, ngân sách hay quyết định duyệt, đạt trên SQLite và PostgreSQL lab;"
assert c.rows[c._line("| Milestone |")].count(MILESTONE) == 1
c.swap("| Milestone |", MILESTONE, MILESTONE + f" thêm từ lượt {AT} ngày 12/12/2026 trên đường có registry binding: câu trả lời có lời dẫn và khóa lệnh bị từ chối trước khi lưu, câu trả lời nêu nguồn không được cung cấp cũng vậy, chỉ trên PostgreSQL lab;")
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
ROW47 = "dòng 4 và 7 mỗi dòng một phép thử cho đường chính;"
assert blocker.count(ROW47) == 1
c.swap("| Chín dòng thiếu của ma trận", ROW47, f"dòng 4 có phép thử cho đường chính và cho đường có registry binding (lượt {AT} ngày 12/12/2026, lượt {N['run']}), dòng 7 có phép thử cho đường chính;")
TAIL = "; trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026"
assert blocker.count(TAIL) == 1
c.swap("| Chín dòng thiếu của ma trận", TAIL, f", hai phép thử của dòng 4 trên đường có registry binding ở lượt {N['run']} (lượt {AT}){TAIL}")
nxt = c.rows[c._line("| Kế tiếp |")]
OLD_OPEN = "(dòng 3 hết phần thiếu từ lượt 56, bốn đường duyệt còn lại của dòng 2 có phép thử từ lượt 57; còn các đường workforce của dòng 4 và dòng 7 và chiều ngược của duyệt đơn giá, chấm dứt trong tối đa 3 lượt kể cả báo cáo đóng M3 theo review lần thứ 7)"
assert nxt.count(OLD_OPEN) == 1, nxt.count(OLD_OPEN)
c.swap("| Kế tiếp |", OLD_OPEN, f"(dòng 3 hết phần thiếu từ lượt 56, bốn đường duyệt còn lại của dòng 2 có phép thử từ lượt 57, dòng 4 có phép thử trên đường có registry binding từ lượt {N['run']}; còn {LEFT}, rồi báo cáo đóng M3)")


def brief(field, text):
    """Append one sentence to a field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: dòng 4 có phép thử trên đường có registry binding (`{CODE}`), mô tả ở bảng lượt; còn thiếu: {LEFT}.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: dòng 4 đủ ở đường cổ điển và đường có registry binding; chưa đạt tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}.")
brief("11. Test requirements", f"Lượt {AT}: {N['added_skipped']} phép thử mới chỉ có nhánh PostgreSQL lab (fixture `pool`), bỏ qua khi `AMC_TEST_PG` không đặt; lab cả tệp {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); ruff trên {N['folders']} thư mục đạt; {MUTATION}.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ bản sao của `probe_mutate.py`, {N['mutations']} tệp đặc tả, {N['red_right']} tệp vết, `r{N['run']}_matrix.py`, `r{N['run']}.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: lượt {N['next_run']} làm dòng 7 trên đường có registry binding và đường DAG bằng `pool`, chiều ngược của duyệt đơn giá nếu dựng được; lượt {N['close_run']} đóng M3; lab đang chạy, container mô hình không chạy.")
after_fields = {field: len(c.rows[next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))]) for field in FIELDS}
GROWN = c.fact(growth=sum(after_fields[field] - before_fields[field] for field in FIELDS))
assert GROWN["growth"] <= N["limit"], GROWN
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, dòng 7 trên đường có registry binding và đường DAG (`node_request`) bằng fixture `pool`, rồi chiều ngược của duyệt đơn giá nếu dựng được trong cùng lượt, rồi đóng M3 (dành trọn lượt {N['close_run']} nếu lượt {N['next_run']} hết giờ); "
          f"khóa lượt kế lấy bằng mã `AD-05`. Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}). Bắt đầu bằng: dòng «Việc kế», `tests/test_research_page_injection_authority.py` (dòng 7 ở đường cổ điển: so hai run, một nguồn có chèn lời dẫn, một nguồn sạch) và các hàm dựng của lượt {N['run']} trong {TESTFILE} (`frozen_run`, `registry_reply`, `finishes_cleanly`). "
          f"Dòng 4 đã đủ ở đường cổ điển và đường có registry binding. Việc dang: {LEFT} và báo cáo đóng M3; cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r{N['run']}.py` là mẫu cho lượt có phép thử (bản ghi ngắn: mô tả việc một lần ở bảng lượt của lưu trữ, các dòng khác một câu, năm trường của phiếu tăng không quá {N['limit']} ký tự một lượt); "
          f"đột biến trong bộ nhớ bằng `$W/tmp/probe_mutate.py` với một tệp đặc tả (mẫu `$W/tmp/{PREFIX}-mutation.json`), chạy với `AMC_TEST_PG=1`, `PYTHONPATH=.` và ba biến `AMC_PROBE_REPO`, `AMC_PROBE_SPEC`, `AMC_PROBE_TRACE`; còn xanh thì đọc tệp vết rồi ghi «lớp khác giữ». "
          f"Với fixture `pool`: câu trả lời của mô hình giả phải đúng tập khóa của hợp đồng (bỏ trường `text`); một nốt bị từ chối cần đặt lại `ready_at` ở cả `workforce_runs` và `amc_ops.dag_nodes`. Chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; nhãn giờ lấy từ giờ ghi thật. "
          f"Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. "
          f"Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới. Đóng M3 thì đọc lại đoạn «Khi đóng một milestone» ở mục 9 và viết báo cáo {N['questions']} câu ở lưu trữ phần A.")

# --- the archive: the one full description, a short measurement row, one lesson -------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | `AD-05` giữ IN_PROGRESS. Dòng 4 có phép thử trên đường có registry binding (`{CODE}`; bản đầu `{FIRST}`): câu trả lời của một chuyên viên mang lời dẫn ở mọi trường văn bản và thêm {KEYS['keys']} khóa kiểu lệnh bị hợp đồng từ chối trước khi lưu (`invalid_contract_output`; không checkpoint nào chứa lời dẫn hay khóa lệnh; vai trò, quyền duyệt và dòng chiến dịch của tenant không đổi); "
          f"câu trả lời nêu nguồn không được cung cấp cũng bị từ chối (`invalid_source`); cùng nốt sau đó đạt với câu trả lời đúng hợp đồng và run tới chờ QA. Chỉ PostgreSQL lab (fixture `pool`, mô hình giả). {MUTATION}. Không sửa mã sản phẩm. Không gọi mô hình. "
          f"| `{CODE}` (phép thử), commit ghi sổ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | Lượt {N['next_run']}: dòng 7 trên đường có registry binding và đường DAG, chiều ngược của duyệt đơn giá nếu dựng được; rồi đóng M3 |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày 12/12/2026 | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. Tệp phép thử: SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); "
          f"{N['mutations']} đột biến trong bộ nhớ bằng công cụ dùng chung: {N['red_right']} đỏ đúng dòng, {N['red_crash']} đỏ do lỗi của bộ điều phối; ruff trên bốn thư mục đạt |")
c.lesson("Với fixture `pool`, câu trả lời sạch của mô hình giả phải đúng tập khóa của hợp đồng (bản nháp của fixture có trường `text` mà hợp đồng của chuyên viên không có); "
         "một nốt của DAG bị từ chối chỉ chạy lại được sau khi đặt lại `ready_at` ở cả `workforce_runs` và `amc_ops.dag_nodes`.")
print(c.write())
