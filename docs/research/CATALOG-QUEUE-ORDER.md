# Thứ tự phiếu Catalog sau khi thu hồi quyền

| Trường | Nội dung |
|---|---|
| 1. Task | AMC-CATALOG-QUEUE-ORDER-01 |
| 2. Bối cảnh | Reviewer của bản cha phát hiện Landing có thể để lại thứ tự tạo phiếu dù QA của dòng này đã mất quyền. |
| 3. Mục tiêu | Catalog nhận đúng danh sách phiếu theo thứ tự bàn giao của các kênh còn quyền. |
| 4. Căn cứ | Yêu cầu PO và [hồ sơ hàng đợi](CATALOG-QUEUE-AUTHORITY.md). |
| 5. Baseline | datnv41001/ac, research/amc-catalog-queue-authority, `57ba6925b00587486f2c7d15e1052de4b2dd8e7f`. |
| 6. Phạm vi | Hàng đợi Catalog tổng hợp DEV sau lần kiểm QA cuối. |
| 7. Ngoài phạm vi | Hệ thống phát hành, tích hợp kênh thực, holdout và thay đổi nguồn hoặc quyền. |
| 8. Hành vi | Duyệt theo thứ tự dòng và hành động gốc. Lần đầu một tham chiếu còn quyền cần một việc sẽ quyết định vị trí phiếu. |
| 9. Ràng buộc | Giữ cách gộp theo edition và action, lời trả từng kênh, kiểm Sales toàn phạm vi và các kiểm tra nguồn. |
| 10. Nghiệm thu | Landing → Sales → FAQ, thu hồi QA Landing ở cuối lượt: chỉ còn DENIED dưới Landing. Danh sách phiếu bằng nguyên danh sách khi chỉ chạy Sales → FAQ. |
| 11. Kiểm thử | So toàn bộ kết quả với đối chứng cho từng hoán vị, ca nhiều phiếu chung đan xen, thu hồi Sales và ca đủ quyền. |
| 12. Bảo mật | Fixture tổng hợp, Python stdlib cục bộ, tiến trình test bỏ credential và chặn socket/process con bằng guard DEV. |
| 13. Tài liệu | Phiếu này, HANDOFF.md và log DEV. |
| 14. Bằng chứng | SHA cha/con, tree, stdout và receipt RED/GREEN, đầu ra đối chứng, manifest SHA-256. |
| 15. Dừng và giao | Giữ bản cha để rollback. Dừng nếu phải đổi contract quyền. Reviewer xác minh danh sách theo thứ tự thực, cả nội dung, tham chiếu và điều kiện báo lại. |

## Kết quả DEV

Trên cùng đầu vào Landing → Sales → FAQ, bản cha thu hồi đúng quyền nhưng xếp FAQ → Sales. Bản sửa trả Sales → FAQ. Phiếu chỉ lấy vị trí trong hàng đợi ở lần đầu việc đó xuất hiện trong một dòng vẫn được phép bàn giao. Landing chỉ có `{"status":"DENIED"}`. Bỏ đúng mục trạng thái này rồi so với lượt chỉ chạy Sales → FAQ cho kết quả bằng nhau, kể cả thứ tự phiếu và danh sách kênh trên từng phiếu.

Hai test mới đỏ trên bản cha, gồm hoán vị Landing → Sales → FAQ và ca hai người nhận bị từ chối đã tạo hai phiếu chung trước. Bản sửa đạt 19 test hàng đợi (bao gồm cả sáu hoán vị) và 28 test Editor, xác minh thùng, bàn giao và work order. Quyền Sales toàn phạm vi bị thu hồi trước, giữa hoặc cuối lượt đều chặn kết quả. Stdout demo SET-47 đủ quyền và demo thu hồi QA ở giữa lượt khớp nguyên byte với hai bản lưu của `57ba6925`. Chưa đo thời gian xử lý thực tế của Catalog. Môi trường DEV chỉ dùng stdlib Python 3.12.14, chưa có pytest để chạy toàn repo.

**Kiểm lại.** Từ checkout, chạy `python -I -S -B -X utf8 research/sales_advice/test_catalog_queue.py` bằng launcher DEV. Thêm `--order-demo` để xuất cả lượt hỗn hợp và lượt chỉ có Sales → FAQ. Gói reviewer lưu stdout hai lần chạy trên bản cha và candidate, receipt từng lệnh và manifest. Reviewer có thể đổi thứ tự dòng, dùng phiếu chung nhiều tham chiếu và kiểm xem việc đầu tiên của dòng còn quyền nào phải đứng trước.
