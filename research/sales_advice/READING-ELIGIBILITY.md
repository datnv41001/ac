# AMC-SALES-READING-ELIGIBILITY-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-READING-ELIGIBILITY-01 |
| Bối cảnh | Reviewer chấm đúng 32/32 quyết định trên DH-42. Bốn câu còn cần biên tập, thuộc hai hồ sơ. |
| Mục tiêu | Sales giải thích vì sao giữ số. Catalog nhận đủ điều kiện để giải quyết trên dòng ký hiện có và biết khi nào tìm nguồn khác. |
| Tham chiếu | Hợp đồng SALES-ADVICE/1, READING-VALIDATION.md, phiếu điểm SHA-256 4d14b4ae1976c5ec5e94d135b016b0a347be5b4bc8a9858bde14ed27fa782410. |
| Baseline | datnv41001/ac, nhánh research/amc-sales-reading-validation, d49f28a4a6eb79ea68ce7708501d424b705256ba. |
| Phạm vi | wrong_unit và binding_note, mỗi hồ sơ gồm câu đơn và câu ghép. |
| Ngoài phạm vi | Workflow phát hành, inference, quyền production, dữ liệu thật và hồ sơ kín. |
| Hành vi | Khi cột là khối lượng và dòng ký là dung tích, tra vị trí và xác minh đơn vị. Khi BT ràng buộc NK, nhánh dùng NK phải xác nhận đã rà soát theo BT. Nguồn thay thế phải đủ căn cứ riêng. |
| Ràng buộc | Python 3.12.14, hàm tất định, standard library, giữ schema, scope và quyền dùng số theo ngày. |
| Nghiệm thu | Bốn quyết định và claim giữ nguyên. Hai lời Sales của binding_note giữ nguyên byte; cả phiếu và điều kiện khi đọc riêng phân biệt nhánh dùng NK với nguồn thay thế. |
| Kiểm thử | RED trên cha, GREEN, suite Sales và CLI. DEV riêng kiểm dòng đủ/thiếu vị trí, đơn vị, nguồn có/không bị ràng buộc, sai đợt và quyền ngày hỏi. |
| Bảo mật | Chỉ dùng fixture tổng hợp, chạy cục bộ theo guard DEV. |
| Tài liệu | Cập nhật HANDOFF và lộ trình để tiếp quản đúng commit. |
| Bằng chứng | Gói review có manifest, Git bundle, stdout/stderr, receipt và đối chiếu từng trường. Kiểm hash archive VT-93 và RV-63. |
| Điều kiện dừng và bàn giao | Điều tra sai khác ngoài phạm vi trước khi gửi reviewer. Giữ bản cha và kết quả lịch sử. Reviewer quyết định mức dùng ngay trên first return đã khóa. |
