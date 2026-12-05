# AMC-SALES-DISPUTE-SCOPE-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-DISPUTE-SCOPE-01 |
| Bối cảnh | AG-91 đạt 28/32 câu DEV ở commit cha. Hai dạng câu hỏi có ghi chú RK? hoặc đình chỉ MA còn giao thừa việc. |
| Mục tiêu | Sales giữ số đúng căn cứ và hẹn đúng việc. Catalog tìm được chứng từ cần xác minh khi đọc riêng phiếu. |
| Tham chiếu | SALES-ADVICE/1, SIGNED-DISPUTE.md, phiếu reviewer 70e7866d05289ae62523dcb50c23500ed0b30f1a18129633ea4e058d0c3cf0eb. |
| Baseline | datnv41001/ac, research/amc-sales-signed-dispute tại 52e495a3a32631d456e91f10f034cdc46b55aedb. |
| Phạm vi | Ghi chú về quyền và đình chỉ một dòng đo trong hồ sơ có nhiều dòng dung tích riêng đã ký. |
| Ngoài phạm vi | Baseline phát hành, qualification kín, production. |
| Hành vi | Làm rõ phạm vi rồi đối soát các dòng dung tích. Khi một dòng bị dừng, dùng dòng độc lập theo quyền ngày hỏi hoặc xin văn bản dùng lại dòng đã dừng trước khi đưa nó vào đối soát. |
| Ràng buộc | CLI tất định, Python 3.12.14 standard library, kiểm schema và chính sách hiện hữu. |
| Tiêu chí | Bốn ca AG-91 đạt ở lời khách, phiếu và điều kiện báo lại. Giữ các claim độc lập ở câu ghép. |
| Phép thử | RED/GREEN, DEV sản phẩm mới, hoán vị nguồn, quyền thiếu và quyền đủ, điều kiện còn mơ hồ, hồi quy theo từng đầu ra cha. |
| An toàn | Dữ liệu tổng hợp, bảo toàn qualifier, scope, quyền và trạng thái chứng từ. |
| Tài liệu | HANDOFF.md, docs/AMC-ROADMAP.md. |
| Bằng chứng | Commit/tree, input và first return CLI, test receipt, manifest, các trường thay đổi. Chưa đo thời gian và chi phí người sử dụng. |
| Dừng, rollback, bàn giao | Dừng nếu lộ số đang chờ hoặc bỏ qua lệnh dừng. Rollback về commit cha. Gửi reviewer chấm dữ liệu đã khóa. VT-93 và RV-63 giữ hồ sơ gốc. |
