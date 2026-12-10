# Ứng dụng nghiên cứu vào 24 luồng của AMC

Ngày đối chiếu 02/12/2026. Dùng bản đồ này cho cả Agency và In-house. Mỗi lần phát triển, chọn vấn đề của người dùng, đọc nguồn có thể kiểm, thử đối chứng thuận/nghịch, ghi kết quả âm và đối chiếu ảnh hưởng ngược dòng/xuôi dòng. Phương pháp áp dụng toàn dự án. Mức bằng chứng của từng thay đổi phải đi cùng đầu ra và revision cụ thể.

Bảng là phân công và tiêu chí thử **đề xuất** trên charter hiện hữu. Mã WF, module và tên vai trò đối chiếu bằng máy với Product Spec, catalog/workflows.json và catalog/agent_roles.json. Vai trò hiển thị bỏ tiền tố `ai-`. Bản này mới chạy candidate tư vấn Sales bằng fixture tổng hợp. Tham khảo năng lực thực thi đã có trong [sổ năng lực phòng Marketing](../../docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md). Các số đo vật phẩm và kiện hàng chỉ là một ví dụ xuyên luồng.

| Workflow | Module liên quan | Vai trò dùng kết quả | Đầu ra và phép kiểm nghiệp vụ |
|---|---|---|---|
| WF-01 | AGY-01 AGY-02 AGY-03 | business-development commercial-proposal-specialist | Brief hỏi khách cần số đo để dùng hay để vận chuyển; lời tư vấn chưa được duyệt giá không sinh báo giá/SOW. |
| WF-02 | MKT-03 AIO-06 SAA-03 | brand-strategist digital-asset-librarian | Nhập phiếu nhãn và phiếu logistics thành hai trường có revision. Rút một nguồn thì chỉ các claim phụ thuộc phải chờ. |
| WF-03 | MKT-01 MKT-02 AIO-06 | market-researcher consumer-insights-analyst competitor-intelligence | Gắn nguồn, thị trường và loại chứng cứ. Bình luận về kích cỡ trở thành câu hỏi phân biệt, chưa thành thông số kỹ thuật. |
| WF-04 | MKT-05 MKT-19 AIO-01 | marketing-strategist managing-director | Strategy chọn thông điệp phù hợp với nhu cầu mua. Nếu chỉ biết số đo đóng kiện, luận cứ “vừa không gian lắp” phải HOLD. |
| WF-05 | MKT-04 MKT-06 | product-marketing-gtm solutions-consultant | Sales sheet có SKU, đại lượng, vật được đo, điều kiện và người xác minh. Đổi vật được đo phải đổi nguồn hoặc HOLD. |
| WF-06 | MKT-06 AGY-05 AIO-02 | marketing-operations-director resource-project-manager | Work order tái sử dụng claim đúng revision. Khi đổi nhãn, editor nhận diff và QA kiểm lại quyền trước bàn giao. |
| WF-07 | MKT-07 MKT-20 AIO-08 | copywriter-content-strategist editorial-localization | Nháp tiếng Việt giữ đơn vị, mẫu số và qualifier. Đổi 48 cm của kiện thành 48 cm của sản phẩm phải bị QA chặn. |
| WF-08 | MKT-08 AIO-08 | creative-director visual-design video-storyboard | Chú thích hình và lời thoại cùng chỉ một vật thể. Hình kiện có thước đo không được minh họa kích thước tấm bên trong. |
| WF-09 | MKT-09 AIO-05 | social-content-specialist policy-brand-compliance | Bản xem trước chọn đúng SKU và kênh; chỉ ghi đã đăng khi có quyền hiện hành và receipt nền tảng. |
| WF-10 | MKT-09 SAA-09 | social-content-specialist client-success | Mẫu phản hồi hỏi lại đúng một chi tiết khi khách hỏi mơ hồ; chuyển kỹ thuật khi khách hỏi khả năng thi công. |
| WF-11 | MKT-11 MKT-16 | seo-geo-specialist editorial-localization | Đối chiếu dữ liệu Product và ProductGroup với biến thể trên trang; khác biến thể phải đánh dấu sai nguồn. |
| WF-12 | MKT-10 MKT-19 AIO-07 | performance-media-planner google-ads-specialist meta-ads-specialist tiktok-linkedin-channel-specialist | Đối chiếu claim quảng cáo với phiếu đúng mã và địa bàn. Preview đạt chưa cho phép chi tiền. |
| WF-13 | MKT-12 SAA-01 | website-cro-specialist customer-journey-planner | Landing hiển thị riêng thông số sử dụng và giao nhận; CTA yêu cầu phiếu bổ sung khi chỉ có thông tin kiện. |
| WF-14 | MKT-13 AGY-01 | crm-lifecycle-specialist martech-tracking-specialist | Lưu câu hỏi chưa giải quyết, phạm vi consent và bước tiếp theo. Yêu cầu tư vấn không mặc nhiên là consent gửi marketing. |
| WF-15 | MKT-14 MKT-03 | pr-influencer-event-coordinator brand-strategist | Brief KOL phân biệt quan sát mẫu và claim đã duyệt; phản hồi cá nhân không thành chứng nhận cho cả dòng hàng. |
| WF-16 | MKT-15 MKT-16 | product-marketing-gtm digital-asset-librarian | Feed có sản phẩm/biến thể, cấp đóng gói, đơn vị và revision. Đảo hai số đo trên listing phải bị phát hiện ngay cả khi trị số bằng nhau. |
| WF-17 | MKT-16 AIO-05 | martech-tracking-specialist marketing-data-analyst | Event tư vấn ghi nguồn và phiên bản theo quyền. Rút nguồn không làm lịch sử trở thành dữ kiện có quyền dùng tiếp. |
| WF-18 | MKT-17 MKT-18 | marketing-data-analyst attribution-experiment-analyst | Báo riêng số ca có lời đáp, số cần xác minh, đơn hàng và doanh thu. Thiếu giao dịch thì kết quả doanh thu chưa đo. |
| WF-19 | MKT-19 MKT-17 AIO-09 | attribution-experiment-analyst marketing-strategist | Xác minh thay đổi tỷ lệ HOLD bằng ca đối chứng; giảm HOLD bằng cách dùng sai nguồn phải trượt. |
| WF-20 | AGY-01 MKT-13 | solutions-consultant account-director | Handoff Sales mang câu hỏi, variant, nguồn và người xác minh. “Đã tư vấn” không tự chuyển trạng thái thành đơn hàng. |
| WF-21 | AGY-04 AGY-08 AIO-07 | account-director content-qa | Ghi thay đổi field, revision, lý do và asset dẫn xuất. Hai bản có cùng số nhưng khác nguồn vẫn phải có diff. |
| WF-22 | SAA-02 SAA-09 AIO-10 AIO-11 | policy-brand-compliance marketing-operations-director | Thu hồi nguồn đang dùng thì chặn claim và ghi incident. Khôi phục dữ liệu phải đối soát authority còn hiệu lực. |
| WF-23 | AGY-06 AGY-07 SAA-04 SAA-07 SAA-08 AIO-03 AIO-09 | executive-assistant resource-project-manager cost-capacity-analyst | Bàn giao backlog theo vai trò, skill revision, mẫu lỗi, công sửa và người nhận. Tách kết quả DEV khỏi phê duyệt khách hàng. |
| WF-24 | SAA-05 SAA-06 AIO-04 AIO-12 | cost-capacity-analyst managing-director | Đối soát entitlement và usage theo đúng dịch vụ. Ca tư vấn tất định offline không sinh usage model hoặc hóa đơn khách. |

## Thứ tự đưa phương pháp vào công việc

1. **Sales, Product Marketing và Catalog (WF-05/16/20)**. Dùng DEV để thử độ đúng nguồn trong câu trả lời. Chờ reviewer đánh giá revision trước bất kỳ phép kiểm trên ca kín.
2. **Research, Content và Landing (WF-02/03/06/07/13)**. Ca kế tiếp lấy cùng một nguồn có revision, một phép thu hồi và một nháp. Kiểm claim trong lời tư vấn, copy và CTA ở mọi điểm nhận.
3. **Đo giá trị (WF-17/18/19/23)**. Khi có work order thật, quan sát một người dùng hoàn thành việc, đếm trường phải sửa và biên nhận chấp nhận. Thời gian, chi phí và kết quả kinh doanh tiếp tục chưa đo.
4. Các luồng kênh, ngân sách, tài khoản, restore và phát hành dùng authority gate riêng. Ma trận này là đầu vào review thiết kế cho các luồng đó.
