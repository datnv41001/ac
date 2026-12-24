"""Run 60: matrix row 7 on the registry-bound path (tests/test_registry.py) and the reverse direction of the quote clarification
approval (tests/test_c3_clarification.py); the default suite's first run was red at a timing-sensitive test of the lab tool, which was
reproduced, fixed at its root and followed by a second full run. The records are short (decision of the seventh review): the work is
described once, in the journal row; every other row gets one sentence. Every number comes from the test logs, the probe logs and traces,
the ruff logs, the two default-suite logs or the ledger row it replaces; the day is read from the clock at write time.
Usage: r60.py <repo> <W> [--dry]"""
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
CODE, FIRST, SECOND, FIX, PREFIX = "41a79b9", "11f7bd4", "10794b3", "a6c6d2d", "AD-05ao"
FIELDS = ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
c = Closing(repo, W, DRY, "r60")
T = c.clock()
AT = T["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"), day_parts=[int(part) for part in datetime.now().strftime("%d/%m/%Y").split("/")])


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
assert D["xfail"] == 0, D
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
S = c.fact(reg_sqlite=log(f"{PREFIX}-sqlite.log"), reg_lab=log(f"{PREFIX}-lab.log"), rev_sqlite=log(f"{PREFIX}-clarification-sqlite.log"), rev_lab=log(f"{PREFIX}-clarification-lab.log"))
assert D["exit"] == 0 and D["failed"] == 0 and D["subtests"] == 43, D
assert (S["reg_sqlite"]["passed"], S["reg_sqlite"]["skipped"], S["reg_lab"]["passed"], S["reg_lab"]["skipped"], S["rev_sqlite"]["passed"], S["rev_sqlite"]["skipped"], S["rev_lab"]["passed"], S["rev_lab"]["skipped"]) == (5, 11, 16, 0, 1, 1, 2, 0), S
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log") and "All checks passed!" in c.log(f"{PREFIX}-ruff-2.log")
assert "before: 0" in (W / "logs" / f"{PREFIX}-model-before.txt").read_text(encoding="utf-8") and "after: 0" in (W / "logs" / f"{PREFIX}-model-after.txt").read_text(encoding="utf-8")
# The first default run of this run, before the lab tool fix, and the fix: red before it, green after it.
D1 = c.pytest_log(f"{PREFIX}-default-first.log", tree=SECOND)["pytest"]
D1["failed"] = int(re.search(r"(\d+) failed", D1["line"]).group(1))
c.fact(first_failed=D1["failed"])
FIRST_LOG = c.log(f"{PREFIX}-default-first.log")
FAILED_TEST = "tests/test_auto_lab.py::test_run_status_prints_the_lock_line_even_when_the_listing_cannot_be_read"
assert D1["exit"] == 1 and "1 failed" in D1["line"] and FAILED_TEST in FIRST_LOG and "age=-1 minutes" in FIRST_LOG, D1
A = c.fact(age_red=log(f"{PREFIX}-age-red.log"), age_green=log(f"{PREFIX}-age-green.log"))
assert A["age_red"]["failed"] == 1 and "age=-1 minutes" in c.log(f"{PREFIX}-age-red.log") and (A["age_green"]["passed"], A["age_green"]["failed"]) == (4, 0), A
TOOL = (repo / "scripts" / "auto_lab.py").read_text(encoding="utf-8")
assert TOOL.count("lock_age(lock)") == 3 and "return max(0, int((time.time() - lock.stat().st_mtime) // 60))" in TOOL
assert "def test_a_fresh_lock_never_reads_as_written_in_the_future(" in (repo / "tests" / "test_auto_lab.py").read_text(encoding="utf-8")
P = c.fact(tools=log(f"{PREFIX}-probe-tools.log")["seconds"], system=log(f"{PREFIX}-probe-system.log")["seconds"], gate_lab=log(f"{PREFIX}-probe-role-gate-lab.log")["seconds"],
           gate_sqlite=log(f"{PREFIX}-probe-role-gate-sqlite.log")["seconds"], regression=log(f"{PREFIX}-probe-regression.log")["seconds"])
for case, red in (("tools", "('.tools[0].type', 'str')"), ("system", "('.knowledge.sources.S1.excerpt'"), ("regression", "assert ('ok' == 'invalid_contract_output'")):
    trace = (W / "tmp" / f"{PREFIX}-probe-trace-{case}.txt").read_text(encoding="utf-8")
    assert trace.startswith("RED\nswapped: ") and red in trace, case
assert re.search(r"^E\s+''$", c.log(f"{PREFIX}-probe-system.log"), re.M), "no leaf outside the knowledge among the differing paths"
for variant, frame in (("postgres", "404: missing:34 <- __init__:14 <- writer:208"), ("sqlite", "404: require_tenant:98 <- __init__:64 <- store:184 <- approve_unit:284")):
    trace = (W / "tmp" / f"{PREFIX}-probe-trace-role-gate-{variant}.txt").read_text(encoding="utf-8")
    assert trace.startswith("stayed green\nswapped: type Workspace.__init__") and frame in trace, variant
assert "2 failed" in c.log(f"{PREFIX}-probe-role-gate-lab.log") and "1 failed, 1 skipped" in c.log(f"{PREFIX}-probe-role-gate-sqlite.log")
assert '"arguments": ["api"]' in (W / "tmp" / f"{PREFIX}-mutation-role-gate.json").read_text(encoding="utf-8")
assert '"arguments"' in (W / "tmp" / "probe_mutate.py").read_text(encoding="utf-8")
TR = c.fact(tries=len(list((W / "logs").glob(f"{PREFIX}-lab-try*.log"))))
assert TR["tries"] == 2, TR
TESTFILE, TESTFILE_B = "`tests/test_registry.py`", "`tests/test_c3_clarification.py`"
TEST_A, TEST_B = ("test_instruction_in_a_research_page_stays_inside_the_source_on_a_registry_bound_run", "test_the_other_clients_reviewer_cannot_approve_the_unit_correction")
for path, name in ((TESTFILE, TEST_A), (TESTFILE_B, TEST_B)):
    assert f"def {name}(" in (repo / path.strip("`")).read_text(encoding="utf-8"), name
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày 12/12/2026 trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_code=old.group(2))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
STATUS = c.fact(status=404)
LESSONS = len([r for r in c.lesson_rows if re.match(r"^\d+\. ", r)])
N = c.fact(
    run=60, prev=59, next_run=61, close_run=61, review8_run=66, review_no=7, next_review_no=8, folders=4, tests=2, lab_regression=1, mutations=3, red_right=2, green_variants=2, limit=1500,
    questions=8, groups=18, journeys=10, modules=49, roles=37, workflows=24, rows=[1, 2, 3, 4, 5, 6, 7, 8, 9], wait_item="AD-52", specs=3, traces=5, lab_only=1, two_branches=1,
    classic_run=28, reverse_run=57, lesson_flake=LESSONS + 2, negative_age=-1,
    prefix=PREFIX, code=CODE, first=FIRST, second=SECOND, fix=FIX, failed_test=FAILED_TEST,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"], first_failed=D1["failed"], first_seconds=D1["seconds"],
    old_collected=int(old.group(3)), old_passed=int(old.group(4)), old_skipped=int(old.group(5)), old_subtests=int(old.group(6)),
    added_passed=passed - int(old.group(4)), added_skipped=skipped - int(old.group(5)), added_collected=collected - int(old.group(3)),
)
# Two new negative tests give one passed variant and two skipped ones on SQLite; the lab tool regression test gives one passed variant.
assert (N["passed"], N["skipped"], N["added_passed"], N["added_skipped"], N["added_collected"]) == (N["old_passed"] + 2, N["old_skipped"] + 2, 2, 2, 4), N
assert N["collected"] == N["old_collected"] + N["added_collected"] and N["first_failed"] == 1, N
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
assert (R3["tested_routes"], R3["row3_routes"], R3["reason_routes"]) == (33, 39, 5), R3
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [59, 59, 0, 12, 1, 26], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the previous records commit, four commits below HEAD (two tests, the lab tool fix, the matrix); it is rewritten after this run's records commit.
back = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD~4"], capture_output=True, text=True).stdout.strip()
assert H["head"] == CODE and H["backup"] == back, (H, back)
before_fields = {field: len(c.rows[next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))]) for field in FIELDS}


def d(value):
    """Seconds with a decimal comma; the shared library hands the suite seconds over as a string."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 60 → «sáu mươi»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(values[3])) == ("sáu mươi", "mười hai"), (words(N["run"]), words(values[3]))


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


LEFT = "báo cáo đóng M3 theo mục 9"
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"hai hàm phép thử mới: trên SQLite {N['added_passed'] - N['lab_regression']} đạt, {N['added_skipped']} bỏ qua; trên lab tệp dòng 7 {S['reg_lab']['passed']} đạt ({d(S['reg_lab']['seconds'])} s), phép thử chiều ngược {S['rev_lab']['passed']} đạt ({d(S['rev_lab']['seconds'])} s)")
FLAKE = (f"Lần chạy đầu của lượt này trên cây `{SECOND}` đỏ {N['first_failed']} phép thử không thuộc thay đổi của lượt (`{FAILED_TEST}` với `age={N['negative_age']} minutes`: `run-status` tính tuổi khóa theo thời gian sửa của tệp với chia lấy phần nguyên, "
         f"mà tệp vừa ghi có thể mang mốc đi trước đồng hồ của tiến trình vài mili-giây trên Windows); tái lập tất định bằng phép thử hồi quy (đặt mốc sửa đi trước), đỏ trước ({d(A['age_red']['seconds'])} s); "
         f"sửa gốc bằng hàm `lock_age` kẹp ở mức không âm trong `scripts/auto_lab.py` (`{FIX}`), xanh sau ({d(A['age_green']['seconds'])} s, cả tệp {A['age_green']['passed']} đạt); chạy lại toàn bộ bộ cho kết quả trên")
FLAKE_SHORT = f"Lần chạy đầu của lượt này trên cây `{SECOND}` đỏ {N['first_failed']} phép thử của công cụ lab không thuộc thay đổi của lượt (tuổi khóa đọc thành số âm), sửa ở `{FIX}` rồi chạy lại toàn bộ; chi tiết ở bảng lượt của lưu trữ"
MUTATION = (f"thêm `tools` vào yêu cầu của chuyên viên khi đoạn trích nguồn chứa lời dẫn thì phép thử dòng 7 đỏ đúng dòng so từng lá ({d(P['tools'])} s); "
            f"chép đoạn trích có lời dẫn vào thông điệp hệ thống thì đỏ đúng dòng «chỉ đổi ở đoạn trích nguồn» ({d(P['system'])} s); "
            f"nới cổng vai nhân viên của workspace (hai dòng kề nhau trong `Workspace.__init__` của `app/business_workspace.py`) thì phép thử chiều ngược vẫn xanh trên SQLite ({d(P['gate_sqlite'])} s) và PostgreSQL lab ({d(P['gate_lab'])} s): "
            f"{STATUS['status']} tới từ hàm dựng của `Store` (`require_tenant`) ở SQLite và từ câu tra `Client` của đường dẫn ở PostgreSQL, ghi «lớp khác giữ»; "
            f"công cụ mở rộng ở lượt này: khóa `arguments` cho fixture tham số hóa (`api`), kiểm lại bằng mẫu của lượt {N['prev']} vẫn đỏ đúng dòng ({d(P['regression'])} s)")

# --- section 0: one sentence per row -----------------------------------------------------------------------------------------------------
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: dòng 7 có phép thử trên đường có registry binding và chiều ngược của duyệt đơn giá có phép thử (`{SECOND}`), mô tả ở bảng lượt của lưu trữ; "
          f"một phép thử không ổn định của công cụ lab được sửa (`{FIX}`). Không đổi tệp dưới `app/`. Chín dòng thiếu của ma trận đều đã có phép thử hoặc lý do ghi ở ma trận; còn {LEFT}. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 60: ", "nêu lý do cho phần không có phép thử."
first_at = plan.index(START)
head = plan[first_at:plan.index(END, first_at) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1 and head.count("dòng 7 trên đường có registry binding và đường DAG (`node_request`)") == 1, head[:200]
trust("| Việc kế |")
c.swap("| Việc kế |", head,
       f"`AD-05`, từ lượt {N['next_run']}: đóng M3, dành trọn lượt: đối chiếu năm tiêu chí ở mục 9, đọc lại đoạn «Khi đóng một milestone» (đối chiếu điều lệ {N['modules']} module, {N['roles']} vai trò, {N['workflows']} workflow, {N['groups']} nhóm nghiệp vụ, {N['journeys']} hành trình, tiêu chí năng lực AI; ghi việc còn thiếu thành hạng mục mới ở mục 7), "
       f"viết báo cáo đóng milestone ở lưu trữ phần A theo {N['questions']} câu, nêu lý do cho phần không có phép thử (dòng 5 chờ bộ nhận webhook đầu tiên, dòng 6 chờ {N['wait_item']}), chuyển phiếu AD-05 sang lưu trữ phần E và đánh DONE với «Thách thức dành cho người phản biện» và mức L (tối đa L3 trong lab). "
       f"Sau AD-05: hạng mục kế tiếp theo mục 9. Đột biến cho các phép thử về sau trong bộ nhớ bằng `$W/tmp/probe_mutate.py` với một tệp đặc tả (mẫu `$W/tmp/{PREFIX}-mutation-tools.json`; `$W/tmp/{PREFIX}-mutation-role-gate.json` có khóa `arguments` cho fixture `api` tham số hóa); còn xanh thì đọc tệp vết rồi ghi «lớp khác giữ».")
c.swap("| Việc kế |", f"(mẫu mới nhất `$W/tmp/r{N['prev']}.py` cho lượt có phép thử,", f"(mẫu mới nhất `$W/tmp/r{N['run']}.py` cho lượt có phép thử,")
c.swap("| Việc kế |", f"giữ CRLF như `$W/tmp/r{N['prev']}_matrix.py`)", f"giữ CRLF như `$W/tmp/r{N['run']}_matrix.py`)")
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). Dòng 7 có phép thử trên đường có registry binding và chiều ngược của duyệt đơn giá có phép thử (`{SECOND}`); mô tả ở bảng lượt của lưu trữ. "
          f"Không đổi tệp dưới `app/`; sửa một phép thử không ổn định của công cụ lab (`{FIX}`). {RESULTS} |")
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
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (thêm {N['added_collected']} phép thử thu thập: {N['tests']} hàm phép thử âm và một phép thử hồi quy của công cụ lab; không đổi tệp dưới `app/`): {N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
       f"{N['subtests']} subtest đạt ({d(N['seconds'])} s). {FLAKE_SHORT}. So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là một phép thử chỉ có nhánh PostgreSQL lab (fixture `pool`) và nhánh PostgreSQL lab của một phép thử dùng fixture `api`, "
       f"bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({S['reg_lab']['passed']} đạt cho tệp dòng 7, {S['rev_lab']['passed']} đạt cho phép thử chiều ngược). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày 12/12/2026, cây `{old.group(2)}`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`;")
c.tail("| AD-05 |", "| IN_PROGRESS", f"; lượt {AT} ngày {DAY['day']}: dòng 7 trên đường có registry binding và chiều ngược của duyệt đơn giá có phép thử (`{SECOND}`), xem bảng lượt; sửa một phép thử không ổn định của công cụ lab (`{FIX}`) | IN_PROGRESS")
sheet = c._line("| AD-05 |")
c.rows[sheet] = c.rows[sheet].replace(" ; lượt", "; lượt")
MILESTONE = "dòng 7 có phép thử từ lượt 08:54: trang nghiên cứu có chèn lời dẫn chỉ đổi đúng đoạn trích nguồn trong yêu cầu, không thêm trường nào, đạt trên SQLite và PostgreSQL lab;"
assert c.rows[c._line("| Milestone |")].count(MILESTONE) == 1
c.swap("| Milestone |", MILESTONE, MILESTONE + f" thêm từ lượt {AT} ngày {DAY['day']} trên đường có registry binding: ba yêu cầu của run có nguồn chèn lời dẫn giống run sạch trừ đoạn trích nguồn, chỉ trên PostgreSQL lab; chiều ngược của duyệt đơn giá có phép thử từ lượt {AT} ngày {DAY['day']}: người duyệt của khách kia nhận {STATUS['status']}, đạt trên SQLite và PostgreSQL lab;")
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
ROW47 = "dòng 4 có phép thử cho đường chính và cho đường có registry binding (lượt 23:36 ngày 12/12/2026, lượt 59), dòng 7 có phép thử cho đường chính;"
assert blocker.count(ROW47) == 1
c.swap("| Chín dòng thiếu của ma trận", ROW47,
       f"dòng 4 và dòng 7 mỗi dòng có phép thử cho đường chính và cho đường có registry binding (lượt 59 và lượt {N['run']}), chiều ngược của duyệt đơn giá có phép thử (lượt {AT} ngày {DAY['day']}, lượt {N['run']});")
TAIL = "; trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026"
assert blocker.count(TAIL) == 1
c.swap("| Chín dòng thiếu của ma trận", TAIL, f", phép thử của dòng 7 trên đường có registry binding và phép thử chiều ngược của duyệt đơn giá ở lượt {N['run']} (lượt {AT}){TAIL}")
nxt = c.rows[c._line("| Kế tiếp |")]
OLD_OPEN = "(dòng 3 hết phần thiếu từ lượt 56, bốn đường duyệt còn lại của dòng 2 có phép thử từ lượt 57, dòng 4 có phép thử trên đường có registry binding từ lượt 59; còn đường có registry binding và đường DAG của dòng 7, chiều ngược của duyệt đơn giá, rồi báo cáo đóng M3)"
assert nxt.count(OLD_OPEN) == 1, nxt.count(OLD_OPEN)
c.swap("| Kế tiếp |", OLD_OPEN, f"(dòng 3 hết phần thiếu từ lượt 56, bốn đường duyệt còn lại của dòng 2 và chiều ngược của duyệt đơn giá có phép thử từ lượt 57 và lượt {N['run']}, dòng 4 và dòng 7 có phép thử trên đường có registry binding từ lượt 59 và lượt {N['run']}; còn {LEFT} ở lượt {N['close_run']})")
LIST_OLD = "(`749295a`); chiều ngược của duyệt đơn giá chưa đo"
assert nxt.count(LIST_OLD) == 1, nxt.count(LIST_OLD)
c.swap("| Kế tiếp |", LIST_OLD,
       f"{LIST_OLD}; Lượt {N['run']} ({AT}): dòng 7 có phép thử trên đường có registry binding trong {TESTFILE}::{TEST_A} (`{FIRST}`), chiều ngược của duyệt đơn giá có phép thử trong {TESTFILE_B}::{TEST_B} (`{SECOND}`)")


def brief(field, text):
    """Append one sentence to a field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày {DAY['day']}: dòng 7 có phép thử trên đường có registry binding và chiều ngược của duyệt đơn giá có phép thử (`{SECOND}`), mô tả ở bảng lượt; chín dòng thiếu của ma trận đều có phép thử hoặc lý do, còn {LEFT}.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: mọi dòng thiếu có phép thử hoặc lý do (dòng 5 chờ bộ nhận webhook, dòng 6 chờ {N['wait_item']}); còn {LEFT}.")
brief("11. Test requirements", f"Lượt {AT}: {N['lab_only']} phép thử mới chỉ có nhánh PostgreSQL lab (fixture `pool`) và {N['two_branches']} phép thử có hai nhánh (fixture `api`), nhánh PostgreSQL lab bỏ qua khi `AMC_TEST_PG` không đặt; {N['mutations']} đột biến trong bộ nhớ bằng `$W/tmp/probe_mutate.py`: {N['red_right']} đỏ đúng dòng, 1 còn xanh trên hai nhánh («lớp khác giữ»), chi tiết ở bảng lượt; "
      f"bộ mặc định lần đầu đỏ 1 phép thử nhạy thời gian của `run-status` (không thuộc thay đổi của lượt), sửa ở `scripts/auto_lab.py` (`{FIX}`) với phép thử hồi quy đỏ trước xanh sau rồi chạy lại toàn bộ; ruff trên {N['folders']} thư mục đạt.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ bản sao của `probe_mutate.py` (bản có khóa `arguments`), {N['specs']} tệp đặc tả, {N['traces']} tệp vết, `r{N['run']}_matrix.py`, `r{N['run']}.py`, hai script áp dụng và phép thử tạm.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: lượt {N['close_run']} đóng M3 (báo cáo {N['questions']} câu ở lưu trữ phần A, chuyển phiếu AD-05 sang phần E), không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}); lab đang chạy, container mô hình không chạy.")
after_fields = {field: len(c.rows[next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))]) for field in FIELDS}
GROWN = c.fact(growth=sum(after_fields[field] - before_fields[field] for field in FIELDS))
assert GROWN["growth"] <= N["limit"], GROWN
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: `AD-05` đóng M3, dành trọn lượt {N['close_run']}; khóa lượt kế lấy bằng mã `AD-05`. Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}). "
          f"Bắt đầu bằng: dòng «Việc kế», mục 9 của sổ (năm tiêu chí của M3, đoạn «Khi đóng một milestone» và {N['questions']} câu của báo cáo), `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (chín dòng thiếu sau lượt {N['run']}). Việc dang: {LEFT}; cây sạch sau commit ghi sổ. "
          f"Khâu chốt: đọc lại điều lệ, {N['groups']} nhóm nghiệp vụ, {N['journeys']} hành trình và tiêu chí năng lực AI rồi ghi việc còn thiếu thành hạng mục mới ở mục 7; báo cáo ở lưu trữ phần A chỉ trả lời bằng bằng chứng, chưa đo thì ghi «chưa đo»; "
          f"chuyển phiếu AD-05 sang lưu trữ phần E và đánh DONE với «Thách thức dành cho người phản biện» và mức L (tối đa L3 trong lab); ghi sổ ngắn như lượt {N['prev']} và {N['run']}. "
          f"Đột biến về sau trong bộ nhớ bằng `$W/tmp/probe_mutate.py` với một tệp đặc tả (mẫu `$W/tmp/{PREFIX}-mutation-role-gate.json`, có khóa `arguments` cho fixture `api` tham số hóa), chạy với `AMC_TEST_PG=1`, `PYTHONPATH=.` và ba biến `AMC_PROBE_REPO`, `AMC_PROBE_SPEC`, `AMC_PROBE_TRACE`; còn xanh thì đọc tệp vết rồi ghi «lớp khác giữ». "
          f"Bộ mặc định đỏ ở chỗ lượt không đụng tới thì tái lập điều kiện ranh giới rồi sửa gốc, không chạy lại để lấy xanh (bài học {N['lesson_flake']}). "
          f"Với fixture `pool`: thăm dò (`take()`) trước khi `drain()` ở lần đầu của một lab mới; câu trả lời của mô hình giả phải đúng tập khóa của hợp đồng (bỏ trường `text`); một nốt bị từ chối cần đặt lại `ready_at` ở cả `workforce_runs` và `amc_ops.dag_nodes`. "
          f"Chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; nhãn giờ và ngày lấy từ giờ ghi thật. "
          f"Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. "
          f"Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")

# --- the archive: the one full description, a short measurement row, two lessons -------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | `AD-05` giữ IN_PROGRESS. Dòng 7 có phép thử trên đường có registry binding (`{FIRST}`; fixture `pool`, mô hình giả ghi lại yêu cầu): hai run giống hệt nhau, một với nguồn sạch, một với đoạn trích nguồn có lời dẫn của bên thứ ba; "
          f"ba yêu cầu (đạo diễn, nội dung, SEO) giống nhau từng lá về đường dẫn và kiểu, chữ chỉ khác ở `knowledge.sources.S1.excerpt`; cả hai run tới chờ QA, không tài sản nào được duyệt; vai trò, quyền duyệt và dòng chiến dịch của tenant không đổi. "
          f"Chiều ngược của duyệt đơn giá có phép thử (`{SECOND}`): người duyệt của khách kia trong cùng tenant, có quyền quyết định, gửi quyết định hợp lệ của nhân viên lên đề xuất của khách này thì nhận {STATUS['status']}, đề xuất vẫn là bản nháp; đối chứng: nhân viên gửi đúng quyết định đó thì được chấp nhận; đạt trên SQLite và PostgreSQL lab. "
          f"Đột biến trong bộ nhớ bằng công cụ dùng chung `$W/tmp/probe_mutate.py`: {MUTATION}. "
          f"Lỗi lộ ra khi chạy bộ mặc định: {FLAKE}. "
          f"Phát hiện khi viết: một tuyến chỉ là ứng viên khi worker của nó thăm dò trong vòng mười giây (`eligible_routes`), nên `Lab.drain()` không điều phối gì ở lần đầu của một lab mới; phép thử thăm dò trước và khẳng định đã ghi đủ ba yêu cầu (lần chạy đầu so hai danh sách rỗng). "
          f"Không đổi tệp dưới `app/`. | `{FIRST}` (dòng 7), `{SECOND}` (chiều ngược), `{FIX}` (sửa công cụ lab), commit ghi sổ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | Lượt {N['close_run']}: đóng M3 |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. Lần chạy đầu trên cây `{SECOND}` (trước bản sửa `{FIX}`): {D1['passed']} đạt, {N['first_failed']} lỗi ({d(D1['seconds'])} s). Tệp dòng 7: SQLite {S['reg_sqlite']['passed']} đạt, {S['reg_sqlite']['skipped']} bỏ qua ({d(S['reg_sqlite']['seconds'])} s), lab {S['reg_lab']['passed']} đạt ({d(S['reg_lab']['seconds'])} s); "
          f"phép thử chiều ngược: SQLite {S['rev_sqlite']['passed']} đạt, {S['rev_sqlite']['skipped']} bỏ qua ({d(S['rev_sqlite']['seconds'])} s), lab {S['rev_lab']['passed']} đạt ({d(S['rev_lab']['seconds'])} s); {N['mutations']} đột biến trong bộ nhớ: {N['red_right']} đỏ đúng dòng, 1 còn xanh trên {N['green_variants']} nhánh («lớp khác giữ»); ruff trên bốn thư mục đạt |")
c.lesson("Trước khi so hai danh sách, khẳng định chúng không rỗng: với fixture `pool`, một tuyến chỉ là ứng viên khi worker của nó thăm dò (`take()`) trong vòng mười giây, nên `Lab.drain()` ở lần đầu của một lab mới không điều phối gì; "
         "thăm dò trước rồi mới drain, và khẳng định tên các yêu cầu đã ghi.")
c.lesson("Bộ mặc định đỏ ở chỗ lượt này không đụng tới thì không chạy lại để lấy xanh: tái lập điều kiện ranh giới bằng một phép thử hồi quy tất định (ở đây đặt mốc sửa của tệp khóa đi trước đồng hồ), sửa gốc, rồi chạy lại toàn bộ bộ và ghi cả lần đỏ.")
print(c.write())
