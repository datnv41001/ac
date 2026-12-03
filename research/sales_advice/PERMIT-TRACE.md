# AMC-SALES-PERMIT-TRACE-01

1. **Task ID** AMC-SALES-PERMIT-TRACE-01.
2. **Bối cảnh** Reviewer chấm đúng quyết định 30/30 trên bản cha. Sáu phiếu VM còn thiếu lý do loại nguồn hoặc yêu cầu quá rộng khi chỉ thiếu vị trí.
3. **Mục tiêu** Catalog nhận đúng một việc còn thiếu. Sales biết khi nào có thể dùng lại số đo.
4. **Căn cứ** Yêu cầu PO, review AMC-SALES-STOP-REOPENING-01 và hợp đồng Sales.
5. **Baseline** datnv41001/ac, research/amc-sales-stop-reopening, c03444912b39f53c427525f444fb3e881009abd2.
6. **Phạm vi** Nguồn quyền dùng lại sau lệnh dừng có ngày trong biên bản ký. Ghi riêng chứng từ bị loại và phần thiếu để truy nguyên điều khoản.
7. **Ngoài phạm vi** Holdout RV-63, workflow phát hành và hồ sơ sản phẩm thật.
8. **Chức năng** Phiếu ghi đích danh nguồn bị thay thế hoặc cả hai cấu hình khi khác nhau. Nếu vị trí là phần duy nhất còn thiếu, chỉ yêu cầu vị trí điều khoản trên đúng bản và đối chiếu tại đó trước khi báo số.
9. **Giới hạn** Python 3.12.14 standard library, JSON CLI, cùng hợp đồng và nguồn gốc dữ kiện.
10. **Nghiệm thu** Sáu quyết định, số bị giữ và các claim độc lập giống parent. Bốn ca loại VM chỉ đổi hành động Catalog. Hai ca thiếu vị trí sửa đúng lời khách, hành động và điều kiện báo lại.
11. **Test** Sáu ca gốc, DEV đổi ID/revision/vị trí và nguồn có hiệu lực, đối chứng sai vạch/đợt/ngày/cấu hình, phép đo tranh chấp, hồi quy CLI và unittest Sales.
12. **Bảo mật** Chỉ dùng DEV tổng hợp. Chứng từ bị loại chỉ được trích cho Catalog, không thể cấp quyền.
13. **Tài liệu** Hồ sơ này, HANDOFF và lộ trình AMC.
14. **Bằng chứng** Parent/candidate stdout, input đã khóa, log RED/GREEN, digest, manifest và Git bundle.
15. **Dừng và bàn giao** Dừng nếu lộ số, lẫn SKU hoặc đổi ngoài phạm vi chưa giải thích. Bản cha là điểm quay lui. Reviewer chấm riêng lời khách, việc Catalog và điều kiện báo lại.

## Quyết định theo nguồn

Bản cha lọc bỏ văn bản đã bị thay thế hoặc khác cấu hình trước khi lập phiếu Catalog. Candidate mới tra các nguồn này riêng để giải thích quyết định. Trích dẫn phải khớp SKU, biến thể, đợt, vạch và thời gian áp dụng cho phép so sánh. Catalog nhận cả cấu hình ghi trên văn bản và cấu hình khách hỏi khi hai cấu hình khác nhau. Văn bản bị loại không tham gia cấp quyền hoặc làm nguồn cho lời khách.

Việc xin vị trí chỉ phát sinh khi văn bản đã qua kiểm tra nội dung, ngày, đợt, cấu hình và vạch. Trường nào đã có sẽ được dẫn ngay. Nếu có nhiều văn bản khả dụng sau khi bổ sung chứng cứ, Catalog chỉ cần hoàn thiện một văn bản. Ưu tiên nguồn thiếu ít trường nhất, sau đó ưu tiên ngày hiệu lực gần nhất. Khi đã có một văn bản đủ căn cứ, Sales dùng quyền đó cùng phiếu đo hiện hành.

## Bằng chứng DEV

| Phạm vi | Kết quả kiểm |
| --- | --- |
| VM bị thay thế, 2 ca | Chỉ hành động Catalog đổi, dẫn VM · Hồ sơ GP · M3 · trang 7, ô 3, ngày 13/9 và trạng thái đã bị thay thế. |
| VM sai cấu hình, 2 ca | Chỉ hành động Catalog đổi. VM áp dụng khi gỡ cốc khỏi ngàm ngoài, khách hỏi khi gài cốc ở ngàm ngoài. |
| VM M3 thiếu vị trí, 2 ca | Lời khách, phiếu và điều kiện báo lại đều nêu vị trí điều khoản trên chính văn bản đó. Phải đối chiếu điều khoản trước khi báo dung tích. |
| Hồi quy công khai | 126/126 stdout còn lại trong bộ 132 ca LX-85 khớp nguyên byte với parent. |
| XN-47, DEV tổng hợp mới | 36 ca qua CLI của cả hai revision. 4 ANSWER, 16 PARTIAL, 16 HOLD. 18/18 câu ghép trả đủ hai dữ kiện độc lập. |

Trên XN-47, văn bản AX bản R14 và ngày hiệu lực được thay độc lập với phiếu đo. Một nguồn mở lại đủ căn cứ cho phép báo 614 mL. Khi vừa thiếu vị trí quyền vừa có hai phép đo mâu thuẫn, Catalog phải lấy vị trí và phân xử phép đo. Khi phép đo và quyền cùng thiếu vị trí, cần xác nhận từng nguồn riêng. Nếu văn bản sai vạch hoặc ra trước lệnh dừng mới nhất, bổ sung riêng vị trí của nó vẫn chưa đủ điều kiện.

Hai test mới ghi 22 subtest đỏ ở bản cha. Trong bước kiểm giữa chừng, hai assertion đã nhận nhầm lý do thiếu revision của nguồn thứ hai thành yêu cầu phải lấy lại revision của nguồn được chọn. Đã thu hẹp assertion vào chính phần giao việc, đồng thời giữ nguyên lý do loại từng nguồn trong danh mục. 278 unittest Sales đạt. Pytest toàn ứng dụng chưa chạy vì môi trường standard library thiếu pytest. Chưa đo thời gian làm việc thực tế hoặc nghiệm thu tại doanh nghiệp.

**Kiểm lại trong gói** — Python 3.12.14 với `-I -S -B -X utf8`, `run_dev.py verified-suite` và `verify_dev.py verified-cli`. Đọc các stdout trong thư mục verified-cli cùng biên nhận tiến trình, manifest và Git bundle. RV-63 giữ kết quả gốc.

**Câu hỏi cho reviewer** — Khi đọc riêng phiếu, Catalog có biết chính xác vì sao VM bị loại hoặc chỉ còn thiếu vị trí nào? Khi đọc riêng điều kiện cho M3, Sales có biết phải chờ đối chiếu điều khoản đúng vạch sau lệnh QS trước khi báo số?
