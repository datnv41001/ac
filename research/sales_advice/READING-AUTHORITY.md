# AMC-SALES-READING-AUTHORITY-01

| Trường | Nội dung |
|---|---|
| Task ID | AMC-SALES-READING-AUTHORITY-01 |
| Bối cảnh | Reviewer yêu cầu sửa sáu câu KY-58 thuộc ba hồ sơ, mỗi hồ sơ có câu đơn và câu ghép. |
| Mục tiêu nghiệp vụ | Sales biết căn cứ nào mới cho phép báo dung tích. Catalog nhận đúng việc, thực hiện mỗi lần kiểm quyền theo ngày một lần. |
| Tham chiếu | SALES-ADVICE/1, READING-ELIGIBILITY.md và phiếu điểm 42 câu SHA-256 `14aadb64ea0d2d15d92de99e9eae7aa666c64e7ac8228c058a7f8e50cbfc84f5`. |
| Baseline | datnv41001/ac, research/amc-sales-reading-eligibility, `2d2ca0e8d47da8423538c575a2ecaadedba3b4c7`. |
| Phạm vi | Lời khách, phiếu Catalog và điều kiện báo lại theo đúng những trường được reviewer chỉ ra ở signed_mass, grant_target và two_reviews. |
| Ngoài phạm vi | Workflow phát hành, sửa các bản ghi nguồn, holdout và chấm chất lượng doanh nghiệp. |
| Hành vi | Phân biệt đơn vị trên dòng ký với đơn vị của ô. Yêu cầu dòng dung tích đã ký nếu dòng ký ghi khối lượng. Ràng buộc trên văn bản cấp quyền đi cùng văn bản đó khi đổi nguồn đo. Giữ đủ từng chỉ dẫn ràng buộc nguồn đo và gom việc kiểm quyền theo ngày. |
| Ràng buộc kỹ thuật | Python 3.12.14, standard library, cùng entry CLI, schema và chính sách. |
| Nghiệm thu | Giữ quyết định và claim ở toàn bộ đầu vào cũ. Giữ lời khách ở bốn câu về phạm vi chỉ dẫn, giữ nguyên cả phiếu Catalog ở hai câu chỉ cần sửa điều kiện báo lại. Câu ghép vẫn trả thuộc tính có nguồn. |
| Kiểm thử | RED trên cha, GREEN nhóm mới, toàn bộ unittest Sales. Chạy CLI tuần tự trên đầu vào DEV cũ và sản phẩm DEV LB-49. Kiểm nguồn thay thế, thiếu quyền, hết quyền, một đến ba chỉ dẫn, cột dung tích nhưng dòng ký g và tình huống ngược lại. |
| Bảo mật | Dữ liệu tổng hợp, interpreter isolated và guard DEV cũ, môi trường con lược credential, không truy cập dịch vụ. |
| Tài liệu | HANDOFF.md, docs/AMC-ROADMAP.md và hướng dẫn reviewer trong gói. |
| Bằng chứng | Git bundle và SHA/tree, digest entry, manifest, RED/GREEN, từng first return, receipt tiến trình, đối chiếu trường và checksum hai archive lịch sử. |
| Dừng, hoàn nguyên, bàn giao | Dừng đóng gói khi phát hiện sai quyết định, claim hoặc nguồn. Kiểm mọi thay đổi ngoài sáu câu đích. Bản cha và archive được bảo toàn. Reviewer chấm các đầu ra đã khóa trước khi quyết định bước sau. |
