# AMC-SALES-MARK-AUTHORITY-01

1. **Task ID** · AMC-SALES-MARK-AUTHORITY-01.
2. **Bối cảnh** · MH-73 đạt 8/20 toàn ca trên parent. Hai số đang đình chỉ đã lọt vào lời khách. Hai số có căn cứ bị giữ vì ghi chú thuộc vạch khác.
3. **Mục tiêu** · Sales trả phần còn hiệu lực ngay. Catalog nhận đủ vị trí hồ sơ, vấn đề cần xác minh và điều kiện trả lời.
4. **Căn cứ** · Contract Sales Advice/1, yêu cầu PO, báo cáo reviewer MH-73 SHA-256 `2ffcc6f176507389302f67d090eba74870cae79b0340bf86e5238a063e44ffbb`.
5. **Baseline** · datnv41001/ac, research/amc-sales-measurement-mark, `2e0c7b667a7c8cfc546a1697cc9a1f3fefb9b89f`.
6. **Phạm vi** · Đọc số đo dung tích theo vạch và ghi chú hiệu lực trên phiếu hiện hành cùng sản phẩm, biến thể, cấu hình.
7. **Ngoài phạm vi** · Runtime phát hành, holdout lịch sử, dữ liệu thật, sửa rubric.
8. **Yêu cầu** · Xét cả mệnh đề sau trước khi trích số. Chuyển đúng phiếu gốc và ghi chú khi cần đối soát. Giữ trường độc lập.
9. **Kỹ thuật** · Giữ JSON CLI, Decimal, nguồn có revision và digest, Python 3.12.14 standard library.
10. **Nghiệm thu DEV** · Cấm số bị đình chỉ trong lời khách. Cho phép số còn hiệu lực. Phân biệt chờ hiệu lực, nhãn khác trích đoạn và phiếu chưa ghi vạch.
11. **Kiểm thử** · RED/GREEN, hai chiều hỏi, đảo thứ tự nguồn, chung tiền tố, tình huống mơ hồ, vai trò và phiếu xử lý. So CLI parent/candidate trên cùng byte.
12. **An toàn** · Dữ liệu DEV tổng hợp và môi trường con tối thiểu. Giữ kiểm chính sách, trạng thái phiếu, phạm vi và checksum.
13. **Tài liệu** · HANDOFF và điểm tiếp tục trên lộ trình.
14. **Bằng chứng** · Log, stdout, input, bảng so sánh, commit/tree, bundle và manifest.
15. **Dừng, rollback, bàn giao** · Dừng nếu sai nguồn/pin. Có thể quay về parent. Chuyển candidate cho reviewer kiểm độc lập.

## Kết quả DEV

Trên bình tuần hoàn TR-46, người dùng hỏi vạch mồi hoặc vạch mồi sâu. Cùng dữ liệu được đưa qua CLI của hai revision. Từng ca và từng revision dùng tiến trình mới. 32/32 đầu ra candidate đạt cả tiêu chí lời khách lẫn vai trò, hành động và điều kiện trả lời. Parent đạt 8/32. Ba ca DEV công khai trước đây trả stdout giống nguyên byte.

| Hồ sơ nguồn | Ca DEV | Kết quả Sales và Catalog |
|---|---:|---|
| Đình chỉ đích danh phiếu đang được dùng cho vạch hỏi | 4 PARTIAL | Giữ số, báo đang tạm dừng và trả màu cùng khối lượng nếu được hỏi. Catalog đối chiếu đúng phiếu đình chỉ và phiếu đo, revision và vị trí. [First return](MARK-AUTHORITY-SUSPENDED.json) |
| Giới hạn chỉ áp dụng ở vạch khác hoặc chỉ vạch khác đang được kiểm lại | 8 ANSWER | Trả số hợp lệ ngay. [First return](MARK-AUTHORITY-OTHER.json) |
| Phiếu hiện hành không có cảnh báo liên quan | 4 ANSWER | Trả số ở đúng vạch và cấu hình. |
| Số tạm ghi đang chờ xác nhận | 4 PARTIAL | Giữ số và yêu cầu kiểm hiệu lực trước khi báo. |
| Nhãn và trích đoạn chỉ hai vạch khác nhau | 4 PARTIAL | Catalog nhận tên trường và vạch trích đoạn thực sự nêu. |
| Chỉ có số chung chưa ghi vạch | 4 PARTIAL | Catalog bổ sung phiếu hoặc đo đúng vạch. |
| Hai số còn hiệu lực trên cùng vạch mâu thuẫn | 4 PARTIAL | Catalog nhận cả hai giá trị, đơn vị và địa chỉ nguồn để phân xử. |

12 unittest mới gồm ma trận trên và các phép thử đổi thứ tự nguồn, giấy đình chỉ có/không chỉ rõ phiếu, sai revision, nguồn thay thế độc lập, ghi chú đứng riêng, phạm vi không xác định và một câu hỏi cả hai vạch. Toàn bộ 218 unittest Sales đạt. Bộ pytest toàn ứng dụng chưa chạy vì interpreter DEV không có pytest. Các log RED và các lần sửa trung gian nằm trong gói reviewer.

Chạy bằng Python 3.12.14 với `-I -S -B -X utf8`, dùng `run_dev.py green-final` cho hồi quy và `demo.py` cho so sánh CLI. Hai script trong gói dùng thư mục bằng chứng mới cho mỗi lượt. Đây là nghiên cứu tất định trên dữ liệu tổng hợp. Thời gian Sales thực tế tiết kiệm được chưa đo.

## Independent Reviewer

Đề nghị kiểm độc lập phạm vi của từng ghi chú và hiệu lực của tài liệu được dẫn. Khi gỡ một phiếu bị đình chỉ khỏi tập căn cứ, một nguồn khác chỉ được dùng nếu tự nó chứng minh số đo đúng vạch và cấu hình. Khi lời ghi chú vượt phạm vi ngữ pháp đã kiểm, xem phiếu chuyển Catalog có nói đủ việc cần làm hay không. Đối chiếu riêng lời khách, trường độc lập và phiếu nội bộ. Kết quả độc lập MH-73 trên parent là 8/20 toàn ca, 14/20 lời khách và 16/20 quyết định. Các lượt HOLDOUT-01/02, R2 và R1 NOT_RUN tiếp tục dùng biên nhận cũ.
