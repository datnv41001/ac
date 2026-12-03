# AMC-SALES-CATALOG-BASIS-01

1. **Task ID** · AMC-SALES-CATALOG-BASIS-01.
2. **Bối cảnh** · Reviewer chấp nhận 60/60 lời Sales GM-82. Trong 44 phiếu Catalog có 32 phiếu cần chỉnh.
3. **Mục tiêu** · Catalog đọc được vì sao một nguồn cụ thể chưa đủ để Sales báo số.
4. **Căn cứ** · Phiếu review GM-82 và stdout DEV đã khóa trên parent.
5. **Baseline** · 752c7068d0e0f7f27b0413d96472d4cb7c30d6d0.
6. **Phạm vi** · Nội dung action nội bộ khi thiếu quyền dùng lại hoặc thiếu phiếu đo áp dụng được.
7. **Ngoài phạm vi** · Lời Sales, quyết định, quyền, lộ trình phát hành và các bộ kín.
8. **Chức năng** · Gắn lý do với nguồn quyền hoặc phiếu đo, revision và vị trí. Phân biệt sai vạch, đợt, thời gian, cấu hình và phiếu bị thay thế.
9. **Ràng buộc kỹ thuật** · CLI hiện có và thư viện chuẩn Python 3.12.14.
10. **Nghiệm thu DEV** · 20 phiếu quyền, 12 phiếu đo, 28 stdout còn lại nguyên byte và 60 lời Sales nguyên byte trên GM-82.
11. **Test** · Dùng sản phẩm DEV mới, hồ sơ thiếu thật, nhiều nguồn bị loại, nguồn khác SKU/biến thể, cùng ngày và đảo thứ tự.
12. **Bảo mật** · Fixture tổng hợp, tiến trình test giới hạn biến môi trường, chặn socket và tiến trình con trong Python.
13. **Tài liệu** · Handoff, roadmap và ví dụ trích từ stdout.
14. **Bằng chứng** · RED/GREEN, input và stdout, đối chiếu parent, Git bundle và manifest.
15. **Dừng và rollback** · Dừng bàn giao nếu lời Sales hoặc dữ kiện ngoài action đổi. Có thể trở về parent. Gửi revision khóa cho reviewer.

## Kết quả duyệt kỹ thuật của maintainer

| Hồ sơ GM-82 | Số ca | Thông tin trong hành động giao Catalog |
|---|---:|---|
| QP chưa cấp quyền áp dụng | 20 | Mỗi tình huống có bốn ca. Phiếu ghi rõ QP mở vạch kia, hết hiệu lực ngày 18/9, bắt đầu ngày 23/9, thuộc đợt Z23 hoặc có trước lệnh ST ngày 6/9. Phiếu ghi nhận phép đo sẵn có. |
| PM chưa cung cấp phép đo áp dụng được | 12 | Mỗi tình huống có bốn ca. Nguồn PM r3, ô PM, gắn với cấu hình tháo lõi, vạch thực đo hoặc trạng thái đã bị thay thế. Phiếu ghi rõ quyền dùng lại đã đủ. |
| Các ca còn lại | 28 | Toàn bộ stdout khớp byte với parent, gồm 16 ca Sales trả được dung tích và 12 phiếu Catalog đã đủ nội dung từ trước. |

Đối chiếu đủ 60 case ID với stdout đã khóa. 60 lời Sales khớp byte. Ngoài nội dung hành động giao Catalog, mọi trường JSON đều khớp, kể cả điều kiện Sales báo lại. [Ví dụ lấy từ stdout GM-82 và BV-74](CATALOG-BASIS-EXAMPLES.json).

**DEV mới.** BV-74 là cốc chia dầu tổng hợp với hai vạch, câu đơn và câu ghép, có trường hợp giấy cấp lại sai đợt đồng thời phiếu đo sai cấu hình. Trên cùng 52 đầu vào, parent đạt 16 và candidate đạt 52. Có 4 ANSWER, 24 PARTIAL và 24 HOLD. 136 stdout DEV lịch sử và ba đối chứng công khai khớp nguyên byte. Suite Sales chạy bằng unittest và thư viện chuẩn. Suite pytest toàn ứng dụng chưa chạy vì interpreter DEV thiếu pytest.

**Giới hạn.** Việc dẫn phiếu lịch sử chỉ cung cấp dấu vết để Catalog tra cứu. Số đo trên phiếu đó không được chuyển sang lời Sales. Phép thử chỉ bao phủ cấu trúc văn bản và cách ghi nguồn đã nêu. CD-39 và HS-94 giữ kết quả gốc. Khả năng giao việc nguyên văn trên candidate mới chờ reviewer đọc trực tiếp.
