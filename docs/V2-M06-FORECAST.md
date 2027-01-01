# V2-M06 · Dự báo doanh thu đầu kỳ

Chủ workspace hoặc quản trị viên mở **Chiến dịch → Bàn giao nghiệp vụ → Dự báo doanh thu tháng tới**. Đối chiếu tên chiến dịch, tháng và hạn duyệt trên màn hình. Kỳ luôn theo giờ Việt Nam (UTC+7).

1. Nhập doanh thu ròng dự kiến bằng số nguyên VND, không có dấu phân cách. Chọn căn cứ từ cơ hội, hợp đồng hoặc xu hướng. Đây là số do người lập đề xuất, chưa được hệ thống xác minh bằng chứng từ bên ngoài.
2. Chủ workspace hoặc quản trị viên **khác** kiểm tra kỳ, số tiền và căn cứ. Từ chối cho phép lập đề xuất mới. Duyệt khóa con số của kỳ, không sửa được. Cả hai hành động phải ghi nhận trước 00:00 ngày đầu tháng.
3. Sang tháng, mở **Đối soát doanh thu theo tháng**. Chênh lệch bằng doanh thu ròng thực tế trừ dự báo đã duyệt. Ví dụ duyệt 2.300.000 đồng rồi ghi nhận 2.150.000 đồng thì chênh lệch là −150.000 đồng. Tháng đang chạy là số tạm tính. Khi thiếu giao dịch, chưa có chênh lệch. Dự báo 0 đồng đã duyệt vẫn là một giá trị.

```mermaid
flowchart TD
    A["Đề xuất cho tháng tới"] --> B["Người khác đối chiếu đúng phiên bản"]
    B -->|Từ chối| A
    B -->|Duyệt trước 00 giờ| C["Khóa dự báo"]
    B -->|Quá hạn| D["Kỳ không có dự báo đã duyệt"]
    C --> E["So doanh thu ròng với dự báo"]
    R["Bán, điều chỉnh, hoàn, hủy"] --> E
    R --> F["So riêng với mốc tham chiếu từ tháng trước"]
    D --> F
```

### Hợp đồng

Dưới `/api/tenants/{tenant_id}/campaigns/{campaign_id}`, các thao tác sau chỉ dành cho chủ workspace và quản trị viên. Quyền trong bàn giao Sales không cấp quyền đọc tài chính.

- `GET /revops/forecast` trả tháng kế tiếp, hạn, phiên bản, trạng thái, đề xuất và quyền hiện tại. Các trạng thái là `empty`, `pending`, `rejected` và `approved`.
- `POST /revops/forecast` cần `key` theo hợp đồng Id, `month` dạng YYYY-MM và `expected_revision` vừa đọc. Bước `step=propose` thêm `amount_vnd` từ 0 đến 9.000.000.000.000 và `basis` là `pipeline`, `contracts` hoặc `trend`. Bước `approve` hay `reject` chỉ thêm `proposal_id`. Không nhận thời điểm hoặc danh tính từ người gửi.
- Gửi lại nguyên lệnh khi mất phản hồi. Lệnh cũ đúng người và còn quyền nhận lại biên nhận gốc, kể cả sau khi chuyển tháng. Không ghi lại. Xung đột 409 cần đọc lại. Nếu chưa duyệt đúng hạn, đề xuất không trở thành dự báo của kỳ đã mở.
- `GET /revops?month=YYYY-MM` bổ sung `opening_forecast` chứa trạng thái, căn cứ, tiền, giờ duyệt và chênh lệch. Trường `forecast` cũ vẫn là mốc tham chiếu tính lại từ số ròng tháng trước đã biết lúc mở kỳ. Không dùng mốc để lấp chỗ thiếu. Báo cáo theo vai trò không nhận cả hai trường tài chính.

### Chuyển phiên bản

Từ MS177 không cần thay đổi bảng hoặc hàm PostgreSQL. Dừng ghi và sao lưu trước khi chạy migration chuẩn. Cập nhật API và giao diện cùng phiên bản. Khi lùi bản, giữ nhật ký hạn chế quyền truy cập. MS177 chưa hiển thị dự báo đã duyệt. Chỉ thử nghiệm nội bộ, không ghi CRM hay thực hiện giao dịch.

[Xem kiểm thử](../tests/test_revops_forecast.py) · [Mốc chuyển kỳ](../tests/test_forecast_math.py) · [Thử trên Chromium](../tests/browser_forecast.py) · [Đối soát](V2-W06.md) · [Chi phí](V2-M06.md).

Tham khảo [HubSpot](https://knowledge.hubspot.com/forecast/use-the-forecast-tool) về lựa chọn kỳ và lịch sử, [OCA MIS Builder](https://github.com/OCA/mis-builder/blob/19.0/docs/description.rst) về so sánh các nguồn dữ liệu. Quy tắc chốt và quyền xét ở đây áp dụng riêng cho lab AMC.

## Lịch sử dự báo theo tháng

Từ MS179, chủ workspace hoặc quản trị viên chọn chiến dịch, mở **Đối soát doanh thu theo tháng**, chọn năm và tháng rồi bấm **Xem báo cáo**. Mở **Lịch sử dự báo đến…** để đọc kỳ vừa chọn và tối đa năm tháng liền trước, mới nhất ở trên. Muốn xem xa hơn, chọn lại tháng kết thúc. Mở trạng thái ở cột **Quyết định** để xem căn cứ, lần cập nhật và thời điểm đề xuất hoặc duyệt.

| Quyết định | Bản cuối của tháng | Chênh lệch |
|---|---|---|
| Đã duyệt | Người khác có quyền tài chính đã duyệt trước khi tháng bắt đầu | Doanh thu ròng trừ dự báo nếu có giao dịch |
| Từ chối | Bản cuối đã bị từ chối | Để trống |
| Quá hạn | Đến đầu tháng vẫn chưa được xét | Để trống |
| Chưa đề xuất | Kỳ này không có bản ghi | Để trống |

Ví dụ, tháng 2 chỉ có khoản hoàn 50.000 đồng cho đơn tháng 1. Ròng tháng 2 là −50.000 đồng. Nếu dự báo tháng 2 đã duyệt là 120.000 đồng thì chênh lệch là −170.000 đồng. Khi có thêm điều chỉnh tăng 50.000 đồng trong tháng 2, ròng về 0 và chênh lệch là −120.000 đồng. Tháng không có giao dịch hiện dấu “—”. Kỳ đang chạy được đánh dấu **Tạm tính**.

**Đọc qua API** · Gọi `GET /api/tenants/{tenant_id}/campaigns/{campaign_id}/revops/forecast/history?month=YYYY-MM`. Tháng kết thúc là bắt buộc, từ `2000-01` đến tháng hiện tại theo UTC+7. Chọn `2000-03` chỉ trả ba tháng. Kỳ sai định dạng, ngoài phạm vi hoặc ở tương lai trả 422. Quyền bàn giao Marketing hay Sales không cấp quyền đọc lịch sử.

Phản hồi có `campaign_id`, `month` và `months`. Bỏ kết quả khác chiến dịch hoặc kỳ. Để đi nhanh, dùng nút **Đến mục trong trang** trên thanh công cụ, chọn **Đối soát doanh thu theo tháng** rồi mở báo cáo. Mỗi dòng có `month`, `status` (`approved`, `rejected`, `expired`, `missing`), `revision`, `basis`, `amount_vnd`, `proposed_at`, `approved_at`, `net_vnd` và `variance_vnd`. Kỳ thiếu đề xuất có phiên bản 0. Số tiền và căn cứ của bản bị từ chối hoặc quá hạn vẫn xem được. Không trả mã đề xuất, danh tính hoặc mã yêu cầu. Nếu không xác minh được bản ghi, API trả 409. Khi số ròng mới nhất khác báo cáo đang mở, chọn **Xem báo cáo** để cập nhật trước khi đối chiếu.

**Giới hạn** · Mỗi tháng chỉ hiện phiên bản cuối. Việc đọc không sửa biên nhận chờ duyệt. Số thực tế được tính lại từ các bút toán theo tháng phát sinh nên có thể đổi khi nhập muộn. Dự báo đã duyệt giữ nguyên. Lịch sử này chưa xác minh giao dịch bên ngoài và chưa đánh giá độ chính xác trên dữ liệu thực. MS179 không đổi bảng hay hàm PostgreSQL so với MS178. Nâng cấp đồng bộ API và giao diện, giữ nhật ký khi lùi bản.

**Kiểm tra** · [API trên SQLite và PostgreSQL](../tests/test_forecast_history.py) kiểm phạm vi chiến dịch, chuyển năm, tháng nhuận và bút toán. [Chromium](../tests/browser_forecast_history.py) kiểm đổi tháng, mở căn cứ, lỗi và phản hồi đến muộn.

**Căn cứ thiết kế** · [HubSpot](https://knowledge.hubspot.com/forecast/use-the-forecast-tool) mô tả cách tra cứu dự báo theo kỳ. [W3C WAI](https://www.w3.org/WAI/tutorials/tables/) hướng dẫn liên kết tiêu đề hàng, cột với ô dữ liệu. [SQLAlchemy](https://docs.sqlalchemy.org/en/20/tutorial/data_select.html#using-window-functions) minh họa hàm cửa sổ. [Mã AMC](../app/revops_forecast.py) lọc theo chiến dịch và kỳ, dùng `row_number()` để chọn phiên bản cao nhất mỗi tháng. Khoảng sáu tháng và hạn duyệt theo giờ Việt Nam là lựa chọn của AMC.

## Sai lệch các tháng đã kết thúc

Trong **Chiến dịch**, chọn **Đến mục trong trang**, tìm `doi soat`, chọn **Đối soát doanh thu theo tháng** rồi mở báo cáo và lịch sử. Trên đầu bảng có số tháng được so với số tháng đã kết thúc. Tháng hiện tại theo UTC+7 chỉ hiện tạm tính trong bảng.

| Ví dụ theo tháng | Dự báo đã duyệt | Ròng | Ròng trừ dự báo |
|---|---:|---:|---:|
| Tháng 1 | 120.000 | −50.000 | −170.000 |
| Tháng 2 | 0 | 170.000 | +170.000 |
| Tháng 3 đang chạy | 400.000 | 0 | Tạm tính −400.000 |

Hai tháng đầu có **chênh lệch ròng 0 đồng** nhưng **tổng sai lệch tuyệt đối 340.000 đồng**. Khi độ lệch bằng nhau, chọn tháng gần nhất, ở đây là tháng 2. Vạch giữa mỗi thanh là 0, hụt bên trái, vượt bên phải, độ dài so với tháng lệch nhất. Dấu và số tiền vẫn đọc được khi không phân biệt màu. Tổng tuyệt đối tăng theo số tháng, cần đọc cùng số tháng đủ dữ liệu.

### Hợp đồng đọc từ MS180

Thêm `analysis=true` vào API lịch sử để nhận thêm `analysis` trên cùng kết quả. Bỏ tham số hoặc truyền `false` để giữ nguyên định dạng MS179. Không gọi thêm API hoặc ghi sổ. Quyền tài chính và giới hạn chiến dịch giữ nguyên.

| Trường | Ý nghĩa |
|---|---|
| `closed_count` | Số tháng đã kết thúc trong cửa sổ, gồm cả tháng thiếu dữ liệu |
| `compared_count` | Số tháng đã kết thúc, có dự báo được duyệt và ít nhất một bút toán. Số 0 và số âm hợp lệ |
| `above_count`, `below_count`, `on_target_count` | Số tháng vượt, hụt, khớp. Tổng bằng số tháng so sánh |
| `net_variance_vnd` | Tổng chênh lệch có dấu |
| `absolute_error_vnd` | Tổng trị tuyệt đối từng chênh lệch |
| `largest_month` | Tháng có sai lệch tuyệt đối lớn nhất, hoặc `null` nếu tất cả đều khớp hay chưa so được |

Nếu chưa so được tháng nào thì hai tổng đều là `null`. Mỗi lần đọc tính lại từ cùng các dòng lịch sử. Điều chỉnh ghi muộn có thể thay đổi cả tổng và thứ tự. Nếu đang đọc qua nửa đêm chuyển tháng và các kỳ không còn khớp, mở lại báo cáo. Trình duyệt kiểm lại kết quả trước khi hiển thị. Thiếu dữ liệu, không đúng kỳ hay sai phạm vi không được thay bằng 0.

Kiểm [API và phép tính](../tests/test_forecast_variance.py), [trình duyệt](../tests/browser_variance.py). Tham khảo [Forecasting: Principles and Practice, ấn bản 3](https://otexts.com/fpp3/toolbox.html) về sai số và hạn chế của tỷ lệ phần trăm khi có mẫu số bằng 0. AMC dùng tổng bằng đồng theo chiến dịch, không chia trung bình hoặc chấm điểm nhân viên. Mã cũ vẫn đọc được lịch sử khi lùi về MS179. Triển khai đồng bộ trình duyệt và API.

## Từ chênh lệch đến bút toán

Trong **Lịch sử dự báo**, chọn số ở cột **Chênh lệch**. Chỉ các tháng đã kết thúc có dự báo được duyệt và ít nhất một giao dịch mới mở được. Số 0 vẫn mở được. Mỗi lần chỉ mở một tháng. Chọn từng dòng để xem thời điểm phát sinh, thời điểm ghi sổ, tháng bán gốc, mã đơn và mã chứng từ. Dùng **Xem thêm** để đọc tiếp, **Đóng** hoặc Esc để quay lại số đã chọn.

Ví dụ, dự báo tháng 2 là 2.000.000 đồng. Đơn bán trong tháng mang về 2.150.000 đồng. Khoản hoàn 250.000 đồng cho đơn tháng 1 phát sinh trong tháng 2, ghi vào tháng 3.

| Thứ tự ghi | Phát sinh trong tháng 2 | Chênh lệch lũy kế |
|---|---:|---:|
| Mức đầu kỳ | — | −2.000.000 |
| Xác nhận đơn | +2.150.000 | +150.000 |
| Hoàn tiền, ghi muộn | −250.000 | −100.000 |

Doanh thu ròng tháng 2 là 1.900.000 đồng. Lần hoàn này không sửa lại số tháng 1. Dòng cuối phải bằng chênh lệch trên bảng. Với điều chỉnh, chỉ cộng phần thay đổi. Khi hủy, trừ phần giá trị ròng còn lại. Sổ giữ thứ tự ghi kể cả khi thời điểm phát sinh trùng nhau. Đây là đối chiếu số tiền, không chứng minh nguyên nhân kinh doanh.

### Đọc qua API từ MS181

`GET /api/tenants/{tenant_id}/campaigns/{campaign_id}/revops/forecast/trace?month=YYYY-MM`. Chỉ chủ workspace hoặc quản trị viên có phạm vi phù hợp. Không ghi dữ liệu, không trả ghi chú tự do, danh tính người duyệt hay khóa gửi lệnh. Các API lịch sử cũ giữ nguyên.

- Kết quả gồm chiến dịch, tháng, phiên bản dự báo, mức đã duyệt, ròng, chênh lệch, số bút toán và số ghi muộn. Mỗi phần tử `entries` có `receipt_id`, `rfq_id`, `kind`, `amount_vnd`, `sale_month`, `occurred_at`, `recorded_at`, `late` và `running_variance_vnd`.
- Xét tháng theo UTC+7. `late` đúng nếu ghi từ đầu tháng sau. Loại bút toán gồm `sale`, `refund`, `correction` và `cancellation`. Tổng tiền có dấu của mọi trang bằng `net_vnd`. Lấy số đó trừ `amount_vnd` của dự báo để có `variance_vnd`.
- `limit` từ 1 đến 25, mặc định 10. Vị trí bắt đầu `offset` theo giới hạn chung từ 0 đến 100.000. Chưa hỗ trợ mở trang bắt đầu sau mốc này. Gửi lại `snapshot` cùng `offset` bằng `next_offset` khi còn trang. Dừng ở `null`. Mỗi lượt đọc kiểm quyền độc lập. Dấu phiên bản bao gồm thứ tự và nội dung các dòng trong tháng, kể cả hai khoản bù nhau. Dấu này không cấp quyền hay xác thực bên thứ ba.
- Thiếu căn cứ hoặc phiên bản thay đổi trả 409. Bỏ các trang đã đọc và mở lại báo cáo. Tháng tương lai, tháng chưa kết thúc, định dạng sai, vị trí vượt phạm vi hoặc trang tiếp thiếu dấu trả 422.
- Máy chủ vẫn đọc nhật ký một chiến dịch để lập số ròng. Phân trang giới hạn lượng dữ liệu gửi cho trình duyệt. Chưa đo với sổ quy mô lớn. Khi lùi về MS180 dùng giao diện cùng phiên bản, giữ nguyên chứng từ.

[API](../tests/test_forecast_trace.py) · [Phép tính](../tests/test_trace_math.py) · [Giao diện](../tests/browser_trace.py). Tham khảo cách [Stripe phân loại biến động](https://docs.stripe.com/reports/balance-transaction-types) và [Kubernetes giữ phiên bản khi phân trang](https://kubernetes.io/docs/reference/using-api/api-concepts/). AMC yêu cầu đọc lại khi phiên bản đổi, không kết nối các dịch vụ này.

## Đối chiếu đơn qua nhiều tháng

Trong **Lịch sử dự báo**, chọn **Chênh lệch**, mở bút toán rồi chọn **Đối chiếu đơn**. Đọc số ròng lũy kế của riêng đơn. Mở một tháng để xem tổng theo loại. Esc quay lại nút vừa chọn.

Ví dụ đơn bán tháng 2 với giá 2.150.000 đồng. Có 11 lần hoàn 10.000 đồng tháng 3 và một lần hoàn tháng 4.

| Kỳ phát sinh | Biến động của đơn | Lũy kế |
|---|---:|---:|
| Tháng 2 | +2.150.000 | 2.150.000 |
| Tháng 3 đang xem | −110.000 | 2.040.000 |
| Tháng 4 tạm tính | −10.000 | 2.030.000 |

- Mỗi dòng ứng với một tháng có bút toán theo giờ Việt Nam. Hai bút toán bù nhau vẫn cho một dòng ròng bằng 0. Tháng trống được bỏ qua. Số ròng bằng 0 chưa đủ để kết luận đơn đã hủy.
- Tháng đang xem phải đã kết thúc, có dự báo được duyệt và có chứng từ. Các kỳ khác của đơn có thể nằm ngoài sáu tháng hoặc chưa có dự báo. Khoản hoàn thuộc tháng phát sinh, kể cả khi ghi sổ sau đó.
- Lũy kế là tổng của riêng đơn đến hết dòng tương ứng. Chênh lệch dự báo là của cả chiến dịch trong một tháng. Chưa có đối soát với ngân hàng, ERP hoặc cổng thanh toán.

### API từ chứng từ

`GET /api/tenants/{tenant_id}/campaigns/{campaign_id}/revops/forecast/trace/order` với ba tham số bắt buộc `month`, `snapshot` và `receipt_id` lấy từ cùng báo cáo bút toán. Chủ workspace hoặc quản trị viên có quyền trong chiến dịch. Không lưu cache.

Máy chủ đọc sổ một lần, xác minh dấu của **tháng đã chọn** rồi mới tra mã đơn từ chứng từ. Các tháng khác thể hiện số liệu khi mở đối chiếu. Đóng rồi mở lại để cập nhật. Thay đổi tháng được chọn làm mất hiệu lực dấu cũ ngay cả khi số ròng không đổi. Phiên bản sai hoặc thiếu căn cứ trả 409. Chứng từ ngoài tháng trả 404 khi phiên bản hợp lệ. Định dạng sai hoặc chọn tháng chưa kết thúc trả 422.

`months` theo kỳ tăng dần. Ròng mỗi kỳ bằng `sales_vnd + corrections_vnd - refunds_vnd - cancellations_vnd`. Điều chỉnh có dấu. Hoàn tiền và hủy trong API là số dương, trên màn hình thể hiện mức giảm. Dòng cuối có `running_net_vnd` bằng `net_vnd` của đơn. `entry_count` và `late_count` đếm số bút toán và số ghi sau kỳ tại mỗi dòng và toàn đơn. Không trả lý do, dữ liệu liên hệ hay mã người thao tác.

Không đổi schema. Lùi về MS181 với giao diện cùng phiên bản, giữ sổ và xét duyệt. Đọc lại sổ chiến dịch mỗi lần mở vẫn có chi phí. Chưa đo tải lớn.

[Kiểm tra phạm vi](../tests/test_order_trace.py) · [Kiểm tra số](../tests/test_order_math.py) · [Chromium](../tests/browser_trace.py). Tham khảo [Shopify Sales reports](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/sales-report) để tách kỳ phát sinh khoản giảm và doanh thu khỏi dòng tiền.

## Đơn làm giảm doanh thu nhiều nhất trong tháng

Chủ workspace hoặc quản trị viên vào **Chiến dịch → Đối soát doanh thu theo tháng → Xem báo cáo → Lịch sử dự báo**. Chọn chênh lệch của một tháng đã kết thúc có dự báo được duyệt và có bút toán. Khi có đơn giảm ròng, mở **Giảm ròng lớn nhất** rồi chọn đơn để kiểm tra các kỳ. Esc quay về đơn đã chọn.

Máy chủ cộng tất cả bút toán có dấu của từng đơn trong tháng theo giờ Việt Nam. Chỉ đơn có tổng âm mới được xếp hạng. Tổng âm nhất đứng đầu. Các đơn bằng nhau xếp theo mã đơn ASCII tăng dần. Tóm tắt cho biết số đơn cùng giảm mạnh nhất kể cả khi vượt ba dòng hiển thị.

| Ví dụ mô phỏng | Biến động của đơn trong tháng | Ròng (đồng) | Kết quả |
|---|---|---:|---|
| alpha | Hoàn 100.000 rồi hủy phần còn lại 500.000 | −600.000 | Đồng mức lớn nhất |
| zeta | Tăng giá 100.000 rồi hoàn 700.000 | −600.000 | Đồng mức lớn nhất |
| older | Hoàn 40.000 năm lần | −200.000 | Hiện thứ ba |
| tiny | Hoàn 10.001 | −10.001 | Tính vào tổng |
| today | Bán 3.000.000 rồi hoàn 1.300.000 | +1.700.000 | Không xếp hạng |
| zero | Bán 30.000 rồi hủy hết | 0 | Không xếp hạng |

Tổng của bốn đơn âm là −1.410.001 đồng. Cả chiến dịch vẫn có số ròng dương 289.999 đồng. Chênh lệch so với dự báo một triệu đồng là −710.001 đồng. Ba số trả lời ba câu hỏi riêng. Không suy ra lý do kinh doanh hay quy trách nhiệm từ mức giảm.

### API xếp hạng

Thêm `reductions=true` vào `GET /api/tenants/{tenant_id}/campaigns/{campaign_id}/revops/forecast/trace?month=YYYY-MM`. Nếu bỏ tham số hoặc đặt `false`, kết quả giữ nguyên hợp đồng MS182. Khi bật, đối tượng `reductions` gồm

- `order_count` và `net_vnd` tính trên **mọi** đơn có ròng âm trong tháng. `largest_count` đếm các đơn bằng mức âm nhất.
- `orders` có tối đa ba dòng. Mỗi dòng gồm `rfq_id`, `sale_month`, `net_vnd`, `entry_count`, `late_count` và `receipt_id` của bút toán đầu tiên trong tháng của đơn. Chứng từ đó có thể là điều chỉnh tăng hoặc nằm ngoài trang đang mở. Dùng nó cùng tháng và `snapshot` để mở đối chiếu đơn.
- Khi không có đơn giảm, ba số bằng 0 và danh sách rỗng. Giao diện ẩn mục này, kể cả khi hụt dự báo.

Tính từ cùng lượt đọc của bảng bút toán. Không tăng số lần gọi API khi mở tháng. Phân trang không giới hạn phạm vi xếp hạng. Thay đổi dữ liệu tháng khiến dấu cũ bị từ chối 409. Không đổi quyền, không ghi giao dịch và không lưu cache. Vẫn đọc toàn bộ sổ chiến dịch, dùng thêm bộ nhớ theo số đơn trong tháng. Lùi về MS182 cùng giao diện tương ứng, giữ nguyên dữ liệu.

[API và phân quyền](../tests/test_order_reductions.py) · [Tính toán](../tests/test_reduction_math.py) · [Giao diện](../tests/browser_trace.py). Tham khảo [Shopify](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/sales-report) về thời điểm ghi giảm và [Microsoft Learn](https://learn.microsoft.com/en-us/dax/topn-function-dax) về đồng hạng. Quy tắc giới hạn ba dòng và đếm riêng là quyết định của AMC.

## Điều chỉnh doanh thu theo tháng

Chủ workspace hoặc quản trị viên mở **Đối soát doanh thu theo tháng → Xem báo cáo → Lịch sử dự báo** rồi chọn chênh lệch của tháng đã kết thúc có dự báo được duyệt và có bút toán. Mở **Điều chỉnh ròng** để xem từng loại. Con số cạnh tên loại đếm bút toán. Một đơn có thể phát sinh nhiều lần và ở nhiều nhóm.

| Cùng ví dụ 14 bút toán ở trên | Số lần | Tác động (đồng) |
|---|---:|---:|
| Bán hàng | 2 | +3.030.000 |
| Hoàn tiền | 9 | −2.310.001 |
| Hủy đơn | 2 | −530.000 |
| Sửa giá giảm | 0 | 0 |
| Sửa giá tăng | 1 | +100.000 |
| **Điều chỉnh ròng, trừ dòng bán hàng** | **12** | **−2.740.001** |
| **Doanh thu ròng** | **14** | **289.999** |

Khoản hoàn 1.300.000 của đơn vẫn tăng ròng có trong tổng hoàn. Đơn hủy sau khi hoàn chỉ ghi giảm phần còn lại. Sửa giá ghi phần chênh so với giá trị trước. Mỗi khoản tính một lần theo thời điểm phát sinh ở Việt Nam, kể cả khi nhập muộn. Hai lần sửa giá ngược chiều có thể cộng thành 0 và vẫn xem được cả hai. Khi chỉ phát sinh bán hàng, mục điều chỉnh ẩn. Số ròng cả tháng trừ dự báo đầu kỳ mới cho ra chênh lệch dự báo.

### Hợp đồng API

Thêm `adjustments=true` vào cùng API xếp hạng. Dùng độc lập hoặc cùng `reductions=true`. Nếu bỏ hoặc đặt `false`, API giữ nguyên kết quả MS183. Đối tượng `adjustments` có đủ năm nhóm `sale`, `refund`, `cancellation`, `correction_down`, `correction_up`. Mỗi nhóm trả `entry_count` và `net_vnd` có dấu, đều bằng 0 nếu không phát sinh. Tổng số dòng và tổng giá trị năm nhóm phải khớp toàn tháng.

Không có yêu cầu mạng bổ sung. Giao diện lấy các tổng ở trang đầu, kiểm dần từng trang và kiểm các khoản còn lại khi mở đơn. Đổi dấu phiên bản, số lượng hoặc số tiền không khớp sẽ yêu cầu tải lại. Mỗi lần vẫn đọc sổ một chiến dịch và kiểm các đơn của tháng. Chưa đo tải lớn. Có thể lùi ứng dụng và giao diện cùng lúc về MS183.

[Kiểm quyền và hai trang](../tests/test_order_reductions.py) · [Ghi muộn](../tests/test_forecast_trace.py) · [Hai chiều](../tests/test_reduction_math.py) · [Chromium](../tests/browser_trace.py). Tham khảo cách phân loại khoản giảm của [Shopify](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/sales-report) và cách đối chiếu theo kỳ của [WooCommerce](https://woocommerce.com/document/woocommerce-analytics/revenue-report/). Các nhóm trên dựa vào bút toán của AMC.

## Biến động doanh thu ròng theo tháng

Từ **Lịch sử dự báo**, chọn chênh lệch tháng đã đóng và mở **Doanh thu ròng so với** tháng trước. Hai dòng cho biết tiền bán hàng và các khoản điều chỉnh đã làm số ròng tăng hay giảm bao nhiêu. Mỗi số lấy tháng đang xem trừ tháng lịch liền trước, bằng đồng. Dự báo chỉ quyết định kỳ đủ điều kiện và không tham gia phép trừ này.

| Sổ mô phỏng | Tháng trước | Tháng đang xem | Thay đổi |
|---|---:|---:|---:|
| Bán hàng | 2.150.000 | 350.000 | −1.800.000 |
| Điều chỉnh | −250.000 | −2.060.000 | −1.810.000 |
| **Doanh thu ròng** | **1.900.000** | **−1.710.000** | **−3.610.000** |

Hai thanh dùng cùng thang đo. Bên trái là giảm, bên phải là tăng. Nếu hai phần bù hết, số ròng bằng 0 vẫn mở được. Nếu cả hai tháng chỉ bán hàng, phần điều chỉnh bằng 0. Nếu thiếu kỳ đủ điều kiện, ẩn so sánh. Để xem từng nguyên nhân điều chỉnh, mở bảng bên dưới.

## So sánh điều chỉnh với tháng liền trước

Trong **Lịch sử dự báo**, chọn chênh lệch tháng muốn xem rồi mở **Điều chỉnh so với**. Số bên phải là mức thay đổi của riêng các khoản điều chỉnh. Số dương cho biết tác động đến doanh thu tốt hơn tháng trước. Dòng có mức thay đổi lớn nhất theo giá trị tuyệt đối đứng đầu. Nếu bằng nhau, các dòng cùng mức lớn nhất đều được in đậm.

Mỗi dòng lấy **tác động tháng đang xem trừ tác động tháng trước**. Bán hàng không tính vào chênh lệch này. Ví dụ mô phỏng của [bài kiểm tra trình duyệt](../tests/browser_trace.py) dùng đồng Việt Nam.

| Loại | Tháng trước | Tháng đang xem | Thay đổi |
|---|---:|---:|---:|
| Hủy đơn | 0 | −1.580.000 | −1.580.000 |
| Hoàn tiền | −250.000 | −430.000 | −180.000 |
| Sửa giá giảm | 0 | −100.000 | −100.000 |
| Sửa giá tăng | 0 | +50.000 | +50.000 |
| **Điều chỉnh ròng** | **−250.000** | **−2.060.000** | **−1.810.000** |

Nếu tổng hoàn giảm từ 250.000 còn 110.000 đồng, dòng hoàn hiển thị **+140.000 đồng**. Đây là phần giảm trừ đã bớt đi. Không suy ra tác nhân kinh doanh hoặc quyết định ngân sách từ con số này.

Tháng liền trước tính theo giờ Việt Nam, kể cả tháng 12 năm trước và tháng nằm ngoài sáu dòng đang xem. Hai tháng đều cần có dự báo đầu kỳ đã duyệt và có ít nhất một bút toán. Thiếu một tháng thì ẩn so sánh, không lấy tháng xa hơn. Tháng chỉ bán có mức điều chỉnh bằng 0. Nếu cả hai tháng chỉ bán thì ẩn riêng bảng chi tiết điều chỉnh. Nếu có điều chỉnh nhưng tổng thay đổi bằng 0 thì vẫn có thể mở để xem những khoản bù nhau.

### API đối chiếu hai tháng

Thêm `compare=true` vào yêu cầu `GET /api/tenants/{tenant_id}/campaigns/{campaign_id}/revops/forecast/trace?month=YYYY-MM`. Dùng cùng cờ khi tải trang sau và mở `/trace/order`. Cờ mặc định tắt, dùng độc lập với `adjustments` và `reductions`.

- Trang đầu có `comparison` bằng `null` nếu không đủ kỳ trước. Khi so được, các trường `month`, `revision`, `amount_vnd`, `entry_count`, `net_vnd`, `adjustments` thuộc kỳ trước. Không trả danh sách đơn hoặc chứng từ của kỳ trước.
- `changes` gồm `refund`, `cancellation`, `correction_down`, `correction_up`. Mỗi số là chênh lệch có dấu tính trên toàn tháng, kể cả trang chưa tải. Tổng bốn số là `delta_vnd`.
- Từ MS186, `comparison.sales_delta_vnd` là chênh lệch nhóm `sale`. `comparison.net_delta_vnd` là chênh lệch doanh thu ròng của hai kỳ. Máy chủ và trình duyệt kiểm tra `sales_delta_vnd + delta_vnd = net_delta_vnd` trên toàn bộ hai kỳ trước khi hiển thị. Trang sau không lặp tổng.
- `snapshot` của chế độ so sánh gắn với cả hai sổ đủ điều kiện. Khi dữ liệu thay đổi, kể cả các dòng bù nhau, tải thêm hoặc mở đơn trả 409. Mở lại báo cáo trước khi tiếp tục. Tắt cờ khi dùng dấu so sánh cũng bị từ chối. API cũ vẫn kiểm riêng kỳ đã chọn.

Một lần đọc sổ chiến dịch và thêm tối đa một truy vấn dự báo kỳ trước. Chưa đo tải lớn. Lùi đồng bộ máy chủ và giao diện về MS185 cùng giao diện Trời quang nếu cần. Không di chuyển dữ liệu.

## Số đơn và bình quân mỗi đơn

Từ MS187, mở **Doanh thu ròng so với** tháng trước. Mỗi chỉ số hiển thị chênh lệch và hai mốc từ tháng trước → tháng chọn. Khi số đơn thay đổi và cả hai tháng đều có bán, xem thêm tác động của từng yếu tố lên tiền bán gốc. Đây là cách phân bổ chênh lệch, chưa xác định nguyên nhân kinh doanh.

| Ví dụ | Tháng trước | Tháng chọn | Thay đổi | Tác động tới tiền bán |
|---|---:|---:|---:|---:|
| Số đơn bán | 2 | 1 | −1 | −1.250.000 đ |
| Bình quân/đơn | 1.250.000 đ | 350.000 đ | −900.000 đ | −900.000 đ |
| Tiền bán | 2.500.000 đ | 350.000 đ | −2.150.000 đ | −2.150.000 đ |

Chỉ đếm một lần xác nhận bán cho mỗi đơn. Hoàn tiền, hủy và sửa giá sau bán nằm ở điều chỉnh, kể cả hủy cùng tháng. Đơn có tháng bán mâu thuẫn giữa hai sổ bị từ chối với mã 409. Tham khảo cách [Shopify tính giá trị đơn bình quân](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/sales-report). AMC dùng giá trị xác nhận trên sổ nội bộ.

Trên trang đầu khi `compare=true` và đủ điều kiện, `comparison.order_metrics` dùng toàn bộ nhóm `sale` của hai tháng. Gọi n₀, n₁ là số đơn và S₀, S₁ là tiền bán lần lượt của tháng trước và tháng chọn.

- `previous_count`, `count`, `count_delta` lần lượt bằng n₀, n₁ và n₁ − n₀.
- `previous_average_vnd`, `average_vnd` bằng S₀/n₀ và S₁/n₁. `average_delta_vnd` lấy hiệu chính xác trước khi làm tròn đến đồng, nửa đồng làm tròn ra xa 0. Ví dụ 301/3 và 499/5 cùng hiện 100 đ nhưng chênh lệch là −1 đ.
- `volume_effect_vnd` lấy (n₁ − n₀) × S₀/n₀ rồi làm tròn. `average_effect_vnd` lấy S₁ − S₀ trừ tác động số đơn đã làm tròn, bao gồm phần dư. Mỗi tác động vượt ±(2⁵³ − 1) được gửi dưới dạng chuỗi số nguyên thập phân để trình duyệt đối chiếu chính xác.
- Kỳ chỉ có điều chỉnh vẫn có 0 đơn. Bình quân của kỳ đó, chênh lệch bình quân và cả hai tác động đều là `null`. Nếu thiếu kỳ so sánh thì ẩn cả khối. Không thêm truy vấn, quyền hoặc bảng. Khi lùi chỉ phần MS187, đồng bộ API và giao diện về MS186.

## Đơn bán theo tháng

Từ MS188, trong **Lịch sử dự báo**, mở **Đơn bán theo tháng** dưới bảng dự báo. Chọn tháng đối soát để đổi mốc cuối. Các dòng xếp từ mới đến cũ. Cột số đơn và cột bình quân theo đồng dùng hai thang đo riêng, mỗi thanh dài nhất ứng với giá trị lớn nhất đang hiển thị của cột đó. Chỉ so độ dài trong cùng cột.

- Một đơn được tính tại tháng xác nhận bán gốc. Các lần hoàn, hủy hoặc sửa giá không tạo đơn mới. Giữ cách tính bình quân MS187.
- Số bán thực tế không phụ thuộc việc duyệt dự báo. Điều kiện duyệt vẫn áp dụng khi phân tích sai lệch dự báo và truy nguyên chứng từ.
- Tháng chưa có bút toán hiện hai dấu **—**. Tháng chỉ có điều chỉnh hiện **0** đơn và **—** cho bình quân. Ẩn cả mục nếu toàn cửa sổ chưa có bút toán.
- Dòng **Tạm tính** hiện số liệu đến lúc xem. Tổng và bình quân ở tiêu đề chỉ dùng các tháng đã kết thúc có chứng từ. Tỷ lệ tháng cho biết có bao nhiêu tháng trong số đã kết thúc có dữ liệu.
- Ví dụ có tháng bán 1 đơn giá 100.000 đ và tháng bán 3 đơn giá 200.000 đ mỗi đơn. Cả kỳ bán được 4 đơn, bình quân 700.000 / 4 = 175.000 đ. Chỉ làm tròn sau khi chia, nửa đồng làm tròn lên.

Thêm `trend=true` vào API lịch sử để nhận `order_trend` cùng dữ liệu gốc. Có thể dùng độc lập hoặc cùng `analysis=true`. Khi bỏ cờ hoặc đặt `false`, các trường cũ giữ nguyên. Tái sử dụng sổ và quyền tài chính của chiến dịch, không thêm truy vấn hoặc trả mã đơn.

| Trường | Ý nghĩa |
|---|---|
| `months[]` | Cùng tháng và thứ tự như lịch sử, tối đa sáu kỳ theo giờ Việt Nam, sớm nhất là 01/2000 |
| `month`, `count`, `sales_vnd`, `average_vnd` mỗi dòng | Kỳ, số đơn, tổng bán gốc và bình quân. Thiếu chứng từ thì cả ba số là `null` |
| `covered_months` | Số tháng đã kết thúc có chứng từ, kể cả tháng chỉ có điều chỉnh |
| `count`, `average_vnd` cấp ngoài | Số đơn và bình quân có trọng số của các kỳ đã kết thúc. Thiếu mẫu thì số đơn là `null`. Không có đơn thì bình quân là `null` |

Khi dữ liệu tháng chọn đã thay đổi về tổng bán hoặc số ròng, chọn lại **Xem báo cáo**. Nếu cần lùi, đồng bộ API và giao diện về MS187. Không thay đổi cơ sở dữ liệu.

## So sánh hai kỳ sáu tháng

Từ MS189, mở **Lịch sử dự báo → Đơn bán theo tháng → So sánh hai kỳ 6 tháng**. Số liệu đọc theo chiều kỳ trước → kỳ gần nhất. Nếu chọn 01/2027 khi tháng này đang chạy, hai kỳ là 01–06/2026 và 07–12/2026. Chọn 12/2026 đã kết thúc cũng cho cùng cặp. Bảng xu hướng phía trên vẫn hiển thị tháng đang chạy khi chọn tháng đó.

| Ví dụ trong lab | Kỳ trước | Kỳ gần nhất | Chênh lệch |
|---|---:|---:|---:|
| Số đơn bán | 2 | 1 | −1 |
| Bình quân/đơn | 2.150.000 đ | 350.000 đ | −1.800.000 đ |

- Mỗi kỳ gồm sáu tháng lịch theo giờ Việt Nam. Hai kỳ liền nhau, không dùng chung tháng. Không kéo lùi để bù tháng thiếu.
- Mỗi tháng có bút toán được tính một lần vào độ phủ, kể cả chỉ có điều chỉnh. Có đủ 6/6 ở cả hai kỳ mới tính chênh lệch. Độ phủ ghi nhận sự hiện diện của chứng từ, chưa xác nhận sổ đã đối chiếu đầy đủ với bên ngoài.
- Đếm đơn bán gốc như MS188. Bình quân mỗi kỳ bằng tổng tiền bán gốc chia tổng số đơn. Tính hiệu hai phân số chính xác rồi làm tròn một lần đến đồng, nửa đồng làm tròn ra xa 0. Khi có kỳ 0 đơn, vẫn so số đơn, để trống bình quân kỳ đó và chênh lệch bình quân.
- Nếu cả hai kỳ đều không có chứng từ và bảng xu hướng cũng trống, ẩn mục đơn bán. Nếu chưa thể lấy 12 tháng trọn vẹn kể từ 01/2000, chỉ hiển thị xu hướng khi có dữ liệu.

Thêm `compare_periods=true` vào API lịch sử để nhận `order_trend.comparison`. Cờ này tự bật xu hướng và dùng được cùng `analysis=true`. Khi tắt cờ, hợp đồng MS188 giữ nguyên. Dùng lại quyền tài chính và sổ của chiến dịch, không gọi API từng tháng. Máy chủ kiểm chứng từ trùng, tháng bán và hủy đơn trên toàn dải. Trình duyệt kiểm lại lịch, các tháng dùng chung, số liệu và chênh lệch trước khi hiện.

| Trường | Ý nghĩa |
|---|---|
| `comparison` | `null` khi không đủ lịch trước biên 01/2000 |
| `previous`, `recent` | Mỗi kỳ có `months` từ mới tới cũ, `covered_months`, `count` và `average_vnd` như MS188. Khi thiếu tháng, các tổng chỉ phản ánh phần có dữ liệu |
| `count_delta`, `average_delta_vnd` | Kỳ gần nhất trừ kỳ trước. Giá trị `null` nếu không đủ dữ liệu để so chỉ số đó |

Tham khảo [so sánh với kỳ liền trước của Google Analytics](https://support.google.com/analytics/answer/13412290?hl=en). AMC dùng tháng lịch đã kết thúc. Lùi đồng bộ API và giao diện về MS188 khi cần, không đổi schema.

## Tác động lên doanh thu hai kỳ

Từ MS190, ngay dưới số đơn và bình quân trong **So sánh hai kỳ 6 tháng**, mỗi dòng **Tác động** cho biết phần thay đổi tiền bán gốc quy cho chỉ số đó. Dòng cuối đối chiếu với doanh thu ròng. Các số đều tính theo kỳ gần nhất trừ kỳ trước. Cách phân bổ này không xác định nguyên nhân kinh doanh.

| Dữ liệu mô phỏng | 01–06/2027 | 07–12/2027 | Thay đổi |
|---|---:|---:|---:|
| Số đơn bán | 2 | 1 | −1 |
| Bình quân mỗi đơn | 2.150.000 đ | 350.000 đ | −1.800.000 đ |
| Tiền bán | 4.300.000 đ | 350.000 đ | −3.950.000 đ |
| Điều chỉnh | −570.000 đ | −60.000 đ | +510.000 đ |
| Doanh thu ròng | 3.730.000 đ | 290.000 đ | −3.440.000 đ |

Bớt một đơn ở mức bình quân cũ làm giảm 2.150.000 đ. Bình quân giảm 1.800.000 đ trên một đơn ở kỳ mới. Hai khoản cộng lại bằng mức giảm tiền bán 3.950.000 đ. Các khoản giảm sau bán nhỏ hơn kỳ trước 510.000 đ nên doanh thu ròng giảm 3.440.000 đ.

Với `compare_periods=true`, `order_trend.comparison` bổ sung `impact`. Không thêm truy vấn, không cấp thêm quyền. `impact` là `null` nếu có tháng thiếu chứng từ. Giữ quy tắc MS189 khi chưa đủ tháng lịch. Có đủ chứng từ nhưng một kỳ không có đơn thì vẫn đối chiếu ba tổng, để trống hai tác động.

| Trường trong `impact` | Quy tắc |
|---|---|
| `volume_effect_vnd` | Chênh lệch số đơn nhân với bình quân chính xác của kỳ trước. Làm tròn một lần đến đồng, nửa đồng ra xa 0 |
| `average_effect_vnd` | Chênh lệch tiền bán trừ tác động số đơn đã làm tròn, bao gồm phần dư. Tương ứng thay đổi bình quân nhân số đơn kỳ gần nhất |
| `sales_delta_vnd` | Chênh lệch tổng bán gốc của hai kỳ |
| `adjustments_delta_vnd` | Chênh lệch điều chỉnh có dấu do hoàn, hủy, sửa giá. Tính bằng thay đổi ròng trừ thay đổi tiền bán |
| `net_delta_vnd` | Chênh lệch tổng doanh thu ròng |
| `net_by_month_vnd` | Ánh xạ đúng 12 tháng đã kết thúc sang số ròng từng tháng, không chứa mã đơn hay mã chứng từ |

Các số tiền trong `impact` vượt giới hạn số nguyên an toàn của JavaScript được gửi dưới dạng chuỗi thập phân. Trình duyệt tính lại bằng BigInt, đối chiếu những tháng trùng với lịch sử và kiểm riêng từng tác động, kể cả khi chúng bù nhau. Các trường số tháng sẵn có ở lịch sử và xu hướng vẫn yêu cầu số nguyên an toàn. Khi cần lùi, đồng bộ API và giao diện về MS189, không đổi schema.

## Chi tiết điều chỉnh hai kỳ

Từ MS191, mở **Đơn bán theo tháng → So sánh hai kỳ 6 tháng → Chi tiết điều chỉnh**. Mỗi dòng hiển thị số tiền có dấu kỳ trước → kỳ gần nhất và tác động lên thay đổi doanh thu ròng. Dòng có thay đổi lớn nhất theo trị tuyệt đối đứng đầu. Chỉ hiện nhóm có phát sinh ở ít nhất một kỳ, kể cả khi chênh lệch bằng 0. Khi không có phát sinh, mục chi tiết được ẩn.

Ví dụ mô phỏng có thêm hai lần sửa giá và một lần hủy đơn so với ví dụ MS190.

| Nhóm | Kỳ trước | Kỳ gần nhất | Tác động |
|---|---:|---:|---:|
| Hoàn tiền | −570.000 đ | −60.000 đ | +510.000 đ |
| Hủy đơn | 0 đ | −300.000 đ | −300.000 đ |
| Sửa giá giảm | 0 đ | −100.000 đ | −100.000 đ |
| Sửa giá tăng | 0 đ | +50.000 đ | +50.000 đ |
| **Tổng điều chỉnh** | **−570.000 đ** | **−410.000 đ** | **+160.000 đ** |

Khoản hoàn nhỏ đi 510.000 đ nên tác động mang dấu dương. Đơn bán 350.000 đ được sửa lên 400.000 đ rồi xuống 300.000 đ. Khi hủy, sổ trừ phần còn lại 300.000 đ. Tiền bán gốc giảm 3.950.000 đ và tổng điều chỉnh cải thiện 160.000 đ, nên doanh thu ròng giảm 3.790.000 đ.

- Mỗi khoản thuộc tháng phát sinh theo `occurred_at` ở múi giờ Việt Nam. Tháng bán gốc và thời điểm hệ thống nhận bút toán `recorded_at` có thể khác tháng này.
- Dùng chung quy tắc hai kỳ của MS189 và MS190. Khi thiếu tháng thì `impact` vẫn là `null`. Không đưa tháng đang chạy vào tổng.
- Với `compare_periods=true`, trường `order_trend.comparison.impact.adjustments` trả đủ `refund`, `cancellation`, `correction_down`, `correction_up`. Mỗi nhóm có `previous_vnd`, `recent_vnd`, `delta_vnd` và `by_month_vnd` theo đúng 12 tháng đã kết thúc. Số tiền dùng quy tắc số nguyên của MS190. API không trả mã đơn hay mã chứng từ trong phần này.
- Mỗi tháng, cộng tiền bán gốc với bốn nhóm phải khớp doanh thu ròng. Tổng bốn chênh lệch phải khớp `adjustments_delta_vnd`. Trình duyệt kiểm từng nhóm, chiều dấu và số tháng trước khi hiển thị.
- [Tham khảo cách Shopify ghi nhận các khoản giảm sau bán](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/sales-report). AMC dùng giá trị thay đổi có dấu trên sổ nội bộ. Không thêm truy vấn, quyền hoặc bảng. Khi lùi bản, đồng bộ API và giao diện về MS190.

## Biến động điều chỉnh lớn nhất

Từ MS192, dưới **Chi tiết điều chỉnh**, xem cặp tháng có mức thay đổi lớn nhất và các nhóm đóng góp. Chọn tháng gạch chân để mở bút toán. Nhấn Escape để quay lại. Nếu tháng chưa có dự báo được duyệt, màn hình chỉ thông báo lý do. Người dùng vẫn cần quyền tài chính của chiến dịch.

Hai kỳ sáu tháng được ghép theo vị trí. Ví dụ, kỳ tháng 1–6 so với tháng 7–12 sẽ ghép tháng 1 với tháng 7, tháng 2 với tháng 8, tiếp tục đến tháng 6 với tháng 12. Mỗi tháng lấy doanh thu ròng trừ tiền bán gốc, đúng bằng tổng bốn nhóm có dấu. Lấy tháng của kỳ gần nhất trừ tháng tương ứng kỳ trước rồi xếp theo trị tuyệt đối. Nếu đồng hạng, hiển thị cặp gần nhất và số cặp cùng hạng. Chỉ tính tháng đã kết thúc.

Trong ví dụ MS191, tổng điều chỉnh cả kỳ cải thiện 160.000 đ. Riêng tháng 6 → tháng 12, điều chỉnh từ −10.000 đ xuống −360.000 đ, chênh **−350.000 đ**. Hủy đơn đóng góp −300.000 đ, sửa giảm −100.000 đ, sửa tăng +50.000 đ. Hoàn tiền không đổi. Đây là chênh lệch lớn nhất trong sáu cặp.

- Với `compare_periods=true`, `order_trend.comparison.impact.peak_adjustment` trả `previous_month`, `recent_month`, `previous_vnd`, `recent_vnd`, `delta_vnd` và `tie_count`. Tiền theo quy ước MS190. Thiếu tháng giữ `impact=null`. Khi đủ dữ liệu nhưng cả sáu chênh lệch đều bằng 0 thì `peak_adjustment=null`. Hai chênh lệch trái dấu vẫn được xét dù tổng cả kỳ bằng 0.
- Trình duyệt tính độc lập từ bốn nhóm MS191. Khi mở tháng ngoài bảng, tải lịch sử theo đúng tháng để xác minh quyết định. Trang bút toán phải khớp số đơn, tiền bán và bốn nhóm, kể cả khi thay đổi bù trừ giữ nguyên số ròng. Phép so tháng liền trước ở trang bút toán là phép so riêng. Nếu không khớp, mở lại báo cáo.
- Không đổi quyền, SQL hoặc schema. Khi lùi, đưa API và giao diện về MS191 cùng lúc. Tham khảo [phép dịch theo tháng lịch của Microsoft](https://learn.microsoft.com/en-us/dax/dateadd-function-dax). Quy tắc chọn cặp và đồng hạng do AMC xác định.

## Đơn ảnh hưởng lớn nhất

Trong **Đơn bán theo tháng → So sánh hai kỳ 6 tháng → Chi tiết điều chỉnh → Biến động lớn nhất**, mở **Đơn ảnh hưởng lớn nhất**. Chọn một đơn để xem số điều chỉnh từng tháng và đóng góp theo hoàn tiền, hủy, sửa tăng, sửa giảm. Chọn tháng ở phía trên để xem sổ. Khi cả hai chiều cùng phát sinh, tổng tăng và tổng giảm cho thấy phần bù trừ.

Mỗi mã đơn được cộng một lần trên toàn bộ sổ của hai tháng. Lấy tổng bốn nhóm tháng gần nhất trừ tổng bốn nhóm tháng tương ứng trước đó. Không cộng giá trị bán gốc. Đơn vắng ở một bên đóng góp 0 ở bên đó. Bỏ chênh lệch bằng 0. Chọn ba trị tuyệt đối lớn nhất, cùng độ lớn thì mã đơn tăng dần. Tổng có dấu của ba dòng cộng phần còn lại phải bằng chênh lệch của cặp tháng.

Ví dụ mô phỏng có đơn hủy ở kỳ trước đóng góp +450.000 đ và một đơn được hoàn thêm ở kỳ gần nhất đóng góp −1.000 đ. Cặp tháng tăng 449.000 đ. Ngược lại, đơn bán 350.000 đ rồi sửa và hủy hết có số ròng bằng 0 nhưng vẫn đóng góp −350.000 đ vào biến động điều chỉnh.

- Từ MS193, `comparison.peak_snapshot` định danh các bút toán của cặp tháng. Lịch sử tổng hợp tiếp tục ẩn mã đơn. Chỉ khi mở xếp hạng mới gọi `GET /revops/forecast/peak-orders?month=YYYY-MM&snapshot=…` trong chiến dịch. Mốc là tháng của báo cáo. Máy chủ tự tính lại cặp thắng. Nếu bỏ snapshot, API trả kết quả hiện hành.
- Cần quyền tài chính và dự báo được duyệt của cả hai tháng. Sai mốc tương lai trả 422. Thiếu phê duyệt, thiếu cặp hoặc sổ thay đổi trả 409. Giao diện xóa xếp hạng khi đóng, kiểm lại chiến dịch, cặp, số cặp đồng hạng, snapshot, thứ tự, giới hạn theo nhóm, tổng tăng giảm và phần dư.
- `orders` chứa tối đa ba dòng với `rfq_id`, `previous_vnd`, `recent_vnd`, `delta_vnd`, `changes`. Các trường `order_count`, `increase_vnd`, `decrease_vnd`, `other_delta_vnd` tính trên mọi đơn có chênh lệch. Quy tắc số lớn theo MS190. Dùng [heapq.nsmallest](https://docs.python.org/3/library/heapq.html#heapq.nsmallest) với khóa âm của trị tuyệt đối. Không đổi SQL hoặc quyền ghi. Lùi đồng bộ giao diện và API về MS192.

### Đối chiếu phần còn lại

Từ MS201, mở **Phần còn lại** để xem ngoài ba đơn đầu, nhóm nào làm thay đổi số tiền. Dấu cộng có thể là khoản hoàn giảm so với tháng trước. Số đơn chỉ đếm những đơn thay đổi tổng điều chỉnh. Đơn giữ nguyên tổng nhưng đổi nhóm vẫn góp vào hai sổ và có thể tạo ra phần còn lại bằng 0 đ.

Ví dụ từ [phép thử đối chiếu từng trang](../tests/test_forecast_history.py) với dữ liệu mô phỏng, đơn vị đồng.

| Đơn | Tháng trước trong cặp | Tháng gần hơn | Chênh lệch |
|---|---:|---:|---:|
| bravo | −20.000 | −330.000 | −310.000 |
| alpha | −100.000 | +30.000 | +130.000 |
| charlie | −40.000 | 0 | +40.000 |
| Phần còn lại | +39.000 | +9.000 | −30.000 |
| **Tổng điều chỉnh** | **−121.000** | **−291.000** | **−170.000** |

Hai đơn ngoài bảng góp −40.000 và +10.000. Đơn còn lại hoàn 1.000 ở cả hai tháng. Tổng tăng 180.000 trừ tổng giảm 350.000 khớp chênh lệch −170.000.

Phản hồi `peak-orders` bổ sung `orders[].by_month_vnd` và `other_by_month_vnd`. Mỗi sổ có đúng hai khóa tháng, mỗi tháng gồm `refund`, `cancellation`, `correction_up`, `correction_down`. Dấu tiền theo bút toán. Giao diện cộng từng nhóm từng tháng và đối chiếu với lịch sử trước khi hiển thị. Dữ liệu tổng hợp ngoài ba đơn đầu không chứa mã đơn. Không gọi thêm API.

Khi sổ không còn khớp hoặc tháng chưa duyệt, giao diện đóng xếp hạng. Khi API báo cặp tháng đã đổi, giao diện đóng phần bút toán. Chọn **Xem báo cáo** để cập nhật. Sau thu hồi quyền, lần đọc kế tiếp kiểm lại quyền và gỡ báo cáo tài chính. Dữ liệu đã đọc trước đó không thể thu hồi từ thiết bị người xem. Lùi đồng bộ API và giao diện về MS200 nếu cần.

[Kiểm API và phân trang](../tests/test_order_reductions.py) · [Ranh giới năm](../tests/test_reduction_math.py). Tham khảo so sánh kỳ của [WooCommerce](https://woocommerce.com/document/woocommerce-analytics/revenue-report/) và lịch tháng trước của [Microsoft Learn](https://learn.microsoft.com/en-us/dax/previousmonth-function-dax). Quy tắc duyệt và dấu tiền của AMC giữ nguyên.
