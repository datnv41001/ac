# AMC-SALES-RELEASE-MEASURE-01

1. **Task ID** · AMC-SALES-RELEASE-MEASURE-01.
2. **Bối cảnh** · CD-39 trả HOLD vì mã đợt bị nhận thành SKU. Chưa đo được quyết định sau nhận diện sản phẩm.
3. **Mục tiêu** · Sales trả ngay phần đủ căn cứ. Catalog nhận đúng phần chưa đủ quyền hoặc thiếu phép đo.
4. **Căn cứ** · Phiếu chấm CD-39 đã khóa, hợp đồng Sales Advice và yêu cầu PO sau lượt CD-39.
5. **Baseline** · datnv41001/ac, research/amc-sales-quoted-orders, `50056bc8bedb985d7a598fd86f69214ebe21f11e`.
6. **Phạm vi** · Candidate nghiên cứu cục bộ, vai trò mã định danh và quyết định về dung tích sau lệnh ngừng.
7. **Ngoài phạm vi** · Hai bộ kín CD-39, HS-94, runtime, giao dịch và phát hành.
8. **Chức năng** · Ràng buộc quyền theo đợt, thời điểm, SKU, biến thể, cấu hình và vạch. Kiểm chứng phiếu đo độc lập. Bảo toàn màu và điều kiện cân.
9. **Ràng buộc kỹ thuật** · CLI JSON hiện có, Python 3.12.14 standard library, không thêm dependency.
10. **Chấp nhận DEV** · Bốn tổ hợp có hoặc thiếu từng căn cứ, đối chứng nguồn khác vạch, đợt, thời gian và cấu hình. Câu ghép không bỏ trường độc lập.
11. **Kiểm thử** · So parent và candidate trên đầu vào DEV mới, RED/GREEN, suite Sales, kiểm quyền và mã chưa biết.
12. **Bảo mật** · Fixture tổng hợp, tiến trình test giới hạn biến môi trường, chặn socket và tiến trình con.
13. **Tài liệu** · Handoff, lộ trình, hồ sơ này và cặp đầu ra CLI.
14. **Bằng chứng** · Source, bundle, log, first return DEV, nguồn, SHA và manifest.
15. **Dừng, rollback và bàn giao** · Dừng khi pin không khớp. Có thể về parent. Chuyển bản khóa cho reviewer chấm nội dung và việc Catalog.

## GM-82 trên CLI

60 ca DEV tổng hợp gồm hai vạch, 15 tổ hợp hồ sơ và hai dạng câu hỏi. Parent đạt 0/60 theo assertion. Candidate đạt 60/60. Trong 16 ca đủ hai căn cứ, Sales có thể báo dung tích. Trong 24 ca chỉ thiếu quyền, 16 ca chỉ thiếu phiếu đo và 4 ca thiếu cả hai, mỗi ca có đúng một phiếu Catalog ghi phần còn thiếu. Tất cả 30 câu ghép trả màu lam nhạt riêng ở mép trong đai đáy và khối lượng lõi rời 57 g khi khô, đã tháo đệm. [Bốn hồ sơ cùng câu hỏi](RELEASE-MEASURE-EXAMPLES.json).

**Phạm vi.** Ngày được đọc từ câu hỏi. Văn bản mở lại phải có ngày bắt đầu sau lệnh ngừng áp dụng gần nhất, đúng đợt, vạch, biến thể và cấu hình. Khi ghi ngày hết hiệu lực, ngày cuối được tính. Các mốc thiếu năm chỉ so trong cùng đợt với cùng độ chi tiết. Tên và số đo sản phẩm lấy từ hồ sơ. Cách diễn đạt quyền có cấu trúc ngoài các dạng đã kiểm có thể cần Catalog đọc thủ công.

**Bằng chứng và câu hỏi review.** Gói bàn giao chứa stdout hai revision của từng ca, kết quả suite Sales, RED/GREEN và 136 stdout đối chiếu DEV cũ. Hãy chấm riêng khả năng gửi nguyên văn, nội dung của phiếu cần giao, và trường hợp Sales có thể trả ngay. Pytest toàn ứng dụng chưa chạy được trong interpreter standard-library đã duyệt. CD-39 và HS-94 giữ nguyên kết quả và bằng chứng gốc.
