"""Run 22, closing: AD-05 stays IN_PROGRESS; row 3 of the matrix has tests for the four core routes and for the schema rule; new test floor.
Usage: r22.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing
from run_docs_lib import summary_of

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r22")
app = c.automation("AD-05b-automation-check.log")["app"]
calls = c.model_calls("AD-05b-model-before.txt", "AD-05b-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-12T(\d\d:\d\d)", c.log("AD-05b-lock.txt")).group(1))["started"]
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"), run=22, numbers=list(range(0, 25)), codes=[404, 201, 500, 422], fastapi="0.165")
assert head == "4fccc3f" and calls["used"] == 0, (head, calls)
c.commits("df49c6d", {"4fccc3f": ["tests/test_body_identifier_scope.py"]})
C = c.fact(code="4fccc3f", previous="4c30f0e")
TEST, MATRIX = "tests/test_body_identifier_scope.py", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
flat = lambda rel: open(REPO / rel, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def count(pattern, line):
    found = re.search(pattern, line)
    return int(found.group(1)) if found else 0


def arm(log):
    line, seconds = summary_of(c.log(log))
    return c.fact(**{log: {"passed": count(r"(\d+) passed", line), "failed": count(r"(\d+) failed", line),
                          "skipped": count(r"(\d+) skipped", line), "seconds": float(seconds)}})[log]


text = c.log("AD-05b-default.log")
D = arm("AD-05b-default.log")
assert re.search(r"default suite exit=0", text) and D["failed"] == 0 and D["passed"] == 649 and D["skipped"] == 350, D
D["subtests"] = int(re.search(r"(\d+) subtests passed", text).group(1))
D["collected"] = c.fact(collected=D["passed"] + D["skipped"])["collected"]
OLD = c.fact(old_passed=644, old_skipped=346, old_collected=990)
S = c.fact(functions=len(re.findall(r"^def test_", flat(TEST), re.M)), variants=D["passed"] - OLD["old_passed"], skipped=D["skipped"] - OLD["old_skipped"])
assert S["functions"] == 2 and S["variants"] == 5 and S["skipped"] == 4 and D["subtests"] == 43, (S, D)
P, L, RED, REDS = arm("AD-05b-postgres.log"), arm("AD-05b-sqlite.log"), arm("AD-05b-mutation-main-red.log"), arm("AD-05b-mutation-schema-red.log")
assert P["passed"] == 9 and P["failed"] == 0 and L["passed"] == 5 and RED["failed"] == 2 and REDS["failed"] == 5, (P, L, RED, REDS)
routes = json.loads((W / "evidence" / "AD-05" / "body-id-routes.json").read_text(encoding="utf-8"))
swept = ("brands", "campaigns", "deliverables", "actions")
covered = [row for row in routes if row["method"] == "post" and row["path"] in {f"/api/tenants/{{tenant_id}}/{name}" for name in swept}]
assert len(covered) == len(swept) and all(row["ids"] for row in covered), covered
assert not [row for row in routes if "tenant_id" in row["ids"]], "a body carries tenant_id"
N = c.fact(operations=len(routes), with_body=sum(1 for row in routes if row["model"] != "(none)"), with_ids=sum(1 for row in routes if row["ids"]), swept=len(covered))
N["remaining"] = c.fact(remaining=N["with_ids"] - N["swept"])["remaining"]
assert (N["operations"], N["with_body"], N["with_ids"], N["remaining"]) == (157, 63, 24, 20), N
sec, psec, lsec = (f"{value:.2f}".replace(".", ",") for value in (D["seconds"], P["seconds"], L["seconds"]))
F = TEST + "::"
c.fact(prefix="AD-05b")

# --- the matrix document: new lines only, added to the part of AD-05 before the re-check section --------------------------
matrix = open(REPO / MATRIX, encoding="utf-8", newline="").read()
meol = "\r\n" if "\r\n" in matrix else "\n"
mrows = matrix.split(meol)
assert "test_body_identifier_scope" not in matrix
at_kiem = next(n for n, line in enumerate(mrows) if line.startswith("## Kiểm lại"))
ADD = [
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_foreign_identifier_in_body_is_refused_and_changes_nothing` (4 biến thể: nhãn hiệu, chiến dịch, tài liệu, hành động) | đạt | đạt | Thân yêu cầu của tenant A mang mã đối tượng của tenant B (khách hàng, nhãn hiệu, chiến dịch): trả 404, danh sách của cả hai tenant không đổi; phép đối chứng dương: cùng thân đó với mã của chính A trả 201 và chỉ thêm vào tenant A. Phép đối chứng: gỡ kiểm tra ở route nhãn hiệu và chiến dịch thì 2/2 biến thể đó đỏ (`$W/logs/AD-05b-mutation-main-red.log`; cơ sở dữ liệu SQLite từ chối chèn bằng lỗi ràng buộc khóa ngoài), đã hoàn nguyên |",
    f"| {T['run']} | `{C['code']}` | 3 | `{F}test_no_request_body_carries_a_tenant_identifier` (đọc schema OpenAPI của chính ứng dụng; một phép thử, không theo nhánh cơ sở dữ liệu) | đạt | đạt (cùng phép thử) | Trong {N['with_body']} mô hình thân JSON của {N['operations']} thao tác, không mô hình nào có trường `tenant_id`; phép đối chứng: thêm trường `tenant_id` vào một mô hình thì phép thử đỏ (`$W/logs/AD-05b-mutation-schema-red.log`), đã hoàn nguyên |",
    "",
    f"Mức phủ của dòng 3 sau lượt {T['run']} (dòng gốc ở bảng trên giữ nguyên): «có» cho bốn route tạo mới lõi của `app/main.py` và cho quy tắc «tenant không bao giờ lấy từ thân yêu cầu». Kiểm kê từ schema OpenAPI (`$W/evidence/AD-05/body-id-routes.json`): {N['operations']} thao tác, {N['with_body']} có thân JSON, {N['with_ids']} có trường mã định danh trong thân; {N['swept']} đã có phép thử quét, {N['remaining']} chưa có (quyền khách hàng của thành viên, lời mời, brief và tác vụ nội bộ của workforce, quyền duyệt, tri thức, không gian nghiệp vụ, dẫn chứng nội dung, bàn giao Studio, kế hoạch của engine, điều phối sandbox, phân phối storyboard).",
    "",
]
problems = [issue for line in ADD for issue in c._check(line)]
assert not problems, problems
mrows[at_kiem:at_kiem] = ADD

# --- the ledger --------------------------------------------------------------------------------------------------------------
i = c._line("| Sàn test |")
row = c.rows[i]
a, b = row.index("Mặc định (SQLite): "), row.index("Lý do ghi ở trường 11 của phiếu AD-05.") + len("Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", row[a:b], f"Mặc định (SQLite): chạy lại ở lượt {at} ngày {T['today']} trên cây `{C['code']}` (thêm {S['variants']} phép thử của `{TEST}`, không đổi tệp dưới `app/`): {D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s). So với sàn trước đó ({OLD['old_passed']} đạt, {OLD['old_skipped']} bỏ qua): thêm {S['variants']} phép thử đạt và {S['skipped']} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({P['passed']} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", re.search(r"từ đó đến lượt \d\d:\d\d ngày 12/12/2026 không lượt nào", c.rows[c._line("| Sàn test |")]).group(0), f"từ đó đến lượt {at} ngày {T['today']} không lượt nào")
first8 = re.search(r"dòng 8 có phép thử từ lượt (\d\d:\d\d)\)", c.rows[c._line("| Milestone |")]).group(1)
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày {T['today']}. Đã làm: dòng 8 phần một (lượt {first8}), dòng 3 nhóm lõi (lượt {at}: bốn route tạo mới của `app/main.py` và quy tắc không nhận tenant từ thân yêu cầu, `{TEST}`). Việc dang, làm tiếp theo thứ tự này: dòng 3 còn {N['remaining']} thao tác có mã định danh trong thân; phần dở của dòng 8 (b), (a), (c); dòng 1, 2, 4, 7 và phép thử ở cấp SQL. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |", f"| Việc kế | `AD-05` tiếp tục: (1) dòng 3, {N['remaining']} thao tác còn lại có mã định danh trong thân yêu cầu (danh sách ở `$W/evidence/AD-05/body-id-routes.json`): quyền khách hàng của thành viên, lời mời, brief và tác vụ nội bộ của workforce, quyền duyệt, tri thức, không gian nghiệp vụ, dẫn chứng nội dung, bàn giao Studio, kế hoạch của engine, điều phối sandbox, phân phối storyboard; mỗi thao tác: mã của người khác bị từ chối và không đổi gì, kèm phép đối chứng dương. (2) Phần dở của dòng 8: dòng log của server khi lỗi cơ sở dữ liệu (engine chưa đặt `hide_parameters`, «theo mã»), các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực. (3) Các trường hợp còn thiếu của dòng 1, 2, 4, 7. (4) Phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context`. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py append` trước phép thử phụ thuộc adapter. Chờ chủ dự án: XD-02 (chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình ({calls['before']} trước, {calls['after']} sau). Viết {S['functions']} hàm phép thử cho dòng 3 của ma trận trong `{TEST}`: mã đối tượng của tenant B trong thân yêu cầu của tenant A bị trả 404 ở bốn route tạo mới lõi và không đổi danh sách của bên nào; không mô hình thân yêu cầu nào của {N['operations']} thao tác mang trường `tenant_id`. Mã hiện tại giữ đúng trên các đường đã thử. Phép đối chứng: gỡ kiểm tra ở hai route thì 2/2 biến thể đó đỏ; thêm trường `tenant_id` vào một mô hình thì phép thử schema đỏ; đã hoàn nguyên. Bộ mặc định trên cây `{C['code']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({sec} s); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt. Số bỏ qua tăng từ {OLD['old_skipped']} lên {D['skipped']} vì nhánh PostgreSQL của tệp mới bỏ qua khi `AMC_TEST_PG` không đặt |")
c.swap("| Lịch |", "Hai mươi mốt lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau ba lượt có tiến triển nữa",
       "Hai mươi hai lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau hai lượt có tiến triển nữa")
c.swap("| Lịch |", "(lần kiểm gần nhất 12/12/2026 lúc 00:25)", f"(lần kiểm gần nhất 12/12/2026 lúc {app['checked']})")
c.swap("| Milestone |", re.search(r"dòng 8 có phép thử từ lượt \d\d:\d\d\)", c.rows[c._line("| Milestone |")]).group(0)[:-1], f"dòng 8 có phép thử từ lượt {re.search(r'dòng 8 có phép thử từ lượt (\d\d:\d\d)\)', c.rows[c._line('| Milestone |')]).group(1)}, dòng 3 có phép thử cho bốn route lõi và cho quy tắc không nhận tenant từ thân yêu cầu từ lượt {at}")
c.swap("| AD-05 |", "còn dòng 3, 1, 2, 4, 7, 9 và phần dở của dòng 8 | IN_PROGRESS", f"lượt {at} ngày {T['today']}: dòng 3 có phép thử cho bốn route lõi và cho quy tắc không nhận tenant từ thân yêu cầu ở `{TEST}` (`{C['code']}`), đạt trên SQLite và PostgreSQL lab; còn {N['remaining']} thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8 | IN_PROGRESS")
c.replace("**Checkpoint cho lượt kế", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: `AD-05` theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», trường 6 và 15 của phiếu AD-05 ở mục 8, cột «Còn thiếu» của dòng 3 và phần «Dòng thêm bởi AD-05» trong `{MATRIX}`, danh sách thao tác còn lại ở `$W/evidence/AD-05/body-id-routes.json`, phép thử mẫu `tests/test_body_identifier_scope.py`. Việc của lượt: dòng 3 còn {N['remaining']} thao tác có mã định danh trong thân, mỗi nhóm một phép thử có phép đối chứng dương; nếu lộ ra lỗi thật thì ghi log phép thử đỏ trước khi sửa. Chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định. Không gọi mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; sau phép thử ở nhánh PostgreSQL không còn tiến trình pytest. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py`, không viết script chốt mới. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.counters(22, 22, 0, 5, 6, 22, "Sau một lần review 8; review gần nhất ở đầu lượt 23:42 ngày 11/12/2026")
i7, i8 = (next(n for n, line in enumerate(c.rows) if line.startswith(h)) for h in ("## 7.", "## 8."))
states = [line.rstrip().rstrip("|").rstrip().rsplit("|", 1)[-1].strip() for line in c.rows[i7:i8] if line.startswith("| AD-")]
I = c.fact(items=len(states), done=states.count("DONE"), opened=states.count("OPEN"), working=states.count("IN_PROGRESS"), blocked=states.count("BLOCKED-OWNER"))
assert (I["items"], I["done"], I["opened"], I["working"], I["blocked"]) == (54, 13, 37, 1, 3), I
HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
c.brief(HEAD, "6. Scope", f"Tiến độ ở lượt {at} ngày {T['today']}: dòng 3 có phép thử cho bốn route tạo mới lõi và cho quy tắc không nhận tenant từ thân yêu cầu ({S['functions']} hàm phép thử, commit `{C['code']}`); còn {N['remaining']} thao tác của dòng 3 và phần dở của dòng 8 (b), (a), (c).")
c.brief(HEAD, "10. Acceptance criteria", f"Tiến độ ở lượt {at}: dòng 3 đạt cho bốn route lõi; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» (còn {N['remaining']} thao tác của dòng 3, dòng 1, 2, 4, 7, 9 và phần dở của dòng 8).")
c.brief(HEAD, "11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {at}: {S['skipped']} biến thể nhánh PostgreSQL của `tests/test_body_identifier_scope.py` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P['passed']} đạt (gồm cả phép thử schema).")
c.brief(HEAD, "14. Required evidence", f"Thêm ở lượt {at}: `$W/logs/AD-05b-sqlite.log` ({L['passed']} đạt, {L['skipped']} bỏ qua, {lsec} s), `AD-05b-postgres.log` ({psec} s), `AD-05b-mutation-main-red.log`, `AD-05b-mutation-schema-red.log`, `AD-05b-ruff.log`, `AD-05b-default.log`; `$W/evidence/AD-05/body-id-routes.json` (kiểm kê từ schema OpenAPI).")
c.brief(HEAD, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế làm {N['remaining']} thao tác còn lại của dòng 3 trước, rồi phần dở của dòng 8.")

# --- the archive and the lessons ----------------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. Kiểm kê từ schema OpenAPI: {N['operations']} thao tác, {N['with_body']} có thân JSON, {N['with_ids']} có trường mã định danh trong thân, không thao tác nào nhận `tenant_id` từ thân. Viết {S['functions']} hàm phép thử cho dòng 3 trong `{TEST}`: mã đối tượng của tenant B trong thân yêu cầu của tenant A bị trả 404 ở bốn route tạo mới lõi, danh sách của cả hai bên không đổi, phép đối chứng dương trả 201 chỉ ở tenant A; phép thử schema: không mô hình thân nào mang `tenant_id`. Mã hiện tại giữ đúng trên các đường đã thử. Phép đối chứng: gỡ kiểm tra ở hai route thì 2/2 biến thể đó đỏ (cơ sở dữ liệu SQLite từ chối chèn bằng lỗi ràng buộc khóa ngoài, nghĩa là còn một lớp phòng thủ thứ hai; lớp này chưa được thử riêng trên PostgreSQL); thêm trường `tenant_id` vào một mô hình thì phép thử schema đỏ; đã hoàn nguyên. Không gọi mô hình ({calls['before']} trước, {calls['after']} sau). | `{C['code']}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C['code']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt ({psec} s); `$W/logs/AD-05b-*` | AD-05: {N['remaining']} thao tác còn lại của dòng 3, rồi phần dở của dòng 8, rồi dòng 1, 2, 4, 7, 9 |")
c.decision(f"| {T['today']} | AD-05: lượt kế hoàn tất dòng 3 (còn {N['remaining']} thao tác có mã định danh trong thân) trước khi làm phần dở của dòng 8; dòng 3 bắt đầu bằng bốn route tạo mới lõi của `app/main.py` cộng một phép thử đọc schema («không thân yêu cầu nào mang `tenant_id`») | Một dòng yêu cầu trọn có phép thử ở mọi thao tác có giá trị hơn hai dòng làm dở; phép thử schema giữ được quy tắc chung cho cả {N['with_body']} mô hình thân với chi phí bằng không, còn quét tay từng thao tác thì phải dựng dữ liệu riêng | Làm phần dở của dòng 8 trước (log của server) là việc hệ thống hơn nhưng để dòng 3 mở thêm một lượt | Phép thử schema chỉ bắt trường tên đúng là `tenant_id`; một trường mang tên khác với ý nghĩa tenant thì không bị bắt | Vòng tự động |")
c.measure(f"| Bộ mặc định, cây `{C['code']}`, lượt {at} ngày {T['today']} | {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec} s); thu thập {D['collected']}. `{TEST}` với `AMC_TEST_PG=1` trên lab: {P['passed']} đạt ({psec} s) |")
c.lesson("Mỗi đột biến cho phép đối chứng nên chạy riêng: gộp hai đột biến làm bốn biến thể đỏ vì tác dụng phụ của đột biến thứ hai (trường `tenant_id` trong mô hình làm yêu cầu tạo nhãn hiệu lỗi 500), che mất việc biến thể nào đỏ vì lý do gì.")
c.lesson(f"Để kiểm kê route và mô hình thân yêu cầu, đọc `app.openapi()` thay vì đối tượng route: ở FastAPI {T['fastapi']} thuộc tính `body_params` không còn cho biết kiểu mô hình qua `type_` hay `type`.")
assert c.write() == "written"
open(REPO / MATRIX, "w", encoding="utf-8", newline="").write(meol.join(mrows))
print("matrix written")
