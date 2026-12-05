# AMC-SALES-SIGNED-BASIS-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-SIGNED-BASIS-01 |
| Bối cảnh | JH-64 đúng 44/44 quyết định. Bảy hồ sơ cần chỉnh ở cả hai dạng hỏi. |
| Mục tiêu | Giao đúng việc còn thiếu để Sales có thể dùng dòng dung tích riêng đã ký. |
| Căn cứ | SALES-ADVICE/1, SOURCE-CHOICE.md, scorecard d6c225f91898c960ab15de1ef197abe707228d96780e86d5d7e8c8f19aece18e. |
| Baseline | datnv41001/ac, research/amc-sales-source-choice, e131443d7ebe67f836a236bfa3cf5ef6225c4a04. |
| Phạm vi | Hai điều kiện chờ quyền, phiếu loại sai đợt, dòng thiếu truy vết và ba kiểu ghi chú áp dụng cho dòng đo hoặc quyền. |
| Ngoài phạm vi | Phát hành, dữ liệu thật, thay đổi schema hoặc chạy lại holdout. |
| Hành vi | Khi chờ quyền, giữ định danh nguồn đã đủ. Loại dòng sai đợt có dẫn chứng. Khi thiếu vị trí chỉ xác thực dòng hiện có. Điều kiện rà nguồn đo đi theo dòng đo, điều kiện rà quyền đi theo văn bản mở lại. |
| Kỹ thuật | Python 3.12.14 standard library, entry CLI và đọc policy hiện hành. |
| Nghiệm thu | Đúng trường reviewer đánh dấu trên 14 câu, giữ quyết định, claim và nội dung đã đạt. |
| Kiểm thử | RED/GREEN, unittest Sales, đối chiếu CLI với toàn bộ DEV cha và ca mới gồm hai dạng hỏi, hết quyền, xung đột thật, sai đợt và ghi chú không rõ đích. |
| An toàn | Dữ liệu tổng hợp, guard DEV, tiến trình con tối giản, không dùng dịch vụ. |
| Tài liệu | HANDOFF.md và docs/AMC-ROADMAP.md. |
| Bằng chứng | Khóa commit/tree, ủy nhiệm theo ngày, stdin/stdout, git bundle, manifest và SHA-256 gói review. |
| Dừng, rollback và bàn giao | Dừng nếu lời báo số vượt quyền hoặc quyết định cũ đổi ngoài phạm vi. Trở về SHA cha nếu cần. Reviewer quyết định mức dùng ngay. |
