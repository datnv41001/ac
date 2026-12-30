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
