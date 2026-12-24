"""Run 33, closing: the 32-run review (roadmap and strategy), the remaining row-3 work batched by resource type; AD-05 stays IN_PROGRESS.
Usage: r33.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing, NUMBER
from run_docs_lib import num


def brief_trusted(field):
    """The numbers already in one field of the AD-05 brief may stay when a sentence is appended."""
    start = c._line(HEAD)
    end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
    line = next(c.rows[i] for i in range(start, end) if c.rows[i].startswith(f"| {field} |"))
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(line))


REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r33")
c.tally_folded()
T = c.clock()
at = T["at"]
T = c.fact(**T, today=datetime.now().strftime("%d/%m/%Y"), started="10:14", run=33, base="86e2d92", numbers=list(range(0, 60)), codes=[404, 201, 200, 409, 422, 500, 410, 403, 27])
F = c.fact(**json.loads((W / "evidence" / "AD-05" / "review32-facts.json").read_text(encoding="utf-8")))
app = c.automation("AD-05m-automation-check.log")["app"]
calls = c.model_calls("AD-05m-model-before.txt", "AD-05m-model-after.txt")
HEAD = "### AD-05 · Viết phép thử âm còn thiếu theo ma trận của AD-04, sửa lỗi lộ ra"
K, B = F["kinds"], F["by"]
MEAN = f"{F['mean']:.1f}".replace(".", ",")

REVIEW = [
    f"**Review quản trị sau ba mươi hai lượt có tiến triển (rà 32, lần thứ nhất) · viết lúc {at} ngày {T['today']} ở đầu lượt AD-05 · do chính phiên làm việc tự viết, tự kiểm; chưa có người dùng thật, chưa có dữ liệu kinh doanh thật nên mọi mức bằng chứng tối đa là L3 trong lab.**",
    "",
    f"Phạm vi và số liệu: toàn bộ lịch chạy, từ dòng có giờ sớm nhất ở bảng lượt ({F['first']}) đến dòng muộn nhất ({F['last']}). Bảng lượt ở phần A có {F['runs']} dòng có giờ (một lượt định kỳ có thể ghi nhiều dòng), dùng {F['total']} phút theo giờ ghi ở bảng, trung bình {MEAN} phút, dài nhất {F['longest']}, {F['over20']} dòng trên 20 phút, {F['over30']} dòng trên 30 phút; một khoảng {F['excluded'][0]} không tính vì gồm thời gian máy khởi động lại giữa lượt. {F['commits']} commit tính từ `{T['base']}`: {K['documents only']} chỉ tài liệu, {K['tests and documents']} có phép thử, {K['touches app, migrations or catalog']} chạm tệp dưới `app/` hay `migrations/`. Dòng đổi: `app/` +{num(B['app'][0])} −{num(B['app'][1])}, `migrations/` +{num(B['migrations'][0])} −{num(B['migrations'][1])}, `tests/` +{num(B['tests'][0])} −{num(B['tests'][1])}, `scripts/` +{num(B['scripts'][0])}, `docs/` +{num(B['docs'][0])}. Số lấy bằng script `$W/tmp/r33_facts.py`, kết quả ở `$W/evidence/AD-05/review32-facts.json`.",
    "",
    "1. **Giá trị đã tạo.** (a) M1 chốt ở L3: một hành trình trọn từ kế hoạch đã duyệt tới trang người nhận thử nghiệm, kiểm lại được bằng một câu lệnh. (b) M2 đo được: với model trình diễn, 24/24 bản đầu phải sửa; hai nguyên nhân «cùng một yêu cầu, nhiều đầu ra» đo được (AD-48, và thứ tự thuộc tính của schema: đo ở AD-35, AD-51 còn mở); cách đánh số dữ kiện sửa xong (AD-46); thiết kế benchmark (AD-34) và kết quả đo trên model trình diễn (AD-35); gói giá và số đo nền XD-02 (AD-36). (c) M3: ma trận (AD-04), "
    + f"{F['test_total']} phép thử âm trong {F['test_files']} tệp, đạt trên SQLite và PostgreSQL lab, một lỗi lộ ra đã sửa (engine ẩn tham số trong văn bản lỗi). (d) Nền vận hành: khóa lượt, sổ, lưu trữ, sao lưu, {F['lessons']} bài học. Bộ mặc định từ {F['first_floor'][0]} lên {F['floor'][0]} phép thử thu thập ({F['first_floor'][1]} lên {F['floor'][1]} đạt).",
    "",
    "2. **Tầm nhìn và khoảng cách tới mục tiêu.** Điều lệ 49 module, 37 vai trò, 24 workflow. Đã chạy thật tới nơi trong lab: một workflow (WF-03) trên model trình diễn, ở mức L3. Chưa có: 31 vai trò chưa có binding thật; mọi workflow vẫn ghi `specification_only`; AI-qualified runtime 0; Business-accepted Marketing Work Units 0; production NO-GO. Ba khoảng cách, theo thứ tự trọng yếu: (1) năng lực AI, chờ quyết định XD-02 của chủ dự án; (2) người dùng thật, L4 đến L6 cần họ; (3) M3 còn tiêu chí (2) chưa đạt (11 thao tác của dòng 3, phần dở của dòng 8, các đường còn lại của dòng 1, 2, 4, 7).",
    "",
    "3. **Nhu cầu thị trường, vấn đề thật của con người, khả năng cạnh tranh.** Chưa có bằng chứng nào: chưa phỏng vấn người dùng, chưa so với sản phẩm cùng loại; nguồn ở lưu trữ phần C là giá, thông số máy, phép đo máy chủ mô hình và tài liệu của chủ dự án, riêng dòng «Thực tế phòng Marketing và quy trình thay thế» ở phần C ghi «Chưa tra». Giả định «agency và doanh nghiệp cần tài liệu marketing do AI làm, có truy nguồn và bàn giao có kiểm soát» chưa được kiểm. Đây là giả định chưa kiểm lớn nhất, và nó không phụ thuộc quyết định chọn model nên có thể giảm rủi ro ngay bằng nghiên cứu bàn làm. Hạng mục AD-20 (giai đoạn 6) đã có trong lộ trình nhưng chưa có phiếu.",
    "",
    f"4. **Chi phí.** Phí nhà cung cấp 0 (model địa phương). Các số ghi ở dòng «Chi phí AI»: {F['calls_total']} lượt gọi theo sáu số dạng «N lượt gọi» hay «N lần gọi»; {num(F['tokens_in'])} token vào và {num(F['tokens_out'])} token ra theo các số dạng «N token vào», «N token ra» (tổng các số được ghi, không phải tổng tuyệt đối vì một số lượt chỉ ghi bằng chữ). Thời gian máy: {F['total']} phút theo bảng lượt. Chi phí toàn hành trình chưa đo (AD-32).",
    "",
    f"5. **Giả định chưa kiểm.** (a) Model mạnh hơn sẽ cho bản đầu dùng được ngay: chưa đo, chỉ đo được sau XD-02. (b) Nhu cầu nêu ở mục 3. (c) Tính tổng quát đa ngành: fixture nghiêng một ngành (AD-31). (d) Chạy ở trạng thái mặc định của máy chủ mô hình là chấp nhận được về mặt tái lập (AD-50). (e) Thứ tự nâng cấp lược đồ 27 khi triển khai (AD-45). (f) Sắp xếp lịch sử duyệt theo dấu thời gian là đủ khi đồng hồ nhảy từng bước (AD-54). Mục 10 của sổ có {F['owner_rows']} dòng chờ chủ dự án; lưu trữ phần G có một đề xuất chờ duyệt từ trước (G-7) và thêm đề xuất G-8 của lần rà này.",
    "",
    f"6. **Có đang quá phức tạp, có đang đào sâu một trường hợp.** Không quá phức tạp: chỉ {K['touches app, migrations or catalog']} commit chạm mã sản phẩm trong {F['commits']} commit, phần còn lại là phép thử và ghi chép. Có chậm về nhịp độ: AD-05 chiếm {F['items']['AD-05']} dòng lượt trong bảng, phần lớn mỗi lượt một phép thử, trong khi bộ mặc định chiếm 8 đến 15 phút mỗi lượt; dòng 3 còn 11 thao tác. Quyết định (lưu trữ phần B): từ lượt kế gộp các thao tác còn lại của dòng 3 theo loại tài nguyên, bốn nhóm thay vì mười một lượt; mỗi nhóm vẫn có phép đối chứng dương và kiểm đột biến.",
    "",
    "7. **Thứ tự lộ trình có cần đổi.** Giữ nguyên: M3 xong rồi bốn module trong sandbox (AD-06 đến AD-09), rồi các giai đoạn sau. Lý do: test âm liên tenant là điều kiện của module mới, và các việc đó không phụ thuộc quyết định chọn model. Đề xuất G-8 gửi chủ dự án: trong lúc chờ XD-02, dành trọn một lượt cho đề tài đầu tiên của AD-20 (nhu cầu người dùng và sản phẩm cùng loại, nguồn kiểm chứng được), xen giữa các nhóm của AD-05. Chủ dự án không duyệt thì AD-05 giữ nguyên nhịp và AD-20 ở lại giai đoạn 6.",
    "",
    "8. **Có cần chuyển trọng tâm.** Không. Đường đi tới giá trị lớn nhất là quyết định XD-02; trong lúc chờ, việc không phụ thuộc model vẫn còn nhiều và đều nằm trong lộ trình: phần còn lại của M3, rồi bốn module của giai đoạn 3.",
    "",
    "9. **Đối chiếu ba lần review trước.** Cam kết «một script chốt dùng chung» giữ được: từ lượt 26 mọi lượt thêm phép thử chốt bằng `test_run_close.py` với một tệp đặc tả. Cam kết «sửa phát hiện nhỏ ngay lượt kế» giữ một phần: mục 12 của sổ bị cũ cho tới lượt 32 (dòng giai đoạn còn ghi M2, dòng kiểm thử còn ghi 972 phép thử). Phát hiện mới của giai đoạn này: một phép thử âm có thể không đỏ ở đột biến khi hai lớp kiểm tra cùng trả một mã (lượt 32); sự cố in nhầm biến môi trường ở lượt 31, đã xoay vòng lab; bộ mặc định chậm gần gấp đôi khi máy có tải (lượt 32).",
    "",
    "10. **Việc làm khác từ lượt này.** (1) Gộp nhóm thao tác còn lại của dòng 3 (mục 6). (2) Soạn phiếu cho đề tài đầu tiên của AD-20 ở mục 8, để đề tài ấy chạy được một lượt trọn vẹn nếu chủ dự án duyệt G-8 hoặc khi lộ trình tới giai đoạn 6. (3) Mục 9 của sổ ghi kết luận ngắn của lần rà này. Review quản trị tám lượt kế tiếp mở ở lượt sau lượt này (đủ tám lượt có tiến triển kể từ review lần thứ ba).",
]

c.review(REVIEW)
c.after(
    "**Tiêu chí của M3 (ghi ở lượt 00:22 ngày 12/12/2026",
    [
        "",
        f"**Rà 32 (ghi ở lượt {at} ngày {T['today']}; chi tiết ở lưu trữ phần A).** Lộ trình giữ thứ tự đã có: M3, rồi bốn module trong sandbox (AD-06 đến AD-09), rồi các giai đoạn sau. Khoảng cách tới mục tiêu, theo thứ tự trọng yếu: năng lực AI chờ quyết định XD-02; người dùng thật chưa có (L4 đến L6 cần họ); M3 còn tiêu chí (2). Nhu cầu thị trường, vấn đề thật của người dùng và sản phẩm cùng loại chưa có bằng chứng nào (AD-20 chưa có phiếu); đề xuất G-8 gửi chủ dự án. Từ lượt kế, các thao tác còn lại của dòng 3 làm theo bốn nhóm tài nguyên thay vì mỗi lượt một thao tác.",
    ],
)
c.decision(
    f"| {T['today']} | Các thao tác còn lại của dòng 3 làm theo bốn nhóm tài nguyên (không gian làm việc; tài liệu và studio content; sandbox; sản xuất studio), mỗi nhóm một lượt thay vì mỗi lượt một thao tác | Một lượt một phép thử khiến dòng 3 kéo dài hơn mười lượt, trong khi bộ mặc định chiếm 8 đến 15 phút mỗi lượt | Giữ mỗi lượt một thao tác (loại: chậm không cần thiết) | Một nhóm nhiều thao tác dễ viết hời hợt; mỗi nhóm vẫn phải có từ chối ở mọi thao tác, phép đối chứng dương và kiểm đột biến làm đỏ | Vòng tự động |"
)
c.decision(
    f"| {T['today']} | Lộ trình giữ thứ tự đã có sau lần rà 32 | Test âm liên tenant là điều kiện của module mới; phần việc không phụ thuộc model vẫn còn trong lộ trình | Kéo nghiên cứu người dùng (AD-20) lên trước bằng tự quyết (loại: đổi ưu tiên đã duyệt thì thuộc chủ dự án; gửi đề xuất G-8) | Năng lực AI đứng yên cho tới khi có quyết định XD-02 | Vòng tự động; G-8 do chủ dự án quyết |"
)

# --- proposal G-8: one row of the table of part G, then its detail at the end of the archive --------------------------------
table = next(n for n, line in enumerate(c.arows) if line.startswith("| Mã | Chỗ sửa | Vấn đề | Trạng thái |"))
last = max(n for n in range(table + 2, len(c.arows)) if c.arows[n].startswith("| G-"))
c.arows[last + 1:last + 1] = [
    "| G-8 | Lời gọi, phần «THỨ TỰ ƯU TIÊN», đoạn «Trong cùng một bậc»; sổ mục 7 (AD-20) và mục 8 | Chưa có bằng chứng nào về nhu cầu người dùng và sản phẩm cùng loại, trong khi năng lực AI đang chờ XD-02; AD-20 nằm ở giai đoạn 6 nên không được chọn trong lúc AD-05 còn IN_PROGRESS | Chờ duyệt |"
]
c.arows += [
    "",
    "### G-8 · Một lượt nghiên cứu của AD-20 xen giữa các nhóm của AD-05",
    "",
    "**Lời gọi, phần «THỨ TỰ ƯU TIÊN», sau đoạn «Trong cùng một bậc»** (và một dòng ở mục 10 của sổ).",
    "",
    "- Vấn đề: giả định về nhu cầu chưa được kiểm và không phụ thuộc quyết định chọn model; theo quy tắc hiện hành, hạng mục IN_PROGRESS được tiếp tục trước nên AD-20 (giai đoạn 6) chỉ được chọn sau khi AD-05 xong.",
    "- Dòng mới: \"Khi có hạng mục chờ chủ dự án và hạng mục IN_PROGRESS không phụ thuộc quyết định đó: giữa hai nhóm việc của hạng mục IN_PROGRESS, được dành trọn một lượt cho một đề tài nghiên cứu đã có phiếu ở mục 8, nguồn kiểm chứng được, không gọi model.\"",
    "",
    "- Nếu duyệt, vòng tự động làm ngay: soạn phiếu cho đề tài đầu tiên của AD-20 (nhu cầu người dùng và sản phẩm cùng loại), mỗi đề tài một lượt, nguồn ghi ở lưu trữ phần C, kết luận ở phần A.",
    "- Nếu không duyệt: AD-20 giữ ở giai đoạn 6, AD-05 giữ nhịp hiện tại.",
    "",
]

# --- ledger section 0 ------------------------------------------------------------------------------------------------------------
c.replace(
    "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: rà 32 (lần thứ nhất) ở đầu lượt: rà toàn bộ lộ trình và các câu hỏi chiến lược, kết luận ở lưu trữ phần A, kết luận ngắn ở mục 9, hai quyết định ở phần B, đề xuất G-8; không đổi mã, không gọi mô hình. Việc dang, làm tiếp: 11 thao tác còn lại của dòng 3 theo bốn nhóm tài nguyên; phần dở của dòng 8 (a), (c); nhánh «khối đúng được chấp nhận» của chính sách; các đường workforce còn lại của dòng 4 và dòng 7; các đường duyệt khác của dòng 2; phần ghi tri thức giữa hai tenant. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |",
)
c.replace(
    "| Việc kế |",
    f"| Việc kế | Lượt kế mở đầu bằng review quản trị tám lượt (đủ tám lượt có tiến triển kể từ review lần thứ ba; số liệu lấy bằng script, mẫu `$W/tmp/r25_facts2.py`; đặt lại bộ đếm review 8, không đổi bộ đếm rà 32). Rồi `AD-05` theo thứ tự rủi ro đã ghi ở review lần thứ ba (lưu trữ phần A, mục 10): (1) 11 thao tác còn lại của dòng 3, làm theo bốn nhóm tài nguyên (danh sách ở `$W/evidence/AD-05/body-id-routes.json`): không gian làm việc, hai thao tác (`marketing/readiness`, `marketing/manifests` với `workspace_brief_id`); tài liệu và studio content, bốn thao tác (`content-evidence/resolutions`, `research-instructions` với `statement_id`; `studio/content-handoff` với `recipient_id`; `studio/content-handoff/product-guide` với `receipt_id`); sandbox, một thao tác (`sandbox/dispatch`); sản xuất studio, bốn thao tác (`visits`, `storyboard-distributions` và `visits`, `submissions` của nó). Mỗi nhóm: đọc kiểm tra trong handler trước, từ chối ở mọi thao tác của nhóm, một phép đối chứng dương cho mỗi loại thân yêu cầu, chạy trên SQLite và PostgreSQL lab. Kiểm đột biến: `$W/tmp/code_mutate.py` với một tệp JSON, nằm trên đường được thử và phải làm đỏ; nếu không đỏ thì tìm một quan sát phân biệt được các lớp kiểm tra hoặc ghi rõ là không đỏ; không chạy đột biến khi bộ mặc định đang chạy. Mẫu phép thử: `tests/test_plan_manifest_scope.py`, `tests/test_knowledge_authorize_scope.py`. (2) phần dở của dòng 8: các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực; (3) bổ sung của phép thử ở cấp SQL: nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`, cần một run đã lưu có commission; (4) các đường workforce còn lại của dòng 4 và dòng 7 (registry binding, DAG); (5) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. Nếu chủ dự án duyệt G-8: soạn phiếu ở mục 8 cho đề tài đầu tiên của AD-20 rồi dành trọn một lượt cho đề tài đó, xen giữa hai nhóm của dòng 3. Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON cho lượt thêm phép thử (mẫu `$W/tmp/r32.json`, quét bằng `$W/tmp/spec_scan.py`); `$W/tmp/run_close.py` với script của lượt cho lượt có review (mẫu `$W/tmp/r33.py`); chạy `--dry` và đọc bản xem trước rồi mới ghi. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi `migrate` (hai container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng (xảy ra một lần ở lượt 31). Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7 và đề xuất G-8. Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |",
)
c.replace(
    "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-12, {T['started']} đến {at}: `AD-05` (IN_PROGRESS), rà 32 (lần thứ nhất) ở đầu lượt; không đổi mã, không gọi mô hình, không chạy test. Kết luận: lộ trình giữ thứ tự đã có; ba khoảng cách tới mục tiêu theo thứ tự trọng yếu là năng lực AI (chờ XD-02), người dùng thật, và tiêu chí (2) của M3; nhu cầu thị trường và sản phẩm cùng loại chưa có bằng chứng nào; các thao tác còn lại của dòng 3 làm theo bốn nhóm tài nguyên từ lượt kế; đề xuất G-8 gửi chủ dự án. Số liệu của review lấy bằng script (`$W/evidence/AD-05/review32-facts.json`) |",
)
c.swap(
    "| Lịch |",
    "Ba mươi hai lượt định kỳ có tiến triển tính đến lượt này; sáu lượt không có khóa; lần rà 32 mở ở lượt kế; review 8 gần nhất ở đầu lượt 01:43 ngày 12/12/2026, review kế tiếp sau một lượt có tiến triển nữa",
    f"Ba mươi ba lượt định kỳ có tiến triển tính đến lượt này; sáu lượt không có khóa; review 8 gần nhất ở đầu lượt 01:43 ngày 12/12/2026, review kế tiếp mở ở lượt kế; lần rà 32 gần nhất ở đầu lượt {at} ngày {T['today']}",
)
c.swap("| Lịch |", re.search(r"\(lần kiểm gần nhất 12/12/2026 lúc \d\d:\d\d\)", c.rows[c._line("| Lịch |")]).group(0), f"(lần kiểm gần nhất 12/12/2026 lúc {app['checked']})")
c.swap(
    "| AD-05 |",
    "các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant | IN_PROGRESS",
    f"các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant; lượt {at} ngày {T['today']}: rà 32, phần còn lại của dòng 3 làm theo bốn nhóm tài nguyên từ lượt kế | IN_PROGRESS",
)
c.replace(
    "**Checkpoint cho lượt kế",
    f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: mở đầu bằng review quản trị tám lượt (đủ tám lượt có tiến triển kể từ review lần thứ ba): công việc đã tạo giá trị gì, thời gian đã dùng, vấn đề lặp lại, có quá phức tạp không, có đào sâu một trường hợp không, chức năng quan trọng nào bị bỏ, test nào chỉ chứng minh fixture, có thể đơn giản hóa không, có cần chuyển trọng tâm không; kết luận vào lưu trữ phần A; đặt lại bộ đếm review 8, không đổi bộ đếm rà 32; phần chiến lược đã ghi ở lần rà 32, không lặp lại. Rồi `AD-05`: nhóm một của dòng 3 (không gian làm việc, hai thao tác) theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», mục 9, trường 6 và 15 của phiếu AD-05 ở mục 8, phần «Dòng thêm bởi AD-05» trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`. Khâu chốt: `$W/tmp/run_close.py` với script của lượt cho lượt có review (mẫu `$W/tmp/r33.py`, số liệu bằng script như `$W/tmp/r33_facts.py`); `$W/tmp/test_run_close.py` với một tệp đặc tả JSON cho lượt thêm phép thử (mẫu `$W/tmp/r32.json`), chạy `--dry` trước. Nếu chủ dự án duyệt G-8 thì soạn phiếu AD-20 ở mục 8 trước. Chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định khi có thay đổi mã. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: `amc-auto-pg` đang chạy (dựng lại ở lượt 09:46 ngày 12/12/2026 với tệp env mới, lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md). Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.",
)
c.pipe("| Kế tiếp |", f"Rà 32 ở lượt {at}: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án")
c.counters(33, 33, 0, 6, 8, 0, "Sau review quản trị lần thứ ba; review gần nhất ở đầu lượt 01:43 ngày 12/12/2026")
brief_trusted("6. Scope")
c.brief(HEAD, "6. Scope", f"Lượt {at} ngày {T['today']}: rà 32 ở đầu lượt, không thêm phép thử; từ lượt kế phần còn lại của dòng 3 làm theo bốn nhóm tài nguyên.")
brief_trusted("15. Stop, rollback, handoff")
c.brief(HEAD, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế mở đầu bằng review quản trị tám lượt rồi làm nhóm một của dòng 3 (không gian làm việc); lab đang chạy, container mô hình không chạy.")
c.journal(
    f"| 2026-12-12, {T['started']} đến {at} | AD-05 | Rà 32 (lần thứ nhất) ở đầu lượt: rà toàn bộ lộ trình và các câu hỏi chiến lược, kết luận ở lưu trữ phần A; kết luận ngắn ở mục 9; hai quyết định ở phần B; đề xuất G-8 chờ chủ dự án. Không đổi mã, không gọi mô hình. | commit ghi sổ của lượt này | Không chạy test trong lượt này vì không đổi mã; số liệu của review lấy bằng script (`$W/evidence/AD-05/review32-facts.json`: {F['runs']} dòng lượt có giờ, {F['total']} phút, {F['commits']} commit) | Lượt kế: review quản trị tám lượt, rồi nhóm một của dòng 3 |"
)
c.lesson("Lần rà theo lộ trình cần một script lấy số trên toàn bộ lịch chạy, và phải mô tả đúng số nó đếm: số dòng có giờ ở bảng lượt không bằng số lượt định kỳ (một lượt có thể ghi nhiều dòng, tám dòng đầu có chú thích «khi ghi sổ»). Ghi «số dòng lượt có giờ» kèm cách tính, không ghi «số lượt».")
written = c.write()
assert written == ("dry run complete" if c.dry else "written"), written
