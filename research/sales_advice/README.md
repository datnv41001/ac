# AMC-SALES-ADVICE-01

Bản nghiên cứu cục bộ tạo nháp tư vấn Sales bằng quy tắc tất định. Đầu vào là câu hỏi và các trường dữ kiện sản phẩm trong SALES-ADVICE/1. Đầu ra gồm lời đáp, từng claim và nguồn, phép tính, phần còn thiếu và hành động tiếp theo. Mã ca chỉ được chép vào kết quả để nối receipt.

## Sử dụng

Hàm thuần `advise(data)` trong `advice.py` nhận và trả về một đối tượng JSON. CLI đọc một đối tượng UTF-8 từ stdin, ghi một đối tượng UTF-8 vào stdout và kết thúc. Đầu vào sai cấu trúc hoặc sai digest trả exit 2. Với đầu vào hợp lệ nhưng thiếu căn cứ, xem `decision`, `missing` và `next_actions`.

```text
python -I -S -B -X utf8 research/sales_advice/advice.py
python -I -S -B -X utf8 research/sales_advice/test_advice.py
```

Đã chọn CPython 3.12.14 và thư viện chuẩn. Entry point chỉ đọc stdin và ghi stdout/stderr. Unit test sử dụng fixture tổng hợp. Ba DEV chính thức được cấp riêng cho từng tiến trình. Phiếu truy vết, stdout và kết quả kiểm tra đi cùng bộ evidence ngoài checkout.

## Tám tầng nghiệp vụ

| Tầng | Hành vi có thể kiểm tra |
|---|---|
| Đọc dữ kiện | Kiểm schema, trạng thái, danh tính nguồn, digest JSON chuẩn hóa và sự xuất hiện của giá trị trong trích đoạn. |
| SKU, đơn vị, điều kiện | Đối chiếu mã nguyên vẹn, phạm vi và biến thể. Phân biệt đơn vị vật lý với đơn vị bán. Chọn mẫu số từ câu hỏi và phiếu nguồn. |
| Thiếu hoặc xung đột | Loại nguồn hết hiệu lực. Kiểm các đường tính cùng đại lượng. Chuyển chủ danh mục khi số liệu hoặc điều kiện chưa thống nhất. |
| Nhu cầu khách | Tách các phần câu hỏi và chọn thông số có liên quan. Số liệu đóng gói có thể trả lời độc lập với câu hỏi về tồn kho. |
| Kịch bản tư vấn | Trích dữ kiện, quy đổi bằng Decimal, nhân qua quy cách đóng gói và tính diện tích danh nghĩa khi có đủ tiền đề hình học. |
| HOLD và chuyển việc | Tách phần trả lời được, phần cần xác minh và điều kiện để tiếp tục. Phân vai khách, Sales, chủ danh mục và phụ trách kỹ thuật. |
| Truy vết | Claim nối source_id với bản ghi có revision, digest và locator. Claim suy ra lưu giá trị gốc, đơn vị, công thức, kết quả và qualifier. |
| Biên tập và QA | Editor đọc customer_reply cùng từng claim. Rubric công khai có sáu tiêu chí cho bản nháp. Chất lượng và khả năng dùng ngay trên ca mới do reviewer đánh giá. |

Nguyên tắc nghiệp vụ lấy từ Knowledge (dữ kiện và điều kiện), Catalog Identity (SKU và biến thể), ICP/Positioning (câu hỏi và hành động tiếp theo) và Evidence Review (nguồn của từng claim). Các lớp ứng dụng không nằm trong chuỗi import của candidate.

## Giới hạn đã biết

Revision nghiên cứu về số đo kiểm vật được đo trước khi sử dụng dữ kiện. Đối tượng được khai báo trên field, scope hoặc excerpt có thể là sản phẩm, kiện đóng gói, phần hàng tịnh hoặc bao bì rỗng. Câu hỏi mơ hồ được chuyển lại khách; trường còn thiếu hoặc hồ sơ không thống nhất được chuyển chủ danh mục. Giới hạn còn lại gồm tên sản phẩm vốn là hộp/bao bì và mô tả phủ định hoặc nhiều đối tượng trong cùng một câu tự do. Các nhãn này là cách diễn giải cục bộ của candidate; một ontology cho mọi ngành vẫn chưa được kiểm định.

Giữ chỉ đạo nghiên cứu và tự kiểm cho toàn bộ charter ở [ma trận 24 workflow](WORKFLOWS.md). Các quyết định tái sử dụng và mức độ truy cập thực tế của từng nguồn được ghi trong [sổ nghiên cứu](SOURCE-NOTES.md).

- Bộ phân tích nhận một số cách hỏi tiếng Việt. Câu hỏi ghép ngầm, phạm vi tự do, ngoại lệ viết trong văn xuôi và từ đồng nghĩa mới cần đánh giá riêng. Từ khóa hoặc một trích đoạn khớp không tự xác lập nghĩa của toàn bộ tài liệu.
- Định danh mặc định theo SKU duy nhất khi khách không ghi mã. Hồ sơ nhiều phạm vi cần điều kiện chọn rõ. Tên đơn vị đếm phải nối được bằng một quan hệ đóng gói có nguồn. Câu hỏi tổng cho nhiều kiện, quan hệ qua nhiều tầng bao bì hoặc cam kết diện tích thi công chuyển sang xác minh.
- Quy cách hình chữ nhật cần căn cứ hình dạng, hai chiều dài rộng và đơn vị tương thích. Tính theo thùng cần thêm quan hệ với đơn vị thành phẩm. So sánh ngưỡng kỹ thuật và xác nhận chứng nhận theo cấu hình thuộc trách nhiệm người phụ trách kỹ thuật.
- Phạm vi chính sách được nhận diện bằng bốn quy tắc và authority trong bộ DEV đã duyệt. Chính sách mới dẫn đến HOLD. Việc kiểm digest chứng minh tính toàn vẹn đối với dữ liệu đã cung cấp; quyền của người phát hành nguồn ngoài thực tế cần xác nhận riêng.
- Tiêu chí sử dụng bởi nhân viên, thời gian tiết kiệm và business acceptance chờ dữ liệu thực. Không có hoạt động thực thi giao dịch hoặc ghi vào ứng dụng.
