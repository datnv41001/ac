# AMC · Quy chuẩn trải nghiệm và nhận diện

Áp dụng cho web app **AI Marketing & Sales Company** từ MS178. Làm theo [hướng dẫn phong cách](AMC-STYLE-GUIDE.md) trước tiên. Đọc cùng [hệ thống hiện hành](AMC-DESIGN-SYSTEM.md), [nghiệm thu](UI_ACCEPTANCE.md) và [quy chế](AMC-AUTO-DEV-INSTRUCTIONS.md) trước mỗi thay đổi giao diện. Mục 0 của [sổ điều hành](AMC-AUTO-DEV-LEDGER.md) vẫn chọn việc tiếp theo.

## Phạm vi và quyết định

- **Đã xác nhận** · Chủ dự án yêu cầu một sản phẩm chuyên nghiệp, có bản sắc, thay bộ xanh đậm, bạc hà và tím. Giữ hệ thống quyền, luồng xác minh và quy trình phê duyệt. Dữ liệu lab phải được nhận biết rõ.
- **Đã áp dụng** · Tên đầy đủ gồm Marketing và Sales, giữ chữ AMC và ba nét của biểu tượng, nay là ba cánh mềm. Từ ngày 31/12/2026, theo yêu cầu trực tiếp của chủ dự án, phong cách «Trời quang» thay bảng đỏ son, than và ngà: xanh bầu trời chủ đạo, vàng nắng nhấn rất ít, hình khối cánh hoa, có chiều sâu. Bông hoa và mặt trời trên mảng trời là hình nhận diện, không biểu diễn kết quả kinh doanh. Cách làm từng thành phần ở [hướng dẫn phong cách](AMC-STYLE-GUIDE.md).
- **Giả định cần kiểm chứng** · Nhân viên agency và đội nội bộ thường lập kế hoạch trên máy tính, quản lý có thể xét nhanh trên điện thoại. Cách phân cấp và màu cụ thể là lựa chọn của đội thiết kế, chưa thử với người dùng thật.
- **Còn mở** · Đo nhận biết thương hiệu khi che logo, độ dễ hiểu cho người mới, kiểm thử công nghệ hỗ trợ, thiết bị thật và các màn hình ngoài mẫu. Không tự đổi bảng màu ở lượt kế tiếp. Thay đổi chung phải nêu lý do và tác động, cập nhật chuẩn và bằng chứng.

## Thứ tự ưu tiên

1. **Chính xác** · Tên chiến dịch, kỳ, nguồn và đơn vị đặt gần số. Không có dữ liệu dùng dấu gạch dài kèm giải thích. Giá trị 0 phải đọc được.
2. **Đáng tin cậy** · Ghi rõ ai được làm, bước không thể đảo ngược và cách kiểm lại. Không báo thành công trước phản hồi máy chủ.
3. **Dễ theo dõi** · Một nhiệm vụ chính trên mỗi cụm. Màn hình làm việc ưu tiên số liệu và hành động, thông tin phụ mở khi cần. Người mới được chỉ đường, người dùng thường xuyên có thể dùng bàn phím.
4. **Nhất quán** · Ba nét nghiêng, đường tiến trình có nhãn, số thẳng hàng và khoảng cách cùng hệ. Không dùng hình trang trí thay dữ liệu, không dùng hiệu ứng sáng chói, huy hiệu tràn lan hay chuyển động vô cớ.

## Tối giản cho người điều hành

- Ưu tiên tự động hóa. Mỗi lần mở màn hình phải đọc được ngay kết quả chính, ngoại lệ và việc cần quyết định. Đưa doanh thu ròng, kỳ, chi phí và chênh lệch vào đúng phạm vi quyền. Chỉ hiển thị con số có nguồn. Không mở rộng quyền vì mục đích trình bày.
- Các con số dẫn đến nguồn. Đặt lý do, phép tính, chi tiết kỹ thuật, nhật ký và gợi ý phụ sau thao tác mở rõ tên. Không hiện cả đăng ký và đăng nhập cùng lúc. Tránh dòng mô tả lặp tiêu đề hoặc nút. Thu gọn khối trống khi không làm nhảy vị trí thao tác.
- Không cất cảnh báo, hạn duyệt, dữ liệu còn thiếu, nhãn mô phỏng hay hệ quả không thể hoàn tác. Không che công việc đang chờ trong phần giải thích. Người duyệt có thể kiểm tra số, nguồn và phạm vi trước khi xác nhận.

## Quy ước triển khai

Dùng [design-system.css](../app/static/design-system.css) cho bảng màu gốc, [workspace-focus.css](../app/static/workspace-focus.css) cho bố cục và kích thước dùng chung, [amc-brand.css](../app/static/amc-brand.css) cho lớp nhận diện luôn nạp cuối. [campaign-engine.css](../app/static/campaign-engine.css) chỉ định kiểu theo nghiệp vụ. Không tạo bảng màu song song trong từng module. Không đổi stylesheet của sản phẩm xuất cho khách. Tiếp tục dùng HTML, CSS, JavaScript hiện có, SVG nội bộ và API có xác thực.

| Vai trò | Sáng | Tối |
|---|---|---|
| Nền và giấy | `--canvas #f4f9fe`, `--paper #fff` | `#071521`, `#0f2334` |
| Chữ và chữ phụ | `--ink #0b2239`, `--muted #435e78` | `#f2f8ff`, `#b4cbe0` |
| Nút chính | `--accent #0068c9`, chữ trắng | `#7cc4ff`, chữ `#00284d` |
| Xanh trời, nền nhạt, chữ trên nền nhạt | `#2ea8ff`, `#e3f2ff`, `#004f96` | `#4db5ff`, `#123f63`, `#b5deff` |
| Vàng nắng cho bước nên làm tiếp | `--signal #ffc52e`, chữ `#33240a` | Như bản sáng |
| Trường, focus | `--input-border #6f8ba5`, `--focus #0068c9` | `#7f9db8`, `#b5deff` |
| Phản hồi | `--danger` lỗi, `--warn` cần kiểm tra, `--chart-done` hoàn tất | Dùng biến theo theme, luôn có chữ |

- **Chữ** · Be Vietnam Pro lưu trong sản phẩm, rồi Inter, Segoe UI, system-ui. Nền 16 px, chiều cao dòng 1,5. Tiêu đề theo độ rộng, số VND dùng định dạng Việt Nam, cho phép xuống dòng. Không thêm font từ mạng.
- **Nhịp** · `--amc-space-1/2/3/4/6` theo 4, 8, 12, 16 và 24 px khi cỡ gốc 16 px. Bo `--amc-radius` 20 px trong cụm, `--amc-radius-inner` 14 px ở chi tiết, `--radius` 24 px ở thẻ. Bóng theo ba mức `--lift-1`, `--lift-2`, `--lift-hero`. Giữ lớp màn che 11, ngăn kéo cao hơn, popover gốc ở lớp trên của trình duyệt. Không đặt lớp che focus.
- **Hành động** · Dùng button, form, label, details, summary và select gốc. Nút chính nền đặc, nút phụ viền. `--amc-control` theo vùng chạm 44 px. Focus nhìn thấy, dùng `--amc-focus` 3 px ở biểu mẫu mới. `--amc-motion` 200 ms cho phản hồi nhỏ, về 0 khi giảm chuyển động.
- **Bố cục** · Cụm tài khoản một cột dưới 48 rem. Lưới nghiệp vụ thu theo nội dung, thanh điều hướng đổi thành ngăn kéo trên màn hình nhỏ. Không che tràn ngang để lách kiểm thử. Bảng cần hai chiều phải có vùng cuộn có nhãn và sử dụng được bằng bàn phím.
- **Giọng văn** · Viết tiếng Việt, động từ cụ thể như “Đọc lại dự báo”. Khi sai, chỉ ra trường và cách sửa. Không hứa kết quả, tự đoán quyền hoặc đưa dữ liệu khách vào minh họa.

## Hành trình và an toàn

Mỗi màn hình chỉ hiển thị dữ liệu được cấp quyền. Tách chế độ chờ, rỗng, có dữ liệu, lỗi và mất quyền. Kiểm hover, focus, đã chọn, vô hiệu, lỗi trường, phản hồi chậm và thử lại khi có liên quan. Đổi phạm vi phải xóa dữ liệu cũ và bỏ phản hồi đến muộn. Khi có bộ lọc, cho biết đang lọc gì và cách bỏ lọc. Giữ ngữ cảnh khi quay lại nếu không làm lộ dữ liệu.

Biểu mẫu phải có nhãn, hỗ trợ bàn phím và báo lỗi gần trường. Cảnh báo trước khi bỏ thay đổi, khóa lúc gửi, thử lại cùng mã khi chưa rõ kết quả. Không lưu mật khẩu hoặc dữ liệu tài chính ở nơi trình duyệt dùng chung. Máy chủ quyết định quyền và thời hạn. Không bật theo dõi bên thứ ba.

Trước bàn giao, mở bản chạy thật bằng dữ liệu được phép, thử đường thành công và thất bại, xem ảnh sáng tối, thử bàn phím và thu phóng. So với [ma trận](UI_ACCEPTANCE.md). Ghi cả lỗi, phần chưa kiểm và rủi ro. Nếu luồng chính hỏng, gửi trùng, mất dữ liệu, sai số, lộ quyền hoặc kẹt điều hướng, chặn phát hành kể cả khi điểm hình thức cao.

## MS179 · Điều hướng và bảng số liệu

- Khung làm việc dùng chung tiêu đề, khoảng đệm và nhóm điều hướng. Đặt brief và bản giao cạnh phê duyệt. Nếu chỉ có một trạng thái, dùng số đếm và chú thích, bỏ thanh tỷ lệ phủ kín.
- Cắt câu lặp, giữ cảnh báo tài chính, quyền của khách, đồng ý và giới hạn mô phỏng. Thông tin tra cứu dài có tiêu đề mở bằng bàn phím. Không tự động giấu nút, biểu mẫu, thông báo lỗi hoặc công việc cần quyết định.
- Nút **Đến mục trong trang** dành cho nhân viên ở Chiến dịch, Hồ sơ doanh nghiệp và Phạm vi công việc. Chỉ lấy các mục đang hiển thị, theo thứ tự trang. Chuyển tiêu điểm đến tiêu đề hoặc dòng mở báo cáo, không tự mở, tải dữ liệu, đổi chiến dịch hoặc gửi lệnh. Kiểm bằng bàn phím, cảm ứng và khi đổi quyền.
- [Lịch sử dự báo](V2-M06-FORECAST.md) thu gọn mặc định. Chỉ truy vấn khi người có quyền mở mục, bỏ dữ liệu và hủy lượt đọc cũ khi đổi kỳ. Xác minh chiến dịch, tháng liên tiếp, phiên bản, trạng thái và chênh lệch. Bảng có chú thích, tiêu đề cột và hàng. Màn hình hẹp xếp mỗi kỳ thành cụm có nhãn. Căn cứ và thời điểm được mở riêng. Số thiếu, số 0 và số âm có cách đọc riêng.

## MS180 · Đọc nhanh và tìm trong trang

- **Chủ doanh nghiệp**. Gộp cảnh báo khi cùng một nhóm chiến dịch thiếu cả bốn chỉ số. Nếu hai nhóm có số lượng bằng nhau nhưng thành viên khác nhau, giữ cảnh báo riêng. Để nguồn và phạm vi ở từng chỉ số. Hiển thị hai cột từ 320 px trên điện thoại.
- **Đến mục trong trang**. Khi có hơn bốn mục, cho tìm theo cụm từ không phân biệt dấu và chữ hoa. Chỉ tìm trong các mục đang được phép xem. Nhấn Enter khi có một kết quả, Esc để đóng. Không lưu hay gửi cụm tìm kiếm.
- **Đối soát doanh thu**. Đặt tổng chênh lệch ròng, tổng sai lệch tuyệt đối và tháng lệch nhất trên bảng khi người dùng mở lịch sử. Giữ dấu tiền và vạch 0 để đọc được cả khi không phân biệt màu. Không gắn thanh so sánh cho tháng tạm tính hoặc thiếu số liệu. Không làm nổi bật một tháng khi tất cả khớp. [Quy tắc tính](V2-M06-FORECAST.md).

## MS181 · Từ tổng đến nguồn

Trên màn hình chủ, cho phép chọn cả dòng quyết định hoặc rủi ro để đến nguồn. Không duyệt qua thao tác điều hướng. Gộp các chiến dịch chưa có gì để xem vào một mục thu gọn khi có ít nhất hai chiến dịch như vậy. Luôn giữ số 0, hạn mức, công việc đã xong hay điều chỉnh liên quan.

Trong lịch sử dự báo, dùng chính số chênh lệch làm nút khi đủ điều kiện đối chiếu. Mỗi lần chỉ mở một tháng. Mặc định hiện loại khoản, số tiền có dấu, chênh lệch lũy kế và nhãn ghi muộn. Chọn từng khoản để xem thời gian, mã đơn và chứng từ. Khi dữ liệu thay đổi giữa các trang, bỏ phần cũ trước khi yêu cầu đọc lại. Trả tiêu điểm cho số đã chọn khi đóng.

## MS182 · Chi tiết theo yêu cầu

Mở nguồn từ số chính và dấu mũi tên trên mỗi thẻ. Giữ cảnh báo thiếu dữ liệu khi duyệt bằng bàn phím. Trong bút toán, mỗi lần mở một đơn. Chỉ hiện tháng có biến động, ròng, lũy kế và ngoại lệ. Mở tháng để kiểm các thành phần. Dùng điều khiển gốc và trạng thái mở rõ ràng theo [W3C APG](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/).

## MS183 · Ưu tiên khoản giảm lớn

Chỉ hiện tóm tắt khi có đơn giảm ròng. Mở tối đa ba dòng rồi đối chiếu ngay tại chỗ. Giữ đủ mã đơn cho công nghệ hỗ trợ. Trên màn hình chủ, các việc liền nhau cùng chiến dịch dùng chung tiêu đề. Tách các mục thanh toán và giữ nguyên thứ tự ưu tiên.

## MS184 · Một dòng điều chỉnh ròng

Trong bút toán tháng, mặc định chỉ hiện tổng điều chỉnh khi có phát sinh ngoài bán hàng. Mở bằng chạm, Space hoặc Enter. Tách tiền bán khỏi các dòng điều chỉnh bằng đường kẻ. Giữ dấu, số tiền và số lần, ẩn dòng không phát sinh.

## MS185 · So sánh theo tháng

Thu gọn thành một dòng có tháng đối chiếu và mức thay đổi điều chỉnh ròng. Mở khi cần xem chi tiết. Ưu tiên độ lớn thay đổi, giữ dấu và nhãn ngay cả khi hai khoản bù trừ. Thanh so sánh dùng chung trục giữa, âm sang trái và dương sang phải. Ẩn thanh khi mọi thay đổi đều bằng 0.
