# AMC-SALES-INDEPENDENT-BASIS-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-INDEPENDENT-BASIS-01 |
| Bối cảnh | Reviewer chấm 22/28 câu QH-76 dùng ngay. Hai câu bỏ sót dung tích có thể báo, bốn câu còn lại giao sai việc cho Catalog. |
| Mục tiêu | Trả được phần có căn cứ độc lập và chỉ chuyển phần đo hoặc quyền còn thiếu cho đúng người. |
| Tham chiếu | SALES-ADVICE/1. Phiếu điểm của AMC-SALES-SOURCE-GUIDANCE-01 có SHA-256 `47348c904a73caa060ce884b454b7b8e2fff570c1941df5dce40e06859ab1ce0`. |
| Baseline | Nhánh nghiên cứu bắt đầu ở `377b725639d8310f8c9f99156294971c10bf4570`, tree `5e14b7e746870bbb2ff3dee4f1dec495a8c17dd1`. |
| Phạm vi | Dẫn chiếu đến mã bị cấm trong chứng từ đo hoặc quyền. Xử lý riêng lệnh thiếu revision nhưng đã có vị trí. Ba hồ sơ QH-76, mỗi hồ sơ có hai dạng hỏi. |
| Ngoài phạm vi | Qualification sản phẩm phát hành, dữ liệu thật, bộ kín, thay đổi quyền vận hành. |
| Yêu cầu | Dùng TY/EM để báo ngày 19/8 khi JD dẫn WQ. Nếu EM dẫn WQ thì chỉ kiểm quyền. Khi JD/TY lệch 17 mL, đối soát một lần, chốt một nguồn rồi dùng EM. |
| Thiết kế | Giữ các gate SKU, vạch, cấu hình, đợt, hiệu lực và quyền tại ngày hỏi. Xác định mã dẫn chiếu nguyên vẹn trong tài liệu của từng căn cứ. Chọn dòng đo và quyền độc lập. Một tham chiếu chưa phân xử không tự loại được một trị số mâu thuẫn. |
| Nghiệm thu | Hai ca chuyển sang ANSWER phải có claim từ đúng TY và EM, có phiếu Sales gửi ngay. Bốn ca còn lại giữ số, bảo toàn thuộc tính đủ căn cứ và cho Catalog đúng việc. |
| Kiểm thử | RED/GREEN, các unit test Sales, đối chiếu các đầu ra CLI đã khóa. UF-53 có 18 hồ sơ × 2 dạng hỏi, gồm dòng độc lập, văn bản quyền thay thế, mã gần giống, nguồn cũ, quyền sai vạch và mâu thuẫn trị số. |
| An toàn | Dữ liệu DEV tổng hợp, Python 3.12.14 standard library, guard cục bộ. Kiểm checksum hai archive VT-93 và RV-63. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md chỉ đến điểm tiếp quản và hồ sơ nghiệm thu. |
| Bằng chứng | Điểm cha, input đã khóa, stdout, stderr, receipt từng tiến trình, diff ba trường, kết quả test, manifest, commit, tree và Git bundle. |
| Dừng và bàn giao | Giữ các đầu ra bất lợi. Reviewer chấm riêng lời khách, hành động và điều kiện báo lại trong 6 ca QH-76 và 36 ca DEV UF-53. |
