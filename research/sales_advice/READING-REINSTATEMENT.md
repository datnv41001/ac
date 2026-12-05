# AMC-SALES-READING-REINSTATEMENT-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-READING-REINSTATEMENT-01 |
| Bối cảnh | Reviewer chấm 30/36 câu RT-84 dùng ngay. Sáu câu còn lại giữ số đúng nhưng giao việc thừa hoặc bỏ sót hiệu chuẩn. |
| Mục tiêu nghiệp vụ | Sales chỉ hẹn việc thật sự còn thiếu. Catalog có thể chọn một dòng đo hợp lệ và biết khi nào được báo lại. |
| Tham chiếu | Contract Sales hiện hành, DISPUTE-SCOPE.md và phiếu điểm reviewer SHA-256 `4ee0057aae78c13e161243cef328fda8d60b69c15bea2edc9e248831eb5b19b5`. |
| Baseline | datnv41001/ac, nhánh nghiên cứu amc-sales-dispute-scope, commit `653058e916612335e1370c468aca9a91919ef20a`. |
| Phạm vi | Ba hồ sơ RT-84 có quyền LE ngày 17/9, mỗi hồ sơ một câu đơn và một câu ghép. |
| Ngoài phạm vi | Holdout, thay đổi quyền nguồn, runtime phát hành và production. |
| Yêu cầu chức năng | Khi FN dừng DJ/VX, mở lại một dòng được chọn hoặc lấy dòng độc lập. Chỉ đối soát khi các dòng được phép dùng đồng thời và vẫn lệch. Loại VX của PV-36 khi khách hỏi PV-63. Làm rõ điều kiện hiệu chuẩn của cấu hình trước khi dùng VX. |
| Ràng buộc kỹ thuật | Giữ CLI JSON và cơ chế kiểm nguồn, đơn vị, lô, cấu hình, ngày, quyền và policy. Python 3.12.14 standard library. |
| Tiêu chí nghiệm thu | Reviewer chấm lời khách, việc giao và điều kiện báo lại khi đọc riêng. Câu ghép trả ngay màu và khối lượng có nguồn. |
| Phép thử | RED trên logic cha, suite Sales, so từng first return CLI với cha, DEV FW-62 với hai dạng câu hỏi, hoán vị nguồn, quyền độc lập, quyền thiếu, dòng sai đợt và điều khoản chưa rõ. |
| Bảo mật | Dữ liệu tổng hợp, tiến trình DEV giới hạn, giữ kín dung tích đang chờ đối soát và giữ hiệu lực của từng nguồn. |
| Tài liệu | HANDOFF.md, docs/AMC-ROADMAP.md. |
| Bằng chứng | Commit, tree, SHA-256 gói, nguồn vào và first return, stderr, biên nhận CLI, sai khác theo trường và checksum archive lịch sử. |
| Dừng, rollback, bàn giao | Dừng nếu báo số sai quyền hay bỏ qua điều kiện chưa rõ. Quay về commit cha khi cần rollback. Bàn giao reviewer đánh giá DEV; giữ VT-93 và RV-63. |
