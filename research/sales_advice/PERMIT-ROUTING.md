# AMC-SALES-PERMIT-ROUTING-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-PERMIT-ROUTING-01 |
| Bối cảnh | CK-82 đúng quyết định 40/40. Reviewer yêu cầu chỉnh 14 câu của bảy hồ sơ. |
| Mục tiêu | Sales biết khi nào có thể báo lại. Catalog xử lý đúng một cặp nguồn đo và văn bản quyền. |
| Căn cứ | SALES-ADVICE/1, PERMIT-CHOICE.md và phiếu điểm 7ccf51b811089f5c3fe3356c97d61ff98f8d3086fec2c2b31d33dfe0eface0da. |
| Baseline | datnv41001/ac, research/amc-sales-permit-choice, fd37d88b88fdfa8beed8c1046f2472f7f67d30a9. |
| Phạm vi | Quyền đang thiếu thông tin truy vết, nhiều quyền, đích rà chưa rõ, quyền chưa có, hai dòng dung tích riêng cùng phạm vi mâu thuẫn. |
| Ngoài phạm vi | Workflow phát hành, thay đổi quyền, chạy holdout và dữ liệu doanh nghiệp. |
| Hành vi | Khi ghi chú chưa rõ, hỏi phạm vi trước. Đánh giá riêng điều kiện của quyền được chọn. Phân xử một lần các dòng dung tích riêng. |
| Kỹ thuật | Dùng bộ đọc nguồn, điều kiện hiệu lực, đối chiếu đơn vị và CLI hiện có. |
| Nghiệm thu | Bảy hồ sơ đạt kiểm tra ở cả câu đơn và ghép, giữ lời khách đã đạt và quyết định cũ. |
| Kiểm thử | RED/GREEN, CLI trên DEV kế thừa và sản phẩm mới, thử cả quyền không hợp lệ, đổi thứ tự nguồn và nhiều chỉ dẫn. |
| An toàn | Dữ liệu tổng hợp, Python 3.12.14 offline. Giữ số khi thiếu quyền hoặc chưa phân xử được nguồn. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md. |
| Bằng chứng | Lưu stdin, first return, tiến trình, khóa Git, đối chiếu theo trường và SHA-256. Thời gian tiết kiệm của con người chưa đo. |
| Dừng, rollback và bàn giao | Chặn bàn giao nếu phát hiện báo số vượt quyền. Quay về SHA cha. Reviewer chấm mức dùng ngay và giữ lịch sử VT-93, RV-63. |
