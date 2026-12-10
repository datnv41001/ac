# AMC-SALES-REFERENCE-MEANING-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-REFERENCE-MEANING-01 |
| Bối cảnh | Trên KN-48, reviewer chấm 32/36 câu dùng ngay. Hai câu giữ thừa 703 mL khi vị trí của CX chưa ghi. Hai câu có mục tra PY giữ số đúng nhưng giao việc chưa đủ. |
| Mục tiêu nghiệp vụ | Sales trả ngay phần đã xác minh. Catalog nhận một yêu cầu có hai dòng ký, chênh lệch và quy tắc chọn nguồn khi cần phân xử. |
| Nguồn chuẩn | SALES-ADVICE/1 và phiếu điểm độc lập tại SHA-256 `2bf0694580fb5717223abba77bbbfacbb7731b2f33fc165a389a4f74b7f2fb1e`. |
| Bản cha | datnv41001/ac, research/amc-sales-reading-independence, `efdedf4711f47d048839342aced79b951378ee0b`, tree `6968a6f807daa8995fe4306a39bc403688f83151`. |
| Phạm vi | Đánh giá cách ghi căn cứ trong tiêu đề phiếu đo khi có lệnh hạn chế nguồn, một dòng đo độc lập và số liệu khác nhau. |
| Ngoài phạm vi | Thay runtime, tái chạy ca kín, nghiệm thu bởi người dùng doanh nghiệp. |
| Hành vi | Nếu MN theo PY, dùng dòng ký BV và quyền LA. Nếu MN chỉ có mục tra PY, giao hai dòng và độ lệch cho Catalog. Nếu Catalog xác minh MN thực sự dựa vào PY bị cấm, dùng BV với LA. |
| Ràng buộc kỹ thuật | CLI JSON, Python 3.12.14 standard library. Kiểm điều kiện chọn dòng và hiệu lực quyền tại ngày hỏi như bản cha. |
| Nghiệm thu | 703 mL, đúng vạch và ngày 18/11 khi BV/LA đủ. Khi giữ số, lời khách nêu lý do. Phiếu và điều kiện đọc riêng có MN 687 mL, BV 0,703 L, lệch 16 mL, revision, vị trí và một lần đối soát. Câu ghép giữ qualifier của nắp và đai. |
| Kiểm thử | RED trên bản cha, GREEN trên candidate, bộ unit Sales, CLI hồi quy toàn bộ input DEV kế thừa. 32 câu CP-84 bao phủ tiêu đề, đơn vị, thứ tự nguồn, dòng thứ ba, quyền, đợt và policy. |
| An toàn | Dữ liệu tổng hợp. Worker DEV chạy với môi trường thu gọn và guard cục bộ. Đọc checksum hai archive VT-93/RV-63. |
| Hồ sơ | HANDOFF.md và docs/AMC-ROADMAP.md ghi điểm đọc tiếp. |
| Bằng chứng | Git bundle, commit/tree, input, stdout, stderr, receipt, điểm cha, bản diff từng ca, manifest và SHA-256 của ZIP. |
| Dừng, rollback và bàn giao | Dừng bàn giao nếu sai checksum hoặc không giải thích được sai khác. Có thể quay về commit cha. Reviewer quyết định mức dùng ngay từ các first return đã khóa. |
