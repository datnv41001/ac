# AMC-SALES-READING-ANNEX-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-READING-ANNEX-01 |
| Bối cảnh | Phiếu điểm e11dcf46 đạt 50/54 ca DEV dùng ngay. Hai dạng câu LK-83 còn sai việc giao, hai dạng khác lặp yêu cầu vị trí văn bản. |
| Mục tiêu | Sales giải thích đúng điều khoản còn chờ, Catalog chọn một dòng đủ căn cứ và xác nhận quyền cho ngày hỏi. |
| Tham chiếu | SALES-ADVICE/1 và phiếu điểm cha có SHA-256 `de724a74abc483bc7468903ab76700b038c56856584cbb4918eb4ea358b2ed41`. |
| Baseline | research/amc-sales-conditional-reading, commit e11dcf464efb9815a0267d8a9fe0063b5c838dfa. |
| Phạm vi | Điều kiện niêm phong và phụ lục biểu mẫu trong chứng từ có chỉ thị; thông tin truy vết còn thiếu của quyền theo ngày. |
| Ngoài phạm vi | Runtime phát hành, dữ liệu thật và các phép thử kín. |
| Chức năng | Hỏi phạm vi từng điều khoản cho dòng đo, giữ nguồn của từng điều khoản, đối soát khi cả hai dòng đủ và còn lệch. Nêu một lần việc tra vị trí quyền trong mỗi trường. |
| Kỹ thuật | CLI JSON tất định, Python 3.12.14, standard library, guard DEV. |
| Tiêu chí | Giữ số khi chưa đủ quyền; trả ngay thuộc tính độc lập ở câu ghép. Với LK-83, số gộp QP và khối lượng BW nằm ngoài việc phân xử dung tích. |
| Phép thử | RED/GREEN, câu đơn và ghép, đổi thứ tự chứng từ, hai nguồn điều kiện, số bằng nhau, quyền thiếu metadata và quyền khác thời điểm. |
| An toàn | DEV tổng hợp, giữ nguyên archive kín, kiểm digest nguồn và từng lượt trả đầu tiên. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md. |
| Bằng chứng | Commit/tree, các bản stdin/stdout, biên nhận tiến trình, so sánh với bản cha, manifest ZIP. |
| Bàn giao | Reviewer chấm ba trường và nêu từng ca cần sửa. Rollback bằng commit cha. |
