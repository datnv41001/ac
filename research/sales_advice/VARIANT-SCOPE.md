# AMC-SALES-VARIANT-SCOPE-01

1. **Task ID** · AMC-SALES-VARIANT-SCOPE-01.
2. **Bối cảnh** · Reviewer dùng được 4/8 lời đáp của parent trên hai sản phẩm tổng hợp. Bốn ca của một sản phẩm yêu cầu khách xác nhận lại biến thể đã nêu.
3. **Mục tiêu** · Sales trả ngay trường có nguồn, giao Catalog phân xử đúng thuộc tính cho đúng biến thể.
4. **Tham chiếu** · SALES-ADVICE/1, [candidate trước](SCOPED-FACTS.md) và biên nhận reviewer ngày 03/12/2026.
5. **Baseline** · research/amc-sales-scoped-facts tại `4d07268be9146cd658055ff46e3df89cce530a57`.
6. **Phạm vi** · Nhận diện tên sản phẩm đi với SKU, biến thể và thuộc tính được hỏi trong CLI Sales.
7. **Ngoài phạm vi** · WF-03, WF-06/1, registry, R1 và R2.
8. **Yêu cầu** · Ràng buộc SKU, nguồn hiện hành, toàn bộ biến thể và điều kiện. Hai giá trị mâu thuẫn phải về Catalog kèm từng tài liệu.
9. **Kỹ thuật** · Python 3.12.14 standard library, JSON stdin/stdout, schema giữ nguyên.
10. **Nghiệm thu DEV** · Trả đúng phần có căn cứ ở cả hai chiều mang vai/xách tay. Thiếu nguồn hoặc bất định thực sự phải hiện rõ.
11. **Test** · Ca tổng hợp mới, nhóm hồi quy Sales, đối chứng khác biến thể, thuộc tính, revision và quyền. Kiểm trực tiếp CLI.
12. **An toàn** · Tài liệu tổng hợp, tiến trình DEV cục bộ, chặn socket và tiến trình con. Không có giao dịch hoặc gửi phiếu thực.
13. **Tài liệu** · Cập nhật HANDOFF và điểm tiếp tục trong roadmap.
14. **Bằng chứng** · RED/GREEN, input và first return CLI, digest mã, SHA/tree, manifest và gói reviewer.
15. **Dừng và bàn giao** · Giữ kết quả âm. Nếu mất ràng buộc nguồn, giữ candidate ở nghiên cứu. Có thể trở về parent; reviewer dùng ca mới đánh giá độc lập.

## Kết quả DEV

Ở parent, bộ chọn coi cả chữ “bản” trong tên danh mục và chữ “bản” khách dùng để chọn biến thể là hai yêu cầu khác nhau. Candidate kiểm tên đối chiếu từ phạm vi nguồn, đọc trọn nhãn biến thể trước khi tra trường và giữ quyền, revision cùng qualifier trên từng lời đáp. Một mã linh kiện được so sánh nguyên dạng. Màu của vỏ hoặc bìa không được dùng để trả cho màu của quai. Có trường hợp câu tự do chưa nhận diện được vẫn cần làm rõ.

| Ca mới, dữ liệu bìa bản nhạc BIA-62 | Đầu ra từ CLI |
|---|---|
| Bản mang vai, nguồn còn lại thuộc bản xách tay | ANSWER · Kt-52 và màu đỏ san hô, chỉ cho quai dệt đi kèm. |
| Bản xách tay, nguồn còn lại thuộc bản mang vai | ANSWER · Gt-19 và màu lam nhạt của quai đi kèm. |
| Hai nguồn hiện hành cùng bản mang vai, chỉ hỏi mã | HOLD · Catalog nhận cả hai mã với từng phiếu, revision, vị trí và điều kiện trả lời lại. |
| Cùng xung đột, hỏi thêm màu quai | PARTIAL · Trả màu ngay; giữ hai mã trong phiếu nội bộ. [First return của CLI](VARIANT-SCOPE-DEV.json). |
| Xung đột thuộc bản xách tay, hỏi thêm màu quai | PARTIAL · Trả màu lam nhạt; Catalog nhận Gt-19 và Wv-2 của đúng bản. |
| Bản mang vai thiếu nguồn mã, bản xách tay có mã | PARTIAL · Chỉ trả màu đã xác nhận; đề nghị bổ sung phiếu mã của bản mang vai. |

Bộ RED đầu chạy 10 phương thức kiểm thử, ghi 12 assertion thất bại tính cả subtest. Suite cuối đạt 119/119 unittest Sales gồm 17 mới. Sáu ca DEV trên đi qua cùng CLI trên parent và candidate; ba ca DEV công khai cũ giữ nguyên byte stdout. Kiểm lệnh entry point bằng `python -I -S -B -X utf8 research/sales_advice/advice.py` với JSON qua stdin. Chạy nhóm mới bằng `python -I -S -B -X utf8 research/sales_advice/test_variant_scope.py`. Interpreter stdlib đã duyệt thiếu pytest nên chưa chạy suite toàn ứng dụng.

**Yêu cầu phản biện.** Tự soạn sản phẩm và tài liệu khác, đổi thứ tự từ hoặc vị trí của SKU. Đánh giá lời trả khách và phiếu Catalog trên cả hai chiều biến thể. Bao gồm một câu ghép có thuộc tính bộ phận được xác nhận, tình huống thiếu qualifier, và đối chứng cùng câu nhưng không có xung đột thực. Kết quả DEV chưa đo năng suất Sales thực tế.
