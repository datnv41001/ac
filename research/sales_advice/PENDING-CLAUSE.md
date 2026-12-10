# AMC-SALES-PENDING-CLAUSE-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-PENDING-CLAUSE-01 |
| Bối cảnh | Hai first return PR-56, câu đơn và ghép của hồ sơ opaque, giữ số đúng nhưng chuyển Catalog sang phân xử cả NF gộp và BW ký bằng g. |
| Mục tiêu | Sales hẹn đúng căn cứ còn thiếu. Catalog xác minh nội dung và phạm vi điều khoản với dòng định dùng. |
| Tham chiếu | SALES-ADVICE/1; báo cáo AMC-SALES-READING-ANNEX-01; phiếu điểm SHA-256 `1da17e48fa14d4eea2717f91eac3fcb44b8cebb2cd72de89463e853a232aec1e`. |
| Baseline | datnv41001/ac, research/amc-sales-reading-annex, e461f28b87a79da78b40c1ff934a7aa7edf974cb. |
| Phạm vi | Câu ghi nhận điều khoản vẫn chờ xác nhận trên hồ sơ có lệnh dừng và chứng cứ đo. |
| Ngoài phạm vi | Thay đổi policy, workflow phát hành, giao dịch, qualification và holdout. |
| Yêu cầu | NF K7 dẫn đúng hai việc. Nếu CA đủ, dùng CA/AL cho 14/5. Khi cả hai dòng đủ và vẫn lệch, chốt một nguồn có thể truy vết. |
| Kỹ thuật | CLI tất định, standard library Python 3.12.14, dữ liệu mô phỏng. |
| Nghiệm thu | Mỗi trường đọc riêng thể hiện đúng việc, giữ kín số khi chờ và bảo toàn thuộc tính đủ căn cứ. |
| Kiểm thử | RED/GREEN, hồ sơ DEV sản phẩm khác, kiểm nguồn, quyền, đơn vị, một hoặc hai dòng dùng được, thông tin còn thiếu và thứ tự chứng từ. |
| An toàn | Guard DEV, không kết nối dịch vụ và bảo toàn archive VT-93, RV-63. |
| Tài liệu | HANDOFF.md, docs/AMC-ROADMAP.md và hướng dẫn đọc first return. |
| Bằng chứng | Commit/tree, bundle, log test, input/first return/receipt CLI, danh sách thay đổi, SHA-256 và manifest. |
| Dừng và bàn giao | Truy lỗi nếu mất biên nhận, lộ số hoặc sai quyền; giữ bản cha để rollback. Reviewer chấm mức dùng ngay của ba trường. |
