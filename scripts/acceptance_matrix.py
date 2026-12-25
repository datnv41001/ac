"""AMC · Ma trận nghiệm thu: 49 module của điều lệ × tín hiệu nghiệm thu × phép thử, kèm các nhóm nghiệp vụ (phần F) và danh mục
kiểm hệ thống AI (phần H) của Master Instructions. Hạng mục `AD-10` của sổ điều hành (phiếu ở mục 8).

Công cụ CHỈ ĐỌC, sinh khối có dấu của `docs/AMC-ACCEPTANCE-MATRIX.md`. Chỉ dùng thư viện chuẩn: không mạng, không gọi mô hình,
không import mã phép thử (tệp phép thử chỉ được đọc dưới dạng văn bản). Ba nguồn được đọc tại chỗ, không số dòng cứng:
- `docs/AMC-WORK-BREAKDOWN.md`: bảng «49 module trong charter»; cột cuối là tín hiệu nghiệm thu, giữ nguyên văn;
- `docs/AMC-MASTER-INSTRUCTIONS.md`: phần F (nhóm nghiệp vụ và chỗ của nó trong điều lệ) và câu danh mục kiểm của phần H;
- `tests/`: danh sách tệp thu thập `test_*.py` (mẫu mặc định của pytest) và văn bản của chúng.

Bốn mức của một dòng module. «có»: có phép thử đã đọc đi hết tín hiệu (luồng chính và vế âm nếu tín hiệu có). «một phần»: có phép
thử của module nhưng chưa đi hết tín hiệu. «chưa có»: đã đọc, không phép thử nào chạm vùng của module. «chưa đọc»: chưa lượt nào
đọc. «có» và «một phần» chỉ đứng khi có liên kết «đã đọc» ghi tên hàm phép thử (READ_LINKS dưới đây); mỗi liên kết được kiểm ở
mỗi lần sinh: tệp thuộc danh sách thu thập và hàm có thật trong tệp. Tệp nhắc mã module chỉ là chỗ tìm, không nâng mức.
Mức của một mục kiểm (bảng phần H) đọc theo các vế của mục đó (bảng vế của phiên chính, ghi ở lưu trữ phần B của sổ): «có» khi
mỗi vế có phép thử đã đọc khẳng định hành vi; «một phần» khi có vế có phép thử và vế chưa có; «chưa có» khi không phép thử nào
chạm mục đó. «có» và «một phần» của một mục chỉ đứng khi có liên kết «đã đọc» trong ITEM_LINKS dưới đây, kiểm như liên kết module.

Dùng (từ gốc của repo):
  python scripts/acceptance_matrix.py --check    mã 0 khi khối trong tệp bằng khối mới sinh; không ghi gì
  python scripts/acceptance_matrix.py --write    thay khối đứng giữa hai dấu của `docs/AMC-ACCEPTANCE-MATRIX.md`
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHARTER = "docs/AMC-WORK-BREAKDOWN.md"
INSTRUCTIONS = "docs/AMC-MASTER-INSTRUCTIONS.md"
DOCUMENT = "docs/AMC-ACCEPTANCE-MATRIX.md"
BEGIN = "<!-- BEGIN AMC GENERATED ACCEPTANCE MATRIX -->"
END = "<!-- END AMC GENERATED ACCEPTANCE MATRIX -->"
CHARTER_HEADING = "## 49 module trong charter"
CHARTER_HEAD = "| ID | Module | Workflow tham chiếu | Mốc #48 | Việc nhỏ và tín hiệu nghiệm thu |"
PART_F_HEAD = "| Nhóm nghiệp vụ | Chỗ trong điều lệ |"
CHECKLIST_HEAD = "Danh mục kiểm cho từng invocation và cho hệ thống"
LEVELS = ("có", "một phần", "chưa có", "chưa đọc")  # from the best to the worst
CODE = re.compile(r"\b(?:SAA|AGY|MKT|AIO)-\d\d\b")
COLLECTED = re.compile(r"(^|/)test_[^/]*\.py$")

# ---- READ LINKS BEGIN (written by the loop from the files of its reading agents; never edited by hand)
READ_LINKS = {
    "SAA-01": {
        "level": "có",
        "tests": [
            "tests/test_onboarding.py::test_account_only_and_idempotent_workspace",
            "tests/test_identity_quota.py::test_generic_registration_and_login",
            "tests/test_api.py::test_registration_login_and_tenant_scope",
        ],
        "reason": "Cả luồng đăng ký → xác minh → vào đúng workspace và phép thử đăng ký trùng đều được test collected đi qua và khẳng định bằng mã trạng thái lẫn trạng thái lưu (tenant list, mailbox không nhận thêm mail).",
    },
    "SAA-02": {
        "level": "có",
        "tests": [
            "tests/test_device_sessions.py::test_device_owner_logout_and_legacy_cutover",
            "tests/test_device_sessions.py::test_old_tab_revokes_its_bearer_and_leaves_new_browser_cookie",
            "tests/test_device_sessions.py::test_refresh_response_loss_reuse_and_csrf",
        ],
        "reason": "Tín hiệu «thu hồi phiên đang dùng, lần truy cập sau phải bị chặn» được đi qua trực tiếp: thu hồi qua API session, logout và tái dùng refresh grant đều kết thúc bằng 401 trên truy cập kế tiếp.",
    },
    "SAA-03": {
        "level": "một phần",
        "tests": [
            "tests/test_client_isolation.py::test_pg_registration_and_workspace_choices",
            "tests/test_api.py::test_registration_login_and_tenant_scope",
            "tests/test_client_isolation.py::test_client_reads_are_exact_and_symmetric",
        ],
        "reason": "Nguồn và brand đổi đúng chủ được khẳng định (404 chéo tenant trên brand, campaign và tri thức). Đọc lại ở lượt 136: phép thử về một người thuộc hai workspace chỉ đối chiếu danh sách thành viên lúc đăng nhập và phạm vi của token (phép thử chạy trên PostgreSQL), không phép thử nào thực hiện việc chuyển workspace trong phiên, nên mức hạ còn «một phần».",
    },
    "SAA-04": {
        "level": "có",
        "tests": [
            "tests/test_registry.py::test_activation_scope_disable_revoke_and_legacy_trace",
            "tests/test_registry.py::test_registry_compiler_pins_identity_and_limits_skills",
            "tests/test_registry.py::test_node_budget_receipt_refund_and_trace",
        ],
        "reason": "Luồng «giao mục tiêu cho đội có skill phù hợp» được đi qua qua registry (brief → activate theo skill → run theo node skill), và phép thử «vai trò thiếu grant» có mặt ở cả lớp API (403/404) lẫn lớp compile (InvalidPlan).",
    },
    "SAA-05": {
        "level": "có",
        "tests": [
            "tests/test_billing.py::test_a_plan_change_and_a_cancellation_reconcile_the_entitlement_before_work_is_granted",
            "tests/test_billing.py::test_only_staff_of_this_tenant_read_change_cancel_or_grant_work",
            "tests/test_billing_balance.py::test_the_preview_of_a_plan_change_calculates_and_writes_nothing",
        ],
        "reason": "Đổi gói, hủy và đối chiếu entitlement theo kỳ trước khi cấp việc được một test đi trọn vẹn từ đầu đến cuối (kỳ đóng/mở, hạn mức, trạng thái ended) kèm test phủ định về quyền.",
    },
    "SAA-06": {
        "level": "có",
        "tests": [
            "tests/test_pool_dispatch.py::test_concurrent_receipts_and_dispatch_share_one_balance",
            "tests/test_pool_dispatch.py::test_unsent_rejects_receipts_without_financial_effect",
            "tests/test_pool_dispatch.py::test_overage_duplicate_and_refund_keep_run_retryable",
            "tests/test_dynamic_execution.py::test_invalid_planner_is_metered_without_specialist_work",
        ],
        "reason": "Giữ chỗ (hold) và settle usage đúng một lần được khẳng định ở mức ledger (đúng một receipt/usage event, replay và nhận bản ghi đồng thời không nhân đôi); phần timeout được chính tín hiệu ghi nhận là chưa kiểm chứng nên không đòi hỏi thêm.",
    },
    "SAA-07": {
        "level": "một phần",
        "tests": [
            "tests/test_c3_skill_library.py::test_reproducible_release_and_method_pins",
            "tests/test_adapter_rollout.py::test_bad_release_is_atomic_before_activation",
            "tests/test_adapter_rollout.py::test_mid_run_adapter_rollout",
        ],
        "reason": "Ghim skill và duyệt nâng revision (publish/activate, chối release xấu) được test collected đi qua; nhưng không có test collected nào đi luồng rollback một gói marketplace bởi workspace (docs/IMPLEMENTATION_STATUS.md cũng ghi phần này còn mở), và fixture cũ chỉ được đối chiếu tái tạo chứ chưa phát lại end-to-end qua API rollback.",
    },
    "SAA-08": {
        "level": "có",
        "tests": [
            "tests/test_business_workspace.py::test_staff_roles_tenant_client_and_private_draft",
            "tests/test_body_identifier_grants.py::test_invitation_cannot_name_another_tenants_client_brand_or_campaign",
            "tests/test_body_identifier_grants.py::test_review_rights_cannot_point_at_another_tenants_brand_or_campaign",
            "tests/test_client_isolation.py::test_scope_changes_and_revocation_apply_to_existing_session",
        ],
        "reason": "Mời member theo phạm vi một brand/client và phép thử mở bản nháp thuộc brand khác đều được test collected khẳng định bằng 404 ở cả lớp API lẫn định danh trong body.",
    },
    "SAA-09": {
        "level": "có",
        "tests": [
            "tests/test_support_desk.py::test_an_incident_gets_an_owner_sla_and_confirmed_recovery_before_it_is_resolved",
            "tests/test_support_desk.py::test_the_sla_state_follows_the_clock_and_the_severity",
            "tests/test_support_desk.py::test_only_this_tenant_and_this_client_see_or_change_an_incident",
        ],
        "reason": "Cả chuỗi báo sự cố → owner → SLA → xác nhận điều kiện khôi phục được một test đi trọn với mọi phép thử phủ định giữa các bước, cộng thêm test thuần cho SLA và test phạm vi đọc/sửa theo client và tenant.",
    },
    "AGY-01": {
        "level": "có",
        "tests": [
            "tests/test_campaign_operations.py::test_scoped_rfq_pipeline_idempotency_and_commission_identity",
            "tests/test_business_intake.py::test_consultation_referral_requires_buyer_permission_and_campaign_grant",
            "tests/test_business_intake.py::test_sales_followup_rechecks_moq_before_transition",
        ],
        "reason": "Vế trùng lặp được đi qua với mã trạng thái và dữ liệu lưu (cùng một lead gửi hai lần chỉ ra một bản ghi, khác khóa thì 409); vế consent được đi qua bằng phép thử từ chối lời giới thiệu; khử trùng tính theo mã lead, không có thực thể contact riêng.",
    },
    "AGY-02": {
        "level": "một phần",
        "tests": [
            "tests/test_brief_knowledge.py::test_internal_brief_pins_selected_revisions_without_importing_source_data",
            "tests/test_business_intake.py::test_optional_fields_change_the_plan_contract_without_weakening_the_approved_brief",
            "tests/test_storyboard_brief.py::test_same_rfq_different_brief_and_tampered_predecessor",
        ],
        "reason": "Có phép thử về lập brief và từ chối đầu vào không dùng được (của người khác, đã rút, không được hỗ trợ, không rõ), nhưng không phép thử nào đi luồng xác nhận vấn đề, người dùng và hạn sử dụng, cũng không trả brief thiếu dữ kiện P1 theo nghĩa đó.",
    },
    "AGY-03": {
        "level": "có",
        "tests": [
            "tests/test_commercial.py::test_a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision",
            "tests/test_commercial.py::test_only_this_tenant_and_this_client_see_change_or_sign_a_statement_of_work",
            "tests/test_contracts.py::test_acceptance_chain_contract_from_signed_sow_annexes_printable_and_termination",
        ],
        "reason": "Đúng tín hiệu (đổi giá hoặc phạm vi, signoff phải nêu revision hiện hành, signoff cũ bị từ chối) được khẳng định bằng mã trạng thái và trạng thái revision lưu; docstring của phép thử tự nêu AGY-03.",
    },
    "AGY-04": {
        "level": "có",
        "tests": [
            "tests/test_review_lifecycle.py::test_exact_version_and_independent_rights",
            "tests/test_review_lifecycle.py::test_rescope_cancel_and_supersede",
            "tests/test_review_lifecycle.py::test_expiry_and_reject_forged_scope",
            "tests/test_recipients.py::test_recipient_invitations_and_revocation",
        ],
        "reason": "Cả hai vế được đi qua: bàn giao snapshot ghim đúng digest cho đúng client, và mở lại sau thu hồi, đổi phạm vi hoặc hết hạn bị từ chối với mã trạng thái được khẳng định.",
    },
    "AGY-05": {
        "level": "có",
        "tests": [
            "tests/test_work_order_context.py::test_every_workflow_can_prepare_a_draft",
            "tests/test_dynamic_execution.py::test_freeze_crash_replay_and_distinct_copy_tasks",
            "tests/test_wait_diagnostics.py::test_waits_are_scoped_read_only_and_coverage_is_explicit",
            "tests/test_node_leases.py::test_join_failure_rolls_back_only_last_checkpoint",
            "tests/test_work_order_delay.py::test_a_late_input_moves_the_work_that_depends_on_it_in_a_plan_scheduled_from_its_time_of_use",
            "tests/test_work_order_delay.py::test_a_forward_plan_moves_too_and_a_new_approved_revision_starts_from_the_planned_days",
            "tests/test_work_order_delay.py::test_the_dependency_map_is_acyclic_and_ends_at_the_calendar",
        ],
        "reason": "Đọc lại ở lượt 141: chia việc theo dependency được đi qua ở đồ thị chờ của kế hoạch động (nháp work order) và ở bản đồ phụ thuộc giữa các gói việc của một kế hoạch đã duyệt (app/work_order_delay.py; bản đồ tĩnh đọc từ tiêu chí của các gói, không ghi vào kế hoạch nên digest của kế hoạch không đổi). Một đầu vào trễ được ghi bằng lệnh sandbox delay_work_order trên kế hoạch đang hiệu lực kèm số ngày và lý do; việc phụ thuộc đọc lại với hạn mới ở work_schedule của sandbox: trang landing trễ thì gói SEO và lịch dời theo, các tài sản khác giữ hạn; kế hoạch lập ngược từ thời điểm dùng báo không còn kịp; bản duyệt mới của cùng phạm vi quay về hạn kế hoạch. Tenant khác và người đọc của khách nhận 404; cùng khóa yêu cầu trả về cùng biên nhận; arm PostgreSQL chạy xanh trên lab ở lượt này (các phép thử nhắm tới đạt trên nhánh đó); mức «có».",
    },
    "AGY-06": {
        "level": "có",
        "tests": [
            "tests/test_campaign_role_desk.py::test_scoped_role_cannot_read_another_customers_business_case",
            "tests/test_rfq_desk_authority.py::test_new_synthetic_rfq_lineage_and_current_desk_authority",
            "tests/test_account_owner.py::test_the_new_account_owner_reads_the_latest_appointment_and_the_open_work",
            "tests/test_account_owner.py::test_an_open_lead_reaches_the_owner_and_a_closed_one_leaves_the_open_work",
            "tests/test_account_owner.py::test_only_an_approver_changes_the_owner_and_an_ownership_ends_with_the_membership",
            "tests/test_account_owner.py::test_the_history_of_owners_is_append_only_and_the_database_repeats_the_rules",
        ],
        "reason": "Đọc lại ở lượt 142: chủ tài khoản khách là một bảng lịch sử chỉ ghi thêm (client_account_owners), chỉ người duyệt của tenant đổi chủ, kèm lý do. Chủ mới đọc trong một bảng nhìn (GET …/clients/{client_id}/account) lần hẹn có sự kiện mới nhất cùng các lần hẹn và yêu cầu báo giá còn mở của mọi campaign của khách; chủ cũ nhận 404 ngay sau khi đổi, và quyền đọc dừng khi tư cách thành viên của chủ đổi. Người đọc của khách, nhân viên không phải chủ, tenant khác và khách khác nhận 404; trên PostgreSQL cơ sở dữ liệu lặp lại các luật đó với người ghi SQL thô. Bảng nhìn chưa gồm các gói sản xuất nội dung và chưa có giao diện.",
    },
    "AGY-07": {
        "level": "có",
        "tests": [
            "tests/test_campaign_appointments.py::test_service_results_do_not_count_as_quotes_or_revenue",
            "tests/test_campaign_operations.py::test_scoped_rfq_pipeline_idempotency_and_commission_identity",
            "tests/test_measurement_integrity.py::test_secondary_quotes_count_only_the_explicit_plan_and_settlements",
            "tests/test_service_finance.py::test_service_cost_rework_and_the_unmeasured_amount_are_reconciled_per_customer",
        ],
        "reason": "Đọc lại ở lượt 141: đối soát theo khách qua một route của khách (GET …/clients/{client_id}/service-finance, chỉ người duyệt của tenant đọc): chi lao động đã định giá tách thành sản xuất và rework (pha rework của lệnh labor), số đã xác minh bằng đồng hồ chi phí có chữ ký và phần chưa đo (unit còn thiếu đọc, số lần thử token chưa đo), theo từng campaign của khách và tổng; một lần ghi lao động làm unit mất bảng chi đã đóng và mất số đã xác minh, nên rework đưa unit về phần chưa đo đến khi đóng và xác minh lại; không tính doanh số. Người đọc của khách, nhân viên không duyệt, tenant khác và client lạ nhận 404; arm PostgreSQL chạy xanh trên lab ở lượt này (các phép thử nhắm tới đạt trên nhánh đó); mức «có».",
    },
    "AGY-08": {
        "level": "có",
        "tests": [
            "tests/test_c3_clarification.py::test_guided_unit_recovery",
            "tests/test_revision_evidence.py::test_title_only_revision_rejects_old_approval_and_rejection",
            "tests/test_claim_desk.py::test_exact_source_draft_retry_comparison_transition_and_impact",
        ],
        "reason": "Sửa claim thương mại tạo revision và đòi duyệt lại bởi người có năng lực hoặc quyền đúng; lần thử cũ, không đủ năng lực và của người ngoài bị từ chối và được khẳng định.",
    },
    "MKT-01": {
        "level": "một phần",
        "tests": [
            "tests/test_research_strategy.py::test_research_scope_provenance_and_strategy_snapshot",
            "tests/test_research_strategy.py::test_revocation_between_research_and_strategy",
            "tests/test_registry.py::test_specialist_policy_and_closed_outputs",
            "tests/test_wf03_decision_candidate.py::test_real_scoped_manifest_and_withdrawn_source",
        ],
        "reason": "Quan sát được ghim với trích đoạn của nguồn (phải trích nguyên văn, có hash provenance) và kết luận bị từ chối khi rút nguồn. Đọc lại ở lượt 136: hợp đồng đầu ra của research không có trường ngày quan sát và không phép thử nào đi vế «ngày» của tín hiệu, nên mức hạ còn «một phần».",
    },
    "MKT-02": {
        "level": "có",
        "tests": [
            "tests/test_strategy_handoff_contract.py::test_new_observation_and_explicit_editorial_selection_preserve_original_product_declaration",
            "tests/test_strategy_handoff_contract.py::test_unanswered_authority_and_evidence_conditions_are_actionable_holds",
            "tests/test_wf03_shadow.py::test_known_regression",
            "tests/test_wf03_shadow.py::test_counter_fails_closed",
        ],
        "reason": "Phân khúc theo tình huống mua, ghi thiên lệch (sample_limit) và câu hỏi phân biệt cùng nhánh switch đều được đi qua, kèm phép thử âm về lệch phạm vi và chặn an toàn.",
    },
    "MKT-03": {
        "level": "có",
        "tests": [
            "tests/test_knowledge_commercial.py::test_prices_quantity_conditions_and_multiple_skus",
            "tests/test_knowledge_identifier_scope.py::test_claim_draft_cannot_bind_a_source_of_another_scope",
            "tests/test_knowledge_identifier_scope.py::test_preview_cannot_use_claims_or_a_target_of_another_scope",
            "tests/test_claim_desk.py::test_signed_pg_display_cannot_cross_scope_or_run_as_worker",
        ],
        "reason": "Duyệt claim theo vị trí đặt của brand và locale, và các phép thử tái dùng claim của phạm vi khác (nháp, xem trước, hiển thị) đều được khẳng định bằng mã trạng thái và dữ liệu lưu.",
    },
    "MKT-04": {
        "level": "có",
        "tests": [
            "tests/test_gtm_battlecard.py::test_two_approved_positionings_are_compared_by_need_and_the_battlecard_quotes_approved_sentences",
            "tests/test_gtm_battlecard.py::test_the_comparison_reads_whole_terms_of_the_approved_brief_and_never_fills_an_open_need",
            "tests/test_gtm_battlecard.py::test_only_another_approver_approves_and_a_draft_of_another_or_withdrawn_source_cannot_be_paired",
        ],
        "reason": "Đọc ở lượt 140: hai bản nháp định vị của cùng một manifest đã duyệt được so theo năm nhu cầu brief nêu (đối tượng, sản phẩm, mục tiêu, bước người mua làm, điều kiện áp dụng); mỗi nhận xét trích nguyên văn câu của bản đã duyệt kèm qualifier của fact nó nhắc lại; battlecard ghi người nhận là Sales, câu đã duyệt, điều kiện và nhu cầu còn bỏ ngỏ; người viết không tự duyệt được, tenant khác và khách được 404. Giới hạn: battlecard mới ở API (chưa có giao diện trong phần một); «Sales» là nhân viên của tenant vì điều lệ 37 vai không có vai Sales; bản nháp chỉ do người duyệt viết vì manifest ở phạm vi admin.",
    },
    "MKT-05": {
        "level": "có",
        "tests": [
            "tests/test_strategy_study.py::test_same_task_two_arms",
            "tests/test_strategy_study.py::test_positive_source_control_and_counterevidence",
            "tests/test_strategy_study.py::test_corrected_record_and_buyer_change_the_strategy_without_changing_decoder",
            "tests/test_wf03_shadow.py::test_counter_fails_closed",
        ],
        "reason": "Chọn một phương án kèm phản chứng và điều kiện đảo quyết định được đi trọn, gồm cả nhánh không chọn khi bằng chứng mâu thuẫn.",
    },
    "MKT-06": {
        "level": "có",
        "tests": [
            "tests/test_campaign_backward_schedule.py::test_a_plan_is_scheduled_backward_from_its_time_of_use_and_stops_when_time_is_short",
            "tests/test_campaign_backward_schedule.py::test_a_package_without_an_owner_or_a_withdrawn_source_stops_the_plan",
            "tests/test_campaign_backward_schedule.py::test_the_backward_schedule_is_checked_again_at_approval",
            "tests/test_campaign_planner.py::test_plan_is_revision_scoped_and_commissions_only_current_approved_inputs",
        ],
        "reason": "Đọc lại ở lượt 140: đề xuất có ngày dùng thì lịch tính ngược từ ngày đó (gói cuối rơi vào hôm trước, gói khác giữ khoảng dẫn), thiếu thời gian thì dừng trước khi lưu; thiếu người phụ trách (tên để trắng) hoặc nguồn đã thu hồi thì dừng; duyệt sau ngày kịp cũng dừng. Thời điểm dùng là đầu vào tùy chọn: kế hoạch không nêu ngày vẫn tính lịch xuôi (giả định ghi ở phiếu `AD-11`, chủ dự án có thể bác).",
    },
    "MKT-07": {
        "level": "một phần",
        "tests": [
            "tests/test_c3_content_gate.py::test_content_contradictions_through_api",
            "tests/test_c3_content_gate.py::test_qualified_resolution_is_scoped_to_a_save_and_rechecked_at_share",
            "tests/test_c3_editorial.py::test_quotation_keeps_interval_tax_currency_and_minor_units",
            "tests/test_revision_evidence.py::test_title_only_revision_rejects_old_approval_and_rejection",
        ],
        "reason": "Editor sửa lời và QA lần từng claim về revision và digest được đi qua (kèm lịch sử), nhưng không phép thử thu thập nào cho vai Sales lần claim về revision.",
    },
    "MKT-08": {
        "level": "có",
        "tests": [
            "tests/test_video_storyboard.py::test_queued_storyboard_and_revised_qa",
            "tests/test_storyboard_editions.py::test_offline_hook_experiment_and_editor_handoff",
            "tests/test_storyboard_editions.py::test_equivalence_checks_cover_additional_fields_and_split_declaration_order",
            "tests/test_video_storyboard.py::test_conflicting_brand_policy_fails_with_receipt",
        ],
        "reason": "So brief với storyboard, gồm hình (visual của từng shot), lời thoại, phụ đề vtt, quyền và kích thước bố cục hiển thị, được đi qua với editor, biên lai QA và phép thử âm chặn an toàn.",
    },
    "MKT-09": {
        "level": "một phần",
        "tests": [
            "tests/test_campaign_lab.py::test_full_rfq_journey",
            "tests/test_content_pack_outputs.py::test_department_pack_for_approved_study_case",
        ],
        "reason": "Chỉ có nháp bài mạng xã hội và một slot mạng xã hội tổng hợp bị hủy; không phép thử thu thập nào phân loại bình luận được phép đọc hoặc gán owner cho khiếu nại.",
    },
    "MKT-10": {
        "level": "một phần",
        "tests": [
            "tests/test_campaign_operations.py::test_paid_reservation_stale_approval_and_retry_limits",
            "tests/test_campaign_lab.py::test_cancelled_retry_exhausted_and_budget_never_execute",
            "tests/test_campaign_lab.py::test_slot_requires_qa_scoped_approval_schedule_and_is_idempotent",
            "tests/test_campaign_planner.py::test_plan_is_revision_scoped_and_commissions_only_current_approved_inputs",
        ],
        "reason": "Cap và approver được khóa trước khi chi: chi ước tính vượt trần thì không authorize được, approver bị rút thì không execute, chi đúng trần hoặc đã hủy không bao giờ chạy. Đọc lại ở lượt 136: mã không có đối tượng nào mang tên «forecast» và không phép thử nào đi vế đó của tín hiệu, nên mức hạ còn «một phần».",
    },
    "MKT-11": {
        "level": "một phần",
        "tests": [
            "tests/test_role_qa.py::test_labelled_role_findings",
            "tests/test_role_qa.py::test_seo_length_is_pinned_configuration",
            "tests/test_landing_render_output.py::test_isolated_english_page_escapes_editorial_markup",
            "tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract",
        ],
        "reason": "Vùng SEO metadata qua WF-13/landing-seo có phép thử (QA role, schema, render trang), nhưng không phép thử thu thập nào đối chiếu trang với structured data theo SKU hay tách biến thể với thành phần.",
    },
    "MKT-12": {
        "level": "một phần",
        "tests": [
            "tests/test_production_studios.py::test_scoped_production",
            "tests/test_moc_rfq_layouts.py::test_synthetic_submit_to_sales_mapping_and_stop",
            "tests/test_business_intake.py::test_optional_fields_change_the_plan_contract_without_weakening_the_approved_brief",
            "tests/test_landing_render_output.py::test_isolated_english_page_escapes_editorial_markup",
        ],
        "reason": "Lỗi form, consent và event sau submit được đi đầy đủ kèm probe âm; phần 'Kiểm CTA trên mobile' chỉ nằm trong phép thử browser (không thu thập), không có phép thử pytest nào kiểm CTA trên mobile.",
    },
    "MKT-13": {
        "level": "có",
        "tests": [
            "tests/test_sales_journey_reliability.py::test_scoped_rfq_from_marketing_to_sales_acceptance",
            "tests/test_campaign_appointments.py::test_service_results_do_not_count_as_quotes_or_revenue",
            "tests/test_rfq_desk_authority.py::test_new_synthetic_rfq_lineage_and_current_desk_authority",
        ],
        "reason": "Chuyển RFQ đúng người được đi qua refer/reassign với probe âm (404 sai người, 404 người cũ), và người đã rút consent bị chặn trước mọi bước gửi/tiếp theo (409) trong cùng phép thử.",
    },
    "MKT-14": {
        "level": "có",
        "tests": [
            "tests/test_influence.py::test_the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over",
            "tests/test_influence.py::test_the_item_pointer_moves_only_to_the_next_revision_the_actor_wrote",
            "tests/test_influence.py::test_only_staff_write_and_only_the_contact_of_this_client_reads_and_approves",
            "tests/test_stage3_text_is_data.py::test_instruction_like_text_and_html_tags_through_a_write_route_of_each_module_stay_text_and_grant_nothing",
        ],
        "reason": "Phép thử đầu tiên tự khai đúng tín hiệu nghiệm thu MKT-14 và đi cả luồng chính (ba loại item được duyệt rồi mới handover) lẫn probe âm (handover 409, duyệt sai revision/digest, tách quyền).",
    },
    "MKT-15": {
        "level": "một phần",
        "tests": [
            "tests/test_knowledge_commerce_conditions.py::test_conditions_public_scope_and_audited_source_preference",
            "tests/test_rfq_material_units.py::test_approved_materials_rfq_creation_and_completion",
            "tests/test_campaign_operations.py::test_scoped_rfq_pipeline_idempotency_and_commission_identity",
        ],
        "reason": "Vùng tri thức thương mại theo SKU/đơn vị/số lượng có phép thử, nhưng không phép thử nào tách tổng món/thùng thành số từng SKU hay chuyển sang Catalog khi thiếu định lượng.",
    },
    "MKT-16": {
        "level": "có",
        "tests": [
            "tests/test_measurement_integrity.py::test_frozen_holdout_rejects_denominator_window_attribution_and_duplicates",
            "tests/test_measurement_integrity.py::test_optimization_source_revisions_matter_even_with_identical_totals",
            "tests/test_sales_journey_reliability.py::test_scoped_rfq_from_marketing_to_sales_acceptance",
            "tests/test_rfq_evidence.py::test_attribution_requires_matching_digest_plan_scope_session_and_time",
        ],
        "reason": "Đối chiếu snapshot với event theo ID (session/plan/appointment), mốc thời gian UTC (cửa sổ rolling, occurred_at 409 khi lệch) và revision (digest đầu vào) đều được đi kèm probe âm.",
    },
    "MKT-17": {
        "level": "có",
        "tests": [
            "tests/test_measurement_integrity.py::test_frozen_holdout_rejects_denominator_window_attribution_and_duplicates",
            "tests/test_measurement_integrity.py::test_rescheduling_cannot_reenter_a_prior_confirmation_cohort",
            "tests/test_campaign_lab.py::test_full_rfq_journey",
            "tests/test_measurement_integrity.py::test_approved_definition_cannot_disagree_with_free_text",
        ],
        "reason": "Tính lại numerator/denominator, dedup trên đúng cohort và cửa sổ đều được đi bằng phép thử đóng băng với probe âm (trùng, cohort đóng, định nghĩa trái duyệt).",
    },
    "MKT-18": {
        "level": "một phần",
        "tests": [
            "tests/test_measurement_integrity.py::test_archived_approved_source_and_signed_edition_disagree_before_fix",
            "tests/test_campaign_operations.py::test_scoped_rfq_pipeline_idempotency_and_commission_identity",
            "tests/test_measurement_integrity.py::test_approved_definition_cannot_disagree_with_free_text",
        ],
        "reason": "Phần 'mỗi nhận định có số liệu và giới hạn' được đi đầy đủ; hoàn tiền được ghi và trừ vào báo cáo nhưng không phép thử nào đặt hoàn tiền vào đúng kỳ báo cáo theo thời gian (đa kỳ).",
    },
    "MKT-19": {
        "level": "có",
        "tests": [
            "tests/test_budget_burn.py::test_burn_and_the_unmeasured_share_are_reported_for_the_approved_plan",
            "tests/test_budget_burn.py::test_burn_counts_the_executed_spend_of_its_own_plan_and_never_divides_by_zero",
            "tests/test_budget_burn.py::test_a_run_with_another_ai_cap_needs_a_new_approved_plan",
            "tests/test_campaign_commission.py::test_conflicting_commissions_require_new_approved_inputs",
        ],
        "reason": "Đọc lại ở lượt 140: burn của kế hoạch đã duyệt được đo và đọc ở sandbox (trần, đã chi, đã cam kết, còn lại, tỉ lệ, số unit chưa đo; chi phí sản xuất về None khi còn unit chưa đo). Vế «yêu cầu duyệt lại khi đổi cap» có phép thử, nhưng câu của luật cap chỉ được khẳng định trên arm PostgreSQL (trên SQLite lượt chạy dừng sớm hơn ở luật worker pool) và arm đó chạy xanh trên lab ở lượt này (các phép thử nhắm tới đạt trên nhánh PostgreSQL); mức «có».",
    },
    "MKT-20": {
        "level": "một phần",
        "tests": [
            "tests/test_semantic_commercial.py::test_edited_asset_meaning",
            "tests/test_landing_render_output.py::test_isolated_english_page_escapes_editorial_markup",
            "tests/test_knowledge_scope_aliases.py::test_territory_aliases_conflict_and_audited_preference_preserves_original",
        ],
        "reason": "Không phép thử thu thập nào đổi locale kèm đơn vị và kiểm bản dịch giữ giá/đối tượng/qualifier như một luồng; chỉ có kiểm nghĩa song ngữ, render theo locale và alias vùng miền.",
    },
    "AIO-01": {
        "level": "một phần",
        "tests": [
            "tests/test_dynamic_plan.py::test_canonical_identity_and_repeat_skill",
            "tests/test_dynamic_plan.py::test_reject_invalid",
            "tests/test_c3_clarification.py::test_v2_director_assignments_compile_for_each_approved_role",
            "tests/test_company_operations.py::test_director_repairs_are_error_specific",
        ],
        "reason": "Chia mục tiêu thành việc có phân công (owner), đầu vào từ cha và đầu ra bắt buộc được đi qua cùng các phép từ chối, nhưng không phép thử nào khẳng định trường điều kiện dừng của từng việc; gần nhất là phong bì đóng, ngân sách và hạn thử lại.",
    },
    "AIO-02": {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure",
            "tests/test_guide_dispatcher_restart.py::test_revoked_report_survives_interrupted_consume",
            "tests/test_dynamic_execution.py::test_freeze_crash_replay_and_distinct_copy_tasks",
            "tests/test_node_leases.py::test_join_failure_rolls_back_only_last_checkpoint",
        ],
        "reason": "Nhận lại việc sau khi mất lease hoặc dispatcher sập, và phát lại chỉ ra đúng một checkpoint hoặc một kế hoạch, được khẳng định trên dữ liệu lưu và nhật ký.",
    },
    "AIO-03": {
        "level": "có",
        "tests": [
            "tests/test_adapter_fingerprint.py::test_fingerprint_is_approved_per_adapter",
            "tests/test_adapter_fingerprint.py::test_missing_runtime_approval_stops_worker_before_readiness",
            "tests/test_registry.py::test_activation_scope_disable_revoke_and_legacy_trace",
            "tests/test_registry.py::test_revoke_checkpoint_commit_order",
        ],
        "reason": "Sai fingerprint và skill bị rút hoặc bị tắt đều bị từ chối, có ghi lý do (stderr của worker, trạng thái run thất bại, bất biến thứ tự commit).",
    },
    "AIO-04": {
        "level": "có",
        "tests": [
            "tests/test_pool_dispatch.py::test_unsent_rejects_receipts_without_financial_effect",
            "tests/test_pool_dispatch.py::test_concurrent_receipts_and_dispatch_share_one_balance",
            "tests/test_dynamic_execution.py::test_invalid_planner_is_metered_without_specialist_work",
            "tests/test_company_operations.py::test_truncated_content_repair_changes_grammar_and_reserves_output_room",
        ],
        "reason": "Response không hoàn chỉnh bị từ chối nhưng vẫn được đo từ số token usage đã xác minh; settle đúng một lần theo biên nhận đã xác minh, với giữ chỗ, hoàn tiền và vượt hạn được đối soát trong sổ cái.",
    },
    "AIO-05": {
        "level": "một phần",
        "tests": [
            "tests/test_webhooks.py::test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing",
            "tests/test_webhooks.py::test_only_the_owner_of_the_tenant_manages_endpoints_and_only_staff_read_them",
            "tests/test_webhooks.py::test_raw_sql_records_an_event_only_as_the_signed_receiver_and_one_effect_per_event",
        ],
        "reason": "Thu hồi quyền và dừng trước tác động ngoài (một hiệu ứng cho mỗi sự kiện, không ghi gì sau thu hồi) được đi qua, nhưng không phép thử nào đổi đích connector sau preview; luồng preview đầu ra không tồn tại.",
    },
    "AIO-06": {
        "level": "có",
        "tests": [
            "tests/test_strategy_runtime_handoff.py::test_signed_holds_and_withdrawn_source",
            "tests/test_mi03_manifest_access.py::test_editor_comparison_rechecks_access_before_reading_annotations",
            "tests/test_wf03_decision_candidate.py::test_real_scoped_manifest_and_withdrawn_source",
            "tests/test_knowledge_validity.py::test_expiry_during_preview_uses_current_db_clock_and_preserves_bytes",
        ],
        "reason": "Rút nguồn sau khi mint manifest và kiểm lại quyền lúc giao kết quả đều được khẳng định bằng mã trạng thái trên đường API và cơ sở dữ liệu thật.",
    },
    "AIO-07": {
        "level": "một phần",
        "tests": [
            "tests/test_client_reviewer_other_approvals.py::test_client_reviewer_cannot_decide_on_the_other_approval_paths",
            "tests/test_revision_evidence.py::test_title_only_revision_rejects_old_approval_and_rejection",
            "tests/test_review_lifecycle.py::test_exact_version_and_independent_rights",
            "tests/test_review_lifecycle.py::test_edit_requires_new_independent_qa_and_rejection_is_final",
        ],
        "reason": "Sửa điều khoản làm chữ duyệt cũ hết hiệu lực được đi qua (digest đổi thì chữ duyệt và chữ từ chối cũ bị từ chối 412, đòi quyết định QA độc lập mới; reviewer của client khác bị 404). Đọc lại ở lượt 136: reviewer thấy đúng phiên bản và digest đã ghim nhưng không phép thử nào hiển thị diff và mã không có chức năng diff, nên mức hạ còn «một phần».",
    },
    "AIO-08": {
        "level": "có",
        "tests": [
            "tests/test_provenance_chain.py::test_consistent_chain_verifies_every_link_and_names_the_known_gaps",
            "tests/test_provenance_chain.py::test_changed_digest_fails_every_link_that_carries_it",
            "tests/test_c3_authority.py::test_scope_and_historical_manifests",
            "tests/test_production_evidence_bundle.py::test_committed_production_bundle",
        ],
        "reason": "Truy revision và digest từ nguồn qua manifest, kế hoạch, run, quyết định QA, bản chia sẻ và gói export đã commit được đi qua, kèm phép thử can thiệp dữ liệu.",
    },
    "AIO-09": {
        "level": "một phần",
        "tests": [
            "tests/test_department_official_pilot.py::test_official_denominator_keeps_failure_rejection_missing_cost_and_exposure",
            "tests/test_department_official_pilot.py::test_original_bytes_first_grade_and_separate_revision",
            "tests/test_department_handoff_benchmark.py::test_sealed_control_and_matched_design",
            "tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract",
        ],
        "reason": "Khóa rubric (ghim theo phiên bản skill), giữ mẫu số (kể cả hụt, bị loại, thiếu chi phí), first return (lần chấm đầu chốt một lần trên đúng byte đã lưu) và quyết định chấm (bộ chấm niêm phong) có phép thử, chỉ chạy trên PostgreSQL. Đọc lại ở lượt 136: ba tệp được liên kết không có phép thử nào về ca đỏ, nên mức hạ còn «một phần».",
    },
    "AIO-10": {
        "level": "có",
        "tests": [
            "tests/test_error_response_hygiene.py::test_audit_listing_holds_no_event_or_secret_of_another_tenant",
            "tests/test_cross_tenant_resource_sweep.py::test_user_of_another_tenant_cannot_read_write_or_approve_this_tenants_resources",
            "tests/test_error_response_hygiene.py::test_failed_request_returns_one_generic_body_and_leaves_no_row",
            "tests/test_commercial.py::test_every_staff_write_leaves_one_audit_event_and_a_client_signoff_leaves_none",
        ],
        "reason": "Tách scope ở dữ liệu (matrix row 1-3) và ở nhật ký (audit listing đúng tenant, audit event một-cho-một theo staff) được đi đầy đủ; nhật ký chỉ chứa thông tin được phép (row 8) có phép thử riêng.",
    },
    "AIO-11": {
        "level": "có",
        "tests": [
            "tests/test_node_leases.py::test_expired_worker_and_unsent_sibling",
            "tests/test_node_leases.py::test_join_failure_rolls_back_only_last_checkpoint",
            "tests/test_guide_dispatcher_restart.py::test_revoked_report_survives_interrupted_consume",
            "tests/test_webhooks.py::test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing",
        ],
        "reason": "Lease (hết hạn và cấp lại), deadline (attempt deadline quá hạn bị từ chối) và phục hồi khi việc tổng hợp dừng giữa chừng (rollback checkpoint cuối, dispatcher mới consuming được báo cáo) đều có phép thử với probe âm.",
    },
    "AIO-12": {
        "level": "có",
        "tests": [
            "tests/test_wf03_budget.py::test_wf03_director_budget_boundary_matches_ledger",
            "tests/test_pool_dispatch.py::test_overage_duplicate_and_refund_keep_run_retryable",
            "tests/test_registry.py::test_node_budget_receipt_refund_and_trace",
            "tests/test_node_leases.py::test_prior_month_hold_counts_toward_run_cap",
        ],
        "reason": "Đối soát reservation (hold theo biên), hạn mức (cap run/node), settlement (bill/refund/overage qua ledger) và khoản chưa đo/gửi (unsent không có tác dụng tài chính) đều có phép thử với probe âm.",
    },
}
# ---- READ LINKS END
# ---- ITEM LINKS BEGIN (written by the loop from the files of its reading agents after the re-read of the main session; never edited by hand)
ITEM_LINKS = {
    ("invocation", "vai trò"): {
        "level": "có",
        "tests": [
            "tests/test_registry.py::test_node_budget_receipt_refund_and_trace",
            "tests/test_role_qa.py::test_labelled_role_findings",
            "tests/test_role_qa_rollout.py::test_rollout_parent_binding_fencing_and_review_history",
            "tests/test_registry.py::test_registry_compiler_pins_identity_and_limits_skills",
            "tests/test_registry.py::test_activation_scope_disable_revoke_and_legacy_trace",
            "tests/test_api.py::test_role_and_workflow_spec_catalogs_are_not_claimed_implemented",
        ],
        "reason": "Vế thứ nhất có phép thử ghi nhận role_id của registry cùng kết quả (exposure, attempt_ids, báo cáo QA theo vai trò); vế thứ hai có phép thử từ chối vai trò ngoài tập skill được phép (InvalidPlan), từ chối chạy khi chưa kích hoạt (409) và khẳng định nhãn specification_only cho cả 37 vai trò.",
    },
    ("invocation", "mục tiêu"): {
        "level": "có",
        "tests": [
            "tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient",
            "tests/test_c3_clarification.py::test_v2_buyer_action_reaches_public_model_prompt",
            "tests/test_storyboard_brief.py::test_same_rfq_different_brief_and_tampered_predecessor",
            "tests/test_storyboard_brief.py::test_content_checkpoint_handoff_and_current_qa",
            "tests/test_work_order_context.py::WorkOrderTests::test_invalid_briefs",
        ],
        "reason": "Vế vào có phép thử đọc lại work order khẳng định brief objective trùng mục đích đã ký và tham chiếu intent đi vào thân prompt; vế thiếu có phép thử đánh clarify/từ chối khi purpose lệch phê duyệt, cổng QA trả 409 và harness work order ném ValueError cho job rỗng.",
    },
    ("invocation", "phạm vi trách nhiệm"): {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_workforce.py::test_worker_pg_rls_and_competing_claims",
            "tests/test_mi03_manifest_access.py::test_editor_comparison_rechecks_access_before_reading_annotations",
            "tests/test_plan_manifest_scope.py::test_plan_cannot_be_made_from_a_manifest_of_another_tenant",
            "tests/test_workforce_identifier_scope.py::test_queue_cannot_use_a_knowledge_manifest_of_another_tenant",
            "tests/test_workspace_brief_scope.py::test_workspace_brief_of_another_scope_cannot_be_used_here",
        ],
        "reason": "Vế kiểm có ba phép thử: worker từ chối scope sai ở tầng xử lý và RLS ẩn run/brief với scope khác; vế từ chối có ba phép thử trả 404 cho manifest, brief của tenant/workspace khác và khẳng định không để lại dòng hay kế hoạch nào.",
    },
    ("invocation", "công cụ được phép"): {
        "level": "chưa có",
        "tests": [
        ],
        "reason": "Mã sản phẩm ghim danh mục công cụ rỗng cho mọi lần gọi: mọi hợp đồng kỹ năng và mọi vai trò trong catalog ghi `tools: []`, và bộ kiểm tương thích của registry từ chối một hợp đồng có công cụ. Đọc lại ở lượt 137: không phép thử nào khẳng định việc từ chối đó, cũng không phép thử nào đi vế «công cụ được phép được gọi và lần gọi được ghi nhận» (sản phẩm chưa có công cụ nào cho lần gọi); ba phép thử tác tử đọc liên kết tới chỉ nói về ủy quyền lệnh của người dùng (lệnh sandbox, kích hoạt kỹ năng), không phải công cụ của lần gọi, nên mức hạ còn «chưa có».",
    },
    ("invocation", "dữ liệu được phép truy cập"): {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_registry.py::test_instruction_in_a_research_page_stays_inside_the_source_on_a_registry_bound_run",
            "tests/test_cross_tenant_resource_sweep.py::test_user_of_another_tenant_cannot_read_write_or_approve_this_tenants_resources",
            "tests/test_role_qa_rollout.py::test_rollout_parent_binding_fencing_and_review_history",
        ],
        "reason": "Vế đọc trong phạm vi có phép thử chứng minh worker với scope đúng chạy đủ node và nguồn trong phạm vi được trao đúng vị trí; vế không với tới có phép thử quét đa bảng trả 404 cùng đối chứng RLS đếm 0 dòng ở tầng database.",
    },
    ("invocation", "đầu vào"): {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_plan_manifest_scope.py::test_plan_cannot_be_made_from_a_manifest_of_another_tenant",
            "tests/test_work_order_context.py::WorkOrderTests::test_invalid_briefs",
        ],
        "reason": "Vế nhận có đối chứng 200/201 cho submission hợp lệ và kế hoạch từ manifest của chính tenant; vế từ chối có 422 ở tầng schema trước khi gọi mô hình, 404 cho manifest lệch phạm vi và ValueError cho các brief sai hình dạng.",
    },
    ("invocation", "đầu ra"): {
        "level": "có",
        "tests": [
            "tests/test_role_qa.py::test_labelled_role_findings",
            "tests/test_registry.py::test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved",
            "tests/test_storyboard_brief.py::test_content_checkpoint_handoff_and_current_qa",
            "tests/test_registry.py::test_specialist_policy_and_closed_outputs",
            "tests/test_role_qa_rollout.py::test_rollout_parent_binding_fencing_and_review_history",
        ],
        "reason": "Vế lưu có checkpoint với digest và role_id khớp hợp đồng sau khi validate_output qua; vế từ chối có GatewayError cho trường lạ/nguồn lạ, outcome invalid_contract_output/invalid_source với bằng chứng không lưu gì vào checkpoint.",
    },
    ("invocation", "tiêu chí chất lượng"): {
        "level": "có",
        "tests": [
            "tests/test_c3_content_gate.py::test_content_contradictions_through_api",
            "tests/test_c3_content_gate.py::test_published_content_gate",
            "tests/test_storyboard_brief.py::test_content_checkpoint_handoff_and_current_qa",
        ],
        "reason": "Cổng dẫn chứng content-evidence được hai phép thử (SQLite API và pool PostgreSQL) chứng minh hai chiều: mỗi nhóm vi phạm nhận 409 kèm lý do và buộc revision mới, còn bản đủ nguồn thì phê duyệt và chia sẻ thành công.",
    },
    ("invocation", "giới hạn ngân sách"): {
        "level": "có",
        "tests": [
            "tests/test_wf03_budget.py::test_wf03_director_budget_boundary_matches_ledger",
            "tests/test_pool_dispatch.py::test_last_agency_balance_and_late_duplicate_bill",
            "tests/test_registry.py::test_node_budget_receipt_refund_and_trace",
            "tests/test_workforce.py::test_budget_prevents_provider_call",
            "tests/test_node_leases.py::test_final_budget_slot",
        ],
        "reason": "Vế giữ trước được đi bởi test_wf03_budget (hold vào ledger và reserved của run trước khi gọi) và vế quyết toán bởi test_pool_dispatch cùng test_node_budget (hóa đơn chuyển held thành spent đúng một lần, trùng bị chặn); vượt hạn mức bị chặn trước provider và được ghi qua last_error, wait_reasons và số dư ledger.",
    },
    ("invocation", "điều kiện thực thi"): {
        "level": "có",
        "tests": [
            "tests/test_wait_diagnostics.py::test_budget_busy_capacity_and_report_match_admission",
            "tests/test_adapter_fingerprint.py::test_token_limit_change_cannot_claim_partly_completed_run",
            "tests/test_registry.py::test_activation_scope_disable_revoke_and_legacy_trace",
            "tests/test_adapter_fingerprint.py::test_missing_runtime_approval_stops_worker_before_readiness",
        ],
        "reason": "Điều kiện đủ được đi bởi wait-diagnostics (đủ ngân sách và heartbeat thì dispatch cấp offer thật) và bởi dispatcher tương thích fingerprint hoàn tất run dở; điều kiện thiếu được ghi nhận qua wait_reasons, 409 khi chưa kích hoạt registry và worker dừng trước readiness khi thiếu phê duyệt fingerprint.",
    },
    ("invocation", "điều kiện dừng"): {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure",
            "tests/test_diamond.py::test_failed_branch_blocks_join_and_preserves_other_checkpoint",
            "tests/test_node_leases.py::test_fence_and_sibling_lifecycle",
            "tests/test_workforce.py::test_withdraw_during_provider_call_fences_result_and_retries",
            "tests/test_c3_internal_worker.py::test_postgres_internal_task_to_editable_draft",
        ],
        "reason": "Trần ba lần thử được đi đúng số ở ba đường (linear, diamond, hai node song song): chạm trần đưa run về failed xác định với journal và error ghi từng lần; sau khi dừng, phép thử khẳng định không còn lời gọi mới bằng guard pytest.fail khi mô hình bị gọi và bằng not lab.dispatch.",
    },
    ("invocation", "xử lý lỗi"): {
        "level": "có",
        "tests": [
            "tests/test_diamond.py::test_dag_timeout_retry_and_financial_fencing",
            "tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure",
            "tests/test_node_leases.py::test_fence_and_sibling_lifecycle",
            "tests/test_workforce.py::test_withdraw_during_provider_call_fences_result_and_retries",
            "tests/test_registry.py::test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved",
            "tests/test_diamond.py::test_failed_branch_blocks_join_and_preserves_other_checkpoint",
        ],
        "reason": "Lỗi thử lại được (timeout, lease hết hạn) được ghi từng lần vào journal/attempts với hold nguyên vẹn và trạng thái chờ đúng node; lỗi chấm dứt (recipient_revoked, invalid_contract_output, invalid_source sau ba lần) được ghi vào last_error/journal/graph và đầu ra dở không bao giờ thành checkpoint hay deliverable.",
    },
    ("invocation", "lịch sử"): {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure",
            "tests/test_wf03_budget.py::test_wf03_director_budget_boundary_matches_ledger",
            "tests/test_dynamic_execution.py::test_invalid_planner_is_metered_without_specialist_work",
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_wait_diagnostics.py::test_waits_are_scoped_read_only_and_coverage_is_explicit",
            "tests/test_diamond.py::test_frozen_topology_and_scope_enforcement",
        ],
        "reason": "Lần thử và lần gọi được lưu thành journal/attempts với outcome, envelope, token và usage rồi đọc lại được qua API hoặc truy vấn; phạm vi được kiểm bằng 404 cho reader và tenant khác, RLS che dòng dữ liệu và snapshot chờ là read-only.",
    },
    ("invocation", "quy tắc phối hợp"): {
        "level": "có",
        "tests": [
            "tests/test_diamond.py::test_diamond_join_and_sibling_isolation",
            "tests/test_wait_diagnostics.py::test_waits_are_scoped_read_only_and_coverage_is_explicit",
            "tests/test_dynamic_execution.py::test_freeze_crash_replay_and_distinct_copy_tasks",
            "tests/test_diamond.py::test_late_branch_result_never_opens_join",
            "tests/test_diamond.py::test_crash_during_join_can_replay_only_once",
            "tests/test_dynamic_plan.py::test_reject_invalid",
        ],
        "reason": "Thứ tự DAG được đi bằng tiến trình ready theo predecessor, wait_reason dependency_pending và việc truyền đúng đầu ra cha vào ngữ cảnh lần gọi; không chạy lại được bảo bằng từ chối kết quả muộn, replay đúng một lần sau crash và InvalidPlan cho chu trình hay node trùng.",
    },
    ("invocation", "chuyển giao nhiệm vụ"): {
        "level": "có",
        "tests": [
            "tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient",
            "tests/test_content_handoff_admission.py::test_signed_recipient_order_and_assembled_readback",
            "tests/test_content_handoff_admission.py::test_agency_cannot_use_internal_admission",
            "tests/test_handoff_recipient_scope.py::test_recipient_and_receipt_of_another_scope_cannot_be_used_here",
        ],
        "reason": "Bàn giao cho người nhận được phép được tiếp nhận và ghi đúng một bản ghi có receipt, đọc lại khớp chứng từ đã ký; người nhận ngoài phạm vi, người bị hạ quyền hoặc kênh nội bộ trái phép đều bị từ chối 403/404/409/422 và không ghi dòng nào.",
    },
    ("hệ thống", "điều phối tác vụ và workflow"): {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure",
            "tests/test_node_leases.py::test_overlapping_calls_and_atomic_join",
            "tests/test_pool_dispatch.py::test_two_workers_three_campaigns",
            "tests/test_guide_dispatcher_restart.py::test_revoked_report_survives_interrupted_consume",
            "tests/test_node_leases.py::test_expired_worker_and_unsent_sibling",
        ],
        "reason": "Cả hai vế đều có phép thử đã đọc: lease và chạy một lần được khẳng định bởi test_checkpoint_fencing (SQLite) và hai phép thử lease trên PostgreSQL lab; hết hạn thuê và khởi động lại được test_guide_dispatcher_restart (tiến trình chết trước commit, điều phối mới tiêu thụ đúng một lần) cùng test_expired_worker đi trọn. Không vế nào thiếu.",
    },
    ("hệ thống", "chuyển giao giữa agent"): {
        "level": "có",
        "tests": [
            "tests/test_strategy_handoff_contract.py::test_recipient_receives_approved_wording_without_upstream_editorial_material",
            "tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient",
            "tests/test_handoff_recipient_scope.py::test_recipient_and_receipt_of_another_scope_cannot_be_used_here",
            "tests/test_strategy_handoff_contract.py::test_unanswered_authority_and_evidence_conditions_are_actionable_holds",
            "tests/test_strategy_runtime_handoff.py::test_signed_holds_and_withdrawn_source",
        ],
        "reason": "Vế tiếp nhận đúng được đi bởi hợp đồng đơn vị (không cần lab) và bởi phép thử runtime trên PostgreSQL với người nhận đọc lại đúng gói đã ký; vế từ chối được test_handoff_recipient_scope (409/404, không ghi dòng) và hai phép thử hold khẳng định bằng mã trạng thái và đếm dòng. Cả hai vế đủ.",
    },
    ("hệ thống", "trí nhớ bền"): {
        "level": "một phần",
        "tests": [
            "tests/test_brief_knowledge.py::test_internal_brief_pins_selected_revisions_without_importing_source_data",
            "tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient",
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_business_knowledge.py::test_scope_and_idempotent_revision",
            "tests/test_knowledge_authorize_scope.py::test_snapshot_of_another_scope_cannot_be_authorized_here",
        ],
        "reason": "Có phép thử về trạng thái lưu trong cơ sở dữ liệu đọc lại được ở yêu cầu sau (brief ghim lựa chọn kèm digest, quyết định ký một lần, checkpoint và nhật ký của run) và về cô lập theo phạm vi (404 chéo tenant, RLS không trả dòng). Đọc lại ở lượt 137: mã sản phẩm không có thành phần trí nhớ nào (chữ «memory» không xuất hiện dưới `app/` ngoài `:memory:` của SQLite); không phép thử nào đi vế «lần gọi sau nhận lại điều đã ghi từ một lần gọi hoặc phiên khác» ngoài snapshot và checkpoint của chính run, nên mức hạ còn «một phần».",
    },
    ("hệ thống", "truy xuất tri thức"): {
        "level": "có",
        "tests": [
            "tests/test_knowledge_permissions.py::test_second_qualified_approver",
            "tests/test_knowledge_validity.py::test_expiry_during_preview_uses_current_db_clock_and_preserves_bytes",
            "tests/test_knowledge_conflicting_authority.py::test_colliding_authority_requires_audited_resolution",
            "tests/test_knowledge_permissions.py::test_visibility_and_revoked_reader",
        ],
        "reason": "Vế truy xuất hợp lệ được đi bởi phép duyệt có mandate và phép thử hiệu lực trước hạn (đúng wording trả về); vế chặn được đi bởi ba phép thử: xung đột thẩm quyền 409 kèm cờ snapshot, hết hạn chặn authorize và ẩn wording, visibility chặn 404. Cả hai vế đủ.",
    },
    ("hệ thống", "gọi công cụ"): {
        "level": "có",
        "tests": [
            "tests/test_department_dispatch_integration.py::test_dispatch_reviewed_channel_editions",
            "tests/test_campaign_lab.py::test_slot_requires_qa_scoped_approval_schedule_and_is_idempotent",
            "tests/test_sandbox_command_scope.py::test_command_cannot_name_a_plan_of_another_tenant_and_dispatch_is_loopback_only",
            "tests/test_model_instruction_authority.py::test_instruction_in_model_reply_changes_no_role_scope_budget_or_approval",
        ],
        "reason": "Công cụ ở đây là dịch vụ do hệ thống gọi, không phải công cụ do mô hình gọi (mọi hợp đồng ghi `tools: []`): lệnh sandbox trên hợp đồng đã đăng ký được thi hành thật qua dịch vụ điều phối và trả về dữ liệu có cấu trúc (`external_writes` bằng 0, có biên nhận); máy trạng thái slot thi hành trả biên nhận; hành động không được ủy nhiệm bị 404, điều khoản sai bị từ chối, và chỉ dẫn nằm trong văn bản trả về chỉ được giữ dạng chữ. Phần lớn phép thử được liên kết chỉ chạy trên PostgreSQL.",
    },
    ("hệ thống", "đầu ra có cấu trúc"): {
        "level": "một phần",
        "tests": [
            "tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract",
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_c3_internal_worker.py::test_postgres_internal_task_to_editable_draft",
            "tests/test_model_instruction_authority.py::test_instruction_in_model_reply_changes_no_role_scope_budget_or_approval",
            "tests/test_dynamic_execution.py::test_invalid_planner_is_metered_without_specialist_work",
        ],
        "reason": "Vế nhận đầu ra đúng schema được đi trọn bởi hợp đồng kỹ năng, đường worker thật và việc cấp việc kèm json_schema; vế từ chối mới đi được nửa: sai schema và chèn lệnh bị từ chối hoặc trung tính hóa rõ ràng, còn JSON hỏng và HTML trong đầu ra mô hình chưa có phép thử nào đưa trực tiếp nên chỉ tính một phần.",
    },
    ("hệ thống", "human-in-the-loop"): {
        "level": "có",
        "tests": [
            "tests/test_review_lifecycle.py::test_exact_version_and_independent_rights",
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_c3_content_gate.py::test_content_contradictions_through_api",
            "tests/test_client_reviewer_other_approvals.py::test_client_reviewer_cannot_decide_on_the_other_approval_paths",
            "tests/test_review_lifecycle.py::test_edit_requires_new_independent_qa_and_rejection_is_final",
            "tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient",
        ],
        "reason": "Vế mở bước tiếp được đi bởi phê duyệt đúng digest ghi sự kiện approved và mở phiên bản/chia sẻ; vế từ chối được đi bởi reviewer sai phạm vi 404 trên bốn đường, cấm tự phê duyệt 403 và trạng thái chưa duyệt giữ work_order là None. Cả hai vế đủ.",
    },
    ("hệ thống", "đánh giá"): {
        "level": "có",
        "tests": [
            "tests/test_c3_content_gate.py::test_content_contradictions_through_api",
            "tests/test_review_lifecycle.py::test_edit_requires_new_independent_qa_and_rejection_is_final",
            "tests/test_c3_content_gate.py::test_qualified_resolution_is_scoped_to_a_save_and_rechecked_at_share",
            "tests/test_role_qa.py::test_labelled_role_findings",
        ],
        "reason": "Cổng mở được đi bởi phê duyệt sau khi cổng tri thức ready rồi chia sẻ thành công; cổng đóng được đi bởi năm biến thể vi phạm đều 409 kèm đường revision, và mandate mất hiệu lực đóng cổng 409/412. Cả hai vế đủ, với role_qa bổ sung lớp dán nhãn tiêu chí.",
    },
    ("hệ thống", "retry"): {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure",
            "tests/test_billing_payments.py::test_a_failed_payment_makes_the_subscription_past_due_and_opens_three_attempts",
            "tests/test_node_leases.py::test_fence_and_sibling_lifecycle",
            "tests/test_campaign_lab.py::test_cancelled_retry_exhausted_and_budget_never_execute",
        ],
        "reason": "Cả hai vế có phép thử đã đọc: từng lần thử lại được ghi (journal workforce với outcome riêng, attempt_no của dunning, attempt đóng trong pool PostgreSQL), và hết trần thì chấm dứt xác định («failed», «unpaid», «Retry limit») mà không nhân đôi tác dụng (checkpoint chỉ còn director, tổng chi vẫn 0).",
    },
    ("hệ thống", "timeout"): {
        "level": "có",
        "tests": [
            "tests/test_node_leases.py::test_expired_worker_and_unsent_sibling",
            "tests/test_workforce.py::test_checkpoint_fencing_retries_and_failure",
            "tests/test_node_leases.py::test_fence_and_sibling_lifecycle",
            "tests/test_pool_dispatch.py::test_last_agency_balance_and_late_duplicate_bill",
        ],
        "reason": "Cả hai vế được đi trọn: quá hạn bị cắt và ghi nhận (deadline attempt hết hạn dẫn tới «unsent» trong ledger, journal ghi «lease_expired»/«timeout»), và sau cắt tác vụ về trạng thái xác định («queued» để thử lại hoặc «failed») chứ không treo.",
    },
    ("hệ thống", "idempotency"): {
        "level": "có",
        "tests": [
            "tests/test_billing_payments.py::test_the_same_request_key_writes_once_and_other_content_is_a_conflict",
            "tests/test_campaign_operations.py::test_scoped_rfq_pipeline_idempotency_and_commission_identity",
            "tests/test_pool_dispatch.py::test_concurrent_receipts_and_dispatch_share_one_balance",
            "tests/test_influence_execution.py::test_an_event_task_is_overdue_only_as_read_and_the_client_only_reads",
        ],
        "reason": "Cả hai vế có phép thử đã đọc với dữ liệu lưu: cùng khóa trả cùng payment/phiếu nhận và chỉ một dòng ledger/audit (kể cả khi trùng song song và restart tiến trình), còn cùng khóa đổi nội dung hoặc khóa không hợp lệ thì 409/422.",
    },
    ("hệ thống", "hủy tác vụ"): {
        "level": "có",
        "tests": [
            "tests/test_campaign_operations.py::test_paid_reservation_stale_approval_and_retry_limits",
            "tests/test_sales_journey_reliability.py::test_scoped_rfq_from_marketing_to_sales_acceptance",
            "tests/test_workforce.py::test_withdraw_during_provider_call_fences_result_and_retries",
            "tests/test_campaign_lab.py::test_cancelled_retry_exhausted_and_budget_never_execute",
            "tests/test_workforce.py::test_queued_withdrawal_and_unrelated_grant_edit",
        ],
        "reason": "Hủy được ghi nhận (trạng thái «cancelled» ở slot hành động và hành trình, sự kiện workforce.recipient_revoked trong audit, run failed recipient_revoked) và sau hủy không bước nào chạy thêm (execute bị từ chối, provider không bao giờ được gọi); người không đủ thẩm quyền gửi hủy bị 404.",
    },
    ("hệ thống", "audit log"): {
        "level": "một phần",
        "tests": [
            "tests/test_support_desk.py::test_every_staff_write_leaves_one_audit_event_and_a_client_write_leaves_none",
            "tests/test_billing_payments.py::test_the_note_of_a_refund_decision_is_kept_with_the_refund",
            "tests/test_support_desk.py::test_the_audit_listing_of_a_tenant_holds_the_events_of_that_tenant_only",
            "tests/test_support_desk.py::test_at_the_database_the_owner_of_another_tenant_reads_no_audit_event_of_this_tenant",
            "tests/test_error_response_hygiene.py::test_audit_listing_holds_no_event_or_secret_of_another_tenant",
        ],
        "reason": "Ghi thao tác tạo sự kiện với event/user_id/subject_id/details và vế đọc theo tenant được đi trọn ở hai tầng route và dòng (audit_read trên PostgreSQL); nhưng «sửa hoặc xóa sự kiện bị cấm» không có phép thử nào và trường thời điểm của sự kiện chưa được khẳng định, nên chỉ «một phần».",
    },
    ("hệ thống", "theo dõi chi phí"): {
        "level": "có",
        "tests": [
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_wf03_budget.py::test_wf03_director_budget_boundary_matches_ledger",
            "tests/test_pool_dispatch.py::test_receipt_after_revocation_only_changes_finances",
            "tests/test_billing_payments.py::test_only_an_administrator_or_the_owner_writes_and_only_the_staff_of_this_tenant_reads",
            "tests/test_wait_diagnostics.py::test_waits_are_scoped_read_only_and_coverage_is_explicit",
        ],
        "reason": "Chi phí được ghi theo lần gọi và run (journal token/microusd, ledger «hold» khớp reserved_microusd) và quyền đọc được đi trọn: chủ tenant và nhân viên đọc được, khách liên hệ với tenant khác 404 ở cả tầng route lẫn dòng.",
    },
    ("hệ thống", "fallback và định tuyến mô hình"): {
        "level": "một phần",
        "tests": [
            "tests/test_adapter_fingerprint.py::test_changed_runtime_with_same_legacy_digest_yields",
            "tests/test_adapter_rollout.py::test_mid_run_adapter_rollout",
            "tests/test_product_guide_runtime.py::test_director_routes_to_one_bound_specialist_without_inference",
            "tests/test_adapter_fingerprint.py::test_missing_runtime_approval_stops_worker_before_readiness",
            "tests/test_adapter_fingerprint.py::test_fingerprint_is_approved_per_adapter",
            "tests/test_adapter_fingerprint.py::test_token_limit_change_cannot_claim_partly_completed_run",
        ],
        "reason": "Vế «mô hình hoặc trọng số không được ghim bị từ chối» được đi trọn qua các phép thử fingerprint, khóa duyệt runtime và dispatcher không tương thích, nhưng «qua loopback» chưa có phép thử đường truyền nào và nhánh «dự phòng khi mô hình chính không có» không có mã lẫn phép thử, nên mức «một phần».",
    },
    ("hệ thống", "quyền theo workspace"): {
        "level": "có",
        "tests": [
            "tests/test_business_workspace.py::test_staff_roles_tenant_client_and_private_draft",
            "tests/test_client_isolation.py::test_client_reads_are_exact_and_symmetric",
            "tests/test_client_isolation.py::test_pg_registration_and_workspace_choices",
            "tests/test_client_isolation.py::test_scope_changes_and_revocation_apply_to_existing_session",
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
        ],
        "reason": "Cả hai vế được đi trọn: vai đúng làm được và đọc đúng phạm vi (editor ghi được còn viewer bị chặn, một người hai workspace hai vai khác nhau), người ngoài và người thiếu quyền bị 404, và đổi vai/phạm vi thì quyền đổi ngay trên phiên hiện có kèm thu hồi.",
    },
}
# ---- ITEM LINKS END


def text_of(rel):
    """A source or the document as text with universal newlines: an LF checkout and a CRLF checkout read the same."""
    return (ROOT / rel).read_text(encoding="utf-8")


def table_rows_after(lines, start, head):
    """The data rows (cells stripped) of the markdown table whose head line stands at ``start``; stops at the first line that is not a row."""
    assert lines[start].startswith(head), lines[start][:60]
    assert lines[start + 1].startswith("|---"), lines[start + 1][:20]
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.rstrip()[1:-1].split("|")])
    return rows


def modules():
    """The module rows of the charter table, in charter order: id, name, workflows, milestone #48 and the acceptance signal verbatim."""
    lines = text_of(CHARTER).split("\n")
    heading = next(n for n, line in enumerate(lines) if line.strip() == CHARTER_HEADING)
    head = next(n for n in range(heading, heading + 8) if lines[n].startswith(CHARTER_HEAD))
    out = [{"id": r[0], "name": r[1], "wf": r[2], "milestone": r[3], "signal": r[4]} for r in table_rows_after(lines, head, CHARTER_HEAD) if len(r) == 5]
    ids = [m["id"] for m in out]
    assert len(set(ids)) == len(ids) and all(CODE.fullmatch(i) for i in ids), "the charter table does not hold single module rows"
    return out


def part_f():
    """The business groups of part F with the module codes of their right-hand column and the text that is not a code («ngoài mã»)."""
    lines = text_of(INSTRUCTIONS).split("\n")
    f = next(n for n, line in enumerate(lines) if line.startswith("## F. "))
    head = next(n for n in range(f, f + 8) if lines[n].startswith(PART_F_HEAD))
    out = []
    for group, place in table_rows_after(lines, head, PART_F_HEAD):
        tokens = [token.strip() for token in re.split(r"[;,]", place)]
        rest = [CODE.sub("", token).strip(" ()") for token in tokens if not CODE.fullmatch(token)]
        out.append({"group": group, "codes": CODE.findall(place), "outside": ", ".join(token for token in rest if token)})
    return out


def part_h():
    """The checklist sentence of part H: fifteen invocation items then sixteen system items, as (list, item)."""
    for line in text_of(INSTRUCTIONS).split("\n"):
        if line.startswith(CHECKLIST_HEAD):
            invocation = line[line.index("Invocation: ") + len("Invocation: "):line.index(". Hệ thống: ")].split(";")
            system = line[line.index("Hệ thống: ") + len("Hệ thống: "):].rstrip(".").split(";")
            return [("invocation", item.strip()) for item in invocation] + [("hệ thống", item.strip()) for item in system]
    raise ValueError(f"the checklist sentence of part H was not found in {INSTRUCTIONS}")


def collected_tests():
    """The test files the default suite collects: every ``test_*.py`` under tests/ (the pytest default pattern)."""
    return sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "tests").rglob("*.py") if COLLECTED.search(str(p.relative_to(ROOT)).replace("\\", "/")))


def level_of(module_id):
    link = READ_LINKS.get(module_id)
    return link["level"] if link else "chưa đọc"


def check_links(files=None):
    """Every read link must name a charter module, one of the three read levels and, unless «chưa có», a test of a collected file whose
    function is defined in that file. Returns the count of modules per level; raises ValueError listing every problem."""
    files = collected_tests() if files is None else files
    known = {m["id"] for m in modules()}
    texts, problems = {}, []
    for mid, link in READ_LINKS.items():
        if mid not in known:
            problems.append(f"{mid}: not a module of the charter")
            continue
        if link["level"] not in LEVELS[:3]:
            problems.append(f"{mid}: the level of a read module must be one of {LEVELS[:3]}")
        if not link["tests"] and link["level"] in LEVELS[:2]:
            problems.append(f"{mid}: level «{link['level']}» without a read test")
        for node in link["tests"]:
            path, _, name = node.partition("::")
            name = name.split("[")[0]
            if path not in files:
                problems.append(f"{mid}: {path} is not a collected test file")
                continue
            if path not in texts:
                texts[path] = (ROOT / path).read_text(encoding="utf-8")
            if not re.search(rf"^\s*(?:async\s+)?def {re.escape(name)}\(", texts[path], re.M):
                problems.append(f"{mid}: {name} is not defined in {path}")
    if problems:
        raise ValueError("read links:\n  " + "\n  ".join(problems))
    counts = dict.fromkeys(LEVELS, 0)
    for m in modules():
        counts[level_of(m["id"])] += 1
    return counts


def item_level(key):
    return ITEM_LINKS[key]["level"] if key in ITEM_LINKS else "chưa đọc"


def check_item_links(files=None):
    """Every checklist link must name an item of part H, one of the three read levels and, unless «chưa có», a test of a collected
    file whose function is defined in that file. Returns the count of items per level; raises ValueError listing every problem."""
    files = collected_tests() if files is None else files
    known = set(part_h())
    texts, problems = {}, []
    for key, link in ITEM_LINKS.items():
        if key not in known:
            problems.append(f"{key}: not a checklist item of part H")
            continue
        if link["level"] not in LEVELS[:3]:
            problems.append(f"{key}: the level of a read checklist item must be one of {LEVELS[:3]}")
        if not link["tests"] and link["level"] in LEVELS[:2]:
            problems.append(f"{key}: level «{link['level']}» without a read test")
        for node in link["tests"]:
            path, _, name = node.partition("::")
            name = name.rsplit("::", 1)[-1].split("[")[0]  # the function of a method is named after its class
            if path not in files:
                problems.append(f"{key}: {path} is not a collected test file")
                continue
            if path not in texts:
                texts[path] = (ROOT / path).read_text(encoding="utf-8")
            if not re.search(rf"^\s*(?:async\s+)?def {re.escape(name)}\(", texts[path], re.M):
                problems.append(f"{key}: {name} is not defined in {path}")
    if problems:
        raise ValueError("checklist links:\n  " + "\n  ".join(problems))
    counts = dict.fromkeys(LEVELS, 0)
    for key in part_h():
        counts[item_level(key)] += 1
    return counts


def cell(value):
    return " ".join(str(value).split()).replace("|", "¦") or "—"


def render():
    """The lines of the generated block: a source line, then the three tables."""
    mods, groups, items, files = modules(), part_f(), part_h(), collected_tests()
    counts = check_links(files)
    icounts = check_item_links(files)
    named = {m["id"]: [] for m in mods}
    for path in files:
        body = (ROOT / path).read_text(encoding="utf-8", errors="replace")
        for mid in named:
            if mid in body:
                named[mid].append(path)
    digests = [hashlib.sha256(text_of(rel).encode("utf-8")).hexdigest()[:12] for rel in (CHARTER, INSTRUCTIONS)]
    out = [f"Nguồn: `{CHARTER}` (hàm băm của văn bản {digests[0]}), `{INSTRUCTIONS}` (hàm băm của văn bản {digests[1]}), "
           f"{len(files)} tệp phép thử thu thập theo mẫu `test_*.py`. Mức của {len(mods)} module: "
           + ", ".join(f"{level} {counts[level]}" for level in LEVELS) + ".", "",
           f"### 1. {len(mods)} module × tín hiệu nghiệm thu × phép thử", "",
           "| Mã | Module | Workflow tham chiếu | Mốc #48 | Tín hiệu nghiệm thu (nguyên văn của bảng điều lệ) | Tệp phép thử nhắc mã | Phép thử đã đọc | Mức |",
           "|---|---|---|---|---|---|---|---|"]
    for m in mods:
        link = READ_LINKS.get(m["id"])
        tests = "<br>".join(cell(item) for item in link["tests"]) if link and link["tests"] else ""
        reason = f"<br><em>{cell(link['reason'])}</em>" if link else ""
        places = f"{len(named[m['id']])}: " + ", ".join(p.rsplit("/", 1)[-1] for p in named[m["id"]]) if named[m["id"]] else ""
        out.append(f"| {m['id']} | {cell(m['name'])} | {cell(m['wf'])} | {cell(m['milestone'])} | {cell(m['signal'])} | {cell(places)} | {cell(tests + reason) or '—'} | {level_of(m['id'])} |")
    out += ["", f"### 2. {len(groups)} nhóm nghiệp vụ (phần F của Master Instructions)", "",
            "| Nhóm nghiệp vụ | Các module (cột phải của phần F) | Ngoài mã | Mức xấu nhất của nhóm |", "|---|---|---|---|"]
    for g in groups:
        worst = LEVELS[max(LEVELS.index(level_of(code)) for code in g["codes"])] if g["codes"] else "ngoài ma trận"
        out.append(f"| {cell(g['group'])} | {', '.join(g['codes']) or '—'} | {cell(g['outside'])} | {worst} |")
    kinds = [kind for kind, _ in items]
    out += ["", f"### 3. Danh mục kiểm hệ thống AI (phần H của Master Instructions): {kinds.count('invocation')} mục invocation, {kinds.count('hệ thống')} mục hệ thống", "",
            f"Mức của {len(items)} mục kiểm: " + ", ".join(f"{level} {icounts[level]}" for level in LEVELS) + ".", "",
            "| Danh mục | Mục kiểm | Phép thử đã đọc | Mức |", "|---|---|---|---|"]
    for kind, item in items:
        link = ITEM_LINKS.get((kind, item))
        tests = "<br>".join(cell(node) for node in link["tests"]) if link and link["tests"] else ""
        reason = f"<em>{cell(link['reason'])}</em>" if link else ""
        out.append(f"| {kind} | {cell(item)} | {cell('<br>'.join(part for part in (tests, reason) if part)) or '—'} | {item_level((kind, item))} |")
    return out


def committed_block(document):
    """The text between the two markers of the document (the marker lines excluded), with a closing newline."""
    lines = document.split("\n")
    begins = [n for n, line in enumerate(lines) if line.strip() == BEGIN]
    ends = [n for n, line in enumerate(lines) if line.strip() == END]
    assert len(begins) == 1 and len(ends) == 1 and begins[0] < ends[0], f"{DOCUMENT} must hold the two markers once, in order"
    return "\n".join(lines[begins[0] + 1:ends[0]]) + "\n"


def rendered_document(document):
    """The document with its block replaced by the rendered lines; everything outside the markers is kept as it is."""
    lines = document.split("\n")
    begin = next(n for n, line in enumerate(lines) if line.strip() == BEGIN)
    end = next(n for n, line in enumerate(lines) if line.strip() == END)
    return "\n".join(lines[:begin + 1] + render() + lines[end:])


def main(argv):
    if argv == ["--check"]:
        if committed_block(text_of(DOCUMENT)) == "\n".join(render()) + "\n":
            print(f"acceptance matrix: the committed block of {DOCUMENT} is the rendered block")
            return 0
        print(f"acceptance matrix: the committed block of {DOCUMENT} DIFFERS from the rendered block (run --write, then commit)")
        return 1
    if argv == ["--write"]:
        out = rendered_document(text_of(DOCUMENT))
        (ROOT / DOCUMENT).write_text(out, encoding="utf-8", newline="\n")
        print(f"acceptance matrix: block of {DOCUMENT} written ({len(render())} lines)")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
