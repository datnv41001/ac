# AMC-SALES-INDEPENDENT-ROW-01

| Trường | Nội dung |
|---|---|
| 1. ID | AMC-SALES-INDEPENDENT-ROW-01 |
| 2. Bối cảnh | Reviewer phát hiện hai câu giữ thừa dung tích và hai phiếu giao quá rộng. |
| 3. Mục tiêu | Giúp Sales trả phần có căn cứ ngay và giao Catalog đúng việc còn thiếu. |
| 4. Căn cứ | SALES-ADVICE/1, phiếu điểm cha SHA-256 3df3a36321c7ee048ae95588b8d8219ab37ae2a11a2b1914e3827fba4cf6d455. |
| 5. Baseline | datnv41001/ac, research/amc-sales-locator-authority, fb66a5ccbf65b7b9e393124acefa0f83999efdb6. |
| 6. Phạm vi | Dòng ký độc lập đủ truy vết và quyền tại ngày hỏi, chỉ thị cấm thiếu vị trí. |
| 7. Ngoài phạm vi | Production, quyền thực, holdout và released baseline. |
| 8. Yêu cầu | Dùng VS/TH cho 16/10. Chỉ tra vị trí điều khoản BM khi viện lệnh. Giữ DR bị hạn chế cho đến khi đủ căn cứ dùng lại. |
| 9. Kỹ thuật | Python 3.12.14 chuẩn, bộ đọc nguồn, Decimal và cổng quyền hiện có. |
| 10. Tiêu chí | Đúng quyết định, lời khách, phiếu và điều kiện báo lại đọc riêng. |
| 11. Kiểm | RED/GREEN, DEV mới và hồi quy CLI. |
| 12. An toàn | Dữ liệu tổng hợp; đối chiếu checksum lịch sử. |
| 13. Tài liệu | HANDOFF và lộ trình. |
| 14. Bằng chứng | Commit, tree, nguồn, input, first return, biên nhận, manifest. |
| 15. Dừng và giao | Dừng khi sai nguồn hoặc quyền; bản cha là điểm quay lại. Independent Reviewer chấm tính dùng ngay, thời gian thực chưa đo. |
