# AMC-SALES-READING-FOLLOWUP-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-READING-FOLLOWUP-01 |
| Bối cảnh | Reviewer chấm candidate cha 42/52 ca dùng nguyên văn, còn hai lời ZT-46 và tám ca XQ-39. |
| Mục tiêu nghiệp vụ | Sales hẹn khách một lần và có thể giao cho Catalog đúng việc cần làm trên dòng đo đã ký. |
| Căn cứ | SALES-ADVICE/1, REVIEW-BASIS.md và scorecard SHA-256 f623e3f3443ca9d65d545d344eea0b00d9a06b86a2680412f7e1dcbaffa25c7a. |
| Baseline | Candidate cha 1565605eeeb2d7f4931492a9f68025b2619ab5af. |
| Phạm vi | Ba cặp câu về ghi chú xen giữa hai việc; hai cặp về dòng ký thiếu revision hoặc thiếu vị trí kèm chênh số. |
| Ngoài phạm vi | Holdout, dữ liệu thật, thay đổi hành vi baseline phát hành. |
| Yêu cầu | Một việc xác minh revision khi dòng ký đã có; đối soát hai số cùng phạm vi và chọn một nguồn khi lệch; giữ quyền theo ngày độc lập với nghĩa vụ rà soát. |
| Ràng buộc | Python standard library, candidate local, đầu vào DEV tổng hợp. Bảo toàn receipt VT-93 và RV-63. |
| Nghiệm thu | Sáu câu chỉ đổi lời gửi khách. Bốn câu chỉnh cả lời khách, việc giao và điều kiện báo lại. Giữ số chưa xác minh ngoài lời khách và trả các thuộc tính có nguồn. |
| Test | Viết test trước code. Kiểm qua CLI ca cũ và ca mới trên bình chia keo giấy MN-53, có câu đơn và câu ghép. |
| Rủi ro và quyền | Dòng ký thiếu thông tin truy vết chỉ được dùng để đối soát. Chênh số sau quy đổi và thiếu quyền tại ngày hỏi vẫn ngăn báo số. |
| Tài liệu | Task này, HANDOFF và lộ trình. |
| Bằng chứng | Kết quả RED/GREEN, test Sales, input và first return CLI, Git bundle, manifest và checksum. |
| Bàn giao | Khóa commit/tree; reviewer chấm riêng lời khách, phiếu giao và điều kiện đọc riêng. Kết quả DEV không đo mức sử dụng thực tế. |
