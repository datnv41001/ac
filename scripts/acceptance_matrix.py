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
        "level": "có",
        "tests": [
            "tests/test_client_isolation.py::test_pg_registration_and_workspace_choices",
            "tests/test_api.py::test_registration_login_and_tenant_scope",
            "tests/test_client_isolation.py::test_client_reads_are_exact_and_symmetric",
            "tests/test_workspace_switch.py::test_switch_changes_sources_and_brands_to_the_right_owner_in_one_session",
            "tests/test_workspace_switch.py::test_after_the_switch_nothing_of_the_previous_workspace_opens_or_can_be_used",
            "tests/test_workspace_switch.py::test_work_and_rights_follow_the_chosen_workspace",
            "tests/test_workspace_switch.py::test_a_client_reader_switches_and_a_withdrawn_workspace_leaves_the_open_session",
        ],
        "reason": "Đọc lại ở lượt 143: Một người là chủ workspace dệt may và là editor của workspace nha khoa lần lượt chọn bốn lượt giữa hai nơi bằng cùng một token và cùng một mã phiên: mỗi lần chọn workspace từ GET /api/me, danh sách khách hàng, brand, nguồn và nhà phát hành của nguồn đều đúng của workspace đó. Người này có quyền ở cả hai nơi, nên lỗi 404 khi đưa brand, khách hàng, nguồn, sản phẩm hay thị trường của workspace kia vào đường dẫn hoặc nội dung gửi là do kiểm tra chủ sở hữu, không phải do thiếu tư cách thành viên; câu trả lời cho một nguồn của workspace kia giống hệt câu trả lời cho một mã không tồn tại. Quyền đổi theo workspace: chủ duyệt được nguồn, đọc được nguồn hạn chế và nhật ký ở nơi mình là chủ, còn ở nơi mình là editor thì nhận 404; quyền duyệt của workspace này cũng không dùng được cho nguồn của workspace kia, và nguồn đó vẫn là bản nháp. Cùng một khóa yêu cầu tạo hai bản ghi riêng và phát lại đúng kết quả từng nơi; brand tạo sau khi chuyển chỉ nằm trong danh sách và nhật ký của workspace đang chọn. Khách chỉ đọc chỉ thấy đúng khách hàng của mình; khi bị thu hồi giữa phiên thì workspace đó biến mất, workspace còn lại vẫn dùng được trong cùng phiên. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_c3_skill_library.py::test_reproducible_release_and_method_pins",
            "tests/test_adapter_rollout.py::test_bad_release_is_atomic_before_activation",
            "tests/test_adapter_rollout.py::test_mid_run_adapter_rollout",
            "tests/test_skill_packages.py::test_upgrade_rollback_and_replay_of_the_old_fixture",
            "tests/test_skill_packages.py::test_only_the_right_people_of_the_right_workspace_move_the_pin",
            "tests/test_skill_packages.py::test_a_demoted_or_removed_member_loses_the_pin_at_once",
            "tests/test_skill_packages.py::test_stale_and_wrong_requests_change_nothing",
            "tests/test_skill_packages.py::test_a_rollback_stops_when_the_old_fixture_or_its_adapters_changed",
            "tests/test_skill_packages.py::test_a_direct_activation_cannot_bypass_the_pin",
            "tests/test_skill_packages.py::test_every_released_revision_can_replay_a_fixture",
            "tests/test_skill_packages.py::test_the_pin_closes_every_other_grant_and_never_reopens_a_revoked_one",
            "tests/test_skill_packages.py::test_the_pin_governs_new_runs_and_the_old_fixture_runs_again_through_the_pool",
        ],
        "reason": "Đọc lại ở lượt 143: Trọn tín hiệu được đi qua API với hai ngành khác nhau: cửa hàng gạch (landing-seo, revision 1 lên 6) và phòng khám nha khoa (research-strategy, revision 2 lên 3). Biên tập viên đề xuất revision kèm fixture, một người duyệt khác chấp nhận và ghim đúng digest của bản phát hành. Sau đó nâng lên revision mới, lùi về revision cũ, rồi phát lại fixture cũ và nhận đúng fixture, kết quả và digest như trước khi nâng. Có ca kiểm cho tự duyệt, sai quyền, người bị hạ quyền hoặc bị xóa khỏi workspace, sai tenant, sai khách hàng, thương hiệu hoặc chiến dịch khác của cùng thương hiệu, revision hoặc digest cũ, fixture cho kết quả khác, adapter không còn cài và kích hoạt thẳng để vượt ghim. 15 đột biến đều bị bắt. mức «có» chỉ nên ghi sau khi trưởng nhóm chạy đạt phần này trên lab. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
            "tests/test_rfq_handoff.py::test_shared_visitor_and_sales_handoff_sqlite",
            "tests/test_rfq_handoff.py::test_shared_visitor_and_sales_handoff_postgres",
            "tests/test_rfq_coordination.py::test_manual_coordination_tracks_deadline_ownership_and_grant_loss",
            "tests/test_rfq_coordination.py::test_manual_intake_requires_permission_and_complete_details_before_routing",
            "tests/test_rfq_coordination.py::test_coordinate_landing_opportunities_sqlite",
            "tests/test_rfq_coordination.py::test_coordinate_landing_opportunities_postgres",
            "tests/test_rfq_coordination.py::test_legacy_landing_without_explicit_consent_never_recommends_a_commercial_step",
            "tests/test_rfq_coordination.py::test_only_open_assignments_use_the_response_deadline_and_ambiguous_times_are_invalid",
            "tests/test_qualification_rules.py::test_only_the_assigned_acceptance_counts_even_after_a_quote_or_consultation",
            "tests/test_qualification_rules.py::test_inconsistent_or_missing_journal_fields_never_generate_a_positive_status_or_expose_text",
            "tests/test_qualification_rules.py::test_shared_device_or_expired_deadline_never_merges_or_promotes_a_request",
            "tests/test_qualification_rules.py::test_exact_minimum_uses_the_selling_unit_and_the_original_quantity_threshold",
            "tests/test_qualification_rules.py::test_closed_or_blocked_requests_and_legacy_consent_are_not_a_pipeline",
            "tests/test_rfq_qualification.py::test_manual_routing_never_grants_sql_on_intake_and_keeps_unrelated_roles_out",
            "tests/test_rfq_qualification.py::test_current_acceptance_proof_survives_replay_but_not_loss_of_sales_access",
            "tests/test_rfq_qualification.py::test_landing_qualification_stays_specific_to_one_consented_rfq_sqlite",
            "tests/test_rfq_qualification.py::test_landing_qualification_stays_specific_to_one_consented_rfq_postgres",
            "tests/test_rfq_qualification.py::test_sandbox_acceptance_by_another_manager_is_not_sales_assignee_evidence",
            "tests/test_rfq_consultation.py::test_current_consultation_and_source_loss_sqlite",
            "tests/test_rfq_consultation.py::test_current_consultation_and_source_loss_postgres",
            "tests/test_rfq_solution.py::test_rfq_solution_sqlite",
            "tests/test_rfq_solution.py::test_rfq_solution_price_without_inventory_sqlite",
            "tests/test_rfq_solution.py::test_rfq_solution_postgres",
            "tests/test_rfq_solution.py::test_quantity_candidate_respects_selling_unit_and_never_changes_original",
            "tests/test_rfq_solution.py::test_missing_claims_and_sensitive_qualifiers_are_not_republished",
            "tests/test_rfq_solution.py::test_ambiguous_consent_blocks_advice_before_reading_evidence",
            "tests/test_alternative_rules.py::test_only_the_variant_may_change_within_the_approved_placement",
            "tests/test_alternative_rules.py::test_alternative_must_cover_requested_quantity_without_rounding_or_unit_conversion",
            "tests/test_rfq_alternatives.py::test_sourced_variant_tracks_requested_quantity_and_withdrawal_sqlite",
            "tests/test_rfq_alternatives.py::test_sourced_variant_tracks_requested_quantity_and_withdrawal_postgres",
            "tests/test_rfq_alternatives.py::test_other_scope_and_ineligible_evidence_are_excluded_before_limiting_candidates",
            "tests/test_rfq_quotes.py::test_versioned_landing_quotes_sqlite",
            "tests/test_rfq_quotes.py::test_versioned_landing_quotes_postgres",
            "tests/test_rfq_quotes.py::test_price_without_stock_stays_draft",
            "tests/test_rfq_quotes.py::test_withdraw_after_approval",
            "tests/test_payment_rules.py::test_payment_coverage_uses_inclusive_exact_quantity_and_only_known_rfq_dimensions",
            "tests/test_payment_rules.py::test_payment_conditions_check_the_clause_and_all_qualifiers_in_both_languages",
            "tests/test_payment_rules.py::test_payment_suppresses_the_entire_clause_when_any_line_is_unknown_or_unsafe",
            "tests/test_payment_rules.py::test_resolve_payment_keeps_exact_claim_and_earliest_expiration",
            "tests/test_payment_rules.py::test_resolve_payment_never_falls_back_from_ineligible_claim_or_missing_policy",
            "tests/test_payment_rules.py::test_resolve_payment_requires_live_public_same_scope_and_safe_wording",
            "tests/test_payment_rules.py::test_resolve_payment_handles_only_authority_failures",
            "tests/test_payment_rules.py::test_legacy_truthy_values_are_not_consent_or_sales_acceptance",
            "tests/test_quote_payment.py::test_quotation_uses_only_live_payment_from_the_priced_offer_sqlite",
            "tests/test_quote_payment.py::test_quotation_uses_only_live_payment_from_the_priced_offer_postgres",
            "tests/test_quote_payment.py::test_seller_and_reviewer_grants_cannot_be_reused_after_reappointment",
            "tests/test_quote_payment.py::test_unsupported_payment_keeps_price_and_stock_as_draft_only",
            "tests/test_rfq_aftercare.py::test_aftercare_sqlite",
            "tests/test_rfq_aftercare.py::test_aftercare_postgres",
            "tests/test_rfq_aftercare.py::test_aftercare_withdrawal_sqlite",
            "tests/test_rfq_aftercare.py::test_cancelled_order_stops_service_and_ticket_replay",
            "tests/test_rfq_aftercare.py::test_early_return_without_offers_after_quote_withdrawal",
            "tests/test_rfq_aftercare.py::test_transfer_preserves_ticket_without_reviving_old_service_grant",
            "tests/test_rfq_support_projection.py::test_support_clock_never_guesses_from_last_activity",
            "tests/test_rfq_support_projection.py::test_mismatched_ticket_cannot_cross_orders",
            "tests/test_rfq_support_projection.py::test_support_priority_ignores_unrelated_items_and_breaks_ties",
            "tests/test_rfq_support_queue.py::test_support_queue_sqlite",
            "tests/test_rfq_support_queue.py::test_support_queue_postgres",
            "tests/test_complaint_rules.py::test_complaint_commands_are_exact_and_separate_from_ordinary_support",
            "tests/test_complaint_rules.py::test_valid_complaint_accepts_legacy_and_rejects_inconsistent_receipts",
            "tests/test_complaint_rules.py::test_owner_projection_drops_malformed_complaint_and_internal_assignment_fields",
            "tests/test_rfq_complaints.py::test_order_complaints_sqlite",
            "tests/test_rfq_complaints.py::test_order_complaints_postgres",
            "tests/test_rfq_lead_links.py::test_two_landing_rfqs_and_lead_identity_sqlite",
            "tests/test_rfq_lead_links.py::test_two_landing_rfqs_and_lead_identity_postgres",
            "tests/test_campaign_operations.py::test_scoped_rfq_pipeline_idempotency_and_commission_identity",
            "tests/test_business_intake.py::test_consultation_referral_requires_buyer_permission_and_campaign_grant",
            "tests/test_business_intake.py::test_sales_followup_rechecks_moq_before_transition",
        ],
        "reason": "Hai lượt gửi khác mã giữ hai RFQ. Mỗi biểu mẫu có mã biên nhận riêng và hai người kiểm. Cùng liên hệ có thể về một lead. Rút quyền một phiếu chỉ dừng liên kết đó. Kiểm nguồn và bậc giá theo lượng đặt. V2-M04 kiểm lần cấp quyền, chính sách thanh toán và xung đột. Thiếu giá, tồn hoặc điều khoản chỉ cho nháp. Đổi giá phải duyệt lại, chỉ bản được duyệt mới nhất được chốt một lần. Tách nhận ưu đãi khỏi hỗ trợ theo đơn. Giao lại giữ nguyên phiếu. V2-M02 phân biệt dữ liệu đủ để giao với xác nhận của Sales, kiểm lại khi đổi quyền. V2-R02 thử hạn phản hồi theo giờ máy chủ, dữ liệu thiếu, giao lại và dừng gợi ý khi rút đồng ý. V2-M03 kiểm biến thể cùng sản phẩm ở lượng ban đầu và loại gợi ý khi mất nguồn. V2-R03 kiểm nháp theo nhu cầu, bậc giá, điều kiện tồn kho và cấp lại quyền. V2-M05 kiểm khiếu nại đúng đơn, chuyển người và xét độc lập. V2-R04 kiểm hàng đợi theo đơn, thời gian mở và giao lại khi mất quyền. Bằng chứng trong lab, chưa xác minh chủ số hoặc email.",
    },
    "AGY-02": {
        "level": "có",
        "tests": [
            "tests/test_brief_knowledge.py::test_internal_brief_pins_selected_revisions_without_importing_source_data",
            "tests/test_business_intake.py::test_optional_fields_change_the_plan_contract_without_weakening_the_approved_brief",
            "tests/test_storyboard_brief.py::test_same_rfq_different_brief_and_tampered_predecessor",
            "tests/test_discovery_brief.py::test_a_brief_without_a_priority_one_fact_is_returned_and_a_complete_one_is_confirmed",
            "tests/test_discovery_brief.py::test_an_unclear_answer_is_returned_by_a_person_and_must_be_given_again",
            "tests/test_discovery_brief.py::test_the_time_of_use_is_a_day_still_to_come",
            "tests/test_discovery_brief.py::test_no_plan_is_approved_against_a_returned_brief_or_after_its_time_of_use",
        ],
        "reason": "Đọc lại ở lượt 143: Phép thử đi trọn tín hiệu qua API: nhân viên đọc câu hỏi thường ngày, gửi phiếu thiếu (kể cả «chưa biết» hay «khong co ạ») và nhận lại trạng thái «returned» kèm tên từng dữ kiện ưu tiên 1 còn thiếu, câu hỏi và người cần trả lời; xác nhận phiếu thiếu bị từ chối. Khi đủ vấn đề, người dùng, ngày cần dùng và giấy tờ chứng minh, quản trị viên xác nhận đúng revision và digest, hoặc trả lại câu chưa rõ và câu đó phải được trả lời lại. Kế hoạch của chiến dịch đã mở khảo sát không được duyệt khi brief bị trả, khi chưa ai xác nhận, hoặc khi kế hoạch 14 ngày chỉ còn 13 ngày tới ngày cần dùng (còn đúng 14 ngày thì được). nhánh PostgreSQL chờ người dẫn dắt chạy. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_research_strategy.py::test_research_scope_provenance_and_strategy_snapshot",
            "tests/test_research_strategy.py::test_revocation_between_research_and_strategy",
            "tests/test_registry.py::test_specialist_policy_and_closed_outputs",
            "tests/test_wf03_decision_candidate.py::test_real_scoped_manifest_and_withdrawn_source",
            "tests/test_market_observations.py::test_observation_keeps_excerpt_and_date_and_the_conclusion_falls_with_its_source",
            "tests/test_market_observations.py::test_a_replaced_or_disputed_source_also_ends_the_support",
            "tests/test_market_observations.py::test_an_observation_must_match_the_pinned_source",
            "tests/test_market_observations.py::test_scope_roles_and_the_visibility_of_the_source",
            "tests/test_market_observations.py::test_time_alone_ages_an_observation_and_expires_its_source",
        ],
        "reason": "Đọc lại ở lượt 143: Quan sát được ghim vào một mục của bản nguồn đã duyệt (mã bản, digest, vị trí). Máy chủ chép trọn trích đoạn và giữ ngày quan sát tách khỏi ngày lưu nguồn; quan sát quá hạn hiện «stale», không có ngày hiện «undated». Kết luận dẫn quan sát được kiểm lại mỗi lần đọc: rút, tranh chấp, thay thế hoặc hết hạn nguồn làm kết luận thành «unsupported» kèm lý do; quan sát cũ hoặc thiếu ngày làm kết luận thành «needs_review». Giới hạn: ngày do người nghiên cứu khai và chỉ bị chặn khi muộn hơn lúc lưu nguồn; đầu ra research của lượt chạy WF-03 (tệp đóng băng) vẫn không có trường ngày. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
            "tests/test_brand_kit.py::test_open_editor_withdrawal_sqlite",
            "tests/test_brand_kit.py::test_open_editor_withdrawal_restricted_postgres",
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
            "tests/test_sales_targets.py::test_quarter_targets_keep_approved_history_until_independent_switch",
            "tests/test_capacity_math.py::test_estimate_floors_once_and_retains_one_vnd_under_the_limit",
            "tests/test_capacity_math.py::test_pair_keys_and_shortfalls_are_independent_of_account_order",
            "tests/test_capacity_math.py::test_unfilled_input_is_never_treated_as_zero_or_carried_from_a_different_area",
            "tests/test_sales_capacity.py::test_territory_surplus_never_hides_another_shortfall_or_unallocated_revenue",
            "tests/test_sales_capacity.py::test_missing_capacity_and_zero_capacity_are_distinct_and_do_not_block_approval",
            "tests/test_sales_capacity.py::test_two_accounts_in_one_normalized_territory_share_one_capacity",
            "tests/test_sales_capacity.py::test_unknown_pairs_invalid_assumptions_and_forged_results_never_advance_revision",
            "tests/test_sales_capacity.py::test_scoped_assumptions_follow_live_grants_and_withdrawn_evidence",
            "tests/test_sales_targets.py::test_targets_require_scoped_sources_staff_and_balanced_amounts",
            "tests/test_sales_targets.py::test_withdrawal_blocks_current_history_and_replay_claims",
            "tests/test_sales_targets.py::test_non_revenue_kpi_and_pending_icp_cannot_seed_targets",
            "tests/test_sales_targets.py::test_only_live_distinct_companies_can_be_assigned_and_source_loss_never_revives_an_older_plan",
            "tests/test_sales_targets.py::test_picker_limit_cannot_erase_evidence_and_age_alone_can_stop_it",
            "tests/test_sales_planner.py::test_only_managers_assign_eligible_staff_and_delegation_stays_inside_one_brand",
            "tests/test_sales_planner.py::test_handoff_keeps_signed_targets_but_disables_pending_work_and_independent_review_still_applies",
            "tests/test_sales_planner.py::test_reappointment_never_reactivates_revoked_request_keys_or_proposals",
            "tests/test_sales_planner.py::test_membership_change_in_both_directions_invalidates_the_planner_even_if_role_name_matches_again",
            "tests/test_sales_planner.py::test_sales_planner_observes_source_loss_and_cannot_propose_with_stale_evidence",
            "tests/test_sales_planner.py::test_demotion_then_planning_restores_only_target_submission_and_client_scope_ends_it",
            "tests/test_wf03_shadow.py::test_counter_fails_closed",
        ],
        "reason": "Chọn một phương án kèm phản chứng và điều kiện đảo quyết định được đi trọn, gồm cả nhánh không chọn khi bằng chứng mâu thuẫn. V2-W01 dùng KPI doanh thu quý và hồ sơ có nguồn để giao chỉ tiêu theo đội, vùng và doanh nghiệp. Thử duyệt độc lập, đổi vùng và mất căn cứ. V2-M01 tính năng lực từng đội và địa bàn, giữ riêng phần thiếu, số 0 và giả định chưa biết. V2-R01 giới hạn quyền lập theo thương hiệu. Kiểm tra bàn giao, thu hồi và đổi vai trò thành viên.",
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
        "level": "có",
        "tests": [
            "tests/test_c3_content_gate.py::test_content_contradictions_through_api",
            "tests/test_c3_content_gate.py::test_qualified_resolution_is_scoped_to_a_save_and_rechecked_at_share",
            "tests/test_c3_editorial.py::test_quotation_keeps_interval_tax_currency_and_minor_units",
            "tests/test_revision_evidence.py::test_title_only_revision_rejects_old_approval_and_rejection",
            "tests/test_claim_sheets.py::test_sales_traces_every_claim_of_the_approved_text_to_its_revision",
            "tests/test_claim_sheets.py::test_a_paraphrase_leads_to_the_claim_a_qualified_reviewer_chose",
            "tests/test_claim_sheets.py::test_only_the_sales_recipient_of_the_campaign_and_an_approver_read_it",
            "tests/test_claim_sheets.py::test_published_claim_sheet",
        ],
        "reason": "Đọc lại ở lượt 143: Editor sửa câu sai (giảm giá không có căn cứ) thành lời đúng, người duyệt độc lập duyệt đúng revision và digest rồi giao văn bản cho Sales. Sales (vai `sales_recipient` của chiến dịch) lần từng claim của tiêu đề và bản khách xem về đúng mã, số revision và digest của bản claim, trùng với bản claim mà báo cáo bằng chứng của QA nêu; từ bản claim đó người duyệt mở được bản nguồn. Nguồn bị giới hạn chỉ hiện số revision cho Sales. Câu diễn đạt lại dẫn về claim mà người có thẩm quyền chuyên môn đã chọn. Sửa tiếp thì phiếu cũ ghi `superseded`, thu hồi nguồn thì claim tương ứng ghi không còn hiệu lực. Editor, nhân viên giữ vai khác, người đã rời công ty rồi được mời lại, khách, chiến dịch khác, khách hàng khác và công ty khác đều nhận 404. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_campaign_lab.py::test_full_rfq_journey",
            "tests/test_content_pack_outputs.py::test_department_pack_for_approved_study_case",
            "tests/test_community_desk.py::test_permitted_comments_are_classified_and_a_complaint_gets_an_owner_who_accepts_it",
            "tests/test_community_desk.py::test_comments_without_a_permission_in_force_for_their_page_are_refused_and_nothing_is_kept",
            "tests/test_community_desk.py::test_an_expired_permission_refuses_new_comments_and_closes_the_text",
            "tests/test_community_desk.py::test_the_writer_the_time_and_the_size_of_a_batch_are_checked_and_a_replay_keeps_closed_text_closed",
            "tests/test_community_desk.py::test_the_owner_of_a_complaint_changes_only_on_the_current_revision",
            "tests/test_community_desk.py::test_other_tenants_customers_brands_and_clients_do_not_reach_the_desk",
            "tests/test_community_desk.py::test_the_rule_is_the_same_for_every_industry_and_language",
        ],
        "reason": "Đọc lại ở lượt 143: Bình luận tổng hợp chỉ vào được khi có phép đọc còn hiệu lực cho đúng kênh và đúng trang; phép không tồn tại trả 404, phép hết hạn hoặc đã rút, hay một bình luận của trang khác, làm cả lô bị từ chối 409 và không lưu gì. Mỗi bình luận được xếp lớp bằng quy tắc cụm từ cố định, nêu rõ cụm từ đã khớp, tiếng Việt có dấu, không dấu và tiếng Anh, thử với câu của nội thất, phòng khám, nhà hàng, phần mềm. Khiếu nại hiện là chưa có người phụ trách cho tới khi người duyệt chỉ định đích danh một nhân viên có quyền ghi; chỉ người đó tiếp nhận được, với hạn xử lý trong tương lai, và mỗi bước chỉ định hay tiếp nhận gắn với số phiên bản. nhánh PostgreSQL chưa được chạy ở đây. Không kết nối mạng xã hội, không đăng trả lời. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
    },
    "MKT-10": {
        "level": "có",
        "tests": [
            "tests/test_campaign_operations.py::test_paid_reservation_stale_approval_and_retry_limits",
            "tests/test_campaign_lab.py::test_cancelled_retry_exhausted_and_budget_never_execute",
            "tests/test_campaign_lab.py::test_slot_requires_qa_scoped_approval_schedule_and_is_idempotent",
            "tests/test_campaign_planner.py::test_plan_is_revision_scoped_and_commissions_only_current_approved_inputs",
            "tests/test_spend_lock.py::test_no_action_spends_before_its_forecast_cap_and_owner_are_locked",
            "tests/test_spend_lock.py::test_the_lock_ends_with_the_authority_of_its_owner_or_its_approver",
            "tests/test_spend_lock.py::test_a_reviewed_paid_placement_needs_the_lock_even_when_it_is_booked_without_a_cost",
        ],
        "reason": "Đọc lại ở lượt 143: Dự báo (khoảng chi, khoảng kết quả, giả định, nguồn, nhãn «estimate»), trần chi và người chịu trách nhiệm của kế hoạch đang hiệu lực được khóa chung dưới một dấu vân tay: một quản trị viên đề xuất, một quản trị viên khác duyệt đúng dấu đó. Phép thử đi qua API: chưa có khóa thì tác vụ có chi phí không được cho phép; bản mới đề xuất chưa phải là khóa; vượt trần của khóa bị từ chối dù ngân sách kế hoạch còn, và trần tính cả tác vụ lỗi còn thử lại được lẫn chi đã chạy ở kế hoạch trước; đổi điều khoản và duyệt lại thì tác vụ được cho phép theo khóa cũ không chạy nữa, kể cả qua bộ điều phối cục bộ; người chịu trách nhiệm hoặc người duyệt mất quyền thì khóa hết hiệu lực; kế hoạch mới bắt đầu không có khóa và không nhận đề xuất của kế hoạch cũ. Toàn bộ là tiền mô phỏng trong sandbox, không có chi thật; dự báo là ước tính do người nhập, chưa có phép đối chiếu dự báo với kết quả. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
    },
    "MKT-11": {
        "level": "có",
        "tests": [
            "tests/test_role_qa.py::test_labelled_role_findings",
            "tests/test_role_qa.py::test_seo_length_is_pinned_configuration",
            "tests/test_landing_render_output.py::test_isolated_english_page_escapes_editorial_markup",
            "tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract",
            "tests/test_page_structured_data.py::test_a_matching_page_is_compared_per_sku_with_variants_apart_from_components",
            "tests/test_page_structured_data.py::test_every_mismatch_is_listed_with_both_values",
            "tests/test_page_structured_data.py::test_a_component_is_never_taken_for_a_variant_nor_the_reverse",
            "tests/test_page_structured_data.py::test_structured_data_that_contradicts_itself_or_shows_nothing_is_never_a_match",
            "tests/test_page_structured_data.py::test_units_and_currencies_belong_to_their_price",
            "tests/test_page_structured_data.py::test_only_an_approved_master_decides_and_a_restricted_one_stays_unknown",
            "tests/test_page_structured_data.py::test_only_staff_of_the_brand_read_the_check",
            "tests/test_page_structured_data.py::test_equal_amounts_keep_their_currency_and_unit_together",
            "tests/test_page_proposals.py::test_variant_urls_are_compared_to_visible_links_and_never_fetched",
            "tests/test_page_proposals.py::test_url_bound_correction_needs_independent_review_of_the_same_page",
            "tests/test_page_proposals.py::test_an_expired_price_or_withdrawn_master_blocks_approval",
        ],
        "reason": "MS158 kiểm thêm liên kết hiển thị, tiền tệ và đơn vị cùng giá, duyệt đề xuất sửa theo URL và chặn nguồn hết hiệu lực. Lượt 143 tạo và duyệt sản phẩm, biến thể trong catalog, gửi HTML của trang rồi đọc kết quả theo từng SKU. Trang khớp cho kết quả «match»; 13 thay đổi gài vào JSON-LD (tên, giá, tiền tệ, đơn vị, tình trạng hàng, thiếu SKU, sai SKU, giá viết sai dạng) đều được liệt kê kèm giá trị hai bên. Hai khối JSON-LD tự mâu thuẫn, hai giá bị tráo đơn vị hoặc tiền tệ, và trang không có gì để so đều không được coi là khớp. Biến thể và thành phần nằm ở hai danh sách: một SKU vừa là biến thể của sản phẩm vừa là thành phần của bộ khác vẫn đúng ở cả hai nơi; khai nhầm loại bị chỉ rõ theo catalog đã duyệt, bản nháp chưa có hiệu lực. nhánh PostgreSQL chờ người điều phối chạy. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
    },
    "MKT-12": {
        "level": "có",
        "tests": [
            "tests/test_production_studios.py::test_scoped_production",
            "tests/test_moc_rfq_layouts.py::test_synthetic_submit_to_sales_mapping_and_stop",
            "tests/test_business_intake.py::test_optional_fields_change_the_plan_contract_without_weakening_the_approved_brief",
            "tests/test_landing_render_output.py::test_isolated_english_page_escapes_editorial_markup",
            "tests/test_landing_mobile.py::test_the_phone_check_precedes_the_approval_and_the_form_keeps_its_errors_consent_and_event",
            "tests/test_landing_mobile.py::test_the_phone_check_on_postgres",
            "tests/test_landing_mobile.py::test_every_page_of_the_renderer_is_read_as_it_is",
            "tests/test_landing_mobile.py::test_a_page_that_loses_its_action_on_a_phone_does_not_pass",
        ],
        "reason": "Đọc lại ở lượt 143: Trang do chính sản phẩm dựng được kiểm nút hành động ở 390 px qua API trước khi duyệt (đúng lời kêu gọi, không bị ẩn, đọc trước tiên, vùng chạm từ 44 px, nhãn, đích dẫn tới biểu mẫu). Cùng phép thử đi tiếp: người thứ hai duyệt, thiếu trường bắt buộc (422, đúng thông báo), không đồng ý (422, đúng thông báo), sai hợp đồng biểu mẫu (412), rồi gửi thành công, gửi lặp trả cùng sự kiện, và số lượt gửi hợp lệ đọc lại tăng từ 0 lên 1; chạy cho cả yêu cầu báo giá và đặt lịch. Probe âm: trang có CSS ẩn nút trên điện thoại bị báo không đạt; người xem của khách, người xem của khách khác, biên tập viên, tenant khác, thành viên đã bị gỡ, tài liệu của khách khác, tài liệu khác trong cùng chiến dịch và gói không phải trang đích đều nhận 404. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_knowledge_commerce_conditions.py::test_conditions_public_scope_and_audited_source_preference",
            "tests/test_rfq_material_units.py::test_approved_materials_rfq_creation_and_completion",
            "tests/test_campaign_operations.py::test_scoped_rfq_pipeline_idempotency_and_commission_identity",
            "tests/test_case_split.py::test_cases_and_pieces_become_a_quantity_per_sku_and_an_unstated_figure_goes_to_catalog",
            "tests/test_case_split.py::test_catalog_answers_through_the_route_of_its_own_form",
            "tests/test_case_split.py::test_the_question_names_the_composition_that_is_approved_now",
            "tests/test_case_split.py::test_a_composition_that_lost_its_approval_is_not_used",
            "tests/test_case_split.py::test_rights_scope_and_replay",
            "tests/test_case_split.py::test_a_restricted_sku_stays_hidden_from_staff_who_may_not_read_it",
            "tests/test_case_split.py::test_a_composition_that_does_not_add_up_is_refused",
        ],
        "reason": "Đọc lại ở lượt 143: Một yêu cầu tính theo thùng hoặc theo món được tách qua API thành tổng số món, số thùng nguyên, phần dư và số món từng SKU, chỉ dựa trên bảng thành phần của bản sản phẩm đang được duyệt (ví dụ 40 món của thùng 12 gồm 5 và 7 thành 3 thùng, 15 và 21 món, dư 4). Khi thùng chưa có bảng thành phần, chưa được duyệt, có SKU chưa ghi số món, có SKU đã bị thu hồi hoặc thay bản, hay là thùng lồng thùng, dòng đó thành câu hỏi mở cho Catalog kèm lý do; khi chỉ thiếu số món thì câu hỏi nêu đúng SKU còn thiếu, và phần thiếu không bị suy ra từ tổng. Bản nháp không đóng câu hỏi, bản được duyệt thì đóng, và sau đó yêu cầu tách được đầy đủ, kể cả khi Catalog trả lời qua route danh mục. Phép thử cũng kiểm tổ chức khác, khách khác, thương hiệu khác, người liên hệ của khách, vai trò không đủ quyền, vai trò vừa bị hạ, gửi lại cùng khóa, bản đã bị thay và SKU hạn chế. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_measurement_integrity.py::test_archived_approved_source_and_signed_edition_disagree_before_fix",
            "tests/test_campaign_operations.py::test_scoped_rfq_pipeline_idempotency_and_commission_identity",
            "tests/test_measurement_integrity.py::test_approved_definition_cannot_disagree_with_free_text",
            "tests/test_period_report.py::test_a_refund_counts_in_the_month_it_happened_and_the_month_of_the_sale_names_it",
            "tests/test_period_report.py::test_the_report_states_its_boundary_and_refuses_a_range_it_cannot_measure",
            "tests/test_revops.py::test_revops_sqlite",
            "tests/test_revops.py::test_revops_postgres",
            "tests/test_revops.py::test_consultation_rejection_is_not_a_closed_deal",
            "tests/test_revops.py::test_refund_and_late_correction_leave_opening_forecast_intact",
            "tests/test_revops_breakdown.py::test_feedback_at_month_boundary_keeps_first_classification_and_ignores_free_text",
            "tests/test_revops_breakdown.py::test_missing_link_never_gets_credit_even_when_the_plan_or_time_looks_close",
            "tests/test_revops_breakdown.py::test_source_codes_never_collide_with_gap_names_and_zero_net_remains_visible",
            "tests/test_revops_reconciliation.py::test_media_costs_and_money_movements_reconcile_without_hiding_zero_net_gaps",
            "tests/test_revops_reconciliation.py::test_first_close_feedback_and_privacy_sqlite",
            "tests/test_revops_reconciliation.py::test_first_close_feedback_and_privacy_postgres",
            "tests/test_service_cost_math.py::test_no_cost_evidence_differs_from_an_approved_zero",
            "tests/test_service_cost_math.py::test_late_approval_uses_vietnam_midnight_and_never_offsets_order_revenue",
            "tests/test_revops_service_costs.py::test_service_costs_sqlite",
            "tests/test_revops_service_costs.py::test_service_costs_postgres",
            "tests/test_revops_service_costs.py::test_late_approval_stays_in_the_first_resolution_month",
            "tests/test_revops_forecast.py::test_forecast_revision_scope_and_independent_approval",
            "tests/test_revops_forecast.py::test_forecast_closes_at_vietnam_midnight_even_for_pending_reviews",
            "tests/test_revops_forecast.py::test_forecast_variance_uses_refund_month_and_keeps_naive_benchmark",
            "tests/test_forecast_math.py::test_next_period_tracks_vietnam_midnight_across_new_year_and_leap_day",
            "tests/test_forecast_math.py::test_approved_opening_keeps_zero_and_uses_signed_net_without_exposing_reviewers",
            "tests/test_forecast_math.py::test_missing_or_invalid_approval_never_becomes_an_opening_forecast",
            "tests/test_forecast_history.py::test_forecast_history_is_financial_and_campaign_scoped",
            "tests/test_forecast_history.py::test_forecast_history_rolls_at_vietnam_midnight_and_uses_latest_revision",
            "tests/test_forecast_history.py::test_forecast_history_reconciles_signed_receipts_without_filling_missing_forecasts",
            "tests/test_forecast_variance.py::test_variance_is_opt_in_and_finance_only",
            "tests/test_forecast_variance.py::test_variance_closes_at_local_midnight_and_recomputes_overlapping_windows",
            "tests/test_forecast_trace.py::test_trace_is_finance_only_and_requires_a_closed_comparable_month",
            "tests/test_forecast_trace.py::test_trace_reconciles_signed_entries_and_zero_net_across_pages",
            "tests/test_forecast_trace.py::test_trace_rejects_stale_pages_even_if_late_entries_offset",
            "tests/test_order_trace.py::test_order_trace_requires_finance_and_campaign_scope",
            "tests/test_order_trace.py::test_order_trace_rolls_signed_movements_across_vietnam_months",
            "tests/test_order_trace.py::test_order_trace_rejects_wrong_month_and_stale_anchor_even_at_equal_net",
            "tests/test_order_reductions.py::test_order_reductions_require_finance_scope_and_closed_approved_month",
            "tests/test_order_reductions.py::test_order_reductions_rank_whole_month_net_with_ties_and_cancellation",
            "tests/test_order_reductions.py::test_order_reductions_reject_stale_snapshot_and_keep_empty_results",
            "tests/test_order_reductions.py::test_compare_monthly_adjustments_and_bind_both_periods",
            "tests/test_reduction_math.py::test_all_leaders_count_even_beyond_the_display_limit",
            "tests/test_reduction_math.py::test_random_signed_orders_match_independent_full_month_totals",
            "tests/test_reduction_math.py::test_ranking_refuses_ambiguous_or_impossible_sale_month",
            "tests/test_reduction_math.py::test_adjustments_keep_both_directions_when_they_cancel_out",
            "tests/test_reduction_math.py::test_compare_across_new_year_keeps_zero_and_ignores_unrelated_months",
            "tests/test_order_math.py::test_order_balances_keep_zero_and_skip_months_without_movement",
            "tests/test_order_math.py::test_receipt_can_be_beyond_the_first_page",
            "tests/test_order_math.py::test_bad_order_history_cannot_pass_on_an_intact_parent_month",
            "tests/test_trace_math.py::test_trace_keeps_a_running_balance_across_vietnam_midnight",
            "tests/test_trace_math.py::test_trace_version_tracks_scope_posting_order_and_the_opening_forecast",
            "tests/test_trace_math.py::test_trace_refuses_ambiguous_receipts_or_a_corrupt_approval",
            "tests/test_forecast_variance.py::test_variance_ignores_open_unapproved_and_absent_actuals",
            "tests/test_forecast_variance.py::test_variance_distinguishes_exact_zero_from_no_comparison",
            "tests/test_forecast_variance.py::test_variance_keeps_exact_signed_totals_and_latest_tie",
            "tests/test_history_math.py::test_window_is_newest_first_and_stops_at_the_first_supported_month",
            "tests/test_history_math.py::test_decision_keeps_actual_zero_and_does_not_leak_actor_or_receipt",
            "tests/test_history_math.py::test_invalid_receipt_cannot_masquerade_as_a_missing_forecast",
        ],
        "reason": "Đọc lại ở lượt 143: Đơn hàng của hai ngành (vật liệu tiêu âm và dịch vụ kiểm tra bơm) được xác nhận, hoàn tiền, sửa số và hủy qua API sandbox ở năm tháng khác nhau, rồi đọc lại bằng báo cáo theo tháng. Khoản hoàn lúc 17:30 UTC ngày 30/11 rơi vào tháng 12 theo giờ Việt Nam; tháng 10 (tháng bán) giữ nguyên số liệu và nêu khoản hoàn về sau, kể cả khi chỉ đọc riêng tháng 10; tháng 11 không đổi. Một khoản hoàn của hôm nay nằm ở tháng đang chạy và không bị coi là ghi muộn. Tổng ròng các tháng khớp doanh thu xác nhận mà sandbox báo. Với từng nhận định, phép thử cộng lại các biên nhận được dẫn và so với số tiền đã nêu, đồng thời kiểm tra câu giới hạn; tháng không có biên nhận trả về null. Gửi lại cùng mã yêu cầu chỉ tính một lần, revision cũ bị từ chối 409; khách hàng, khách hàng khác, tổ chức khác, biên tập viên và admin vừa bị hạ quyền đều nhận 404, người chưa đăng nhập nhận 401. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143. V2-W06 đối chiếu lần đóng cơ hội, tiền thiếu nguồn và hoàn khác tháng với mốc dựng lại đầu kỳ. V2-M06 kiểm chi phí phục vụ theo kỳ đóng phiếu và người duyệt độc lập. Kiểm cả hạn duyệt dự báo theo giờ Việt Nam, quyền truy cập, gửi lại lệnh và chênh lệch sau hoàn tiền. Lịch sử sáu tháng đối chiếu phiên bản cuối, kỳ bị từ chối, quá hạn, số ròng 0 và thiếu giao dịch. So tháng đã kết thúc, tách chênh lệch ròng và tổng trị tuyệt đối. Đối chiếu từng khoản, kiểm ghi muộn và dữ liệu thay đổi khi chuyển trang. Từ chứng từ đối chiếu lũy kế một đơn qua nhiều kỳ. Xếp đơn giảm ròng theo toàn tháng, kiểm cả đồng hạng. Tách số lần và số tiền hoàn, hủy, sửa tăng và sửa giảm. Đối chiếu hai tháng liền kề và kiểm cả hai phiên bản sổ. V2-R05 đối soát từng nhóm nguồn và tổng ròng 0. Quyền theo vai trò chỉ cho xem kết quả cơ hội và nhóm lý do.",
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
        "level": "có",
        "tests": [
            "tests/test_semantic_commercial.py::test_edited_asset_meaning",
            "tests/test_landing_render_output.py::test_isolated_english_page_escapes_editorial_markup",
            "tests/test_knowledge_scope_aliases.py::test_territory_aliases_conflict_and_audited_preference_preserves_original",
            "tests/test_localization.py::test_a_translation_with_another_locale_and_unit_is_handed_over_only_when_nothing_was_lost",
            "tests/test_localization.py::test_an_english_text_becomes_vietnamese_and_unstated_terms_are_confirmed",
            "tests/test_localization.py::test_who_may_translate_and_what_stops_a_stale_text",
            "tests/test_localization.py::test_an_editor_translates_from_open_sources_and_never_sees_the_restricted_translation",
            "tests/test_localization.py::test_a_price_stays_with_its_audience_and_a_rate_is_not_converted",
        ],
        "reason": "Đọc lại ở lượt 143: Một luồng qua API đi hết tín hiệu. Nội dung tiếng Việt đã được người khác duyệt được dịch sang en-US kèm đổi kg sang lb và m² sang sq ft; bản dịch đúng ở trạng thái «ready». 18 cách sửa sai (đổi số tiền, đổi tiền tệ, bỏ hoặc đổi đơn vị tính giá, mất hoặc đảo thuế, đảo tối thiểu/tối đa, sai số quy đổi, sai ngày, mất đối tượng, mất hoặc phủ định qualifier, thêm số lạ) đều bị nêu tên và bị từ chối bàn giao bằng 409. Chiều en-US sang vi-VN đi với một ngành khác (kiểm tra bơm). Phép thử thuần kiểm thêm việc hoán đổi giá giữa khách lẻ và khách sỉ, chuyển điều kiện thuế hoặc tối thiểu/tối đa sang con số khác, đổi loại đô la, lít thành gallon và mất «từ», «khoảng», «trở lên». Bàn giao cần quản trị viên khác người dịch, đúng digest, bản mới nhất, nội dung nguồn và brief còn hiệu lực. Lab ở lượt 143 bắt một lỗi SQLite không thấy (biên tập viên không gửi được bản dịch), đã sửa; nhánh PostgreSQL chạy đạt sau khi sửa.",
    },
    "AIO-01": {
        "level": "có",
        "tests": [
            "tests/test_dynamic_plan.py::test_canonical_identity_and_repeat_skill",
            "tests/test_dynamic_plan.py::test_reject_invalid",
            "tests/test_c3_clarification.py::test_v2_director_assignments_compile_for_each_approved_role",
            "tests/test_company_operations.py::test_director_repairs_are_error_specific",
            "tests/test_task_stop.py::test_a_goal_is_split_into_tasks_whose_stop_is_read_before_approval_and_shown_when_reached",
            "tests/test_task_stop.py::test_a_plan_without_stops_keeps_its_digest_and_stops_after_its_last_day",
            "tests/test_task_stop.py::test_a_plan_scheduled_from_its_time_of_use_may_stop_no_later_than_the_day_before_it",
            "tests/test_task_stop.py::test_a_stop_that_cannot_hold_is_refused_at_proposal_and_at_approval",
            "tests/test_task_stop.py::test_the_tasks_of_a_plan_are_read_by_the_approvers_of_its_campaign_only",
            "tests/test_task_stop.py::test_an_accepted_task_is_done_even_when_it_was_late_and_a_rejected_one_is_not",
        ],
        "reason": "Đọc lại ở lượt 143: Phép thử đi qua API với hai ngành (vật liệu tiêu âm, dịch vụ kiểm tra bơm): mục tiêu của chiến dịch được chia thành các việc, mỗi việc có người phụ trách, đầu vào (việc đứng trước và manifest đã ghim), đầu ra có tên gọi, tiêu chí và điều kiện dừng đọc được bằng câu. Điều kiện dừng nằm trong bản kế hoạch mà người duyệt ký theo digest; giới hạn sai bị từ chối khi đề xuất, trần công đã dùng hết bị từ chối khi duyệt. Khi ngày hạn hoặc ngày hiện tại vượt ngày cuối, hoặc công đã ghi chạm trần, việc chuyển sang trạng thái dừng kèm lý do. Kế hoạch không đặt giới hạn dùng ngày cuối của chính nó và không có khóa mới nào. Điều kiện dừng được báo khi đọc, chưa tự chặn công việc. bước đi qua API nằm trong một phép thử chỉ chạy trên PostgreSQL và chưa được chạy. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_webhooks.py::test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing",
            "tests/test_webhooks.py::test_only_the_owner_of_the_tenant_manages_endpoints_and_only_staff_read_them",
            "tests/test_webhooks.py::test_raw_sql_records_an_event_only_as_the_signed_receiver_and_one_effect_per_event",
            "tests/test_effect_preview.py::test_a_changed_target_or_a_withdrawn_right_stops_execution_until_a_new_preview",
            "tests/test_effect_preview.py::test_the_local_dispatcher_needs_a_new_preview_after_the_target_moved",
            "tests/test_effect_preview.py::test_preview_target_right_and_scope_on_restricted_postgres",
        ],
        "reason": "Đọc lại ở lượt 143: Cả hai vế của tín hiệu được đi qua API trên một bản nội dung đã qua QA, với hai ngành khác nhau (vật liệu tiêu âm và dịch vụ kiểm tra bơm). Đổi đích: xem trước trang web, chuyển sang mạng xã hội, lệnh chạy bị từ chối 409 cả trước và sau khi được cho phép lại; quay về đích cũ thì bản xem trước cũ vẫn không dùng được; bản xem trước mới cho chạy đúng nội dung đã xem. Sau khi đổi đích, người lên lịch và người đổi đích đều không tự cho phép được, và người cho phép phải nêu đúng digest của đích đang hiển thị. Thu hồi quyền: người cho phép bị hạ vai trò thì lệnh chạy dừng; được trả lại vai trò thì vẫn phải xem trước lại; người ký duyệt nội dung bị hạ vai trò thì lệnh chạy cũng dừng. Mỗi lần dừng, phép thử đối chiếu danh sách biên nhận, số lần chạy và đầu ra không đổi. Bộ điều phối cục bộ dừng khi đích đã đổi. Tác động luôn nằm trong sandbox (external_writes bằng 0). Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
    },
    "AIO-06": {
        "level": "có",
        "tests": [
            "tests/test_brand_kit.py::test_creative_files_require_the_original_grant_sqlite",
            "tests/test_brand_kit.py::test_creative_files_require_the_original_grant_postgres",
            "tests/test_strategy_runtime_handoff.py::test_signed_holds_and_withdrawn_source",
            "tests/test_mi03_manifest_access.py::test_editor_comparison_rechecks_access_before_reading_annotations",
            "tests/test_wf03_decision_candidate.py::test_real_scoped_manifest_and_withdrawn_source",
            "tests/test_knowledge_validity.py::test_expiry_during_preview_uses_current_db_clock_and_preserves_bytes",
        ],
        "reason": "Rút nguồn sau khi mint manifest và kiểm lại quyền lúc giao kết quả đều được khẳng định bằng mã trạng thái trên đường API và cơ sở dữ liệu thật.",
    },
    "AIO-07": {
        "level": "có",
        "tests": [
            "tests/test_client_reviewer_other_approvals.py::test_client_reviewer_cannot_decide_on_the_other_approval_paths",
            "tests/test_revision_evidence.py::test_title_only_revision_rejects_old_approval_and_rejection",
            "tests/test_review_lifecycle.py::test_exact_version_and_independent_rights",
            "tests/test_review_lifecycle.py::test_edit_requires_new_independent_qa_and_rejection_is_final",
            "tests/test_review_changes.py::test_edited_term_ends_the_old_approval_and_its_reviewer_reads_the_change",
            "tests/test_review_changes.py::test_only_the_reviewer_of_that_scope_and_the_agency_read_the_change",
            "tests/test_review_changes.py::test_the_comparison_starts_at_the_last_decision",
        ],
        "reason": "Đọc lại ở lượt 143: Cả hai vế được đi qua API trong một phép thử: khách duyệt phiên bản 1, biên tập sửa đặt cọc 30% thành 50%, agency không chia sẻ được khi chưa có QA độc lập mới (409), phiên bản 2 ở trạng thái chờ và không mang chữ duyệt nào, digest cũ dùng cho phiên bản 2 bị từ chối 409. Người duyệt đọc đúng một dòng đã đổi, trước và sau, với digest của hai phiên bản, rồi duyệt bằng digest mới. Phép thử thứ hai: người chỉ được bình luận, người duyệt của thương hiệu khác, khách khác cùng tenant, nhân viên chỉ đọc, tenant khác, người vừa bị rút quyền và người đã bị gỡ khỏi khách hàng đều nhận 404; chưa đăng nhập nhận 401. Phép thử thứ ba: mốc so sánh là quyết định gần nhất của đúng tài liệu đó (bỏ qua phiên bản bị hủy, không lấy tài liệu khác cùng chiến dịch); lưu lại y nguyên thì không có thay đổi nhưng vẫn phải quyết định lại. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_department_official_pilot.py::test_official_denominator_keeps_failure_rejection_missing_cost_and_exposure",
            "tests/test_department_official_pilot.py::test_original_bytes_first_grade_and_separate_revision",
            "tests/test_department_handoff_benchmark.py::test_sealed_control_and_matched_design",
            "tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract",
            "tests/test_evaluation_desk.py::test_an_evaluation_is_locked_graded_once_proven_by_its_red_cases_and_then_decided",
            "tests/test_evaluation_desk.py::test_a_red_case_that_is_not_graded_red_makes_the_evaluation_invalid",
            "tests/test_evaluation_desk.py::test_an_unscored_red_case_is_no_red_grade_and_an_unscored_text_stays_in_the_denominator",
            "tests/test_evaluation_desk.py::test_an_evaluation_without_its_red_cases_is_never_locked",
            "tests/test_evaluation_desk.py::test_the_first_return_counts_on_the_exact_locked_text",
            "tests/test_evaluation_desk.py::test_the_known_bad_cases_prove_the_one_person_who_graded_everything",
            "tests/test_evaluation_desk.py::test_a_writer_of_one_text_grades_and_decides_nothing_in_the_evaluation",
            "tests/test_evaluation_desk.py::test_author_grader_and_approver_are_three_people_and_an_open_evaluation_tells_nothing",
        ],
        "reason": "Đọc lại ở lượt 143: Trọn tín hiệu được đi qua API. Rubric, ngưỡng đạt và các ca được khóa dưới một digest trước lần chấm đầu. Mẫu số là mọi deliverable của chiến dịch lúc khóa, kể cả bài trượt, bài không chấm được và bản nháp chưa có nội dung cho khách. Mỗi ca chỉ nhận một lần trả kết quả, gắn với đúng digest của bản đã khóa; lần đầu được giữ. Mỗi tiêu chí phải có ít nhất một ca đỏ và ca đỏ không được dùng lại từ lần đánh giá trước. Một người chấm toàn bộ, nên ca đỏ chứng minh đúng người đã chấm các bài thật; ca đỏ được chấm đạt, không được chấm, hoặc trượt vì lý do khác làm lần đánh giá không hợp lệ và mọi quyết định bị từ chối 409. Quyết định thuộc một người duyệt không phải người lập, người viết bài hay người chấm, và không thể chấp nhận khi dưới ngưỡng đã khóa. Bốn phép thử liên kết cũ (kết quả đã niêm phong, chấm đúng byte gốc) không bị sửa và nên giữ trong danh sách. nhánh PostgreSQL chờ trưởng nhóm chạy. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_tool_broker.py::test_an_invocation_calls_only_the_approved_tools_of_its_role_and_every_call_is_recorded",
            "tests/test_tool_broker.py::test_the_address_of_another_tenant_or_invocation_is_refused_and_recorded_at_home",
            "tests/test_tool_broker.py::test_a_changed_withdrawn_or_expired_list_closes_its_invocations",
            "tests/test_tool_broker.py::test_a_workflow_contract_still_takes_no_tool",
        ],
        "reason": "Đọc lại ở lượt 144. Vế «chỉ công cụ trong danh mục được phép của vai trò được gọi và lần gọi được ghi nhận»: phép thử mở một lần gọi của một vai trò, gọi các công cụ chỉ đọc do người thứ hai duyệt, rồi đọc nhật ký có vai trò, mã băm tham số và mã băm kết quả. Vế «công cụ ngoài danh mục bị từ chối»: công cụ lạ, công cụ chưa duyệt, chiến dịch khác, tenant khác, danh sách đã đổi hoặc hết hạn đều bị từ chối và được ghi. Lần gọi có công cụ là phiên của trợ lý bên ngoài do người mở; hợp đồng của worker trong sản phẩm vẫn giữ `tools: []` và một phép thử khẳng định registry từ chối hợp đồng có công cụ.",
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
        "level": "có",
        "tests": [
            "tests/test_brief_knowledge.py::test_internal_brief_pins_selected_revisions_without_importing_source_data",
            "tests/test_strategy_runtime_handoff.py::test_runtime_edits_qualified_decisions_and_recipient",
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_business_knowledge.py::test_scope_and_idempotent_revision",
            "tests/test_knowledge_authorize_scope.py::test_snapshot_of_another_scope_cannot_be_authorized_here",
            "tests/test_run144_together.py::test_a_later_invocation_gets_what_an_earlier_campaign_taught",
            "tests/test_brand_memory.py::test_a_lesson_crosses_campaigns_and_leaves_use_when_corrected",
            "tests/test_brand_memory.py::test_a_lesson_falls_with_its_source",
            "tests/test_brand_memory.py::test_time_alone_ends_a_lesson",
            "tests/test_brand_memory.py::test_no_other_customer_brand_or_tenant_reads_or_uses_it",
        ],
        "reason": "Đọc lại ở lượt 144. Vế «lần gọi sau nhận lại điều đã ghi từ một lần gọi hoặc phiên khác»: điều học ở chiến dịch trước, sau khi người thứ hai duyệt, được đưa lại cho người mở chiến dịch sau của cùng thương hiệu và cho lần gọi AI sau qua công cụ `brand_memory`, kèm nguồn, lý do và hạn dùng. Vế cô lập và mất hiệu lực: khách, thương hiệu và tenant khác không đọc được; điều bị sửa, bị thôi dùng, hết hạn hoặc mất nguồn thì không còn được đưa ra. Worker trong sản phẩm chưa tự đọc trí nhớ này.",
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
        "level": "có",
        "tests": [
            "tests/test_c3_skill_library.py::test_each_versioned_skill_executes_its_own_output_contract",
            "tests/test_workforce.py::test_brief_worker_and_approved_asset",
            "tests/test_c3_internal_worker.py::test_postgres_internal_task_to_editable_draft",
            "tests/test_model_instruction_authority.py::test_instruction_in_model_reply_changes_no_role_scope_budget_or_approval",
            "tests/test_dynamic_execution.py::test_invalid_planner_is_metered_without_specialist_work",
            "tests/test_system_guards.py::test_an_unusable_reply_is_refused_and_its_usage_is_kept",
            "tests/test_system_guards.py::test_runaway_nesting_is_refused_and_unusual_valid_text_is_not",
            "tests/test_system_guards.py::test_the_pool_worker_reports_an_unusable_reply_instead_of_stopping",
            "tests/test_system_guards.py::test_a_run_with_unusable_replies_fails_closed_through_the_worker_process",
            "tests/test_system_guards.py::test_html_in_a_reply_stays_text_in_the_draft_and_on_the_landing_page",
            "tests/test_system_guards.py::test_the_screens_put_model_text_into_the_page_as_text",
        ],
        "reason": "Đọc lại ở lượt 143: một máy chủ HTTP loopback đóng vai điểm cuối mô hình, nên chính mã nhận thật đọc câu trả lời, không gọi mô hình nào. Câu trả lời rỗng, bị cắt, sai cú pháp, có chữ thừa, bọc trong khối mã hoặc trong trang HTML đều bị từ chối với mã provider_or_format và vẫn giữ số token đã dùng; nửa cặp surrogate, NUL (kể cả sau dấu gạch chéo ngược), NaN và Infinity cũng vậy, còn lồng quá sâu bị từ chối nhưng không giữ được số token. Qua tiến trình worker thật, ba câu trả lời hỏng liên tiếp làm lượt chạy dừng ở «failed», không có checkpoint hay tài liệu nào; hàm gọi mô hình của worker pool cũng trả lỗi thay vì dừng. HTML trong trường chữ được giữ nguyên là chữ: API trả application/json, hàm dựng trang đích cho ra đúng bộ thẻ như khi nhập chữ thường ở cả bốn kiểu dựng; phép thử đọc mã màn hình khẳng định chỉ app.js và knowledge.js dựng HTML, và mọi khung hiện trang đích đều có sandbox, không có quyền cùng nguồn. Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_support_desk.py::test_every_staff_write_leaves_one_audit_event_and_a_client_write_leaves_none",
            "tests/test_billing_payments.py::test_the_note_of_a_refund_decision_is_kept_with_the_refund",
            "tests/test_support_desk.py::test_the_audit_listing_of_a_tenant_holds_the_events_of_that_tenant_only",
            "tests/test_support_desk.py::test_at_the_database_the_owner_of_another_tenant_reads_no_audit_event_of_this_tenant",
            "tests/test_error_response_hygiene.py::test_audit_listing_holds_no_event_or_secret_of_another_tenant",
            "tests/test_system_guards.py::test_an_audit_event_has_a_time_and_nobody_changes_or_deletes_it",
            "tests/test_system_guards.py::test_every_route_of_the_audit_log_only_reads",
            "tests/test_system_guards.py::test_an_existing_sqlite_file_gets_the_protection_at_the_next_start",
        ],
        "reason": "Đọc lại ở lượt 143: sự kiện sinh từ thao tác thật qua API có thời điểm UTC kèm độ lệch, nằm giữa trước và sau thao tác; mọi cách UPDATE, DELETE, ghi đè theo id hoặc theo số dòng được thử (SQL lẫn ORM) đều bị cơ sở dữ liệu từ chối, PUT/PATCH/DELETE/POST trả 404 hoặc 405, danh sách sau đó không đổi mà vẫn nhận sự kiện mới. Chủ và quản trị viên đọc được; tenant khác, khách hàng và biên tập viên nhận 404. Trên PostgreSQL, việc cấm dựa vào quyền SELECT, INSERT của amc_runtime (migration 002). Nhánh PostgreSQL chạy đạt trên lab ở lượt 143.",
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
        "level": "có",
        "tests": [
            "tests/test_adapter_fingerprint.py::test_changed_runtime_with_same_legacy_digest_yields",
            "tests/test_adapter_rollout.py::test_mid_run_adapter_rollout",
            "tests/test_product_guide_runtime.py::test_director_routes_to_one_bound_specialist_without_inference",
            "tests/test_adapter_fingerprint.py::test_missing_runtime_approval_stops_worker_before_readiness",
            "tests/test_adapter_fingerprint.py::test_fingerprint_is_approved_per_adapter",
            "tests/test_adapter_fingerprint.py::test_token_limit_change_cannot_claim_partly_completed_run",
            "tests/test_model_routing.py::test_the_transport_opens_no_connection_to_an_address_that_is_not_loopback",
            "tests/test_model_routing.py::test_neither_a_redirect_nor_a_proxy_moves_a_request_to_another_address",
            "tests/test_model_routing.py::test_an_outage_makes_the_run_wait_without_using_an_attempt_and_it_goes_on_when_the_model_is_back",
            "tests/test_model_routing.py::test_the_approved_template_path_finishes_the_draft_and_every_reader_sees_the_label",
            "tests/test_model_routing.py::test_only_an_approver_of_the_brand_decides_and_only_on_what_was_read",
        ],
        "reason": "Đọc lại ở lượt 144. Vế «mô hình không ghim, trọng số khác hoặc địa chỉ không phải loopback bị từ chối»: các phép thử fingerprint có từ trước, cộng phép thử đường truyền (địa chỉ khác, chuyển hướng, proxy và nhà cung cấp trả phí đều không được mở kết nối). Vế «dự phòng khi mô hình không có»: việc chờ mà không mất lượt, hoặc đi đường soạn theo mẫu khi người duyệt của thương hiệu đã cho phép, và người đọc thấy nhãn cùng lý do. Tên container của Compose là ngoại lệ do người vận hành khai báo; việc chạy trong pool chỉ chờ, chưa có đường theo mẫu.",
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
