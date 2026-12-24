"""Run 42, closing: the fifth eight-run review at the top of the run table, the cross-read of the existing tests of the eleven new routes,
the corrected count of identifier fields never compared with a test, a decision on classifying identifier fields and proposal G-9;
AD-05 stays IN_PROGRESS. No test or product file changed in this run, so the default suite was not run and the floor keeps its figures.
Usage: r42.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing, NUMBER

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
MATRIX = "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
PREFIX = "AD-05v"
BRIEF = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
c = Closing(REPO, W, DRY, "r42")
c.tally_folded()
started = c.fact(started=re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", c.log(PREFIX + "-lock.txt")).group(1))["started"]
T = c.clock()
at = T["at"]
# after_run_34: the count of fully swept operations of row 3 after run 34, as the ledger records it in field 10 of the AD-05 brief.
T = c.fact(**T, today=datetime.now().strftime("%d/%m/%Y"), run=42, numbers=list(range(0, 60)), base="7cac41c", until="a4e5764", review_no=5, after_run_34=14,
           recorded_unchecked=17, recorded_routes=7)
F = c.fact(**json.loads((W / "evidence" / "AD-05" / "review8-5-facts.json").read_text(encoding="utf-8")))
R3 = F["row3"]
STEADY = F["steady_total"]
FIELDS = ("6", "10", "11", "14", "15")
D = c.fact(suite_minutes=round(F["suite_total"] / 60), share_steady=round(F["suite_total"] / 60 / STEADY * 100), share_total=round(F["suite_total"] / 60 / F["total"] * 100),
           ledger_delta=F["growth"]["ledger"][1] - F["growth"]["ledger"][0], ledger_percent=round((F["growth"]["ledger"][1] - F["growth"]["ledger"][0]) / F["growth"]["ledger"][0] * 100),
           five_then=sum(F["growth"][k][0] for k in FIELDS), five_now=sum(F["growth"][k][1] for k in FIELDS),
           operations_added=R3["swept"]["routes"] - T["after_run_34"], negative_tests=F["test_total"] - 1, negative_files=F["test_files"] - 1,
           red_at_one_layer=F["test_total"] - 1 - F["not_red_rows"], missed_by_search=F["swept_routes"] - F["swept_found_by_search"],
           not_found=F["new_routes"] - F["called_routes"], steady_longest=max(m for m in F["minutes"] if m <= 60))
MEAN = f"{F['steady_mean']:.1f}".replace(".", ",")
K = F["kinds"]
app = c.automation(PREFIX + "-automation-check.log")["app"]
calls = c.model_calls(PREFIX + "-model-before.txt", PREFIX + "-model-after.txt")
head = c.head()
assert head["head"] == "a4e5764" and head["backup"] == "a4e5764" and calls["calls"]["used"] == 0, head
c.commits("a4e5764", {})


def thousands(value):
    return f"{value:,}".replace(",", " ")


def trust(prefix):
    """The numbers already on a line may stay when the line is replaced."""
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[c._line(prefix)]))


# --- the fifth eight-run review, written above the earlier reviews -----------------------------------------------------------------
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {T['review_no']}) · viết lúc {at} ngày {T['today']} ở đầu lượt AD-05 · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    "",
    f"Phạm vi: tám lượt định kỳ có tiến triển từ lượt mở lúc {F['first']} đến lượt đóng lúc {F['last']}, tất cả là AD-05. Số lấy bằng script từ bảng lượt, từ Git (`{T['base']}` đến `{T['until']}`), từ mã nguồn phép thử và từ hai tệp kiểm kê; script ở `$W/tmp/r42_facts.py`, kết quả ở `$W/evidence/AD-05/review8-5-facts.json` và `$W/evidence/AD-05/row3-new-routes-existing-tests.json`. Phần chiến lược đã ghi ở lần rà 32 (lưu trữ phần A), không lặp lại.",
    "",
    f"1. **Giá trị đã tạo.** (a) Dòng 3 của ma trận có thêm phép thử cho {D['operations_added']} thao tác quét trọn và một thao tác quét một phần (`sandbox/commands`): {D['negative_files']} tệp, {D['negative_tests']} phép thử âm, đều đạt trên PostgreSQL lab (sáu phép thử cũng đạt trên SQLite; một phép thử chỉ chạy trên PostgreSQL theo thiết kế sản phẩm), đều có đối chứng dương và kiểm đột biến; số thao tác quét trọn của dòng 3 từ {T['after_run_34']} lên {R3['swept']['routes']}. (b) Hai lần kiểm kê sửa mẫu số của dòng 3: {R3['old_routes']} route ở kiểm kê hai, {R3['routes']} route với {R3['fields']} trường ở kiểm kê ba; danh sách này được ghim trong một phép thử của bộ mặc định, nên route mới hoặc trường mới làm phép thử đó đỏ. (c) Không lỗi bảo mật nào lộ ra trong tám lượt này. (d) AD-05 là hạng mục của cả {F['ad05_rows']} dòng lượt kể từ lượt mở lúc 00:25 ngày 12/12/2026, và chưa đóng.",
    "",
    f"2. **Thời gian.** Tám lượt dùng {F['total']} phút theo giờ ghi ở bảng lượt, trong đó một lượt {F['longest']} phút vì bị gián đoạn trong lúc giữ khóa (mở lúc 12:10; bốn lượt định kỳ tới trong lúc đó ghi là BUSY). Bảy lượt còn lại dùng {STEADY} phút, trung bình {MEAN}, dài nhất {D['steady_longest']}. Tám lượt trước dùng {F['previous_total']} phút. Bộ mặc định chạy {F['suite_runs']} lần, tổng {thousands(F['suite_total'])} giây ({D['suite_minutes']} phút): chiếm {D['share_steady']}% thời gian của bảy lượt không gián đoạn và {D['share_total']}% của cả tám; lần nhanh nhất {F['suite_min']} giây, chậm nhất {F['suite_max']} giây. Tám lượt đều không gọi mô hình (tệp đếm sau lượt của cả tám đều bằng 0).",
    "",
    f"3. **Vấn đề lặp lại.** (a) Phép thử không đỏ khi bỏ một lớp kiểm tra: {F['not_red_rows']} lần trong {D['negative_tests']} phép thử âm (lượt 34 và lượt 40), cả hai vì hai hoặc ba lớp cùng từ chối; đã có công cụ bỏ nhiều lớp và ghi số lớp. (b) Mẫu số của dòng 3 tiếp tục bị sửa: lượt 41 ghi {T['recorded_unchecked']} trường chưa đối chiếu ở {T['recorded_routes']} route đã quét; so hai tệp kiểm kê thì là {R3['unchecked_swept_fields']} trường ở {R3['unchecked_swept_routes']} route, vì script của lượt đó chỉ đếm trường không có tên kết thúc bằng `id`, nên bỏ {R3['unchecked_by_name_nested']} trường lồng có tên như vậy mà kiểm kê hai không thấy (`target.brief_id` và `target.campaign_id` ở bốn route; `intake_fields.id` ở route tạo kế hoạch engine). Sửa số ở lượt này, ở mục 0, 7, 8, 11 và 12 của sổ và ở ma trận. (c) Bản nháp khâu chốt mỗi lượt vẫn cần vài lần sửa trước khi dùng (chữ thường sau dấu chấm, câu lặp, quét đặc tả sau khi ghi; ở lượt này thêm lỗi gõ trong chính script chốt). (d) Một script lấy số liệu lại ghi đè một biến cùng tên, đúng lỗi đã ghi ở bài học của lượt 34; lần này lỗi chạy nên được phát hiện.",
    "",
    f"4. **Quá phức tạp.** Có, ở ghi chép. Sổ dài từ {thousands(F['growth']['ledger'][0])} lên {thousands(F['growth']['ledger'][1])} ký tự (thêm {thousands(D['ledger_delta'])}, {D['ledger_percent']}%); năm trường 6, 10, 11, 14 và 15 của phiếu AD-05 từ {thousands(D['five_then'])} lên {thousands(D['five_now'])} ký tự, chủ yếu vì mỗi lượt chép lại danh sách việc còn lại. Đổi từ lượt 43: mỗi lượt chỉ ghi vào trường 6, 10 và 15 phần đã đổi của lượt đó (việc xong, con số đổi, việc kế), không chép lại danh sách còn lại; lịch sử từng lượt đã có ở bảng lượt của lưu trữ.",
    "",
    f"5. **Đào sâu một trường hợp.** Có, rõ hơn các lần trước: {F['ad05_rows']} dòng lượt liên tiếp chỉ làm AD-05, và trong tám lượt này không commit nào chạm mã sản phẩm. Dòng 3 theo kiểm kê ba còn {R3['unswept']} thao tác chưa có phép thử ghi trong ma trận và {R3['unchecked_total']} trường chưa từng đối chiếu với phép thử ({R3['new']['fields']} ở {R3['new']['routes']} route mới, {R3['unchecked_swept_fields']} ở {R3['unchecked_swept_routes']} route đã quét, {R3['unchecked_partial_fields']} ở route quét một phần). Ước lượng của tôi, không phải số đo: giữ nhịp sáu lượt vừa qua thì phần này còn hơn mười lượt.",
    "",
    "6. **Chức năng quan trọng đang bị bỏ.** Như bốn lần trước: vòng khách duyệt hoặc từ chối bản bàn giao (AD-42); khối truy nguồn và trạng thái run sau khi chia sẻ (AD-39); bốn module của giai đoạn 3 (AD-06 đến AD-09); nghiên cứu nhu cầu người dùng (AD-20, chờ đề xuất G-8). Hai lỗi thật đang mở có thứ tự ưu tiên thấp hơn M3: thứ tự lịch sử duyệt ngẫu nhiên khi đồng hồ thô (AD-54) và kết nối bị đóng thay vì trả 500 ở server lab Windows (AD-53).",
    "",
    f"7. **Test chỉ chứng minh fixture.** {D['negative_tests']} phép thử âm mới đều chứng minh bằng mã trạng thái: từ chối ở phía âm, một đối chứng dương ở phía dương; chưa phép thử nào cho thấy người dùng thật dùng được đường dương. Bỏ một lớp kiểm tra thì {D['red_at_one_layer']} phép thử đỏ ngay và {F['not_red_rows']} phép thử chỉ đỏ khi bỏ hai hoặc ba lớp, nên ở route có nhiều lớp một đột biến một lớp không chứng minh được gì. Phép thử ghim kiểm kê chỉ chứng minh danh sách route và trường. Bước đọc đối chiếu làm ở lượt này: trong {F['new_routes']} route mới có {F['called_routes']} route đã có chỗ gọi POST trong phép thử (`marketing/clarifications/approve`, `knowledge/claim-desk/drafts` và `workforce/runs/<rid>/storyboard-edition` ở các hàm phép thử; `company-objectives` ở fixture; `business-desk/grants` chỉ ở một hành trình trình duyệt). Cùng phép tìm bỏ sót {D['missed_by_search']} trong {F['swept_routes']} route đã quét vốn có phép thử, nên {D['not_found']} route không thấy chưa kết luận được là chưa có phép thử.",
    "",
    f"8. **Đơn giản hóa.** (a) Trước khi viết phép thử cho một nhóm: đọc kiểm tra trong handler và xếp từng trường mã theo loại tham chiếu; trường chọn được bản ghi của scope khác thì phải có phép thử, trường chỉ là khóa, tên người dùng hoặc mã đối chiếu thì ghi lý do vào ma trận (quyết định ghi ở lưu trữ phần B; đề xuất G-9 gửi chủ dự án để xác nhận hoặc bác). (b) Một nhóm tài nguyên một lượt thay vì một route một lượt. (c) Ghi chép ngắn lại như mục 4. (d) Bài học: từ {F['lessons_then']} lên {F['lessons_now']} trong tám lượt; từ lượt này chỉ ghi bài học kèm con số hoặc công cụ cụ thể.",
    "",
    "9. **Chuyển trọng tâm.** Không đổi thứ tự milestone: M3 là việc bắt buộc theo lộ trình đã duyệt và chưa đạt tiêu chí (2). Đổi cách làm như mục 8. Nếu chủ dự án không trả lời G-9, tiếp tục quét mọi route và mọi trường chọn được bản ghi của scope khác, theo nhóm.",
    "",
    f"10. **Đổi cách làm từ lượt 43.** (1) Ghi chép ngắn lại (mục 4). (2) Mỗi nhóm một lượt: xếp trường trước, viết phép thử cho cả nhóm, ghi lý do cho trường không chọn bản ghi. (3) Số còn thiếu tính bằng khác biệt của hai tệp kiểm kê và in kèm danh sách từng route; số sửa ở lượt này: {R3['unchecked_swept_fields']} trường chưa đối chiếu ở {R3['unchecked_swept_routes']} route đã quét, {R3['unchecked_total']} trường kể cả route mới. (4) Giữ: đọc phép thử có sẵn trước khi viết; một lớp còn xanh thì bỏ thêm lớp. {F['commits']} commit của tám lượt: {K['documents only']} chỉ tài liệu, {K['tests and documents']} có phép thử, không commit nào chạm tệp dưới `app/` hay `migrations/`.",
]
c.review(REVIEW)

# --- the matrix document: one paragraph before the re-check section ------------------------------------------------------------------
MATRIX_ADD = [
    f"Bổ sung của review quản trị lần thứ {T['review_no']} (lượt {T['run']}, không có commit mã): đoạn «Kiểm kê lần ba của lượt 41» ghi {T['recorded_unchecked']} trường chưa đối chiếu ở {T['recorded_routes']} route đã quét. "
    f"So hai tệp kiểm kê (`body-id-routes-v2.json` và `body-id-routes-v3.json`) thì đúng là {R3['unchecked_swept_fields']} trường ở {R3['unchecked_swept_routes']} route đã quét: "
    f"{R3['unchecked_by_type']} trường không có tên kết thúc bằng `id` (như đã ghi) và {R3['unchecked_by_name_nested']} trường lồng có tên kết thúc bằng `id` mà kiểm kê hai không thấy "
    f"(`target.brief_id`, `target.campaign_id` ở `clarifications/propose`, `marketing/manifests`, `marketing/readiness`, `knowledge/authorize`; `intake_fields.id` ở route tạo kế hoạch engine). "
    f"Kể cả {R3['unchecked_partial_fields']} trường của `sandbox/commands` và {R3['new']['fields']} trường của {R3['new']['routes']} route mới, có {R3['unchecked_total']} trường trong {R3['fields']} chưa từng đối chiếu với một phép thử dòng 3. "
    f"Đọc đối chiếu phép thử có sẵn của {F['new_routes']} route mới bằng tìm theo chữ trong `tests/`: {F['called_routes']} route có chỗ gọi POST; cùng phép tìm bỏ sót {D['missed_by_search']} trong {F['swept_routes']} route đã quét vốn có phép thử, "
    f"nên {D['not_found']} route không thấy chưa kết luận được là chưa có phép thử. Danh sách ở `$W/evidence/AD-05/row3-new-routes-existing-tests.json`. Từ lượt 43: trường mã được xếp theo loại tham chiếu trước khi viết phép thử; trường không chọn bản ghi trong scope được ghi lý do ở đây.",
    "",
]
problems = [issue for line in MATRIX_ADD if line for issue in c._check(line)]
assert not problems, problems
matrix = open(REPO / MATRIX, encoding="utf-8", newline="").read()
meol = "\r\n" if "\r\n" in matrix else "\n"
mrows = matrix.split(meol)

# --- the ledger: state rows and counters ------------------------------------------------------------------------------------------------
c.swap("| Milestone |", "Review quản trị sau tám lượt có tiến triển viết ở lượt 23:42 (lưu trữ phần A).",
       f"Review quản trị sau tám lượt có tiến triển: lần thứ {T['review_no']} viết ở lượt {at} ngày {T['today']} (lưu trữ phần A).")
trust("| Hạng mục đang làm |")
old = c.rows[c._line("| Hạng mục đang làm |")]
KEEP = "Việc dang, làm tiếp theo thứ tự rủi ro:"
assert old.count(KEEP) == 1
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: review quản trị tám lượt (lần thứ {T['review_no']}) ở đầu lượt, kết luận ở lưu trữ phần A. "
          f"Đọc đối chiếu phép thử có sẵn của {F['new_routes']} route mới bằng script: {F['called_routes']} route có chỗ gọi POST, {D['not_found']} route không thấy (phép tìm bỏ sót {D['missed_by_search']} trong {F['swept_routes']} route đã quét vốn có phép thử, nên chưa kết luận được). "
          f"Sửa số của lượt 15:00: trường chưa đối chiếu ở các route đã quét là {R3['unchecked_swept_fields']} ở {R3['unchecked_swept_routes']} route, không phải {T['recorded_unchecked']} ở {T['recorded_routes']} route; kể cả route mới là {R3['unchecked_total']} trường trong {R3['fields']}. "
          f"Không có phép thử mới; không chạy bộ mặc định vì không đổi mã. " + old[old.index(KEEP):])
trust("| Việc kế |")
old = c.rows[c._line("| Việc kế |")]
KEEP = "Mỗi nhóm: đọc kiểm tra trong handler trước"
assert old.count(KEEP) == 1 and old.count("đề xuất G-7 và đề xuất G-8.") == 1
kept = old[old.index(KEEP):].replace("đề xuất G-7 và đề xuất G-8.", "đề xuất G-7, G-8 và G-9.")
c.replace("| Việc kế |",
          f"| Việc kế | `AD-05`. Từ lượt 43 làm một nhóm tài nguyên trong một lượt, theo thứ tự rủi ro: (0) bước đầu của mỗi nhóm: đọc kiểm tra trong handler và xếp từng trường mã theo loại tham chiếu; "
          f"trường chọn được bản ghi của scope khác thì viết phép thử, trường chỉ là khóa, tên người dùng hoặc mã đối chiếu thì ghi lý do vào ma trận (quyết định ở lưu trữ phần B, đề xuất G-9); "
          f"(1) nhóm tri thức: `knowledge/claim-desk/drafts` (đã có `tests/test_claim_desk.py` gọi POST), `knowledge/previews`, `knowledge/revisions`, `knowledge/revisions/<revision_id>/events`, `company-objectives` (fixture `tests/c3_fixtures.py` đã gọi POST), `…/catalog/items`; "
          f"(2) nhóm không gian làm việc: `business-workspace/briefs`, `marketing/clarifications/approve` (đã có `tests/test_c3_clarification.py` gọi POST), `business-desk/grants` (chỉ hành trình `tests/browser_role_desk.py` gọi POST); "
          f"(3) nhóm workforce: `workforce/briefs/<bid>/run`, `workforce/runs/<rid>/storyboard-edition` (đã có `tests/test_video_storyboard.py` và `tests/test_storyboard_distribution.py`); "
          f"trong các lượt này luôn đối chiếu {R3['unchecked_swept_fields']} trường chưa đối chiếu ở {R3['unchecked_swept_routes']} route đã quét (`intake_fields.id` ở route tạo kế hoạch engine; `claim`, `claims`, `guidelines`, `kpi`, `market`, `target.brief_id`, `target.campaign_id` ở `clarifications/propose`; "
          f"bốn trường không đuôi `id` và hai trường `target` ở mỗi route `marketing/manifests`, `marketing/readiness`; `previous_receipt` và hai trường `target` ở `knowledge/authorize`; `qualification_revision` ở `content-evidence/research-instructions`, `content-evidence/resolutions`, `studio/content-handoff`); "
          f"(4) năm thao tác sản xuất studio; (5) phần dở của dòng 8; (6) nhánh «khối đúng được chấp nhận» của chính sách; (7) các đường workforce còn lại của dòng 4 và dòng 7; (8) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. "
          f"Sau (1) đến (5): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao. Từ lượt 43 ghi chép ngắn: mỗi lượt chỉ ghi vào trường 6, 10 và 15 của phiếu phần đã đổi của lượt đó, không chép lại danh sách còn lại. " + kept)
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), review quản trị tám lượt (lần thứ {T['review_no']}) ở đầu lượt: tám lượt dùng {F['total']} phút ({STEADY} phút nếu không tính một lượt gián đoạn {F['longest']} phút), {F['commits']} commit, không commit nào chạm mã sản phẩm, bộ mặc định chiếm {D['share_steady']}% thời gian của bảy lượt không gián đoạn; "
          f"không lỗi bảo mật nào lộ ra; các phát hiện và đổi cách làm ghi ở lưu trữ phần A. Đọc đối chiếu phép thử có sẵn của {F['new_routes']} route mới: {F['called_routes']} route có chỗ gọi POST; {D['not_found']} route không thấy nhưng phép tìm có bỏ sót. "
          f"Sửa số của lượt 15:00: trường chưa đối chiếu ở route đã quét là {R3['unchecked_swept_fields']} ở {R3['unchecked_swept_routes']} route (không phải {T['recorded_unchecked']} ở {T['recorded_routes']}), kể cả route mới là {R3['unchecked_total']} trường. Không gọi mô hình. Không chạy bộ mặc định trong lượt này vì không đổi mã; sàn giữ số của lượt 15:00 trên cây `3aa97b5` |")
c.swap("| Lịch |", re.search(r"Bốn mươi một lượt định kỳ có tiến triển tính đến lượt này;.*?lần rà 32 gần nhất ở đầu lượt \d\d:\d\d ngày 12/12/2026", c.rows[c._line("| Lịch |")]).group(0),
       f"Bốn mươi hai lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt {at} ngày {T['today']}, review kế tiếp sau tám lượt có tiến triển nữa; lần rà 32 gần nhất ở đầu lượt 10:23 ngày 12/12/2026")
c.swap("| Lịch |", re.search(r"\(lần kiểm gần nhất 12/12/2026 lúc \d\d:\d\d\)", c.rows[c._line("| Lịch |")]).group(0), f"(lần kiểm gần nhất 12/12/2026 lúc {app['checked']})")
c.replace("**Checkpoint cho lượt kế",
          f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: `AD-05`, nhóm tri thức của dòng 3 (`knowledge/claim-desk/drafts`, `knowledge/previews`, `knowledge/revisions`, `knowledge/revisions/<revision_id>/events`, `company-objectives`, `…/catalog/items`); khóa lượt kế lấy bằng mã `AD-05`. "
          f"Không mở đầu bằng review: review tám lượt vừa viết ở lượt này. Bắt đầu bằng: dòng «Việc kế», quyết định của lượt này ở lưu trữ phần B, phần «Dòng thêm bởi AD-05» trong `{MATRIX}`, bảng ghim trong `tests/test_body_identifier_inventory.py`, tệp `$W/evidence/AD-05/row3-new-routes-existing-tests.json`. "
          f"Bước đầu: đọc kiểm tra trong handler của từng route và xếp {R3['fields']} trường mã theo loại tham chiếu; chỉ trường chọn được bản ghi của scope khác cần phép thử, trường khác ghi lý do vào ma trận. Việc dang: không có; cây sạch sau commit ghi sổ. "
          f"Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r41.json`, quét bằng `$W/tmp/spec_scan.py`), chạy `--dry` trước; tham số đường dẫn viết dạng `<role>`; một lớp còn xanh thì bỏ thêm lớp (`$W/tmp/r40_mutate_multi.py`); không chạy đột biến bằng tệp khi bộ mặc định đang chạy. "
          f"Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. "
          f"Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
c.counters(T["run"], T["run"], 0, 10, 0, 9, f"Sau review quản trị lần thứ {T['review_no']}; review gần nhất ở đầu lượt {at} ngày {T['today']}")

# --- section 7 (the item row), section 11 (the blocker row), section 12 (the dashboard) -------------------------------------------------
c.swap("| AD-05 |", f"{T['recorded_routes']} route đã quét còn {T['recorded_unchecked']} trường mã chưa đối chiếu",
       f"{R3['unchecked_swept_routes']} route đã quét còn {R3['unchecked_swept_fields']} trường mã chưa đối chiếu (sửa ở review lần thứ {T['review_no']}: số {T['recorded_unchecked']} của lượt 15:00 bỏ {R3['unchecked_by_name_nested']} trường lồng có tên kết thúc bằng `id`)")
c.swap("| AD-05 |", "và phần ghi tri thức giữa hai tenant | IN_PROGRESS |",
       f"và phần ghi tri thức giữa hai tenant; lượt {at} ngày {T['today']}: review quản trị lần thứ {T['review_no']}, đọc đối chiếu phép thử có sẵn của {F['new_routes']} route mới bằng script ({F['called_routes']} route có chỗ gọi POST), không có phép thử mới | IN_PROGRESS |")
blocker = next(n for n, row in enumerate(c.rows) if row.startswith("| Sáu trong tám dòng yêu cầu phép thử âm bắt buộc chưa được phủ"))
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[blocker]))
head_cell, rest = c.rows[blocker].split(" | ", 1)
c.rows[blocker] = (f"| Chín dòng thiếu của ma trận chưa đóng hết (AD-05, `{MATRIX}`): dòng 8 có phép thử cho ba trường hợp đầu; dòng 3 có phép thử cho {R3['swept']['routes']} trên {R3['routes']} thao tác nhận mã từ thân, "
                   f"một thao tác quét một phần (`sandbox/commands`), một không áp dụng, {R3['unswept']} chưa có phép thử dòng 3 ghi trong ma trận, và {R3['unchecked_total']} trường chưa từng đối chiếu với phép thử; "
                   f"dòng 1, 2, 4 và 7 mỗi dòng một phép thử cho đường chính; phép thử ở cấp SQL cho chính sách chèn `review_plan_context` đã có, còn nhánh «khối đúng được chấp nhận»; "
                   f"trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; dòng 5 chờ bộ nhận webhook. Dòng này viết lại ở review lần thứ {T['review_no']} (lượt {at}); trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026 | {rest}")
c.swap("| Kế tiếp |", f"{R3['unswept']} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {T['recorded_unchecked']} trường mã chưa đối chiếu",
       f"{R3['unswept']} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {R3['unchecked_total']} trường mã chưa đối chiếu với phép thử (sửa ở review lần thứ {T['review_no']}; lượt 41 ghi {T['recorded_unchecked']})")
c.swap("| Kế tiếp |", "Rà 32 ở lượt 10:24: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án |",
       f"Rà 32 ở lượt 10:24: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án. Review 8 lần thứ {T['review_no']} ở lượt {at}: làm theo nhóm tài nguyên, xếp trường mã trước khi viết phép thử, ghi chép ngắn lại; đề xuất G-9 chờ chủ dự án |")


def brief(field, text):
    """Append to one field of the AD-05 brief; the numbers already on that row may stay."""
    at_row = next(n for n in range(c._line(BRIEF), len(c.rows)) if c.rows[n].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[at_row]))
    c.brief(BRIEF, field, text)


brief("6. Scope", f"Lượt {at} ngày {T['today']}: review quản trị tám lượt (lần thứ {T['review_no']}); đọc đối chiếu phép thử có sẵn của {F['new_routes']} route mới ({F['called_routes']} route có chỗ gọi POST); "
      f"không có phép thử mới. Sửa số của lượt 15:00 ở trường này: trường chưa đối chiếu ở route đã quét là {R3['unchecked_swept_fields']} ở {R3['unchecked_swept_routes']} route, không phải {T['recorded_unchecked']} ở {T['recorded_routes']} route, "
      f"vì còn {R3['unchecked_by_name_nested']} trường lồng có tên kết thúc bằng `id` mà kiểm kê hai không thấy.")
brief("10. Acceptance criteria", f"Sửa số của lượt 15:00 ở trường này: trường chưa từng đối chiếu với phép thử là {R3['unchecked_total']} trong {R3['fields']} ({R3['new']['fields']} ở {R3['new']['routes']} route mới, "
      f"{R3['unchecked_swept_fields']} ở {R3['unchecked_swept_routes']} route đã quét, {R3['unchecked_partial_fields']} ở route quét một phần), không phải {T['recorded_unchecked']}. Tiêu chí «mọi dòng thiếu có phép thử» chưa đạt.")
brief("14. Required evidence", f"Thêm ở lượt {at}: `$W/logs/AD-05v-facts.log`; `$W/evidence/AD-05/` giữ `review8-5-facts.json`, `row3-new-routes-existing-tests.json` và bản sao của `r42_facts.py`, `r42.py`.")
brief("15. Stop, rollback, handoff", f"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt 43 làm nhóm tri thức của dòng 3, không mở đầu bằng review; bước đầu là xếp trường mã theo loại tham chiếu; lab đang chạy, container mô hình không chạy.")

# --- the archive: journal row, decision, proposal G-9 ------------------------------------------------------------------------------------
c.journal(f"| 2026-12-12, {started} đến {at} | AD-05 | Review quản trị tám lượt (lần thứ {T['review_no']}): tám lượt dùng {F['total']} phút ({STEADY} phút không tính một lượt gián đoạn), {F['commits']} commit, không commit nào chạm mã sản phẩm, không lỗi bảo mật nào lộ ra; phát hiện chính: "
          f"trường chưa đối chiếu của dòng 3 là {R3['unchecked_swept_fields']} ở {R3['unchecked_swept_routes']} route đã quét (lượt 41 ghi {T['recorded_unchecked']} ở {T['recorded_routes']}), kể cả route mới là {R3['unchecked_total']} trường; "
          f"đã sửa ở mục 0, 7, 8, 11, 12 của sổ và ở ma trận. Đọc đối chiếu phép thử có sẵn của {F['new_routes']} route mới: {F['called_routes']} route có chỗ gọi POST, {D['not_found']} route không thấy nhưng phép tìm có bỏ sót. "
          f"Quyết định ở phần B: xếp trường mã theo loại tham chiếu trước khi viết phép thử. Đề xuất G-9 ở phần G. Không gọi mô hình. | Không có commit mã; `a4e5764` là cây của lượt | "
          f"Không chạy bộ mặc định trong lượt này vì không đổi tệp dưới `tests/` hay `app/`; sàn giữ số của lượt 15:00 ngày 12/12/2026 trên cây `3aa97b5`; `$W/logs/AD-05v-facts.log` | Lượt kế: nhóm tri thức của dòng 3 |")
c.decision(f"| {T['today']} | Một trường mã trong thân yêu cầu không chọn được bản ghi trong scope (khóa quyền, tên người dùng, mã đối chiếu, mã của chính người gọi) được xếp loại khi đọc handler và ghi lý do vào ma trận thay vì có phép thử âm riêng; trường chọn được bản ghi của scope khác thì phải có phép thử (AD-05) | "
           f"Tiêu chí (2) của M3 nhận «lý do ghi rõ vì sao một nhánh không áp dụng»; kiểm kê ba có {R3['fields']} trường và {R3['unchecked_total']} chưa từng đối chiếu, mà thử mọi trường ở nhịp tám lượt vừa qua ước của tôi là hơn mười lượt; "
           f"một phép thử đưa mã của scope khác vào trường không chọn bản ghi chỉ chứng minh fixture | Thử mọi trường không phân biệt; thay route thật bằng đại diện theo lớp kiểm tra | "
           f"Một trường bị xếp sai loại sẽ không có phép thử; cách đọc tiêu chí gửi chủ dự án ở đề xuất G-9 để xác nhận hoặc bác | Vòng tự động (AD-05) |")
table = next(n for n, line in enumerate(c.arows) if line.startswith("| Mã | Chỗ sửa | Vấn đề | Trạng thái |"))
assert c.arows[table + 1].startswith("|---"), c.arows[table + 1]
last = max(n for n in range(table + 2, len(c.arows)) if c.arows[n].startswith("| G-"))
c.arows[last + 1:last + 1] = [
    f"| G-9 | Sổ mục 9, tiêu chí (2) của M3; `docs/SECURITY_AND_GA_BLOCKERS.md` (danh sách phép thử âm bắt buộc) | Độ rộng của phép quét dòng 3 chưa ghi rõ: mỗi route và mỗi trường mã trong thân, hay chỉ trường chọn được bản ghi của scope khác; "
    f"theo kiểm kê ba còn {R3['unswept']} thao tác và {R3['unchecked_total']} trường chưa đối chiếu, ước của vòng tự động là hơn mười lượt ở nhịp hiện tại; tiêu chí (2) nhận «lý do ghi rõ vì sao một nhánh không áp dụng» nhưng chưa có định nghĩa nào cho một trường không chọn bản ghi | Chờ duyệt |"]
G9 = [
    "",
    f"### G-9 · Độ rộng của phép quét dòng 3 của ma trận phép thử âm",
    "",
    "**Sổ mục 9, tiêu chí (2) của M3** (và cách đọc danh sách phép thử âm bắt buộc ở `docs/SECURITY_AND_GA_BLOCKERS.md`).",
    "",
    f"- Vấn đề: dòng 3 của ma trận là «điểm cuối nhận mã định danh từ thân yêu cầu». Kiểm kê ba đếm {R3['routes']} route với {R3['fields']} trường; {R3['unchecked_total']} trường chưa từng đối chiếu với một phép thử. "
    "Không phải trường mã nào cũng chọn được bản ghi của người khác: có trường chỉ là khóa quyền, tên người dùng, mã đối chiếu hoặc mã của chính người gọi. Tiêu chí (2) nhận «lý do ghi rõ vì sao một nhánh không áp dụng», nhưng chưa ghi một trường như vậy có tính là không áp dụng hay không.",
    f"- Phương án A: mọi route, mọi trường, mỗi trường một phép thử âm. Phải viết fixture cho {D['not_found']} route mới không thấy phép thử có sẵn; ước của vòng tự động là hơn mười lượt. Trong {F['ad05_rows']} dòng lượt của AD-05 tính tới đây có một lỗi lộ ra, đã sửa ở lượt 01:43.",
    "- Phương án B (đề xuất): mọi route nhận mã từ thân đều được đọc; trường chọn được bản ghi trong scope thì phải có phép thử với mã của scope khác; trường không chọn bản ghi được xếp loại khi đọc handler và ghi lý do vào ma trận; báo cáo đóng M3 nêu số trường có phép thử và số trường có lý do.",
    "- Phương án C (không đề xuất): đại diện theo lớp kiểm tra, mỗi lớp một phép thử, các route còn lại ghi «chưa quét» trong báo cáo đóng M3. Nhanh nhất, nhưng một route quên kiểm tra phạm vi sẽ không bị phát hiện.",
    "- Vòng tự động làm ngay, không chờ: phương án B, ghi rõ đây là cách đọc của vòng tự động (quyết định ở lưu trữ phần B).",
    "- Nếu chủ dự án xác nhận: giữ cách làm; báo cáo đóng M3 theo phương án B.",
    "- Nếu chủ dự án bác và chọn A: các trường đã ghi lý do được làm phép thử sau; chọn C thì ghi «chưa quét» kèm danh sách route trong báo cáo đóng M3.",
    "- Không thuộc đề xuất này: vòng tự động không tự đổi tiêu chí nghiệm thu và không tự đóng M3.",
]
end = len(c.arows) - (1 if c.arows and c.arows[-1] == "" else 0)
c.arows[end:end] = G9
c.lesson(f"Khi báo số việc còn thiếu của một phép kiểm kê, tính bằng khác biệt của hai tệp kiểm kê (bản mới trừ bản cũ) và in kèm danh sách từng route, không đếm lại theo một quy tắc đã mở rộng: lượt 41 ghi {T['recorded_unchecked']} trường chưa đối chiếu vì chỉ đếm trường không có tên kết thúc bằng `id`, và bỏ {R3['unchecked_by_name_nested']} trường lồng mà kiểm kê hai không thấy; phát hiện ở review lần thứ {T['review_no']}.")
written = c.write()
assert written == ("dry run complete" if DRY else "written"), written
if DRY:
    (W / "tmp" / "r42_matrix_preview.txt").write_text("\n".join(MATRIX_ADD), encoding="utf-8")
    print("dry run: nothing written")
    sys.exit(0)
at_kiem = next(n for n, line in enumerate(mrows) if line.startswith("## Kiểm lại"))
mrows[at_kiem:at_kiem] = MATRIX_ADD
open(REPO / MATRIX, "w", encoding="utf-8", newline="").write(meol.join(mrows))
print("written; matrix paragraph added")
