# AMC · Mức sẵn sàng phát hành V1

Báo cáo của hạng mục AD-24, dành cho chủ dự án. Trang đầu để đọc. Phần sau là ba bảng để tra.

## Kết luận

**Chưa phát hành được.** Phần mềm đã chạy trong phòng thử với dữ liệu giả. Chưa có người dùng thật, chưa nối kênh thật, chưa có môi trường vận hành. AI hiện tại chưa viết được bản dùng ngay.

<!-- BEGIN AMC GENERATED READINESS SUMMARY -->
| Nhóm | Tổng | L0 | L1 | L2 | L3 | L4 trở lên |
|---|---|---|---|---|---|---|
| Module | 49 | 0 | 1 | 5 | 43 | 0 |
| Vai trò | 37 | 31 | 0 | 0 | 6 | 0 |
| Workflow | 24 | 0 | 0 | 2 | 22 | 0 |

Có 12 module mà một phần chỉ dùng được qua API, chưa có màn hình: SAA-07, AGY-02, AGY-06, AGY-07, MKT-07, MKT-09, MKT-11, MKT-13, MKT-15, MKT-18, AIO-09, AIO-10.

Căn cứ: 452 hàm phép thử. Lần chạy không có PostgreSQL: commit `cf57059a`, 399 đạt, 53 bỏ qua; 1 phép thử đỏ trong cả lần chạy: `tests/test_edge_guard.py::test_every_template_of_the_screens_passes_the_markup_gate`; 3 tệp mã ứng dụng đã đổi từ đó đến lúc lập báo cáo. Lần chạy có PostgreSQL: GitHub 52921236448, commit `acea2964`, 21 thuộc tệp đã đổi sau lần chạy, 431 đạt; không có phép thử đỏ trong cả lần chạy; 30 tệp mã ứng dụng đã đổi từ đó đến lúc lập báo cáo.
<!-- END AMC GENERATED READINESS SUMMARY -->

L0 là mới có mô tả. L1 là có mã. L2 là phép thử đạt. L3 là đạt cả trên cơ sở dữ liệu PostgreSQL thử nghiệm. L4 cần người có thẩm quyền nghiệm thu. L5 cần quyết định cho chạy thật. L6 cần kết quả kinh doanh. Vòng phát triển này chỉ tạo được bằng chứng tới L3.

## Hôm nay đội marketing và bán hàng làm được gì trong phòng thử

- **Chuẩn bị.** Tạo doanh nghiệp, mời người, chia quyền theo khách hàng và thương hiệu. Nhập sản phẩm, giá và nguồn. Người thứ hai duyệt.
- **Lập kế hoạch.** Viết yêu cầu bằng lời, sửa từng ý hệ thống đọc được rồi điền sẵn phiếu chiến dịch hoặc phiếu giao việc. Lập chiến lược quý và kế hoạch chiến dịch, chia việc có hạn và người phụ trách.
- **Sản xuất.** Soạn nội dung, trang đích và storyboard. Người kiểm duyệt đúng phiên bản. Khách duyệt, yêu cầu sửa hoặc từ chối.
- **Bán hàng.** Nhận yêu cầu báo giá, tư vấn, lập báo giá và hợp đồng thử, giao Sales, dự báo và đối soát doanh thu giả lập.
- **Theo dõi.** Xem báo cáo tuần, tiền đã chi, việc trễ và việc chờ chủ doanh nghiệp quyết.

**Chưa làm được.** Chưa chỉ ra vì sao một quảng cáo kém, chỉ cho biết phương án nào tốt hơn. Chưa giúp chọn thị trường để mở rộng, chỉ giúp dịch nội dung.

Không có bài nào được đăng, thư nào được gửi hoặc khoản tiền nào được chi. Bản gửi khách trong hành trình đã kiểm không có chữ nào do mô hình AI viết.

## Điều gì đang chặn phát hành

1. **Chưa ai dùng thật.** Chưa có phiếu nghiệm thu nào của người làm nghề.
2. **AI còn yếu.** Sáu vai trò AI đã chạy, các vai trò còn lại mới có mô tả. Bản nháp của mô hình trình diễn đều phải sửa: 0/8 bản dùng được ngay, bản soạn theo quy tắc cố định đạt 2/8. Người chấm là agent AI.
3. **An toàn chưa đủ.** Còn bản vá thư viện, khóa phòng thử trong kho mã, đánh giá bảo mật độc lập và cách tạm ngưng một doanh nghiệp.
4. **Chưa phục hồi được dữ liệu thật.** Diễn tập mới dùng dữ liệu giả.
   Trước mỗi lần nâng cấp thật, người vận hành phải báo giờ ngừng dịch vụ, dừng bản cũ, sao lưu cùng tệp `.env` và thử trước trên máy đích. Chưa ai thử trên máy đích. Xem [hướng dẫn máy chủ](SERVER.md).
5. **Chưa có đường ra ngoài.** Kênh quảng cáo, mạng xã hội, thư, thanh toán và hóa đơn đều là giả lập.

## Việc cần chủ dự án quyết, theo thứ tự

| Thứ tự | Việc | Đề xuất | Vì sao làm lúc này |
|---|---|---|---|
| 1 | [XD-07](AMC-DECISION-PACKAGES.md#xd-07--kho-github-đang-công-khai-có-khóa-của-lab) · Kho mã và khóa phòng thử | Chuyển kho sang riêng tư. Cho phép đổi toàn bộ khóa. | Không tốn tiền. Khóa đã lộ hết tác dụng. |
| 2 | [XD-01](AMC-DECISION-PACKAGES.md#xd-01--sao-lưu-ngoài-ổ-đĩa) · Sao lưu ngoài máy | Chỉ định một ổ ngoài để chép bằng chứng và nhật ký. | Mã đã có trên GitHub. Bằng chứng vẫn chỉ nằm trên một ổ đĩa. |
| 3 | [XD-06](AMC-DECISION-PACKAGES.md#xd-06--nâng-bản-ghim-có-bản-vá-bảo-mật-và-khóa-gói-bằng-mã-băm) · Bản vá bảo mật | Duyệt phương án C, nâng cả bốn gói trong một lần. | Không tốn tiền. Mọi kiểm tra sau đó phải chạy trên bản đã vá. |
| 4 | [XD-02](AMC-DECISION-PACKAGES.md#xd-02--model-mạnh-hơn-và-phần-cứng) · Mô hình AI mạnh hơn | Cho tải mô hình 7B chạy trên máy này để đo. | Không có phí nhà cung cấp. Chưa đo thì chưa nên mời người dùng thử phần AI. |
| 5 | [XD-03](AMC-DECISION-PACKAGES.md#xd-03--pilot-nghiệp-vụ-wf-06-tại-quầy) · Một ca dùng thật | Tiếp tục diễn tập. Duyệt một ca H801 khi đủ người, nguồn và ngân sách. | Đây là đường duy nhất lên L4. |
| 6 | XD-05 · Môi trường chạy thật và đánh giá độc lập | Cho phép lập gói quyết định. Chưa cần chi tiền. | Các việc gói này chờ (AD-16 đến AD-18) đã xong trong phòng thử. |
| 7 | XD-04 · Kênh, thanh toán và pháp lý thật | Cho phép lập gói quyết định sau mục 6. | Chỉ nối kênh thật khi đã có nơi chạy an toàn. |

## Việc chủ dự án đã quyết

| Ngày | Việc | Quyết định | Điều kiện còn lại |
|---|---|---|---|
| 02/01/2027 | [XD-09](AMC-DECISION-PACKAGES.md) · Tạm ngưng một tổ chức | Phương án A: ghi «chưa áp dụng» khi chỉ phục vụ phòng marketing của chủ dự án. | Phải làm xong phương án B trước khi nhận tổ chức bên ngoài đầu tiên. Cho tới lúc đó, cổng này chưa đạt cho phát hành ra ngoài. |

## Cách đọc ba bảng

Mức và số đếm do [`scripts/release_readiness.py`](../scripts/release_readiness.py) tính từ [biên nhận chạy phép thử](evaluation/release-readiness/receipts.json). Không ai gõ tay mức. Một phép thử đỏ, bị bỏ qua, hoặc có tệp đã đổi sau lần chạy thì không được tính là đạt. Dòng thiếu phép thử dùng PostgreSQL dừng ở L2. Mức đúng với mã tại commit của lần chạy. Nếu mã ứng dụng đã đổi sau đó, phần Căn cứ ghi số tệp; cần chạy lại đầy đủ trước khi dựa vào mức để phát hành.

Mức chỉ nói về tín hiệu nghiệm thu ghi ở [danh mục công việc](AMC-WORK-BREAKDOWN.md). Nó không nói module đã đủ mọi chức năng của đặc tả. Tên từng hàm nằm ở [ma trận module](AMC-ACCEPTANCE-MATRIX.md) và [ma trận workflow](AMC-WORKFLOW-MATRIX.md). Nhãn `specification_only` trong catalog giữ nguyên.

Sau một lần chạy đầy đủ mới, sinh lại bằng `python scripts/release_readiness.py --receipt --sqlite <tệp junit> --pg <tệp junit> --pg-commit <SHA> --pg-run "<tên lần chạy>"`.

<!-- BEGIN AMC GENERATED READINESS TABLES -->
### Cổng còn mở

Các cổng G-NT, G-HT, G-BM, G-VA, G-KH, G-PL, G-TN, G-PH, G-TAI, G-KT chặn việc phát hành của cả sản phẩm. Các cổng khác chặn đúng những dòng có ghi mã.

| Mã | Điều kiện | Hiện trạng | Người quyết |
|---|---|---|---|
| G-NT | Nghiệm thu bởi người dùng thật | Chưa có người dùng thật nào nhận việc. Số đơn vị công việc được nghiệp vụ chấp nhận: 0. [Căn cứ](AMC-DECISION-PACKAGES.md#xd-03--pilot-nghiệp-vụ-wf-06-tại-quầy) | Chủ dự án · XD-03 |
| G-MH | Mô hình AI đủ dùng | Mô hình đang ghim chỉ để trình diễn. Hai bộ chấm trong repo: 0/8 và 0/10 bản dùng được ngay. Người chấm là agent AI. [Căn cứ](AMC-DECISION-PACKAGES.md#xd-02--model-mạnh-hơn-và-phần-cứng) | Chủ dự án · XD-02 |
| G-KN | Kết nối nền tảng thật | Đăng bài, quảng cáo, gửi thư, CRM và sàn đều chạy trong sandbox. Chưa có quyền tài khoản thật. [Căn cứ](SECURITY_AND_GA_BLOCKERS.md) | Chủ dự án · XD-04, chưa lập gói |
| G-TT | Thanh toán, hóa đơn, thuế thật | Chỉ có cổng thanh toán giả định và giá giả định. [Căn cứ](BILLING-OPERATIONS.md) | Chủ dự án · XD-04, chưa lập gói |
| G-PL | Pháp lý và dữ liệu cá nhân | Chưa có thỏa thuận xử lý dữ liệu, thời hạn lưu, quy trình xóa và xuất, quyền nội dung, chữ ký có giá trị pháp lý. [Căn cứ](SECURITY_AND_GA_BLOCKERS.md) | Chủ dự án và pháp lý |
| G-DN | Đăng nhập cho khách thật | Chưa có thư xác minh thật, khôi phục mật khẩu, MFA hoặc SSO. [Căn cứ](IDENTITY-SESSION-RECOVERY.md) | Chủ dự án · XD-05, chưa lập gói |
| G-HT | Hạ tầng vận hành | Chưa có môi trường production, kho khóa, TLS, giám sát, trực sự cố. Nâng lược đồ 26 lên 27 đã thử trong lab, chưa thử bằng Docker Compose trên máy đích. [Căn cứ](SECURITY_AND_GA_BLOCKERS.md) | Chủ dự án · XD-05, chưa lập gói |
| G-PH | Phục hồi dữ liệu thật (R71-01) | Phục hồi bị khóa. Diễn tập mới dùng dữ liệu tổng hợp. [Căn cứ](evaluation/bounded-operations/RESTORE.md) | Chủ Knowledge, DBA, chủ dự án |
| G-TAI | Chịu tải và kết xuất (R60-03) | Mới đạt mức đồng thời 1 và 2 trên dữ liệu tổng hợp. Mức 4 và 8, tiêm lỗi, SLO chưa đo. [Căn cứ](evaluation/bounded-operations/cloud-lab/renderer-phase-1/CERTIFICATE.md) | Hạ tầng |
| G-BM | Đánh giá bảo mật độc lập | Mọi kiểm tra hiện có do cùng vòng phát triển làm. [Căn cứ](AMC-THREAT-MODEL-STAGE3.md) | Chủ dự án · XD-05, chưa lập gói |
| G-VA | Bản vá bảo mật của thư viện | PostgreSQL, Starlette, SQLAlchemy và Pillow còn ở bản có cảnh báo. [Căn cứ](AMC-DECISION-PACKAGES.md#xd-06--nâng-bản-ghim-có-bản-vá-bảo-mật-và-khóa-gói-bằng-mã-băm) | Chủ dự án · XD-06 |
| G-KH | Khóa của lab trong kho mã | Ngày 25/12/2026 kho mở công khai và có khóa của lab. Chưa xác minh lại sau ngày đó. [Căn cứ](AMC-DECISION-PACKAGES.md#xd-07--kho-github-đang-công-khai-có-khóa-của-lab) | Chủ dự án · XD-07 |
| G-TN | Tạm ngưng một doanh nghiệp | Chưa đạt cho phát hành ra ngoài. Đã quyết ngày 02/01/2027: chưa áp dụng khi dùng nội bộ; phải có trạng thái này và phép thử trước khi nhận tổ chức bên ngoài đầu tiên. [Căn cứ](AMC-SECURITY-NEGATIVE-TEST-MATRIX.md) | Chủ dự án giao việc, đội phát triển làm · XD-09, đã quyết |
| G-KT | Việc kỹ thuật còn dở | Còn việc về che dữ liệu cá nhân trong nhật ký, quyền sau phục hồi, phép thử quyền và nâng cấp. Trạng thái từng việc ở mục 7 của sổ. [Căn cứ](AMC-AUTO-DEV-LEDGER.md) | Đội phát triển |

### 49 module

| Mã | Tên | Mức | Bằng chứng | Đã chạy | Còn thiếu và cổng |
|---|---|---|---|---|---|
| SAA-01 | Website thương mại & đăng ký | L3 | [test_onboarding.py](../tests/test_onboarding.py) · 1<br>[test_identity_quota.py](../tests/test_identity_quota.py) · 1<br>[test_api.py](../tests/test_api.py) · 1 | 3 hàm, 2 dùng PostgreSQL | Mua gói trên website.<br>G-DN, G-TT, G-NT |
| SAA-02 | Identity/Access | L3 | [test_device_sessions.py](../tests/test_device_sessions.py) · 3 | 3 hàm, 3 dùng PostgreSQL | Khôi phục mật khẩu, MFA, SSO.<br>G-DN, G-NT |
| SAA-03 | Tenant Lifecycle | L3 | [test_client_isolation.py](../tests/test_client_isolation.py) · 2<br>[test_api.py](../tests/test_api.py) · 1<br>[test_workspace_switch.py](../tests/test_workspace_switch.py) · 4 | 7 hàm, 6 dùng PostgreSQL | Tạm ngưng, xóa và xuất dữ liệu của một doanh nghiệp.<br>G-TN, G-NT |
| SAA-04 | Company Builder | L3 | [test_registry.py](../tests/test_registry.py) · 3 | 3 hàm, 2 dùng PostgreSQL | Tuyển đội AI theo nhu cầu. Phần lớn vai trò chưa có bộ nối.<br>G-MH, G-NT |
| SAA-05 | Subscription & Billing | L3 | [test_billing.py](../tests/test_billing.py) · 2<br>[test_billing_balance.py](../tests/test_billing_balance.py) · 1 | 3 hàm, 3 dùng PostgreSQL | Nối cổng cấp việc vào đường điều phối thật.<br>G-TT, G-NT |
| SAA-06 | Usage & Cost | L3 | [test_pool_dispatch.py](../tests/test_pool_dispatch.py) · 3<br>[test_dynamic_execution.py](../tests/test_dynamic_execution.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Chi phí hạ tầng thật.<br>G-HT, G-NT |
| SAA-07 | Marketplace nội bộ | L3 | [test_c3_skill_library.py](../tests/test_c3_skill_library.py) · 1<br>[test_adapter_rollout.py](../tests/test_adapter_rollout.py) · 2<br>[test_skill_packages.py](../tests/test_skill_packages.py) · 9 | 12 hàm, 9 dùng PostgreSQL | Chưa gồm gói storyboard và hướng dẫn sản phẩm.<br>Chưa có màn hình cho `skill-packages`.<br>G-NT |
| SAA-08 | Workspace / Team | L3 | [test_business_workspace.py](../tests/test_business_workspace.py) · 1<br>[test_body_identifier_grants.py](../tests/test_body_identifier_grants.py) · 2<br>[test_client_isolation.py](../tests/test_client_isolation.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Quản trị nhóm đầy đủ.<br>G-DN, G-NT |
| SAA-09 | Support/Admin | L3 | [test_support_desk.py](../tests/test_support_desk.py) · 3 | 3 hàm, 2 dùng PostgreSQL | Hạn xử lý là giả định, chưa có người trực.<br>G-HT, G-NT |
| AGY-01 | Client CRM | L1 | [test_rfq_handoff.py](../tests/test_rfq_handoff.py) · 2<br>[test_rfq_coordination.py](../tests/test_rfq_coordination.py) · 6<br>[test_qualification_rules.py](../tests/test_qualification_rules.py) · 5<br>[test_rfq_qualification.py](../tests/test_rfq_qualification.py) · 5<br>[test_rfq_consultation.py](../tests/test_rfq_consultation.py) · 2<br>[test_rfq_solution.py](../tests/test_rfq_solution.py) · 6<br>[test_alternative_rules.py](../tests/test_alternative_rules.py) · 2<br>[test_rfq_alternatives.py](../tests/test_rfq_alternatives.py) · 3<br>[test_rfq_quotes.py](../tests/test_rfq_quotes.py) · 4<br>[test_payment_rules.py](../tests/test_payment_rules.py) · 8<br>[test_quote_payment.py](../tests/test_quote_payment.py) · 4<br>[test_rfq_aftercare.py](../tests/test_rfq_aftercare.py) · 6<br>[test_rfq_support_projection.py](../tests/test_rfq_support_projection.py) · 3<br>[test_rfq_support_queue.py](../tests/test_rfq_support_queue.py) · 2<br>[test_complaint_rules.py](../tests/test_complaint_rules.py) · 3<br>[test_rfq_complaints.py](../tests/test_rfq_complaints.py) · 2<br>[test_rfq_lead_links.py](../tests/test_rfq_lead_links.py) · 2<br>[test_campaign_operations.py](../tests/test_campaign_operations.py) · 1<br>[test_business_intake.py](../tests/test_business_intake.py) · 2 | 68 hàm, 17 dùng PostgreSQL, 1 chưa có kết quả đạt | Xác minh chủ số và email. CRM của doanh nghiệp.<br>G-KN, G-PL, G-NT |
| AGY-02 | Discovery & Brief | L3 | [test_brief_knowledge.py](../tests/test_brief_knowledge.py) · 1<br>[test_business_intake.py](../tests/test_business_intake.py) · 1<br>[test_storyboard_brief.py](../tests/test_storyboard_brief.py) · 1<br>[test_discovery_brief.py](../tests/test_discovery_brief.py) · 4 | 7 hàm, 5 dùng PostgreSQL | Nghĩa của dữ kiện ưu tiên 1 chờ chủ dự án xác nhận.<br>Chưa có màn hình cho `discovery`.<br>G-NT |
| AGY-03 | Commercial | L3 | [test_commercial.py](../tests/test_commercial.py) · 2<br>[test_contracts.py](../tests/test_contracts.py) · 1 | 3 hàm, 3 dùng PostgreSQL | Chữ ký trong sandbox không có giá trị pháp lý.<br>G-PL, G-NT |
| AGY-04 | Client Portal | L3 | [test_review_lifecycle.py](../tests/test_review_lifecycle.py) · 3<br>[test_recipients.py](../tests/test_recipients.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Khách mời thật.<br>G-DN, G-NT |
| AGY-05 | Project/PMO | L3 | [test_work_order_context.py](../tests/test_work_order_context.py) · 1<br>[test_dynamic_execution.py](../tests/test_dynamic_execution.py) · 1<br>[test_wait_diagnostics.py](../tests/test_wait_diagnostics.py) · 1<br>[test_node_leases.py](../tests/test_node_leases.py) · 1<br>[test_work_order_delay.py](../tests/test_work_order_delay.py) · 3 | 7 hàm, 5 dùng PostgreSQL | Điều phối nhiều dự án cùng lúc.<br>G-NT |
| AGY-06 | Account Operations | L3 | [test_campaign_role_desk.py](../tests/test_campaign_role_desk.py) · 1<br>[test_rfq_desk_authority.py](../tests/test_rfq_desk_authority.py) · 1<br>[test_account_owner.py](../tests/test_account_owner.py) · 4 | 6 hàm, 6 dùng PostgreSQL | Sức khỏe tài khoản và gia hạn.<br>Chưa có màn hình cho `account-owner`.<br>G-NT |
| AGY-07 | Service Finance | L3 | [test_campaign_appointments.py](../tests/test_campaign_appointments.py) · 1<br>[test_campaign_operations.py](../tests/test_campaign_operations.py) · 1<br>[test_measurement_integrity.py](../tests/test_measurement_integrity.py) · 1<br>[test_service_finance.py](../tests/test_service_finance.py) · 1 | 4 hàm, 3 dùng PostgreSQL | Đối chiếu kế toán và biên lợi nhuận thật.<br>Chưa có màn hình cho `service-finance`.<br>G-TT, G-NT |
| AGY-08 | Feedback & Change | L3 | [test_c3_clarification.py](../tests/test_c3_clarification.py) · 1<br>[test_revision_evidence.py](../tests/test_revision_evidence.py) · 1<br>[test_claim_desk.py](../tests/test_claim_desk.py) · 1 | 3 hàm, 3 dùng PostgreSQL | Tính phí của lần sửa chưa nối vào hợp đồng.<br>G-NT |
| MKT-01 | Market Intelligence | L3 | [test_research_strategy.py](../tests/test_research_strategy.py) · 2<br>[test_registry.py](../tests/test_registry.py) · 1<br>[test_wf03_decision_candidate.py](../tests/test_wf03_decision_candidate.py) · 1<br>[test_market_observations.py](../tests/test_market_observations.py) · 5 | 9 hàm, 7 dùng PostgreSQL | Tự lấy nguồn từ web.<br>G-MH, G-NT |
| MKT-02 | Audience & Customer Journey | L2 | [test_strategy_handoff_contract.py](../tests/test_strategy_handoff_contract.py) · 2<br>[test_wf03_shadow.py](../tests/test_wf03_shadow.py) · 2 | 4 hàm, 0 dùng PostgreSQL | Phỏng vấn khách hàng thật.<br>G-MH, G-NT |
| MKT-03 | Brand Management | L3 | [test_brand_kit.py](../tests/test_brand_kit.py) · 2<br>[test_knowledge_commercial.py](../tests/test_knowledge_commercial.py) · 1<br>[test_knowledge_identifier_scope.py](../tests/test_knowledge_identifier_scope.py) · 2<br>[test_claim_desk.py](../tests/test_claim_desk.py) · 1 | 6 hàm, 5 dùng PostgreSQL | Chủ thương hiệu xác nhận quyền sử dụng.<br>G-PL, G-NT |
| MKT-04 | Product Marketing & GTM | L3 | [test_gtm_battlecard.py](../tests/test_gtm_battlecard.py) · 3 | 3 hàm, 2 dùng PostgreSQL | Người bán hàng dùng thử tài liệu so sánh.<br>G-MH, G-NT |
| MKT-05 | Marketing Strategy | L3 | [test_strategy_study.py](../tests/test_strategy_study.py) · 3<br>[test_sales_targets.py](../tests/test_sales_targets.py) · 6<br>[test_capacity_math.py](../tests/test_capacity_math.py) · 3<br>[test_sales_capacity.py](../tests/test_sales_capacity.py) · 5<br>[test_sales_planner.py](../tests/test_sales_planner.py) · 6<br>[test_wf03_shadow.py](../tests/test_wf03_shadow.py) · 1 | 24 hàm, 17 dùng PostgreSQL | Chuyên viên chấp nhận chiến lược.<br>G-MH, G-NT |
| MKT-06 | Integrated Campaign | L3 | [test_campaign_backward_schedule.py](../tests/test_campaign_backward_schedule.py) · 3<br>[test_campaign_planner.py](../tests/test_campaign_planner.py) · 1 | 4 hàm, 3 dùng PostgreSQL | Lịch của nhiều chiến dịch.<br>G-NT |
| MKT-07 | Content & Editorial | L3 | [test_c3_content_gate.py](../tests/test_c3_content_gate.py) · 2<br>[test_c3_editorial.py](../tests/test_c3_editorial.py) · 1<br>[test_revision_evidence.py](../tests/test_revision_evidence.py) · 1<br>[test_claim_sheets.py](../tests/test_claim_sheets.py) · 4 | 8 hàm, 2 dùng PostgreSQL | Biên tập viên chấp nhận bài.<br>Chưa có màn hình cho `claim-sheets`.<br>G-MH, G-NT |
| MKT-08 | Creative Asset Studio | L3 | [test_video_storyboard.py](../tests/test_video_storyboard.py) · 2<br>[test_storyboard_editions.py](../tests/test_storyboard_editions.py) · 2 | 4 hàm, 3 dùng PostgreSQL | Ảnh và video quay thật, quyền tài sản.<br>G-TAI, G-PL, G-NT |
| MKT-09 | Social & Community | L3 | [test_campaign_lab.py](../tests/test_campaign_lab.py) · 1<br>[test_content_pack_outputs.py](../tests/test_content_pack_outputs.py) · 1<br>[test_community_desk.py](../tests/test_community_desk.py) · 7 | 9 hàm, 7 dùng PostgreSQL | Đọc bình luận và đăng bài thật.<br>Chưa có màn hình cho `community`.<br>G-KN, G-NT |
| MKT-10 | Paid Media / Ads | L3 | [test_campaign_operations.py](../tests/test_campaign_operations.py) · 1<br>[test_campaign_lab.py](../tests/test_campaign_lab.py) · 2<br>[test_campaign_planner.py](../tests/test_campaign_planner.py) · 1<br>[test_spend_lock.py](../tests/test_spend_lock.py) · 3 | 7 hàm, 3 dùng PostgreSQL | Chi tiền quảng cáo thật.<br>G-KN, G-NT |
| MKT-11 | SEO/GEO | L3 | [test_role_qa.py](../tests/test_role_qa.py) · 2<br>[test_landing_render_output.py](../tests/test_landing_render_output.py) · 1<br>[test_c3_skill_library.py](../tests/test_c3_skill_library.py) · 1<br>[test_page_structured_data.py](../tests/test_page_structured_data.py) · 8<br>[test_page_proposals.py](../tests/test_page_proposals.py) · 3 | 15 hàm, 11 dùng PostgreSQL | Đọc website thật và số liệu tìm kiếm.<br>Chưa có màn hình cho `page-check`, `page-proposals`.<br>G-KN, G-NT |
| MKT-12 | Website & CRO | L3 | [test_production_studios.py](../tests/test_production_studios.py) · 1<br>[test_moc_rfq_layouts.py](../tests/test_moc_rfq_layouts.py) · 1<br>[test_business_intake.py](../tests/test_business_intake.py) · 1<br>[test_landing_render_output.py](../tests/test_landing_render_output.py) · 1<br>[test_landing_mobile.py](../tests/test_landing_mobile.py) · 4 | 8 hàm, 1 dùng PostgreSQL | Trang công khai và thử nghiệm A/B.<br>G-KN, G-NT |
| MKT-13 | CRM & Lifecycle | L3 | [test_sales_journey_reliability.py](../tests/test_sales_journey_reliability.py) · 1<br>[test_campaign_appointments.py](../tests/test_campaign_appointments.py) · 1<br>[test_rfq_desk_authority.py](../tests/test_rfq_desk_authority.py) · 1 | 3 hàm, 3 dùng PostgreSQL | Gửi tin chăm sóc thật.<br>Chưa có màn hình cho `contact-sequences`.<br>G-KN, G-PL, G-NT |
| MKT-14 | PR & Influence | L3 | [test_influence.py](../tests/test_influence.py) · 3<br>[test_stage3_text_is_data.py](../tests/test_stage3_text_is_data.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Liên hệ KOL và ký hợp đồng diễn ra ngoài hệ thống.<br>G-PL, G-NT |
| MKT-15 | Ecommerce/Trade | L3 | [test_knowledge_commerce_conditions.py](../tests/test_knowledge_commerce_conditions.py) · 1<br>[test_rfq_material_units.py](../tests/test_rfq_material_units.py) · 1<br>[test_campaign_operations.py](../tests/test_campaign_operations.py) · 1<br>[test_case_split.py](../tests/test_case_split.py) · 7 | 10 hàm, 10 dùng PostgreSQL | Tồn kho và đơn hàng từ sàn.<br>Chưa có màn hình cho `case-splits`.<br>G-KN, G-NT |
| MKT-16 | Marketing Data Hub | L3 | [test_measurement_integrity.py](../tests/test_measurement_integrity.py) · 2<br>[test_sales_journey_reliability.py](../tests/test_sales_journey_reliability.py) · 1<br>[test_rfq_evidence.py](../tests/test_rfq_evidence.py) · 1 | 4 hàm, 1 dùng PostgreSQL | Lấy số liệu tự động. Hiện nhập bằng tệp CSV.<br>G-KN, G-NT |
| MKT-17 | Analytics & Attribution | L2 | [test_measurement_integrity.py](../tests/test_measurement_integrity.py) · 3<br>[test_campaign_lab.py](../tests/test_campaign_lab.py) · 1 | 4 hàm, 0 dùng PostgreSQL | Số liệu thật từ nền tảng.<br>G-KN, G-NT |
| MKT-18 | Reporting & Intelligence | L2 | [test_measurement_integrity.py](../tests/test_measurement_integrity.py) · 2<br>[test_campaign_operations.py](../tests/test_campaign_operations.py) · 1<br>[test_period_report.py](../tests/test_period_report.py) · 2<br>[test_revops.py](../tests/test_revops.py) · 4<br>[test_revops_breakdown.py](../tests/test_revops_breakdown.py) · 3<br>[test_revops_reconciliation.py](../tests/test_revops_reconciliation.py) · 3<br>[test_service_cost_math.py](../tests/test_service_cost_math.py) · 2<br>[test_revops_service_costs.py](../tests/test_revops_service_costs.py) · 3<br>[test_revops_forecast.py](../tests/test_revops_forecast.py) · 3<br>[test_forecast_math.py](../tests/test_forecast_math.py) · 3<br>[test_forecast_history.py](../tests/test_forecast_history.py) · 3<br>[test_forecast_variance.py](../tests/test_forecast_variance.py) · 5<br>[test_forecast_trace.py](../tests/test_forecast_trace.py) · 3<br>[test_order_trace.py](../tests/test_order_trace.py) · 3<br>[test_order_reductions.py](../tests/test_order_reductions.py) · 4<br>[test_reduction_math.py](../tests/test_reduction_math.py) · 5<br>[test_order_math.py](../tests/test_order_math.py) · 3<br>[test_trace_math.py](../tests/test_trace_math.py) · 3<br>[test_history_math.py](../tests/test_history_math.py) · 3 | 58 hàm, 19 dùng PostgreSQL | Đối chiếu ERP. Cách cộng hoàn tiền của đơn đã hủy chờ chủ dự án.<br>Chưa có màn hình cho `period-report`.<br>G-KN, G-NT |
| MKT-19 | Budget & Optimization | L3 | [test_budget_burn.py](../tests/test_budget_burn.py) · 3<br>[test_campaign_commission.py](../tests/test_campaign_commission.py) · 1 | 4 hàm, 3 dùng PostgreSQL | Chi thật. Ngân sách hiện là mô phỏng.<br>G-KN, G-NT |
| MKT-20 | Localization & Regional | L2 | [test_semantic_commercial.py](../tests/test_semantic_commercial.py) · 1<br>[test_landing_render_output.py](../tests/test_landing_render_output.py) · 1<br>[test_knowledge_scope_aliases.py](../tests/test_knowledge_scope_aliases.py) · 1<br>[test_localization.py](../tests/test_localization.py) · 5 | 8 hàm, 1 dùng PostgreSQL | Chỉ hai ngôn ngữ vi-VN và en-US.<br>G-MH, G-NT |
| AIO-01 | AI Director Command Center | L3 | [test_dynamic_plan.py](../tests/test_dynamic_plan.py) · 2<br>[test_c3_clarification.py](../tests/test_c3_clarification.py) · 1<br>[test_company_operations.py](../tests/test_company_operations.py) · 1<br>[test_task_stop.py](../tests/test_task_stop.py) · 6 | 10 hàm, 5 dùng PostgreSQL | Chưa tự chặn việc đã chạm điều kiện dừng.<br>G-MH, G-NT |
| AIO-02 | Orchestration | L3 | [test_workforce.py](../tests/test_workforce.py) · 1<br>[test_guide_dispatcher_restart.py](../tests/test_guide_dispatcher_restart.py) · 1<br>[test_dynamic_execution.py](../tests/test_dynamic_execution.py) · 1<br>[test_node_leases.py](../tests/test_node_leases.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Chạy hàng đợi ở tải thật.<br>G-TAI, G-NT |
| AIO-03 | Agent Registry | L3 | [test_adapter_fingerprint.py](../tests/test_adapter_fingerprint.py) · 2<br>[test_registry.py](../tests/test_registry.py) · 2 | 4 hàm, 2 dùng PostgreSQL | Kích hoạt bản đầu và gỡ thu hồi chưa cần người thứ hai. Chờ chủ dự án.<br>G-NT |
| AIO-04 | Model Gateway | L3 | [test_pool_dispatch.py](../tests/test_pool_dispatch.py) · 2<br>[test_dynamic_execution.py](../tests/test_dynamic_execution.py) · 1<br>[test_company_operations.py](../tests/test_company_operations.py) · 1 | 4 hàm, 3 dùng PostgreSQL | Mô hình trả phí chưa được phép gọi.<br>G-MH, G-NT |
| AIO-05 | Tools/Connectors Gateway | L3 | [test_webhooks.py](../tests/test_webhooks.py) · 3<br>[test_effect_preview.py](../tests/test_effect_preview.py) · 3 | 6 hàm, 4 dùng PostgreSQL | Quyền OAuth và biên nhận của nền tảng thật.<br>G-KN, G-NT |
| AIO-06 | Knowledge & Memory | L3 | [test_brand_kit.py](../tests/test_brand_kit.py) · 2<br>[test_strategy_runtime_handoff.py](../tests/test_strategy_runtime_handoff.py) · 1<br>[test_mi03_manifest_access.py](../tests/test_mi03_manifest_access.py) · 1<br>[test_wf03_decision_candidate.py](../tests/test_wf03_decision_candidate.py) · 1<br>[test_knowledge_validity.py](../tests/test_knowledge_validity.py) · 1 | 6 hàm, 3 dùng PostgreSQL | Thời hạn lưu dữ liệu.<br>G-PL, G-PH, G-NT |
| AIO-07 | Human-in-the-loop | L3 | [test_client_reviewer_other_approvals.py](../tests/test_client_reviewer_other_approvals.py) · 1<br>[test_revision_evidence.py](../tests/test_revision_evidence.py) · 1<br>[test_review_lifecycle.py](../tests/test_review_lifecycle.py) · 2<br>[test_review_changes.py](../tests/test_review_changes.py) · 3 | 7 hàm, 7 dùng PostgreSQL | Nghiệm thu với mọi loại tài sản.<br>G-NT |
| AIO-08 | Artifact/Version | L2 | [test_provenance_chain.py](../tests/test_provenance_chain.py) · 2<br>[test_c3_authority.py](../tests/test_c3_authority.py) · 1<br>[test_production_evidence_bundle.py](../tests/test_production_evidence_bundle.py) · 1 | 4 hàm, 1 dùng PostgreSQL | Chưa thu hồi được bản khách đã tải về.<br>G-NT |
| AIO-09 | Evals & QA | L3 | [test_department_official_pilot.py](../tests/test_department_official_pilot.py) · 2<br>[test_department_handoff_benchmark.py](../tests/test_department_handoff_benchmark.py) · 1<br>[test_c3_skill_library.py](../tests/test_c3_skill_library.py) · 1<br>[test_evaluation_desk.py](../tests/test_evaluation_desk.py) · 8 | 12 hàm, 8 dùng PostgreSQL | Người làm nghề chấm thật.<br>Chưa có màn hình cho `evaluations`.<br>G-MH, G-NT |
| AIO-10 | Security & Audit | L3 | [test_error_response_hygiene.py](../tests/test_error_response_hygiene.py) · 2<br>[test_cross_tenant_resource_sweep.py](../tests/test_cross_tenant_resource_sweep.py) · 1<br>[test_commercial.py](../tests/test_commercial.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Sự kiện sau lần niêm phong cuối chưa được bảo vệ.<br>Chưa có màn hình cho `event-seals`.<br>G-BM, G-NT |
| AIO-11 | Scheduling & Incident | L3 | [test_node_leases.py](../tests/test_node_leases.py) · 2<br>[test_guide_dispatcher_restart.py](../tests/test_guide_dispatcher_restart.py) · 1<br>[test_webhooks.py](../tests/test_webhooks.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Trực sự cố và phục hồi thật.<br>G-PH, G-HT, G-NT |
| AIO-12 | Usage Economics | L3 | [test_wf03_budget.py](../tests/test_wf03_budget.py) · 1<br>[test_pool_dispatch.py](../tests/test_pool_dispatch.py) · 1<br>[test_registry.py](../tests/test_registry.py) · 1<br>[test_node_leases.py](../tests/test_node_leases.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Giá thành của việc đã được khách nhận.<br>G-HT, G-NT |

### 24 workflow

| Mã | Tên | Mức | Bằng chứng | Đã chạy | Còn thiếu và cổng |
|---|---|---|---|---|---|
| WF-01 | Lead-to-Client | L3 | [test_lead_desk.py](../tests/test_lead_desk.py) · 4<br>[test_rfq_lead_links.py](../tests/test_rfq_lead_links.py) · 2<br>[test_commercial.py](../tests/test_commercial.py) · 2 | 8 hàm, 7 dùng PostgreSQL | Chỉ đối chiếu nội bộ khi có biểu mẫu gắn đúng biên nhận landing và hai quản trị viên. Ngoài phạm vi có xác minh chủ số hay email, CRM thật, hợp đồng khung, phụ lục và chuyển bộ nhận diện sang WF-02.<br>G-PL, G-NT |
| WF-02 | Brand Onboarding | L3 | [test_brand_kit.py](../tests/test_brand_kit.py) · 4<br>[test_campaign_planner.py](../tests/test_campaign_planner.py) · 1<br>[test_knowledge_authority_race.py](../tests/test_knowledge_authority_race.py) · 1<br>[test_influence.py](../tests/test_influence.py) · 1 | 7 hàm, 5 dùng PostgreSQL | Chỉ hai ảnh mẫu cho một tài liệu Studio. Kiểm lại khi thao tác. Chưa có tải ảnh khách, bảng hỏi, trích xuất tệp hoặc thu hồi bản đã tải ra ngoài.<br>G-PL, G-NT |
| WF-03 | Audit & Research | L3 | [test_icp_profile.py](../tests/test_icp_profile.py) · 2 | 2 hàm, 2 dùng PostgreSQL | Tự lấy nguồn từ web.<br>G-MH, G-NT |
| WF-04 | Annual/Quarter Strategy | L3 | [test_quarter_strategy.py](../tests/test_quarter_strategy.py) · 6 | 6 hàm, 6 dùng PostgreSQL | Chiến lược theo năm; nối tự động từ chân dung khách hàng của WF-03; đối chiếu ngân sách và thời hạn của các kế hoạch với ba mức ngân sách và với quý; bắt buộc người khác duyệt kế hoạch chiến dịch; đo kết quả thực của KPI chính vào cuối quý.<br>G-MH, G-NT |
| WF-05 | Product Launch/GTM | L3 | [test_rival_prices.py](../tests/test_rival_prices.py) · 3<br>[test_gtm_battlecard.py](../tests/test_gtm_battlecard.py) · 2 | 5 hàm, 4 dùng PostgreSQL | Theo dõi sau ra mắt; tự lấy giá từ trang của đối thủ; quy đổi tỷ giá.<br>G-KN, G-NT |
| WF-06 | Campaign Factory | L3 | [test_work_order_delay.py](../tests/test_work_order_delay.py) · 1<br>[test_campaign_backward_schedule.py](../tests/test_campaign_backward_schedule.py) · 1<br>[test_campaign_brief_pair.py](../tests/test_campaign_brief_pair.py) · 2<br>[test_storyboard_brief.py](../tests/test_storyboard_brief.py) · 1 | 5 hàm, 3 dùng PostgreSQL | SQLite dựng liên kết có sẵn. PostgreSQL xếp việc thật trong lab, chưa chạy mô hình hay đăng thật.<br>G-MH, G-KN, G-NT |
| WF-07 | Content Calendar | L3 | [test_content_pack_outputs.py](../tests/test_content_pack_outputs.py) · 1<br>[test_channel_editions.py](../tests/test_channel_editions.py) · 1<br>[test_c3_content_gate.py](../tests/test_c3_content_gate.py) · 2<br>[test_seo_qualifiers.py](../tests/test_seo_qualifiers.py) · 2 | 6 hàm, 2 dùng PostgreSQL | Lịch chỉ có ngày của từng gói, không đặt giờ lên kênh thật.<br>G-MH, G-KN, G-NT |
| WF-08 | Creative & Video | L3 | [test_production_studios.py](../tests/test_production_studios.py) · 1<br>[test_video_storyboard.py](../tests/test_video_storyboard.py) · 1<br>[test_storyboard_editions.py](../tests/test_storyboard_editions.py) · 2 | 4 hàm, 2 dùng PostgreSQL | Hình do bộ dựng tất định vẽ, không phải ảnh sản phẩm hay video quay thật; phần storyboard chỉ chạy trên PostgreSQL.<br>G-TAI, G-PL, G-NT |
| WF-09 | Social Publishing | L2 | [test_campaign_lab.py](../tests/test_campaign_lab.py) · 1<br>[test_effect_preview.py](../tests/test_effect_preview.py) · 1<br>[test_campaign_operations.py](../tests/test_campaign_operations.py) · 1 | 3 hàm, 0 dùng PostgreSQL | Phiếu thuộc sandbox: không kênh thật nào được nối, không có mã bài đăng từ xa để đối chiếu.<br>G-KN, G-NT |
| WF-10 | Community & Reputation | L3 | [test_reply_drafts.py](../tests/test_reply_drafts.py) · 2<br>[test_community_desk.py](../tests/test_community_desk.py) · 1 | 3 hàm, 3 dùng PostgreSQL | Chưa có màn hình, chỉ dùng được qua API. Người viết nháp, không phải mô hình; bản đã duyệt do người tự đăng, hệ thống không gửi.<br>Chưa có màn hình cho `community`.<br>G-KN, G-NT |
| WF-11 | SEO/GEO | L3 | [test_page_proposals.py](../tests/test_page_proposals.py) · 4<br>[test_page_structured_data.py](../tests/test_page_structured_data.py) · 4 | 8 hàm, 8 dùng PostgreSQL | Chưa có màn hình, chỉ dùng được qua API. Đọc website thật, xác minh nguồn giá bán, xử lý bảng giá phức tạp và ghi vào CMS.<br>Chưa có màn hình cho `page-check`, `page-proposals`.<br>G-KN, G-NT |
| WF-12 | Ads Planning/Execution | L3 | [test_spend_lock.py](../tests/test_spend_lock.py) · 1<br>[test_ad_accounts.py](../tests/test_ad_accounts.py) · 3 | 4 hàm, 3 dùng PostgreSQL | Gọi API quảng cáo thật; đối chiếu tài khoản với nền tảng do người làm.<br>G-KN, G-NT |
| WF-13 | Landing/CRO | L2 | [test_production_studios.py](../tests/test_production_studios.py) · 1<br>[test_landing_mobile.py](../tests/test_landing_mobile.py) · 1 | 2 hàm, 0 dùng PostgreSQL | A/B test và bước tối ưu; trang chỉ mở trong lab.<br>G-KN, G-NT |
| WF-14 | Lifecycle/CRM | L3 | [test_contact_sequences.py](../tests/test_contact_sequences.py) · 6 | 6 hàm, 5 dùng PostgreSQL | Chưa có màn hình, chỉ dùng được qua API. Liên hệ là mã tổng hợp; không gửi thật nên không đo được tỷ lệ tới nơi; opt-out do nhân viên ghi.<br>Chưa có màn hình cho `contact-sequences`.<br>G-KN, G-PL, G-NT |
| WF-15 | PR/Influencer/Events | L3 | [test_influence.py](../tests/test_influence.py) · 1<br>[test_influence_execution.py](../tests/test_influence_execution.py) · 3 | 4 hàm, 4 dùng PostgreSQL | Liên hệ KOL và ký hợp đồng diễn ra ngoài hệ thống.<br>G-PL, G-NT |
| WF-16 | Ecommerce/Trade | L3 | [test_case_split.py](../tests/test_case_split.py) · 1<br>[test_run143_together.py](../tests/test_run143_together.py) · 1 | 2 hàm, 2 dùng PostgreSQL | Chưa có màn hình, chỉ dùng được qua API. Tồn kho thật, kế hoạch khuyến mãi và đăng lên sàn.<br>Chưa có màn hình cho `case-splits`.<br>G-KN, G-NT |
| WF-17 | Analytics Ingestion | L3 | [test_figure_snapshots.py](../tests/test_figure_snapshots.py) · 3<br>[test_webhooks.py](../tests/test_webhooks.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Lấy số liệu theo lịch hoặc qua API từ nền tảng thật; hiện chỉ có tệp CSV do người nhập và sự kiện webhook có chữ ký.<br>G-KN, G-NT |
| WF-18 | Marketing Reporting | L3 | [test_weekly_report.py](../tests/test_weekly_report.py) · 3 | 3 hàm, 3 dùng PostgreSQL | Xuất tệp PDF ngoài chức năng in của trình duyệt; gộp nhiều chiến dịch của một khách vào một trang; lấy số từ tài khoản quảng cáo hoặc tệp số liệu đã nhập; gửi email báo cáo; tự lập báo cáo khi tuần kết thúc.<br>G-KN, G-NT |
| WF-19 | Optimization Loop | L3 | [test_optimization_questions.py](../tests/test_optimization_questions.py) · 5 | 5 hàm, 3 dùng PostgreSQL | Phát hiện bất thường tự động, mô phỏng trước khi áp dụng, thực hiện thay đổi thật và đo lại sau khi áp dụng nằm ngoài phép thử; giả thuyết nguyên nhân chỉ được ghi thành một dòng chữ.<br>G-KN, G-NT |
| WF-20 | Lead-to-Sales | L3 | [test_sales_journey_reliability.py](../tests/test_sales_journey_reliability.py) · 1<br>[test_campaign_operations.py](../tests/test_campaign_operations.py) · 1<br>[test_business_intake.py](../tests/test_business_intake.py) · 1 | 3 hàm, 2 dùng PostgreSQL | Đẩy sang CRM bên ngoài; bước rút RFQ chỉ chạy trên PostgreSQL.<br>G-KN, G-PL, G-NT |
| WF-21 | Client Feedback & Change | L3 | [test_review_changes.py](../tests/test_review_changes.py) · 2<br>[test_review_lifecycle.py](../tests/test_review_lifecycle.py) · 1<br>[test_client_decision_scope.py](../tests/test_client_decision_scope.py) · 1 | 4 hàm, 4 dùng PostgreSQL | Tính phí của lần sửa nối tự động vào SOW.<br>G-NT |
| WF-22 | Incident & Recovery | L3 | [test_support_desk.py](../tests/test_support_desk.py) · 2<br>[test_sandbox_storage_contract.py](../tests/test_sandbox_storage_contract.py) · 1<br>[test_restore_authority.py](../tests/test_restore_authority.py) · 6<br>[test_restore_rehearsal.py](../tests/test_restore_rehearsal.py) · 2<br>[test_restore_costs.py](../tests/test_restore_costs.py) · 2<br>[test_restore_restart.py](../tests/test_restore_restart.py) · 3<br>[test_knowledge_permissions.py](../tests/test_knowledge_permissions.py) · 1 | 17 hàm, 4 dùng PostgreSQL | Diễn tập ngoại tuyến với lịch sử tổng hợp và ngắt tiến trình con trên SQLite tạm. Đổi tiến trình điều phối, kiểm mốc và chi phí trên dữ liệu tổng hợp. API kiểm writer còn sống. Phục hồi thật vẫn BLOCKED, thiếu nguồn độc lập, xác minh cách ly và chốt ghi. Cảnh báo ngoài và hậu kiểm còn mở.<br>G-PH, G-HT, G-NT |
| WF-23 | Weekly/Monthly Operations | L3 | [test_weekly_handover.py](../tests/test_weekly_handover.py) · 4 | 4 hàm, 2 dùng PostgreSQL | Chưa có màn hình, chỉ dùng được qua API. Tình trạng hóa đơn và chi so với kế hoạch đọc ở màn khác; phiếu lập khi người duyệt yêu cầu, không chạy theo lịch.<br>Chưa có màn hình cho `weekly-handovers`.<br>G-NT |
| WF-24 | Subscription Lifecycle | L3 | [test_billing_callbacks.py](../tests/test_billing_callbacks.py) · 4 | 4 hàm, 4 dùng PostgreSQL | Cổng thanh toán thật và tiền thật; việc ghi sổ tự động không cần người bấm; báo về thu thất bại và trả một phần.<br>G-TT, G-NT |

### 37 vai trò AI

L0 nghĩa là AI của vai trò đó chưa chạy. Người vẫn có thể làm việc này trên các màn hình hiện có. Mức của vai trò đã gắn chỉ nói về phần việc nêu trong bảng, với câu trả lời do phép thử đặt sẵn. Chất lượng của mô hình nằm ở cổng G-MH.

| Mã trong catalog | Phòng | Mức | Phần việc đã gắn | Bằng chứng | Đã chạy | Cổng |
|---|---|---|---|---|---|---|
| ai-managing-director | Ban điều hành | L3 | Chia việc trong WF-03, WF-13, WF-08 và bản hướng dẫn sản phẩm | [test_research_strategy.py](../tests/test_research_strategy.py) · 1<br>[test_product_guide_runtime.py](../tests/test_product_guide_runtime.py) · 1 | 2 hàm, 1 dùng PostgreSQL | G-MH, G-NT |
| ai-marketing-operations-director | Ban điều hành | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-resource-project-manager | Ban điều hành | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-executive-assistant | Ban điều hành | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-business-development | Khối khách hàng và kinh doanh | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-solutions-consultant | Khối khách hàng và kinh doanh | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-account-director | Khối khách hàng và kinh doanh | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-client-success | Khối khách hàng và kinh doanh | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-commercial-proposal-specialist | Khối khách hàng và kinh doanh | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-market-researcher | Khối Insights, Strategy & Brand | L3 | Tóm tắt nguồn đã ghim trong WF-03 | [test_research_strategy.py](../tests/test_research_strategy.py) · 2 | 2 hàm, 2 dùng PostgreSQL | G-MH, G-NT |
| ai-consumer-insights-analyst | Khối Insights, Strategy & Brand | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-competitor-intelligence | Khối Insights, Strategy & Brand | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-marketing-strategist | Khối Insights, Strategy & Brand | L3 | Soạn đề xuất chiến lược trong WF-03 | [test_research_strategy.py](../tests/test_research_strategy.py) · 2 | 2 hàm, 1 dùng PostgreSQL | G-MH, G-NT |
| ai-brand-strategist | Khối Insights, Strategy & Brand | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-product-marketing-gtm | Khối Insights, Strategy & Brand | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-customer-journey-planner | Khối Insights, Strategy & Brand | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-creative-director | Khối Creative & Content | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-copywriter-content-strategist | Khối Creative & Content | L3 | Viết nội dung trang đích trong WF-13 và bản hướng dẫn sản phẩm | [test_registry.py](../tests/test_registry.py) · 1<br>[test_role_qa.py](../tests/test_role_qa.py) · 1 | 2 hàm, 1 dùng PostgreSQL | G-MH, G-NT |
| ai-social-content-specialist | Khối Creative & Content | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-visual-design | Khối Creative & Content | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-video-storyboard | Khối Creative & Content | L3 | Dựng storyboard trong WF-08 bằng quy tắc cố định, không gọi mô hình | [test_video_storyboard.py](../tests/test_video_storyboard.py) · 1 | 1 hàm, 1 dùng PostgreSQL | G-MH, G-NT |
| ai-editorial-localization | Khối Creative & Content | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-digital-asset-librarian | Khối Creative & Content | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-performance-media-planner | Khối Activation & Growth | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-google-ads-specialist | Khối Activation & Growth | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-meta-ads-specialist | Khối Activation & Growth | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-tiktok-linkedin-channel-specialist | Khối Activation & Growth | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-seo-geo-specialist | Khối Activation & Growth | L3 | Viết tiêu đề và mô tả tìm kiếm trong WF-13 | [test_registry.py](../tests/test_registry.py) · 1<br>[test_role_qa.py](../tests/test_role_qa.py) · 2 | 3 hàm, 1 dùng PostgreSQL | G-MH, G-NT |
| ai-website-cro-specialist | Khối Activation & Growth | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-crm-lifecycle-specialist | Khối Activation & Growth | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-pr-influencer-event-coordinator | Khối Activation & Growth | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-marketing-data-analyst | Khối Data, Governance & Quality | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-attribution-experiment-analyst | Khối Data, Governance & Quality | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-martech-tracking-specialist | Khối Data, Governance & Quality | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-content-qa | Khối Data, Governance & Quality | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-policy-brand-compliance | Khối Data, Governance & Quality | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
| ai-cost-capacity-analyst | Khối Data, Governance & Quality | L0 | Chưa có bộ nối | — | — | Cần bộ nối riêng. G-MH, G-NT |
<!-- END AMC GENERATED READINESS TABLES -->
