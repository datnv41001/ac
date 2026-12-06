# AMC-SALES-READING-INDEPENDENCE-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-READING-INDEPENDENCE-01 |
| Bối cảnh | Reviewer chấm 28/36 câu UF-53 dùng ngay. Hai câu giữ thừa dung tích và sáu câu thiếu chỉ dẫn để Sales và Catalog xử lý. |
| Mục tiêu | Báo được số từ dòng ký độc lập có quyền. Khi phải giữ số, giao đúng một việc kiểm dòng hoặc phân xử giữa các dòng còn đủ điều kiện. |
| Tham chiếu | Contract SALES-ADVICE/1, phiếu điểm AMC-SALES-INDEPENDENT-BASIS-01 SHA-256 `570273360603b84cffdaf0d2c664d1b36f27688012a22d450ecc60355beba977`. |
| Baseline | Candidate nghiên cứu `389734584fc30a86a8952d683133a607ff7ac5eb`, tree `cf567643cf02215cafc3a6c7b418a1e1d7bd9fa8`. |
| Phạm vi | Tám câu đơn và ghép của bốn hồ sơ UF-53 về căn cứ của dòng đo. |
| Ngoài phạm vi | Runtime phát hành, ca kín lịch sử, xác nhận sử dụng và nghiệm thu của người thật. |
| Yêu cầu | Dùng KL/MT khi chỉ DV phụ thuộc UX. Phân xử hai dòng độc lập lệch 14 mL một lần. Chỉ tra vị trí AH nếu cần lệnh. Khi mọi dòng hiện hành đều dẫn UX, kiểm căn cứ của một dòng chọn dùng trước khi tìm nguồn khác. |
| Thiết kế | Lọc các dòng theo SKU, vạch, cấu hình, đợt và nguồn hiện hành. Khi trị số mâu thuẫn, dùng tiêu đề thể hiện rõ phụ thuộc và lệnh truy vết được để loại dòng khỏi việc so số. Xác minh quyền riêng tại ngày hỏi. Điều kiện kiểm dòng và nguồn dự phòng xuất hiện ở cả phiếu và điều kiện báo lại. |
| Nghiệm thu | Hai câu báo ngay dẫn đúng KL/MT và ngày 16/7. Sáu câu còn lại giữ kín số. Câu ghép vẫn trả màu nắp và khối lượng đai có qualifier. Reviewer chấm từng trường. |
| Kiểm thử | RED/GREEN, toàn bộ unit test Sales, đối chiếu stdout CLI với archive cha. KN-48 gồm 18 hồ sơ và 36 câu, kiểm dẫn chiếu thực sự, nhắc mã trong tiêu đề, mã có hậu tố, dữ liệu thiếu, nguồn thay thế, ba dòng đo và quyền theo ngày. |
| An toàn | DEV tổng hợp, Python 3.12.14 standard library, guard cục bộ, đối chiếu archive VT-93 và RV-63 bằng SHA-256. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md ghi điểm tiếp quản cho phản biện tiếp theo. |
| Bằng chứng | Git bundle, khóa commit/tree, checksum, input, stdout, stderr, receipt, sai khác từng trường và các kết quả kiểm thử. |
| Dừng và bàn giao | Lưu toàn bộ first return. Reviewer chấm 8 câu UF-53 và 36 câu KN-48 từ ZIP đã niêm phong, xác định từng trường còn phải sửa. |
