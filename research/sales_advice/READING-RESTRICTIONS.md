# AMC-SALES-READING-RESTRICTIONS-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-READING-RESTRICTIONS-01 |
| Bối cảnh | Reviewer đánh giá 22/28 câu HN-45 trên bản cha dùng ngay. Sáu câu còn lại giữ số đúng nhưng hướng dẫn Sales và Catalog có thể dẫn tới chọn ME đang bị cấm hoặc yêu cầu đối soát thừa. |
| Mục tiêu | Chỉ rõ dòng Catalog có thể chọn, chứng từ cần tra và thời điểm Sales có thể báo số cho khách. |
| Tham chiếu | SALES-ADVICE/1 và phiếu điểm AMC-SALES-PENDING-CLAUSE-01, SHA-256 `3dcf8c22325eb07ddf943e513a542e89066dd1517d03f50ba9dac6e226e242af`. |
| Baseline | Candidate cha `cd0b38450e193b65808d5a35cc84792f77d3f7a3`; contract và giao diện CLI hiện hành. |
| Phạm vi | Ghi chú có phạm vi áp dụng trên dòng đã ký, lệnh cấm sử dụng kết luận, đình chỉ từng dòng, vị trí điều khoản và quyền ứng với ngày hỏi. |
| Ngoài phạm vi | Các workflow phát hành, phép thử kín và việc xác minh của doanh nghiệp. |
| Yêu cầu | AT cấm ME thì loại ME. AT M2 thiếu vị trí thì tìm vị trí điều khoản, kiểm phụ lục và điều khoản chờ có ràng buộc ME hay không. RV và ME cùng dừng thì chỉ mở dòng chọn. BY đủ cho 16/6 sau KG. |
| Kỹ thuật | Tái sử dụng xác minh dòng ký, đối chiếu phạm vi, quyền theo ngày và quy đổi bằng Decimal. Xử lý mệnh lệnh ở phần sau quan sát đã ký. |
| Nghiệm thu | Khi chỉ một dòng đủ, quyền đủ thì báo theo dòng đó. Chỉ khi cả hai được dùng và còn lệch mới đối soát 724 mL với 0,737 L một lần, chốt giá trị, đơn vị, revision và vị trí. |
| Kiểm thử | Hai dạng hỏi của ba hồ sơ HN-45; DEV YH-63 có biến đổi lệnh, thứ tự phiếu, quyền, vị trí, giá trị và các thuộc tính độc lập. Đối chiếu toàn bộ stdin, quyết định và claim đã khóa ở bản cha. |
| An toàn | DEV tổng hợp, từng tiến trình Python cục bộ có guard; giữ riêng chứng cứ VT-93 và RV-63. |
| Tài liệu | HANDOFF.md, docs/AMC-ROADMAP.md và hướng dẫn reviewer trong gói. |
| Bằng chứng | Log RED/GREEN, first return CLI, biên nhận, kiểm tra từng trường, manifest, SHA và bundle. |
| Dừng và bàn giao | Sai quyền, lộ số hoặc mất first return phải được ghi nhận. Reviewer chấm lời khách, phiếu Catalog và điều kiện báo lại khi đọc riêng. |
