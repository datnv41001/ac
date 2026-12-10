# AMC-SALES-DUAL-CLEARANCE-01

1. ID — AMC-SALES-DUAL-CLEARANCE-01.
2. Bối cảnh — Hai lời Sales AX-83 nối quyền với riêng nhánh thay dòng đo.
3. Mục tiêu — Khách hiểu cả hai căn cứ cần có trước khi Sales được báo dung tích.
4. Nguồn — Phiếu điểm reviewer 02cbe20b526d82f1a40f41ad7e95645f53e72fd3c047444436b6fa5d5e737ad8.
5. Baseline — datnv41001/ac, research/amc-sales-basis-routing, 9418cfeaac13aa95eaf02a9033a73c1beb7120d4.
6. Phạm vi — Lời hẹn khi cả dòng đo và quyền dẫn cùng một nguồn bị dừng.
7. Ngoài phạm vi — Quyết định, claim, phiếu Catalog, điều kiện nội bộ, holdout, baseline phát hành.
8. Hành vi — Cả dòng chọn và quyền chọn phải độc lập với nguồn đó, kể cả khi thay phiếu.
9. Ràng buộc — Dùng logic định tuyến và ngày hiệu lực hiện có, Python chuẩn.
10. Nghiệm thu — Hai lời hẹn rõ khi đọc riêng, thuộc tính phụ giữ nguyên trong câu ghép.
11. Kiểm thử — RED/GREEN, hai dạng câu, đối chứng từng căn cứ và quyền thay, CLI DEV và unit Sales.
12. An toàn — Dữ liệu tổng hợp, worker DEV đã duyệt, không dùng dịch vụ thật.
13. Tài liệu — HANDOFF, roadmap, receipt và điểm tiếp quản.
14. Bằng chứng — Commit/tree, khác biệt từng trường, first return, manifest và checksum.
15. Bàn giao — Dừng nếu sai căn cứ hoặc quyền. Giữ revision cha và hai archive VT-93/RV-63. Reviewer chấm lời khách.
