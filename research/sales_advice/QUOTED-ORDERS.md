# AMC-SALES-QUOTED-ORDERS-01

1. **Task ID** · AMC-SALES-QUOTED-ORDERS-01.
2. **Bối cảnh** · HS-94 có 0/12 cặp phân biệt được chỉ thị trong tên phiên bản với lệnh đứng ngoài. Cả 12 câu ghép thiếu màu và khối lượng.
3. **Mục tiêu nghiệp vụ** · Sales trả ngay từng trường có căn cứ. Catalog chỉ xử lý số đo còn chờ xác nhận.
4. **Căn cứ** · Rubric AMC-SALES-NOTICE-SCOPE-01-HOLDOUT-01, hợp đồng CLI Sales và chỉ đạo của PO sau lượt HS-94.
5. **Baseline** · datnv41001/ac, research/amc-sales-notice-scope, `c27f8db5c37c35ee5d0bac5cf2a046125b9a0eba`.
6. **Phạm vi** · Ranh giới tên phiên bản và lệnh, màu bộ phận, câu hỏi cân vật rời và phiếu bàn giao.
7. **Ngoài phạm vi** · Runtime, chạy lại bộ kín và phát hành.
8. **Chức năng** · Dùng chỉ thị cấp câu và nguồn đúng vạch, đúng cấu hình. Giữ nguyên qualifier trên các claim. Chuyển đúng việc chưa thể giải quyết.
9. **Ràng buộc** · Python 3.12.14 standard library. Giữ hợp đồng JSON và cơ chế xác minh nguồn.
10. **Nghiệm thu DEV** · Khi câu nằm trong tên phiên bản trên vạch khác, báo dung tích có nguồn. Khi lệnh độc lập có hiệu lực, giữ dung tích, dẫn đúng phiếu và điều kiện được báo lại. Với câu ghép, trả cả màu và khối lượng có nguồn.
11. **Phép thử** · So sánh hai revision cùng input tổng hợp mới qua CLI, đổi hướng vạch, dấu trích dẫn và câu hỏi. Kiểm thêm nguồn thiếu, mâu thuẫn, ngoặc hỏng và thứ tự bản ghi. Chạy suite Sales.
12. **An toàn** · Dữ liệu DEV tổng hợp, tiến trình test không có credential, chặn socket và tiến trình con trong Python.
13. **Tài liệu** · Handoff, lộ trình và hồ sơ này.
14. **Bằng chứng** · Log RED/GREEN, JSON đầu vào, stdout hai revision, SHA của source, bundle và manifest.
15. **Dừng và bàn giao** · Giữ kết quả âm và dừng nếu sai pin, sai phạm vi. Parent là điểm rollback. Gửi candidate cùng evidence cho reviewer chấm. HS-94 giữ nguyên.

## Kết quả đối chứng LM-62

32 đầu vào DEV kết hợp hai vạch, bốn kiểu dấu bao tên phiên bản, vị trí câu lệnh và hai kiểu câu hỏi. Parent đạt 0/32 và candidate đạt 32/32 theo assertion trên stdout. 16 ca được phép báo dung tích trả ANSWER. Tám ca có lệnh thật và chỉ hỏi dung tích trả HOLD. Tám ca có lệnh thật và hỏi thêm màu, khối lượng trả PARTIAL. Trong toàn bộ 16 câu ghép, Sales giữ cả phạm vi màu và trạng thái cân. Mỗi ca có lệnh thật chỉ giao một phiếu dung tích cho Catalog. 16 ca đủ nguồn chỉ giao Sales trả lời.

[Cặp DEV LM-62](QUOTED-ORDERS-PAIR.json) ghi cùng câu hỏi tổng hợp về vạch gom, màu và cân nặng. Tệp ghép các trường input, output của parent và candidate, cùng digest. ZIP lưu riêng stdout nguyên byte của từng lượt CLI.

Bộ Sales có 245 unittest đạt. Đã so byte 104 stdout DEV BL-52, BC-64, TR-46 và ba đối chứng CLI với parent. Phạm vi là tư vấn tất định về dữ liệu tổng hợp. Thời gian công Sales, chấp nhận thực tế và khả năng tổng quát hóa chưa được đo.
