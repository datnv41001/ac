# Sales sử dụng kết luận đối soát đã phát hành

1. **Task** AMC-SALES-SIGNED-READING-01.
2. **Bối cảnh** Bộ RV-63 đã khóa có 24 HOLD, bao gồm 10 ca đủ căn cứ và 10 ca trả được một phần.
3. **Mục tiêu** Sales trả đúng số được phép, màu và khối lượng độc lập. Catalog nhận đúng chứng từ cần bổ sung.
4. **Căn cứ** SALES-ADVICE/1, [điều kiện báo lại](CONFLICT-RESUME.md), review HOLDOUT-01 và yêu cầu PO.
5. **Baseline** datnv41001/ac, research/amc-sales-conflict-resume, `bd1ab438c2f1386ad061163cdabfc2ea623b7765`.
6. **Phạm vi** Nhánh nghiên cứu, xử lý câu hỏi theo đợt/ngày, cấu hình, bộ phận, biên bản chốt và phiếu chuyển tin.
7. **Ngoài phạm vi** Chạy lại bộ kín, thay kết quả lịch sử, thay quyền hoặc dữ liệu kinh doanh.
8. **Chức năng** Biên bản chốt đúng phạm vi và đủ quyền cho phép báo số. Phiếu chuyển tin thiếu vị trí chỉ tạo việc lấy vị trí chính thức. Phần có nguồn vẫn trả.
9. **Ràng buộc** Python 3.12.14, thư viện chuẩn, JSON CLI hiện hữu.
10. **Nghiệm thu** Kiểm câu khách, claim, người nhận, việc và điều kiện báo lại. Dừng số khi sai nguồn, quyền, vạch hoặc ngày.
11. **Test** DEV sản phẩm khác, hai cách hỏi, ca thuận/nghịch theo chứng từ, kiểm bất biến khi đổi thứ tự và hồi quy Sales.
12. **Bảo mật** Dữ liệu tổng hợp. Worker cục bộ chặn socket và tiến trình con.
13. **Tài liệu** HANDOFF, lộ trình và hồ sơ này.
14. **Bằng chứng** RED/GREEN, CLI input/first return/exit, source hash, Git bundle, manifest và pin.
15. **Dừng và bàn giao** Giữ đầu ra âm nếu sai quyền hoặc lộ số. Hoàn tác bằng pin baseline. Reviewer nhận gói public DEV, tự đánh giá câu khách và phiếu Catalog.

## Vì sao bản cha giữ toàn bộ 24 ca

Đối chiếu tĩnh 24 first return đã khóa với các nhánh trong `advice.py`. Ở 12 câu hỏi đặt trường trước SKU, `identity` bỏ mã đợt nhưng để lại chữ “cho” sau biến thể. `variant_descriptor` do đó tìm một biến thể sai và kết thúc trước khi xét các trường khác. Ở 12 câu còn lại, `SETUP_VERB` thiếu “gài” và `AS_OF` chỉ nhận ngày có từ dẫn. Đuôi “cho đợt …, ngày …” còn lẫn trong yêu cầu dung tích. Cả 12 đi vào nhánh giữ số khi chưa phân tích được yêu cầu.

Ở câu ghép, bộ tách câu giữ “Cho tôi cả màu …” sau dấu chấm trong mệnh đề trước. Phạm vi mang tên bộ phận chưa được đối chiếu với trường màu, còn “khối lượng của …” không khớp tên trường nguồn. Sau khi phân tích được câu hỏi, bản cha vẫn tìm số đo ở câu đầu của phiếu. Trên biên bản đã ký, câu đầu giới thiệu hai phiếu cũ; câu kết luận mới mang số được báo. Phiếu tiến độ thiếu vị trí nguồn cũng chưa có đường chuyển việc riêng.

## Hai đầu ra để reviewer đối chiếu

Trên LX-85, đợt KC-28 ngày 17 tháng 8, khi gài cốc ở ngàm ngoài, phiếu SR chốt 599 mL tới vạch kiểm sâu. Candidate kiểm câu ký chốt, các phiếu lịch sử được dẫn, giá trị và đơn vị, cấu hình, revision, vị trí, ngày và quyền GP. Đầu ra CLI `DEV-SR-599` trả 599 mL từ SR và dẫn GP. Đối chứng SR chốt 613 mL trả 613 mL.

Ở `DEV-SETTLE-locator-1-1`, phiếu TN chép số và thiếu vị trí dòng kết luận trong biên bản revision V9. Candidate giữ dung tích và dẫn TN cho Catalog lấy đúng vị trí đó. Cả hai lời khách đều trả bờ chắn xám bạc chỉ áp dụng cho mép ngoài và cốc rời 61 g khi khô, đã tháo vít.

## Kiểm và giới hạn

25 hồ sơ chứng từ × hai thứ tự câu × hai dạng câu hỏi, cộng hai đối chứng SR. Bản cha trả 102 HOLD trên bộ DEV. Candidate đạt kiểm tra CLI của 102 ca, gồm 22 ANSWER, 40 PARTIAL và 40 HOLD. Cả 52 câu ghép trả hai dữ kiện độc lập đúng qualifier. 60 và 248 đầu ra hồi quy DEV công khai khớp từng byte với bản cha. Bộ 274 unittest Sales đạt. Phép gọi pytest toàn ứng dụng dừng do môi trường thư viện chuẩn thiếu pytest.

Ca âm bao gồm sai đợt, ngày chốt tương lai, phiếu lịch sử khác SKU, sai cấu hình, bản chốt hết hiệu lực, trích đoạn sai giá trị, lệnh dừng bổ sung và xung đột mới. Trường locator rỗng vi phạm schema. Vị trí của phiếu chuyển tin chỉ dùng để tra cứu phiếu chuyển tin. Candidate hỗ trợ tập cấu trúc chứng từ đã kiểm trên DEV. Khả năng trên sản phẩm và cách diễn đạt mới chờ kiểm định độc lập. Chưa đo mức sử dụng tại doanh nghiệp.

Gói reviewer gồm `run_dev.py`, `compare_cli.py`, `public_regression.py`, stdin/stdout và receipt. Dùng Python 3.12.14 với `-I -S -B -X utf8` cho DEV. RV-63 tại `bd1ab438` có ZIP first return SHA-256 `af44dbc2795e6bedf834cda713d676a52d1107ee87076a0b2db168c70a30b73d`.
