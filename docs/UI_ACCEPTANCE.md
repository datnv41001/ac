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

## MS179 · Phạm vi kiểm tra mở rộng

| Hành trình | Kết quả trên ứng viên Chromium | Kiểm lại |
|---|---|---|
| Chủ Agency, 18 mục thanh bên | 36 ảnh đầu trang. 1440 px sáng, 390 px tối. Đúng URL, tiêu đề, mục hiện hành, giao diện và quyền hiển thị. Không tràn ngang. Không phát sinh lệnh ghi từ việc chuyển mục. Chiều cao liên kết từ 44 px, tương phản chữ mẫu thanh bên tối thiểu 4,73:1. | [browser_amc_screens](../tests/browser_amc_screens.py) |
| Đi nhanh đến mục | Kiểm tiêu điểm, thu gọn menu, chọn bằng cảm ứng hoặc bàn phím. Kiểm báo cáo tài chính không có trong lối tắt của người chỉ nhận vai trò Marketing. | [browser_forecast_history](../tests/browser_forecast_history.py) |
| Chủ và quản trị viên xem lịch sử | Bảng 6 tháng, kỳ bị từ chối và quá hạn, ròng âm, dự báo 0. Kiểm phản hồi 409, sai chiến dịch, mất kết nối, thử lại, chuyển kỳ khi đang đọc. 8 ảnh sáng tối ở 320, 390, 820 và 1440 px. Phóng chữ gấp đôi ở 390 px. | [API](../tests/test_forecast_history.py), [trường hợp biên](../tests/test_history_math.py) |

Chạy `python -m pytest -q tests/browser_amc_screens.py tests/browser_forecast_history.py` theo hướng dẫn lab ở trên. Dùng dữ liệu tổng hợp. Bằng chứng ngoài Git ở AD-13/MS179. Tệp screens/metrics.json liệt kê toàn bộ mục đã mở, không đo tốc độ thực địa. Xem thêm forecast-history/metrics.json để đối chiếu thời gian thử lại và số đo tương phản. Hướng dẫn [chú thích bảng của W3C](https://www.w3.org/WAI/tutorials/tables/caption-summary/).

Đã sửa tình trạng tiêu đề dài, một trạng thái vẫn chiếm cả thanh tỷ lệ, điều khiển tải lại nằm riêng và lời hướng dẫn lặp. Các bài tự động chỉ xác nhận khung nhìn của một tài khoản mẫu ở mỗi mục và các hành trình kiểm riêng. Chưa thử mọi nhánh tác vụ, mọi quyền, trình đọc màn hình hay thiết bị thật. Giữ điểm tự đánh giá MS178 làm mốc tham chiếu. Cần đo với người dùng trước khi thay đổi điểm.

## MS180 · Sai lệch và thao tác điều hành

| Phạm vi | Điều kiện kiểm tra |
|---|---|
| [Sai lệch](../tests/browser_variance.py) | Thử hai tháng có chênh lệch trái dấu bằng nhau, một tháng khớp, một tháng đang mở. Hiện tổng tuyệt đối khác 0. Không hiển thị tổng khi phản hồi mâu thuẫn. Chụp 320, 390, 820 và 1440 px sáng tối. |
| [Điều hướng](../tests/browser_amc_screens.py) và [báo cáo](../tests/browser_forecast_history.py) | Gõ `doi thu` và `doi soat`, kiểm kết quả, tiêu điểm, Esc, chuột và cảm ứng. Giữ giới hạn tài chính. |
| [Chủ doanh nghiệp](../tests/browser_owner_overview.py) | Đối chiếu nhóm thiếu cùng chiến dịch và khác chiến dịch. Mở nguồn từng chỉ số, đổi kỳ, kiểm khi mất kết nối. |

Đối chiếu [WCAG 2.2, 1.4.1](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html). Bằng chứng lab tại AD-13/MS180. Xem `web/variance/metrics.json` để biết thời gian đọc và tương phản mẫu. Còn cần người dùng thật đánh giá khả năng tìm và hiểu sai lệch.

## MS181 · Kiểm tra bút toán và màn hình chủ

- [Truy nguyên](../tests/browser_trace.py) qua chuột, cảm ứng và bàn phím ở 320, 390, 820 và 1440 px sáng tối. Không tải chi tiết khi chỉ mở lịch sử. Kiểm tổng lũy kế cuối cùng, hai trang, phản hồi 409, chứng từ trùng, dữ liệu đến muộn, mất mạng và thử lại. Esc trả về số đã chọn.
- [Chủ doanh nghiệp](../tests/browser_owner_overview.py) kiểm cả dòng dẫn đến nguồn, nhãn cho người dùng bàn phím, ẩn bớt dòng thiếu và giữ hạn mức kể cả khi chưa có chi tiêu. Quyết định chỉ thực hiện ở màn hình đích.
- Bằng chứng thử nghiệm ngoài Git tại AD-13/MS181. Đối chiếu `web/trace/metrics.json` và `screens/owner`. Chưa xác nhận trên thiết bị thật, sổ lớn hoặc bằng thử nghiệm với kế toán.

## MS182 · Từ chứng từ đến lũy kế

- Chọn số trên thẻ chủ doanh nghiệp bằng chuột, Enter và Space. Nghe được cả cảnh báo thiếu dữ liệu. Khi tải lại không giữ số cũ.
- Mở đơn có 11 khoản hoàn trong một kỳ, kiểm tổng trước và sau **Xem thêm**, tháng tạm tính và ảnh sáng tối tại 320, 390, 820, 1440 px. Thử mất mạng, đổi chứng từ, sai tổng, đóng khi đang đợi, Esc và tiêu điểm.
- Bằng chứng lab ngoài Git ở AD-13/MS182, `web/order/metrics.json` và `screens/owner`. Chưa có đánh giá của người dùng thật.

## MS183 · Kiểm thứ hạng và ngữ cảnh

- Kiểm đồng hạng, đơn ở trang sau, tải thêm, chọn bằng bàn phím hoặc chạm, đổi dữ liệu giữa hai lượt mở và bảng trống khi không có số âm.
- Trên màn hình chủ kiểm nhóm cùng chiến dịch và hai chiến dịch trùng tên, nút thanh toán, thứ tự focus, đổi phạm vi và cảnh báo.
- Bằng chứng lab ở AD-13/MS183, `web/reductions/metrics.json` và `screens/owner`, gồm màn hình 320, 390, 820, 1440 px sáng và tối. Còn kiểm trên thiết bị thật và nghiệm thu người dùng.

## MS184 · Kiểm điều chỉnh ròng

- So hai tháng chỉ bán và sửa ngược chiều về 0. Kiểm 10/11 và 11/11 dòng có cùng tổng. Từ chối khi trang sau đổi loại dù tổng không đổi.
- Kiểm dấu và tiền bằng bàn phím, chạm, 320/390/820/1440 px sáng tối. Xem AD-13/MS184/web/trace và [kiểm thử](../tests/browser_trace.py).

## MS185 · Kiểm hai tháng liền kề

- Xác minh giảm hoàn tiền làm tác động dương, tách nhóm sửa giá và không cộng doanh số. Thiếu tháng trước thì ẩn. Sai kỳ, sai dấu hoặc sai phiên bản phải ngừng hiển thị.
- Kiểm mở bằng Space, Enter và chạm. So 10/17 với 17/17 dòng, thử cập nhật kỳ trước khi đang mở đơn. Xem AD-13/MS185/web/adjustments sáng tối ở 320/390/820/1440 px.
