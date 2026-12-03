# Điều kiện để Sales báo lại một số đo đang tranh chấp

1. **Task** AMC-SALES-CONFLICT-RESUME-01.
2. **Bối cảnh** Ở TH-92, phiếu giao Catalog có đủ hai số. Khi tách riêng điều kiện báo lại, Sales chỉ thấy yêu cầu xác nhận phiếu đo.
3. **Mục tiêu** Sales có thể quyết định chỉ từ điều kiện báo lại khi nào được báo số cho khách.
4. **Căn cứ** Quyết định PO ngày 03/12/2026, ca CLI DEV 722/725 mL và [phạm vi chứng từ](BATCH-SCOPE.md).
5. **Baseline** datnv41001/ac, research/amc-sales-batch-scope, `143c26c4c4f007a97e7523efbc32447526c1b21e`.
6. **Phạm vi** Điều kiện báo lại trong phiếu Catalog khi có xung đột giữa các phiếu đo cùng điều kiện.
7. **Ngoài phạm vi** Chấm lại holdout, sửa câu trả lời khách, nguồn hoặc quyền sử dụng số đo.
8. **Yêu cầu chức năng** Chỉ đích danh phiếu cần đối soát. Catalog phải chốt giá trị được dùng, đơn vị, revision và vị trí nguồn. Giữ điều kiện xác nhận quyền dùng lại nếu còn thiếu.
9. **Ràng buộc** JSON CLI hiện hữu, Python 3.12.14, thư viện chuẩn.
10. **Nghiệm thu** Đọc riêng trường `resume_condition` vẫn xác định được Sales phải chờ ai, đối soát phiếu nào và nhận lại những gì. Lời Sales và phần giao việc còn lại khớp bản cha.
11. **Kiểm thử** Ca 722/725, đổi thứ tự, ba phiếu, khác vạch/SKU, số tương đương sau đổi đơn vị và thiếu quyền dùng lại. Kiểm cả đường có và không có đợt/ngày.
12. **Bảo mật** Dữ liệu DEV tổng hợp công khai, tiến trình con chỉ nhận biến hệ thống tối thiểu, chặn socket và tiến trình con trong worker.
13. **Tài liệu** Cập nhật HANDOFF và lộ trình ở candidate nghiên cứu.
14. **Bằng chứng** stdin/stdout CLI, đối chiếu lời Sales theo byte, RED/GREEN, manifest, SHA commit và tree.
15. **Dừng, hoàn tác, bàn giao** Dừng nếu câu trả lời khách thay đổi hoặc ca ngoài phạm vi bị sửa. Có thể quay lại baseline ở mục 5. Reviewer đọc riêng điều kiện và kiểm nguồn trước khi quyết định.

## Đầu ra CLI trên hai phiếu đo riêng của TH-92

> Đối với dung tích chia hương đến vạch pha loãng của TH-92 (bình chiết hương, bản quai liền) khi gắn phễu ở cổ bình, đợt NK-56, ngày 13 tháng 6, Sales chỉ được báo số sau khi Catalog đối soát hai phiếu đo hiện hành AB và MB, rồi chốt giá trị được báo, đơn vị, revision và vị trí trên nguồn làm căn cứ.

Catalog nhận 725 mL từ AB, revision r4, trang 5 dòng 12 và 722 mL từ MB, revision p9, trang 3 ô B. Sales gửi khách màu nâu mật ở mép trong đai đáy và 38 g cho phễu rời khô, đã tháo vòng, đồng thời thông báo phần dung tích đang chờ đối chiếu. Khi thiếu cả quyền dùng lại, điều kiện báo lại còn yêu cầu xác nhận văn bản cho phép ở đúng vạch sau lệnh đình chỉ.

## Cách kiểm và phạm vi bằng chứng

Bộ Sales chạy bằng Python 3.12.14 và thư viện chuẩn. Năm unittest chuyên biệt cho bốn lỗi trên bản cha và năm kết quả đạt sau sửa. Toàn bộ 271 unittest Sales đạt. Môi trường DEV thiếu pytest nên chưa kiểm toàn bộ ứng dụng bằng pytest.

Qua JSON CLI, hai input 722/725 mL dùng nguyên byte từ gói review của bản cha. Bảy biến thể DEV bổ sung kiểm quyền, số lượng phiếu, thứ tự, vạch, đợt và phép đổi đơn vị. Thêm 51 đầu ra công khai từ gói baseline làm đối chứng. Trong 60 ca này, 7 ca chỉ đổi điều kiện báo lại và 53 stdout khớp nguyên byte. Gói bàn giao có stdin, stdout, biên nhận tiến trình và script đối chiếu.

Phép so cũ yêu cầu 248 stdout DEV lịch sử khớp trọn vẹn đã phát hiện bốn sai khác trên TR-46. Cả bốn đều có xung đột thực giữa GA và NT. Đối chiếu từng trường trên bản cuối xác nhận chỉ `resume_condition` thay đổi ở bốn ca này. 244 stdout còn lại và 248/248 lời khách khớp từng byte.

Reviewer chấm điều kiện như một dòng được Sales mở riêng. Sau đó đối chiếu mã phiếu và nguồn trong phiếu Catalog, phạm vi đợt/ngày, câu khách nhận và điều kiện xác nhận quyền khi còn thiếu. Chưa đo thời gian làm việc hoặc mức sử dụng tại doanh nghiệp.
