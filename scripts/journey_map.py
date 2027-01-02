"""AMC · Bản đồ 10 hành trình của phần G: mục tiêu → workflow, module → năm ca đã thử → người tiếp quản → mức L → còn thiếu. Hạng mục `AD-31`.

Theo cách của `scripts/workflow_matrix.py`: chỉ đọc tệp, sinh khối có dấu của `docs/AMC-JOURNEY-MAP.md`. Câu mục tiêu lấy nguyên văn từ
phần G của `docs/AMC-MASTER-INSTRUCTIONS.md`.

Mức không ghi tay, theo cùng biên nhận và cùng quy tắc với `scripts/release_readiness.py`. L1: có phép thử liên kết chưa đạt trong biên
nhận, hoặc một phần của câu mục tiêu chưa được trả lời. L2: mọi phép thử liên kết đều đạt. L3: như L2, ca nào cũng có phép thử thật sự chạy trên PostgreSQL, và không bước nào thiếu màn hình.
«Không có màn hình» là kết quả tìm đường dẫn của bước đó trong `app/static`, nên tự hết khi có màn hình.

Dùng (từ gốc của repo):
  python scripts/journey_map.py --check    mã 0 khi khối trong tệp bằng khối mới sinh; không ghi gì
  python scripts/journey_map.py --write    thay khối đứng giữa hai dấu; chạy lại sau khi biên nhận đổi
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.acceptance_matrix import INSTRUCTIONS, cell, collected_tests, modules, text_of  # noqa: E402
from scripts.workflow_matrix import defined, workflows  # noqa: E402

DOCUMENT = "docs/AMC-JOURNEY-MAP.md"
RECEIPTS = "docs/evaluation/release-readiness/receipts.json"
BEGIN, END = "<!-- BEGIN AMC GENERATED JOURNEY MAP -->", "<!-- END AMC GENERATED JOURNEY MAP -->"
CASES = ("thành công", "thất bại", "thiếu dữ liệu", "thiếu quyền", "người tiếp quản")


def journey(flows, parts, steps, receiver, gap, *cases):
    def nodes(text):
        return ["tests/test_" + node.replace("::", ".py::test_") for node in text.split()]
    return {"workflows": flows.split(), "modules": parts.split(), "steps": steps, "receiver": receiver, "gap": gap,
            "cases": dict(zip(CASES, map(nodes, cases), strict=True)), "unanswered": ""}


# Phần của chính câu mục tiêu mà sản phẩm chưa trả lời. Còn dòng ở đây thì hành trình dừng ở L1, dù mọi phép thử đều đạt.
UNANSWERED = {
    "J03": "Sản phẩm cho biết phương án nào tốt hơn, chưa chỉ ra vì sao quảng cáo kém.",
    "J06": "Sản phẩm giúp đưa nội dung sang ngôn ngữ khác, chưa giúp chọn thị trường nào để mở rộng.",
}

TRADES = "trade_journeys::a_company_of_any_trade_goes_from_its_goal_to_a_result_in_its_own_words"
QUESTIONS = "discovery_brief::no_plan_is_approved_against_a_returned_brief_or_after_its_time_of_use"
MONTH = "owner_overview::the_owner_sees_money_work_customers_revenue_risks_and_decisions_of_a_month_on_one_screen"
# Bước → đường dẫn của API. Đọc thân phép thử trước khi ghi vào đây.
JOURNEYS = {
    "J01": journey(
        "WF-05 WF-06 WF-02", "MKT-04 MKT-06 AGY-02",
        {"trả lời câu hỏi đầu vào": "/discovery", "lập và duyệt kế hoạch": "/plans", "so sánh hai định vị": "/battlecards"},
        "Nhân viên Sales đọc bảng so sánh đã duyệt",
        "Chưa theo dõi sau ngày ra mắt.",
        "gtm_battlecard::two_approved_positionings_are_compared_by_need_and_the_battlecard_quotes_approved_sentences "
        "campaign_backward_schedule::a_plan_is_scheduled_backward_from_its_time_of_use_and_stops_when_time_is_short",
        "campaign_backward_schedule::a_package_without_an_owner_or_a_withdrawn_source_stops_the_plan", QUESTIONS,
        "gtm_battlecard::only_another_approver_approves_and_a_draft_of_another_or_withdrawn_source_cannot_be_paired",
        "gtm_battlecard::two_approved_positionings_are_compared_by_need_and_the_battlecard_quotes_approved_sentences"),
    "J02": journey(
        "WF-01 WF-13 WF-20", "AGY-01 MKT-12 MKT-13",
        {"gộp biểu mẫu thành khách tiềm năng": "/leads", "giao và nhận yêu cầu": "/business-desk"},
        "Nhân viên Sales được giao, nhận việc trước hạn phản hồi",
        "Trong phép thử bốn ngành, phòng khám nhận lịch hẹn, phần mềm và xưởng mứt nhận yêu cầu báo giá. Tiệm áo bán mua ngay thì bị từ chối yêu cầu và "
        "chỉ đọc số đơn từ tệp CSV. Chưa nối CRM ngoài.",
        TRADES + " lead_desk::two_forms_become_one_lead_and_the_chain_to_onboarding_is_one_record",
        "rfq_coordination::manual_coordination_tracks_deadline_ownership_and_grant_loss",
        "rfq_coordination::manual_intake_requires_permission_and_complete_details_before_routing",
        "lead_desk::people_without_the_right_see_no_contact_and_cannot_record_one",
        "rfq_coordination::manual_coordination_tracks_deadline_ownership_and_grant_loss"),
    "J03": journey(
        "WF-17 WF-19 WF-12", "MKT-10 MKT-16 MKT-17 MKT-19",
        {"nhập tệp số liệu": "/figures", "đặt câu hỏi và đọc kết luận": "/optimization-questions"},
        "Người duyệt thứ hai nhận đề xuất",
        "Chưa đọc tài khoản quảng cáo thật.",
        "optimization_questions::a_recommendation_waits_for_its_planned_day_and_visitors_and_a_second_person_accepts_it",
        "optimization_questions::the_other_answers_also_come_from_counted_visitors",
        "optimization_questions::too_few_visitors_hold_and_an_easier_question_starts_over_as_one_that_cannot_be_compared "
        "figure_snapshots::what_the_file_leaves_open_is_asked_and_never_guessed",
        "optimization_questions::only_approvers_of_this_customer_reach_the_questions",
        "optimization_questions::a_recommendation_waits_for_its_planned_day_and_visitors_and_a_second_person_accepts_it"),
    "J04": journey(
        "WF-02 WF-07 WF-10 WF-15", "MKT-03 MKT-07 MKT-09 MKT-14",
        {"người đó duyệt ảnh, nhận định và lời nói": "/influence/briefs", "trả lời bình luận và khiếu nại": "/community",
         "trả lời câu hỏi đầu vào": "/discovery"},
        "Chính người đó duyệt nội dung về mình; khiếu nại có người phụ trách nhận",
        "Hệ thống không tự đối chiếu nội dung chiến dịch với những gì người đó đã duyệt về mình. Chưa có hồ sơ riêng cho một người (tiểu sử, giọng nói, chủ đề). Sản phẩm coi người đó như một khách hàng có thương hiệu.",
        "personal_brand_journey::an_expert_approves_the_introduction_and_the_campaign_leads_to_a_booked_session",
        "personal_brand_journey::a_changed_claim_about_the_person_and_a_boast_without_a_fact_stop",
        "personal_brand_journey::an_introduction_with_nothing_or_something_unapproved_is_not_handed_over",
        "personal_brand_journey::nobody_speaks_for_the_person",
        "personal_brand_journey::a_complaint_about_the_person_is_taken_over_by_somebody_by_name"),
    "J05": journey(
        "WF-07 WF-08 WF-09", "MKT-07 MKT-08 MKT-09",
        {"bộ nội dung theo kênh": "/content-pack", "duyệt và chia sẻ": "/deliverables", "theo dõi sau bàn giao": "/handoffs"},
        "Biên tập viên đọc quyết định của khách trên đúng phiên bản",
        "Chưa đăng lên kênh thật. Hình và video do bộ dựng tất định vẽ.",
        "content_pack_outputs::department_pack_for_approved_study_case " + TRADES,
        "c3_content_gate::content_contradictions_through_api c3_content_gate::published_content_gate",
        "c3_clarification::guided_unit_recovery",
        "handoff_outcome::only_the_staff_of_this_agency_read_the_handoff",
        "handoff_outcome::the_customers_decision_reaches_the_run_and_the_editor"),
    "J06": journey(
        "WF-03 WF-07", "MKT-20 MKT-01",
        {"dịch và đối chiếu bản đã duyệt": "/localizations", "bàn giao bản dịch": "/handover"},
        "Người duyệt nhận bản dịch còn đủ giá, đơn vị và điều kiện",
        "Chỉ có tiếng Việt và tiếng Anh. Nghiên cứu thị trường mới do người làm và nhập nguồn.",
        "localization::a_translation_with_another_locale_and_unit_is_handed_over_only_when_nothing_was_lost",
        "localization::a_translation_with_another_locale_and_unit_is_handed_over_only_when_nothing_was_lost",
        "localization::an_english_text_becomes_vietnamese_and_unstated_terms_are_confirmed",
        "localization::who_may_translate_and_what_stops_a_stale_text",
        "localization::a_translation_with_another_locale_and_unit_is_handed_over_only_when_nothing_was_lost"),
    "J07": journey(
        "WF-04 WF-12", "MKT-05 MKT-10 MKT-19",
        {"chiến lược quý ba mức ngân sách": "/quarter-strategies", "khóa trần chi": "spend_lock", "đối chiếu đã chi": "/sandbox"},
        "Người duyệt khác ký chiến lược và trần chi",
        "Tiền trong lab là tiền mô phỏng. Chưa nối tài khoản quảng cáo thật.",
        "quarter_strategy::a_campaign_plan_serves_the_approved_strategy_and_falls_with_it "
        "budget_burn::burn_and_the_unmeasured_share_are_reported_for_the_approved_plan",
        "campaign_commission::conflicting_commissions_require_new_approved_inputs "
        "spend_lock::no_action_spends_before_its_forecast_cap_and_owner_are_locked",
        "quarter_strategy::a_plan_without_a_complete_primary_kpi_is_not_approved",
        "quarter_strategy::only_the_team_of_the_brand_reads_and_decides",
        "quarter_strategy::a_quarter_strategy_is_approved_by_somebody_else_on_its_exact_revision "
        "spend_lock::no_action_spends_before_its_forecast_cap_and_owner_are_locked"),
    "J08": journey(
        "WF-23 WF-18 WF-22", "SAA-09 AGY-06",
        {"màn chủ doanh nghiệp": "/owner-overview", "bàn giao việc trễ trong tuần": "/weekly-handovers"},
        "Người được giao bấm nhận việc với ngày hoàn thành mới",
        "Phiếu bàn giao tuần do người duyệt lập, không chạy theo lịch.",
        MONTH,
        "owner_overview::a_new_plan_a_failed_action_a_lost_approver_and_an_unpaid_invoice_are_named_with_their_source",
        MONTH,
        "weekly_handover::only_approvers_hand_over_and_other_customers_and_tenants_reach_nothing "
        "owner_overview::only_the_owner_and_admins_of_the_tenant_read_it_and_a_customer_filter_stays_inside",
        "weekly_handover::late_work_and_rework_are_handed_to_a_person_with_a_new_day_who_accepts"),
    "J09": journey(
        "WF-01 WF-21 WF-24", "AGY-02 AGY-03 AGY-04",
        {"báo giá và đặt hàng": "/quotes", "phạm vi công việc": "/commercial", "trả lời câu hỏi đầu vào": "/discovery"},
        "Liên hệ của khách đặt hàng và ký; nhân viên viết phạm vi công việc",
        "Chữ ký là xác nhận trong hệ thống, chưa phải chữ ký số. Chưa thu tiền thật.",
        "quotes::a_client_orders_a_sent_quote_and_a_staff_member_writes_the_statement_of_work_from_the_order",
        "commercial::a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision", QUESTIONS + " quotes::a_value_of_spaces_alone_is_an_invalid_body",
        "quotes::only_this_tenant_and_this_client_see_change_send_or_order_a_quote",
        "quotes::a_client_orders_a_sent_quote_and_a_staff_member_writes_the_statement_of_work_from_the_order"),
    "J10": journey(
        "WF-17 WF-18", "MKT-17 MKT-18 AGY-07",
        {"chi và doanh thu của tháng": "/owner-overview", "báo cáo tuần": "/weekly-reports",
         "báo cáo theo tháng": "/period-report", "chi phí theo khách": "/service-finance"},
        "Khách đọc báo cáo đã duyệt; báo cáo ghi tên người làm việc tiếp theo",
        "Người được ghi tên chưa bấm nhận việc ngay trong báo cáo; thao tác nhận việc mới có ở phiếu bàn giao tuần (J08). Doanh thu chỉ có khi có biên nhận bán hàng hoặc tệp số liệu. Chưa đối chiếu sao kê ngân hàng.",
        MONTH + " weekly_report::a_customer_gets_one_weekly_report_that_is_approved_shared_and_revised_after_a_late_correction",
        "period_report::a_refund_counts_in_the_month_it_happened_and_the_month_of_the_sale_names_it",
        "service_finance::service_cost_rework_and_the_unmeasured_amount_are_reconciled_per_customer "
        "period_report::the_report_states_its_boundary_and_refuses_a_range_it_cannot_measure",
        "weekly_report::only_approvers_of_this_customer_reach_the_report",
        "weekly_report::a_customer_gets_one_weekly_report_that_is_approved_shared_and_revised_after_a_late_correction"),
}


for _code, _said in UNANSWERED.items():
    JOURNEYS[_code]["unanswered"] = _said


def goals():
    """The ten numbered sentences of part G, as J01…J10."""
    part = text_of(INSTRUCTIONS).split("\n## G. ", 1)[1].split("\n## ", 1)[0]
    return {f"J{int(n):02d}": said for n, said in re.findall(r"^(\d+)\. (.+?)\s*$", part, re.M)}


def sources(folder, *suffixes):
    return "\n".join(text_of(str(p.relative_to(ROOT))) for p in sorted((ROOT / folder).rglob("*")) if p.suffix in suffixes)


def outcomes():
    """The result of every test function in the recorded runs (written by `scripts/release_readiness.py --receipt`)."""
    path = ROOT / RECEIPTS
    return json.loads(path.read_text(encoding="utf-8"))["outcomes"] if path.exists() else {}


def shown_by(nodes, results):
    """«L1» one of the tests has no pass or is red · «L2» all passed · «L3» all passed on the PostgreSQL run and one of them used PostgreSQL."""
    found = [results.get(node.split("::")[0] + "::" + node.split("::")[-1], {}) for node in nodes]  # the receipts leave a test class out
    if not found or any("failed" in row.values() or "passed" not in (row.get("pg"), row.get("sqlite")) for row in found):
        return "L1"
    return "L3" if all(row.get("pg") == "passed" for row in found) and any(row.get("pg_cases", 0) for row in found) else "L2"


def check_links(journeys=None):
    """Ten journeys; each has five cases tied to collected tests, known workflows and modules, real routes, a receiver and a gap."""
    journeys, tests = JOURNEYS if journeys is None else journeys, defined(collected_tests())
    known, api = {w["id"] for w in workflows()} | {m["id"] for m in modules()}, sources("app", ".py")
    problems = [f"{code}: one entry per journey of part G" for code in sorted(set(goals()) ^ set(journeys))]
    for code, entry in journeys.items():
        problems += [f"{code}: {name} is not in the charter" for name in entry["workflows"] + entry["modules"] if name not in known]
        problems += [f"{code}: «{case}» has no test" for case in CASES if not entry["cases"].get(case)]
        problems += [f"{code}: {node} is not a collected test" for nodes in entry["cases"].values() for node in nodes if node not in tests]
        problems += [f"{code}: no route {route} in app/" for route in entry["steps"].values() if route not in api]
        problems += [f"{code}: say the {part}" for part in ("receiver", "gap", "steps", "workflows", "modules") if not entry[part]]
    if problems:
        raise ValueError("journey links:\n  " + "\n  ".join(problems))
    return tests


def without_screen(entry, screens=None):
    screens = sources("app/static", ".js", ".html") if screens is None else screens
    return [step for step, route in entry["steps"].items() if route not in screens]


def level_of(entry, results, screens=None):
    if entry["unanswered"]:
        return "L1"
    lowest = min(shown_by(nodes, results) for nodes in entry["cases"].values())
    return "L2" if lowest == "L3" and without_screen(entry, screens) else lowest


def journeys():
    """What the readiness report and other documents read: one dict per journey."""
    check_links()
    said, results, screens = goals(), outcomes(), sources("app/static", ".js", ".html")
    out = []
    for code, entry in JOURNEYS.items():
        missing = without_screen(entry, screens)
        gap = " ".join(filter(None, (entry["unanswered"], entry["gap"]))) + (" Chỉ có API, chưa có màn hình: " + "; ".join(missing) + "." if missing else "")
        out.append({"id": code, "goal": said[code], **entry, "level": level_of(entry, results, screens), "without_screen": missing, "gap": gap})
    return out


def render():
    rows, results = journeys(), outcomes()
    levels = [row["level"] for row in rows]
    words = {"L1": "chưa có biên nhận đạt", "L2": "đạt", "L3": "đạt, có PostgreSQL"}
    out = ["Mức của 10 hành trình: " + ", ".join(f"{level} {levels.count(level)}" for level in ("L1", "L2", "L3")) + ".", "",
           "| Hành trình | Workflow · module | Người tiếp quản | Mức | Còn thiếu |", "|---|---|---|---|---|"]
    for row in rows:
        out.append("| " + " | ".join([f"{row['id']} {cell(row['goal'])}", ", ".join(row["workflows"]) + " · " + ", ".join(row["modules"]),
                                      cell(row["receiver"]), row["level"], cell(row["gap"])]) + " |")
    out += ["", "Phép thử của từng ca và kết quả trong biên nhận:", "", "| Hành trình | Ca | Phép thử | Kết quả |", "|---|---|---|---|"]
    out += [f"| {row['id']} | {case} | {node} | {words[shown_by([node], results)]} |" for row in rows for case, nodes in row["cases"].items() for node in nodes]
    return out


def marks(document, name, begin, end):
    lines = document.split("\n")
    begins, ends = ([n for n, line in enumerate(lines) if line.strip() == mark] for mark in (begin, end))
    assert len(begins) == 1 and len(ends) == 1 and begins[0] < ends[0], f"{name} must hold the two markers once, in order"
    return lines, begins[0], ends[0]


def committed_block(document, name=DOCUMENT, begin=BEGIN, end=END):
    lines, first, last = marks(document, name, begin, end)
    return "\n".join(lines[first + 1:last]) + "\n"


def sync(argv, name, begin, end, rows):
    """--check or --write of one generated block; None when the arguments ask for something else."""
    if argv == ["--check"]:
        same = committed_block(text_of(name), name, begin, end) == "\n".join(rows()) + "\n"
        print(f"the block of {name} " + ("is the rendered block" if same else "DIFFERS from the rendered block (run --write)"))
        return 0 if same else 1
    if argv == ["--write"]:
        lines, first, last = marks(text_of(name), name, begin, end)
        (ROOT / name).write_text("\n".join(lines[:first + 1] + rows() + lines[last:]), encoding="utf-8", newline="\n")
        print(f"block of {name} written")
        return 0
    return None


def main(argv):
    done = sync(argv, DOCUMENT, BEGIN, END, render)
    if done is None:
        print(__doc__)
    return 2 if done is None else done


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
