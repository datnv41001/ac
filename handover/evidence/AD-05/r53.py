"""Run 53: matrix row 2 on four other approval paths (tests/test_client_reviewer_other_approvals.py) and matrix row 1 on knowledge writes
between tenants with a valid body (tests/test_cross_tenant_resource_sweep.py). Every number comes from the test logs, the mutation logs,
the default-suite log or the ledger row it replaces.
Usage: r53.py <repo> <W> [--dry]"""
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
CODE, PREFIX = "3ccffe8", "AD-05ah"
c = Closing(repo, W, DRY, "r53")
T = c.clock()
AT, TODAY = T["at"], "12/12/2026"


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


D = c.pytest_log("AD-05ah-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
assert D["xfail"] == 0, D
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
S = c.fact(sqlite=log("AD-05ah-sqlite.log"), lab=log("AD-05ah-postgres.log"), red=log("AD-05ah-mutation-action-role-2.log"),
           red_first=log("AD-05ah-mutation-action-role.log"), green=log("AD-05ah-mutation-tenant-gate.log"))
assert D["exit"] == 0 and D["skipped"] == 395 and D["passed"] == 691 and D["subtests"] == 43, D
assert (S["sqlite"]["passed"], S["sqlite"]["skipped"], S["lab"]["passed"], S["lab"]["skipped"]) == (3, 3, 6, 0), S
assert (S["red"]["failed"], S["red_first"]["failed"], S["green"]["passed"], S["green"]["failed"]) == (1, 1, 1, 0), S
for name in ("AD-05ah-mutation-action-role-2.out", "AD-05ah-mutation-tenant-gate.out"):
    report = (W / "logs" / name).read_text(encoding="utf-8", errors="replace")
    assert "reverted: True" in report, name
assert "('action request', 200)" in (W / "logs" / "AD-05ah-mutation-action-role-2.out").read_text(encoding="utf-8", errors="replace")
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt 20:37 ngày 12/12/2026 trên cây `0b6dd1f` \(thêm 1 phép thử của `tests/test_review_plan_context_policy.py`, không đổi tệp dưới `app/`\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)\.", floor_row)
assert old, floor_row[:400]
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
N = c.fact(
    run=53, next_run=54, review7_run=58, next_review_no=7, review_no=6, refused=404, accepted=200, paths=4, writes=4, mutation_runs=3,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(1)), old_passed=int(old.group(2)), old_skipped=int(old.group(3)), old_subtests=int(old.group(4)),
    added_passed=passed - int(old.group(2)), added_skipped=skipped - int(old.group(3)), added_collected=collected - int(old.group(1)),
    added_functions=2, prefix=PREFIX, code=CODE, tools=[53], closed_run=52,
)
# Two new tests, each collected on both arms: two more passing and two more skipped variants, so four more collected.
assert (N["passed"], N["skipped"], N["added_passed"], N["added_skipped"]) == (691, 395, 2, 2) and N["added_collected"] == N["added_passed"] + N["added_skipped"] == 4, N
assert N["collected"] == N["old_collected"] + N["added_collected"], N
assert N["old_collected"] == 1082 and N["old_passed"] == 689 and N["old_skipped"] == 393, N
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
N.update(c.fact(unswept=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 1, unchecked=int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1)),
                studio=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 2))
assert (N["unswept"], N["studio"], N["unchecked"]) == (6, 5, 3), N
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [52, 52, 0, 12, 2, 19], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05ah-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation("AD-05ah-automation-check.log")["app"]
c.tally_folded()
H = c.head()
# The backup still holds the previous records commit, the parent of the test commit; it is rewritten after this run's records commit.
parent = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD^"], capture_output=True, text=True).stdout.strip()
assert H["head"] == CODE and H["backup"] == parent, (H, parent)
c.fact(rows=[1, 2, 3, 4, 6, 7, 8, 9], review8=8, g=[7, 8, 9], m=[1, 2, 3], closed_run=52)


def d(value):
    """Seconds with a decimal comma; the shared library hands the suite seconds over as a string."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def words(value):
    """A count in words, lower case (12 → «mười hai», 53 → «năm mươi ba»)."""
    if value < 10:
        return UNITS[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + UNITS[value % 10])
    unit = "mốt" if value % 10 == 1 else UNITS[value % 10]
    return UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(values[3])) == ("năm mươi ba", "mười hai"), (words(N["run"]), words(values[3]))


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


TEST2, TEST1 = "`tests/test_client_reviewer_other_approvals.py`", "`tests/test_cross_tenant_resource_sweep.py`"
WHAT2 = (f"dòng 2 có phép thử cho bốn đường duyệt khác trong {TEST2} (`{CODE}`): người duyệt của khách thứ nhất trong một tenant agency (có quyền bình luận và quyết định) gửi quyết định lên đối tượng của khách thứ hai "
         f"(duyệt kế hoạch chiến dịch, quyết định phiên bản tri thức, quyết định mục tiêu công ty, duyệt yêu cầu hành động), cả bốn trả {N['refused']} và không gì được ghi; đối chứng: chủ tenant quyết định cả bốn đối tượng bằng chính bốn thân yêu cầu đó")
WHAT1 = (f"dòng 1 có phép thử cho ghi tri thức giữa hai tenant với thân hợp lệ trong {TEST1}: chủ của tenant khác gửi bốn lệnh ghi (hai bản sửa đổi mới, quyết định một phiên bản tri thức, quyết định một mục tiêu công ty) dưới đường dẫn của tenant này, "
         f"cả bốn trả {N['refused']} và không gì được ghi; đối chứng: chủ của tenant này gửi đúng bốn thân đó thì cả bốn được chấp nhận")
WHAT = WHAT2 + "; " + WHAT1
MUT2 = (f"hạ vai trò yêu cầu của route duyệt yêu cầu hành động từ admin xuống viewer (`app/main.py`) thì phép thử của dòng 2 đỏ đúng ở cặp «yêu cầu hành động» ({d(S['red']['seconds'])} s: người duyệt của khách duyệt được yêu cầu của khách kia, trả {N['accepted']} thay cho {N['refused']}; ba đường kia vẫn {N['refused']})")
MUT1 = (f"bỏ phép yêu cầu thành viên của kho tri thức (`require_tenant` trong hàm dựng `Store` của `app/knowledge_store.py`) thì phép thử của dòng 1 vẫn xanh ({d(S['green']['seconds'])} s): lớp khác giữ, là phép kiểm vai trò thành viên ngay sau đó trong cùng hàm dựng; không bỏ thêm lớp")
MUTATION = f"{N['mutation_runs']} lần chạy, đã hoàn nguyên sau mỗi lần: {MUT2}; {MUT1}"
LEFT = (f"{N['unswept']} thao tác của dòng 3 ({N['studio']} thao tác sản xuất studio và 1 route mới của kiểm kê ba), {N['unchecked']} trường `distribution.*`, bốn đường duyệt còn lại của dòng 2 (duyệt đơn giá, nhóm Studio, sản xuất studio, phân phối storyboard), "
        "các đường workforce còn lại của dòng 4 và dòng 7")
ORDER = (f"`AD-05`, từ lượt {N['next_run']}: dựng một lần đường ống cần run thật cho nhóm còn lại của dòng 3 ({N['studio']} thao tác sản xuất studio dưới `…/deliverables/<did>/studio/production/` và {N['unchecked']} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition`), "
         f"bốn đường duyệt còn lại của dòng 2 và các đường workforce còn lại của dòng 4 và dòng 7: đọc trước phép thử có sẵn của các route này; việc đã đo ở lượt {N['closed_run']}: fixture `commission_lab` của `tests/strategy_runtime_fixtures.py` dựng được một run thật có tài liệu đã duyệt trên PostgreSQL mà không gọi mô hình "
         f"(run không có commission), nên thử năm route sản xuất studio trên tài liệu của hai `commission_lab` (tenant này và tenant khác) trước khi tính đến ngân sách mô hình; nếu vẫn cần mô hình thì ghi ngân sách ở trường 9 trước khi gọi. "
         f"Dòng 8 hết phần thiếu từ lượt 51; dòng 9 có phép thử ở cấp SQL cho cả hai nhánh từ lượt {N['closed_run']}; dòng 1 và dòng 2 có phép thử cho phần ghi và duyệt còn thiếu không cần run thật từ lượt {N['run']}. Sau đó: đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao.")

# --- section 0 --------------------------------------------------------------------------------------------------------------
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: {WHAT}. Không sửa mã sản phẩm. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}. "
          "Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 53: ", "viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao."
head = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1 and head.count("(2) dựng một lần đường ống cần run thật") == 1, head[:200]
trust("| Việc kế |")
c.swap("| Việc kế |", "`$W/tmp/r52.py`", "`$W/tmp/r53.py`")
c.swap("| Việc kế |", "`$W/tmp/r52_matrix.py`", "`$W/tmp/r53_matrix.py`")
c.swap("| Việc kế |", head, ORDER)
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). {WHAT[0].upper() + WHAT[1:]}. Kiểm đột biến trên SQLite ({MUTATION}). "
          f"Không sửa mã sản phẩm. Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"hai tệp phép thử: SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s) |")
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
       f"chạy lại ở lượt {AT} ngày 12/12/2026 trên cây `{CODE}` (thêm {N['added_functions']} phép thử của {TEST2} và {TEST1}, không đổi tệp dưới `app/`): {N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
       f"{N['subtests']} subtest đạt ({d(N['seconds'])} s). So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là biến thể nhánh PostgreSQL của hai phép thử dùng fixture `api`, "
       f"bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({S['lab']['passed']} đạt cho hai tệp). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt 20:37 ngày 12/12/2026, cây `0b6dd1f`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày 12/12/2026, cây `{CODE}`;")
c.swap("| AD-05 |", "phần còn lại của dòng 3 đều cần đường ống cần run thật | IN_PROGRESS",
       f"phần còn lại của dòng 3 đều cần đường ống cần run thật; lượt {AT} ngày 12/12/2026: {WHAT}, đạt trên SQLite và PostgreSQL lab; còn {N['unswept']} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({N['studio']} thao tác sản xuất studio và 1 route mới của kiểm kê ba), "
       f"{N['unchecked']} trường chưa đối chiếu với phép thử ({N['unchecked']} trường `distribution.*` còn mở của route sửa storyboard); bốn đường duyệt còn lại của dòng 2 cần run thật; phần còn lại của dòng 3 đều cần đường ống cần run thật | IN_PROGRESS")
c.swap("| Chín dòng thiếu của ma trận", "dòng 1, 2, 4 và 7 mỗi dòng một phép thử cho đường chính;",
       f"dòng 1 và dòng 2 có phép thử cho đường chính và cho phần ghi và duyệt còn thiếu không cần run thật (lượt {AT} ngày 12/12/2026, lượt {N['run']}); dòng 4 và 7 mỗi dòng một phép thử cho đường chính;")
TAIL = "; trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026"
assert blocker.count(TAIL) == 1, blocker.count(TAIL)
c.swap("| Chín dòng thiếu của ma trận", TAIL,
       f", ghi tri thức giữa hai tenant và bốn đường duyệt khác của dòng 2 có phép thử ở lượt {N['run']} (lượt {AT}){TAIL}")
c.swap("| Kế tiếp |", "(các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant trước, rồi các đường còn lại của dòng 1, 4, 7; rồi 6 thao tác", "(6 thao tác")
c.swap("| Kế tiếp |", "bằng một đường ống cần run thật; rồi báo cáo đóng M3)", "bằng một đường ống cần run thật, cùng bốn đường duyệt còn lại của dòng 2 và các đường workforce còn lại của dòng 4 và dòng 7; rồi báo cáo đóng M3)")
c.pipe("| Kế tiếp |", f"Lượt {N['run']} ({AT}): dòng 2 có phép thử cho bốn đường duyệt khác trong {TEST2}, dòng 1 có phép thử cho ghi tri thức giữa hai tenant với thân hợp lệ trong {TEST1} (`{CODE}`)")


def brief(field, text):
    """Append to one field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: {WHAT}. Phạm vi: bốn đường duyệt đã thử là những đường không cần run thật; người duyệt của khách bị từ chối ở cả khách của chính mình, nên phép thử chứng minh không đường nào trong bốn đường này mở cho họ. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: dòng 1 và dòng 2 có phép thử cho phần ghi và duyệt còn thiếu không cần run thật; chưa đạt tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}.")
brief("11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {AT} và kết quả đột biến: {N['added_skipped']} biến thể nhánh PostgreSQL của hai phép thử mới (một trong tệp mới, một thêm vào tệp có sẵn) bỏ qua khi `AMC_TEST_PG` không đặt, đo riêng trên lab {S['lab']['passed']} đạt cho hai tệp ({d(S['lab']['seconds'])} s; SQLite {S['sqlite']['passed']} đạt, {d(S['sqlite']['seconds'])} s); {MUTATION}.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ `r53-mutation-action-role-2.json`, `r53-mutation-tenant-gate.json` và bản sao của `r53_matrix.py`, `r53.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-05 giữ IN_PROGRESS; lượt {N['next_run']} dựng đường ống run thật cho nhóm còn lại của dòng 3, bốn đường duyệt còn lại của dòng 2 và các đường workforce của dòng 4, dòng 7 (thử `commission_lab` trước), không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}); "
     "lab đang chạy, container mô hình không chạy.")
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, dựng một lần đường ống cần run thật cho nhóm còn lại của dòng 3, bốn đường duyệt còn lại của dòng 2 và các đường workforce còn lại của dòng 4 và dòng 7, theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. "
          f"Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}). Bắt đầu bằng: dòng «Việc kế», kiểm kê ba của dòng 3 (`$W/evidence/AD-05/body-id-routes-v3.json`), năm route sản xuất studio dưới `…/deliverables/<did>/studio/production/` và route `workforce/runs/<rid>/storyboard-edition`; "
          f"bước đầu là thử `commission_lab` của `tests/strategy_runtime_fixtures.py` (hai ngữ cảnh: tenant này và tenant khác, mẫu `tests/test_reviewer_qualification_scope.py`) cho năm route sản xuất studio; nếu route cần run có commission, run của `commission_lab` không có (đo ở lượt {N['closed_run']}). "
          f"Việc dang: {N['unswept']} thao tác của dòng 3 và {N['unchecked']} trường `distribution.*` chờ đường ống cần run thật; cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r53.py` là mẫu mới nhất cho lượt có phép thử (dùng thẳng lớp `Closing` của `run_close.py`, số lấy từ log; `$W/tmp/test_run_close.py` với tệp JSON vẫn dùng được); ma trận ghi bằng script riêng giữ CRLF (`$W/tmp/r53_matrix.py`); "
          f"chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; tham số đường dẫn viết dạng `<role>`; trước khi viết phép thử cho một route, đọc một phép thử có sẵn gọi route đó với thân hợp lệ (đường dẫn và dạng thân: lượt {N['run']} mất ba lần chạy: đường dẫn mục tiêu công ty không có đoạn nhãn hiệu, trường `subject` của mục tiêu là một mã 36 ký tự, và một đối chứng tạo bản mới làm hỏng số thứ tự của một quyết định đang chờ); "
          f"đột biến: `$W/tmp/code_mutate.py` chỉ chạy SQLite và mỏ neo của nó là dòng `def` của hàm, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG`; còn xanh thì ghi «lớp khác giữ», không bỏ thêm lớp, không viết thăm dò mới; chạy trước bộ mặc định. "
          f"Khi phép thử tự ghi vào bảng có RLS thì khẳng định số dòng bị đổi và lấy tenant của dòng bị ghi cho bối cảnh phiên. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. "
          f"Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")

# --- the archive -------------------------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | `AD-05` giữ IN_PROGRESS. {WHAT[0].upper() + WHAT[1:]}, đạt trên SQLite và PostgreSQL lab. Kiểm đột biến trên SQLite ({MUTATION}). "
          f"Không sửa mã sản phẩm. Không gọi mô hình (container mô hình không chạy). | `{CODE}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"hai tệp phép thử: SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: dựng đường ống run thật cho nhóm còn lại của dòng 3, bốn đường duyệt còn lại của dòng 2 và các đường workforce của dòng 4, 7, không mở đầu bằng review |")
RED_RUNS = c.fact(red_runs=S["red"]["failed"] + S["red_first"]["failed"])
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày 12/12/2026 | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. Hai tệp phép thử SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), "
          f"với `AMC_TEST_PG=1` trên lab: {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); {N['mutation_runs']} lần chạy đột biến trên SQLite: {RED_RUNS['red_runs']} lần đỏ đúng chỗ (một lần trong đó trên bản trước của phép thử), {S['green']['passed']} lần còn xanh |")
assert "before: 0" in (W / "logs" / "AD-05ah-model-before.txt").read_text(encoding="utf-8")
print(c.write())
