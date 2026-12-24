"""Run 55: matrix row 3 on the three `distribution.*` fields of the storyboard-edition route and on the `visit_id` of the Landing form
with an unknown id (tests/test_storyboard_distribution.py). Every number comes from the test logs, the mutation logs, the default-suite
log or the ledger row it replaces.
Usage: r55.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
CODE, PREFIX = "338f7d8", "AD-05aj"
c = Closing(repo, W, DRY, "r55")
T = c.clock()
AT = T["at"]


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


D = c.pytest_log("AD-05aj-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
assert D["xfail"] == 0, D
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
S = c.fact(lab=log("AD-05aj-lab.log"), sqlite=log("AD-05aj-sqlite.log"), first=log("AD-05aj-lab-try1.log"), second=log("AD-05aj-lab-try2.log"), third=log("AD-05aj-lab-try3.log"),
           file=log("AD-05aj-mutation-storyboard-check.log"), probe=log("AD-05aj-mutation-storyboard-memory-3.log"), probe1=log("AD-05aj-mutation-storyboard-memory.log"),
           probe2=log("AD-05aj-mutation-storyboard-memory-2.log"))
assert D["exit"] == 0 and D["skipped"] == 396 and D["passed"] == 691 and D["subtests"] == 43, D
assert (S["lab"]["passed"], S["lab"]["skipped"], S["sqlite"]["passed"], S["sqlite"]["skipped"]) == (3, 0, 0, 3), S
assert (S["first"]["failed"], S["second"]["failed"], S["third"]["passed"], S["file"]["failed"], S["probe"]["failed"], S["probe1"]["failed"], S["probe1"]["passed"], S["probe2"]["failed"]) == (1, 1, 1, 1, 1, 1, 1, 1), S
RED = "assert [412, 404, 404, 404, 404, 404] == [404, 404, 404, 404, 404, 404]"
for name, needle in (("AD-05aj-mutation-storyboard-check.out", "reverted: True"), ("AD-05aj-mutation-storyboard-check.log", "Storyboard release differs from the installed capability"),
                     ("AD-05aj-mutation-storyboard-memory-3.log", RED), ("AD-05aj-mutation-storyboard-memory-3.log", "Distribution does not cite the baseline revision under review"),
                     ("AD-05aj-mutation-storyboard-memory-2.log", "object has no attribute 'value'"), ("AD-05aj-mutation-storyboard-memory.log", "1 failed, 1 passed")):
    assert needle in c.log(name), (name, needle)
assert RED in (W / "tmp" / "r55-probe-trace-3.txt").read_text(encoding="utf-8")
assert "before: 0" in (W / "logs" / "AD-05aj-model-before.txt").read_text(encoding="utf-8")
TESTFILE = "`tests/test_storyboard_distribution.py`"
TEST = TESTFILE + "::test_storyboard_edition_names_only_its_own_distribution"
assert "def test_storyboard_edition_names_only_its_own_distribution(" in (repo / "tests/test_storyboard_distribution.py").read_text(encoding="utf-8")
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày 12/12/2026 trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_code=old.group(2))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
N = c.fact(
    run=55, next_run=56, review7_run=58, next_review_no=7, review_no=6, refused=404, conflict=409, second_layer=412, validation=422, fields=3,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(3)), old_passed=int(old.group(4)), old_skipped=int(old.group(5)), old_subtests=int(old.group(6)),
    added_passed=passed - int(old.group(4)), added_skipped=skipped - int(old.group(5)), added_collected=collected - int(old.group(3)),
    added_functions=1, prefix=PREFIX, code=CODE, tools=[53, 54, 55], closed_run=54, probe_runs=3, probe_red=1, probe_broken=2, file_runs=1,
)
# One new test with a lab arm only: one more skipped variant on SQLite, so one more collected.
assert (N["passed"], N["skipped"], N["added_passed"], N["added_skipped"]) == (691, 396, 0, 1) and N["added_collected"] == 1, N
assert N["collected"] == N["old_collected"] + N["added_collected"], N
assert N["old_collected"] == 1086 and N["old_passed"] == 691 and N["old_skipped"] == 395, N
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
N.update(c.fact(unswept=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 1, unchecked=int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1))))
assert (N["unswept"], N["unchecked"]) == (2, 4), N
reconciled = json.loads((W / "evidence" / "AD-05" / "row3-studio-reconciliation.json").read_text(encoding="utf-8"))
opened = [o for o in reconciled["operations"] if o["status"] == "open"]
left = [o for o in opened if not all(field.startswith("distribution.") for field in o["open_fields"])]
assert len(opened) == 2 and len(left) == 1 and left[0]["open_fields"] == ["visit_id"], [o["open_fields"] for o in opened]
NEW = c.fact(tested=R3["tested_routes"] + 1, reason=R3["reason_routes"], all=R3["row3_routes"], unswept=N["unswept"] - 1, unchecked=sum(len(o["open_fields"]) for o in left),
             noid=sum(o["status"] == "no_identifier_in_body" for o in reconciled["operations"]))
assert (NEW["tested"], NEW["reason"], NEW["all"], NEW["unswept"], NEW["unchecked"], NEW["noid"]) == (32, 5, 39, 1, 1, 3), NEW
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [54, 54, 0, 12, 4, 21], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05aj-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation("AD-05aj-automation-check.log")["app"]
c.tally_folded()
H = c.head()
# The backup still holds the previous records commit, the parent of the test commit; it is rewritten after this run's records commit.
parent = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD^"], capture_output=True, text=True).stdout.strip()
assert H["head"] == CODE and H["backup"] == parent, (H, parent)
c.fact(rows=[1, 2, 3, 4, 6, 7, 8, 9], review8=8, g=[7, 8, 9], m=[1, 2, 3], closed_runs=[50, 51, 52, 53])


def d(value):
    """Seconds with a decimal comma; the shared library hands the suite seconds over as a string."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 55 → «năm mươi lăm»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(values[3])) == ("năm mươi lăm", "mười hai"), (words(N["run"]), words(values[3]))


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


REFUSED = f"{N['refused']}, {N['refused']}, {N['refused']}, {N['refused']}, {N['refused']}"
WHAT = (f"dòng 3 có phép thử cho {N['fields']} trường `distribution.*` của route sửa storyboard trong {TEST} (`{CODE}`), trên PostgreSQL lab: storyboard của khách kia trong cùng tenant (cùng chủ agency) gửi Landing và phân phối của run này thì nhận {N['refused']}; "
        f"storyboard của chính run gửi mã tài liệu của scope khác, hoặc mã gói Landing, mã phân phối không tồn tại (đúng dạng mã thật) thì nhận {N['refused']}; người của tenant khác và người của khách kia gửi khối đúng của run này thì nhận {N['refused']}; "
        f"đối chứng: khối của chính run vẫn được chấp nhận với số revision đúng trước mọi lần từ chối; cùng phép thử: biểu mẫu Landing của phân phối với `visit_id` không tồn tại nhận {N['conflict']}")
MUTATION = (f"{N['file_runs']} lần chạy bằng tệp, đã hoàn nguyên (`app/workforce.py`: bỏ lệnh {N['refused']} khi phân phối không thuộc storyboard của route): phép thử đỏ sai chỗ ({d(S['file']['seconds'])} s: «Storyboard release differs from the installed capability»; đổi tệp dưới `app/` làm gãy fixture `pool`), "
            f"nên {N['probe_runs']} lần chạy trong bộ nhớ bằng thăm dò `$W/tmp/r55_probe_mutation.py` (thay hàm mà route gọi): phép thử đỏ đúng ở dòng khẳng định từ chối ({d(S['probe']['seconds'])} s: `[{N['second_layer']}, {REFUSED}]` thay cho sáu {N['refused']}; trường «storyboard của khách kia» nhận {N['second_layer']} từ lớp kế tiếp, không gì được ghi), "
            f"{N['probe_broken']} lần đầu lỗi của thăm dò (lần đầu cũng cho thấy chính phép thử đạt trong tiến trình thăm dò: {S['probe1']['passed']} đạt và {S['probe1']['failed']} lỗi, {d(S['probe1']['seconds'])} s)")
SLIPS = (f"hai lần chạy đầu của phép thử trên lab đỏ vì gửi mã không tồn tại sai dạng ({N['validation']} của phép duyệt thân yêu cầu; lần thứ hai chạy trước khi bản sửa được áp dụng), lần thứ ba đạt ({d(S['third']['seconds'])} s)")
LEFT = (f"{NEW['unswept']} thao tác của dòng 3 (gửi biểu mẫu Landing với `visit_id` thật của scope khác), bốn đường duyệt còn lại của dòng 2 (duyệt đơn giá, nhóm Studio, sản xuất studio, phân phối storyboard), "
        "các đường workforce còn lại của dòng 4 và dòng 7")
ORDER = (f"`AD-05`, từ lượt {N['next_run']}: viết phép thử còn lại của dòng 3 trên lab với fixture `pool` (mô hình giả, không cần ngân sách mô hình): `visit_id` thật của một gói Landing của khách khác trong cùng tenant hoặc của tenant khác ở route gửi biểu mẫu Landing "
         f"`…/deliverables/<did>/studio/production/<pid>/submissions` (mã không tồn tại đã đo ở lượt {N['run']}: {N['conflict']}; theo mã, phiên được tra trong sự kiện của campaign trong `intake` của `app/production_studios.py`, nên cần một Landing có lượt truy cập ở scope khác: "
         f"dựng Landing thứ hai bằng `approved_destination` của {TESTFILE}, chưa kiểm việc publish registry và kích hoạt chính sách lần thứ hai trong cùng tenant có trùng không; thế giới có sẵn qua `run_connected_distribution(lab, 2, handles=…)`). "
         f"Rồi bốn đường duyệt còn lại của dòng 2 và các đường workforce còn lại của dòng 4 và dòng 7 (thử `pool` trước; nếu vẫn cần mô hình thì ghi ngân sách ở trường 9 trước khi gọi). "
         f"Đột biến cho hành trình dùng `pool` thì trong bộ nhớ bằng thăm dò, vì đột biến bằng tệp dưới `app/` làm gãy fixture (đo ở lượt {N['run']}). Dòng 8 hết phần thiếu từ lượt 51; dòng 9 có phép thử ở cấp SQL cho cả hai nhánh từ lượt 52; "
         f"dòng 1 và dòng 2 có phép thử cho phần ghi và duyệt còn thiếu không cần run thật từ lượt 53. Sau đó: đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao.")

# --- section 0 --------------------------------------------------------------------------------------------------------------
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: {WHAT}. Không sửa mã sản phẩm. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: còn {LEFT}. "
          "Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 55: ", "viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao."
head = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1 and head.count("viết hai phép thử còn lại của dòng 3 trên lab với fixture `pool`") == 1, head[:200]
trust("| Việc kế |")
c.swap("| Việc kế |", head, ORDER)
c.swap("| Việc kế |", "(mẫu mới nhất `$W/tmp/r53.py` cho lượt có phép thử,", f"(mẫu mới nhất `$W/tmp/r{N['run']}.py` cho lượt có phép thử,")
c.swap("| Việc kế |", f"giữ CRLF như `$W/tmp/r{N['tools'][1]}_matrix.py`)", f"giữ CRLF như `$W/tmp/r{N['run']}_matrix.py`)")
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). {WHAT[0].upper() + WHAT[1:]}. Kiểm đột biến trên lab ({MUTATION}). "
          f"Không sửa mã sản phẩm. Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"tệp phép thử: SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s) |")
trust("| Lịch |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 12/12/2026 lúc {APP['checked']}). Ứng dụng báo `enabled` {APP['enabled']}, trạng thái `{APP['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 19:40 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt 19:40 ngày 12/12/2026")
c.items(55, 13)
# The floor row holds one head sentence, one comparison with the floor before it and the closing sentence; all three belong to the latest run.
KEEP = "Lý do ghi ở trường 11 của phiếu AD-05."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
assert floor_row[old.start():second].count("So với sàn trước đó") == 1, floor_row[old.start():second]
span = floor_row[old.start():second]
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày 12/12/2026 trên cây `{CODE}` (thêm {N['added_functions']} phép thử của {TESTFILE}, không đổi tệp dưới `app/`): {N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
       f"{N['subtests']} subtest đạt ({d(N['seconds'])} s). So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là phép thử chỉ có nhánh PostgreSQL lab (hành trình cần lab), "
       f"bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({S['lab']['passed']} đạt cho tệp). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày 12/12/2026, cây `{old.group(2)}`;",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày 12/12/2026, cây `{CODE}`;")
c.tail("| AD-05 |", "| IN_PROGRESS",
       f"; lượt {AT} ngày 12/12/2026: {WHAT}; sau lượt này dòng 3 còn {NEW['unswept']} thao tác thiếu phép thử đủ cho trường mã trong thân (gửi biểu mẫu Landing với `visit_id` thật của scope khác) và {NEW['unchecked']} trường chưa từng đối chiếu với phép thử bằng bản ghi thật | IN_PROGRESS")
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
A, B = "dòng 3 có phép thử cho ", "trường chưa từng đối chiếu với phép thử;"
OLD_NUMBERS = blocker[blocker.index(A):blocker.index(B) + len(B)]
assert OLD_NUMBERS.count("(") == 1 and OLD_NUMBERS.count(")") == 1, OLD_NUMBERS
c.swap("| Chín dòng thiếu của ma trận", OLD_NUMBERS,
       f"{A}{NEW['tested']} trên {NEW['all']} thao tác nhận mã từ thân, {NEW['reason']} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items` và {NEW['noid']} thao tác sản xuất studio không có trường chọn bản ghi ở scope khác trong thân), "
       f"một không áp dụng, {NEW['unswept']} chưa có phép thử âm đủ cho trường mã trong thân ghi trong ma trận, và {NEW['unchecked']} {B[:len(B) - 1]} bằng bản ghi thật của scope khác;")
TAIL = "; trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026"
assert blocker.count(TAIL) == 1, blocker.count(TAIL)
c.swap("| Chín dòng thiếu của ma trận", TAIL, f", {N['fields']} trường `distribution.*` của route sửa storyboard có phép thử ở lượt {N['run']} (lượt {AT}){TAIL}")
nxt = c.rows[c._line("| Kế tiếp |")]
C = "cùng bốn đường duyệt còn lại của dòng 2"
OLD_NEXT = nxt[nxt.index(f"({N['unswept']} thao tác của dòng 3 chưa có phép thử"):nxt.index(C)]
assert nxt.count(OLD_NEXT) == 1 and OLD_NEXT.endswith(", ") and "bằng một đường ống cần run thật" not in OLD_NEXT, OLD_NEXT
c.swap("| Kế tiếp |", OLD_NEXT,
       f"({NEW['unswept']} thao tác của dòng 3 chưa có phép thử âm đủ cho trường mã trong thân và {NEW['unchecked']} trường mã chưa đối chiếu với phép thử bằng bản ghi thật, viết được trên lab với fixture `pool` và mô hình giả, ")
c.pipe("| Kế tiếp |", f"Lượt {N['run']} ({AT}): dòng 3 có phép thử cho {N['fields']} trường `distribution.*` của route sửa storyboard trong {TEST} (`{CODE}`)")


def brief(field, text):
    """Append to one field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: {WHAT}. Phạm vi: khối của khách kia trong cùng tenant, chưa có khối của tenant khác; `visit_id` mới đo với mã không tồn tại, chưa đo với bản ghi thật của scope khác. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: dòng 3 có phép thử cho {N['fields']} trường `distribution.*` của route sửa storyboard; chưa đạt tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}.")
brief("11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {AT}: {N['added_skipped']} phép thử mới chỉ có nhánh PostgreSQL lab (hành trình cần lab), bỏ qua khi `AMC_TEST_PG` không đặt, đo riêng trên lab {S['lab']['passed']} đạt cho tệp ({d(S['lab']['seconds'])} s; SQLite {S['sqlite']['skipped']} bỏ qua, {d(S['sqlite']['seconds'])} s); {MUTATION}; {SLIPS}.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ `r55-mutation-storyboard-check.json`, `r55-probe-trace-3.txt` và bản sao của `r55_probe_mutation.py`, `r{N['run']}_matrix.py`, `r{N['run']}.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-05 giữ IN_PROGRESS; lượt {N['next_run']} viết phép thử còn lại của dòng 3 (`visit_id` thật của scope khác ở route gửi biểu mẫu Landing) trên lab với fixture `pool`, rồi bốn đường duyệt còn lại của dòng 2 và các đường workforce của dòng 4, dòng 7, "
     f"không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}); lab đang chạy, container mô hình không chạy.")
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, viết phép thử còn lại của dòng 3 trên lab với fixture `pool` (mô hình giả, không cần ngân sách mô hình), rồi bốn đường duyệt còn lại của dòng 2 và các đường workforce còn lại của dòng 4 và dòng 7, "
          f"theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}). Bắt đầu bằng: dòng «Việc kế», phép thử {TEST} của lượt {N['run']} (thế giới có sẵn: `run_connected_distribution(lab, 2, handles=…)` trao thế giới khi phân phối đã kết nối còn trỏ revision hiện tại) "
          f"và `$W/evidence/AD-05/row3-studio-reconciliation.json`; việc còn lại của dòng 3 là `visit_id` thật của scope khác ở route gửi biểu mẫu Landing `…/deliverables/<did>/studio/production/<pid>/submissions` (cần một Landing có lượt truy cập ở scope khác). "
          f"Việc dang: {NEW['unswept']} thao tác của dòng 3 và {NEW['unchecked']} trường chưa đối chiếu với phép thử bằng bản ghi thật; cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r{N['run']}.py` là mẫu mới nhất cho lượt có phép thử (dùng thẳng lớp `Closing` của `run_close.py`, số lấy từ log; "
          f"`$W/tmp/test_run_close.py` với tệp JSON vẫn dùng được), `$W/tmp/r{N['tools'][1]}.py` cho lượt chỉ ghi chép (không đổi mã thì không chạy lại bộ mặc định, sàn giữ nguyên); ma trận ghi bằng script riêng giữ CRLF (`$W/tmp/r{N['run']}_matrix.py`); "
          f"chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; tham số đường dẫn viết dạng `<role>`; trước khi viết phép thử cho một route, đọc một phép thử có sẵn gọi route đó với thân hợp lệ; "
          f"mã định danh trong thân phải đúng dạng của mã thật mới tới được phép tra (lượt {N['run']}: hai lần đỏ vì {N['validation']} của phép duyệt thân yêu cầu); sửa tệp xong thì đọc kết quả sửa rồi mới chạy, không nối lệnh chạy sau lệnh sửa chưa kiểm (lượt {N['run']}: một lần chạy lab thừa); "
          f"đột biến cho hành trình dùng fixture `pool` (cần fingerprint runtime) thì trong bộ nhớ bằng thăm dò `$W/tmp/r{N['run']}_probe_mutation.py` (thay hàm mà route gọi qua `dependant.call`; route nằm trong nhóm router nên tìm bằng `_iter_routes_with_context` của `fastapi.routing`), "
          f"vì đột biến bằng tệp dưới `app/` làm fixture gãy trước yêu cầu đầu (đo ở lượt {N['run']}); `$W/tmp/code_mutate.py` chỉ chạy SQLite và mỏ neo của nó là dòng `def` của hàm, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG`; còn xanh thì ghi «lớp khác giữ», không bỏ thêm lớp, không viết thăm dò mới; chạy trước bộ mặc định. "
          f"Khi phép thử tự ghi vào bảng có RLS thì khẳng định số dòng bị đổi và lấy tenant của dòng bị ghi cho bối cảnh phiên. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. "
          f"Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. "
          f"Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")

# --- the archive -------------------------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | `AD-05` giữ IN_PROGRESS. {WHAT[0].upper() + WHAT[1:]}. Kiểm đột biến trên lab ({MUTATION}). "
          f"Không sửa mã sản phẩm. Không gọi mô hình (container mô hình không chạy). | `{CODE}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
          f"tệp phép thử: SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), lab {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: viết phép thử còn lại của dòng 3 (`visit_id` thật của scope khác ở route gửi biểu mẫu Landing) trên lab với fixture `pool`, rồi bốn đường duyệt còn lại của dòng 2 và các đường workforce của dòng 4, 7, không mở đầu bằng review |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày 12/12/2026 | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. Tệp phép thử SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({d(S['sqlite']['seconds'])} s), "
          f"với `AMC_TEST_PG=1` trên lab: {S['lab']['passed']} đạt ({d(S['lab']['seconds'])} s); đột biến trên lab: {N['file_runs']} lần bằng tệp đỏ sai chỗ (đã hoàn nguyên), {N['probe_runs']} lần thăm dò trong bộ nhớ: {N['probe_red']} lần đỏ đúng chỗ, {N['probe_broken']} lần lỗi của thăm dò |")
c.lesson(f"Sửa tệp phép thử xong thì đọc kết quả của lần sửa rồi mới chạy, không nối lệnh chạy sau lệnh sửa chưa kiểm: lượt {N['run']} tốn một lần chạy lab thừa vì lệnh sửa không áp dụng (tệp đổi sau lần đọc). "
         f"Và khi phép thử đỏ ở phép duyệt thân yêu cầu ({N['validation']}), sửa dạng mã rồi mới tính là đã đối chiếu với khả năng từ chối.")
print(c.write())
