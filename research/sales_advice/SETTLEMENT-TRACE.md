# AMC-SALES-SETTLEMENT-TRACE-01

1. **Mã việc** AMC-SALES-SETTLEMENT-TRACE-01.
2. **Bối cảnh** Reviewer đã chấm 96/132 ca LX-85 dùng ngay tại 35c00b99. Còn chín nhóm chứng từ, mỗi nhóm bốn cách hỏi.
3. **Mục tiêu** Sales nói được lý do giữ dung tích. Catalog nhận đúng chứng từ, việc cần làm và điều kiện báo lại.
4. **Căn cứ** Review AMC-SALES-SIGNED-READING-01 và AMC-SALES-PERMIT-TRACE-01, yêu cầu PO, hợp đồng Sales Advice.
5. **Baseline** datnv41001/ac, research/amc-sales-permit-trace, 35c00b99981bda1b786bc0c46eafb3fe7a522ed8.
6. **Phạm vi** Liên kết lịch sử sai SKU, ngày tương lai, sai đợt, chưa ký, lệch giá trị, sai cấu hình, thiếu revision, bản chuyển tin và biên bản bị thay thế.
7. **Ngoài phạm vi** Bộ kín RV-63, phát hành, thay đổi quyền sử dụng số đo.
8. **Chức năng** Chỉ dùng kết luận đã kiểm nguồn. Hai giá trị chưa thống nhất chỉ xuất hiện trên phiếu nội bộ. Khi KC bị thay thế, dẫn tài liệu, revision và vị trí của KC.
9. **Ràng buộc** Python 3.12.14 standard library, JSON CLI cục bộ và hợp đồng hiện có.
10. **Nghiệm thu** Đúng lý do và đúng việc ở cả 36 ca. Giữ dữ kiện độc lập, giữ chặn quyền và các phép đo còn tranh chấp.
11. **Kiểm thử** RED/GREEN, các cách đặt câu cũ, hồ sơ DEV độc lập đổi dữ kiện và chứng từ, đối chứng đủ căn cứ và nhiều lỗi đi cùng.
12. **Bảo mật** Dùng chứng từ tổng hợp. Lịch sử hoặc bản chép không có quyền cấp số cho khách.
13. **Tài liệu** Handoff, lộ trình và hồ sơ này.
14. **Bằng chứng** Log test, stdin và stdout CLI, đối chiếu parent, manifest và Git bundle.
15. **Dừng và bàn giao** Dừng nếu lộ số, mất điều kiện sử dụng hoặc thay đổi kết quả ngoài phạm vi chưa giải thích. Bản cha là điểm quay lui. Giao reviewer chấm từng trường trên DEV.

## Chín trường hợp giao việc

| Bằng chứng trên LX-85 | Việc của Catalog |
| --- | --- |
| KC dẫn lịch sử PX của LX-58 | Kiểm liên kết từ KC tới PX và lấy kết luận có lịch sử đúng SKU LX-85. |
| KC ghi ngày 18/8, khách hỏi 17/8 | Lấy kết luận có hiệu lực tại 17/8 cho đợt KC-28. |
| KC ghi đợt KC-82 | Lấy bản chốt cho đợt KC-28. |
| KC ghi chưa đối soát và ký | Hoàn tất đối soát và lấy bản đã ký phát hành. |
| Trường giá trị ghi 599 mL, trích đoạn ghi 589 mL | Đối chiếu hai số trên chính KC và lấy bản đính chính đã ký. Lời khách chỉ nói hai chỗ ghi khác nhau. |
| Phạm vi ghi gài cốc, câu đo mô tả gỡ cốc | Xác minh kết luận đã ký cho cấu hình gài cốc ở ngàm ngoài. |
| KC ghi TBD ở revision | Xác định phiên bản phát hành và đối chiếu dòng kết luận ở bản đó. |
| KC là phiếu chuyển tin | Lấy biên bản chính thức có chữ ký, phiên bản và vị trí dòng kết luận. |
| KC đã bị thay thế | Dẫn KC · Biên bản duyệt định lượng · V8 · phần 2, ô KC. Lấy biên bản hiện hành thay KC và xác nhận giá trị, đơn vị, revision và vị trí. |

## Phạm vi bằng chứng

Mỗi nhóm có bốn cách hỏi trên CLI. Phần đủ căn cứ của câu ghép vẫn trả ngay. Đã so trực tiếp 168 stdout với bản cha. Chỉ 36 ca mục tiêu đổi nội dung, toàn bộ quyết định và claim giữ nguyên. 132 stdout còn lại gồm 96 LX-85 và 36 XN-47.

Trên XZ-36, đã đổi SKU, mã biên bản thành UL, revision thành ấn bản Q12, vị trí thành trang 9 mục 6, cùng đợt, ngày và giá trị. Bộ DEV có 19 hồ sơ dùng cho câu đơn và câu ghép. Đối chứng gồm chứng từ hợp lệ, có phiếu hiện hành thay thế, lỗi chứng từ đi cùng thiếu quyền hoặc lệnh dừng, hai lỗi cùng biên bản, một phiếu khác cùng phạm vi, phiếu lịch sử sai SKU và hai cách ghi số tương đương. Dạng chưa nhận diện đi theo kiểm tra hiện có.

Hai test mới ghi 58 subtest đỏ trên parent trong ma trận ban đầu. Chạy bộ Sales trên candidate bằng Python 3.12.14 cho 280 unittest đạt. Preset offline thiếu pytest, nên suite ứng dụng chưa chạy. Các script trong gói tái hiện bước kiểm bằng `run_dev.py final-suite` và `verify_dev.py final-cli` với `-I -S -B -X utf8`. Chỉ dùng ca DEV công khai. Thời gian tiết kiệm và nghiệm thu tại doanh nghiệp chưa đo.

Reviewer đọc từng lời khách trước, rồi đọc riêng hành động Catalog và điều kiện báo lại. Đối chiếu từng nguồn với stdin, nhất là phiên bản và vị trí bản bị thay thế, các giá trị nội bộ và việc có cần xin quyền mở lại hay không. Verdict nghiệp vụ của revision này chờ reviewer.
