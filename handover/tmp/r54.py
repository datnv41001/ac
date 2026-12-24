"""Run 54: no new test and no code change. The six operations of matrix row 3 that the ledger still called untested are reconciled
against the tests the repository already has, and the record corrects an assumption held since run 50 (the pool fixture needs no
model). Every number comes from the reconciliation file, the three test logs of this run or the ledger row it replaces.
Usage: r54.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
CODE, PREFIX = "05dc4a7", "AD-05ai"
c = Closing(repo, W, DRY, "r54")
T = c.clock()
AT = T["at"]


def pytest(name, tree=None):
    """The shared library's reading of one pytest log, plus the failed count it does not read and the seconds with a decimal comma."""
    got = dict(c.pytest_log(name, tree=tree)["pytest"])
    got["failed"] = int((re.search(r"(\d+) failed", got["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
    got["seconds_text"] = c.fact(seconds_text=got["seconds"].replace(".", ","))["seconds_text"]
    return got


S = dict(sqlite=pytest("AD-05ai-existing-sqlite.log", tree=CODE), board=pytest("AD-05ai-existing-lab.log"),
         prod_lab=pytest("AD-05ai-existing-production-lab.log", tree=CODE))
assert (S["sqlite"]["passed"], S["sqlite"]["skipped"], S["sqlite"]["failed"], S["sqlite"]["exit"]) == (4, 3, 0, 0), S["sqlite"]
assert (S["board"]["passed"], S["board"]["skipped"], S["board"]["failed"], S["board"]["exit"]) == (2, 0, 0, 0), S["board"]
assert (S["prod_lab"]["passed"], S["prod_lab"]["skipped"], S["prod_lab"]["failed"], S["prod_lab"]["exit"]) == (5, 0, 2, 1), S["prod_lab"]
prod_text = c.log("AD-05ai-existing-production-lab.log")
AD44 = "RuntimeError: Apply the PostgreSQL schema migrations before starting the API"
assert prod_text.count(AD44) == S["prod_lab"]["failed"] and prod_text.count("tests\\intake_previous_api.py:45: in previous_api") == S["prod_lab"]["failed"]
assert "test_restricted_production[False]" in prod_text and "test_predecessor_can_still_serve_approved_v1" in prod_text
DATA = json.loads((W / "evidence" / "AD-05" / "row3-studio-reconciliation.json").read_text(encoding="utf-8"))
assert DATA["read_at_commit"] == CODE and DATA["pool_fixture_answers_with"]["call_model"]["calls_a_server"] is False, DATA["read_at_commit"]
STATUS = Counter(o["status"] for o in DATA["operations"])
assert STATUS == {"no_identifier_in_body": 3, "covered_by_existing_test": 1, "open": 2}, STATUS
assert list(DATA["runs_of_this_run"].values()) == [S["sqlite"]["line"], S["board"]["line"], S["prod_lab"]["line"]], DATA["runs_of_this_run"]
MC = c.model_calls("AD-05ai-model-before.txt", "AD-05ai-model-after.txt")
assert MC["calls"] == {"before": 0, "after": 0, "used": 0}, MC
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày 12/12/2026 trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
FLOOR = c.fact(floor_at=old.group(1), floor_code=old.group(2), floor=[int(old.group(k)) for k in (3, 4, 5, 6)], floor_seconds=old.group(7))
assert FLOOR["floor"] == [1086, 691, 395, 43] and FLOOR["floor_code"] == "3ccffe8", FLOOR
N = c.fact(run=54, next_run=55, review7_run=58, next_review_no=7, review_no=6, refused=404, release=2, prefix=PREFIX, code=CODE, rows=[1, 2, 3, 4, 6, 7, 8, 9],
           old_runs=[50, 51, 52, 53], tools=[53, 54], closed_run=53, ad44="AD-44")
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
R3 = c.fact(**dict(zip(("tested_routes", "row3_routes", "reason_routes"), map(int, re.search(
    r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker).groups()))))
N.update(c.fact(unswept=R3["row3_routes"] - R3["tested_routes"] - R3["reason_routes"] - 1, unchecked=int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1))))
assert (N["unswept"], N["unchecked"]) == (6, 3), N
no_id, covered, opened = STATUS["no_identifier_in_body"], STATUS["covered_by_existing_test"], STATUS["open"]
visit_fields = sum(1 for o in DATA["operations"] if o["status"] == "open" for field in o["open_fields"] if not field.startswith("distribution."))
NEW = c.fact(tested=R3["tested_routes"] + covered, reason=R3["reason_routes"] + no_id, all=R3["row3_routes"], noid=no_id, covered=covered, opened=opened,
             unswept=R3["row3_routes"] - R3["tested_routes"] - covered - R3["reason_routes"] - no_id - 1, unchecked=N["unchecked"] + visit_fields)
assert (NEW["tested"], NEW["reason"], NEW["all"], NEW["unswept"], NEW["unchecked"], NEW["noid"], NEW["covered"], NEW["opened"]) == (31, 5, 39, 2, 4, 3, 1, 2), NEW
assert NEW["unswept"] == opened and NEW["all"] - NEW["tested"] - NEW["reason"] - 1 == NEW["unswept"]
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [53, 53, 0, 12, 3, 20], values
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / "AD-05ai-lock.txt").read_text(encoding="utf-8")).group(1)
APP = c.automation("AD-05ai-automation-check.log")["app"]
c.tally_folded()
H = c.head()
# No test commit in this run: the backup still holds the records commit of run 53, which is HEAD.
assert H["head"] == CODE and H["backup"] == CODE, H


def words(value):
    """A count in words, lower case (12 → «mười hai», 54 → «năm mươi bốn»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else units[value % 10]
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


assert (words(N["run"]), words(values[3])) == ("năm mươi bốn", "mười hai"), (words(N["run"]), words(values[3]))


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


PROD, BOARD, RECONCILE = "`tests/test_production_studios.py`", "`tests/test_storyboard_distribution.py`", "`$W/tmp/r54_reconcile.py`"
FOUND = (f"{NEW['noid']} thao tác sản xuất studio (tạo gói, duyệt gói, ghi lượt truy cập) không có trường nào trong thân chọn bản ghi ở scope khác, đóng bằng lý do; "
         f"{NEW['covered']} thao tác (gắn tài liệu storyboard vào gói Landing) đã có phép thử âm có sẵn ({BOARD}::test_connected_distribution, fixture `pool`)")
OPEN = (f"{NEW['unswept']} thao tác thiếu phép thử cho trường mã trong thân (gửi biểu mẫu Landing với `visit_id` của gói Landing khác hoặc của tenant khác; sửa storyboard với ba trường `distribution.*` của Landing hoặc phân phối khác)")
DISCOVERY = "phát hiện là fixture `pool` không cần mô hình (`call_model` của `tests/test_workforce.py` là mô hình giả), nên hai phép thử còn lại của dòng 3 viết được trên lab mà không cần ngân sách mô hình"
RERUN = (f"chạy lại ba tệp phép thử có sẵn trên cây `{CODE}`: {PROD} trên SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({S['sqlite']['seconds_text']} s) và trên lab "
         f"{S['prod_lab']['passed']} đạt, {S['prod_lab']['failed']} lỗi thuộc {N['ad44']} ({S['prod_lab']['seconds_text']} s); {BOARD} trên lab {S['board']['passed']} đạt ({S['board']['seconds_text']} s)")
WHAT = f"đối chiếu sáu thao tác còn lại của dòng 3 với các phép thử có sẵn trong repo bằng script {RECONCILE} (kết quả ở `$W/evidence/AD-05/row3-studio-reconciliation.json`): {FOUND}; {OPEN}. {DISCOVERY}; {RERUN}"
LEFT = (f"còn {OPEN}, bốn đường duyệt còn lại của dòng 2 (duyệt đơn giá, nhóm Studio, sản xuất studio, phân phối storyboard), các đường workforce còn lại của dòng 4 và dòng 7")
ORDER = (f"`AD-05`, từ lượt {N['next_run']}: viết hai phép thử còn lại của dòng 3 trên lab với fixture `pool` của `tests/test_registry.py` và mô hình giả (không cần ngân sách mô hình; đã đo ở lượt {N['run']}: "
         f"{BOARD} chạy đạt khi container mô hình không chạy): (1) `visit_id` của một gói Landing khác hoặc của tenant khác ở route gửi biểu mẫu Landing `…/deliverables/<did>/studio/production/<pid>/submissions` "
         f"(phép thử có sẵn {PROD}::test_scoped_production chỉ có nhánh SQLite; đọc một phép thử dùng `pool` để viết nhánh lab); (2) ba trường `distribution.*` của Landing hoặc phân phối khác ở route `workforce/runs/<rid>/storyboard-edition` "
         f"(mẫu {BOARD}::run_connected_distribution: khách khác trong tenant, người của tenant khác, case khác khi phát hành {N['release']}). Rồi bốn đường duyệt còn lại của dòng 2 và các đường workforce còn lại của dòng 4 và dòng 7 "
         f"(thử với fixture `pool` trước khi tính đến ngân sách mô hình; nếu vẫn cần mô hình thì ghi ngân sách ở trường 9 trước khi gọi). Dòng 8 hết phần thiếu từ lượt 51; dòng 9 có phép thử ở cấp SQL cho cả hai nhánh từ lượt 52; "
         f"dòng 1 và dòng 2 có phép thử cho phần ghi và duyệt còn thiếu không cần run thật từ lượt 53. Sau đó: đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao.")
AFTER = (f"sau đối chiếu: dòng 3 có phép thử cho {NEW['tested']} trên {NEW['all']} thao tác nhận mã từ thân, {NEW['reason']} thao tác đóng bằng lý do, một không áp dụng, còn {NEW['unswept']} thao tác thiếu phép thử cho trường mã trong thân "
         f"và {NEW['unchecked']} trường chưa đối chiếu với phép thử, viết được trên lab với fixture `pool` không cần mô hình")

# --- section 0 --------------------------------------------------------------------------------------------------------------
trust("| Hạng mục đang làm |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: {WHAT}. Không sửa mã sản phẩm, không viết phép thử mới. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}. "
          "Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
plan = c.rows[c._line("| Việc kế |")]
START, END = "`AD-05`, từ lượt 54: ", "viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao."
head = plan[plan.index(START):plan.index(END) + len(END)]
assert plan.count(head) == 1 and plan.count(START) == 1 and head.count("dựng một lần đường ống cần run thật") == 1, head[:200]
trust("| Việc kế |")
c.swap("| Việc kế |", head, ORDER)
c.swap("| Việc kế |", "(mẫu mới nhất `$W/tmp/r53.py`: số lấy từ log,", f"(mẫu mới nhất `$W/tmp/r53.py` cho lượt có phép thử, `$W/tmp/r{N['run']}.py` cho lượt chỉ ghi chép: số lấy từ log,")
c.swap("| Việc kế |", f"giữ CRLF như `$W/tmp/r{N['tools'][0]}_matrix.py`)", f"giữ CRLF như `$W/tmp/r{N['tools'][1]}_matrix.py`)")
trust("| Lượt trước |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {AT}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này; gọi mô hình trước {MC['calls']['before']} và sau {MC['calls']['after']}). "
          f"{WHAT[0].upper() + WHAT[1:]}. Không sửa mã sản phẩm, không viết phép thử mới, không chạy lại bộ mặc định vì không đổi mã (sàn giữ của lượt {N['closed_run']}: {FLOOR['floor'][0]} thu thập, {FLOOR['floor'][1]} đạt, "
          f"{FLOOR['floor'][2]} bỏ qua, {FLOOR['floor'][3]} subtest đạt trên cây `{FLOOR['floor_code']}`) |")
trust("| Lịch |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 12/12/2026 lúc {APP['checked']}). Ứng dụng báo `enabled` {APP['enabled']}, trạng thái `{APP['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt 19:40 ngày 12/12/2026 (lần thứ {N['review_no']}), lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026 |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, f"Sau review quản trị lần thứ {N['review_no']}; review gần nhất ở đầu lượt 19:40 ngày 12/12/2026")
c.items(55, 13)
c.swap("| AD-05 |", f"phần còn lại của dòng 3 đều cần đường ống cần run thật; lượt {FLOOR['floor_at']} ngày 12/12/2026: dòng 2 có phép thử",
       f"lúc đó phần còn lại của dòng 3 được coi là cần đường ống run thật (sửa ở lượt {AT}); lượt {FLOOR['floor_at']} ngày 12/12/2026: dòng 2 có phép thử")
row = c.rows[c._line("| AD-05 |")].rstrip()
OLD_TAIL = row[:-1].rstrip()[row[:-1].rstrip().rindex("bốn đường duyệt còn lại của dòng 2 cần run thật;"):]
assert OLD_TAIL.endswith("| IN_PROGRESS") and OLD_TAIL.count("|") == 1, OLD_TAIL
c.tail("| AD-05 |", OLD_TAIL, f"bốn đường duyệt còn lại của dòng 2 cần run thật hoặc fixture ủy thác; lượt {AT} ngày 12/12/2026: {FOUND}; {DISCOVERY}; {AFTER} | IN_PROGRESS")
blocker = c.rows[c._line("| Chín dòng thiếu của ma trận")]
A, B = "dòng 3 có phép thử cho ", "trường chưa từng đối chiếu với phép thử;"
OLD_NUMBERS = blocker[blocker.index(A):blocker.index(B) + len(B)]
assert OLD_NUMBERS.count("(") == 1 and OLD_NUMBERS.count(")") == 1, OLD_NUMBERS
c.swap("| Chín dòng thiếu của ma trận", OLD_NUMBERS,
       f"{A}{NEW['tested']} trên {NEW['all']} thao tác nhận mã từ thân, {NEW['reason']} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items` và {NEW['noid']} thao tác sản xuất studio không có trường chọn bản ghi ở scope khác trong thân), "
       f"một không áp dụng, {NEW['unswept']} chưa có phép thử âm cho trường mã trong thân ghi trong ma trận, và {NEW['unchecked']} {B}")
TAIL = "; trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026"
assert blocker.count(TAIL) == 1, blocker.count(TAIL)
c.swap("| Chín dòng thiếu của ma trận", TAIL, f", số của dòng 3 và phát hiện fixture `pool` không cần mô hình ở lượt {N['run']} (lượt {AT}){TAIL}")
nxt = c.rows[c._line("| Kế tiếp |")]
C = f"cùng bốn đường duyệt còn lại của dòng 2"
OLD_NEXT = nxt[nxt.index(f"({N['unswept']} thao tác của dòng 3 chưa có phép thử"):nxt.index(C)]
assert nxt.count(OLD_NEXT) == 1 and OLD_NEXT.endswith(", ") and "bằng một đường ống cần run thật" in OLD_NEXT, OLD_NEXT
c.swap("| Kế tiếp |", OLD_NEXT,
       f"({NEW['unswept']} thao tác của dòng 3 chưa có phép thử âm cho trường mã trong thân và {NEW['unchecked']} trường mã chưa đối chiếu với phép thử, viết được trên lab với fixture `pool` và mô hình giả, ")
c.pipe("| Kế tiếp |", f"Lượt {N['run']} ({AT}): đối chiếu sáu thao tác còn lại của dòng 3 với các phép thử có sẵn trong repo bằng script {RECONCILE}: {FOUND}; fixture `pool` không cần mô hình")


def brief(field, text):
    """Append to one field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(k for k in range(c._line(BRIEF), len(c.rows)) if c.rows[k].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {AT} ngày 12/12/2026: {WHAT}. Không sửa mã sản phẩm, không viết phép thử mới. Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}.")
brief("10. Acceptance criteria", f"Tiến độ lượt {AT}: dòng 3 còn {NEW['unswept']} thao tác thiếu phép thử cho trường mã trong thân và {NEW['unchecked']} trường chưa đối chiếu với phép thử (đã đối chiếu sáu thao tác còn lại với các phép thử có sẵn); chưa đạt tiêu chí «mọi dòng thiếu có phép thử»: {LEFT}.")
brief("11. Test requirements", f"Lượt {AT} không đổi mã nên không chạy lại bộ mặc định (sàn giữ ở lượt {N['closed_run']}) và không có đột biến mới; {RERUN}.")
brief("14. Required evidence", f"Thêm ở lượt {AT}: `$W/logs/{PREFIX}-*` (không kể tệp chứa token); `$W/evidence/AD-05/` giữ `row3-studio-reconciliation.json` và bản sao của `r{N['run']}_reconcile.py`, `r{N['tools'][1]}_matrix.py`, `r{N['run']}.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-05 giữ IN_PROGRESS; lượt {N['next_run']} viết hai phép thử còn lại của dòng 3 trên lab với fixture `pool` (mô hình giả, không cần ngân sách mô hình), rồi bốn đường duyệt còn lại của dòng 2 và các đường workforce của dòng 4, dòng 7, "
     f"không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}); lab đang chạy, container mô hình không chạy.")
trust("**Checkpoint cho lượt kế (ghi lúc")
c.replace("**Checkpoint cho lượt kế (ghi lúc",
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 12/12/2026).** Việc ưu tiên: `AD-05`, viết hai phép thử còn lại của dòng 3 trên lab với fixture `pool` (mô hình giả, không cần ngân sách mô hình), rồi bốn đường duyệt còn lại của dòng 2 và các đường workforce còn lại của dòng 4 và dòng 7, "
          f"theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Lượt kế không mở đầu bằng review (lần thứ {N['next_review_no']} mở ở lượt {N['review7_run']}). Bắt đầu bằng: dòng «Việc kế», `$W/evidence/AD-05/row3-studio-reconciliation.json` (kết quả đối chiếu ở lượt {N['run']}) và `$W/evidence/AD-05/body-id-routes-v3.json`; "
          f"hai việc: (1) trường `visit_id` của gói Landing khác hoặc của tenant khác ở route gửi biểu mẫu Landing `…/deliverables/<did>/studio/production/<pid>/submissions` (phép thử có sẵn {PROD}::test_scoped_production chỉ có nhánh SQLite; cần đọc một phép thử dùng `pool` để viết nhánh lab); "
          f"(2) ba trường `distribution.*` của Landing hoặc phân phối khác ở route `workforce/runs/<rid>/storyboard-edition` (mẫu {BOARD}::run_connected_distribution: khách khác trong tenant `lab.cases[1]`, người của tenant khác `lab.y`, case khác khi phát hành {N['release']}). "
          f"Việc dang: {NEW['unswept']} thao tác của dòng 3 và {NEW['unchecked']} trường chưa đối chiếu với phép thử; cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/r53.py` là mẫu mới nhất cho lượt có phép thử (dùng thẳng lớp `Closing` của `run_close.py`, số lấy từ log; "
          f"`$W/tmp/test_run_close.py` với tệp JSON vẫn dùng được), `$W/tmp/r{N['run']}.py` cho lượt chỉ ghi chép (không đổi mã thì không chạy lại bộ mặc định, sàn giữ nguyên); ma trận ghi bằng script riêng giữ CRLF (`$W/tmp/r{N['tools'][1]}_matrix.py`: số lấy từ tệp JSON dựng bằng script, không gõ); "
          f"chạy `--dry` và đọc bản xem trước rồi mới ghi; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; tham số đường dẫn viết dạng `<role>`; sau khi nén ngữ cảnh giữa lượt thì đối chiếu sổ với commit đọc đầy đủ lần cuối bằng `$W/tmp/r{N['run']}_delta_rows.py` và đọc nguyên văn các dòng sẽ sửa trước khi gõ mỏ neo "
          f"(lượt {N['run']} mất bốn lần chạy khô của script ma trận vì gõ dạng tệp và cấu trúc JSON theo trí nhớ); trước khi viết phép thử cho một route, đọc một phép thử có sẵn gọi route đó với thân hợp lệ (đường dẫn và dạng thân: lượt 53 mất ba lần chạy: đường dẫn mục tiêu công ty không có đoạn nhãn hiệu, "
          f"trường `subject` của mục tiêu là một mã 36 ký tự, và một đối chứng tạo bản mới làm hỏng số thứ tự của một quyết định đang chờ); đột biến: `$W/tmp/code_mutate.py` chỉ chạy SQLite và mỏ neo của nó là dòng `def` của hàm, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG`; "
          f"còn xanh thì ghi «lớp khác giữ», không bỏ thêm lớp, không viết thăm dò mới; chạy trước bộ mặc định. Khi phép thử tự ghi vào bảng có RLS thì khẳng định số dòng bị đổi và lấy tenant của dòng bị ghi cho bối cảnh phiên. "
          f"Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. "
          f"Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")

# --- the archive -------------------------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {AT} | AD-05 | `AD-05` giữ IN_PROGRESS. {WHAT[0].upper() + WHAT[1:]}. Không sửa mã sản phẩm, không viết phép thử mới. Không gọi mô hình (container mô hình không chạy). | commit ghi sổ của lượt này | "
          f"{RERUN}; không chạy lại bộ mặc định vì không đổi mã; `$W/logs/{PREFIX}-*` | Lượt {N['next_run']}: viết hai phép thử còn lại của dòng 3 trên lab với fixture `pool` (mô hình giả), rồi bốn đường duyệt còn lại của dòng 2 và các đường workforce của dòng 4, 7, không mở đầu bằng review |")
c.measure(f"| Ba tệp phép thử có sẵn, cây `{CODE}`, lượt {AT} ngày 12/12/2026 | {PROD}: SQLite {S['sqlite']['passed']} đạt, {S['sqlite']['skipped']} bỏ qua ({S['sqlite']['seconds_text']} s), trên lab {S['prod_lab']['passed']} đạt, {S['prod_lab']['failed']} lỗi thuộc {N['ad44']} ({S['prod_lab']['seconds_text']} s); "
          f"{BOARD} trên lab {S['board']['passed']} đạt ({S['board']['seconds_text']} s) |")
c.lesson(f"Trước khi kết luận một nhóm phép thử cần mô hình, đọc hàm mà fixture gọi: `call_model` trong `tests/test_workforce.py` là mô hình giả, nên fixture `pool` chạy trên lab khi container mô hình không chạy; "
         f"giả định sai này giữ sáu thao tác của dòng 3 ngoài tầm với từ lượt 50 đến lượt {N['run']}")
print(c.write())
