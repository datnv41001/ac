# AMC-SALES-SIGNED-DISPUTE-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-SIGNED-DISPUTE-01 |
| Bối cảnh | Reviewer chấp nhận 40/42 câu DEV TR-59. Hai câu actual_dispute có quyết định đúng nhưng đưa thêm số của phiếu gộp và dòng khối lượng vào việc phân xử. |
| Mục tiêu | Sales hẹn đúng việc để khách biết khi nào nhận được số. Catalog nhận một lần phân xử, kèm điều kiện sử dụng kết quả. |
| Căn cứ | Contract Sales Advice v1, READING-RELEASE.md và phiếu điểm 257f3aa9eee5f13fe60ddf047061082d689b882dbe44cdf0c709c0556eeee5b9. |
| Baseline | datnv41001/ac, nhánh research/amc-sales-reading-release, 31c76e250b12ed9ad29e2ce931f08f05137452e8. |
| Phạm vi | Câu đơn và câu ghép có xung đột giữa các dòng dung tích riêng và có yêu cầu rà quyền. |
| Ngoài phạm vi | Lượt thử kín, giao dịch, hệ thống sản xuất và tích hợp baseline đã phát hành. |
| Hành vi | Dẫn từng giá trị, đơn vị và dòng ký. Chốt một số đo, kiểm văn bản mở lại cho ngày hỏi sau lệnh áp dụng. Chỉ rà quyền theo chỉ dẫn khi chọn quyền đó. |
| Ràng buộc | CLI JSON, standard library Python 3.12.14, đối chiếu dữ liệu tổng hợp trong môi trường DEV hiện hữu. |
| Nghiệm thu | Hai câu TR-59 đạt cả ba trường. Giữ HOLD/PARTIAL, giữ số đang tranh chấp nội bộ. Câu ghép trả đúng màu và khối lượng có nguồn. |
| Kiểm thử | RED/GREEN, đảo thứ tự nguồn, kiểm ngày và phạm vi, số tương đương, xung đột thật, quyền đã mở lại và quyền còn thiếu. So sánh CLI với output cha. |
| An toàn | Policy, qualifier, provenance và quyền chỉ dùng đúng phạm vi. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md. |
| Bằng chứng | First return, argv và trạng thái tiến trình, khóa commit/tree, manifest, phiếu đối chiếu. Công Sales/Catalog thực tế chưa đo. |
| Dừng và bàn giao | Dừng nếu báo số vượt quyền hoặc mất căn cứ nguồn. Rollback về commit cha. Gửi reviewer chấm, bảo toàn archive VT-93 và RV-63. |
