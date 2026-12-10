# AMC-SALES-VOLUME-RECONCILIATION-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-VOLUME-RECONCILIATION-01 |
| Bối cảnh | Reviewer ghi nhận 40/40 quyết định MK-61 đúng và 36/40 câu dùng ngay. Bốn câu còn lại thuộc mass_other và expired_dispute. |
| Mục tiêu | Catalog đối chiếu đúng hai đại lượng dung tích trong cùng lần xác thực. Sales hẹn đủ việc cần làm trước khi báo lại cho khách. |
| Tham chiếu | SALES-ADVICE/1, GRANT-FOLLOWUP.md và phiếu điểm SHA-256 1aa06f72db2b1b2e8f947dcdce41fdd2cdf1aeb3998f689085e3025d0c5d3012. |
| Baseline | datnv41001/ac, research/amc-sales-grant-followup, 74b59829760da6d28ae4cab090331af44a7a1415. |
| Phạm vi | Hai dạng hỏi mỗi hồ sơ. Chỉnh phiếu giao của mass_other và lời khách của expired_dispute. |
| Ngoài phạm vi | Dữ liệu thật, phát hành, thay đổi hợp đồng, mở quyền dùng số và chấm lại bộ kín. |
| Hành vi | So dung tích ô số với số trên phiếu gộp cùng phạm vi sau quy đổi. Giữ riêng khối lượng trên dòng ký. Khi quyền hết hạn, gộp thời hạn, việc đối soát hai phiếu, chốt số và xác nhận quyền ngày hỏi. |
| Ràng buộc | Python 3.12.14 standard library, số học Decimal, giữ schema và quyền. |
| Nghiệm thu | Bốn thay đổi đúng trường reviewer đánh dấu; giữ các trường đã đạt và thuộc tính có nguồn của câu ghép. |
| Kiểm thử | RED/GREEN trên DEV mới, toàn bộ unittest Sales, CLI trên DEV cũ và DEV mới. Có đối chứng tương đương, sai đại lượng, nhiều phiếu, khác phạm vi, quyền còn hiệu lực hoặc hết hạn. |
| An toàn | Fixture tổng hợp, Python isolated và guard DEV. Bảo toàn dữ liệu và biên nhận gốc. |
| Tài liệu | Cập nhật HANDOFF và roadmap tại đúng nhánh nghiên cứu. |
| Bằng chứng | Commit/tree, Git bundle, manifest, RED/GREEN, stdout, stdin, receipt và đối chiếu trường. |
| Dừng và bàn giao | Kiểm mọi sai khác ngoài bốn câu và dừng bàn giao nếu số hoặc quyền trả khách sai. Bản cha và hai archive lịch sử giữ nguyên. Reviewer quyết định mức dùng ngay. |
