# AMC-SALES-SIGNED-RECORD-01

| Trường | Phạm vi |
|---|---|
| Task ID | AMC-SALES-SIGNED-RECORD-01 |
| Bối cảnh | Reviewer chấm MN-53 đạt 36/36 quyết định và 28/36 ca dùng nguyên văn. |
| Mục tiêu nghiệp vụ | Sales hẹn đúng việc, Catalog phân xử sai lệch trong một phiếu và có thể xác thực dòng đang có. |
| Căn cứ | SALES-ADVICE/1, READING-FOLLOWUP.md, scorecard SHA-256 816a0759fb69a5e628d86e29c9dc9676c07cfab362242d3ace15a01eee83ca81. |
| Baseline | datnv41001/ac, research/amc-sales-reading-followup, d4cc19ebb4c1078e65b33ed2e71a64d07cb2f406. |
| Scope | Tám câu MN-53, hai cách hỏi cho mỗi hồ sơ field_mismatch, both_missing, superseded và rev_expired. |
| Ngoài phạm vi | Dữ liệu thật, runtime phát hành, bộ kín và thay đổi điểm lịch sử. |
| Yêu cầu | Phân biệt ô số với dòng ký; tra revision, vị trí trên chính dòng đã ký; loại phiếu cũ khỏi điều kiện được báo; gộp lời hẹn về quyền ngày hỏi. |
| Ràng buộc | Candidate tất định, stdlib và môi trường DEV hiện có. |
| Nghiệm thu | Giữ số chưa chốt khỏi lời gửi khách, giữ màu/khối lượng có nguồn, giao một lần chốt nguồn; bảo toàn các trường reviewer đã duyệt. |
| Test | RED trên cha, GREEN trên candidate, DEV mới có đối chứng độc lập từng biến, toàn bộ suite Sales và so byte qua CLI. |
| Bảo mật | Chỉ fixture tổng hợp; môi trường con hạn chế credential, socket và tiến trình. |
| Tài liệu | Handoff và roadmap ghi kết quả cùng bước reviewer tiếp quản. |
| Bằng chứng | First return, receipt, diff cấp trường, SHA Git, manifest và đối chiếu checksum VT-93/RV-63. |
| Bàn giao | Đóng gói candidate và chuyển reviewer chấm mức dùng ngay từng trường. Ghi mọi ảnh hưởng trên ca đã biết. |
