# AMC-SALES-SOURCE-CHOICE-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-SOURCE-CHOICE-01 |
| Bối cảnh | PF-83 đúng 44/44 lời khách, 38/44 toàn ca. Có sáu phiếu cần sửa và bốn điều kiện báo lại cần sửa. |
| Mục tiêu | Catalog biết phải kiểm gì cho nguồn định dùng. Sales báo ngay theo nguồn độc lập đủ quyền. |
| Căn cứ | SALES-ADVICE/1, VOLUME-RECONCILIATION.md, phiếu reviewer 29951e3a608ea9d4ca65ba6f104e1f8389db72eebd01d887441d8a2858415bc6. |
| Baseline | datnv41001/ac, research/amc-sales-volume-reconciliation, 5d5d266247c40d26aa6b50b8a85ab966ad0f4a6c. |
| Phạm vi | zero_cell, inconsistent_mixed, no_mixed_locator, mỗi hồ sơ có câu đơn và ghép. Đối chứng thêm nguồn dung tích độc lập thực sự vào input. |
| Ngoài phạm vi | Dữ liệu thật, hai holdout kín, phát hành và thay đổi quyền. |
| Hành vi | Hỏi ý nghĩa ô 0 trước khi so. Khi dựa vào phiếu gộp, tra vị trí còn thiếu hoặc phân xử hai số đã quy đổi rồi chốt dòng riêng. Nhánh độc lập xác thực dòng đã ký đúng phạm vi và quyền tại ngày hỏi. |
| Kỹ thuật | Python 3.12.14 standard library, decimal, schema và điểm vào CLI cũ. |
| Nghiệm thu | Giữ toàn bộ lời khách đã chấm. Tách việc theo nguồn trong cả phiếu và điều kiện đọc riêng. Không bỏ qua xung đột giữa các dòng dung tích riêng hoặc chỉ thị ràng buộc nguồn hay quyền đang dùng. |
| Kiểm thử | RED/GREEN, unittest Sales, first return CLI cho input kế thừa và DEV trên sản phẩm mới. Có số 0, đổi đơn vị, thiếu vị trí, nhiều nguồn, khác đợt, thiếu quyền và hạn chế dùng nguồn. |
| An toàn | Môi trường con tối giản với guard DEV. Dữ liệu tổng hợp, 0 model call và 0 hosted dispatch. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md. |
| Bằng chứng | Gói Git, khóa commit/tree, digest đầu vào, stdout, thay đổi theo trường và SHA-256 hai archive lịch sử. |
| Dừng và bàn giao | Dừng khi chưa giải thích được thay đổi quyền hoặc lời khách cũ. Bản cha là điểm quay lại. Reviewer chấm phiếu, điều kiện và giá trị lời Sales. |
