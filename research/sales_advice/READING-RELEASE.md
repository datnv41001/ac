# AMC-SALES-READING-RELEASE-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-READING-RELEASE-01 |
| Bối cảnh | Reviewer chấm LS-67 đúng quyết định 48/48, dùng ngay 42/48. |
| Mục tiêu | Sales hẹn một lần, Catalog giải quyết đúng điều kiện để báo dung tích ở ngày khách hỏi. |
| Căn cứ | SALES-ADVICE/1, PERMIT-ROUTING.md, phiếu điểm b67808c9a67cf0f0d4cd2946a7d817811dd285300d7e02c4835630ed652cd675. |
| Baseline | datnv41001/ac, research/amc-sales-permit-routing, 3ecbbc24052eb740c2ff45d5c0b9582a3bce5f4c. |
| Phạm vi | Ba hồ sơ LS-67 ở hai dạng hỏi. |
| Ngoài phạm vi | Runtime phát hành, dữ liệu thật, holdout và quyền mới. |
| Hành vi | Nêu hai đường quyền trong một lời hẹn. Giữ lệnh dừng dòng đo khi làm rõ đích rà quyền. Khi chỉ thiếu quyền sau lệnh dừng mới nhất, dẫn dòng đo đủ và xử lý đúng phần quyền. |
| Kỹ thuật | Python 3.12.14, dữ kiện có nguồn, quy tắc admission và CLI hiện hữu. |
| Nghiệm thu | Giữ nguyên phiếu và điều kiện đã đạt ở hai câu chỉ sửa lời Sales. Kiểm từng ngày, văn bản, giá trị và nguồn, giữ số nếu chưa đủ. |
| Kiểm thử | RED/GREEN, suite Sales, first return CLI trên dữ liệu cũ và sản phẩm DEV mới. |
| An toàn | Dữ liệu tổng hợp, không thêm quyền, dịch vụ hoặc dependency. |
| Tài liệu | HANDOFF.md, docs/AMC-ROADMAP.md. |
| Bằng chứng | Commit/tree, SHA-256, phiếu đối chiếu theo trường và first return. Thời gian, chi phí thực tế của Sales chưa đo. |
| Dừng và bàn giao | Dừng nếu có lời báo vượt quyền. Rollback về commit cha. Bàn giao reviewer, giữ các lần chạy VT-93 và RV-63. |
