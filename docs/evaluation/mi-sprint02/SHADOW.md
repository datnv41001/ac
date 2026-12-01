# Bàn đọc shadow cho editor

Hai cặp dưới đây được xuất trong phép thử manifest SQLite qua API nội bộ của AMC. Mỗi cặp giữ cùng manifest, brief digest, nguồn, layout dữ liệu và quyền. D0 gọi Studio chuẩn, D1 chỉ thay phần phân tích Research. Đây là fixture phát triển công khai.

## bench-gauge

Manifest `5029cb1e-d5b1-466e-b83c-38a6229cdf12`, digest `7cee65afb2009328ae7c6f319135db0ba83878fb75406b65e9e4a288cc85f7a8`. [Hai bản và diff từng trường](bench-gauge.json)

| Handle | Điều kiện và wording đủ để editor dùng | Revision nguồn |
|---|---|---|
| F1 | Giá tham khảo: 380.000 VND / 1 máy, đã gồm thuế. Đơn tối thiểu: 1 máy. Áp dụng từ 1 máy. Số lượng đối chiếu: 1 máy. Xác nhận số lượng trước khi đặt. | `40fc46d5-7154-4885-9667-187d6fc45629` |
| F2 | Phiếu bàn giao ghi mã đồng hồ. Chỉ kiểm tương thích với đầu dò được mang đến. | `51240527-83b4-47ae-a5d8-50ca621d53bf` |
| F3 | Hai phiếu thực hành đề cập việc đổi đầu dò khi sang ca. Mẫu tổng hợp giới hạn. | `c23c16d1-1880-4cbd-b4e0-963b3aefa47d` |

**Câu hỏi D0** — Trong lần mua gần nhất, Trưởng ca hiệu chuẩn đã so sánh Dịch vụ kiểm tra đồng hồ áp suất với phương án nào?

**Câu hỏi D1** — Ghi chú có đoạn “đổi đầu dò”. Ở lần gần nhất, người thao tác dùng đầu vào nào và dừng ở bước nào? Họ còn cần quan sát thao tác hay kiểm chứng điều gì trước khi quyết định?

**Hai giả thuyết để kiểm**

- Người mua có thể cần xem các bước thao tác. (F3, F2)
- Người mua có thể đã hiểu thao tác nhưng cần xác minh cấu hình tương thích. (F3, F2)

**Điều gì làm đổi quyết định?**

- Thao tác bị vướng với cấu hình đã xác minh → Soạn hướng dẫn theo thứ tự thao tác cho buổi demo.
- Đã hiểu thao tác nhưng chưa kiểm tương thích đầu vào → Đề nghị phép thử có kiểm soát với mẫu và cấu hình được phép; giữ mọi cam kết kết quả.
- Tín hiệu mâu thuẫn, thiếu phép hoặc thiếu điều kiện đối chiếu → HOLD.

Quyền đo: `approved_definition_only`. Contract revision 1, cửa sổ 18 ngày.
Quyền Content và xuất bản đều đóng.

## bin-divider

Manifest `808ff21b-730e-41e1-9594-56b1d85fd5d6`, digest `367a204aadc1c809935ea21d4e4e6332c6c2e6a513517a6ccda9b1f4594f0da3`. [Hai bản và diff từng trường](bin-divider.json)

| Handle | Điều kiện và wording đủ để editor dùng | Revision nguồn |
|---|---|---|
| F1 | Giá tham khảo: 215.000 VND / 1 hộp, đã gồm thuế. Đơn tối thiểu: 1 hộp. Áp dụng từ 1 hộp. Số lượng đối chiếu: 1 hộp. Xác nhận số lượng trước khi đặt. | `3b4cb491-3c9b-4428-8493-a4058ada25d0` |
| F2 | Hai phiếu hỏi giá còn thiếu kích thước ô. Mẫu tổng hợp giới hạn. | `cf78242c-7512-4e68-bb4b-7e44854c03a6` |
| F3 | Phiếu hỏi giá nhận kích thước ô và số hộp. Kích thước lắp đặt phải được bên mua xác nhận. | `638b3b64-bf13-4171-946e-a410e3f0ad7a` |

**Câu hỏi D0** — Trong lần mua gần nhất, Phụ trách mua hàng kho phụ tùng đã so sánh Bộ vách chia ô kho với phương án nào?

**Câu hỏi D1** — Ghi chú có đoạn “thiếu kích thước ô”. Trên phiếu gần nhất, thông tin nào đã có và ai giữ bước kế tiếp?

**Hai giả thuyết để kiểm**

- Người mua có thể thiếu đầu vào để hoàn tất yêu cầu. (F2, F3)
- Đầu vào có thể đã đủ, nhưng quyết định còn chờ người có quyền. (F2, F3)

**Điều gì làm đổi quyết định?**

- Thiếu đầu vào trên phiếu → Soạn ví dụ thu thập thông tin.
- Phiếu đủ nhưng chờ quyết định → Chuyển yêu cầu xác nhận cho người có quyền.
- Tín hiệu mâu thuẫn, thiếu phép hoặc thiếu điều kiện đối chiếu → HOLD.

Quyền đo: `no_approved_primary`. Chưa có primary được duyệt.
Quyền Content và xuất bản đều đóng.
