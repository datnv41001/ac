"""Run 24, closing: AD-05 stays IN_PROGRESS; row 3 of the matrix has tests for three more routes; new test floor; review 8 opens the next run.
Usage: r24.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing, NUMBER
from run_docs_lib import summary_of

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r24")
app = c.automation("AD-05d-automation-check.log")["app"]
calls = c.model_calls("AD-05d-model-before.txt", "AD-05d-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-12T(\d\d:\d\d)", c.log("AD-05d-lock.txt")).group(1))["started"]
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"), run=24, numbers=list(range(0, 30)), codes=[404, 201, 200, 500, 422, 410, 403, 409], prefix="AD-05d")
assert head == "20ced8e" and calls["used"] == 0, (head, calls)
c.commits("6fb9ab9", {"20ced8e": ["tests/test_body_identifier_misc.py"]})
C = c.fact(code="20ced8e", previous="2e13d26")
TEST, MATRIX = "tests/test_body_identifier_misc.py", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
flat = lambda rel: open(REPO / rel, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def count(pattern, line):
    found = re.search(pattern, line)
    return int(found.group(1)) if found else 0


def arm(log):
    line, seconds = summary_of(c.log(log))
    return c.fact(**{log: {"passed": count(r"(\d+) passed", line), "failed": count(r"(\d+) failed", line),
                          "skipped": count(r"(\d+) skipped", line), "seconds": float(seconds)}})[log]


text = c.log("AD-05d-default.log")
D = arm("AD-05d-default.log")
assert re.search(r"default suite exit=0", text) and D["failed"] == 0 and D["passed"] == 656 and D["skipped"] == 357, D
D["subtests"] = int(re.search(r"(\d+) subtests passed", text).group(1))
D["collected"] = c.fact(collected=D["passed"] + D["skipped"])["collected"]
OLD = c.fact(old_passed=653, old_skipped=354, old_collected=1007)
S = c.fact(functions=len(re.findall(r"^def test_", flat(TEST), re.M)), variants=D["passed"] - OLD["old_passed"], skipped=D["skipped"] - OLD["old_skipped"])
assert S["functions"] == 3 and S["variants"] == 3 and S["skipped"] == 3 and D["subtests"] == 43, (S, D)
P, L, RED, REDW = arm("AD-05d-postgres.log"), arm("AD-05d-sqlite.log"), arm("AD-05d-mutation-task-red.log"), arm("AD-05d-mutation-workspace-red.log")
assert P["passed"] == 6 and P["failed"] == 0 and L["passed"] == 3 and RED["failed"] == 1 and REDW["failed"] == 1, (P, L, RED, REDW)
routes = json.loads((W / "evidence" / "AD-05" / "body-id-routes.json").read_text(encoding="utf-8"))
base = "/api/tenants/{tenant_id}/"
now = [("post", base + "workforce/internal-tasks"), ("post", "/api/me/workspaces"), ("post", base + "members")]
found = [row for row in routes if (row["method"], row["path"]) in now]
assert len(found) == 3 and all(row["ids"] for row in found), found
keys = c.fact(keys=[line.strip() for line in flat("app/identity.py").splitlines() + flat("app/campaign_operations.py").splitlines() + flat("app/campaign_role_desk.py").splitlines() + flat("app/production_studios.py").splitlines() if "body.request_id" in line and ("key" in line.lower() or "uuid5" in line)])
assert len(keys["keys"]) >= 4, keys
N = c.fact(operations=len(routes), with_ids=sum(1 for row in routes if row["ids"]), swept=10, closed=1)
N["remaining"] = c.fact(remaining=N["with_ids"] - N["swept"] - N["closed"])["remaining"]
assert (N["operations"], N["with_ids"], N["remaining"]) == (157, 24, 13), N
sec, psec, lsec = (f"{value:.2f}".replace(".", ",") for value in (D["seconds"], P["seconds"], L["seconds"]))
F = TEST + "::"

# --- the matrix document: new lines only, added to the part of AD-05 before the re-check section --------------------------
matrix = open(REPO / MATRIX, encoding="utf-8", newline="").read()
meol = "\r\n" if "\r\n" in matrix else "\n"
mrows = matrix.split(meol)
assert TEST not in matrix
at_kiem = next(n for n, line in enumerate(mrows) if line.startswith("## Kiểm lại"))
ADD = [
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_internal_task_rejects_a_campaign_of_another_tenant` | đạt | đạt | Tác vụ nội bộ của workforce: tenant loại `inhouse` gửi mã chiến dịch của tenant khác bị trả 404; tenant loại agency không có tác vụ nội bộ, kể cả với chiến dịch của chính nó (404); phép đối chứng dương: chiến dịch của chính mình trả 201 |",
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_workspace_request_key_of_another_user_opens_only_the_callers_own_workspace` | đạt | đạt | Tạo workspace: người thứ hai dùng cùng `request_id` chỉ mở workspace của chính mình, mã khác mã của người thứ nhất; `GET /api/me` của mỗi người chỉ liệt kê workspace của người đó; phép đối chứng dương: cùng `request_id` của chính người thứ nhất trả lại cùng mã, đổi tên thì 409 |",
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_closed_member_route_refuses_before_looking_at_the_client_identifier` | đạt | đạt | Điểm thêm thành viên đã đóng: quản trị viên của tenant gửi kèm mã khách hàng của tenant khác nhận 410; người ngoài tenant nhận 404. Ghi là «không áp dụng»: route không tạo thành viên trong trường hợp nào |",
    "",
    f"Phép đối chứng của lượt {T['run']} (đã hoàn nguyên): bỏ điều kiện tenant của chiến dịch ở tác vụ nội bộ thì phép thử đó đỏ (1/1); bỏ `user.id` khỏi khóa workspace thì phép thử đó đỏ (1/1). Đọc mã về `request_id`: là khóa bấm trùng có phạm vi ở `app/identity.py` (người dùng + khóa), `app/campaign_operations.py` và `app/campaign_role_desk.py` (chiến dịch + khóa), `app/production_studios.py` (phạm vi + khóa); cách dùng ở `app/storyboard_distribution.py` chưa đọc. Dòng 3 sau lượt {T['run']}: {N['swept']}/{N['with_ids']} thao tác có phép thử quét, {N['closed']} ghi là không áp dụng, còn {N['remaining']} thao tác: tri thức, không gian nghiệp vụ, dẫn chứng nội dung, bàn giao Studio, kế hoạch của engine, điều phối sandbox, phân phối storyboard và các lượt thăm, nộp bài.",
    "",
]
problems = [issue for line in ADD for issue in c._check(line)]
assert not problems, problems
mrows[at_kiem:at_kiem] = ADD

# --- the ledger --------------------------------------------------------------------------------------------------------------
i = c._line("| Sàn test |")
row = c.rows[i]
a, b = row.index("Mặc định (SQLite): "), row.index("Lý do ghi ở trường 11 của phiếu AD-05.") + len("Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", row[a:b], f"Mặc định (SQLite): chạy lại ở lượt {at} ngày {T['today']} trên cây `{C['code']}` (thêm {S['variants']} phép thử của `{TEST}`, không đổi tệp dưới `app/`): {D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); lỗi thời điểm của AD-54 không xuất hiện trong lần chạy này. So với sàn trước đó ({OLD['old_passed']} đạt, {OLD['old_skipped']} bỏ qua): thêm {S['variants']} phép thử đạt và {S['skipped']} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({P['passed']} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", re.search(r"từ đó đến lượt \d\d:\d\d ngày 12/12/2026 không lượt nào", c.rows[i]).group(0), f"từ đó đến lượt {at} ngày {T['today']} không lượt nào")
grants_at = re.search(r"và cho bốn route cấp quyền từ lượt (\d\d:\d\d)\)", c.rows[c._line("| Milestone |")]).group(1)
c.swap("| Milestone |", re.search(r"và cho bốn route cấp quyền từ lượt \d\d:\d\d\)", c.rows[c._line("| Milestone |")]).group(0)[:-1], f"và cho bốn route cấp quyền từ lượt {grants_at}, và cho ba thao tác đơn giản còn lại từ lượt {at}")
m = c._line("| Milestone |")
c.rows[m] = re.sub(r"\)+ \|$", ") |", c.rows[m])
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày {T['today']}. Đã làm: dòng 8 phần một (lượt 00:46), dòng 3 nhóm lõi (lượt 00:59), dòng 3 nhóm cấp quyền (lượt {grants_at}), dòng 3 ba thao tác đơn giản (lượt {at}: tác vụ nội bộ, khóa yêu cầu workspace, điểm thêm thành viên đã đóng, `{TEST}`). Việc dang, làm tiếp theo thứ tự này: dòng 3 còn {N['remaining']} thao tác có mã định danh trong thân; phần dở của dòng 8 (b), (a), (c); dòng 1, 2, 4, 7 và phép thử ở cấp SQL. Lượt kế mở đầu bằng review quản trị sau tám lượt có tiến triển. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |", f"| Việc kế | Lượt kế bắt đầu bằng review quản trị sau tám lượt có tiến triển (ghi vào lưu trữ phần A, đặt lại bộ đếm review 8), rồi `AD-05` tiếp tục: (1) dòng 3, {N['remaining']} thao tác còn lại (danh sách ở `$W/evidence/AD-05/body-id-routes.json`): tri thức, không gian nghiệp vụ, dẫn chứng nội dung, bàn giao Studio, kế hoạch của engine, điều phối sandbox, phân phối storyboard và các lượt thăm, nộp bài; đọc kiểm tra trong handler trước khi viết; mỗi thao tác: mã của người khác bị từ chối và không đổi gì, kèm phép đối chứng dương; đọc cách dùng `request_id` ở `storyboard_distribution`. (2) Phần dở của dòng 8: dòng log của server khi lỗi cơ sở dữ liệu (engine chưa đặt `hide_parameters`, «theo mã»), các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực. (3) Các trường hợp còn thiếu của dòng 1, 2, 4, 7. (4) Phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context`. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py append` trước phép thử phụ thuộc adapter. Chờ chủ dự án: XD-02 (chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình ({calls['before']} trước, {calls['after']} sau). Viết {S['functions']} phép thử cho dòng 3 của ma trận trong `{TEST}`: tác vụ nội bộ của workforce, khóa yêu cầu khi tạo workspace, điểm thêm thành viên đã đóng (ghi là không áp dụng). Mã hiện tại giữ đúng trên các đường đã thử. Phép đối chứng: mỗi đột biến làm đúng phép thử tương ứng đỏ (1/1 và 1/1), đã hoàn nguyên. Bộ mặc định trên cây `{C['code']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({sec} s); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt. Số bỏ qua tăng từ {OLD['old_skipped']} lên {D['skipped']} vì nhánh PostgreSQL của tệp mới bỏ qua khi `AMC_TEST_PG` không đặt. Dòng 3 đã xử lý {N['swept'] + N['closed']}/{N['with_ids']} thao tác |")
c.swap("| Lịch |", "Hai mươi ba lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau một lượt có tiến triển nữa",
       "Hai mươi bốn lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, lần kế tiếp mở đầu lượt sau")
c.swap("| Lịch |", re.search(r"\(lần kiểm gần nhất 12/12/2026 lúc \d\d:\d\d\)", c.rows[c._line("| Lịch |")]).group(0), f"(lần kiểm gần nhất 12/12/2026 lúc {app['checked']})")
c.swap("| AD-05 |", "còn 16 thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8 | IN_PROGRESS", f"lượt {at} ngày {T['today']}: ba thao tác đơn giản còn lại của dòng 3 có phép thử ở `{TEST}` (`{C['code']}`), đạt trên SQLite và PostgreSQL lab; còn {N['remaining']} thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8 | IN_PROGRESS")
c.replace("**Checkpoint cho lượt kế", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Lượt kế mở đầu bằng review quản trị sau tám lượt có tiến triển: đọc review trước (lưu trữ phần A, các khối «Review quản trị»), đối chiếu tám lượt kể từ review gần nhất (cam kết đã giữ chưa, thời gian dùng, việc nào lặp lại, chức năng quan trọng nào đang bị bỏ), ghi kết luận vào lưu trữ phần A rồi đặt lại bộ đếm review 8. Sau review: `AD-05` theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», trường 6 và 15 của phiếu AD-05 ở mục 8, phần «Dòng thêm bởi AD-05» trong `{MATRIX}`, danh sách thao tác còn lại ở `$W/evidence/AD-05/body-id-routes.json`, ba phép thử mẫu `tests/test_body_identifier_scope.py`, `tests/test_body_identifier_grants.py`, `tests/test_body_identifier_misc.py`. Việc của lượt sau review: dòng 3 còn {N['remaining']} thao tác có mã định danh trong thân, mỗi nhóm một phép thử có phép đối chứng dương; đọc kiểm tra trong handler trước khi viết; nếu lộ ra lỗi thật thì ghi log phép thử đỏ trước khi sửa. Chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định. Không gọi mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; sau phép thử ở nhánh PostgreSQL không còn tiến trình pytest. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py`, không viết script chốt mới. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.counters(24, 24, 0, 5, 8, 24, "Sau một lần review 8; review gần nhất ở đầu lượt 23:42 ngày 11/12/2026")
i7, i8 = (next(n for n, line in enumerate(c.rows) if line.startswith(h)) for h in ("## 7.", "## 8."))
states = [line.rstrip().rstrip("|").rstrip().rsplit("|", 1)[-1].strip() for line in c.rows[i7:i8] if line.startswith("| AD-")]
I = c.fact(items=len(states), done=states.count("DONE"), opened=states.count("OPEN"), working=states.count("IN_PROGRESS"), blocked=states.count("BLOCKED-OWNER"))
assert (I["items"], I["done"], I["opened"], I["working"], I["blocked"]) == (55, 13, 38, 1, 3), I
HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"


def brief_line(field):
    start = c._line(HEAD)
    end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
    found = [i for i in range(start, end) if c.rows[i].startswith(f"| {field} |")]
    assert len(found) == 1, (field, len(found))
    return c.rows[found[0]]


for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(brief_line(field)))
c.brief(HEAD, "6. Scope", f"Tiến độ ở lượt {at} ngày {T['today']}: dòng 3 xử lý thêm ba thao tác đơn giản ({S['functions']} phép thử, commit `{C['code']}`); dòng 3 đã xử lý {N['swept'] + N['closed']}/{N['with_ids']} thao tác; còn {N['remaining']} thao tác của dòng 3 và phần dở của dòng 8 (b), (a), (c).")
c.brief(HEAD, "10. Acceptance criteria", f"Tiến độ ở lượt {at}: dòng 3 đạt cho mười thao tác và một thao tác ghi là không áp dụng; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» (còn {N['remaining']} thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8).")
c.brief(HEAD, "11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {at}: {S['skipped']} biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P['passed']} đạt.")
c.brief(HEAD, "14. Required evidence", f"Thêm ở lượt {at}: `$W/logs/AD-05d-sqlite.log` ({L['passed']} đạt, {L['skipped']} bỏ qua, {lsec} s), `AD-05d-postgres.log` ({psec} s), `AD-05d-mutation-task-red.log`, `AD-05d-mutation-workspace-red.log`, `AD-05d-ruff.log`, `AD-05d-default.log`.")
c.brief(HEAD, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế mở đầu bằng review quản trị rồi làm {N['remaining']} thao tác còn lại của dòng 3, rồi phần dở của dòng 8.")

# --- the archive and the lessons ----------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. Viết {S['functions']} phép thử cho dòng 3 trong `{TEST}`: tác vụ nội bộ của workforce, khóa yêu cầu khi tạo workspace, điểm thêm thành viên đã đóng (ghi là không áp dụng). Mã hiện tại giữ đúng trên các đường đã thử. Phép đối chứng: mỗi đột biến làm đúng phép thử tương ứng đỏ (1/1 và 1/1), đã hoàn nguyên. Đọc mã về `request_id`: khóa bấm trùng có phạm vi ở bốn chỗ, cách dùng ở `storyboard_distribution` chưa đọc. Dòng 3 đã xử lý {N['swept'] + N['closed']}/{N['with_ids']} thao tác. Không gọi mô hình ({calls['before']} trước, {calls['after']} sau). | `{C['code']}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C['code']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt ({psec} s); `$W/logs/AD-05d-*` | Lượt kế: review quản trị sau tám lượt, rồi {N['remaining']} thao tác còn lại của dòng 3, rồi phần dở của dòng 8 |")
c.decision(f"| {T['today']} | AD-05: điểm thêm thành viên ghi là «không áp dụng» trong ma trận thay vì viết phép thử âm cho một route đã đóng | Mã của route trả 410 trong mọi trường hợp sau kiểm tra vai trò, nên không có đường ghi nào để thử; phép thử ghi lại 410 và 404 làm bằng chứng | Bỏ qua route này không ghi gì (mất dấu trong kiểm kê) | Route mở lại trong tương lai thì phải viết phép thử trước khi mở | Vòng tự động |")
c.measure(f"| Bộ mặc định, cây `{C['code']}`, lượt {at} ngày {T['today']} | {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); thu thập {D['collected']}. `{TEST}` với `AMC_TEST_PG=1` trên lab: {P['passed']} đạt ({psec} s) |")
c.lesson("Một giả định về mã trạng thái phải đọc từ mã trước khi viết vào phép thử: tôi giả định người ngoài tenant nhận 403 ở điểm thêm thành viên, sản phẩm trả 404 để giấu sự tồn tại của tenant; viết sai giả định làm phép thử đỏ một lần vì lý do không phải lỗi sản phẩm.")
assert c.write() == "written"
open(REPO / MATRIX, "w", encoding="utf-8", newline="").write(meol.join(mrows))
print("matrix written")
