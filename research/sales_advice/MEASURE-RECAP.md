# AMC-SALES-MEASURE-RECAP-01

1. **Task ID** · AMC-SALES-MEASURE-RECAP-01.
2. **Bối cảnh** · Reviewer dùng ngay 40/48 first return của parent. Sáu phiếu đo mất cấu hình và hai câu nhắc lại tạo việc thừa.
3. **Mục tiêu** · Sales trả ngay phần đủ nguồn. Catalog nhận chính xác điều phải đo trước khi báo lại khách.
4. **Căn cứ** · SALES-ADVICE/1, [vòng SKU và câu hỏi thêm](SKU-FOLLOWUP.md), receipt reviewer SHA-256 `fb79c5c286b3a12e3917c313a9f4cf5e807a3a3832f710724bf2bb9965161baa`.
5. **Baseline** · datnv41001/ac, nhánh nghiên cứu amc-sales-sku-followup, `1c88a83b1bcd6c4a87203199937ad33d9b623d41`.
6. **Phạm vi** · Số đo chiều cao toàn sản phẩm trong cấu hình khách yêu cầu và câu nhắc lại mang SKU đã xác định.
7. **Ngoài phạm vi** · R1, R2, runtime phát hành, production và xuất bản.
8. **Yêu cầu chức năng** · Bảo toàn cấu hình trong lời khách, phiếu Catalog và điều kiện báo lại. Phân biệt nhắc lại với yêu cầu bổ sung.
9. **Ràng buộc kỹ thuật** · Giữ CLI và schema, Python 3.12.14 stdlib.
10. **Tiêu chí** · Chỉ dùng số đo phù hợp cấu hình. Phần đủ căn cứ và phiếu phân xử hai mã giữ nguyên khi thêm lời nhắc thuần túy.
11. **Kiểm thử** · DEV mới, hai trạng thái mã, vị trí SKU, có/thiếu phiếu đo đúng, đối chứng sai cấu hình, phủ định, yêu cầu mới, hồi quy Sales.
12. **An toàn** · Dữ liệu tổng hợp, guard chặn socket và tiến trình con của ứng dụng, môi trường con bỏ credentials.
13. **Hồ sơ** · HANDOFF, roadmap, bản ghi kết quả và một lời trả về nguyên byte.
14. **Bằng chứng** · Đối chiếu CLI parent/candidate, lưu input, đầu ra, checksum, kết quả RED/GREEN và commit/tree.
15. **Dừng, rollback và bàn giao** · Bảo toàn lỗi, giới hạn và lịch sử. Có thể trở về parent. Reviewer quyết định trên ca độc lập đã khóa.

## Kết quả qua CLI trên bục trưng mẫu sợi BM-68

| Câu hỏi và dữ kiện DEV | Parent đạt | Candidate đạt | Việc Sales nhận được |
|---|---:|---:|---|
| Tháo cả bốn chân, chỉ có số đo lắp đủ cho biến thể này | 0/6 | 6/6 | Lời khách, yêu cầu đo và điều kiện báo lại cùng nêu rõ SKU, biến thể, cấu hình. |
| Có phiếu chiều cao sau khi tháo cả bốn chân | 0/6 | 6/6 | Trả ngay 391 mm với điều kiện đo. Phiếu biến thể khác ghi 223 mm và phiếu lắp đủ ghi 562 mm. |
| Nhắc lại các trường vừa hỏi | 4/6 | 6/6 | Hai ca có SKU ở cuối câu nhắc giữ nguyên lời đáp và việc cần làm. Mã đang tranh chấp vẫn có phiếu Catalog. |

Mỗi hàng kết hợp hai trạng thái nguồn mã vách và ba vị trí SKU. Tổng 18/18 ca mới đạt. Cùng nguồn ở ba vị trí cho cùng đầu ra nghiệp vụ trong 6/6 nhóm. Ba ca DEV công khai gốc giữ nguyên từng byte đầu ra. [First return khi vừa thiếu số đo vừa tranh chấp mã](MEASURE-RECAP-DEV.json).

158/158 unittest Sales đạt với Python 3.12.14, gồm 10 test mới. Đối chứng bao phủ cấu hình có thêm thao tác gập, hai phiếu đo xung đột, số chân khác, chiều cao phủ định, chân trước/sau, SKU lạ và câu nhắc chứa yêu cầu mới. Bộ pytest toàn ứng dụng chưa chạy do interpreter stdlib thiếu pytest. Lệnh kiểm tập trung là `python -I -S -B -X utf8 research/sales_advice/test_measure_recap.py`. CLI đọc JSON qua stdin bằng `python -I -S -B -X utf8 research/sales_advice/advice.py`.

**Gửi reviewer** · Thử nguồn và cách hỏi mới. Kiểm liệu Catalog có thể thực hiện phép đo chỉ từ phiếu, Sales có giữ việc thật khi bỏ câu nhắc và có trả phần đủ nguồn khi còn tranh chấp hay không. Bộ nhận diện trạng thái và cách diễn đạt số đo có giới hạn. Hiệu quả trên lời hỏi thực và thời gian nhân viên chưa đo.
