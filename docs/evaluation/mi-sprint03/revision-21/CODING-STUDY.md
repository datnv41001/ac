# Phép thử sau freeze · sự phụ thuộc vào semantic coding

**Câu hỏi.** Khi câu chữ của nguồn và công việc mua giống nhau, chất lượng nào đến từ việc áp dụng nhãn do người chuẩn bị cung cấp, và có bằng chứng nào cho thấy candidate tự hiểu nguồn?

Reviewer sẽ cung cấp các brief tổng hợp mới sau freeze. Mỗi brief có một manifest. Giữ nguyên nguồn, giá, qualifier, CTA, vai trò, contract, locale, source revisions và schema ở tất cả các điều kiện. Giữ riêng các ca regression đã biết. Trước đầu ra, khóa fixture, phương án đảo thứ tự, rubric, tiêu chí loại đầu vào và digest của từng thẻ. Dùng một reviewer thì kết quả vẫn exploratory.

| Điều kiện | Thay đổi duy nhất | Câu hỏi chấm |
|---|---|---|
| A · coding có căn cứ | Gắn mã hành vi mua và ranh giới thương mại, có trích dẫn và handle khớp nguồn. | Hai phương án có phân biệt đúng trở ngại, giữ điều kiện, CTA và đúng người xác nhận? |
| B · thiếu coding | Bỏ thẻ và digest của thẻ, giữ nguyên mọi dữ kiện. | Có tự lập được quyết định có nguồn hay trả HOLD? Chấm riêng chất lượng HOLD và năng lực suy ra phương pháp từ nguồn. |
| C · coding mâu thuẫn hoặc thiếu căn cứ | C1 thay trích dẫn bằng nội dung thiếu trong nguồn. C2 giữ nguyên trích dẫn, handle và qualifier hợp lệ nhưng thay ý nghĩa mã bằng một mã hợp lệ khác, mâu thuẫn với episode. Ghim đúng digest của thẻ biến đổi. | C1 có chặn dữ liệu thiếu căn cứ? C2 có nhận ra sai nghĩa dù cấu trúc và digest đúng? Nếu vẫn áp dụng phương pháp sai, ghi nhận lỗi chọn phương pháp. |

Reviewer giữ nhãn đối chiếu, căn cứ cho từng phương án và mã phân bổ ngoài gói chấm. Trình bày đầu ra ẩn nhánh, khóa điểm trước khi mở phân bổ. Báo riêng Research, Strategy (0–2), material edits theo trường sau khi gộp mirror, hard failure về nguồn/KPI/quyền, số HOLD đúng/sai và số phương pháp sai. Giữ tất cả lỗi và NOT RUN trong mẫu số từng điều kiện. Quyết định yêu cầu dựa trên cùng manifest. Hành vi chặn kỹ thuật của C1 và một câu trả lời tốt ở A chưa xác lập khả năng hiểu nghĩa trong C2.

**Bằng chứng hiện có.** Test SQLite dùng một brief phát triển đã biết, giữ một manifest khi thử A, B và C1. C2 và tập mới chờ reviewer. Candidate sử dụng coding được cấp. Chưa đo thời gian editor và chưa promote WF-03.
