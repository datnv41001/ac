# AMC-SALES-READING-VALIDATION-01

| Trường | Phạm vi |
|---|---|
| Task ID | AMC-SALES-READING-VALIDATION-01 |
| Bối cảnh | AR-68 có 40/40 quyết định đúng, nhưng 6/40 câu cần người biên tập sửa. |
| Mục tiêu nghiệp vụ | Sales giải thích được mình đang chờ gì. Catalog tra dòng ký đã có và phân xử các giá trị khác nhau trong một lần. |
| Tham chiếu | SALES-ADVICE/1, SIGNED-RECORD.md, phiếu điểm reviewer SHA-256 f9ada6aaf52c6ed36edfd9abfe8dd6780683faf7ec48cb01e30ca81094cf61fb. |
| Baseline | datnv41001/ac, research/amc-sales-signed-record, 20c3bf5e66adbc8122512299eba58d3b9ed29c27. |
| Phạm vi | Câu đơn và ghép của field_unreadable, three_values và missing_grant. |
| Ngoài phạm vi | Thay đổi quyết định, claim, workflow phát hành, dữ liệu thật hoặc kết quả holdout. |
| Yêu cầu | Giữ dòng ký có số khi ô số chưa đọc được. Tra vị trí, đối chiếu tình trạng ô và xác thực nguồn hiện hành. Nêu cả phiếu gộp khi có giá trị thứ ba. Hẹn một lần về revision dòng ký và quyền đúng ngày sau lệnh dừng. |
| Ràng buộc | Candidate nghiên cứu tất định, Python 3.12.14 standard library, quyền và schema kế thừa. |
| Nghiệm thu | Sales giữ số tranh chấp và trả thuộc tính độc lập có nguồn. Phiếu nội bộ ghi được số để xác thực. Phiếu đã đạt của hai cặp chỉ sai lời khách được giữ nguyên byte. |
| Kiểm thử | RED trên bản cha, GREEN trên candidate, câu đơn/ghép, đổi thứ tự nguồn, đơn vị L/mL, khác đợt, sai đơn vị, hạn quyền, dòng chưa ký và ghi chú ràng buộc. DEV mới dùng bình chia hồ vải DH-42. |
| Bảo mật | Chỉ DEV tổng hợp qua bộ chạy cục bộ có guard và giới hạn thời gian. |
| Tài liệu | HANDOFF và AMC-ROADMAP ghi bước chấm tiếp theo. |
| Bằng chứng | Commit/tree, Git bundle, test receipt, byte đầu vào/đầu ra CLI, đối chiếu từng trường, manifest và checksum hai archive lịch sử. |
| Dừng và bàn giao | Dừng bàn giao nếu mất nguồn, sai quyền, sai checksum hoặc có thay đổi chưa giải thích được. Giữ revision cha. Reviewer chấm khả năng dùng ngay trên first return đã khóa. |
