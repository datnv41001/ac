# AMC-WORKSPACE-FOCUS-01

| Trường | Nội dung |
|---|---|
| 1. ID | AMC-WORKSPACE-FOCUS-01 |
| 2. Bối cảnh | Tổng quan đặt tổng workspace trước mục tiêu của chiến dịch; checkpoint AI chiếm chỗ theo dõi công việc. |
| 3. Mục tiêu | Chủ chiến dịch thấy tiến độ, việc đang vướng và bản giao cần xem. |
| 4. Căn cứ | Yêu cầu PO, AMC-DESIGN-SYSTEM.md và receipt Landing Mộc. |
| 5. Baseline | research/amc-landing-moc-sales-handoff, bc3d0206ec1d00ec90aa0723409f532ad02218dd |
| 6. Phạm vi | Khung giao diện ứng dụng, màn hình tổng quan, cách đọc dữ liệu chiến dịch. |
| 7. Ngoài phạm vi | Landing xuất cho khách, API, thẩm quyền và dữ liệu production. |
| 8. Đầu vào | Nhiệm vụ và bản giao mà phiên hiện tại được đọc. |
| 9. Đầu ra | Giao diện responsive trên nhánh research/amc-workspace-focus. |
| 10. Nghiệm thu | Đọc đúng chiến dịch, mở được việc cần xử lý; số thiếu có trạng thái riêng. |
| 11. Phép thử | SQLite DEV, Chromium, màn hình rộng/hẹp, sáng/tối, đổi phạm vi và xem chi tiết. |
| 12. An toàn | Giữ các cổng API và router hiện hữu; chọn dự án chỉ đọc dữ liệu được phép. |
| 13. Tài liệu | Quy tắc hiển thị trong AMC-DESIGN-SYSTEM.md. |
| 14. Bằng chứng | Ảnh trình duyệt, kết quả kiểm và các giới hạn được ghi nhận. |
| 15. Bàn giao | PO xem DEV; có thể hoàn nguyên thay đổi giao diện riêng. Dừng nếu giao diện để lộ dữ liệu sai phạm vi. |

## Kết quả DEV

Trong SQLite tổng hợp, chiến dịch có 7 nhiệm vụ: 2 hoàn tất, 1 đang làm, 1 vướng và 3 còn lại. Vòng tiến độ hiển thị 29%. Bấm việc vướng mở đúng nhiệm vụ; chọn bản giao chuyển focus tới đúng hàng. Chuyển sang chiến dịch trống hoặc lỗi tải xóa số liệu cũ. Test đi qua 9 mục điều hướng của tài khoản owner, đổi chủ đề, mở/đóng menu bằng bàn phím và mở lại chiến dịch theo tên.

Chạy bằng Python DEV với Chromium cục bộ: `python -m pytest -q tests/browser_workspace_focus.py tests/browser_moc_rfq_to_sales.py tests/test_moc_rfq_studio.py tests/test_moc_rfq_layouts.py` với thư mục tạm SQLite và mailbox tổng hợp. 10 test đạt. Test giao diện cũng kiểm chữ trên hai thẻ quyết định/phân bổ trong cả hai chủ đề. Ba lần gửi ở ba bố cục Landing đến inbox Sales. Phễu RFQ trên trang điều hành dùng số hồ sơ gửi hợp lệ làm mẫu số.

Ảnh dùng dữ liệu thử ở 1440, 820 và 390 px; kiểm thêm chiều rộng 320 px. Một lần đo trên máy DEV ghi nhận tải tài liệu đầu tiên khoảng 201 ms; stylesheet mới 9.898 byte trước nén. Đây là số đo tải tài liệu trong lab, chưa đo thời gian người dùng ra quyết định. [Desktop](workspace-focus/overview-1440-dark.png) · [Tablet](workspace-focus/overview-820-dark.png) · [Điện thoại](workspace-focus/overview-390-light.png).

Ba test bổ sung trong `tests/browser_role_desk.py` và `tests/browser_customer_assets.py` đạt với SQLite/Chromium, gồm inbox nhân sự và bản giao cho tài khoản khách. Tổng cộng 13 test tập trung đạt. Bộ `python -m pytest -q` trước và sau có cùng 535 đạt, 333 bỏ qua và cùng danh sách 29 test lỗi (fingerprint, Guide và Strategy).

**Điểm cần reviewer thử.** Mở một chiến dịch khác, tìm bản giao phải duyệt và giải thích biểu đồ đang dùng mẫu số nào. Cần kiểm thao tác trên thiết bị cảm ứng thật và ghi nhận thời gian tìm việc của người dùng trước quyết định phát hành.
