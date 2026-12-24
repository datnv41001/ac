"""Apply the six owner-approved proposals of archive part G to the governance documents.

Each old text must occur exactly the expected number of times; otherwise nothing is written for that file.
Usage: apply_g.py <repository root>
"""

import sys
from pathlib import Path

LEDGER = [
    # G-6: the goal, ledger section 1
    (
        "- Tự chủ trong phạm vi kỹ thuật ở môi trường phát triển: mã, migration, test, giao diện, tài liệu, công cụ lab, trên `main` của bản sao làm việc.",
        "- Mục tiêu là hoàn thiện toàn bộ AMC theo điều lệ hiện tại, phục vụ nhiều ngành nghề, doanh nghiệp, tổ chức, agency, hộ kinh doanh và cá nhân. Các hạng mục AD chỉ là backlog đã xác định. Đóng xong một milestone thì đối chiếu lại điều lệ để tìm việc còn thiếu (mục 9). Không tạo việc vô ích để kéo dài lịch, và không dừng vì hết danh sách trong khi còn việc hợp lệ có giá trị thuộc phạm vi được giao.\n"
        "- Tự chủ trong phạm vi kỹ thuật ở môi trường phát triển: mã, migration, test, giao diện, tài liệu, công cụ lab, trên `main` của bản sao làm việc.",
        1,
    ),
    # G-4: hard limit 8
    (
        "8. Không xóa bằng chứng nghiệm thu hay các lượt chạy thất bại đã ghi trong repo. Không xóa test để được xanh.",
        "8. Không xóa bằng chứng nghiệm thu hay các lượt chạy thất bại đã ghi trong repo. Không xóa test để được xanh. Không vô hiệu hóa, xóa hay chuyển test quan trọng thành skip hoặc xfail chỉ để đạt kết quả xanh.",
        1,
    ),
    # G-1: process step 4
    (
        "4. **Nghiên cứu khi cần.** Thiếu thông tin thì tự tìm: tài liệu chính thức, mã nguồn, nghiệp vụ thật, sản phẩm tham chiếu, mã nguồn mở. Ưu tiên nguồn xác minh được; không coi bài quảng cáo là bằng chứng năng lực. Đủ cơ sở rồi thì làm; không dành trọn lượt để nghiên cứu.",
        "4. **Nghiên cứu.** Thiếu thông tin thì tự tìm: tài liệu chính thức, mã nguồn, nghiệp vụ thật, sản phẩm tham chiếu, mã nguồn mở. Ưu tiên nguồn xác minh được; không coi bài quảng cáo là bằng chứng năng lực. Nghiên cứu phục vụ việc đang làm thì đủ cơ sở rồi phải làm. Hạng mục nghiên cứu có phiếu 15 trường ở mục 8, thêm mục tiêu, thời gian, nguồn lực, tiêu chí đánh giá và đầu ra, thì được dành trọn lượt và phải cho kết quả kiểm chứng, quyết định kỹ thuật, benchmark hoặc phương án có giá trị; ghi nguồn vào lưu trữ phần C.",
        1,
    ),
    # G-4: process step 7, the default suite
    (
        r"""`env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider`. Không thất bại, số đạt không ít hơn sàn ở mục 0.""",
        r"""`env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider`. Không thất bại, số đạt không ít hơn sàn ở mục 0. Số bỏ qua và xfail không cao hơn mức ở mục 0 trừ khi phiếu nêu lý do. Trước khi sửa mã, nếu HEAD hoặc cây sạch khác với commit của sàn thì chạy bộ mặc định trước.""",
        1,
    ),
    # G-4: process step 7, the interface
    (
        "chụp ảnh 1440 px (chuột) và 390 px (cảm ứng mô phỏng) vào `$W/evidence/<mã>/`, giao diện sáng và tối.",
        "chụp ảnh 1440 px (chuột), 820 px (máy tính bảng) và 390 px (cảm ứng mô phỏng) vào `$W/evidence/<mã>/`, giao diện sáng và tối; duyệt được bằng bàn phím; báo cáo hiệu năng đo được.",
        1,
    ),
    # G-2: process step 8
    (
        r"""8. **Lưu kết quả.** Commit cục bộ trên `main`, chỉ đúng các tệp của hạng mục, thông điệp ngắn nêu hành vi. Rồi `"$PY" scripts/auto_backup.py --folder "$W/backup"`.""",
        "8. **Lưu kết quả.** Commit cục bộ trên `main` phần mã của hạng mục, chỉ đúng các tệp của hạng mục, thông điệp ngắn nêu hành vi.",
        1,
    ),
    # G-2: process step 10
    (
        "10. **Kết thúc.** Bảo đảm không còn thao tác ghi dở.",
        r"""10. **Kết thúc.** Commit phần ghi sổ của bước 9 nếu còn; rồi `"$PY" scripts/auto_backup.py --folder "$W/backup"` và đối chiếu `HEAD.txt` với `git rev-parse HEAD`. Bảo đảm không còn thao tác ghi dở.""",
        1,
    ),
    # G-3: the review paragraph
    (
        "Ghi kết luận vào lưu trữ phần A và đặt lại bộ đếm.",
        "Ghi kết luận vào lưu trữ phần A và chỉ đặt lại bộ đếm \"lượt có tiến triển từ review 8\"; bộ đếm \"từ lần rà 32\" chỉ đặt lại sau một lần rà 32. Mỗi lượt cập nhật bộ đếm ở mục 0 theo đúng loại: có tiến triển; thất bại, tức đã lấy khóa mà không ra kết quả kiểm chứng; BUSY hoặc BLOCKED, tức không có khóa. Ba lượt liên tiếp đã lấy khóa mà không có tiến triển thì lượt kế dành cho phân tích nguyên nhân gốc và đề xuất đổi phương pháp, ghi ở lưu trữ phần A; không lặp lại cách làm cũ.",
        1,
    ),
    # State that the process now relies on
    (
        "| Sàn test | Mặc định: 934 phép thử thu thập,",
        "| Sàn test | Mặc định, đo tại `c8a0668`: 934 phép thử thu thập,",
        1,
    ),
    (
        "| Chờ chủ dự án | Sáu đề xuất G-1 đến G-6 ở lưu trữ phần G; hai gói quyết định XD-01, XD-02 (mục 10) |",
        "| Chờ chủ dự án | Hai gói quyết định XD-01, XD-02 (mục 10); không có đề xuất nào chờ duyệt |",
        1,
    ),
    (
        "Ba lượt liên tiếp đã lấy khóa mà không có tiến triển thì lượt kế dành cho phân tích nguyên nhân gốc và đề xuất đổi phương pháp, ghi ở lưu trữ phần A; không lặp lại cách làm cũ. Lượt BUSY và BLOCKED chỉ tăng bộ đếm, không ghi dòng nhật ký. Hai câu này nằm ở đây trong lúc chờ đề xuất G-3 được duyệt vào mục 5.",
        "Quy tắc cập nhật bộ đếm nằm ở mục 5, đoạn \"Review quản trị\". Lượt không có khóa không sửa sổ nên không tự cộng được: trước khi kết thúc nó thêm đúng một dòng vào `$W/logs/run-tally.log` (giờ, `BUSY` hoặc `BLOCKED`, mã hạng mục của khóa). Lượt kế tiếp có khóa đếm các dòng sau số đã ghi trong `$W/logs/run-tally.folded` (chưa có tệp thì tính từ đầu), cộng vào hai bộ đếm \"không có khóa\", rồi ghi số dòng đã cộng vào tệp đó.",
        1,
    ),
    (
        "danh sách đầy đủ ở lưu trữ phần G, G-5.",
        "danh sách ở phần H của Master Instructions.",
        1,
    ),
    (
        "| Nội dung cũ và mới từng chỗ ở lưu trữ phần G |",
        "| Nội dung cũ và mới từng chỗ ở lưu trữ phần G |\n\nDòng \"Duyệt sáu đề xuất G-1 đến G-6\" đã xong: chủ dự án duyệt cả sáu lúc 11:37 ngày 11/12/2026; các đề xuất đã được áp dụng.",
        1,
    ),
]

MASTER = [
    (
        "Chỉ nghiên cứu khi phục vụ việc đang làm; đủ cơ sở rồi thì triển khai.",
        "Nghiên cứu phục vụ việc đang làm thì đủ cơ sở rồi phải triển khai. Ngoài ra được tổ chức hạng mục nghiên cứu độc lập có phiếu: mục tiêu, thời gian, nguồn lực, tiêu chí đánh giá, đầu ra. Một lượt có thể dành trọn cho một hạng mục như vậy khi nó tạo được kết quả kiểm chứng, quyết định kỹ thuật, benchmark hoặc phương án có giá trị.",
        1,
    ),
    (
        "định tuyến mô hình, đánh giá và độ tin cậy của AI,",
        "định tuyến mô hình, phương pháp suy luận và giải quyết vấn đề, đánh giá và độ tin cậy của AI,",
        1,
    ),
    (
        "Mỗi vai trò được đánh giá theo: hiểu nghiệp vụ; hiểu người dùng; hiểu bối cảnh doanh nghiệp; dùng đúng tri thức; phân tích dữ liệu; tìm kiếm và kiểm chứng thông tin; suy luận; lựa chọn phương án; dùng công cụ; phối hợp với vai trò khác; tạo đầu ra dùng được; phản biện kết quả; nhận biết giới hạn; xử lý tình huống thiếu dữ liệu; tuân thủ quyền hạn; chi phí và độ trễ.",
        "Mỗi vai trò được đánh giá theo 21 tiêu chí của AMC AI Capability Benchmark: hiểu mục tiêu; hiểu nghiệp vụ marketing; hiểu doanh nghiệp; hiểu khách hàng; nghiên cứu thông tin; sử dụng tri thức; phân tích dữ liệu; suy luận; lựa chọn phương án; giải quyết vấn đề; sáng tạo; thực thi công việc bằng công cụ; phối hợp với các vai trò khác; tự phản biện; nhận biết giới hạn; xử lý tình huống thiếu dữ liệu; tuân thủ quyền hạn; tổng quát hóa qua nhiều ngành; chất lượng đầu ra; tỷ lệ hoàn thành công việc; chi phí và độ trễ. Kiểm kê dụng cụ đo đã có trong repository trước khi tạo mới.",
        1,
    ),
]

BACKUP = [
    (
        "Quy trình ở mục 5 của [sổ](AMC-AUTO-DEV-LEDGER.md) hiện gọi sao lưu ngay sau commit của hạng mục (bước 8), trước khi ghi sổ ở bước 9. Đề xuất P2 chờ chủ dự án duyệt dời lệnh này xuống sau commit cuối của lượt, commit gồm cả sổ và lưu trữ.",
        "Quy trình ở mục 5 của [sổ](AMC-AUTO-DEV-LEDGER.md) gọi sao lưu ở bước 10, sau commit cuối của lượt; commit đó gồm cả sổ và lưu trữ. Chủ dự án duyệt thứ tự này ngày 11/12/2026 (đề xuất G-2).",
        1,
    ),
]

ARCHIVE = [
    ("| Chờ duyệt |", "| Đã duyệt |", 6),
    (
        "### G-1 · Hạng mục nghiên cứu có phiếu được dành trọn lượt",
        "**Ghi chú áp dụng, ngày 11/12/2026 lúc 11:37.** Chủ dự án duyệt cả sáu đề xuất. Đã áp dụng đúng văn bản \"Mới\" vào lời gọi của lịch, bản sao trong repo, sổ mục 1, 3, 5 và Master Instructions phần D, H; lời gọi và bản sao trùng khít, 18 942 ký tự, 109 dòng. Lượt không có khóa không sửa sổ nên không tự cộng được bộ đếm: nó ghi một dòng vào `$W/logs/run-tally.log`, và lượt kế tiếp có khóa mới cộng vào mục 0; cơ chế ghi ở mục 0 của sổ.\n\n### G-1 · Hạng mục nghiên cứu có phiếu được dành trọn lượt",
        1,
    ),
    (
        "| 2026-12-11, 10:48 đến 11:35 (khi ghi sổ) | AD-33 |",
        "| 2026-12-11, 11:36 đến 11:45 (khi ghi sổ) | AD-33 | Chủ dự án duyệt cả sáu đề xuất ở phần G. Phiên làm việc với chủ dự án, có khóa: áp dụng đúng văn bản đã duyệt vào lời gọi của lịch và bản sao, sổ mục 1, 3, 5, Master Instructions phần D và H; ghi cơ chế kiểm đếm lượt không có khóa ở mục 0. Chỉ đổi tài liệu, không đổi mã. | commit tài liệu của dòng này | lời gọi và bản sao trùng khít, 18 942 ký tự, 109 dòng; không chạy lại bộ test vì không đổi mã | AD-01 |\n| 2026-12-11, 10:48 đến 11:35 (khi ghi sổ) | AD-33 |",
        1,
    ),
    (
        "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |\n|---|---|---|---|---|---|\n",
        "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |\n|---|---|---|---|---|---|\n"
        "| 2026-12-11 | Duyệt cả sáu đề xuất G-1 đến G-6 | Mỗi đề xuất ứng với một lỗi đã kiểm chứng: cấm nghiên cứu trọn lượt, sao lưu trước khi ghi sổ, bộ đếm chung, sàn test lỏng, danh sách tiêu chí lệch, thiếu câu mục tiêu | Giữ nguyên bản V2 | Kiểm đếm lượt không có khóa dựa vào một tệp ngoài repo | Chủ dự án, 11/12/2026 lúc 11:37 |\n",
        1,
    ),
]

FILES = {
    "docs/AMC-AUTO-DEV-LEDGER.md": LEDGER,
    "docs/AMC-MASTER-INSTRUCTIONS.md": MASTER,
    "docs/AMC-AUTO-DEV-BACKUP.md": BACKUP,
    "docs/AMC-AUTO-DEV-ARCHIVE.md": ARCHIVE,
}

root = Path(sys.argv[1])
staged = {}
for name, edits in FILES.items():
    text = (root / name).read_text(encoding="utf-8")
    for old, new, expected in edits:
        found = text.count(old)
        if found != expected:
            print(f"STOP {name}: expected {expected}, found {found}: {old[:70]}")
            sys.exit(1)
        text = text.replace(old, new)
    staged[name] = text
for name, text in staged.items():
    (root / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"applied {len(FILES[name])} edits to {name}")
