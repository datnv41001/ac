# AMC-SALES-GRANT-FOLLOWUP-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-GRANT-FOLLOWUP-01 |
| Bối cảnh | Reviewer chấm KY-58 đạt 6/6. LB-49 đúng quyết định 34/34 nhưng còn tám câu phải biên tập. |
| Mục tiêu | Sales gửi được một lời hẹn cụ thể. Catalog biết phải kiểm ô nào, dòng ký nào, quyền nào, cho ngày nào. |
| Tham chiếu | SALES-ADVICE/1, READING-AUTHORITY.md, phiếu điểm reviewer SHA-256 b60c541d758fbadb6ff72dcead3d8cdb512ef9b02a300a8be8d2ad4b5fe95bb6. |
| Baseline | datnv41001/ac, research/amc-sales-reading-authority, 65c6453c2e695e71dd70b798aabca0adaad95917. |
| Phạm vi | Hai dạng hỏi của volume_cell_mass_line, replacement_no_grant, read_and_grant và expired. |
| Ngoài phạm vi | Runtime đã phát hành, suy luận model, hồ sơ kín, production. |
| Yêu cầu | Phiếu dẫn cả ô dung tích và dòng ký khối lượng. Điều kiện độc lập dẫn đúng nguồn đo thay thế khi chờ quyền. Tách rà soát dòng đo khỏi rà soát văn bản mở lại, kiểm hiệu lực một lần. Hẹn một lần khi quyền hết hạn. |
| Ràng buộc | Giữ schema, chính sách, quyền và toàn bộ claim. Python 3.12.14 standard library. |
| Nghiệm thu | Đối chiếu từng trường bị chấm, giữ các trường đã đạt. Câu ghép vẫn trả thông tin độc lập có nguồn. |
| Kiểm thử | RED trên cha, GREEN, bộ unittest Sales và CLI DEV với sản phẩm mới, gồm thứ tự chứng từ đảo, ô số khác dòng ký, thiếu quyền, hết quyền và nguồn đã bị thay thế. |
| An toàn | Dữ liệu tổng hợp, tiến trình cô lập Python và guard DEV, không credential hoặc dịch vụ thật. |
| Tài liệu | Cập nhật HANDOFF, roadmap và đường dẫn bằng chứng cho người tiếp quản. |
| Bằng chứng | Git bundle, commit/tree, input và first return đã khóa, receipt, khác biệt theo trường và manifest. |
| Dừng và bàn giao | Kiểm riêng mọi sai khác ngoài tám câu. Bảo toàn bản cha và đối chiếu checksum archive VT-93/RV-63. Reviewer quyết định mức dùng ngay trên đầu ra đã khóa. |
