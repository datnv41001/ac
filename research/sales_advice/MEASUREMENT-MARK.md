# AMC-SALES-MEASUREMENT-MARK-01

1. **Task ID** · AMC-SALES-MEASUREMENT-MARK-01.
2. **Bối cảnh** · Trên HOLDOUT-02, 12/16 ca có dung tích đúng vạch vẫn chuyển Catalog; 8/8 phiếu thật sự cần đều phải sửa.
3. **Mục tiêu** · Sales trả ngay từng trường đủ căn cứ; Catalog biết cần tìm số đo nào hoặc phân xử hai phiếu nào.
4. **Căn cứ** · SALES-ADVICE/1, yêu cầu PO, báo cáo HOLDOUT-02 SHA-256 `1139f1d40fcc1aa1bafd21d312d45ac6cd514c8d702537d2f0c784c793274c16`.
5. **Baseline** · datnv41001/ac, research/amc-sales-configured-fields, `11f53a40968f5f521c71fbe6b30d0da5948dca8e`.
6. **Phạm vi** · Chọn trường đo theo SKU, biến thể, cấu hình và vạch; trả các thuộc tính độc lập; giữ điều kiện đo trên lời đáp và phiếu.
7. **Ngoài phạm vi** · Thử lại các holdout đã khóa, sửa runtime phát hành, thay contract hoặc triển khai.
8. **Yêu cầu** · Cùng vạch mới so các số sau quy đổi. Thiếu nguồn thì yêu cầu bổ sung; xung đột thì ghi từng giá trị, đơn vị, tài liệu, revision, vị trí. Câu nhắc thuần không phát sinh việc.
9. **Kỹ thuật** · Python 3.12.14 standard library, Decimal, CLI stdin/stdout hiện có.
10. **Nghiệm thu DEV** · Cả hai chiều hỏi vạch, cùng đơn vị và đơn vị tương đương, câu hỏi có thêm bộ phận; phiếu sai vạch không cản số đo đúng hoặc lọt vào phiếu phân xử.
11. **Kiểm thử** · RED trước khi sửa, GREEN và hồi quy Sales, đối chứng hai revision trên cùng input tổng hợp mới. Thử nhiễu thứ tự nguồn, tên vạch trùng tiền tố và căn cứ không rõ.
12. **An toàn** · Kiểm digest, quyền, nguồn hiện hành và phạm vi trước khi sử dụng. Chạy DEV offline, môi trường con tối thiểu, giữ giới hạn cũ.
13. **Hồ sơ** · Phiếu này, HANDOFF và mục tiếp tục trong lộ trình.
14. **Bằng chứng** · Raw JSON từng ca, nguyên byte first return, log thất bại và thành công, Git bundle, manifest và checksum.
15. **Dừng và bàn giao** · Dừng khi sai pin hoặc sai quyền. Rollback về parent. Reviewer nhận candidate đã khóa; quyền cho lượt kiểm định riêng do PO quyết định.

## Quyết định và phiếu giao việc

Sau bước kiểm quyền, digest, SKU, biến thể và cấu hình, CLI tách tên đại lượng và vạch trong trích đoạn khỏi số đọc. Chỉ các số cùng điều kiện mới được quy đổi để so sánh. Một phiếu có tên trường và trích đoạn mâu thuẫn về vạch đang hỏi cần Catalog xác minh. Trích đoạn thiếu căn cứ vẫn có thể khiến trường đó phải chờ. Các thuộc tính có nguồn riêng vẫn được trả.

| Tình trạng của bình định lượng CL-58 khi lắp ống rót ở khớp trong | Lời Sales và việc giao Catalog |
|---|---|
| Có số tới vạch chiết và một phiếu đo tới vạch chiết tinh | Sales báo 1,28 L khi khách hỏi vạch chiết. Nếu hỏi vạch chiết tinh trên cùng hai phiếu, Sales lấy số 1,64 L. |
| Hai phiếu tại vạch chiết ghi 1,28 L và 1280 mL | Sales có thể trả ngay. |
| Chỉ có số hiện hành cho vạch khác | Sales trả các trường độc lập. Catalog nhận yêu cầu bổ sung đúng số đo, vạch, cấu hình và đơn vị. |
| Hai phiếu ở vạch chiết ghi 1,28 L và 1315 mL | Sales báo có tranh chấp. Phiếu Catalog gắn 1,28 L với MA, rev-MA, ô MA và 1315 mL với MB, rev-MB, ô MB. [First return](MEASUREMENT-MARK-DISPUTE.json) |

## Kết quả tự kiểm

Hai vạch có tên trùng tiền tố được thử theo hai chiều, năm bộ nguồn và ba dạng câu, tổng cộng 30 ca DEV qua CLI. Parent đạt 0/30 trên toàn bộ tiêu chí; candidate đạt 30/30, gồm 18 ANSWER và 12 PARTIAL. Trong 12 PARTIAL, sáu ca yêu cầu bổ sung và sáu ca phân xử. Sales trả 58/58 trường đủ căn cứ, gồm 30 màu nẹp, 18 dung tích và 10 khối lượng ống. Các câu hỏi về khối lượng giữ đủ điều kiện rỗng, khô và đã tháo vòng giữ. Ba fixture công khai cũ cho stdout giống nguyên byte trên hai revision.

Python 3.12.14 chạy 206 unittest Sales, gồm 13 test mới. Hai ca hỏi ngược nhau trên cùng nguồn và phép đảo thứ tự bản ghi kiểm việc chọn vạch độc lập với thứ tự. Có đối chứng riêng cho sai biến thể, sai cấu hình, vạch chưa định danh, đơn vị tương đương, trích đoạn nhắc hai vạch, giới hạn đo và mâu thuẫn giữa nhãn và trích đoạn. Bộ pytest toàn ứng dụng chưa chạy vì interpreter standard library thiếu pytest. Lệnh chạy đã ghi trong `run_dev.py` và `demo.py` của gói bàn giao. Phạm vi xác minh là CLI nghiên cứu với dữ liệu tổng hợp.

## Reviewer kiểm gì tiếp

Xin đối chiếu cả lời khách và toàn bộ việc Sales/Catalog cần làm. Khi đổi một mình vạch hỏi trên cùng bộ nguồn, số đo và nguồn phải đổi theo. Khi hai phiếu đúng vạch mâu thuẫn, Catalog phải nhận từng giá trị kèm đơn vị và vị trí. Với lời nguồn không đủ rõ để xác định duy nhất phép đo, kiểm việc giữ phần đó chờ xác minh. HOLDOUT-01 và HOLDOUT-02 đều giữ 0/24 toàn ca dùng ngay trên parent; R2 giữ NO-GO 0/12, R1 giữ 12/12 NOT_RUN.
