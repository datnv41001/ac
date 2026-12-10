# AMC-SALES-SCOPED-FACTS-01

1. **Task ID** · AMC-SALES-SCOPED-FACTS-01.
2. **Bối cảnh** · R2 có 0/12 bản dùng ngay. Ca 04 bỏ qua hai mã thẻ còn hiệu lực trong cùng phạm vi.
3. **Nghiệp vụ** · Sales cần trả phần đã biết và gửi đúng vấn đề cho Catalog.
4. **Tham chiếu** · SALES-ADVICE/1, rubric nghiên cứu Sales Advice, kết luận AI reviewer R2 và quyết định PO ngày 03/12/2026.
5. **Mốc so sánh** · datnv41001/ac, research/amc-editor-claim-01, 96edee286a1480ce7f0d8271c6677998e3679eae.
6. **Phạm vi** · Candidate tất định riêng cho định danh biến thể, tra trường mô tả và xử lý từng phần câu hỏi.
7. **Ngoài phạm vi** · Workflow phát hành, model, R1/R2, dữ liệu doanh nghiệp và giao việc thật.
8. **Chức năng** · Khi hai phiếu cùng hiệu lực bất nhất, giữ quyết định và nêu SKU, phạm vi, trường, hai giá trị, phiếu cùng revision/vị trí và điều kiện Catalog được chốt. Trả ngay phần độc lập có nguồn.
9. **Kỹ thuật** · Giữ CLI, schema, Python 3.12.14 stdlib và bước kiểm digest/quyền hiện có.
10. **Nghiệm thu DEV** · HOLD cho trường mâu thuẫn, PARTIAL cho câu hỏi hỗn hợp, ANSWER khi mọi phần đã được xác nhận; mỗi claim truy được nguồn.
11. **Phép thử** · Dữ liệu tổng hợp mới, RED trước patch, hồi quy Sales/Catalog/Content/Landing hiện có. So sánh qua CLI.
12. **An toàn** · Kiểm phạm vi và SKU, nguồn hết hiệu lực, trích dẫn thiếu căn cứ, chính sách chưa xác nhận. Chạy cục bộ với guard, không dịch vụ ngoài.
13. **Tài liệu** · Handoff và điểm tiếp tục trong lộ trình.
14. **Bằng chứng** · DEV input/output, log RED/GREEN, digest và Git candidate. R2 là kết quả lịch sử.
15. **Dừng, hoàn tác, bàn giao** · Dừng trước phát hành hoặc kiểm định mới; nhánh nghiên cứu tách khỏi bản đã khóa. Reviewer quyết định việc đánh giá độc lập tiếp theo.

## Kết quả qua CLI trên DEV

| Dữ kiện cho Sales | Candidate 96edee28 | Candidate mới |
|---|---|---|
| Hai phiếu hiện hành cho cùng bản phủ men lì của TRU-85 | HOLD vì cho rằng thiếu biến thể | HOLD. Phiếu giao Catalog ghi LM8 theo PA v3 §2 và HQ4 theo PB v6 §8. Catalog cần xác nhận mã và phiếu áp dụng. |
| Khách hỏi thêm kiểu khóa, trong khi mã thẻ còn tranh chấp | HOLD cả câu hỏi | PARTIAL. Sales có thể nói “Nắp dùng chốt xoay. Chỉ áp dụng cho nắp trưng bày.” Nguồn PC xác nhận phần này. |
| Cùng câu hỏi, chỉ còn một mã thẻ hiện hành đúng phạm vi | HOLD | ANSWER về cả chốt xoay và mã thẻ LM8. |

Chạy với CPython 3.12.14 trong môi trường DEV offline. Bảy phép thử trong nhóm RED đầu tiên thất bại tại mốc cũ. Bộ cuối đạt 102/102 unittest Sales, gồm 23 phép thử mới. Kiểm tra bàn giao thùng hỗn hợp ghi nhận 27 ca và 10 đối chứng âm; các ca này nằm trong suite trên. Ba ca DEV công khai ban đầu có stdout khớp nguyên byte giữa hai revision. Bộ pytest toàn ứng dụng chưa chạy được trong interpreter stdlib vì thiếu pytest.

Để kiểm riêng lớp quyết định trong môi trường DEV đã duyệt, chạy `python -I -S -B -X utf8 research/sales_advice/test_scoped_facts.py`. Entry point thực vẫn là `research/sales_advice/advice.py`, JSON qua stdin/stdout. [Mẫu đầu ra CLI của ca trả lời từng phần](SCOPED-FACTS-DEV.json).

**Điểm reviewer cần thử tiếp.** Đưa hai phiếu mới có cùng giá trị nhưng khác điều kiện, hoặc một câu hỏi gồm phần biết và một trường thuộc kênh khác. Kiểm lời nói với khách và phiếu chuyển đúng người bằng từng nguồn. Từ vựng, cách viết phạm vi tự do và câu hỏi nhiều biến thể còn giới hạn. Chưa đo mức dùng ngay của bản mới trên dữ liệu độc lập hoặc công việc thật.
