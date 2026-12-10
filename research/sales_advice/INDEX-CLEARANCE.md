# AMC-SALES-INDEX-CLEARANCE-01

| Trường | Nội dung |
|---|---|
| 1. ID | AMC-SALES-INDEX-CLEARANCE-01 |
| 2. Bối cảnh | Reviewer chấm BN-62 đúng quyết định 26/26 nhưng còn bốn câu cần chỉnh hướng xử lý cho người nhận. |
| 3. Mục tiêu | Sales giữ kín trị số còn thiếu truy vết. Catalog chỉ xử lý đúng việc còn thiếu để Sales báo lại. |
| 4. Căn cứ | SALES-ADVICE/1 và phiếu điểm cha SHA-256 `a19e675107ae5c90c91222823d9913ac6951782ea8d4c87f76a266a440fa4691`. |
| 5. Baseline | datnv41001/ac · research/amc-sales-reference-scope · `0f93110f4e2a12cf713a511718a3cb203c09cde8`. |
| 6. Phạm vi | Dòng dung tích riêng có mục tra trong tiêu đề khi chưa có vị trí dòng ký hoặc chưa có quyền dùng số tại ngày hỏi. |
| 7. Ngoài phạm vi | Runtime ứng dụng, sản xuất, thay đổi quyền, holdout. |
| 8. Hành vi | Thiếu vị trí LC D6 thì tìm và xác thực đúng dòng ký, dùng VP ngày 11/7. Nếu VP hết hạn, giữ lời Sales và chỉ yêu cầu quyền đúng ngày sau lệnh GX. |
| 9. Kỹ thuật | Tái sử dụng kiểm phạm vi, chữ ký, đơn vị, revision, chính sách và ngày hiệu lực. Python 3.12.14 stdlib, JSON CLI. |
| 10. Nghiệm thu | Đúng lời khách, phiếu và điều kiện đọc riêng. Giữ kín dung tích, bảo toàn màu nắp và khối lượng đai cùng qualifier ở câu ghép. |
| 11. Kiểm thử | RED/GREEN, DEV mới, câu đơn/ghép, đảo thứ tự nguồn, quyền thiếu/hết hạn/gắn mã, dòng ký mâu thuẫn hoặc phụ thuộc thật. So byte các first return DEV cũ. |
| 12. An toàn | Dữ liệu tổng hợp, worker giới hạn môi trường, guard DEV; chỉ đọc checksum của VT-93 và RV-63. |
| 13. Tài liệu | HANDOFF, roadmap và hồ sơ này. |
| 14. Bằng chứng | Commit/tree, input, first return, digest, receipt của từng tiến trình và diff trường theo phiếu chấm cha. |
| 15. Dừng và giao | Dừng bàn giao nếu sai nguồn hoặc quyền. Có thể quay lại commit cha. Reviewer chấm độc lập mức dùng ngay. |
