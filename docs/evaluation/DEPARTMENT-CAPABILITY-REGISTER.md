# Sổ năng lực phòng Marketing

## Từng lượt gọi AI

Phần này cho biết mỗi vai trò AI đang chạy làm được gì, giao cho ai và đã được thử đến đâu. Số liệu lấy từ bản phát hành, bản ghi lần chạy và [biên nhận phép thử](release-readiness/receipts.json). Cập nhật bằng `python scripts/capability_register.py --write`.

- **L0:** vai trò chưa có adapter.
- **L1:** có phép thử chưa đạt trong lần chạy đã ghi.
- **L2:** mọi phép thử đều đạt.
- **L3:** mọi phép thử đều đạt, có chạy trên PostgreSQL.

L3 nói về phần mềm: câu trả lời trong phép thử được đặt sẵn. L3 không nói bài viết của mô hình dùng được. Chất lượng bài viết ở bảng «So với mốc tất định». Chưa có người làm nghề nào chấm.

<!-- BEGIN AMC GENERATED CAPABILITY REGISTER -->
Có 11 lượt gọi adapter ở 4 bản phát hành mới nhất. 6 trong 37 vai trò có adapter. Nhãn trong catalog: `specification_only` 37.

#### Từng lượt gọi

| Bản phát hành | Adapter · vai trò | Cách chạy | Đầu ra | Người nhận | Lần chạy đã ghi | Mức |
|---|---|---|---|---|---|---|
| WF-03/research-strategy-draft@3 | `director@4` · `ai-managing-director` | mô hình trong máy | Hai câu giao việc | Lượt research và strategy | 26 lượt, 25 đạt hợp đồng; 13251 token vào, 1051 ra. | L3 |
| WF-03/research-strategy-draft@3 | `research@4` · `ai-market-researcher` | mô hình trong máy | Vấn đề của người mua, phân khúc, câu hỏi và bằng chứng cần tìm | Lượt strategy, rồi biên tập viên | 25 lượt, 25 đạt hợp đồng; 19916 token vào, 2314 ra. | L3 |
| WF-03/research-strategy-draft@3 | `strategy@4` · `ai-marketing-strategist` | mô hình trong máy | Định vị, lý do, kênh, giả thuyết và cách đo | Biên tập viên sửa, người duyệt khác ký | 25 lượt, 25 đạt hợp đồng; 23828 token vào, 4093 ra. | L3 |
| WF-06/product-use-guide@1 | `director@8` · `ai-managing-director` | quy tắc cố định | Giao đúng một việc cho content | Lượt content | 1 lượt, 1 đạt hợp đồng; 0 token. | L3 |
| WF-06/product-use-guide@1 | `content@6` · `ai-copywriter-content-strategist` | mô hình trong máy | Chọn một trong hai tiêu đề và hai cách trình bày | Biên tập viên sửa, người duyệt khác ký | 2 lượt, 1 đạt hợp đồng; 220 token vào, 24 ra. Câu trả lời đặt sẵn, không phải mô hình. | L3 |
| WF-08/video-storyboard@2 | `director@7` · `ai-managing-director` | quy tắc cố định | Phân việc theo yêu cầu đã ký | Lượt content | Chưa có lần chạy ghi lại. Cần chạy và lưu biên nhận của bản này. | L3 |
| WF-08/video-storyboard@2 | `content@5` · `ai-copywriter-content-strategist` | quy tắc cố định | Lời thoại và chỉ dẫn quay theo nguồn | Lượt storyboard | Chưa có lần chạy ghi lại. Cần chạy và lưu biên nhận của bản này. | L3 |
| WF-08/video-storyboard@2 | `storyboard@2` · `ai-video-storyboard` | quy tắc cố định | Bảng cảnh, phụ đề, phần yêu cầu đã đáp ứng | Người dựng sửa, người duyệt khác ký | Chưa có lần chạy ghi lại. Cần chạy và lưu biên nhận của bản này. | L3 |
| WF-13/landing-seo-draft@6 | `director@4` · `ai-managing-director` | mô hình trong máy | Hai câu giao việc | Lượt content và seo | 25 lượt, 25 đạt hợp đồng; 12539 token vào, 865 ra. | L3 |
| WF-13/landing-seo-draft@6 | `content@4` · `ai-copywriter-content-strategist` | mô hình trong máy | Tiêu đề, lợi ích, giá trị, lời kêu gọi | Lượt seo, rồi biên tập viên | 25 lượt, 25 đạt hợp đồng; 12229 token vào, 3347 ra. | L3 |
| WF-13/landing-seo-draft@6 | `seo@5` · `ai-seo-geo-specialist` | mô hình trong máy | Ý định tìm kiếm, tiêu đề trang, mô tả | Biên tập viên sửa, người duyệt khác ký | 25 lượt, 25 đạt hợp đồng; 14491 token vào, 2893 ra. | L3 |

Ba đợt chạy của WF-03 và WF-13 chỉ lưu số tổng trong `docs/evaluation/c3-product-v2/METRICS.json`. Chúng không nằm trong cột trên, kể cả các lần hỏng:

| Đợt | Ca | Có bản nháp | Hỏng | Lượt gọi |
|---|---|---|---|---|
| Nghiên cứu giữ kín | 10 | 8 | 2 | 30 |
| Khôi phục đơn vị | 20 | 19 | 1 | 60 |
| Chạy thử | 2 | 2 | 0 | 7 |

#### 15 mục của mỗi lượt gọi

| Mục | Nơi ghi | Lượt gọi có ghi | Phép thử | Kết quả |
|---|---|---|---|---|
| vai trò | `role_id` | 11/11 | 6, ví dụ tests/test_registry.py::test_node_budget_receipt_refund_and_trace | đạt, có PostgreSQL |
| mục tiêu | `objective` | 11/11 | 5, ví dụ tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient | đạt, có PostgreSQL |
| phạm vi trách nhiệm | `forbidden_actions` | 11/11 | 6, ví dụ tests/test_workforce.py::test_brief_worker_and_approved_asset | đạt, có PostgreSQL |
| công cụ được phép | `tools` | 11/11 | 4, ví dụ tests/test_tool_broker.py::test_an_invocation_calls_only_the_approved_tools_of_its_role_and_every_call_is_recorded | đạt, có PostgreSQL |
| dữ liệu được phép truy cập | `release.knowledge_projection` | 11/11 | 4, ví dụ tests/test_workforce.py::test_brief_worker_and_approved_asset | đạt, có PostgreSQL |
| đầu vào | `inputs` | 11/11 | 3, ví dụ tests/test_workforce.py::test_brief_worker_and_approved_asset | đạt, có PostgreSQL |
| đầu ra | `outputs`, `output_schema` | 11/11 | 5, ví dụ tests/test_role_qa.py::test_labelled_role_findings | đạt, có PostgreSQL |
| tiêu chí chất lượng | `success_criteria`, `qa_policy` | 11/11 | 3, ví dụ tests/test_c3_content_gate.py::test_content_contradictions_through_api | đạt, có PostgreSQL |
| giới hạn ngân sách | `node_cap` | 11/11 | 5, ví dụ tests/test_wf03_budget.py::test_wf03_director_budget_boundary_matches_ledger | đạt, có PostgreSQL |
| điều kiện thực thi | `predecessors`, `approval` | 11/11 | 4, ví dụ tests/test_wait_diagnostics.py::test_budget_busy_capacity_and_report_match_admission | đạt, có PostgreSQL |
| điều kiện dừng | `max_attempts`, `timeout_seconds` | 11/11 | 5, ví dụ tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure | đạt, có PostgreSQL |
| xử lý lỗi | `fallback` | 11/11 | 6, ví dụ tests/test_diamond.py::test_dag_timeout_retry_and_financial_fencing | đạt, có PostgreSQL |
| lịch sử | `journal` | 11/11 | 6, ví dụ tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure | đạt, có PostgreSQL |
| quy tắc phối hợp | `predecessors`, `release.required` | 11/11 | 6, ví dụ tests/test_diamond.py::test_diamond_join_and_sibling_isolation | đạt, có PostgreSQL |
| chuyển giao nhiệm vụ | `owner`, `fallback` | 11/11 | 4, ví dụ tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient | đạt, có PostgreSQL |

| Bản phát hành | Adapter | Mục tiêu | Không được làm | Công cụ | Chờ lượt | Trần chi, micro USD | Dừng sau | Khi hỏng giao cho |
|---|---|---|---|---|---|---|---|---|
| WF-03/research-strategy-draft@3 | `director@4` | Use this role's approved knowledge projection to prepare internal Marketing work | external_write, publish, spend | không có | không có | 1000 | 3 lần hoặc 300 giây | agency editor |
| WF-03/research-strategy-draft@3 | `research@4` | Use this role's approved knowledge projection to prepare internal Marketing work | external_write, publish, spend | không có | không có | 1000 | 3 lần hoặc 300 giây | agency editor |
| WF-03/research-strategy-draft@3 | `strategy@4` | Use this role's approved knowledge projection to prepare internal Marketing work | external_write, publish, spend | không có | research | 1000 | 3 lần hoặc 300 giây | agency editor |
| WF-06/product-use-guide@1 | `director@8` | Organize the approved instructions as an internal product-page use guide. | external_write, publish, spend | không có | không có | 0 | 3 lần hoặc 300 giây | Content editor |
| WF-06/product-use-guide@1 | `content@6` | Organize the approved instructions as an internal product-page use guide. | external_write, publish, spend | không có | không có | 1000 | 3 lần hoặc 300 giây | Content editor |
| WF-08/video-storyboard@2 | `director@7` | Assign the signed brief to Content, then pass its verified handoff to Storyboard. | external_write, publish, spend | không có | không có | 0 | 3 lần hoặc 300 giây | agency creative editor |
| WF-08/video-storyboard@2 | `content@5` | Prepare a source-bound vertical-social script and production direction. | external_write, publish, spend | không có | không có | 0 | 3 lần hoặc 300 giây | agency creative editor |
| WF-08/video-storyboard@2 | `storyboard@2` | Build the storyboard from the verified Content handoff and record brief coverage. | external_write, publish, spend | không có | content | 0 | 3 lần hoặc 300 giây | agency creative editor |
| WF-13/landing-seo-draft@6 | `director@4` | Use this role's approved knowledge projection to prepare internal Marketing work | external_write, publish, spend | không có | không có | 1000 | 3 lần hoặc 300 giây | agency editor |
| WF-13/landing-seo-draft@6 | `content@4` | Use this role's approved knowledge projection to prepare internal Marketing work | external_write, publish, spend | không có | không có | 1000 | 3 lần hoặc 300 giây | agency editor |
| WF-13/landing-seo-draft@6 | `seo@5` | Use this role's approved knowledge projection to prepare internal Marketing work | external_write, publish, spend | không có | content | 1000 | 3 lần hoặc 300 giây | agency editor |

#### 16 mục hệ thống

| Mục | Phép thử | Kết quả |
|---|---|---|
| điều phối tác vụ và workflow | 5, ví dụ tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure | đạt, có PostgreSQL |
| chuyển giao giữa agent | 5, ví dụ tests/test_strategy_handoff_contract.py::test_recipient_receives_approved_wording_without_upstream_editorial_material | đạt, có PostgreSQL |
| trí nhớ bền | 10, ví dụ tests/test_brief_knowledge.py::test_internal_brief_pins_selected_revisions_without_importing_source_data | đạt, có PostgreSQL |
| truy xuất tri thức | 4, ví dụ tests/test_knowledge_permissions.py::test_second_qualified_approver | đạt, có PostgreSQL |
| gọi công cụ | 4, ví dụ tests/test_department_dispatch_integration.py::test_dispatch_reviewed_channel_editions | đạt, có PostgreSQL |
| đầu ra có cấu trúc | 11, ví dụ tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract | đạt, có PostgreSQL |
| human-in-the-loop | 6, ví dụ tests/test_review_lifecycle.py::test_exact_version_and_independent_rights | đạt, có PostgreSQL |
| đánh giá | 4, ví dụ tests/test_c3_content_gate.py::test_content_contradictions_through_api | đạt, có PostgreSQL |
| retry | 4, ví dụ tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure | đạt, có PostgreSQL |
| timeout | 4, ví dụ tests/test_node_leases.py::test_expired_worker_and_unsent_sibling | đạt, có PostgreSQL |
| idempotency | 4, ví dụ tests/test_billing_payments.py::test_the_same_request_key_writes_once_and_other_content_is_a_conflict | đạt, có PostgreSQL |
| hủy tác vụ | 5, ví dụ tests/test_campaign_operations.py::test_paid_reservation_stale_approval_and_retry_limits | đạt, có PostgreSQL |
| audit log | 8, ví dụ tests/test_support_desk.py::test_every_staff_write_leaves_one_audit_event_and_a_client_write_leaves_none | đạt, có PostgreSQL |
| theo dõi chi phí | 5, ví dụ tests/test_workforce.py::test_brief_worker_and_approved_asset | đạt, có PostgreSQL |
| fallback và định tuyến mô hình | 11, ví dụ tests/test_adapter_fingerprint.py::test_changed_runtime_with_same_legacy_digest_yields | đạt, có PostgreSQL |
| quyền theo workspace | 5, ví dụ tests/test_business_workspace.py::test_staff_roles_tenant_client_and_private_draft | đạt, có PostgreSQL |

#### So với mốc tất định

| Workflow | Kết quả đã ghi | Nguồn | Còn thiếu |
|---|---|---|---|
| WF-03/research-strategy-draft | Chung với WF-13. Trên 8 brief có cả hai bản, 46/73 trường khác bản tất định. Lỗi cấu trúc tăng từ 0 lên 11. Hai agent chấm mù: 0/8 bản của mô hình và 2/8 bản tất định dùng được ngay. Lần đo sau: 24/24 bản phải sửa. | docs/evaluation/c3-product-v2/RESULTS.md, docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md | Mô hình đang ghim chưa hơn mốc tất định. Cần người làm Marketing chấm và một mô hình mạnh hơn. |
| WF-13/landing-seo-draft | Cùng phép so sánh ở dòng WF-03. | docs/evaluation/c3-product-v2/RESULTS.md | Như WF-03. |
| WF-08/video-storyboard | Không áp dụng: lượt gọi là quy tắc cố định, không có mô hình để so. | không có | Cần người dựng chấm bảng cảnh. |
| WF-06/product-use-guide | Đã dựng sáu trang trên hai ca với câu trả lời đặt sẵn. Mặc định đáp ứng cả hai ca; một câu trả lời đúng hợp đồng vẫn thiếu đánh số mà brief yêu cầu. | docs/evaluation/guide-qualification/quality/results.json | Chưa có lượt gọi mô hình thật. Cần được phép chạy và người đọc thử. |

#### Phép thử của từng lượt gọi

| Bản phát hành | Adapter | Phép thử | Kết quả |
|---|---|---|---|
| WF-03/research-strategy-draft@3 | `director@4` | tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient | đạt, có PostgreSQL |
| WF-03/research-strategy-draft@3 | `research@4` | tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient | đạt, có PostgreSQL |
| WF-03/research-strategy-draft@3 | `research@4` | tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract | đạt |
| WF-03/research-strategy-draft@3 | `strategy@4` | tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient | đạt, có PostgreSQL |
| WF-03/research-strategy-draft@3 | `strategy@4` | tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract | đạt |
| WF-06/product-use-guide@1 | `director@8` | tests/test_product_guide_production.py::test_recipient_commissions_exactly_one_guide_and_edits_for_independent_qa | đạt, có PostgreSQL |
| WF-06/product-use-guide@1 | `director@8` | tests/test_product_guide_runtime.py::test_director_routes_to_one_bound_specialist_without_inference | đạt |
| WF-06/product-use-guide@1 | `content@6` | tests/test_product_guide_production.py::test_recipient_commissions_exactly_one_guide_and_edits_for_independent_qa | đạt, có PostgreSQL |
| WF-06/product-use-guide@1 | `content@6` | tests/test_product_guide_runtime.py::test_content_reply_cannot_replace_source_or_inject_copy | đạt |
| WF-08/video-storyboard@2 | `director@7` | tests/test_storyboard_brief.py::test_content_checkpoint_handoff_and_current_qa | đạt, có PostgreSQL |
| WF-08/video-storyboard@2 | `content@5` | tests/test_storyboard_brief.py::test_content_checkpoint_handoff_and_current_qa | đạt, có PostgreSQL |
| WF-08/video-storyboard@2 | `content@5` | tests/test_storyboard_brief.py::test_corrupt_handoff_stops_after_one_verified_attempt | đạt, có PostgreSQL |
| WF-08/video-storyboard@2 | `storyboard@2` | tests/test_storyboard_brief.py::test_content_checkpoint_handoff_and_current_qa | đạt, có PostgreSQL |
| WF-08/video-storyboard@2 | `storyboard@2` | tests/test_storyboard_brief.py::test_same_rfq_different_brief_and_tampered_predecessor | đạt |
| WF-13/landing-seo-draft@6 | `director@4` | tests/test_c3_internal_worker.py::test_postgres_internal_task_to_editable_draft | đạt, có PostgreSQL |
| WF-13/landing-seo-draft@6 | `director@4` | tests/test_c3_skill_library.py::test_role_prompts_and_seven_asset_boundary | đạt |
| WF-13/landing-seo-draft@6 | `content@4` | tests/test_c3_internal_worker.py::test_postgres_internal_task_to_editable_draft | đạt, có PostgreSQL |
| WF-13/landing-seo-draft@6 | `content@4` | tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract | đạt |
| WF-13/landing-seo-draft@6 | `seo@5` | tests/test_c3_internal_worker.py::test_postgres_internal_task_to_editable_draft | đạt, có PostgreSQL |
| WF-13/landing-seo-draft@6 | `seo@5` | tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract | đạt |
<!-- END AMC GENERATED CAPABILITY REGISTER -->

## Ghi chép theo vòng và theo năng lực

**Bằng chứng vận hành Mailbox B.** Đã đo sáu ca thu hồi và bốn đối chứng tổng hợp trên `7695565d`. Kết quả chỉ tăng bằng chứng kỹ thuật cho Workforce, chưa thay đổi mức nghiệm thu công việc Marketing của khách hàng. [Receipt và disposition R71-01](bounded-operations/mailbox-b/REVIEW.md)

**Marketing Operations sau #72.** Nhân viên tư vấn có thể bổ sung số lượng theo đơn vị mua trên inquiry cùng scope. Rev 5 đủ dữ kiện, rev 6 phân công, rev 7 Sales nhận; quote/order/revenue bằng 0 trong fixture. Kiểm lại điều kiện mua là quyết định nghiệp vụ có thể thực hiện ngay theo quyền. Nghiên cứu, thay creative, đề xuất và duyệt tối ưu có đầu vào và người chịu trách nhiệm riêng. Kết quả vận hành mới dừng ở preflight. [Nguồn và việc tiếp theo](bounded-operations/README.md)

**Marketing → Sales Operations · kiểm định nội bộ trên PostgreSQL.** Nhân viên điều phối nhận inquiry có nguồn và consent, chuyển ca dưới MOQ để tư vấn, rồi phân công khi người phụ trách đã bổ sung đủ dữ kiện. Nhân viên Sales tiếp nhận qua Desk theo quyền hiện tại. Bằng chứng kết thúc tại receipt tiếp nhận tổng hợp. Tỷ lệ chuyển đổi thực, thời gian tiết kiệm, báo giá, đơn hàng và doanh thu thực vẫn cần kiểm định nghiệp vụ. [Hành trình và đối chứng](sales-reliability/README.md)

**WF-06/1 · Content QA đạt nội bộ; qualification nghiệp vụ còn mở.** Giá trị AI chưa đo, pilot dùng composer và bản nháp hỗ trợ ở mức PROPOSED. Giữ các giới hạn ngôn ngữ, thứ tự và cỡ mẫu. [Bằng chứng và gate](https://github.com/datnv41001/ai-company/pull/71)

**Content · guide nội bộ trên trang sản phẩm, đã merge #70.** WF-06/1 tạo một bản hướng dẫn từ những bước đã được nguồn có thẩm quyền khai báo. Worker Content chọn cách trình bày. Editor biên tập và reviewer đối chiếu bản hiện tại. Thiếu quy trình dùng sản phẩm thì dừng trước queue. Phạm vi là fixture nội bộ và phản hồi worker được kiểm soát. [Contract và bằng chứng](product-guide/README.md)

**Content Production từ Strategy Work Order · phép thử trước #70.** Content lead đọc được nhiệm vụ có CTA, placement và giới hạn claim. WF-13 tạo copy/SEO cho landing page. Ca thử trên trang sản phẩm chưa có task contract để worker thực hiện đúng guide; đường qua agency cũng có ranh giới riêng. Researcher có thể đối chiếu bản Studio đã sửa và notes gốc từ cùng run trong gói phát triển tổng hợp. [Ma trận và phép thử](content-handoff/README.md)

**AMC-R67-01 / R67-02 · CLOSED trong phạm vi #68.** Marketing Researcher có thể trình reviewer phân loại một câu hướng dẫn trung lập trong danh mục VI/EN. Hai lời hứa giao nhanh trong ca RFQ đều bị chặn trước khi ký. Khả năng thu thập nghiên cứu, hiệu quả mô hình và thời gian tiết kiệm chưa được đo. [Finding, bằng chứng và giới hạn nghiệp vụ](research-instruction/README.md)

**RS-02 · Research và Strategy.** Runtime hiện hữu ghép dữ kiện và điều kiện đã duyệt, ghim KPI appointment và giới hạn handoff theo người nhận. Replay cho thấy một lời hứa giao nhanh vẫn nằm ở phần định vị của bản Studio ngoại tuyến. Câu hỏi giúp editor chọn giữa hai phương án hiện mới được minh họa bằng fixture kiểm soát; chưa đo cải thiện năng lực model hoặc thời gian biên tập. [Bảng theo brief và giới hạn QA](rs02/README.md)

**Vòng #64 · Research, Strategy và Content.** Người duyệt có thể đối chiếu nguồn, chọn hướng thông điệp và giao đúng loại bản nháp theo placement cho người nhận nội bộ; khi thiếu căn cứ, Studio giữ việc và chỉ rõ ai cần xử lý. Phần mềm kiểm scope, revision và điều kiện phát hành. Việc xác nhận ý nghĩa của quan sát vẫn thuộc người được ủy quyền. [Phạm vi và cách tái hiện](round64/README.md)

**Vòng #63 · Market Research → Strategy → Content.** Trên hai brief tổng hợp, công cụ ngoại tuyến thử truy từ một hướng thông điệp về quan sát, tình huống mua, quyền dùng nguồn và dữ kiện sản phẩm. Người giao brief vẫn phải đề xuất phương án, mã hóa quan sát, rà soát câu chữ và duyệt. Chưa đo công tiết kiệm hoặc kết quả thị trường. [Ca đối chứng](round63/README.md) · [Tiêu chí người nhận](round63/METHODS.md)

**Vòng #62.** Analytics và Sales có phiếu chỉ đọc theo thời điểm ghi nhận. Marketing có thể tra nguồn và lập giả thuyết về MOQ. Năng lực xác nhận qualification bởi Sales, số đơn thực tế và doanh thu thực tế vẫn cần bằng chứng nghiệp vụ. [Ca thử và giới hạn](round62/README.md)

**Vòng #61.** Ma trận chín nhóm nêu đầu ra cần bàn giao, dependency đã có, quyền dữ liệu, khoảng trống, ước lượng công và phép nghiệm thu. Analytics/Sales là ứng viên ưu tiên vì intake hiện đọc được nhưng trạng thái đủ điều kiện theo thời điểm còn cần đối soát. Chưa nâng cấp mức nghiệm thu của role hoặc workflow từ đề xuất này. [Ma trận năng lực và hợp đồng RFQ](round61/MARKETING.md)

**Vòng R59.** Content cần bàn giao ICP, mục đích, rào cản, kênh và dữ kiện để Video dựng được cảnh. Creative và QA cần xác nhận đúng edition và điều kiện sử dụng trước khi nối sandbox intake. Phân cấp bằng chứng và giới hạn cho từng role trong [hồ sơ liên phòng ban](connected-workforce/README.md). Giữ nguyên 37 vai trò.

**Sau #58, trên nhánh WF-08.** Creative lead có thể giao lát cắt Video/Storyboard cho Workforce với một adapter cục bộ tất định. Giới hạn qua thử nghiệm gồm brief tiếng Việt, tư liệu minh họa tổng hợp, giá/điều kiện theo nguồn, QA theo revision. Làm phim từ footage thật, năng lực mô hình suy rộng, nghiệm thu bởi người dựng và thực thi media còn mở. [Hợp đồng, đầu ra trước/sau QA và receipt](workforce-video/README.md)

**Sau review #57.** Hai brief Khe Gọn và Luồng Rõ có đường Studio → QA → landing → tiếp nhận sandbox kiểm lại trên đúng dữ kiện. Bản dựng creative, lời thoại hai hook và phụ đề là đầu ra biên tập bổ sung. Phần đối chiếu nguồn và policy O-09 ở lab, chưa là một worker sản xuất. Năng lực chuyên môn được phân loại theo đầu ra tạo được, ai làm và ai có quyền chấp thuận. Chủ doanh nghiệp chưa chấp nhận đơn vị công việc nào. [Hai gói và nguồn gốc](campaign-production-review/README.md) · [Mapping vai trò](campaign-production-review/SKILLS.md) · [Routing chín nhóm việc](department-study/advisory/TASK-ROUTING.md)

Sau khi merge #56, WF-14 và WF-20 có bằng chứng sandbox về điều kiện hồ sơ và quyền tư vấn, WF-18 có đối soát theo giai đoạn. Handoff khi khách đổi ý, pilot theo vai trò và ba phương pháp làm rõ yêu cầu được kiểm tra trên nhánh tiếp theo. Chỉ nâng mức cho từng workflow khi có đầu ra và quyết định tương ứng của người dùng. [Biên nhận main](department-review/MAIN-56.json) · [Phép thử trên cohort mới và giới hạn](department-review/MARKET-HANDOFF.md)

Phạm vi tham chiếu là [19 năng lực trong Product Mission](../PRODUCT_MISSION.md), [24 workflow của V1](../PRODUCT_SPEC_V1.md) và [bằng chứng kỹ thuật trước vòng này](campaign-engine/CAPABILITIES.md). Mỗi dòng nêu phần công việc và mức cao nhất có bằng chứng cho phần đó. “Đặc tả” nghĩa là có mô tả workflow; phần đầu ra nghiệp vụ bên cạnh còn phải triển khai hoặc kiểm định. “Hợp đồng” là hành vi có cấu trúc dữ liệu hoặc quy tắc thực thi. “Kiểm thử” là có nghiệm thu kỹ thuật cho phạm vi ghi trong dòng. “Đầu ra” là đã tạo tài liệu hoặc tệp thực. “Sandbox” là đã thực hiện một giao dịch có thể truy nguyên trong môi trường tổng hợp.

Nghiệm thu chuyên môn của người hành nghề, quyền thực thi ra nền tảng bên ngoài và mức sẵn sàng thương mại là ba cột trạng thái áp dụng cho **từng dòng**: chưa có quyết định nghiệm thu, chưa được phép, **NO-GO**. Đối với chức năng nội bộ như lưu phiên bản hoặc kiểm tra quyền, thực thi bên ngoài không áp dụng. Kết quả của AIRC-500 có sổ riêng. Đối chiếu bản đã nghiệm thu và từng thay đổi đang review bằng commit, phiên bản và biên nhận.

| Năng lực Mission | Công việc đã có bằng chứng | Mức và phần còn thiếu |
|---|---|---|
| Lãnh đạo Marketing | Director chia việc theo workflow được kích hoạt | Kiểm thử DAG, thiếu quyết định danh mục đa chiến dịch được chủ doanh nghiệp chấp nhận |
| Điều phối chiến dịch | Ghép manifest, phân công, hạn chót, duyệt kế hoạch | Sandbox có queue receipt; còn phải đo chi phí/hạn giao thực |
| Vận hành agency | Cô lập khách, phân quyền, chia sẻ và kho chi phí | Kiểm thử RLS, restore và thu hồi; thiếu đối soát hóa đơn thực |
| Nghiên cứu thị trường | Bản quan sát từ tài liệu công khai có ngày và phạm vi | Đầu ra tham khảo quy trình; thiếu tập đối thủ đã xác minh của doanh nghiệp |
| Nghiên cứu khách hàng/ICP | Ghim người mua, giai đoạn mua, giả thuyết và câu hỏi | Đầu ra theo brief; thiếu phỏng vấn xác minh |
| Chiến lược Marketing | Chọn đối tượng, đề xuất kênh, phép thử và bước tiếp theo | Đầu ra WF-03; thiếu bằng chứng forecast hoặc hiệu quả |
| Quản trị thương hiệu | Ghim guideline, phạm vi, revision và điều cấm | Kiểm thử thay đổi nguồn; thiếu đánh giá giọng thương hiệu |
| Content Marketing | Bộ bài theo nền tảng, web, search, CTA và lịch có chủ sở hữu | Đầu ra theo kế hoạch; chờ biên tập viên chấp nhận |
| Thiết kế và video | Nhánh Creative chạy renderer tổng hợp, master và preview | Đầu ra PNG/WebM trong nhánh sản xuất; cần đối chiếu biên nhận render và quyền trên bản merge |
| Social Media Marketing | Copy LinkedIn/Facebook và duyệt bản kênh | Đầu ra, lệnh sandbox; chưa có receipt đăng thật hoặc quản trị cộng đồng |
| SEO/GEO | Tiêu đề, mô tả, câu hỏi và câu trả lời theo nguồn | Đầu ra; thiếu crawl site, chỉ số tìm kiếm và audit GEO |
| Website, landing và CRO | Trang sandbox từ bản có QA và gửi form RFQ/đặt lịch ở nhánh Landing | Sandbox; còn trải nghiệm người mua thật và thử nghiệm CRO |
| E-commerce Marketing | SKU, đơn vị bán, tax, MOQ và điều kiện | Kiểm thử; thiếu feed sàn, tồn kho, đơn hàng thật |
| Performance Marketing | Nhóm quảng cáo, biến thể, giới hạn định dạng và phân bổ trần | Đầu ra đề xuất; thiếu duyệt chính sách, URL công khai, receipt và đối soát provider |
| Marketing Automation | Lệnh theo nhóm, lịch, dispatcher, lịch sử và retry | Sandbox; thiếu adapter thực và vận hành có SLA |
| CRM, Lead Generation và Lifecycle | RFQ, lịch hẹn, đồng ý liên hệ và chuyển giao | Sandbox; còn tích hợp CRM doanh nghiệp, consent đồng bộ và nurture |
| Marketing Analytics | Đối soát biên nhận, chi phí, xử lý thiếu nguồn | Sandbox; hợp đồng KPI mới phải đối chiếu revision và snapshot của nhánh Q01 |
| Marketing QA | Kiểm fact, câu đã sửa, hash/revision, reviewer và snapshot | Kiểm thử; trường hợp ngôn ngữ mơ hồ và tính thuyết phục cần người có chuyên môn |
| Business Knowledge và Enterprise Memory | Nguồn, revision, manifest và ghi lịch sử bất biến | Kiểm thử; chưa đo tác động của tái sử dụng tri thức |

| Workflow | Mức có bằng chứng và phạm vi | Gate nghiệp vụ tiếp theo |
|---|---|---|
| WF-01 Lead-to-Client | Hợp đồng tiếp nhận lead trong sandbox | Proposal/SOW và chốt hợp đồng |
| WF-02 Brand Onboarding | Kiểm thử hồ sơ, guideline, claim và revocation | Chủ thương hiệu xác nhận bàn giao |
| WF-03 Audit & Research | Đầu ra chiến lược có manifest | Chuyên viên kiểm độ đại diện và độ mới |
| WF-04 Annual/Quarter Strategy | Chiến lược quý có ba mức ngân sách và được người khác duyệt | Chiến lược theo năm, đối chiếu công suất thật |
| WF-05 Product Launch/GTM | So sánh giá và định vị với đối thủ, bảng so sánh đã duyệt cho Sales | Theo dõi sau ra mắt |
| WF-06 Campaign Factory | Sandbox kế hoạch, điều phối, biên nhận và bàn giao | Chi phí và thời gian trên campaign được nhận |
| WF-07 Content Calendar | Đầu ra lịch theo mốc phê duyệt, nhóm và việc | Đối soát các mốc với công suất thật |
| WF-08 Creative & Video | Studio giữ renderer và QA; nhánh sau #58 bổ sung nhiệm vụ storyboard chạy trên worker, đầu ra có timeline, VTT và nguồn. [Phạm vi và bản chạy](workforce-video/README.md) | Công việc tất định cho tiền kỳ nội bộ. Còn thiếu footage thật có quyền và nghiệm thu của người dựng. |
| WF-09 Social Publishing | Đầu ra copy và mô phỏng hành động có receipt | Chờ quyền adapter và remote ID |
| WF-10 Community & Reputation | Phân loại bình luận, nháp trả lời có người duyệt, khiếu nại có người nhận; mới có API | Màn hình làm việc; đọc và đăng bình luận thật |
| WF-11 SEO/GEO | Đầu ra metadata và nội dung search | Crawl có quyền và đo hiệu quả |
| WF-12 Ads Planning/Execution | Đầu ra kế hoạch, phân bổ, lệnh sandbox | QA Media và adapter chi tiêu có quyền |
| WF-13 Landing/CRO | Sandbox landing/form trên nhánh sản xuất | Phê duyệt triển khai, thử nghiệm chuyển đổi thật |
| WF-14 Lifecycle/CRM | Sandbox bàn giao theo consent | Chuỗi chăm sóc, opt-out và deliverability |
| WF-15 PR/Influencer/Events | Brief sự kiện và KOL có khách duyệt quyền, nhận định và lời nói | Liên hệ và ký hợp đồng thật |
| WF-16 Ecommerce/Trade | Hợp đồng sản phẩm/điều kiện theo kênh | Feed, đối soát tồn và merchandising |
| WF-17 Analytics Ingestion | Sandbox receipt có nguồn và cách ly | Ingest provider, dedup và xử lý trễ |
| WF-18 Marketing Reporting | Đầu ra báo cáo từ trạng thái và chi phí đã ghi nhận | Đối soát với chứng từ bên nhận |
| WF-19 Optimization Loop | Sandbox đề xuất từ báo cáo có duyệt | Chứng minh thay đổi đem lại lợi ích |
| WF-20 Lead-to-Sales | Sandbox RFQ/lịch hẹn và phản hồi | Bên Sales đánh giá hồ sơ đủ xử lý |
| WF-21 Client Feedback & Change | Sandbox quyết định khách và snapshot độc lập | Kiểm thay đổi phạm vi hợp đồng/giá |
| WF-22 Incident & Recovery | Kiểm thử rollback, archive, retry và thu hồi | Diễn tập vận hành SLA với người tiếp quản |
| WF-23 Weekly/Monthly Operations | Đầu ra từng campaign và lịch phòng ban | Báo cáo liên kỳ nhiều khách và đối soát billing |
| WF-24 Subscription Lifecycle | Hồ sơ gói, thu, hoàn và đối soát với cổng thanh toán giả định | Cổng thanh toán và tiền thật |

### Tìm lại bằng chứng theo công việc

- Leadership, Agency và Campaign Management (WF-02, 04, 06, 19, 22, 23) đối chiếu mốc giao việc, giới hạn ủy quyền, bản kế hoạch và biên nhận ở [commission](campaign-engine/commission) và [khôi phục journal](sandbox-operations/CUTOVER.md).
- Nghiên cứu, ICP, Strategy, Brand, QA và Knowledge (WF-02, 03, 05, 21) đối chiếu [nghiên cứu công khai](../research/DEPARTMENT-PRODUCTION.md), [hồ sơ lần đầu và tiêu chí](department-study/RESULTS.md) và [ca lỗi theo câu](commercial-meaning/README.md).
- Content, Social, SEO và Performance (WF-07, 09, 11, 12) có [hai bộ nội dung cùng phân bổ](commercial-meaning/outputs) và [giao diện đang chạy](commercial-meaning/screens/channels). Creative, Website và CRO (WF-08, 13) có [tệp thực, quyền, fingerprint và thử form](real-production/QUALIFICATION.md).
- Automation, Service, CRM và Analytics (WF-01, 14, 17, 18, 20) đối chiếu [điều phối bốn nhóm](sandbox-operations/channel-dispatch.json), [bàn giao theo vai trò](campaign-role-desk) và [KPI/holdout](kpi-integrity/RESULTS.md).
- E-commerce (WF-16) chỉ có phần dữ kiện và điều kiện đã ghim. WF-10, 15 và 24 có phép thử trong [bảng 24 workflow](../AMC-WORKFLOW-MATRIX.md). [Bảng gốc 24 workflow](../PRODUCT_SPEC_V1.md)

Người tiếp quản mở [pilot đã đóng gói](department-study/PILOT.md), khóa brief và thứ tự mẫu trước khi gửi đúng ba vai trò. Hai brief tổng hợp dùng chung rubric cho bản thủ công, deterministic và model-assisted. Ghi thời gian làm rõ, sản xuất, sửa, QA, quyết định của Sales, từ chối, chi phí đầy đủ và tham chiếu phiên bản mỗi vai đã chấm. Chưa nhận phiếu người tham gia.
