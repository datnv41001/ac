# AMC-SALES-MEASURE-DISPUTE-01

1. **Task ID** · AMC-SALES-MEASURE-DISPUTE-01.
2. **Bối cảnh** · Reviewer dùng ngay 29/36 lời đáp của parent. Năm ca chưa diễn đạt đúng tranh chấp số đo và hai ca phát sinh việc Sales từ lời nhắc lại.
3. **Mục tiêu** · Sales trả ngay phần đã có nguồn. Catalog có đủ chứng từ để quyết định số đo áp dụng mà không phải tra lại từ đầu.
4. **Căn cứ** · SALES-ADVICE/1, yêu cầu PO về QL và PD, [vòng trước](QUALIFIED-READING.md), receipt reviewer SHA-256 `6428629cb81e56b7ece80abd7d08ab63b3f3e91d65589abf3a3b9411c1a1a734`.
5. **Baseline** · datnv41001/ac, research/amc-sales-qualified-reading, `317796ddbac5561020bd23847448c238621efa68`.
6. **Phạm vi** · Chiều cao toàn sản phẩm theo cấu hình và tư thế, phân luồng lời nhắc có SKU cuối câu.
7. **Ngoài phạm vi** · R1, R2, thay đổi baseline phát hành và triển khai.
8. **Yêu cầu** · Khách biết phiếu đang bất nhất. Catalog nhận đúng giá trị, đơn vị, source ID, tài liệu, revision và vị trí. Lời nhắc giữ nguyên việc thật sự còn mở.
9. **Kỹ thuật** · CLI Sales tất định hiện có, Python 3.12.14 standard library.
10. **Nghiệm thu** · Bảo toàn điều kiện đo, trả lời phần đủ nguồn, phân biệt tranh chấp với thiếu số đo và với hai tư thế khác nhau. Một quy đổi tương đương không tạo tranh chấp.
11. **Phép thử** · DEV RED/GREEN với sản phẩm và phiếu mới, hoán vị nguồn và thứ tự điều kiện, đối chứng thay đổi biến thể/tư thế, so sánh lời nhắc với câu gốc, hỏi thêm, kiểm qua CLI và hồi quy Sales.
12. **An toàn** · Dữ liệu tổng hợp cục bộ, bỏ credential của worker, chặn network và process launch trong Python.
13. **Tài liệu** · Cập nhật HANDOFF, roadmap và ví dụ lời đáp kèm hai phiếu QL/PD.
14. **Bằng chứng** · Khóa commit/tree, source digest, stdin/stdout/stderr, kết quả đối chứng parent/candidate, manifest và ZIP.
15. **Dừng và bàn giao** · Bảo toàn first return. Rollback về parent. Reviewer quyết định tính hữu ích trên ca mới sau khi khóa candidate.

## Kết quả qua CLI

Trên câu hỏi mới về BD-71 bản gọn, Sales dẫn NT và trả ngay màu vàng nghệ chỉ áp dụng cho gờ chặn mép dưới. Sales báo hai phiếu hiện hành chưa thống nhất về chiều cao sau khi tháo cả bốn chân, mặt bàn nằm ngang. Chỉ Catalog nhận hai số đo cần phân xử. QL ghi 267 mm, revision Q3, Bảng H dòng 7. PD ghi 279 mm, revision P9, Trang 2 ô H4. Catalog cần chỉ ra giá trị áp dụng, phiếu có hiệu lực và vị trí trước khi Sales trả số cho khách. [First return QL/PD](MEASURE-DISPUTE-QL-PD.json).

24 ca DEV mới dùng bàn cân nhãn CN-58. Cùng bộ nguồn được hỏi theo bốn cách, ở hai trạng thái mã tấm kê và ba trạng thái đo. Với cùng bộ tiêu chí cho lời khách và phiếu nội bộ, parent đạt 12/24, candidate đạt 24/24. Phép kiểm riêng đối chiếu toàn bộ phản hồi có và không có câu nhắc ở cả hai trạng thái mã. Khi khách hỏi thêm giá hoặc chiều cao, phần hỏi thêm vẫn được xử lý. Hai số đo ở đơn vị khác nhau nhưng quy đổi bằng nhau được nhận diện là cùng giá trị.

178/178 unittest Sales đạt. Hai phép hồi quy cũ nay kiểm theo trường cần phân xử và ràng buộc từng giá trị với đúng phiếu, revision, vị trí. Ba ca DEV công khai giữ nguyên stdout theo byte. Bộ pytest toàn ứng dụng chưa chạy do interpreter stdlib thiếu pytest. Các lỗi độc lập cũ ở 08, 13, 20, 33, 35 (phân xử), 11 và 34 (nhắc lại) giữ kết quả gốc. Reviewer cần đánh giá mức dùng ngay trên ca mới.
