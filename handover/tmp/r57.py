"""Run 57: matrix row 2, the four approval paths that were left, with a client reviewer (tests/test_c3_clarification.py on SQLite
and lab, tests/test_storyboard_distribution.py on lab). Every number comes from the test logs, the probe traces, the ruff log, the
default-suite log or the ledger row it replaces.
Usage: r57.py <repo> <W> [--dry]"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
CODE, PREFIX = "749295a", "AD-05al"
c = Closing(repo, W, DRY, "r57")
T = c.clock()
AT = T["at"]


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


D = c.pytest_log("AD-05al-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
assert D["xfail"] == 0, D
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
S = c.fact(files_sqlite=log("AD-05al-sqlite-files.log"), files_lab=log("AD-05al-lab-files.log"), first_lab=log("AD-05al-lab-try1.log"),
           sqlite_a=log("AD-05al-sqlite-a-try1.log"), probe_b=log("AD-05al-probe-5.log"), probe_a=log("AD-05al-probe-a-3.log"))
assert D["exit"] == 0 and D["subtests"] == 43 and D["failed"] == 0, D
assert (S["files_lab"]["passed"], S["files_lab"]["skipped"], S["files_sqlite"]["passed"], S["files_sqlite"]["skipped"], S["first_lab"]["passed"]) == (64, 0, 36, 28, 3), S
assert (S["probe_b"]["failed"], S["probe_a"]["failed"], S["sqlite_a"]["passed"], S["sqlite_a"]["skipped"]) == (1, 1, 1, 1), S
assert "All checks passed!" in c.log("AD-05al-ruff.log") and "ruff exit=0" in c.log("AD-05al-ruff.log")
assert "before: 0" in (W / "logs" / "AD-05al-model-before.txt").read_text(encoding="utf-8")
assert "after: 0" in (W / "logs" / "AD-05al-model-after.txt").read_text(encoding="utf-8")
# The first log of each probe carries no number in its name.
PROBE_B = int((W / "logs" / "AD-05al-probe.log").exists()) + len([n for n in range(2, 9) if (W / "logs" / f"AD-05al-probe-{n}.log").exists()])
PROBE_A = int((W / "logs" / "AD-05al-probe-a.log").exists()) + len([n for n in range(2, 9) if (W / "logs" / f"AD-05al-probe-a-{n}.log").exists()])
assert (PROBE_B, PROBE_A) == (5, 3), (PROBE_B, PROBE_A)
trace = (W / "tmp" / "r57-probe-trace-5.txt").read_text(encoding="utf-8")
assert trace.startswith("holders swapped: 2\n") and "the test stayed green" in c.log("AD-05al-probe-5.log") and "the test stayed green" in c.log("AD-05al-probe-a-3.log")
found = re.findall(r"^(\d+) x (.+)$", trace, flags=re.M)


def refused(after):
    """How many 404s were raised with the given chain of functions (from the raise outwards)."""
    hits = [int(count) for count, chain in found if chain.startswith(after)]
    assert len(hits) == 1, (after, hits)
    return hits[0]


Q = c.fact(group_refusals=refused("not_found:53 <- working_copy:70 <- scoped:46 <- review_asset:"), package_refusals=refused("require_tenant:98 <- scoped:45 <- scope:"),
           distribution_refusals=refused("require_tenant:98 <- current:"), holders=int(re.match(r"holders swapped: (\d+)", trace).group(1)), probe_b_runs=PROBE_B, probe_a_runs=PROBE_A)
assert (Q["group_refusals"], Q["package_refusals"], Q["distribution_refusals"], Q["holders"]) == (24, 4, 2, 2), Q
assert re.fullmatch(r"missing:\d+ <- __init__:\d+ <- writer:\d+ <- run:\d+ <- _bootstrap_inner:\d+ <- _bootstrap:\d+", (W / "tmp" / "r57-probe-a-trace.txt").read_text(encoding="utf-8"))
policies = c.log("AD-05al-policies.log")
assert "rls enabled, forced: (True, True)" in policies and any(line.startswith("staff_read | SELECT | PERMISSIVE") and "client_viewer" not in line for line in policies.splitlines())
FILE_A, FILE_B = "`tests/test_c3_clarification.py`", "`tests/test_storyboard_distribution.py`"
TEST_A = FILE_A.strip("`") + "::test_client_reviewer_cannot_approve_the_unit_correction"
TEST_B = FILE_B.strip("`") + "::test_client_reviewer_cannot_approve_studio_work"
for test in (TEST_A, TEST_B):
    path, name = test.split("::")
    assert f"def {name}(" in (repo / path).read_text(encoding="utf-8"), test
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày 12/12/2026 trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_code=old.group(2))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
N = c.fact(
    run=57, next_run=58, review_run=58, seventh=7, review_no=6, refused=404, folders=4, files=2, mutations=2,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(3)), old_passed=int(old.group(4)), old_skipped=int(old.group(5)), old_subtests=int(old.group(6)),
    added_passed=passed - int(old.group(4)), added_skipped=skipped - int(old.group(5)), added_collected=collected - int(old.group(3)),
    added_functions=2, prefix=PREFIX, code=CODE, tools=[54, 56, 57], trace_no=PROBE_B, review_at="19:40",
)
# Two new tests: one with an `api` arm (its PostgreSQL variant is skipped without AMC_TEST_PG), one with a lab arm only.
assert (N["passed"], N["skipped"], N["added_passed"], N["added_skipped"], N["added_collected"]) == (N["old_passed"] + 1, N["old_skipped"] + 2, 1, 2, 3), N
assert N["collected"] == N["old_collected"] + N["added_collected"], N
assert (N["old_collected"], N["old_passed"], N["old_skipped"]) == (1088, 691, 397), N
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
N.update(c.fact(unswept=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 1, unchecked=int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1))))
assert (R3["tested_routes"], R3["row3_routes"], R3["reason_routes"], N["unswept"], N["unchecked"]) == (33, 39, 5, 0, 0), (R3, N)
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [56, 56, 0, 12, 6, 23], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05al-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation("AD-05al-automation-check.log")["app"]
c.tally_folded()
H = c.head()
# The backup still holds the previous records commit, the parent of the test commit; it is rewritten after this run's records commit.
parent = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD^"], capture_output=True, text=True).stdout.strip()
assert H["head"] == CODE and H["backup"] == parent, (H, parent)
c.fact(rows=[1, 2, 3, 4, 6, 7, 8, 9], review8=8, g=[7, 8, 9], m=[1, 2, 3])
N.update(c.fact(groups=18, journeys=10, questions=8))


def d(value):
    """Seconds with a decimal comma; the shared library hands the suite seconds over as a string."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 57 → «năm mươi bảy»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(values[3])) == ("năm mươi bảy", "mười hai"), (words(N["run"]), words(values[3]))


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


WHAT = (f"dòng 2 có phép thử cho bốn đường duyệt còn lại với người duyệt của khách (`{CODE}`): duyệt đơn giá (`clarifications/approve`) trong {TEST_A} (người duyệt của chính khách đó gửi quyết định hợp lệ của nhân viên: nhận {N['refused']}, đề xuất vẫn là bản nháp; "
        f"đối chứng: nhân viên gửi đúng quyết định đó thì được chấp nhận), đạt trên SQLite và trên PostgreSQL lab; duyệt nhóm Studio, duyệt gói sản xuất studio, duyệt phân phối storyboard trong {TEST_B} "
        f"(hai người duyệt của khách, một của khách này và một của khách kia trong cùng tenant, gửi quyết định hợp lệ của nhân viên lên đối tượng của hai khách (riêng duyệt phân phối chỉ có đối tượng của khách thứ nhất): tất cả nhận {N['refused']}; đối chứng: quyết định của nhân viên ngay sau đó được chấp nhận), chỉ có nhánh PostgreSQL lab")
MUTATION = (f"hai đột biến hẹp còn xanh, đã truy vết bằng khung chương trình rồi ghi «lớp khác giữ», không bỏ thêm lớp: (a) duyệt đơn giá trên SQLite, hạ vai ghi của `Workspace.__init__` ở `app/business_workspace.py` («editor» xuống «viewer») bằng tệp (đã hoàn nguyên) "
            f"và trong bộ nhớ bằng `$W/tmp/r{N['run']}_probe_mutation_a.py`: người duyệt của khách vẫn nhận {N['refused']} ở phép so với bộ vai trò nhân viên ngay dòng kế tiếp; "
            f"(b) duyệt nhóm Studio trên lab, hạ vai của route trong bộ nhớ bằng thăm dò `$W/tmp/r{N['run']}_probe_mutation.py`: {Q['group_refusals']} yêu cầu duyệt nhóm vẫn nhận {N['refused']} ở `working_copy`, "
            "vì bảng `deliverables` trên lab có chính sách hàng `staff_read` chỉ cho viewer, editor, admin, owner")
SLIPS = (f"vấp: thăm dò (b) chạy {Q['probe_b_runs']} lần và thăm dò (a) {Q['probe_a_runs']} lần mới tới lần ghi; lời giải thích đầu của (b) bằng cách đọc mã chỉ sai lớp, khung chương trình sửa lại (chi tiết ở ma trận)")
LEFT = "chiều ngược của duyệt đơn giá chưa đo (người duyệt của khách kia gửi lên đề xuất của khách này), và các đường workforce còn lại của dòng 4 và dòng 7"
ORDER = (f"`AD-05`, từ lượt {N['next_run']}: mở đầu bằng review quản trị lần thứ {N['seventh']} (ghi ở lưu trữ phần A, chỉ đặt lại bộ đếm «từ review 8»; rà các lượt từ lần review trước theo sổ và lưu trữ), rồi AD-05: các đường workforce còn lại của dòng 4 và dòng 7 "
         f"(thử `pool` trước, fixture này không cần mô hình; nếu vẫn cần mô hình thì ghi ngân sách ở trường 9 trước khi gọi), rồi chiều ngược của duyệt đơn giá (người duyệt của khách kia gửi lên đề xuất của khách này; cần khách thứ hai trong cùng tenant ở fixture của {FILE_A}, "
         f"dựng được trong một lượt thì làm, không thì ghi lý do). Đột biến cho hành trình dùng `pool` thì trong bộ nhớ bằng thăm dò; thăm dò khẳng định hàm đã đổi thật nằm nơi route đọc, và khi còn xanh thì ghi khung chương trình trước khi gọi tên lớp giữ. "
         f"Rồi đóng M3: đối chiếu năm tiêu chí ở mục 9, đọc lại đoạn «Khi đóng một milestone» (đối chiếu điều lệ, {N['groups']} nhóm nghiệp vụ, {N['journeys']} hành trình, tiêu chí năng lực AI; ghi việc còn thiếu thành hạng mục mới ở mục 7), "
         f"viết báo cáo đóng milestone ở lưu trữ phần A theo {N['questions']} câu.")

# --- section 0 --------------------------------------------------------------------------------------------------------------
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: {WHAT}. Không sửa mã sản phẩm. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}. "
          "Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 57: ", "viết báo cáo đóng milestone ở lưu trữ phần A theo 8 câu."
head = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1 and head.count("Viết phép thử cho bốn đường duyệt còn lại của dòng 2") == 1, head[:200]
trust("| Việc kế |")
c.swap("| Việc kế |", head, ORDER)
c.swap("| Việc kế |", f"(mẫu mới nhất `$W/tmp/r{N['tools'][1]}.py` cho lượt có phép thử,", f"(mẫu mới nhất `$W/tmp/r{N['run']}.py` cho lượt có phép thử,")
c.swap("| Việc kế |", f"giữ CRLF như `$W/tmp/r{N['tools'][1]}_matrix.py`)", f"giữ CRLF như `$W/tmp/r{N['run']}_matrix.py`)")
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). {WHAT[0].upper() + WHAT[1:]}. Kiểm đột biến ({MUTATION}). "
          f"Không sửa mã sản phẩm. Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"hai tệp phép thử: SQLite {S['files_sqlite']['passed']} đạt, {S['files_sqlite']['skipped']} bỏ qua ({d(S['files_sqlite']['seconds'])} s), lab {S['files_lab']['passed']} đạt ({d(S['files_lab']['seconds'])} s) |")
trust("| Lịch |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 12/12/2026 lúc {APP['checked']}). Ứng dụng báo `enabled` {APP['enabled']}, trạng thái `{APP['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 19:40 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['seventh']} mở ở lượt {N['review_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt 19:40 ngày 12/12/2026")
c.items(55, 13)
# The floor row holds one head sentence, one comparison with the floor before it and the closing sentence; all three belong to the latest run.
KEEP = "Lý do ghi ở trường 11 của phiếu AD-05."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
assert floor_row[old.start():second].count("So với sàn trước đó") == 1, floor_row[old.start():second]
span = floor_row[old.start():second]
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày 12/12/2026 trên cây `{CODE}` (thêm {N['added_functions']} phép thử của `{FILE_A.strip('`')}` và `{FILE_B.strip('`')}`, không đổi tệp dưới `app/`): {N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
       f"{N['subtests']} subtest đạt ({d(N['seconds'])} s). So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là biến thể PostgreSQL của một phép thử dùng fixture `api` và một phép thử chỉ có nhánh PostgreSQL lab (hành trình cần lab), "
       f"bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({S['files_lab']['passed']} đạt cho hai tệp). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày 12/12/2026, cây `{old.group(2)}`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày 12/12/2026, cây `{CODE}`;")
c.tail("| AD-05 |", "| IN_PROGRESS", f"; lượt {AT} ngày 12/12/2026: {WHAT}; còn {LEFT} | IN_PROGRESS")
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
ROW2 = "cho phần ghi và duyệt còn thiếu không cần run thật (lượt 20:59 ngày 12/12/2026, lượt 53);"
assert blocker.count(ROW2) == 1, blocker.count(ROW2)
c.swap("| Chín dòng thiếu của ma trận", ROW2, f"cho phần ghi và duyệt còn thiếu không cần run thật (lượt 20:59 ngày 12/12/2026, lượt 53) và cho bốn đường duyệt còn lại (lượt {AT} ngày 12/12/2026, lượt {N['run']});")
TAIL = "; trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026"
assert blocker.count(TAIL) == 1, blocker.count(TAIL)
c.swap("| Chín dòng thiếu của ma trận", TAIL, f", bốn đường duyệt còn lại của dòng 2 có phép thử với người duyệt của khách ở lượt {N['run']} (lượt {AT}){TAIL}")
nxt = c.rows[c._line("| Kế tiếp |")]
OLD_NEXT = "(dòng 3 hết phần thiếu ở lượt 56, cùng bốn đường duyệt còn lại của dòng 2 và các đường workforce còn lại của dòng 4 và dòng 7; rồi báo cáo đóng M3)"
assert nxt.count(OLD_NEXT) == 1, nxt.count(OLD_NEXT)
c.swap("| Kế tiếp |", OLD_NEXT, f"(dòng 3 hết phần thiếu ở lượt 56, bốn đường duyệt còn lại của dòng 2 có phép thử ở lượt {N['run']}, còn chiều ngược của duyệt đơn giá chưa đo và các đường workforce còn lại của dòng 4 và dòng 7; rồi báo cáo đóng M3)")
c.pipe("| Kế tiếp |", f"Lượt {N['run']} ({AT}): bốn đường duyệt còn lại của dòng 2 có phép thử với người duyệt của khách trong {TEST_A} và {TEST_B} (`{CODE}`); chiều ngược của duyệt đơn giá chưa đo")


def brief(field, text):
    """Append to one field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: {WHAT}. Phạm vi: ba đường Studio đo cả hai chiều (người duyệt của khách này và của khách kia, đối tượng của hai khách), riêng duyệt phân phối storyboard chỉ có đối tượng của khách thứ nhất; duyệt đơn giá đo một chiều. "
     f"Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: bốn đường duyệt còn lại của dòng 2 có phép thử; chưa đạt tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}.")
brief("11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {AT}: {N['added_skipped']} phép thử mới (một biến thể PostgreSQL của phép thử dùng fixture `api`, một phép thử chỉ có nhánh PostgreSQL lab), bỏ qua khi `AMC_TEST_PG` không đặt; hai tệp trên SQLite {S['files_sqlite']['passed']} đạt, {S['files_sqlite']['skipped']} bỏ qua ({d(S['files_sqlite']['seconds'])} s), "
     f"trên lab {S['files_lab']['passed']} đạt ({d(S['files_lab']['seconds'])} s); ruff trên {N['folders']} thư mục `app tests migrations scripts` đạt; {MUTATION}; {SLIPS}.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ `r{N['run']}-probe-trace-{N['trace_no']}.txt`, `r{N['run']}-probe-a-trace.txt` và bản sao của `r{N['run']}_probe_mutation.py`, `r{N['run']}_probe_mutation_a.py`, `r{N['run']}_policies.py`, `r{N['run']}_matrix.py`, `r{N['run']}.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-05 giữ IN_PROGRESS; lượt {N['next_run']} mở đầu bằng review quản trị lần thứ {N['seventh']} (chỉ đặt lại bộ đếm «từ review 8»), rồi các đường workforce còn lại của dòng 4, dòng 7 và chiều ngược của duyệt đơn giá, rồi đóng M3; "
     "lab đang chạy, container mô hình không chạy.")
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, sau review quản trị lần thứ {N['seventh']}: các đường workforce còn lại của dòng 4 và dòng 7, chiều ngược của duyệt đơn giá, rồi đóng M3, theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. "
          f"Lượt kế mở đầu bằng review quản trị lần thứ {N['seventh']} (sau mỗi tám lượt có tiến triển lượt kế bắt đầu bằng một review, như dòng «Lịch» và «Kế tiếp» đã ghi; cách làm như lần trước, ở đầu lượt {N['review_at']} ngày 12/12/2026: đọc các lượt theo sổ và lưu trữ, ghi review ở lưu trữ phần A, chỉ đặt lại bộ đếm «từ review 8»). "
          f"Bắt đầu bằng: dòng «Việc kế»; các đường workforce của dòng 4 và dòng 7 thử `pool` trước (`pool` dùng `call_model` giả của `tests/test_workforce.py`, không cần mô hình, không cần ngân sách); chiều ngược của duyệt đơn giá cần khách thứ hai trong cùng tenant ở fixture của {FILE_A}. "
          f"Dòng 3 đã đủ từ lượt 56, dòng 2 có phép thử cho cả bốn đường duyệt còn lại từ lượt {N['run']}. Việc dang: chiều ngược của duyệt đơn giá và các đường workforce của dòng 4, dòng 7; cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r{N['run']}.py` là mẫu mới nhất cho lượt có phép thử (dùng thẳng lớp `Closing` của `run_close.py`, số lấy từ log; "
          f"`$W/tmp/test_run_close.py` với tệp JSON vẫn dùng được), `$W/tmp/r{N['tools'][0]}.py` cho lượt chỉ ghi chép (không đổi mã thì không chạy lại bộ mặc định, sàn giữ nguyên); ma trận ghi bằng script riêng giữ CRLF (`$W/tmp/r{N['run']}_matrix.py`); ruff chạy đủ bốn thư mục (`app tests migrations scripts`); "
          f"chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; trước khi viết phép thử cho một route, đọc một phép thử có sẵn gọi route đó với thân hợp lệ; fixture `start` của `tests/test_video_storyboard.py` không chạy được hai lần cho một khách hàng (dùng lại thế giới luồng đã dựng); "
          f"mã định danh trong thân phải đúng dạng của mã thật (36 ký tự có gạch ngang cho mã bản ghi, 64 ký tự hex cho mã băm); sửa tệp xong thì đọc kết quả sửa rồi mới chạy; "
          f"đột biến cho hành trình dùng fixture `pool` thì trong bộ nhớ bằng thăm dò `$W/tmp/r{N['run']}_probe_mutation.py`: một route nằm trong nhóm router có hai `dependant` (của route và của context nhóm), phải đổi cả hai rồi khẳng định đã đổi, vì route đọc một trong hai lúc xử lý; "
          f"thăm dò cho phép thử dùng fixture `api` là `$W/tmp/r{N['run']}_probe_mutation_a.py` (nạp fixture của `tests/conftest.py` qua `pytest_plugins`; mã nguồn của một phương thức lấy bằng `inspect.getsource` thì thụt lề, phải `textwrap.dedent` trước khi `compile`); "
          f"một đột biến còn xanh thì ghi khung chương trình (bọc `HTTPException.__init__`) rồi mới gọi tên lớp giữ, vì đọc mã có thể chỉ sai lớp; ở lab lớp giữ hay là chính sách hàng, đọc `pg_policies` (`$W/tmp/r{N['run']}_policies.py`); còn xanh thì ghi «lớp khác giữ», không bỏ thêm lớp; chạy trước bộ mặc định. "
          f"`$W/tmp/code_mutate.py` chỉ chạy SQLite và mỏ neo của nó là dòng `def` của hàm, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG`. "
          f"Khi phép thử tự ghi vào bảng có RLS thì khẳng định số dòng bị đổi và lấy tenant của dòng bị ghi cho bối cảnh phiên. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. "
          f"Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. "
          f"Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới. Đóng M3 thì đọc lại đoạn «Khi đóng một milestone» ở mục 9 (đối chiếu điều lệ, {N['groups']} nhóm nghiệp vụ, {N['journeys']} hành trình, tiêu chí năng lực AI; ghi việc còn thiếu thành hạng mục mới ở mục 7) và viết báo cáo {N['questions']} câu ở lưu trữ phần A.")

# --- the archive -------------------------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | `AD-05` giữ IN_PROGRESS. {WHAT[0].upper() + WHAT[1:]}. Kiểm đột biến ({MUTATION}). "
          f"Không sửa mã sản phẩm. Không gọi mô hình (container mô hình không chạy). | `{CODE}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"hai tệp phép thử: SQLite {S['files_sqlite']['passed']} đạt, {S['files_sqlite']['skipped']} bỏ qua ({d(S['files_sqlite']['seconds'])} s), lab {S['files_lab']['passed']} đạt ({d(S['files_lab']['seconds'])} s); `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: mở đầu bằng review quản trị lần thứ {N['seventh']}, rồi các đường workforce còn lại của dòng 4, 7 và chiều ngược của duyệt đơn giá, rồi đóng M3 |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày 12/12/2026 | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. Hai tệp phép thử: SQLite {S['files_sqlite']['passed']} đạt, {S['files_sqlite']['skipped']} bỏ qua ({d(S['files_sqlite']['seconds'])} s), "
          f"trên lab {S['files_lab']['passed']} đạt ({d(S['files_lab']['seconds'])} s); đột biến: {N['mutations']} đột biến hẹp, cả hai còn xanh đã truy vết (lớp khác giữ), {Q['probe_b_runs'] + Q['probe_a_runs']} lần chạy thăm dò; ruff trên bốn thư mục đạt |")
c.lesson("Một đột biến còn xanh phải được truy vết bằng khung chương trình (bọc `HTTPException.__init__`, ghi tên hàm và dòng phát sinh) trước khi gọi tên lớp giữ: "
         f"ở lượt {N['run']} cách đọc mã chỉ ra sai lớp cho đường duyệt nhóm Studio (tưởng là `Workspace` của kho tri thức, thực tế là chính sách hàng `staff_read` của `deliverables` qua `working_copy`). "
         "Thăm dò trong bộ nhớ phải khẳng định hàm đã đổi thật nằm ở nơi route đọc: một route nằm trong nhóm router có hai `dependant` (của route và của context nhóm), phải đổi cả hai; "
         "`not` áp lên một generator luôn cho False, nên phải dùng `list(...)`; mã nguồn của một phương thức lấy bằng `inspect.getsource` thì thụt lề, phải `textwrap.dedent` trước khi `compile`.")
print(c.write())
