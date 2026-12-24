"""Run 23, closing: AD-05 stays IN_PROGRESS; row 3 of the matrix has tests for the four grant routes; new test floor.
Usage: r23.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing
from run_docs_lib import summary_of

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r23")
app = c.automation("AD-05c-automation-check.log")["app"]
calls = c.model_calls("AD-05c-model-before.txt", "AD-05c-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-12T(\d\d:\d\d)", c.log("AD-05c-lock.txt")).group(1))["started"]
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"), run=23, numbers=list(range(0, 30)), codes=[404, 201, 200, 500, 422, 410], prefix="AD-05c")
assert head == "2e13d26" and calls["used"] == 0, (head, calls)
c.commits("6778955", {"2e13d26": ["tests/test_body_identifier_grants.py"]})
C = c.fact(code="2e13d26", previous="4fccc3f")
TEST, MATRIX = "tests/test_body_identifier_grants.py", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
flat = lambda rel: open(REPO / rel, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def count(pattern, line):
    found = re.search(pattern, line)
    return int(found.group(1)) if found else 0


def arm(log):
    line, seconds = summary_of(c.log(log))
    return c.fact(**{log: {"passed": count(r"(\d+) passed", line), "failed": count(r"(\d+) failed", line),
                          "skipped": count(r"(\d+) skipped", line), "seconds": float(seconds)}})[log]


text = c.log("AD-05c-default.log")
D = arm("AD-05c-default.log")
assert re.search(r"default suite exit=0", text) and D["failed"] == 0 and D["passed"] == 653 and D["skipped"] == 354, D
D["subtests"] = int(re.search(r"(\d+) subtests passed", text).group(1))
D["collected"] = c.fact(collected=D["passed"] + D["skipped"])["collected"]
OLD = c.fact(old_passed=649, old_skipped=350, old_collected=999)
S = c.fact(functions=len(re.findall(r"^def test_", flat(TEST), re.M)), variants=D["passed"] - OLD["old_passed"], skipped=D["skipped"] - OLD["old_skipped"])
assert S["functions"] == 4 and S["variants"] == 4 and S["skipped"] == 4 and D["subtests"] == 43, (S, D)
P, L, RED, REDC = arm("AD-05c-postgres.log"), arm("AD-05c-sqlite.log"), arm("AD-05c-mutation-scope-red.log"), arm("AD-05c-mutation-client-red.log")
assert P["passed"] == 8 and P["failed"] == 0 and L["passed"] == 4 and RED["failed"] == 2 and REDC["failed"] == 1, (P, L, RED, REDC)
routes = json.loads((W / "evidence" / "AD-05" / "body-id-routes.json").read_text(encoding="utf-8"))
base = "/api/tenants/{tenant_id}/"
groups = {"core": [("post", "brands"), ("post", "campaigns"), ("post", "deliverables"), ("post", "actions")],
          "grants": [("put", "members/{member_id}/client-scope"), ("put", "members/{uid}/review-rights"), ("post", "invitations"), ("post", "workforce/briefs")]}
swept = {name: [row for row in routes if (row["method"], row["path"]) in {(method, base + tail) for method, tail in tails}] for name, tails in groups.items()}
assert all(len(rows) == len(tails) and all(row["ids"] for row in rows) for rows, tails in zip(swept.values(), groups.values())), swept
N = c.fact(operations=len(routes), with_ids=sum(1 for row in routes if row["ids"]), core=len(swept["core"]), grants=len(swept["grants"]))
N["swept"] = c.fact(swept=N["core"] + N["grants"])["swept"]
N["remaining"] = c.fact(remaining=N["with_ids"] - N["swept"])["remaining"]
assert (N["operations"], N["with_ids"], N["swept"], N["remaining"]) == (157, 24, 8, 16), N
import time
FIRST = arm("AD-05c-default-1-failed.log")
repeat = [line for line in c.log("AD-05c-flake-repeat.log").splitlines() if " passed" in line or " failed" in line]
K = c.fact(clock=round(time.get_clock_info("time").resolution * 1000, 3), repeats=len(repeat), repeat_green=sum(1 for line in repeat if "1 passed" in line), flake=str([line for line in flat("app/delivery.py").splitlines() if "order_by(ReviewEntry.created_at" in line][0].strip()))
assert FIRST["failed"] == 1 and FIRST["passed"] == 652 and len(repeat) == 10 and all("1 passed" in line for line in repeat), (FIRST, repeat)
clock = f"{K['clock']:.1f}".replace(".", ",")
sec, psec, lsec = (f"{value:.2f}".replace(".", ",") for value in (D["seconds"], P["seconds"], L["seconds"]))
F = TEST + "::"

# --- the matrix document: new lines only, added to the part of AD-05 before the re-check section --------------------------
matrix = open(REPO / MATRIX, encoding="utf-8", newline="").read()
meol = "\r\n" if "\r\n" in matrix else "\n"
mrows = matrix.split(meol)
assert TEST not in matrix
at_kiem = next(n for n, line in enumerate(mrows) if line.startswith("## Kiểm lại"))
ADD = [
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_review_rights_cannot_point_at_another_tenants_brand_or_campaign` | đạt | đạt | Quản trị viên của tenant A cấp quyền duyệt cho thành viên khách hàng của A: nhãn hiệu của tenant B, hoặc chiến dịch của B dưới nhãn hiệu của A, bị trả 404; quản trị viên của B gọi trên thành viên của A cũng 404; quyền của thành viên không đổi (đối chiếu qua `GET …/recipients`); phép đối chứng dương: nhãn hiệu của chính A trả 200 |",
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_client_scope_cannot_be_set_to_another_tenants_client` | đạt | đạt | Phạm vi khách hàng của thành viên: mã khách hàng của tenant B bị trả 404, phạm vi vẫn là khách hàng của A; phép đối chứng dương: đặt lại khách hàng của A trả 200 |",
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_invitation_cannot_name_another_tenants_client_brand_or_campaign` | đạt | đạt | Lời mời khách hàng: khách hàng, nhãn hiệu hoặc chiến dịch của tenant B bị trả 404, không có lời mời nào nằm chờ; phép đối chứng dương: nhãn hiệu của A trả 201 |",
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_workforce_brief_rejects_a_foreign_campaign_or_recipient` | đạt | đạt | Brief workforce: chiến dịch của tenant B, hoặc người nhận thuộc B, bị trả 404; phép đối chứng dương: chiến dịch và người nhận của A trả 201. Chưa có phép kiểm danh sách brief sau lời từ chối |",
    "",
    f"Phép đối chứng của lượt {T['run']} (đã hoàn nguyên): gỡ so khớp tenant và khách hàng trong `validate_scope` thì phép thử quyền duyệt và phép thử lời mời đỏ (2/2); gỡ kiểm tra khách hàng ở route phạm vi khách hàng thì phép thử đó đỏ (1/1). Ở cả hai lần cơ sở dữ liệu SQLite còn từ chối ghi bằng lỗi ràng buộc khóa ngoài. Dòng 3 sau lượt {T['run']}: {N['swept']}/{N['with_ids']} thao tác có phép thử quét; còn {N['remaining']} thao tác: tác vụ nội bộ của workforce (yêu cầu tenant loại `inhouse`), tri thức, không gian nghiệp vụ, dẫn chứng nội dung, bàn giao Studio, kế hoạch của engine, điều phối sandbox, phân phối storyboard và các lượt thăm, nộp bài; thêm điểm thêm thành viên (đã trả 410 trong mọi trường hợp) và các thao tác chỉ mang `request_id`, theo tên trường là khóa bấm trùng chứ không phải mã đối tượng. Thành viên khách hàng trong các phép thử được dựng bằng luồng mời thật, không chèn thẳng vào bảng.",
    "",
]
problems = [issue for line in ADD for issue in c._check(line)]
assert not problems, problems
mrows[at_kiem:at_kiem] = ADD

# --- the ledger --------------------------------------------------------------------------------------------------------------
i = c._line("| Sàn test |")
row = c.rows[i]
a, b = row.index("Mặc định (SQLite): "), row.index("Lý do ghi ở trường 11 của phiếu AD-05.") + len("Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", row[a:b], f"Mặc định (SQLite): chạy lại ở lượt {at} ngày {T['today']} trên cây `{C['code']}` (thêm {S['variants']} phép thử của `{TEST}`, không đổi tệp dưới `app/`): {D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s). So với sàn trước đó ({OLD['old_passed']} đạt, {OLD['old_skipped']} bỏ qua): thêm {S['variants']} phép thử đạt và {S['skipped']} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({P['passed']} đạt). Sàn lấy từ lần chạy thứ hai của cùng cây: lần một đỏ một phép thử thời điểm không thuộc thay đổi của lượt (AD-54; `{FIRST['passed']}` đạt, {FIRST['failed']} lỗi), chi tiết ở hạng mục đó. Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", re.search(r"từ đó đến lượt \d\d:\d\d ngày 12/12/2026 không lượt nào", c.rows[i]).group(0), f"từ đó đến lượt {at} ngày {T['today']} không lượt nào")
c.swap("| Milestone |", re.search(r"dòng 3 có phép thử cho bốn route lõi và cho quy tắc không nhận tenant từ thân yêu cầu từ lượt \d\d:\d\d\)", c.rows[c._line("| Milestone |")]).group(0)[:-1], f"dòng 3 có phép thử cho bốn route lõi, cho quy tắc không nhận tenant từ thân yêu cầu và cho bốn route cấp quyền từ lượt {at})")
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày {T['today']}. Đã làm: dòng 8 phần một (lượt 00:46), dòng 3 nhóm lõi (lượt 00:59), dòng 3 nhóm cấp quyền (lượt {at}: quyền duyệt, phạm vi khách hàng, lời mời, brief workforce, `{TEST}`). Việc dang, làm tiếp theo thứ tự này: dòng 3 còn {N['remaining']} thao tác có mã định danh trong thân; phần dở của dòng 8 (b), (a), (c); dòng 1, 2, 4, 7 và phép thử ở cấp SQL. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |", f"| Việc kế | `AD-05` tiếp tục: (1) dòng 3, {N['remaining']} thao tác còn lại (danh sách ở `$W/evidence/AD-05/body-id-routes.json`): tác vụ nội bộ của workforce, tri thức, không gian nghiệp vụ, dẫn chứng nội dung, bàn giao Studio, kế hoạch của engine, điều phối sandbox, phân phối storyboard và các lượt thăm, nộp bài; điểm thêm thành viên trả 410 thì ghi là «không áp dụng» kèm bằng chứng; các thao tác chỉ mang `request_id` thì đọc mã để xác nhận đó là khóa bấm trùng rồi ghi rõ. Mỗi thao tác: mã của người khác bị từ chối và không đổi gì, kèm phép đối chứng dương. (2) Phần dở của dòng 8: dòng log của server khi lỗi cơ sở dữ liệu (engine chưa đặt `hide_parameters`, «theo mã»), các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực. (3) Các trường hợp còn thiếu của dòng 1, 2, 4, 7. (4) Phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context`. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py append` trước phép thử phụ thuộc adapter. Chờ chủ dự án: XD-02 (chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình ({calls['before']} trước, {calls['after']} sau). Viết {S['functions']} phép thử cho dòng 3 của ma trận trong `{TEST}` (quyền duyệt, phạm vi khách hàng, lời mời, brief workforce), thành viên khách hàng dựng bằng luồng mời thật: mã đối tượng hoặc người nhận của tenant B bị trả 404, quyền và phạm vi không đổi; phép đối chứng dương đạt ở cả bốn route. Mã hiện tại giữ đúng trên các đường đã thử. Phép đối chứng: gỡ so khớp trong `validate_scope` thì 2/2 phép thử liên quan đỏ; gỡ kiểm tra ở route phạm vi khách hàng thì 1/1 đỏ; đã hoàn nguyên. Bộ mặc định trên cây `{C['code']}`: lần một đỏ một phép thử thời điểm (`test_exact_version_and_independent_rights`, AD-54), lần hai {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, {D['failed']} lỗi, {D['subtests']} subtest đạt ({sec} s); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt. Số bỏ qua tăng từ {OLD['old_skipped']} lên {D['skipped']} vì nhánh PostgreSQL của tệp mới bỏ qua khi `AMC_TEST_PG` không đặt. Mở thêm AD-54 |")
c.swap("| Lịch |", "Hai mươi hai lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau hai lượt có tiến triển nữa",
       "Hai mươi ba lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau một lượt có tiến triển nữa")
c.swap("| Lịch |", re.search(r"\(lần kiểm gần nhất 12/12/2026 lúc \d\d:\d\d\)", c.rows[c._line("| Lịch |")]).group(0), f"(lần kiểm gần nhất 12/12/2026 lúc {app['checked']})")
c.swap("| AD-05 |", "còn 20 thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8 | IN_PROGRESS", f"lượt {at} ngày {T['today']}: bốn route cấp quyền (quyền duyệt, phạm vi khách hàng, lời mời, brief workforce) có phép thử ở `{TEST}` (`{C['code']}`), đạt trên SQLite và PostgreSQL lab; còn {N['remaining']} thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8 | IN_PROGRESS")
c.replace("**Checkpoint cho lượt kế", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: `AD-05` theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», trường 6 và 15 của phiếu AD-05 ở mục 8, cột «Còn thiếu» của dòng 3 và phần «Dòng thêm bởi AD-05» trong `{MATRIX}`, danh sách thao tác còn lại ở `$W/evidence/AD-05/body-id-routes.json`, hai phép thử mẫu `tests/test_body_identifier_scope.py` và `{TEST}`. Việc của lượt: dòng 3 còn {N['remaining']} thao tác có mã định danh trong thân, mỗi nhóm một phép thử có phép đối chứng dương; đọc kiểm tra trong handler trước khi viết; nếu lộ ra lỗi thật thì ghi log phép thử đỏ trước khi sửa. Chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định. Không gọi mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; sau phép thử ở nhánh PostgreSQL không còn tiến trình pytest. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py`, không viết script chốt mới. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.counters(23, 23, 0, 5, 7, 23, "Sau một lần review 8; review gần nhất ở đầu lượt 23:42 ngày 11/12/2026")
AD54 = (f"| AD-54 | 2 · Lịch sử duyệt sắp theo `created_at` rồi theo `id` (UUID ngẫu nhiên): hai sự kiện trong cùng một bước đồng hồ bị sắp ngẫu nhiên | Đo ở lượt {at} ngày {T['today']}: lần chạy thứ nhất của bộ mặc định đỏ ở `tests/test_review_lifecycle.py::test_exact_version_and_independent_rights` (lịch sử ra `['approved', 'comment']` thay vì `['comment', 'approved']`); chạy lẻ {K['repeats']}/{K['repeats']} đạt; chạy lại toàn bộ lần hai: {D['failed']} lỗi, {D['passed']} đạt. Đồng hồ của máy có độ phân giải {clock} ms. Sửa cần khóa phụ tăng dần (kèm migration) hoặc sắp theo thứ tự chèn; chưa sửa | OPEN |")
c.after("| AD-53 |", [AD54])
i7, i8 = (next(n for n, line in enumerate(c.rows) if line.startswith(h)) for h in ("## 7.", "## 8."))
states = [line.rstrip().rstrip("|").rstrip().rsplit("|", 1)[-1].strip() for line in c.rows[i7:i8] if line.startswith("| AD-")]
I = c.fact(items=len(states), done=states.count("DONE"), opened=states.count("OPEN"), working=states.count("IN_PROGRESS"), blocked=states.count("BLOCKED-OWNER"))
assert (I["items"], I["done"], I["opened"], I["working"], I["blocked"]) == (55, 13, 38, 1, 3), I
c.replace("| Hạng mục của vòng tự động |", f"| Hạng mục của vòng tự động | {I['items']} hạng mục (AD-00 đến AD-54): DONE {I['done']}, OPEN {I['opened']}, IN_PROGRESS {I['working']} (AD-05), BLOCKED {I['blocked']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
i11, i12 = (next(n for n, line in enumerate(c.rows) if line.startswith(h)) for h in ("## 11.", "## 12."))
last = max(n for n in range(i11, i12) if c.rows[n].startswith("| "))
c.rows[last + 1:last + 1] = [
    f"| Trên máy có đồng hồ thô ({clock} ms một bước) hai sự kiện duyệt liên tiếp có thể cùng thời điểm, và lịch sử duyệt sắp phần còn lại theo `id` ngẫu nhiên nên thứ tự có thể đảo | Người duyệt thấy trình tự sai trong lịch sử; bộ mặc định thỉnh thoảng đỏ vì phép thử thời điểm (đã gặp một lần ở lượt {at}) | Vòng tự động (AD-54) | Mở từ lượt {at} ngày {T['today']} |",
]
HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
from run_close import NUMBER
def brief_line(field):
    start = c._line(HEAD)
    end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
    found = [i for i in range(start, end) if c.rows[i].startswith(f"| {field} |")]
    assert len(found) == 1, (field, len(found))
    return c.rows[found[0]]


for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(brief_line(field)))
c.brief(HEAD, "6. Scope", f"Tiến độ ở lượt {at} ngày {T['today']}: dòng 3 có phép thử cho bốn route cấp quyền ({S['functions']} phép thử, commit `{C['code']}`); dòng 3 đã quét {N['swept']}/{N['with_ids']} thao tác; còn {N['remaining']} thao tác của dòng 3 và phần dở của dòng 8 (b), (a), (c).")
c.brief(HEAD, "10. Acceptance criteria", f"Tiến độ ở lượt {at}: dòng 3 đạt cho tám thao tác; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» (còn {N['remaining']} thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8).")
c.brief(HEAD, "11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {at}: {S['skipped']} biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P['passed']} đạt.")
c.brief(HEAD, "14. Required evidence", f"Thêm ở lượt {at}: `$W/logs/AD-05c-sqlite.log` ({L['passed']} đạt, {L['skipped']} bỏ qua, {lsec} s), `AD-05c-postgres.log` ({psec} s), `AD-05c-mutation-scope-red.log`, `AD-05c-mutation-client-red.log`, `AD-05c-ruff.log`, `AD-05c-default.log`.")
c.brief(HEAD, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế làm {N['remaining']} thao tác còn lại của dòng 3, rồi phần dở của dòng 8.")

# --- the archive and the lessons ----------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. Viết {S['functions']} phép thử cho dòng 3 trong `{TEST}`: quyền duyệt, phạm vi khách hàng, lời mời, brief workforce; thành viên khách hàng dựng bằng luồng mời thật. Mã đối tượng hoặc người nhận của tenant B bị trả 404 ở cả bốn route, quyền và phạm vi không đổi; phép đối chứng dương đạt ở cả bốn. Mã hiện tại giữ đúng trên các đường đã thử. Phép đối chứng: gỡ so khớp trong `validate_scope` thì 2/2 phép thử liên quan đỏ; gỡ kiểm tra ở route phạm vi khách hàng thì 1/1 đỏ; cả hai lần cơ sở dữ liệu SQLite còn từ chối ghi bằng lỗi ràng buộc khóa ngoài; đã hoàn nguyên. Dòng 3 đã quét {N['swept']}/{N['with_ids']} thao tác. Bộ mặc định lần một đỏ một phép thử thời điểm (lịch sử duyệt đảo thứ tự hai sự kiện cùng bước đồng hồ), chạy lẻ {K['repeat_green']}/{K['repeats']} đạt, chạy lại toàn bộ lần hai: {D['failed']} lỗi, {D['passed']} đạt; ghi thành AD-54, chưa sửa. Không gọi mô hình ({calls['before']} trước, {calls['after']} sau). | `{C['code']}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C['code']}`, lần hai: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, {D['failed']} lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); lần một: {FIRST['passed']} đạt, {FIRST['failed']} lỗi (`$W/logs/AD-05c-default-1-failed.log`); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt ({psec} s); `$W/logs/AD-05c-*` | AD-05: {N['remaining']} thao tác còn lại của dòng 3, rồi phần dở của dòng 8, rồi dòng 1, 2, 4, 7, 9 |")
c.decision(f"| {T['today']} | AD-05: phép thử nhóm cấp quyền dựng thành viên khách hàng bằng luồng mời thật (`invite_member`), không chèn thẳng bản ghi thành viên hay quyền vào bảng | Phép thử phải đi qua đúng điều kiện luồng mời của sản phẩm (quyền cổng chỉ có sau khi người được mời chấp nhận), nên lời từ chối và phép đối chứng dương mới nói được về đường chạy thật | Chèn bản ghi `Membership` và `PortalGrant` bằng session: nhanh hơn nhưng bỏ qua luồng mời và lệch cách bảng được ghi trên PostgreSQL | Chưa có phép kiểm danh sách brief sau lời từ chối ở route brief workforce | Vòng tự động |")
c.measure(f"| Bộ mặc định, cây `{C['code']}`, lượt {at} ngày {T['today']} | Lần hai: {D['passed']} đạt, {D['skipped']} bỏ qua, {D['failed']} lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); thu thập {D['collected']}. Lần một của cùng cây: {FIRST['passed']} đạt, {FIRST['failed']} lỗi ({f'{FIRST['seconds']:.2f}'.replace('.', ',')} s), một phép thử thời điểm (AD-54). `{TEST}` với `AMC_TEST_PG=1` trên lab: {P['passed']} đạt ({psec} s) |")
c.decision(f"| {T['today']} | Một phép thử không thuộc thay đổi của lượt đỏ trong bộ mặc định: tái hiện (chạy lẻ {K['repeats']} lần, chạy lại toàn bộ), tìm cơ chế trong mã, ghi thành hạng mục AD-54; không sửa ngay | Sửa cần khóa sắp thứ tự mới kèm migration, vượt quá phần đã đo trong lượt này; việc theo milestone là AD-05 | Chạy lại đến khi xanh rồi không ghi gì (che lỗi thời điểm); sửa tạm phép thử cho ổn định (nới phép thử) | Lỗi sắp thứ tự còn cho tới khi AD-54 được làm | Vòng tự động |")
c.lesson(f"Một phép thử đỏ đơn lẻ trong bộ mặc định phải được tái hiện và giải thích trước khi gọi là nhiễu hay hồi quy: chạy lẻ nhiều lần, chạy lại toàn bộ, rồi đọc cơ chế (lượt {T['run']}: đồng hồ {clock} ms một bước và sắp theo UUID).")
c.lesson("Một script đột biến từ chối khi chuỗi cần gỡ xuất hiện hai lần trong tệp (đúng), nhưng lần chạy pytest ngay sau đó là lần chạy trên mã nguyên vẹn: xóa log của lần chạy đó ngay để không nhầm nó với kết quả đột biến, rồi gắn đột biến lại theo ngữ cảnh duy nhất.")
c.lesson("Kiểm kê theo hậu tố `id` bắt cả khóa bấm trùng (`request_id`), không chỉ mã đối tượng; khi đọc một kiểm kê như vậy phải tách hai loại ra trước khi đếm việc còn lại.")
assert c.write() == "written"
open(REPO / MATRIX, "w", encoding="utf-8", newline="").write(meol.join(mrows))
print("matrix written")
