# AMC-SALES-SKU-FOLLOWUP-01

1. **Task ID** · AMC-SALES-SKU-FOLLOWUP-01.
2. **Bối cảnh** · Reviewer dùng ngay 8/24 first return của parent. Khi SKU ở ngay sau tên biến thể, hệ thống gộp cả ngoặc vào tên biến thể và bỏ các câu hỏi sau.
3. **Mục tiêu** · Sales trả thông tin đã kiểm chứng ngay và giao cho Catalog đúng giá trị cần phân xử.
4. **Tham chiếu** · SALES-ADVICE/1, [FIELD-PAIR](FIELD-PAIR.md) và biên nhận độc lập 03/12/2026.
5. **Baseline** · research/amc-sales-field-pair, `73825ba03602cbeca2b2c4dc16b3a90fc443b8ec`.
6. **Phạm vi** · SKU trong ngoặc, phạm vi biến thể, mã vách, chiều cao có điều kiện lắp và màu theo bộ phận.
7. **Ngoài phạm vi** · R1, R2, WF-03, WF-06/1 và vận hành thực.
8. **Chức năng** · Giữ từng câu hỏi bổ sung. Giá trị thiếu phải được ghi riêng, hai mã trái nhau chỉ được chuyển khi cùng SKU và phạm vi.
9. **Kỹ thuật** · Giữ contract JSON và CLI Python 3.12.14 stdlib.
10. **Tiêu chí** · Vị trí SKU không đổi kết quả nghiệp vụ. Câu trả lời có nguồn, có qualifier. Phiếu tranh chấp chỉ chứa mã với đầy đủ tài liệu, revision, vị trí và điều kiện báo lại.
11. **Kiểm thử** · RED trước sửa; đối chứng DEV đổi vị trí SKU, trạng thái mâu thuẫn, chiều cao, chân sau có/thiếu nguồn và yêu cầu nhắc lại. Chạy hồi quy Sales.
12. **An toàn** · Dữ liệu tổng hợp trong tiến trình DEV cục bộ, chặn socket và tiến trình con. Không thử lại bộ kín.
13. **Tài liệu** · Cập nhật HANDOFF, roadmap và mẫu đầu ra thật.
14. **Bằng chứng** · Input, first return, so sánh parent/candidate, mã nguồn và checksum.
15. **Dừng và bàn giao** · Giữ ca đỏ. Có thể trở về parent. Khóa candidate và gửi reviewer đánh giá bằng dữ kiện mới.

## Kiểm qua CLI

Hai sản phẩm tổng hợp mới dùng cùng nguồn, chính sách và câu hỏi ở hai vị trí SKU. Mỗi dòng tính đủ lời đáp, nguồn, điều kiện áp dụng và phiếu nội bộ của lần trả về đầu tiên.

| Sản phẩm DEV | SKU ngay sau biến thể, parent → candidate | SKU cuối câu, parent → candidate |
|---|---|---|
| RB-74, giá cuộn ruy băng | 0/14 → 14/14 | 0/14 → 14/14 |
| NP-62, bục cuộn ruy băng | 0/4 → 4/4 | 4/4 → 4/4 |

18/18 cặp có đầu ra nghiệp vụ giống nhau sau khi bỏ duy nhất ID ca. 18/18 ca xung đột giao đúng hai phiếu cùng SKU, biến thể và trường. Cả 16 câu hỏi chiều cao giữ số đo và điều kiện lắp. Trong 20 câu hỏi về chân sau, Sales trả màu riêng ở 8 ca có phiếu và ghi thiếu nguồn ở 12 ca còn lại. Ba đối chứng DEV công khai ban đầu giữ nguyên từng byte đầu ra.

Ở [lần trả về của RB-74](SKU-FOLLOWUP-DEV.json), khách được báo chiều cao 347 mm khi lắp đủ hai đế, màu cam đất chỉ cho chân trước lắp rời. Catalog nhận riêng tranh chấp mã vách giữa MH-27 ở DS r3 ô G4 và QV-81 ở PX r9 dòng 22. Màu chân sau có yêu cầu bổ sung riêng. Khi có phiếu đúng chân sau, Sales trả màu tím nho và giữ điều kiện chỉ ở mặt ngoài.

## Kiểm hồi quy và giới hạn

148/148 unittest Sales đạt trong CPython 3.12.14, gồm 17 test mới. Các đối chứng gồm số đo riêng của chân, trích đoạn chỉ xác nhận chân trước, SKU lạ, hai SKU, thiếu quyền, câu nhắc lại có câu hỏi mới và yêu cầu giá bán thực sự. Lệnh chạy riêng nhóm mới là `python -I -S -B -X utf8 research/sales_advice/test_sku_followup.py`. Bộ pytest toàn ứng dụng chưa chạy vì interpreter stdlib thiếu pytest. Hồ sơ DEV giữ cả kết quả đỏ, gồm bước hiệu chỉnh mã SKU kỳ vọng của fixture NP-62. Việc khái quát sang sản phẩm và cách diễn đạt mới chờ reviewer. R2 giữ NO-GO tại `96edee28`, R1 giữ 12/12 NOT_RUN.
