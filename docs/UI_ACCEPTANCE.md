# AMC · Nghiệm thu giao diện MS178

Đọc [quy chuẩn](UI_UX_BRAND_SPEC.md) trước khi sửa. Đây là web app xác thực. Dữ liệu minh họa do bộ thử tạo. Thiết kế chưa được chủ dự án nghiệm thu thẩm mỹ, chưa đo với người dùng thật.

## Ma trận tiếp quản

| Điểm vào và người dùng | Tác vụ và nguồn | Điều kiện đạt | Bằng chứng ứng viên |
|---|---|---|---|
| `/` · Người dùng mới hoặc quay lại | Đăng nhập, chuyển sang tạo tài khoản, xác minh qua API auth | Mỗi lần một biểu mẫu, giữ email sau đăng ký, chỉ gửi POST khi sẵn sàng, vào bằng bàn phím | browser_auth_startup, browser_delivery và browser_amc_entry, 8 ảnh entry |
| `#/overview` · Nhân viên nội bộ | Chọn chiến dịch và xem tổng số workspace | Không nhầm tổng số với tiến độ chiến dịch, có đường mở kế hoạch, hiển thị đúng mục tiêu | browser_amc_workspace, 8 ảnh overview |
| `#/owner` · Chủ và quản trị viên | Đổi tháng, lọc khách, mở nguồn và việc cần quyết định từ owner-overview | Doanh thu lên trước. Việc của mình và rủi ro hiện ngay. Tách việc của người khác. Không đổi thiếu số thành 0, không hiện dữ liệu khi mất quyền | browser_owner_overview, 8 ảnh dashboard và 8 ảnh mở nguồn, kiểm cả lỗi, tải chậm và thử lại |
| `#/campaigns` · Tài chính | Xem số ròng, tỷ lệ thắng và chênh lệch tháng từ revops | Chọn được tháng bằng bàn phím. Các giao dịch, mốc so sánh, nguồn và phản hồi nhiều dòng chỉ mở khi cần | browser_amc_workspace, 8 ảnh finance |
| `#/campaigns` · Hai tài khoản có quyền độc lập | Lập, từ chối, lập lại, duyệt và kiểm lại kỳ từ revops/forecast | Xét đúng kỳ, số, căn cứ và phiên bản. Thử mất phản hồi, thay đổi trước lúc duyệt, sang tháng, không tự duyệt. Marketing và Sales không nhận số tài chính qua báo cáo nhóm | browser_forecast, 24 ảnh proposal, review, approved và [quy trình](V2-M06-FORECAST.md) |

Từ thư mục mã, chạy `python -m pytest -q tests/browser_auth_startup.py tests/browser_amc_entry.py tests/browser_amc_workspace.py tests/browser_owner_overview.py tests/browser_forecast.py` trong lab SQLite với Chromium và hộp thư thử biệt lập. Đặt `AMC_DESK_SCREENSHOTS` và `OWNER_SHOTS` vào thư mục bằng chứng riêng bên ngoài Git. Không dùng phiên thật. Bộ kiểm tra đăng ký dùng hàm trong browser_delivery. Mở từng ảnh, đối chiếu số liệu, thứ tự, vùng nhìn, trạng thái thiếu số, focus, góc tối và liên kết đến nguồn. Giữ ảnh và metrics.json theo lượt, không đưa thông tin đăng nhập vào ảnh.

## Đã quan sát

- Đường cơ sở MS177 có phần điều hướng trống khi chưa đăng nhập. Lần đầu sửa vẫn có hai biểu mẫu ngang nhau và lệch mép. Sau phản hồi, bỏ banner lam, tách hai hành động, giữ đúng một biểu mẫu. Hai chế độ có nút chuyển bằng bàn phím. Dấu ba lớp chỉ minh họa nhận diện.
- Tổng quan từng có mảng tối và vòng tiến độ trống lớn. Đã dùng thanh tiến độ, giữ nhãn thiếu dữ liệu. Trên màn hình chủ, danh sách thử có 3 việc chờ người dùng trong 8 việc, 5 việc còn lại mở riêng. Phép tính và nguồn được giữ sau nút mở. Chi tiết dài vẫn cần cuộn.
- Ứng viên chạy Chromium 159, 320, 390, 820 và 1440 CSS px, sáng và tối. Mẫu tài khoản và dự báo có tỷ lệ tương phản chữ thấp nhất đo được 5,37:1. Kiểm giao diện giảm chuyển động, chiều ngang, bàn phím và chiều cao điều khiển 44 px trên các mẫu được chỉ định trong test. Dự báo có thử phóng đại và cỡ chữ gấp đôi. Có kiểm tương phản riêng cho người quản lý. Chưa xác nhận toàn bộ WCAG.
- Một lượt lab trên máy phát triển mất 937 ms từ đăng nhập đến Tổng quan, 78 ms để mở báo cáo, 125 ms khi duyệt dự báo. Các mốc là thời gian thao tác trong browser_amc_workspace và browser_forecast của ứng viên, có thể thay đổi theo tải máy. Chưa có dữ liệu thực địa để kết luận p75 LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1 trên điện thoại và máy tính.
- Kết quả gốc ở thư mục bằng chứng ngoài Git `AD-13/MS178` với nhãn before, layout, verified và lần tích hợp web. Xem kết luận tích hợp trong [nhật ký](AMC-AUTO-DEV-ARCHIVE.md). Đối chiếu hướng dẫn W3C về [sắp xếp lại](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html), [trạng thái](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html), [kích thước đích](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) và [phòng sai sót khi xác nhận](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html).

## Tự đánh giá có giới hạn

| Nhóm | Trọng số | Điểm / 5 | Căn cứ |
|---|---:|---:|---|
| Nhu cầu | 10 | 4 | Việc cần quyết định hiện trước, chưa đo thời gian đọc của sếp |
| Kiến trúc thông tin | 8 | 4 | Có điểm đến từ quyết định, menu còn dài |
| Bố cục | 10 | 4 | Tách đăng nhập, gom báo cáo, chi tiết nguồn dài trên điện thoại |
| Nhận diện | 10 | 4 | Dấu AMC và minh họa riêng, chưa thử nhận biết |
| Màu, chữ và hình | 8 | 4 | Có số đo tương phản trên mẫu, đánh giá phong cách còn chủ quan |
| Tương tác | 12 | 5 | Thử gửi lại, đổi phiên bản, thiếu quyền, đổi kỳ và quay về nguồn |
| Thích ứng | 8 | 4 | Bốn khổ Chromium, chưa thử thiết bị thật |
| Tiếp cận | 8 | 4 | Đã thử bàn phím, zoom và giảm chuyển động, chưa thử trình đọc màn hình |
| Hiệu năng | 8 | 3 | Có mốc lab, chưa đo thực địa và mạng di động chậm |
| SEO công khai | 10 | N/A | Màn hình nội bộ cần xác thực, không có trang kinh doanh công khai trong thay đổi này |
| Tin cậy | 4 | 5 | Hiện số thiếu, kỳ, nguồn, hạn và giới hạn mô phỏng |
| Hệ thống thiết kế | 4 | 4 | Token chung, một số màn hình cũ chưa rà soát trực quan |

Tổng 73,6/90, chuẩn hóa **81,8/100**. Mục tiêu nội bộ 95. Đây là tự đánh giá cho phạm vi nêu trên. Cần thử với chủ doanh nghiệp, đọc màn hình, thiết bị thật và đo hiện trường trước khi nâng mức. Bất kỳ lỗi chặn tác vụ, lộ dữ liệu hay sai quyền đều chặn phát hành.
