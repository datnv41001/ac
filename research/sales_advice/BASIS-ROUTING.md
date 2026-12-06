# AMC-SALES-BASIS-ROUTING-01

1. ID — AMC-SALES-BASIS-ROUTING-01.
2. Bối cảnh — Reviewer yêu cầu sửa 12 câu NQ-74 giữ số đúng nhưng giao quá rộng hoặc thiếu căn cứ.
3. Mục tiêu — Sales nói đúng lý do chờ, Catalog chỉ xử lý phần nguồn hoặc quyền còn thiếu.
4. Căn cứ — SALES-ADVICE/1, phiếu điểm cha 18f29fb8cd9f4c203331c6c0be19d32f3ffdfbc8a5f5505aafecef5007c3877b.
5. Baseline — datnv41001/ac, research/amc-sales-independent-row, 175ac581492f2e7c71ad3adcbb386b7f7b5d7e93.
6. Phạm vi — Sáu hồ sơ, hai cách hỏi, dữ liệu DEV.
7. Ngoài phạm vi — Holdout, model, production, thay quyền.
8. Hành vi — Xác thực dòng đo theo nguồn thực, ưu tiên DV độc lập; khi DV đã đủ, chỉ giải quyết KP cho đúng ngày và vạch.
9. Kỹ thuật — Giữ schema và cổng quyền, Python chuẩn.
10. Nghiệm thu — Giữ đúng quyết định, qualifier và trị số nội bộ. Ba trường dùng được riêng.
11. Kiểm thử — RED/GREEN, đối chứng DEV mới, thứ tự nguồn, hồi quy CLI.
12. An toàn — Worker DEV hạn chế, không mở dịch vụ.
13. Tài liệu — HANDOFF và roadmap.
14. Bằng chứng — Git lock, stdin, first return, receipt, diff và manifest.
15. Dừng và bàn giao — Dừng khi sai nguồn hay quyền. Giữ bản cha và hồ sơ VT-93/RV-63. Reviewer quyết định mức dùng ngay.
