# Trải nghiệm theo vai trò · MS208

Phạm vi AD-26 lấy từ [chín màn nội bộ ban đầu](https://github.com/datnv41001/ac/blob/3be111b327ca530057db0d7bcea188476de30262/app/static/index.html#L49-L57). Cột người dùng mô tả nhu cầu, không cấp quyền truy cập. Màn **Cho chủ doanh nghiệp** là phần bổ sung. Hiện có 18 mục điều hướng cho chủ agency trong tình huống kiểm thử.

| Màn | Người phổ thông | Chuyên gia | Chủ doanh nghiệp | Khoảng trống và phép kiểm tiếp |
|---|---|---|---|---|
| [Tổng quan](../app/static/command-center.js) `overview` | Xem việc cần làm của chiến dịch | Mở đúng kế hoạch và bản giao | Đọc chi phí và doanh thu ở màn quản trị | AD-28 · Từ mục tiêu viết tự nhiên, chỉ bước tiếp theo khi chưa có chiến dịch. MS208 đã bỏ thông báo thiếu nguồn doanh thu chung chung. |
| [Hồ sơ doanh nghiệp](../tests/browser_knowledge.py) `knowledge` | Điền thông tin còn thiếu | Kiểm nguồn và phiên bản | Xác định dữ liệu cần duyệt | AD-28 · Từ hồ sơ thiếu KPI, chỉ trường cần bổ sung rồi trở về kế hoạch. |
| [Chiến dịch](../app/static/campaign-engine.js) `campaigns` | Nêu mục tiêu và thời hạn | Điều chỉnh kế hoạch và mức chi | Đối chiếu mục tiêu với ngân sách duyệt | AD-28 · Khi thiếu hồ sơ đầu vào, dẫn đến dữ liệu cần sửa thay cho mã kỹ thuật. |
| [Đội ngũ AI](../app/static/workforce.js) `workforce` | Xem tác vụ đang ở bước nào | Xem nguyên nhân chờ và chính sách | Quyết định có cho phép soạn theo mẫu | AD-28 · Giải thích ngân sách và ẩn lựa chọn kỹ thuật khi chưa cần. MS208 mở báo cáo trực tiếp theo ID. |
| [Phê duyệt](../app/static/reviews.js) `reviews` | Nhận diện đúng bản cần xem | Đối chiếu phiên bản QA | Xác định người cần quyết định | [MS209](DEVELOPMENT.md#đúng-bản-giao-ms209) · Hai khách trùng tên tài liệu và phiên bản. Kiểm người duyệt, mã, lần lưu, dấu nội dung và liên kết khi tải lại. |
| [Bản giao](../app/static/handoff-desk.js) `deliverables` | Xem phản hồi của khách | Truy nguyên lý do trả sửa | Tìm bản chờ phản hồi theo khách | [MS210](DEVELOPMENT.md#tìm-phản-hồi-ms210) · Tìm phản hồi cũ theo khách và tiêu đề qua nhiều trang. [MS211](DEVELOPMENT.md#hạn-phản-hồi-ms211) · Lọc theo trạng thái phản hồi của bản gửi hiện tại. [MS212](DEVELOPMENT.md#ưu-tiên-hạn-phản-hồi-ms212) · Ưu tiên hạn gần nhất ở nhóm Chờ khách. |
| [Điều hành agency](../tests/browser_workspace_focus.py) `operations` | Hiểu đơn vị phí và múi giờ | Đi từ tổng hợp tới lượt lỗi | Phân biệt tiền đã dùng và tiền giữ chỗ | AD-21 · Đối chiếu số còn dùng sau khi giữ chỗ, không cộng tiền dự kiến vào chi phí đã trả. |
| [Thiết lập nghiệp vụ](../app/static/app.js) `settings` | Biết việc tiếp theo sau khi tạo hồ sơ | Kiểm thiết lập đúng khách | Nhận ra thương hiệu thiếu dữ liệu | AD-28 · Kiểm hướng dẫn bước kế với hai thương hiệu trùng tên khác khách. |
| [Tài khoản](../app/static/recipients.js) `account` | Hiểu phạm vi khi nhận lời mời | Kiểm quyền trên từng khách | Rà người có quyền quyết định | AD-61 · Đối chiếu phạm vi lời mời với quyền hiệu lực sau đổi vai trò. |

## Phạm vi kiểm chứng

- [Bằng chứng cũ](evaluation/workspace-focus.md) ghi lại chín màn. [Kiểm thử điều hướng](../tests/browser_amc_screens.py) ở MS208 dùng tài khoản chủ agency giả lập trên SQLite và Chromium, 1440 px sáng và 390 px tối. 36 lượt xem bao phủ 18 tuyến. Đây là kiểm tra điều hướng, không phải nghiên cứu người dùng.
- [Màn chủ doanh nghiệp](../tests/browser_owner_overview.py) kiểm chi phí, việc đang làm và đã xong, khách, doanh thu, rủi ro và việc cần quyết. Thiếu số liệu hiển thị **Chưa có số liệu**. Số 0 vẫn là giá trị đã đo. Doanh thu ghi nhận chưa đủ để tính hiệu quả đầu tư.
- [Tác vụ chờ mô hình](../tests/browser_model_routing.py) kiểm chính sách, phiên bản và mở báo cáo đúng tác vụ. [Điều hướng và giới hạn quyền](../app/static/screens.js) phụ thuộc vai trò, loại không gian làm việc và quyền thực tế. Các trang không thay thế kiểm quyền API.
- Các mã ở cột cuối là việc cần kiểm tiếp trong sổ. Chưa có số đo thời gian hoàn thành nhiệm vụ của người dùng thật ở cả ba nhóm.
