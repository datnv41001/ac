# AMC-SALES-SOURCE-ELIGIBILITY-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-SOURCE-ELIGIBILITY-01 |
| Bối cảnh | Trên YH-63, reviewer chấp nhận quyết định đầu tiên ở cả 32 ca nhưng chỉ 22 ca có lời khách, phiếu và điều kiện báo lại dùng ngay. |
| Mục tiêu | Sales nói được căn cứ nào đã đủ; Catalog chỉ nhận việc còn thiếu trên dòng đo hoặc quyền báo số. |
| Tham chiếu | Contract SALES-ADVICE/1 và phiếu điểm AMC-SALES-READING-RESTRICTIONS-01, SHA-256 `c6feacad4e4799a8766ec4bae8cf6a9b0d1253132bdccab720124ade665e14da`. |
| Baseline | Candidate nghiên cứu `cf955fb810563b89e756b62d7aa82aba27c1a496`, tree `7e067d5c1838838e5408872458a41a8461969a06`. |
| Phạm vi | Hai dạng hỏi ở bốn hồ sơ nghiệp vụ và một hồ sơ biên tập của YH-63. |
| Ngoài phạm vi | Thực thi holdout, xác nhận nhu cầu doanh nghiệp, thay đổi runtime phát hành và các workflow đã khóa. |
| Yêu cầu | Loại đúng chứng từ bị cấm; xử lý độc lập tranh chấp 15 mL, quyền thay thế, biên bản riêng hoặc nhu cầu lấy một dòng độc lập; viết hoa “Tra vị trí” khi bắt đầu câu. |
| Thiết kế | Đối chiếu đích lệnh cấm với các dòng đo và văn bản quyền trong cùng phạm vi. Tái sử dụng kiểm quyền ngày hỏi sau lệnh dừng, phép quy đổi dung tích và phiếu phân xử đã có. Chuyển chỉ thị chưa giải được cho Catalog. |
| Nghiệm thu | Giữ kín số chưa đủ căn cứ. Khi đủ dòng đo và quyền, trả ngay. Mỗi trường đọc riêng chỉ đúng việc còn lại; giữ lời Sales đã đạt ở hồ sơ chỉ sửa chữ hoa. |
| Kiểm thử | RED/GREEN và ca DEV mới MR-62 gồm quyền thay thế đúng ngày hoặc bắt đầu muộn, hai đơn vị tương đương hoặc mâu thuẫn, hai dòng bị cấm, dòng thứ ba độc lập, biên bản, vị trí, policy và thuộc tính độc lập. |
| An toàn | Dữ liệu tổng hợp; Python 3.12.14 standard library, tiến trình con DEV có guard. Bảo toàn các archive VT-93 và RV-63. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md dẫn đến task và vòng review. |
| Bằng chứng | Commit/tree, bundle, SHA-256, manifest, nhật ký RED/GREEN, đầu vào và stdout gốc, biên nhận CLI, sai khác từng trường. |
| Dừng và bàn giao | Giữ mọi kết quả lỗi. Reviewer chấm mười câu mục tiêu và các ca mới; dùng archive cha để kiểm hồi quy. |
