# AMC-SALES-CONDITIONAL-READING-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-CONDITIONAL-READING-01 |
| Bối cảnh | Reviewer chấm 38/38 quyết định đúng; hai câu RT-84 và 16 câu FW-62 cần chỉnh việc giao hoặc điều kiện báo lại. |
| Mục tiêu | Giúp Sales hẹn đúng phần còn thiếu; Catalog chốt đúng dòng được phép dùng và quyền cho ngày khách hỏi. |
| Tham chiếu | SALES-ADVICE/1, READING-REINSTATEMENT.md, phiếu điểm khóa SHA-256 `91b727bb52b4bce6b7aecbeafa1c4a6d67634176208fb01912ed86c88a9bad54`. |
| Baseline | datnv41001/ac, research/amc-sales-reading-reinstatement, `84cea1fb6c024c19db0fe2de56dbbecae8e90351`. |
| Phạm vi | Logic tất định cho dòng đo đã ký, lệnh dừng, điều kiện kỹ thuật và quyền theo ngày. |
| Ngoài phạm vi | Baseline phát hành, production, các lượt kín lịch sử. |
| Chức năng | Nếu cả hai dòng đủ và vẫn lệch, đối soát một lần. Tách việc xác minh quyền sử dụng khỏi việc chọn dòng đo. Kiểm từng điều kiện hiệu chuẩn và niêm phong của dòng được dùng. |
| Ràng buộc kỹ thuật | Python 3.12.14 standard library, CLI JSON, kiểm ngày, lô, cấu hình, vạch, revision và vị trí theo hợp đồng hiện hữu. |
| Tiêu chí | Bảo toàn sáu lời Sales đã đạt, giữ kín dung tích còn chờ, chốt một nguồn có truy vết, giữ đáp án thuộc tính có căn cứ ở câu ghép. |
| Phép thử | RED/GREEN, DEV sản phẩm khác, hoán vị chứng từ, số tương đương và khác đơn vị, quyền sau lệnh dừng, rà soát bắt buộc, ghi chú chưa rõ. Đối chiếu toàn bộ first return DEV với cha. |
| An toàn | Dữ liệu tổng hợp, guard DEV, 0 inference, không cấp quyền xuất bản. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md. |
| Bằng chứng | Commit/tree, manifest, stderr/exit, SHA-256 input/first return, sai khác từng trường, biên nhận và checksum archive lịch sử. |
| Dừng và bàn giao | Dừng khi mất bằng chứng hoặc báo sai quyền. Giữ bản cha để rollback. Reviewer chấm lời Sales, phiếu và điều kiện báo lại qua gói đã khóa. |
