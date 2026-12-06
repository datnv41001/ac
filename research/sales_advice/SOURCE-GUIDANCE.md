# AMC-SALES-SOURCE-GUIDANCE-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-SOURCE-GUIDANCE-01 |
| Bối cảnh | Reviewer chấm 30/34 ca MR-62 dùng ngay, cùng 10/10 ca YH-63 trong gói cha. Bốn ca MR-62 còn lại có quyết định giữ dung tích đúng nhưng ba trường hướng dẫn chưa đủ cụ thể. |
| Mục tiêu | Sales giải thích được vì sao khách phải chờ. Catalog nhận được đúng chứng từ, người cần hỏi và điều kiện để Sales báo lại. |
| Tham chiếu | SALES-ADVICE/1. Phiếu điểm của AMC-SALES-SOURCE-ELIGIBILITY-01 có SHA-256 `55d6403edd4b88ccb989e7318efbdf80925dfeed7c443a0a24a2f5f0b3e5663b`. |
| Baseline | Candidate nghiên cứu `7ad39b37c6eb57374ef02fcb7ecf23f77ddceab6`, tree `8471f21cb34d26f8d2c88a2bbe6457ea8eed0984`. |
| Phạm vi | Câu đơn và câu ghép của hai hồ sơ MR-62 có chỉ thị ở RD. |
| Ngoài phạm vi | Thay đổi workflow phát hành, chạy lại bộ kín, xác nhận quyền kinh doanh hay sử dụng thực tế của khách hàng. |
| Yêu cầu | Giữ lệnh cấm NG, lấy hướng dẫn của tổ trưởng theo RD và xác minh điều kiện cho KF. Khi RD cấm ZX, giữ mã ZX riêng, đối soát KF và NG một lần và chốt nguồn trước khi dùng WA cho 21/10. |
| Thiết kế | Tách mã đích của lệnh cấm, chỉ thị đang chờ và quyền báo theo ngày. Kiểm mã tài liệu nguyên vẹn trên căn cứ đang xét. Tái sử dụng phép quy đổi, hàm đối soát hai dòng đã ký và quy tắc xác minh quyền. Chỉ gắn việc tra hướng dẫn với một dòng còn có thể dùng. |
| Nghiệm thu | Mỗi lời khách, phiếu Catalog và điều kiện báo lại đọc riêng phải đúng việc. Khách giữ được các thuộc tính đã đủ nguồn, số tranh chấp chỉ xuất hiện trong phiếu nội bộ. |
| Kiểm thử | Regression theo byte và theo trường. QH-76 gồm 14 hồ sơ với câu đơn và ghép. Có chỉ thị đảo thứ tự, người xác nhận khác, quyền thiếu/hết hạn, mã không có mặt, mã có dẫn chiếu, mã có hậu tố, số tương đương, thiếu revision, văn bản bị thay và thiếu policy. |
| An toàn | Dữ liệu DEV tổng hợp. Python 3.12.14 standard library với guard cục bộ. Đối chiếu SHA-256 archive gốc VT-93 và RV-63. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md chỉ đến gói bàn giao và bước reviewer chấm tiếp. |
| Bằng chứng | Input, stdout, stderr, receipt tiến trình, kiểm RED/GREEN, sai khác từng trường, manifest, commit, tree và Git bundle. |
| Dừng và bàn giao | Giữ mọi kết quả bất lợi. Reviewer chấm riêng ba trường ở 4 ca MR-62 và 28 ca QH-76 trên candidate đã khóa. |
