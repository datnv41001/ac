# AMC-SALES-WITHDRAWN-BASIS-01

1. ID — AMC-SALES-WITHDRAWN-BASIS-01.
2. Bối cảnh — YQ-830 trên 6623afca giữ cả 24 dung tích. Mười ca đủ hai căn cứ, 12 câu ghép có nguồn thuộc tính.
3. Người dùng — Sales cần báo ngay phần có nguồn. Catalog cần nhận đúng chứng từ còn thiếu.
4. Tham chiếu — SALES-ADVICE/1, điểm YQ-830 ae2c9a08dd72dbc45f8695852fa676bf167f1099de025a90e997a47f9b5a563e.
5. Baseline — datnv41001/ac, research/amc-sales-dual-clearance, 6623afca4522cda3902e876445511b807c33efd6.
6. Phạm vi — Nhận biết tên vạch, thuộc tính đi kèm, chỉ thị rút nguồn và chứng từ thay thế độc lập.
7. Ngoài phạm vi — Lượt kín, điểm đã khóa, quyền phát hành và production.
8. Hành vi — Kiểm dòng đo và quyền riêng theo khách, ngày, đợt, vạch và cấu hình.
9. Kỹ thuật — Python chuẩn; giữ nguyên contract, cổng policy và receipt.
10. Nghiệm thu DEV — Có hai căn cứ thì trả đúng số và nguồn; nếu thiếu thì chỉ chuyển phần thiếu. Trả thuộc tính có nguồn và giữ điều kiện kiểm tra.
11. Test — RED/GREEN với sản phẩm mới, hai dạng câu, nguồn phụ thuộc, thiếu phạm vi, hết hạn, quyền tư vấn, hồi quy trên dữ liệu đã biết.
12. An toàn — Fixture tổng hợp, worker DEV offline, không mở lại quyền holdout.
13. Tài liệu — HANDOFF và roadmap nêu giới hạn kiểm định.
14. Bằng chứng — First return, checksum, frozen candidate và diff so với bằng chứng khóa.
15. Bàn giao — Reviewer kiểm từng trường. Giữ candidate cha và các archive gốc để đối chiếu; không mở lượt kín mới.
