# AMC · Hướng dẫn phong cách «Trời quang»

Đọc trang này trước khi thêm hoặc sửa bất kỳ phần nào người dùng nhìn thấy. Chủ dự án chốt phong cách ngày 31/12/2026: xanh bầu trời làm chủ đạo, mềm mại, có chiều sâu, không màu mè. Phép thử [test_interface_style.py](../tests/test_interface_style.py) giữ các quy tắc dưới đây và chỉ ra chỗ sai kèm cách sửa.

## Làm màn hoặc khối mới trong ba bước

1. Đặt khối ngay trong `#workspace` ở [index.html](../app/static/index.html), theo đúng khuôn này. Khối tự có thẻ trắng bo cong, bóng, khoảng cách và dấu cánh hoa trước tiêu đề.

```html
<section id="price-desk" data-screen="quotes" class="panel" aria-labelledby="price-title" hidden>
  <h2 id="price-title">Bảng giá theo mùa</h2>
  <p class="work-intro">Một câu nói rõ màn này giúp việc gì.</p>
  <details id="price-new"><summary>Lập bảng giá mới</summary><form id="price-form"></form></details>
  <p id="price-notice" role="status" aria-live="polite"></p>
  <div id="price-list"></div>
</section>
```

2. Dùng thành phần có sẵn ở bảng bên dưới. Chỉ viết CSS riêng cho cách xếp chỗ (`display`, `grid`, `gap`), không cho màu, chữ, bo góc hay bóng.
3. Nếu cần tệp CSS mới, nối nó trong `index.html` **phía trên** `amc-brand.css`. Tệp đó luôn đứng cuối.

Mục mới trên thanh điều hướng chép nguyên một dòng `.nav` có sẵn, gồm biểu tượng từ `interface-icons.svg` và một `<span>` tên. Đặt mục vào đúng nhóm: nhìn chung, làm marketing, chăm khách, hợp đồng và tiền, hệ thống.

## Thành phần có sẵn

| Cần gì | Viết gì | Tự có |
|---|---|---|
| Hành động chính, mỗi khối một nút | `<button>` | Xanh trời, chữ trắng, bo tròn |
| Hành động phụ | `<button class="secondary">` | Nền trắng, viền nhạt |
| Đọc lại, thử lại, kiểm tra lại | `<button id="…-reload" class="secondary">`, nút tạo bằng JS cũng thêm lớp `secondary` | Luôn là nút phụ |
| Mở biểu mẫu tạo mới | `<details id="…-new"><summary>Lập …</summary>` | Viên xanh nhạt có dấu cộng |
| Xem thêm chi tiết | `<details><summary>…` | Mũi tên xanh |
| Trạng thái | `<span class="state-chip">`, cần chú ý thêm `data-tone="attention"` | Viên xanh nhạt hoặc vàng nhạt |
| Con số chính | `<div class="metric"><span>Tên</span><strong>Số</strong></div>` | Cỡ chữ và số thẳng hàng |
| Danh sách | `<div class="item">` | Khoảng cách, đường ngăn nhạt |
| Phần của một màn | `role="tablist"` và `role="tab"` | Dải tab mềm |
| Chưa có dữ liệu | `<p class="empty">Chưa có … Lập ở …` | Chữ phụ, nói luôn bước tiếp theo |

## Màu

Mọi màu nằm ở đầu [design-system.css](../app/static/design-system.css), có đủ bản sáng và tối. Trong tệp khác chỉ viết `var(--tên)`, không viết mã màu.

| Vai trò | Biến |
|---|---|
| Nền trang, thẻ, lớp trong thẻ | `--canvas`, `--paper`, `--layer` |
| Chữ, chữ phụ, đường ngăn, viền ô nhập | `--ink`, `--muted`, `--border`, `--input-border` |
| Hành động và liên kết | `--accent`, `--accent-hover`, `--on-accent` |
| Xanh trời: hình khối, nền nhạt, chữ trên nền nhạt | `--sky`, `--sky-soft`, `--sky-deep` |
| Vàng nắng: bước nên làm tiếp hoặc việc cần xem | `--sun`, `--sun-soft`, `--sun-deep` |
| Cảnh báo, lỗi, hoàn tất | `--warn`, `--danger`, `--chart-done` |

- Xanh trời là màu thương hiệu duy nhất. Vàng nắng dùng nhiều nhất một chỗ trong tầm nhìn. Không thêm màu thương hiệu thứ ba, không cho mỗi khu vực một màu riêng.
- Xanh lá, cam và đỏ chỉ để nói trạng thái, luôn đi kèm chữ.
- Chữ đậm trên nền nhạt cùng họ: `--sky-deep` trên `--sky-soft`. Tương phản tối thiểu 4,5:1.

## Hình khối, chữ, chuyển động

- **Cánh hoa.** Ba góc tròn và một góc dưới trái nhỏ: `--petal` cho khối, `--petal-small` cho chi tiết. Khối trong thẻ dùng `--amc-radius`, chi tiết nhỏ dùng `--amc-radius-inner`. Nút và nhãn trạng thái bo tròn hẳn.
- **Chiều sâu.** `--lift-1` cho thẻ, `--lift-2` cho khối của màn và cửa sổ nổi, `--lift-hero` chỉ cho mảng trời. Không lồng bóng trong bóng.
- **Mảng trời.** Mỗi màn có nhiều nhất một. Hiện dùng ở Tổng quan, Chủ doanh nghiệp và trang đăng nhập. Bông hoa và mặt trời (`amc-petals.svg`) chỉ xuất hiện trong mảng trời, không nằm dưới chữ.
- **Chữ.** Be Vietnam Pro qua `var(--font)`, ba độ đậm 400, 600 và 700. Tiêu đề viết như câu bình thường, không viết hoa toàn bộ.
- **Khoảng cách.** `--amc-space-1` đến `--amc-space-6`. Thà để trống còn hơn thêm đường kẻ.
- **Mục đang chọn.** Nền `--sky-soft`, chữ `--sky-deep`, không viền. `outline` chỉ dành cho bàn phím.
- **Hộp báo.** Có nền `--warn-bg` hoặc `--danger-bg` thì có `border-radius:var(--amc-radius-inner)`.
- **Dòng thông báo.** Đặt id kết thúc bằng `-notice`: lúc chưa có chữ nó không chiếm chỗ.
- **Mã JS.** Chỉ đặt lớp hoặc `data-…`; màu, viền, chữ và bóng viết trong tệp CSS.
- **Chuyển động.** `--amc-motion` với `--ease`, chỉ khi người dùng chạm vào. Tắt hẳn khi máy yêu cầu giảm chuyển động.

## Trước khi lưu

```
python -m pytest -q tests/test_interface_style.py
```

Rồi mở màn vừa làm ở 1440, 820 và 390 px, sáng và tối, đi hết bằng bàn phím. Nếu phép thử báo sai, sửa màn cho đúng phong cách, không nới con số trong phép thử. Đổi chính phong cách là việc của chủ dự án.
