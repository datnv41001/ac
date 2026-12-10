# AMC-SALES-FIELD-PAIR-01

1. **Task ID** · AMC-SALES-FIELD-PAIR-01.
2. **Bối cảnh** · Reviewer dùng ngay 8/12 lời đáp ở d0a037d4. Cả bốn câu hỏi đổi cách diễn đạt đều HOLD thừa.
3. **Mục tiêu** · Nhân viên Sales trả ngay thông tin có phiếu, chỉ chuyển phần xung đột cho Catalog.
4. **Tham chiếu** · SALES-ADVICE/1, [VARIANT-SCOPE](VARIANT-SCOPE.md) và receipt reviewer ngày 03/12.
5. **Baseline** · research/amc-sales-variant-scope, `d0a037d46096174682089f89b42e02e9b8723e8d`.
6. **Phạm vi** · Lời hỏi có hai trường, một SKU và một biến thể. Thử riêng thứ tự trường, vị trí SKU và cách ghép câu.
7. **Ngoài phạm vi** · R1, R2, runtime WF-03/WF-06/1 và dữ liệu thật.
8. **Chức năng** · Hai mã khác biến thể vẫn trả đúng mã. Khi mã tranh chấp, chỉ chuyển hai giá trị, đúng nguồn, revision, vị trí và điều kiện chốt cho Catalog.
9. **Ràng buộc** · Python 3.12.14 stdlib; giữ CLI, schema, quyền và quy tắc kiểm nguồn.
10. **Tiêu chí** · Cùng dữ kiện thì cùng claim, qualifier và hành động qua mọi tổ hợp DEV. Không mượn màu của bộ phận khác.
11. **Kiểm thử** · RED trước sửa, ma trận có đối chứng, ca thiếu dữ kiện, mơ hồ, mất quyền, hồi quy Sales và so sánh CLI trên parent.
12. **An toàn** · Tiến trình DEV cục bộ, dữ liệu tổng hợp, chặn socket và tiến trình con. Không tạo giao dịch.
13. **Tài liệu** · HANDOFF, roadmap và biên nhận DEV.
14. **Bằng chứng** · First return, input, so sánh từng yếu tố, SHA/tree, manifest và gói reviewer.
15. **Dừng và bàn giao** · Bảo toàn sai lệch; quay về parent nếu cần. Reviewer dùng dữ kiện mới và quyết định mức dùng được.

## Đối chứng DEV trên CLI

Sản phẩm tổng hợp KIT-83 có hai biến thể. Mỗi tổ hợp cách hỏi chạy trên bốn hồ sơ (mang vai/xách tay × mã rõ/mã mâu thuẫn). Trong một hồ sơ, byte của dữ liệu nguồn và chính sách giữ nguyên. Phép kiểm đọc mã, màu, qualifier, nguồn, vai trò và điều kiện chốt. Chọn đúng nhãn chỉ là một tiêu chí.

| Thay đổi so với câu gốc | Parent đạt | Candidate đạt |
|---|---:|---:|
| Câu gốc | 4/4 | 4/4 |
| Chỉ đảo thứ tự mã và màu | 4/4 | 4/4 |
| Chỉ dời cụm tên sản phẩm và SKU về sau trường thứ hai | 0/4 | 4/4 |
| Chỉ đổi hai câu hỏi trực tiếp thành danh sách có câu hỏi chung | 0/4 | 4/4 |
| Bốn tổ hợp đổi đồng thời từ hai yếu tố trở lên | 0/16 | 16/16 |
| Tổng | 8/32 | 32/32 |

Candidate trả ANSWER ở cả 16 ca đủ nguồn. 16 ca chỉ có mã khay tranh chấp đều trả PARTIAL, có màu lót và qualifier đúng biến thể. [First return bản xách tay](FIELD-PAIR-DEV.json). Đoạn giới thiệu và câu hỏi quy chiếu được xử lý ở bước nhận diện trường; quyền, hiệu lực phiếu, phạm vi SKU, kiểm quote và quyết định của Catalog tiếp tục dùng logic hiện có. Một câu hỏi về giá nối tiếp vẫn giao cho Sales.

RED ban đầu có 26 assertion thất bại gồm các subtest. Nhóm kiểm cuối đạt 131/131 unittest Sales, trong đó 12 phương thức kiểm mới bao gồm ma trận. Ba ca DEV công khai ban đầu giữ nguyên byte stdout. Có thể chạy nhóm mới bằng `python -I -S -B -X utf8 research/sales_advice/test_field_pair.py`. CLI vẫn nhận JSON qua stdin ở `research/sales_advice/advice.py`. Bộ pytest toàn ứng dụng chưa chạy được do interpreter stdlib thiếu pytest.

**Phạm vi kết luận.** Đây là fixture DEV của maintainer trên một sản phẩm. Các biến thể lời nói ngoài cấu trúc đã thử có thể vẫn cần làm rõ. Chưa đo mức dùng ngay ở dữ liệu độc lập, thời gian tiết kiệm hoặc sử dụng của nhân viên thật.

**Reviewer kiểm tiếp.** Tạo sản phẩm và cách hỏi khác; thay từng yếu tố trong khi giữ byte nguồn và chính sách. Kiểm khả năng bỏ đúng phần nhắc lại, giữ nội dung của yêu cầu mới, chống lấy màu của bộ phận khác, và chỉ chuyển cho Catalog phần thật sự có xung đột.
