# AMC-SALES-PERMIT-CHOICE-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-PERMIT-CHOICE-01 |
| Bối cảnh | Reviewer yêu cầu chỉnh hai câu JH-64 và tám câu BQ-75. |
| Mục tiêu | Sales dùng đúng cặp nguồn đo và quyền cho từng ngày. Catalog nhận đúng việc để giải quyết phần chưa rõ. |
| Căn cứ | SALES-ADVICE/1, SIGNED-BASIS.md và phiếu điểm 80bb91bf89fb94ea1681d4132746d0744a3714655d549a7bfbb0fe638e2ce51c. |
| Baseline | Candidate 003f434efdc4ff00fb436ab28782fdc031357b26. |
| Phạm vi | Ghi chú có đích mở hoặc chưa giải nghĩa, quyền thay thế, dòng dung tích đang thiếu vị trí và có hai số. |
| Ngoài phạm vi | Sản phẩm phát hành, quyền thật, mô hình và holdout. |
| Hành vi | Làm rõ phạm vi trước khi giao rà soát. Quyền bị ràng buộc cần rà nếu được chọn. Quyền độc lập phải vượt toàn bộ điều kiện gốc. |
| Kỹ thuật | Python 3.12.14, thư viện chuẩn, cùng CLI Sales và policy. |
| Nghiệm thu | Bảo toàn quyết định, claim và lời đã đạt trên dữ liệu kế thừa. Khi giữ số, phiếu và điều kiện đọc riêng xác định được căn cứ còn thiếu. |
| Kiểm thử | RED/GREEN, hai dạng câu hỏi, bộ unittest Sales, CLI trên input kế thừa và sản phẩm DEV mới với quyền thay thế thực sự xuất hiện trong hồ sơ. |
| An toàn | Dữ liệu tổng hợp, kiểm điều kiện hiệu lực và phạm vi trước khi trích dẫn. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md. |
| Bằng chứng | Khóa commit/tree, stdin, stdout, receipt và manifest. |
| Dừng và bàn giao | Giữ sai lệch để reviewer kiểm. Rollback bằng revision cha. VT-93 và RV-63 giữ hồ sơ gốc. |
