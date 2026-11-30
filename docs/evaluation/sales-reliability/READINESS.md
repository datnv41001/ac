# AI, bàn giao tri thức và phương án thử nghiệm Guide

## AI & Knowledge

| Quyết định | Bằng chứng và điều kiện tiếp tục |
|---|---|
| Giữ baseline WF-03 | RS-01 chỉ giảm số trường cần sửa ở 1/4 cặp; ngưỡng đã khóa là 3/4. Cả bốn bản B còn bỏ sót ràng buộc. Giữ kết quả âm, bộ nhãn và giới hạn vị trí trình bày. RS-02 có protocol riêng cho lượt kế tiếp. [Bảng điểm RS-01](../rs01/FINAL.md) · [RS-02](../rs02/NEXT-PROTOCOL.md) |
| Giữ WF-06/1, R70-01 OPEN | Sáu bản sinh từ hai fixture qua cùng composer chứng minh khả năng giữ nguồn. Lợi ích riêng của model, thời gian người làm giảm được và chất lượng guide thực tế vẫn cần thí nghiệm. [So sánh ba nhánh](../guide-qualification/quality/COMPARISON.md) |
| D/A/C 12 brief, tối đa 72 lượt · PROPOSED | Trước khi chạy phải khóa phiên bản nguồn và phương án, phân công người chấm độc lập, quyền đọc lại receipt, rubric và mẫu số cho cả hold, incomplete, thiếu QA. Ngân sách, quyền inference và điều kiện dừng cần được duyệt riêng. [Hồ sơ đối chứng](../content-handoff/README.md) |
| O-09 · chưa niêm phong | Cần custodian độc lập, vault được duyệt, cohort kín tách khỏi developer, quyền đọc lại bằng chứng hạn chế, evaluator và ngân sách được cấp. Giữ khóa, gold và phiếu kín ngoài repo. [Thiết kế và quy trình chấm](../round62/BENCHMARK.md) |

**Knowledge Continuity #65.** Ngày 29/11/2026 GitHub trả `open`, `draft=true`, head `3a9d8908fed6bb062cc364f43d79889647075f0d`. So với main sau #71, merge base thực là `a6fa1976f9a5d4557a4e3b64ac28dec2eb0fc0a4`; main có 18 commit riêng, head audit có 5 commit riêng. Metadata bàn giao có nhắc transcript cũ và nêu rõ chưa có xác nhận cho lần drill mới. Cần đồng bộ baseline đã duyệt và cho reviewer độc lập đối chiếu provenance: prompt, SHA/tree, quyền của phiên không có lịch sử, transcript gốc, kết quả chấm cùng quyền readback. Phép bàn giao #71 không thay cho lần xác minh đó. [PR #65](https://github.com/datnv41001/ai-company/pull/65) · [So sánh đúng hai head](https://github.com/datnv41001/ai-company/compare/3a9d8908fed6bb062cc364f43d79889647075f0d...88af810a71363b3a1e06e1ded04dfbc3598c2da7)

## Hai phương án trình Product Owner sau review

Cả hai ở trạng thái **PROPOSED**. Mục tiêu là kiểm tra việc dùng bản nháp có hỗ trợ rồi biên tập với cùng nguồn và tiêu chuẩn. Muốn tách riêng giá trị model phải khóa cả hai nhánh dùng cùng composer và chỉ đổi cách chọn tiêu đề/bố cục. Vòng Sales chưa chạy thí nghiệm nào trong hai loại này.

| | Kiểm tra khả thi nội bộ | Pilot đầy đủ hiện có |
|---|---|---|
| Quyết định cần trả lời | Có thể giao việc, ghi thời gian, chấm mù, thu phiếu trả lại và đối soát cùng revision hay không? | Editor có làm được bản dùng được và người đọc có thực hiện đúng nhiệm vụ khi dùng bản nháp hỗ trợ hay không? |
| Thiết kế đề xuất | Một ngôn ngữ, hai brief tổng hợp chưa dùng. Hai editor đổi thứ tự làm thủ công/có draft, mỗi người nhận hai brief khác nhau. Hai người đọc thực hiện việc mô phỏng; một QA độc lập chấm, một điều phối viên khóa phân công. | Bốn editor, tám người đọc, hai QA độc lập và một điều phối viên; bốn brief chưa dùng, cả VI/EN. Giữ phân công, tiêu chí hard failure, cách ghi hold và ca dừng đã định. |
| Công và chi phí lập kế hoạch | Editor 2 × 45 phút, người đọc 2 × 20 phút, QA 45 phút, điều phối 1,5 giờ: tổng 4 giờ 25 phút. Nếu tạm dùng đơn giá của protocol đầy đủ, chi phí cơ hội khoảng 1.333.333 đồng trước vật liệu hoặc bồi dưỡng bổ sung. Chốt đơn giá và trần riêng trước khi mời. | 20 giờ công; chi phí cơ sở 5.900.000 đồng, trần dự kiến gồm dự phòng 6.490.000 đồng. Chưa phê duyệt. |
| Cách diễn giải | Dùng để sửa protocol, câu hỏi, chỗ mất dấu revision hoặc cách ghi đồng ý. Cỡ mẫu và một ngôn ngữ không đủ để suy ra năng suất hay so sánh VI/EN. | Phân tích trong từng brief/ngôn ngữ và ghi hiệu ứng thứ tự; cỡ mẫu nhỏ. Tránh suy rộng thời gian tiết kiệm hoặc hiệu quả kinh doanh. |

Chỉ bắt đầu sau khi có người có thẩm quyền phê duyệt thời gian, chi phí, người chấm độc lập, consent tự nguyện, nơi lưu và quyền readback. Cho phép rút lui, không yêu cầu thông tin khách hàng, lưu riêng danh tính và chi phí. Đối soát giờ thực, bồi dưỡng, vật liệu và chi phí cơ hội của **cả nhân sự nội bộ**. Dừng nếu thiếu quyền, lộ điều kiện chấm, có thao tác sai nguồn gây rủi ro hoặc vượt giới hạn đã duyệt. Giữ ca thất bại và ca bỏ dở trong mẫu số. QA kỹ thuật, usability, người nhận được ủy quyền tiếp nhận và Business-accepted Marketing Work Unit có chứng cứ riêng. [Protocol Guide, consent và dự toán gốc](../guide-qualification/quality/PRACTITIONER.md)
