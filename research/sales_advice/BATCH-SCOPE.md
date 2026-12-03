# AMC-SALES-BATCH-SCOPE-01

1. **Task ID** · AMC-SALES-BATCH-SCOPE-01.
2. **Bối cảnh** · Trên PH-68, reviewer chấm 24/24 lời khách và 10/16 phiếu Catalog dùng nguyên văn. Bốn phiếu chưa phân biệt lệnh của từng đợt, hai phiếu thiếu lý do loại DL.
3. **Mục tiêu** · Catalog biết ngay lệnh nào thuộc đợt cần tra và vì sao phiếu đo trong hồ sơ chưa trả lời được câu hỏi.
4. **Căn cứ** · Báo cáo PH-68, mục N2 của rubric đã khóa và yêu cầu PO.
5. **Baseline** · datnv41001/ac, research/amc-sales-catalog-basis, `336da9a9775c4294610ca11088b38677dd4787cc`.
6. **Phạm vi** · Chỉ bổ sung giải thích trong trường hành động của Catalog cho hai dạng thiếu căn cứ.
7. **Ngoài phạm vi** · Quyết định nguồn, lời khách, release, bộ kín và dữ liệu doanh nghiệp.
8. **Chức năng** · Phân biệt lệnh theo đợt và ngày. Dẫn tài liệu, revision và vị trí khi phiếu đo hiện hành cùng dòng sản phẩm ghi biến thể hoặc SKU khác.
9. **Ràng buộc kỹ thuật** · CLI JSON tất định, Python 3.12.14, thư viện chuẩn và schema hiện tại.
10. **Tiêu chí** · Đúng đợt trong cả hai chiều. Phiếu Catalog ghi cả phạm vi nguồn và phạm vi cần xác minh. Số đo bị loại không trở thành claim hoặc xuất hiện trong phiếu.
11. **Test** · Sản phẩm DEV mới, đối chiếu stdout parent/candidate, đổi đợt trên cùng hồ sơ, đổi SKU hoặc biến thể của phiếu đo. Kiểm nguồn dư, ngày tương lai, lệnh mơ hồ, phiếu sai vạch và trường độc lập.
12. **Bảo mật** · Chỉ dùng nguồn tổng hợp trong chính đầu vào được cấp. Chạy worker DEV với môi trường rút gọn và guard Python. Không tra hồ sơ của khách hàng khác.
13. **Tài liệu** · HANDOFF, roadmap và hồ sơ này.
14. **Bằng chứng** · RED/GREEN, input và stdout DEV nguyên byte, phiếu Catalog thực tế, digest nguồn, Git bundle và ZIP.
15. **Dừng, rollback và bàn giao** · Dừng nếu khác lời Sales hoặc có delta ngoài hành động Catalog. Rollback về parent. Reviewer đọc kết quả đã khóa và quyết định phiếu dùng được nguyên văn. PH-68, CD-39, HS-94 giữ kết quả gốc.

## Kết quả DEV của maintainer

48 ca CLI của bình chiết hương TH-92 gồm hai vạch, câu đơn và câu ghép. Parent đạt 20/48 theo tiêu chí của ca mới, candidate đạt 48/48. Tám ca đủ cả quyền và phép đo trả ANSWER; 20 câu đơn cần xác minh trả HOLD và 20 câu ghép trả PARTIAL. 48 lời khách và mọi trường ngoài nội dung hành động khớp parent. Các phiếu sai định danh chỉ cho biết nguồn nào bị loại. Giá trị đo của nguồn đó không được báo cho khách hoặc đưa vào phiếu.

Trong cặp chỉ đổi đợt hỏi, NK-56 dùng lệnh SX còn L37 dùng lệnh HY. Cùng vạch và cấu hình, phiếu đo của bản quai gập hoặc SKU TH-47 chỉ là chứng cứ giúp Catalog tìm ra lý do thiếu. Đối chứng có hai phiếu hiện hành của TH-92 mâu thuẫn chỉ chuyển hai phiếu đó để phân xử. [Bốn ví dụ lấy nguyên từ stdout](BATCH-SCOPE-EXAMPLES.json).

Đã kiểm 248 stdout DEV lịch sử, gồm cả 60 GM-82 và 52 BV-74, cùng ba đối chứng công khai. Toàn bộ khớp byte. 266 unittest Sales đạt. Suite pytest toàn ứng dụng chưa chạy vì interpreter DEV thiếu pytest. Chưa đo công của người nhận. Reviewer chấm khả năng giao nguyên văn trên TH-92. Không có lần gọi candidate nào trên PH-68, CD-39 hoặc HS-94 trong nhiệm vụ này.
