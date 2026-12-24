"""Run 34, closing: the fourth eight-run review, the workspace-brief scope test of matrix row 3 (group one), AD-05 stays IN_PROGRESS; new test floor.
Usage: r34.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing, NUMBER
from run_docs_lib import summary_of

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
MATRIX = "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
PREFIX, TEST = "AD-05n", "tests/test_workspace_brief_scope.py"
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
c = Closing(REPO, W, DRY, "r34")
c.tally_folded()
started = c.fact(started=re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", c.log(PREFIX + "-lock.txt")).group(1))["started"]
T = c.clock()
at = T["at"]
T = c.fact(**T, today=datetime.now().strftime("%d/%m/%Y"), run=34, numbers=list(range(0, 60)), codes=[404, 201, 200, 409, 422, 500, 410, 403, 27],
           base="4d1f948", until="7cac41c", review_no=4, floors=[1016, 657, 359, 1028, 663, 365])
F = c.fact(**json.loads((W / "evidence" / "AD-05" / "review8-4-facts.json").read_text(encoding="utf-8")))
SHARE = c.fact(share=round(F["suite_total"] / 60 / F["total"] * 100))["share"]
MINUTES = c.fact(suite_minutes=round(F["suite_total"] / 60))["suite_minutes"]
MEAN = f"{F['mean']:.1f}".replace(".", ",")
c.fact(review32_mean="21,9")
app = c.automation(PREFIX + "-automation-check.log")["app"]
calls = c.model_calls(PREFIX + "-model-before.txt", PREFIX + "-model-after.txt")
head = c.head()
assert head["head"] == "3bace04" and head["backup"] == "7cac41c" and calls["calls"]["used"] == 0, head
c.commits("7cac41c", {"3bace04": [TEST]})
C = c.fact(code="3bace04", previous="e431aae")


def count(pattern, line):
    found = re.search(pattern, line)
    return int(found.group(1)) if found else 0


def arm(log):
    line, seconds = summary_of(c.log(log))
    return c.fact(**{log: {"passed": count(r"(\d+) passed", line), "failed": count(r"(\d+) failed", line), "skipped": count(r"(\d+) skipped", line), "seconds": float(seconds)}})[log]


def sec(values):
    return f"{values['seconds']:.2f}".replace(".", ",")


text = c.log(PREFIX + "-default.log")
D = arm(PREFIX + "-default.log")
assert re.search(r"default suite exit=0", text) and D["failed"] == 0, (D, text[-300:])
D["subtests"] = int(re.search(r"(\d+) subtests passed", text).group(1))
assert D["subtests"] == 43, D
D["collected"] = c.fact(collected=D["passed"] + D["skipped"])["collected"]
OLD = c.fact(old_passed=663, old_skipped=365, old_collected=1028)
assert D["collected"] - OLD["old_collected"] == 2 and (D["passed"], D["skipped"]) == (664, 366), D
S = c.fact(functions=1, passed_added=D["passed"] - OLD["old_passed"], skipped_added=D["skipped"] - OLD["old_skipped"])
P, L, M = arm("AD-05n-postgres.log"), arm("AD-05n-sqlite.log"), arm("AD-05n-mutation-brief-red.log")
assert (P["passed"], P["failed"], L["passed"], L["failed"], M["passed"], M["failed"]) == (2, 0, 1, 0, 0, 1), (P, L, M)
DOCS = F["by"]["docs"][0]
K = F["kinds"]

# --- the fourth eight-run review, written above the earlier reviews -----------------------------------------------------------------
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {T['review_no']}) · viết lúc {at} ngày {T['today']} ở đầu lượt AD-05 · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    "",
    f"Phạm vi: tám lượt định kỳ có tiến triển từ lượt ghi giờ mở lúc {F['first']} đến lượt đóng lúc {F['last']}. Số lấy bằng script từ bảng lượt, từ Git (`{T['base']}` đến `{T['until']}`) và từ mã; script ở `$W/tmp/r34_facts.py`, kết quả ở `$W/evidence/AD-05/review8-4-facts.json`. Phần chiến lược (tầm nhìn, nhu cầu thị trường, chi phí, giả định chưa kiểm) đã ghi ở lần rà 32 ngay phía trên, không lặp lại.",
    "",
    f"1. **Giá trị đã tạo.** (a) Tiêu chí (4) của M3 đạt: phép thử âm ở cấp SQL cho chính sách chèn `review_plan_context` (lượt 26). (b) Ma trận có thêm phép thử cho dòng 4, 7, 2, 1 và cho hai route của dòng 3 (kế hoạch engine, ủy quyền tri thức): {F['test_files']} tệp, {F['test_total']} phép thử, đều đạt trên SQLite và PostgreSQL lab, có phép đối chứng dương và kiểm đột biến. (c) Không lỗi lộ ra nào trong tám lượt này. (d) Mục 12 của sổ được cập nhật (lượt 32); lần rà 32 viết xong kèm đề xuất G-8 (lượt 33). (e) Bộ mặc định từ {T['floors'][0]} lên {T['floors'][3]} phép thử thu thập ({T['floors'][1]} lên {T['floors'][4]} đạt).",
    "",
    f"2. **Thời gian.** Tám lượt này dùng {F['total']} phút theo giờ ghi ở bảng lượt, theo {F['runs'] - 1} dòng lượt (một dòng {F['excluded'][0]} không tính vì gồm thời gian máy khởi động lại giữa lượt); tám lượt trước dùng {F['previous_total']} phút. Trung bình {MEAN}, dài nhất {F['longest']}, không lượt nào trên 20 phút. Bộ mặc định chạy {F['suite_runs']} lần, tổng {F['suite_total']} giây ({MINUTES} phút), chiếm {SHARE}% thời gian; một lần nhanh nhất {F['suite_min']} giây, chậm nhất {F['suite_max']} giây (lượt 32, máy có tải).",
    "",
    f"3. **Vấn đề lặp lại.** (a) Phép thử âm không đỏ ở đột biến: {F['not_red_rows']} lần trong bảy phép thử của tám lượt (lượt 28: đột biến đối xứng, không thể đỏ theo thiết kế; lượt 32: hai lớp kiểm tra cùng trả 404); phép thử của lượt này cũng gặp phải và đã xử lý trong lượt. Cách xử lý đã thành thói quen: tìm một kiểm tra do thân yêu cầu điều khiển và nằm giữa hai lớp. (b) Sự cố vận hành: máy khởi động lại giữa lượt (lượt 26); lệnh shell in nhầm biến môi trường (lượt 31), đã xoay vòng lab; máy có tải làm bộ mặc định chậm gần gấp đôi (lượt 32). (c) Bản nháp đặc tả chốt mỗi lượt vẫn cần một đến ba lần sửa trước khi dùng (tiêu đề phiếu, số không có nguồn, đếm ngược review); lint của công cụ chốt bắt hết.",
    "",
    f"4. **Quá phức tạp.** Không ở công cụ: một script chốt dùng chung cho lượt thêm phép thử, một thư viện cho lượt có review. Có ở khối lượng ghi chép: tài liệu thêm {DOCS} dòng trong tám lượt; trường 6, 10, 11, 14, 15 của phiếu AD-05 dài thêm sau mỗi lượt. Chấp nhận tới khi đóng AD-05, khi đó phiếu chuyển sang lưu trữ phần E và chỉ ma trận giữ chi tiết.",
    "",
    "5. **Đào sâu một trường hợp.** Có: bảy trong tám lượt, mỗi lượt một phép thử âm cho AD-05. Đây là việc bắt buộc của M3 nhưng nhịp chậm; đã đổi sang làm theo nhóm từ lượt này (hai route trong một phép thử), còn ba nhóm.",
    "",
    "6. **Chức năng quan trọng đang bị bỏ.** Như ba lần trước: (a) vòng khách duyệt hoặc từ chối bản bàn giao (AD-42); (b) văn phong bản cho khách (AD-25); (c) bốn module của giai đoạn 3 (AD-06 đến AD-09) chưa bắt đầu; (d) nghiên cứu nhu cầu người dùng (AD-20), đang chờ đề xuất G-8.",
    "",
    f"7. **Test chỉ chứng minh fixture.** {F['test_total']} phép thử mới của tám lượt đều là phép thử quyền: từ chối ở phía âm, một đối chứng dương ở phía dương, một đột biến. Phần dễ tự đánh lừa là đột biến: hai phép thử ban đầu không đỏ, tức không nhận ra việc bỏ một lớp kiểm tra. Điểm chưa kiểm: các đối chứng dương chỉ chứng minh bằng mã trạng thái, chưa có phép thử nào cho thấy người dùng thật dùng được đường dương đó.",
    "",
    f"8. **Đơn giản hóa.** (a) Nhóm thao tác còn lại của dòng 3 theo loại tài nguyên (đã quyết ở lần rà 32). (b) Một script quét đặc tả dùng chung (`$W/tmp/spec_scan.py`). (c) Bài học: từ {F['lessons_then']} lên {F['lessons_now']} trong tám lượt; từ giờ chỉ ghi bài học đổi được hành động của lượt sau.",
    "",
    "9. **Chuyển trọng tâm.** Không. Thứ tự giữ như lần rà 32 đã kết luận: xong phần còn lại của dòng 3 (ba nhóm), rồi phần dở của dòng 8, rồi đối chiếu năm tiêu chí của M3 và viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao, rồi bốn module của giai đoạn 3.",
    "",
    f"10. **Đổi cách làm từ lượt này.** (1) Đột biến hẹp chạy trước khi ghi kết quả đột biến; không đỏ thì tìm quan sát phân biệt hoặc ghi rõ là không đỏ. (2) Dòng 3 làm theo ba nhóm còn lại, mỗi nhóm một lượt. (3) Bài học chỉ ghi khi đổi được hành động. (4) Sau dòng 3 và dòng 8, viết báo cáo đóng M3. {F['commits']} commit của tám lượt: {K['documents only']} chỉ tài liệu, {K['tests and documents']} có phép thử, không commit nào chạm tệp dưới `app/` hay `migrations/`.",
]
c.review(REVIEW)

# --- the matrix document: new lines before the re-check section ---------------------------------------------------------------------
matrix = open(REPO / MATRIX, encoding="utf-8", newline="").read()
meol = "\r\n" if "\r\n" in matrix else "\n"
mrows = matrix.split(meol)
assert TEST not in matrix, "the matrix already names the test file"
ADD = [
    f"| {T['run']} | `{C['code']}` | 3 | `{TEST}::test_workspace_brief_of_another_scope_cannot_be_used_here` | đạt | đạt | Mã định danh trong thân yêu cầu của hai route marketing của không gian làm việc (`workspace_brief_id` ở `/readiness` và `/manifests`): brief làm việc của tenant khác thì nhận 404 ở cả hai route; brief của chính tenant nhưng nêu dưới nhãn hiệu khác trong cùng tenant cũng nhận 404; claim trùng (vốn bị trả 409) vẫn nhận 404 khi brief là của scope khác, tức kiểm tra phạm vi chạy trước mọi kiểm tra nội dung. Đối chứng: brief của chính mình dưới nhãn hiệu của mình trả «sẵn sàng» và 201; claim trùng trả 409 |",
    "",
    f"Phép đối chứng của lượt {T['run']} (đã hoàn nguyên): tra brief theo mã, ngoài phạm vi và người sở hữu, thì phép thử đỏ (1/1): với claim trùng mã trả về đổi thành 409, tức yêu cầu đã đi tới kiểm tra nội dung với brief của tenant khác. Bản phép thử không có yêu cầu claim trùng thì đột biến này không làm đỏ, vì tầng thứ hai (các revision mà brief trỏ tới, tra theo phạm vi của người gọi) cũng trả 404. Dòng 3 sau lượt {T['run']}: còn 9 thao tác, ba nhóm (tài liệu và studio content; sandbox; sản xuất studio).",
    "",
]
problems = [issue for line in ADD if line for issue in c._check(line)]
assert not problems, problems

# --- the ledger: test floor, state rows, counters ------------------------------------------------------------------------------------
i = c._line("| Sàn test |")
row = c.rows[i]
a, b = row.index("Mặc định (SQLite): "), row.index("Lý do ghi ở trường 11 của phiếu AD-05.") + len("Lý do ghi ở trường 11 của phiếu AD-05.")
FLOOR = (f"Mặc định (SQLite): chạy lại ở lượt {at} ngày {T['today']} trên cây `{C['code']}` (thêm {S['functions']} phép thử của `{TEST}`, không đổi tệp dưới `app/`): {D['collected']} phép thử thu thập, "
         f"{D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec(D)} s). So với sàn trước đó ({OLD['old_passed']} đạt, {OLD['old_skipped']} bỏ qua): thêm {S['passed_added']} phép thử đạt và "
         f"{S['skipped_added']} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, và đo riêng trên lab ({P['passed']} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", row[a:b], FLOOR)
c.swap("| Kiểm thử |", re.search(r"Mặc định \d+ phép thử trên SQLite: \d+ đạt, \d+ bỏ qua, 0 lỗi, 0 xfail, \d+ subtest đạt \(lượt \d\d:\d\d ngày 12/12/2026, cây `[0-9a-f]{7}`;", c.rows[c._line("| Kiểm thử |")]).group(0),
       f"Mặc định {D['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {at} ngày {T['today']}, cây `{C['code']}`;")
c.swap("| Milestone |", "snapshot của scope khác trong thân yêu cầu không được ủy quyền ở đây và luôn nhận 404 dù digest đúng hay sai, đạt trên SQLite và PostgreSQL lab) |",
       f"snapshot của scope khác trong thân yêu cầu không được ủy quyền ở đây và luôn nhận 404 dù digest đúng hay sai, đạt trên SQLite và PostgreSQL lab; hai route marketing của không gian làm việc thuộc dòng 3 có phép thử từ lượt {at}: brief làm việc của scope khác trong thân yêu cầu không dùng được ở đây, đạt trên SQLite và PostgreSQL lab) |")
c.swap("| Lịch |", re.search(r"Ba mươi ba lượt định kỳ có tiến triển tính đến lượt này;.*?lần rà 32 gần nhất ở đầu lượt \d\d:\d\d ngày 12/12/2026", c.rows[c._line("| Lịch |")]).group(0),
       f"Ba mươi bốn lượt định kỳ có tiến triển tính đến lượt này; sáu lượt không có khóa; review 8 gần nhất ở đầu lượt {at} ngày {T['today']}, review kế tiếp sau tám lượt có tiến triển nữa; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026")
c.swap("| Lịch |", re.search(r"\(lần kiểm gần nhất 12/12/2026 lúc \d\d:\d\d\)", c.rows[c._line("| Lịch |")]).group(0), f"(lần kiểm gần nhất 12/12/2026 lúc {app['checked']})")
c.swap("| AD-05 |", re.search(r"còn 11 thao tác của dòng 3.*?\| IN_PROGRESS \|$", c.rows[c._line("| AD-05 |")]).group(0),
       f"lượt {at} ngày {T['today']}: nhóm một của dòng 3 (hai route marketing của không gian làm việc) có phép thử ở `{TEST}` (`{C['code']}`), đạt trên SQLite và PostgreSQL lab; còn 9 thao tác của dòng 3, phần dở của dòng 8, nhánh «khối đúng được chấp nhận» của chính sách, các đường workforce còn lại của dòng 4 và dòng 7, các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant | IN_PROGRESS |")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: review quản trị tám lượt (lần thứ tư) ở đầu lượt, kết luận ở lưu trữ phần A; phép thử nhóm một của dòng 3 trong `{TEST}` (`{C['code']}`): brief làm việc của scope khác trong thân yêu cầu không dùng được ở hai route marketing của không gian làm việc, đạt trên SQLite và PostgreSQL lab, đỏ ở đột biến. Việc dang, làm tiếp: 9 thao tác còn lại của dòng 3 theo ba nhóm; phần dở của dòng 8 (a), (c); nhánh «khối đúng được chấp nhận» của chính sách; các đường workforce còn lại của dòng 4 và dòng 7; các đường duyệt khác của dòng 2; phần ghi tri thức giữa hai tenant. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |",
          f"| Việc kế | `AD-05` theo thứ tự rủi ro đã ghi ở review lần thứ ba và lần thứ tư (lưu trữ phần A): (1) 9 thao tác còn lại của dòng 3, ba nhóm (danh sách ở `$W/evidence/AD-05/body-id-routes.json`): tài liệu và studio content, bốn thao tác (`content-evidence/resolutions`, `research-instructions` với `statement_id`; `studio/content-handoff` với `recipient_id`; `studio/content-handoff/product-guide` với `receipt_id`); sandbox, một thao tác (`sandbox/dispatch` với `action_id`, `plan_id`, `request_id`); sản xuất studio, bốn thao tác (`visits`; `storyboard-distributions` và `visits`, `submissions` của nó). Mỗi nhóm: đọc kiểm tra trong handler trước, từ chối ở mọi thao tác của nhóm, một phép đối chứng dương cho mỗi loại thân yêu cầu, chạy trên SQLite và PostgreSQL lab. Kiểm đột biến: `$W/tmp/code_mutate.py` với một tệp JSON, nằm trên đường được thử; chạy đột biến hẹp trước khi ghi kết quả, phải làm đỏ; nếu không đỏ thì tìm một kiểm tra do thân yêu cầu điều khiển và nằm giữa hai lớp làm quan sát phân biệt, hoặc ghi rõ là không đỏ; không chạy đột biến khi bộ mặc định đang chạy; tệp chẩn đoán tạm xóa ngay sau khi dùng. (2) phần dở của dòng 8: các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực; (3) bổ sung của phép thử ở cấp SQL: nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`, cần một run đã lưu có commission; (4) các đường workforce còn lại của dòng 4 và dòng 7 (registry binding, DAG); (5) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. Sau (1) và (2): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao. Nếu chủ dự án duyệt G-8: soạn phiếu ở mục 8 cho đề tài đầu tiên của AD-20 rồi dành trọn một lượt cho đề tài đó. Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON cho lượt thêm phép thử (mẫu `$W/tmp/r32.json`, quét bằng `$W/tmp/spec_scan.py`); `$W/tmp/run_close.py` với script của lượt cho lượt có review (mẫu `$W/tmp/r34.py`); chạy `--dry` và đọc bản xem trước rồi mới ghi. Bài học chỉ ghi khi đổi được hành động của lượt sau. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi `migrate` (hai container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng (xảy ra một lần ở lượt 31). Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7 và đề xuất G-8. Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), review quản trị tám lượt (lần thứ tư) ở đầu lượt: tám lượt dùng {F['total']} phút, {F['commits']} commit, không commit nào chạm mã sản phẩm, bộ mặc định chiếm {SHARE}% thời gian; các phát hiện và đổi cách làm ghi ở lưu trữ phần A. Phép thử nhóm một của dòng 3 trong `{TEST}`: brief làm việc của tenant khác, hoặc của chính tenant dưới nhãn hiệu khác, nhận 404 ở cả hai route marketing của không gian làm việc; claim trùng vẫn nhận 404 khi brief là của scope khác. Đột biến làm đỏ nhờ yêu cầu claim trùng; không có yêu cầu đó thì không đỏ vì tầng thứ hai cũng trả 404. Không gọi mô hình. Bộ mặc định trên cây `{C['code']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({sec(D)} s); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt ({sec(P)} s) |")
c.replace("**Checkpoint cho lượt kế",
          f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: `AD-05`, nhóm hai của dòng 3 (tài liệu và studio content, bốn thao tác) theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», trường 6 và 15 của phiếu AD-05 ở mục 8, phần «Dòng thêm bởi AD-05» trong `{MATRIX}`. Không mở đầu bằng review: review tám lượt vừa viết ở lượt này, lần rà 32 ở lượt trước. Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r32.json`, quét bằng `$W/tmp/spec_scan.py`), chạy `--dry` trước; kiểm đột biến dùng `$W/tmp/code_mutate.py` với một tệp JSON, chạy trước khi ghi kết quả và phải làm đỏ. Chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định khi có thay đổi mã. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: `amc-auto-pg` đang chạy (dựng lại ở lượt 09:46 ngày 12/12/2026 với tệp env mới, lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md). Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.counters(34, 34, 0, 6, 0, 1, f"Sau review quản trị lần thứ tư; review gần nhất ở đầu lượt {at} ngày {T['today']}")


def brief_trusted(field):
    start = c._line(BRIEF)
    end = next(n for n in range(start + 1, len(c.rows)) if c.rows[n].startswith(("### ", "## ")))
    c.trusted.update(m.group(0).replace(" ", "") for n in range(start, end) if c.rows[n].startswith(f"| {field} |") for m in NUMBER.finditer(c.rows[n]))


brief_trusted("6. Scope")
c.brief(BRIEF, "6. Scope", f"Lượt {at} ngày {T['today']}: review quản trị tám lượt (lần thứ tư) ở đầu lượt; nhóm một của dòng 3 có phép thử ({S['functions']} phép thử cho hai route, commit `{C['code']}`), đạt trên SQLite và PostgreSQL lab; còn 9 thao tác của dòng 3 (ba nhóm), phần dở của dòng 8, nhánh «khối đúng được chấp nhận» ở cấp SQL, các đường workforce còn lại của dòng 4 và dòng 7, các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant.")
brief_trusted("10. Acceptance criteria")
c.brief(BRIEF, "10. Acceptance criteria", f"Tiến độ lượt {at}: dòng 3 đạt cho mười ba thao tác và một thao tác ghi là không áp dụng; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» (còn 9 thao tác của dòng 3, phần dở của dòng 8 và các đường chưa quét của dòng 1, 2, 4, 7).")
brief_trusted("11. Test requirements")
c.brief(BRIEF, "11. Test requirements", f"Lý do số bỏ qua tăng thêm ở lượt {at}: {S['skipped_added']} biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P['passed']} đạt ({sec(P)} s); nhánh SQLite: {L['passed']} đạt ({sec(L)} s). Kiểm đột biến trên SQLite: tra brief ngoài phạm vi và người sở hữu thì đỏ ({M['failed']} lỗi, {sec(M)} s) nhờ yêu cầu claim trùng; không có yêu cầu đó thì đột biến này không làm đỏ (đo hai lần trước khi bổ sung; log của hai lần đó bị ghi đè).")
brief_trusted("14. Required evidence")
c.brief(BRIEF, "14. Required evidence", f"Thêm ở lượt {at}: `$W/logs/AD-05n-sqlite.log`, `AD-05n-postgres.log`, `AD-05n-mutation-brief-red.log`, `AD-05n-diag-mutated.log` (chẩn đoán tạm dưới đột biến), `AD-05n-ruff.log`, `AD-05n-default.log`, `AD-05n-facts.log`; `$W/evidence/AD-05/` giữ bản sao của `r34-mutation-brief.json`, `r34.py`, `r34_facts.py` và `review8-4-facts.json`.")
brief_trusted("15. Stop, rollback, handoff")
c.brief(BRIEF, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế làm nhóm hai của dòng 3 (tài liệu và studio content, bốn thao tác), không mở đầu bằng review; lab đang chạy, container mô hình không chạy.")
c.journal(f"| 2026-12-12, {started} đến {at} | AD-05 | Review quản trị tám lượt (lần thứ tư): tám lượt dùng {F['total']} phút, {F['commits']} commit, không commit nào chạm mã sản phẩm; các phát hiện và đổi cách làm ghi ở khối review phía trên. Phép thử nhóm một của dòng 3 trong `{TEST}`: brief làm việc của tenant khác, hoặc của chính tenant dưới nhãn hiệu khác, nhận 404 ở cả hai route marketing của không gian làm việc; claim trùng vẫn nhận 404 khi brief là của scope khác. Đột biến (tra brief ngoài phạm vi) làm đỏ nhờ yêu cầu claim trùng; không có yêu cầu đó thì không đỏ vì tầng thứ hai cũng trả 404. Đã hoàn nguyên. Không gọi mô hình. | `{C['code']}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C['code']}`: {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec(D)} s); nhánh PostgreSQL lab của tệp mới: {P['passed']} đạt ({sec(P)} s); `$W/logs/AD-05n-*` | Lượt kế: nhóm hai của dòng 3 (tài liệu và studio content) |")
c.measure(f"| Bộ mặc định, cây `{C['code']}`, lượt {at} ngày {T['today']} | {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({sec(D)} s); thu thập {D['collected']}. `{TEST}` trên lab: SQLite {L['passed']} đạt ({sec(L)} s), PostgreSQL {P['passed']} đạt ({sec(P)} s); sau khi tra brief ngoài phạm vi: {M['failed']} lỗi ({sec(M)} s) |")
c.lesson("Trước khi ghi «đỏ ở đột biến», hãy chạy đột biến hẹp trước. Nếu không đỏ, tìm đúng lớp thứ hai bằng một phép chẩn đoán in mã trả về dưới đột biến (tệp tạm, xóa ngay sau khi dùng), rồi chọn một kiểm tra do thân yêu cầu điều khiển và nằm giữa hai lớp làm quan sát phân biệt; kiểm tra đứng sau tầng thứ hai không phân biệt được. Đã gặp ở lượt 32 (digest sai) và lượt 34 (claim trùng).")
c.lesson("Một script lấy số liệu phải được kiểm bằng cách in số nó đếm trước khi dùng: ở lượt 34 biến `end` của vòng lặp ghi đè mốc commit cùng tên nên script báo 0 commit trong khi `git rev-list --count` báo 15; lần rà 32 in «21 phút» thay vì «21,9 phút». So sánh với một con số biết trước trước khi ghi vào review.")
written = c.write()
assert written == ("dry run complete" if DRY else "written"), written
if DRY:
    (W / "tmp" / "r34_matrix_preview.txt").write_text("\n".join(ADD), encoding="utf-8")
    print("dry run: nothing written")
    sys.exit(0)
at_kiem = next(n for n, line in enumerate(mrows) if line.startswith("## Kiểm lại"))
mrows[at_kiem:at_kiem] = ADD
open(REPO / MATRIX, "w", encoding="utf-8", newline="").write(meol.join(mrows))
print("matrix written")
