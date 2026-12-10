# AMC-SALES-LOCATOR-AUTHORITY-01
1. Task ID — AMC-SALES-LOCATOR-AUTHORITY-01.
2. Bối cảnh — Reviewer xác định mười câu TD-78 giữ số đúng nhưng chưa giao đúng việc.
3. Mục tiêu — Sales giải thích được việc chờ. Catalog xác minh đúng nguồn và quyền.
4. Căn cứ — SALES-ADVICE/1, SCORECARD của bản cha, SHA-256 549240ff5b1d743b4ef758780c93107180aafb345e0230276df2cc78855e440f.
5. Baseline — datnv41001/ac, research/amc-sales-index-clearance, 6a9a1b138db510864cea6511625c49dfbacd139f.
6. Phạm vi — DEV cho dòng ký thiếu vị trí khi có chỉ thị cấm.
7. Ngoài phạm vi — Sản xuất, sửa quyền hoặc điểm holdout.
8. Yêu cầu — Tách phụ thuộc của dòng đo khỏi quyền, tra dòng ký và xử lý mâu thuẫn có điều kiện.
9. Kỹ thuật — Dùng quy tắc và phép đổi đơn vị hiện hữu, Python chuẩn.
10. Nghiệm thu — Đọc riêng lời Sales, phiếu và điều kiện. Không lộ số chưa xác thực.
11. Test — RED/GREEN, đối chứng nguồn và quyền, DEV mới cùng hồi quy đầu vào cũ.
12. An toàn — Chỉ fixture tổng hợp trong worker DEV, bảo toàn VT-93/RV-63.
13. Liên tục — Cập nhật HANDOFF và lộ trình.
14. Bằng chứng — Commit, tree, receipt, first return, sai khác theo trường và manifest.
15. Giao — Independent Reviewer xác nhận tính dùng được. Dừng nếu có sai quyền hoặc sai dữ kiện. Bản cha là điểm quay lại.
