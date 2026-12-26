"""AMC · Ma trận 24 workflow cha: đầu ra và phép kiểm kế tiếp × phép thử đã đọc × mức thật. Hạng mục `AD-12` của sổ điều hành.

Công cụ chỉ đọc, sinh khối có dấu của `docs/AMC-WORKFLOW-MATRIX.md`, theo cách của `scripts/acceptance_matrix.py`. Nguồn là bảng
«24 workflow từ trigger tới người nhận» của `docs/AMC-WORK-BREAKDOWN.md`; cột cuối của bảng (câu đầu là đầu ra, phần còn lại là phép
kiểm kế tiếp) được giữ nguyên văn.

Mức không ghi tay mà suy ra từ liên kết: «có» khi đầu ra và phép kiểm đều có phép thử đã đọc đi qua và ô «còn thiếu» trống;
«một phần» khi có phép thử nhưng còn thiếu; «chưa có» khi không có phép thử nào. Mỗi liên kết phải là một hàm phép thử có thật.
`beyond` nói bước nào của trình tự nằm ngoài các phép thử, nên «có» không đọc nhầm thành «chạy với khách thật».

Dùng (từ gốc của repo):
  python scripts/workflow_matrix.py --check    mã 0 khi khối trong tệp bằng khối mới sinh; không ghi gì
  python scripts/workflow_matrix.py --write    thay khối đứng giữa hai dấu
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.acceptance_matrix import CHARTER, cell, collected_tests, table_rows_after, text_of  # noqa: E402

DOCUMENT = "docs/AMC-WORKFLOW-MATRIX.md"
BEGIN, END = "<!-- BEGIN AMC GENERATED WORKFLOW MATRIX -->", "<!-- END AMC GENERATED WORKFLOW MATRIX -->"
HEADING = "## 24 workflow từ trigger tới người nhận"
HEAD = "| Workflow | Điều kiện bắt đầu | Trình tự nghiệp vụ theo catalog | Đầu ra và phép kiểm kế tiếp |"
LEVELS = ("có", "một phần", "chưa có")


def link(output, check, missing, beyond):
    def nodes(text):
        return ["tests/test_" + node.replace("::", ".py::test_") for node in text.split()]
    return {"output": nodes(output), "check": nodes(check), "missing": missing, "beyond": beyond}


# «đã đọc»: file::function, without the prefixes tests/test_ and test_. Read the body of a test before it is written here.
READ_LINKS = {
    "WF-01": link(
        "commercial::only_this_tenant_and_this_client_see_change_or_sign_a_statement_of_work",
        "commercial::a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision campaign_operations::scoped_rfq_pipeline_idempotency_and_commission_identity",
        "Lead chỉ chống trùng theo cùng một mã yêu cầu; hai form khác mã của cùng một người vẫn thành hai lead.",
        "Chuỗi lead → SOW → onboarding chưa là một bản ghi nối liền."),
    "WF-02": link(
        "campaign_planner::plan_is_revision_scoped_and_commissions_only_current_approved_inputs",
        "knowledge_authority_race::withdrawal_and_authorization_have_one_serial_order influence::the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over",
        "Rút nguồn thì dừng, nhưng nguồn là câu chữ: Brand Kit chưa có ảnh kèm quyền dùng thu hồi được khi editor đang mở nháp.",
        "Bảng hỏi, tải tệp và trích xuất tệp của khách."),
    "WF-03": link(
        "icp_profile::profile_shows_two_explanations_side_by_side_and_a_withdrawn_source_closes_its_part_until_someone_decides",
        "icp_profile::profile_shows_two_explanations_side_by_side_and_a_withdrawn_source_closes_its_part_until_someone_decides "
        "icp_profile::a_new_revision_names_the_questions_it_closes_and_replaces_the_old_basis",
        "",
        "Tự lấy nguồn từ web."),
    "WF-04": link(
        "strategy_study::same_task_two_arms strategy_study::corrected_record_and_buyer_change_the_strategy_without_changing_decoder",
        "campaign_commission::conflicting_commissions_require_new_approved_inputs strategy_workpaper::negative_or_non_authoritative_metric_cannot_activate_measurement",
        "Chưa có bản strategy theo quý; kế hoạch chiến dịch không có primary KPI vẫn được duyệt.",
        "Kịch bản ngân sách theo quý."),
    "WF-05": link(
        "rival_prices::the_battlecard_compares_in_one_unit_and_a_changed_unit_or_factor_ends_the_approval "
        "gtm_battlecard::two_approved_positionings_are_compared_by_need_and_the_battlecard_quotes_approved_sentences "
        "gtm_battlecard::the_comparison_reads_whole_terms_of_the_approved_brief_and_never_fills_an_open_need",
        "rival_prices::the_battlecard_compares_in_one_unit_and_a_changed_unit_or_factor_ends_the_approval "
        "rival_prices::two_boxes_are_one_unit_only_after_their_contents_were_compared_and_approved "
        "rival_prices::clinic_visits_in_a_package_keep_the_exact_price_and_old_quotes_are_flagged",
        "",
        "Theo dõi sau ra mắt; tự lấy giá từ trang của đối thủ; quy đổi tỷ giá."),
    "WF-06": link(
        "work_order_delay::a_late_input_moves_the_work_that_depends_on_it_in_a_plan_scheduled_from_its_time_of_use "
        "campaign_backward_schedule::a_package_without_an_owner_or_a_withdrawn_source_stops_the_plan",
        "storyboard_brief::same_rfq_different_brief_and_tampered_predecessor",
        "Hai brief khác nhau cho hai kết quả khác nhau ở storyboard; chưa có phép thử hai brief trùng tên ở hai run của kế hoạch chiến dịch.",
        "Kế hoạch đăng thật."),
    "WF-07": link(
        "content_pack_outputs::department_pack_for_approved_study_case channel_editions::channel_edition_sqlite",
        "c3_content_gate::content_contradictions_through_api c3_content_gate::qualified_resolution_is_scoped_to_a_save_and_rechecked_at_share",
        "Mất qualifier bị chặn duyệt ở bản nội dung gốc; chưa có phép thử bỏ qualifier riêng trong bản SEO của kênh.",
        "Lịch chỉ có ngày của từng gói, không đặt giờ lên kênh thật."),
    "WF-08": link(
        "production_studios::scoped_production video_storyboard::queued_storyboard_and_revised_qa",
        "video_storyboard::queued_storyboard_and_revised_qa storyboard_editions::offline_hook_experiment_and_editor_handoff "
        "storyboard_editions::equivalence_checks_cover_additional_fields_and_split_declaration_order",
        "", "Hình do bộ dựng tất định vẽ, không phải ảnh sản phẩm hay video quay thật; phần storyboard chỉ chạy trên PostgreSQL."),
    "WF-09": link(
        "campaign_lab::slot_requires_qa_scoped_approval_schedule_and_is_idempotent "
        "effect_preview::a_changed_target_or_a_withdrawn_right_stops_execution_until_a_new_preview",
        "effect_preview::a_changed_target_or_a_withdrawn_right_stops_execution_until_a_new_preview campaign_operations::paid_reservation_stale_approval_and_retry_limits",
        "", "Phiếu thuộc sandbox: không kênh thật nào được nối, không có mã bài đăng từ xa để đối chiếu."),
    "WF-10": link(
        "reply_drafts::an_objection_gets_a_draft_that_another_person_approves_and_that_is_never_sent",
        "reply_drafts::a_complaint_is_answered_only_by_the_owner_who_accepted_it "
        "community_desk::permitted_comments_are_classified_and_a_complaint_gets_an_owner_who_accepts_it",
        "", "Người viết nháp, không phải mô hình; bản đã duyệt do người tự đăng, hệ thống không gửi."),
    "WF-11": link(
        "", "page_structured_data::a_matching_page_is_compared_per_sku_with_variants_apart_from_components "
        "page_structured_data::every_mismatch_is_listed_with_both_values page_structured_data::a_component_is_never_taken_for_a_variant_nor_the_reverse",
        "Có danh sách chỗ lệch của trang; chưa có đề xuất sửa gắn URL đi qua duyệt.",
        "Tự đọc website và ghi vào CMS."),
    "WF-12": link(
        "spend_lock::no_action_spends_before_its_forecast_cap_and_owner_are_locked",
        "effect_preview::a_changed_target_or_a_withdrawn_right_stops_execution_until_a_new_preview",
        "Đổi đích thì dừng trước khi ghi, nhưng dữ liệu chưa có khái niệm ad account để kiểm sai tài khoản.",
        "Gọi API quảng cáo thật."),
    "WF-13": link(
        "production_studios::scoped_production",
        "landing_mobile::the_phone_check_precedes_the_approval_and_the_form_keeps_its_errors_consent_and_event",
        "", "A/B test và bước tối ưu; trang chỉ mở trong lab."),
    "WF-14": link(
        "contact_sequences::a_person_who_opts_out_between_two_steps_is_left_out_of_the_next_one contact_sequences::a_step_waits_for_its_day_and_wrong_input_is_refused",
        "contact_sequences::a_person_who_opts_out_between_two_steps_is_left_out_of_the_next_one "
        "contact_sequences::consent_holds_for_its_purpose_and_channel_and_an_older_one_does_not_undo_an_opt_out "
        "contact_sequences::a_new_consent_does_not_bring_a_person_back_into_a_running_sequence "
        "contact_sequences::an_opt_out_during_a_sequence_holds_for_that_sequence_even_when_the_person_agrees_again "
        "contact_sequences::a_later_step_runs_on_its_day_and_leaves_out_who_left_while_it_waited",
        "", "Liên hệ là mã tổng hợp; không gửi thật nên không đo được tỷ lệ tới nơi; opt-out do nhân viên ghi."),
    "WF-15": link(
        "influence::the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over "
        "influence_execution::an_event_task_is_overdue_only_as_read_and_the_client_only_reads",
        "influence_execution::a_draft_is_marked_checked_only_after_a_check_finds_its_current_revision_within_scope "
        "influence_execution::the_client_decides_on_the_shortlist_and_staff_record_what_happened",
        "", "Liên hệ KOL và ký hợp đồng diễn ra ngoài hệ thống."),
    "WF-16": link(
        "case_split::cases_and_pieces_become_a_quantity_per_sku_and_an_unstated_figure_goes_to_catalog "
        "run143_together::the_set_on_the_page_and_the_case_that_is_split_are_one_catalog_record",
        "case_split::cases_and_pieces_become_a_quantity_per_sku_and_an_unstated_figure_goes_to_catalog",
        "", "Tồn kho thật, kế hoạch khuyến mãi và đăng lên sàn."),
    "WF-17": link(
        "figure_snapshots::a_file_is_kept_unchanged_counted_once_and_corrected_by_a_new_revision "
        "figure_snapshots::exports_of_ai_answers_have_a_ready_column_map",
        "figure_snapshots::events_and_snapshot_are_reconciled_by_id_time_zone_and_revision "
        "figure_snapshots::a_file_is_kept_unchanged_counted_once_and_corrected_by_a_new_revision "
        "webhooks::a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing",
        "",
        "Lấy số liệu theo lịch hoặc qua API từ nền tảng thật; hiện chỉ có tệp CSV do người nhập và sự kiện webhook có chữ ký."),
    "WF-18": link(
        "weekly_report::a_customer_gets_one_weekly_report_that_is_approved_shared_and_revised_after_a_late_correction "
        "weekly_report::visits_are_counted_by_the_week_they_were_asked_for_and_carry_no_money "
        "weekly_report::work_past_its_day_at_the_end_of_the_week_is_an_exception",
        "weekly_report::a_customer_gets_one_weekly_report_that_is_approved_shared_and_revised_after_a_late_correction "
        "weekly_report::visits_are_counted_by_the_week_they_were_asked_for_and_carry_no_money "
        "weekly_report::work_past_its_day_at_the_end_of_the_week_is_an_exception",
        "",
        "Xuất tệp PDF ngoài chức năng in của trình duyệt; gộp nhiều chiến dịch của một khách vào một trang; lấy số từ tài khoản quảng cáo hoặc tệp số liệu đã nhập; gửi email báo cáo; tự lập báo cáo khi tuần kết thúc."),
    "WF-19": link(
        "optimization_scope::new_service_plan_uses_signed_denominator_cohort_even_with_secondary_rfq_or_old_no_show",
        "wf03_shadow::counter_fails_closed measurement_integrity::frozen_holdout_rejects_denominator_window_attribution_and_duplicates",
        "Đổi qualifier thì phiếu nghiên cứu giữ HOLD; chưa có phép thử cùng kiểu trên chính khuyến nghị tối ưu.",
        "Mô phỏng và đo lại sau khi áp dụng."),
    "WF-20": link(
        "sales_journey_reliability::scoped_rfq_from_marketing_to_sales_acceptance campaign_operations::scoped_rfq_pipeline_idempotency_and_commission_identity",
        "sales_journey_reliability::scoped_rfq_from_marketing_to_sales_acceptance business_intake::consultation_referral_requires_buyer_permission_and_campaign_grant",
        "", "Đẩy sang CRM bên ngoài; bước rút RFQ chỉ chạy trên PostgreSQL."),
    "WF-21": link(
        "review_changes::edited_term_ends_the_old_approval_and_its_reviewer_reads_the_change review_lifecycle::exact_version_and_independent_rights",
        "client_decision_scope::client_reviewer_cannot_decide_for_another_client review_changes::only_the_reviewer_of_that_scope_and_the_agency_read_the_change",
        "", "Tính phí của lần sửa nối tự động vào SOW."),
    "WF-22": link(
        "support_desk::an_incident_gets_an_owner_sla_and_confirmed_recovery_before_it_is_resolved",
        "sandbox_storage_contract::file_retires_v1_and_preserves_pre_cutover_backup",
        "Bản sao lưu giữ nguyên, nhưng chưa có bước nào trả BLOCKED khi journal thiếu đủ scope sau recovery point.",
        "Cảnh báo tự động ra ngoài và báo cáo hậu kiểm."),
    "WF-23": link(
        "weekly_handover::late_work_and_rework_are_handed_to_a_person_with_a_new_day_who_accepts",
        "weekly_handover::late_work_and_rework_are_handed_to_a_person_with_a_new_day_who_accepts weekly_handover::the_receiver_the_day_and_the_week_are_checked "
        "weekly_handover::work_nobody_reported_late_is_on_the_list_once_its_day_has_passed "
        "weekly_handover::a_unit_past_its_day_is_late_until_the_customer_side_accepted_it",
        "", "Tình trạng hóa đơn và chi so với kế hoạch đọc ở màn khác; phiếu lập khi người duyệt yêu cầu, không chạy theo lịch."),
    "WF-24": link(
        "billing_callbacks::a_signed_callback_books_the_payment_and_the_refund_once_and_the_books_reconcile "
        "billing_callbacks::a_refund_recorded_by_hand_without_a_callback_is_named_until_the_provider_confirms_it",
        "billing_callbacks::a_signed_callback_books_the_payment_and_the_refund_once_and_the_books_reconcile "
        "billing_callbacks::every_callback_that_does_not_fit_is_booked_nowhere_and_waits_with_its_reason "
        "billing_callbacks::one_refund_of_the_provider_is_recorded_once_whatever_payment_a_callback_names",
        "",
        "Cổng thanh toán thật và tiền thật; việc ghi sổ tự động không cần người bấm; báo về thu thất bại và trả một phần."),
}


def workflows():
    """The 24 rows of the charter table: id, name, output (first sentence of the last cell) and next check (the rest of it)."""
    lines = text_of(CHARTER).split("\n")
    start = next(n for n, line in enumerate(lines) if line.strip() == HEADING)
    out = []
    for row in table_rows_after(lines, next(n for n in range(start, start + 12) if lines[n].startswith(HEAD)), HEAD):
        code, _, name = row[0].partition(" ")
        output, dot, check = row[3].partition(". ")
        out.append({"id": code, "name": name, "output": output + dot.strip(), "check": check})
    return out


def level_of(entry):
    if not entry["output"] and not entry["check"]:
        return "chưa có"
    return "có" if entry["output"] and entry["check"] and not entry["missing"] else "một phần"


def defined(files):
    """Every test function of the collected files as path::name -> whether it runs on PostgreSQL only, by its marks."""
    found = {}
    for path in files:
        for match in re.finditer(r"^((?:@.*\n(?:[ \t)].*\n)*)*)def (test_\w+)\(", text_of(path), re.M):
            found[f"{path}::{match[2]}"] = bool(re.search(r'^@PG\b|"api", \["postgres"\]', match[1], re.M))
    return found


def check_links(links=None, files=None):
    """Every workflow has one entry, every node is a test function of a collected file, and an entry that is not «có» says why."""
    links, tests = READ_LINKS if links is None else links, defined(collected_tests() if files is None else files)
    problems = [f"{code}: one entry per workflow of the charter" for code in sorted({f["id"] for f in workflows()} ^ set(links))]
    for code, entry in links.items():
        problems += [f"{code}: {node} is not a collected test" for node in entry["output"] + entry["check"] if node not in tests]
        if level_of(entry) != "có" and not entry["missing"]:
            problems.append(f"{code}: a row below «có» says what is missing")
        if not entry["beyond"]:
            problems.append(f"{code}: say which steps lie beyond the tests")
    if problems:
        raise ValueError("workflow links:\n  " + "\n  ".join(problems))
    return tests


def render():
    tests, flows = check_links(), workflows()

    def shown(nodes):
        return "<br>".join(node + (" (chỉ PostgreSQL)" if tests[node] else "") for node in nodes) or "—"

    levels = [level_of(READ_LINKS[f["id"]]) for f in flows]
    out = [f"Nguồn: bảng «{HEADING[3:]}» của `{CHARTER}`. Mức của {len(flows)} workflow: " + ", ".join(f"{level} {levels.count(level)}" for level in LEVELS) + ".", "",
           "| Workflow | Đầu ra (nguyên văn) | Phép thử đi qua đầu ra | Phép kiểm kế tiếp (nguyên văn) | Phép thử đi qua phép kiểm | Mức | Còn thiếu để lên «có» | Bước ngoài phép thử |",
           "|---|---|---|---|---|---|---|---|"]
    for flow, level in zip(flows, levels):
        entry = READ_LINKS[flow["id"]]
        out.append("| " + " | ".join([f"{flow['id']} {cell(flow['name'])}", cell(flow["output"]), shown(entry["output"]), cell(flow["check"]), shown(entry["check"]),
                                      level, cell(entry["missing"]), cell(entry["beyond"])]) + " |")
    return out


def _marks(document):
    lines = document.split("\n")
    begins, ends = ([n for n, line in enumerate(lines) if line.strip() == mark] for mark in (BEGIN, END))
    assert len(begins) == 1 and len(ends) == 1 and begins[0] < ends[0], f"{DOCUMENT} must hold the two markers once, in order"
    return lines, begins[0], ends[0]


def committed_block(document):
    lines, begin, end = _marks(document)
    return "\n".join(lines[begin + 1:end]) + "\n"


def main(argv):
    if argv == ["--check"]:
        same = committed_block(text_of(DOCUMENT)) == "\n".join(render()) + "\n"
        print(f"workflow matrix: the block of {DOCUMENT} " + ("is the rendered block" if same else "DIFFERS from the rendered block (run --write)"))
        return 0 if same else 1
    if argv == ["--write"]:
        lines, begin, end = _marks(text_of(DOCUMENT))
        (ROOT / DOCUMENT).write_text("\n".join(lines[:begin + 1] + render() + lines[end:]), encoding="utf-8", newline="\n")
        print(f"workflow matrix: block of {DOCUMENT} written")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
