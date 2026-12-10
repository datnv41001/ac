# Phiếu Catalog khi một bản giao mất quyền QA

| Trường | Quyết định |
|---|---|
| 1. ID | AMC-CATALOG-QUEUE-AUTHORITY-01 |
| 2. Bối cảnh | Reviewer tái lập lỗi một QA mất quyền ở dòng giữa làm biến mất kết quả của hai dòng còn quyền. |
| 3. Mục tiêu | Sales thấy đúng việc Catalog cần làm cho FAQ và Sales, đồng thời biết bản Landing bị từ chối. |
| 4. Căn cứ | Quyết định PO trong chat, [hồ sơ gốc](WECOMMIT-FOLLOWUP.md), báo cáo reviewer có SHA-256 `82f08442b9303381ddb7a62947f564725065f21f6fc895f50b8c01b29a71fbfe`. |
| 5. Baseline | datnv41001/ac, research/amc-wecommit-catalog-queue, `019a7a1a27b98ebf049f14328f477d476080deec`. |
| 6. Phạm vi | Hàng đợi DEV và kiểm quyền khi nhận bản đã QA. |
| 7. Ngoài phạm vi | Đăng nội dung, runtime Studio, CRM, điều phối bền vững và dữ liệu thật. |
| 8. Hành vi | Chỉ mất quyền người duyệt của một bản thì trả trạng thái DENIED cho tham chiếu đó. Sales mất quyền cả scope thì chặn trả nội dung toàn lượt. |
| 9. Ràng buộc | Tái dùng ReviewDesk và bộ quyền hiện hành trong tiến trình Python 3.12.14 stdlib. |
| 10. Nghiệm thu | FAQ và Sales khác chứng từ có hai việc và lời trả bằng đối chứng chạy riêng. Landing chỉ có trạng thái. Cùng edition/việc còn quyền vẫn gom theo quy tắc cũ. |
| 11. Kiểm thử | Thu hồi trước, giữa và ngay trước khi trả kết quả; đổi người QA, nhiều tham chiếu cùng người QA, cấp lại QA sau một lần từ chối; sai scope, nguồn cũ, sửa nội dung và trùng tham chiếu. |
| 12. Bảo mật | Dòng từ chối chỉ giữ nhãn đầu vào và trạng thái. Không trả nội dung, digest, tên QA hay việc Catalog thuộc riêng dòng đó. |
| 13. Tài liệu | HANDOFF, phiếu này và receipt DEV. |
| 14. Bằng chứng | Commit/tree, bản cha nguyên vẹn, log RED/GREEN, đầu ra ba điểm, checksum gói reviewer. |
| 15. Dừng và bàn giao | Dừng nếu cần sửa quyền thật hoặc baseline phát hành. Bản cha là điểm đối chiếu. Reviewer kiểm lượt hỗn hợp và việc Sales mất quyền toàn scope. |

## Đầu ra DEV

| Tình huống | Người có quyền Sales nhận gì |
|---|---|
| Chỉ QA của Landing bị thu hồi khi bắt đầu xét dòng giữa | FAQ giữ phiếu VB-7 lô xanh, dẫn R v3 §2. Sales giữ phiếu VC-8 lô vàng, dẫn R v4 §4. Toàn bộ advice, action, điều kiện báo lại và tham chiếu của hai dòng bằng đối chứng chỉ chứa hai dòng hợp lệ. Dưới khóa Landing chỉ có `{"status":"DENIED"}`. |
| Hai QA khác nhau xác nhận cùng một edition; quyền của một người mất ngay trước khi trả lô | Chỉ tham chiếu còn QA hợp lệ xuất hiện trên phiếu chung. Nếu mọi tham chiếu của phiếu mất quyền thì phiếu bị loại. |
| Thu hồi Sales trước khi đọc, ở dòng giữa hoặc sau dòng cuối ngay trước khi trả | Cả ba phép thử kết thúc bằng `role_denied`. Không trả danh sách, nội dung đã chuẩn bị hoặc trạng thái từng dòng. |
| Mọi quyền còn hiệu lực | Demo SET-47 lô xanh giữ nguyên byte stdout của bản cha, SHA-256 `3b4f033afca439193948f8b30b36713f6f8f67d4eed2a95cfcdf623d9c2f6ca4`. Ba tham chiếu, một việc VB-7. |

Đối tượng `deliveries` dùng cùng các khóa tham chiếu do người gọi cung cấp. Bên đọc kiểm `entry.get("status") == "DENIED"` trước khi đọc advice. Một bản chưa được duyệt, nội dung bị sửa sau duyệt, scope sai hoặc tham chiếu lặp vẫn dừng lượt. Dòng đã từ chối khi tiếp nhận giữ trạng thái đó dù quyền QA được phục hồi sau đó.

**Kiểm lại.** Từ gốc checkout chạy `python -I -S -B -X utf8 research/sales_advice/test_catalog_queue.py`. Tùy chọn `--authority-demo` xuất [lô hỗn hợp và đối chứng chạy riêng](../evaluation/work-order-context/catalog-queue-authority-dev.json); `--demo` xuất ca gốc. RED trên implementation cha có 3 error và 2 failure ở các kỳ vọng mới. GREEN có 17 test hàng đợi và 28 test hồi quy đạt. Interpreter stdlib thiếu pytest nên chưa có kết quả toàn repo. Đây là cơ chế nhận một lô DEV trong bộ nhớ; quyền được đối chiếu đến thời điểm trả kết quả trong lần gọi đồng bộ.

**Câu hỏi cho reviewer.** Có dữ liệu riêng của Landing trong phiếu dùng chung hoặc trong kết quả Sales sau thu hồi toàn scope không? Khi so với việc chạy riêng từng dòng còn quyền, còn thiếu việc, nguồn hay điều kiện để Sales báo lại không?
