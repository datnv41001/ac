# AMC-SALES-REFERENCE-SCOPE-01

| Trường | Nội dung |
|---|---|
| 1. ID | AMC-SALES-REFERENCE-SCOPE-01 |
| 2. Bối cảnh | Reviewer chấm 26/32 câu CP-84 dùng ngay. Ba hồ sơ còn lỗi ở cả hai dạng hỏi. |
| 3. Mục tiêu | Sales trả ngay phần đã có quyền và số đo. Catalog chỉ nhận việc xác minh hoặc phân xử cần thiết. |
| 4. Căn cứ | SALES-ADVICE/1, phiếu điểm reviewer SHA-256 `2b202611e4e15a7608bd663f28733edb2c945a12fabf7acc187a28ac275bc08f`. |
| 5. Baseline | datnv41001/ac, research/amc-sales-reference-meaning, `109b13524e72a8d45df67bd5a49c7b4a753d4181`. |
| 6. Phạm vi | Phân biệt mục tra, căn cứ đang chờ xác minh và liên hệ rõ ràng trong chứng từ. Giải thích chứng từ khác đợt trên phiếu Catalog. |
| 7. Ngoài phạm vi | Tích hợp kênh, dữ liệu thật, holdout, thay đổi quyền và workflow. |
| 8. Hành vi | Chỉ mục đơn thuần và quyền đủ thì dùng dòng ký hiện hành. Khi chưa rõ quan hệ và hai số khác nhau, làm rõ quan hệ và chỉ đối soát nếu cả hai nguồn còn đủ. |
| 9. Ràng buộc | Python 3.12.14 stdlib, CLI JSON, giữ quyền theo đợt, vạch, cấu hình, ngày và chính sách. |
| 10. Nghiệm thu | Dùng QR/GV báo 736 mL ngày 17/4 khi DN cũ. Với ghi chú chờ, chọn DN nếu QR dựa vào AJ bị cấm, hoặc đối soát 736/751 mL một lần. Phiếu khác đợt dẫn DN R5 trang 9 ô DN và DX-46/DX-45. |
| 11. Kiểm thử | RED/GREEN, câu đơn và ghép, dữ liệu DEV mới, đảo thứ tự dòng, quyền hết hạn, chỉ dẫn thật, dòng ký không đủ vị trí. Đối chiếu first return lịch sử theo byte. |
| 12. An toàn | Dữ liệu tổng hợp, worker thu gọn môi trường, guard DEV. Bảo toàn VT-93 và RV-63. |
| 13. Tài liệu | HANDOFF, roadmap và hồ sơ này. |
| 14. Bằng chứng | SHA/tree, manifest, receipt CLI, bản đầu cho reviewer và sai khác so với bản cha. |
| 15. Dừng và giao | Giữ kết quả âm. Dừng bàn giao nếu mất nguồn hoặc quyền. Bản cha là điểm rollback, reviewer chấm các trường bằng chứng DEV. |

**Cách kiểm.** Tại checkout, dùng worker DEV với Python 3.12.14 và chạy `research/sales_advice/test_reference_scope.py`. Ca mới BN-62 có 13 hồ sơ, hai cách hỏi. Nguồn LC 802 mL và BK 0,819 L chênh 17 mL. Các phép thử đổi vị trí mã YN giữa tiêu đề và vị trí nguồn, cho BK khác đợt hoặc hết hiệu lực, hạn chế chính quyền VP, đảo thứ tự chứng từ và hỏi thêm nắp, đai. Kiểm toàn bộ test Sales và phát lại CLI trên các đầu vào DEV của candidate cha. Mức dùng ngay của câu tư vấn do reviewer đánh giá.
