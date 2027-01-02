# Bản đồ 10 hành trình của người dùng

Mỗi dòng bắt đầu từ một câu người dùng muốn nói, lấy nguyên văn ở phần G của [AMC-MASTER-INSTRUCTIONS.md](AMC-MASTER-INSTRUCTIONS.md). Mỗi hành trình có năm ca: thành công, thất bại, thiếu dữ liệu, thiếu quyền và người tiếp quản.

## Cách đọc mức

- **L1:** có ca chưa đạt trong lần chạy đã ghi, hoặc sản phẩm chưa trả lời hết câu mục tiêu.
- **L2:** cả năm ca đều đạt phép thử.
- **L3:** cả năm ca đều đạt trên PostgreSQL và bước nào cũng có màn hình.

L3 là mức cao nhất trong lab. Chưa có khách hàng thật nào đi các hành trình này. Mức được tính từ [biên nhận chạy phép thử](evaluation/release-readiness/receipts.json), không ghi tay.

## Nhiều ngành

Bốn công ty tự đặt tên đi cùng một hành trình từ mục tiêu tới kết quả: phòng khám da liễu, bán áo trực tuyến, phần mềm xếp ca và xưởng mứt. Dữ liệu ở `tests/trade_fixtures.py`, phép thử ở `tests/test_trade_journeys.py`. Thêm ngành mới bằng cách thêm một mục vào tệp dữ liệu.

Đã sửa khi chạy bốn ngành:

- Người mua phần mềm bị hỏi «thời điểm cần hàng» và «địa bàn». Nay được hỏi «thời điểm bắt đầu sử dụng» và «nơi sử dụng». Dịch vụ được hỏi nơi và thời điểm thực hiện. Đơn vị dùng cho cả hàng và dịch vụ, như máy, m² hoặc người, được hỏi «nơi nhận hoặc thực hiện» và «ngày cần».
- Biểu mẫu chỉ nhận tối đa 100 đơn vị, nên không đặt được món có mức tối thiểu lớn hơn 100. Nay giới hạn là 100 lần mức tối thiểu, không quá 999.999.999.
- Người mua hàng ngay bị nhắc «gửi yêu cầu». Nay được nhắc xem điều kiện trước khi mua.

Chưa sửa vì cần thay đổi lớn:

- Kế hoạch bán hàng mua ngay không nhận được yêu cầu hay đơn hàng trong AMC. Số đơn chỉ đọc từ tệp CSV của cửa hàng.
- Biểu mẫu chỉ nhận số nguyên, nên không ghi được 37,5 kg. Nhân viên ghi tay thì được.

## Bản đồ

<!-- BEGIN AMC GENERATED JOURNEY MAP -->
Mức của 10 hành trình: L1 2, L2 5, L3 3.

| Hành trình | Workflow · module | Người tiếp quản | Mức | Còn thiếu |
|---|---|---|---|---|
| J01 Tôi muốn ra mắt sản phẩm mới. | WF-05, WF-06, WF-02 · MKT-04, MKT-06, AGY-02 | Nhân viên Sales đọc bảng so sánh đã duyệt | L2 | Chưa theo dõi sau ngày ra mắt. Chỉ có API, chưa có màn hình: trả lời câu hỏi đầu vào. |
| J02 Tôi muốn tăng khách hàng tiềm năng. | WF-01, WF-13, WF-20 · AGY-01, MKT-12, MKT-13 | Nhân viên Sales được giao, nhận việc trước hạn phản hồi | L3 | Trong phép thử bốn ngành, phòng khám nhận lịch hẹn, phần mềm và xưởng mứt nhận yêu cầu báo giá. Tiệm áo bán mua ngay thì bị từ chối yêu cầu và chỉ đọc số đơn từ tệp CSV. Chưa nối CRM ngoài. |
| J03 Tôi muốn biết vì sao quảng cáo không hiệu quả. | WF-17, WF-19, WF-12 · MKT-10, MKT-16, MKT-17, MKT-19 | Người duyệt thứ hai nhận đề xuất | L1 | Sản phẩm cho biết phương án nào tốt hơn, chưa chỉ ra vì sao quảng cáo kém. Chưa đọc tài khoản quảng cáo thật. |
| J04 Tôi muốn xây dựng thương hiệu cá nhân. | WF-02, WF-07, WF-10, WF-15 · MKT-03, MKT-07, MKT-09, MKT-14 | Chính người đó duyệt nội dung về mình; khiếu nại có người phụ trách nhận | L2 | Hệ thống không tự đối chiếu nội dung chiến dịch với những gì người đó đã duyệt về mình. Chưa có hồ sơ riêng cho một người (tiểu sử, giọng nói, chủ đề). Sản phẩm coi người đó như một khách hàng có thương hiệu. Chỉ có API, chưa có màn hình: trả lời bình luận và khiếu nại; trả lời câu hỏi đầu vào. |
| J05 Tôi muốn sản xuất nội dung đa kênh. | WF-07, WF-08, WF-09 · MKT-07, MKT-08, MKT-09 | Biên tập viên đọc quyết định của khách trên đúng phiên bản | L3 | Chưa đăng lên kênh thật. Hình và video do bộ dựng tất định vẽ. |
| J06 Tôi muốn mở rộng thị trường. | WF-03, WF-07 · MKT-20, MKT-01 | Người duyệt nhận bản dịch còn đủ giá, đơn vị và điều kiện | L1 | Sản phẩm giúp đưa nội dung sang ngôn ngữ khác, chưa giúp chọn thị trường nào để mở rộng. Chỉ có tiếng Việt và tiếng Anh. Nghiên cứu thị trường mới do người làm và nhập nguồn. |
| J07 Tôi muốn xây dựng kế hoạch marketing theo ngân sách. | WF-04, WF-12 · MKT-05, MKT-10, MKT-19 | Người duyệt khác ký chiến lược và trần chi | L3 | Tiền trong lab là tiền mô phỏng. Chưa nối tài khoản quảng cáo thật. |
| J08 Tôi muốn quản lý cả phòng marketing. | WF-23, WF-18, WF-22 · SAA-09, AGY-06 | Người được giao bấm nhận việc với ngày hoàn thành mới | L2 | Phiếu bàn giao tuần do người duyệt lập, không chạy theo lịch. Chỉ có API, chưa có màn hình: bàn giao việc trễ trong tuần. |
| J09 Tôi muốn thuê AMC thực hiện một công việc marketing. | WF-01, WF-21, WF-24 · AGY-02, AGY-03, AGY-04 | Liên hệ của khách đặt hàng và ký; nhân viên viết phạm vi công việc | L2 | Chữ ký là xác nhận trong hệ thống, chưa phải chữ ký số. Chưa thu tiền thật. Chỉ có API, chưa có màn hình: trả lời câu hỏi đầu vào. |
| J10 Tôi muốn biết tiền marketing đã mang lại kết quả gì. | WF-17, WF-18 · MKT-17, MKT-18, AGY-07 | Khách đọc báo cáo đã duyệt; báo cáo ghi tên người làm việc tiếp theo | L2 | Người được ghi tên chưa bấm nhận việc ngay trong báo cáo; thao tác nhận việc mới có ở phiếu bàn giao tuần (J08). Doanh thu chỉ có khi có biên nhận bán hàng hoặc tệp số liệu. Chưa đối chiếu sao kê ngân hàng. Chỉ có API, chưa có màn hình: báo cáo theo tháng; chi phí theo khách. |

Phép thử của từng ca và kết quả trong biên nhận:

| Hành trình | Ca | Phép thử | Kết quả |
|---|---|---|---|
| J01 | thành công | tests/test_gtm_battlecard.py::test_two_approved_positionings_are_compared_by_need_and_the_battlecard_quotes_approved_sentences | đạt, có PostgreSQL |
| J01 | thành công | tests/test_campaign_backward_schedule.py::test_a_plan_is_scheduled_backward_from_its_time_of_use_and_stops_when_time_is_short | đạt, có PostgreSQL |
| J01 | thất bại | tests/test_campaign_backward_schedule.py::test_a_package_without_an_owner_or_a_withdrawn_source_stops_the_plan | đạt, có PostgreSQL |
| J01 | thiếu dữ liệu | tests/test_discovery_brief.py::test_no_plan_is_approved_against_a_returned_brief_or_after_its_time_of_use | đạt, có PostgreSQL |
| J01 | thiếu quyền | tests/test_gtm_battlecard.py::test_only_another_approver_approves_and_a_draft_of_another_or_withdrawn_source_cannot_be_paired | đạt, có PostgreSQL |
| J01 | người tiếp quản | tests/test_gtm_battlecard.py::test_two_approved_positionings_are_compared_by_need_and_the_battlecard_quotes_approved_sentences | đạt, có PostgreSQL |
| J02 | thành công | tests/test_trade_journeys.py::test_a_company_of_any_trade_goes_from_its_goal_to_a_result_in_its_own_words | đạt, có PostgreSQL |
| J02 | thành công | tests/test_lead_desk.py::test_two_forms_become_one_lead_and_the_chain_to_onboarding_is_one_record | đạt, có PostgreSQL |
| J02 | thất bại | tests/test_rfq_coordination.py::test_manual_coordination_tracks_deadline_ownership_and_grant_loss | đạt, có PostgreSQL |
| J02 | thiếu dữ liệu | tests/test_rfq_coordination.py::test_manual_intake_requires_permission_and_complete_details_before_routing | đạt, có PostgreSQL |
| J02 | thiếu quyền | tests/test_lead_desk.py::test_people_without_the_right_see_no_contact_and_cannot_record_one | đạt, có PostgreSQL |
| J02 | người tiếp quản | tests/test_rfq_coordination.py::test_manual_coordination_tracks_deadline_ownership_and_grant_loss | đạt, có PostgreSQL |
| J03 | thành công | tests/test_optimization_questions.py::test_a_recommendation_waits_for_its_planned_day_and_visitors_and_a_second_person_accepts_it | đạt, có PostgreSQL |
| J03 | thất bại | tests/test_optimization_questions.py::test_the_other_answers_also_come_from_counted_visitors | đạt |
| J03 | thiếu dữ liệu | tests/test_optimization_questions.py::test_too_few_visitors_hold_and_an_easier_question_starts_over_as_one_that_cannot_be_compared | đạt, có PostgreSQL |
| J03 | thiếu dữ liệu | tests/test_figure_snapshots.py::test_what_the_file_leaves_open_is_asked_and_never_guessed | đạt, có PostgreSQL |
| J03 | thiếu quyền | tests/test_optimization_questions.py::test_only_approvers_of_this_customer_reach_the_questions | đạt, có PostgreSQL |
| J03 | người tiếp quản | tests/test_optimization_questions.py::test_a_recommendation_waits_for_its_planned_day_and_visitors_and_a_second_person_accepts_it | đạt, có PostgreSQL |
| J04 | thành công | tests/test_personal_brand_journey.py::test_an_expert_approves_the_introduction_and_the_campaign_leads_to_a_booked_session | đạt, có PostgreSQL |
| J04 | thất bại | tests/test_personal_brand_journey.py::test_a_changed_claim_about_the_person_and_a_boast_without_a_fact_stop | đạt, có PostgreSQL |
| J04 | thiếu dữ liệu | tests/test_personal_brand_journey.py::test_an_introduction_with_nothing_or_something_unapproved_is_not_handed_over | đạt, có PostgreSQL |
| J04 | thiếu quyền | tests/test_personal_brand_journey.py::test_nobody_speaks_for_the_person | đạt, có PostgreSQL |
| J04 | người tiếp quản | tests/test_personal_brand_journey.py::test_a_complaint_about_the_person_is_taken_over_by_somebody_by_name | đạt, có PostgreSQL |
| J05 | thành công | tests/test_content_pack_outputs.py::test_department_pack_for_approved_study_case | đạt, có PostgreSQL |
| J05 | thành công | tests/test_trade_journeys.py::test_a_company_of_any_trade_goes_from_its_goal_to_a_result_in_its_own_words | đạt, có PostgreSQL |
| J05 | thất bại | tests/test_c3_content_gate.py::test_content_contradictions_through_api | đạt |
| J05 | thất bại | tests/test_c3_content_gate.py::test_published_content_gate | đạt, có PostgreSQL |
| J05 | thiếu dữ liệu | tests/test_c3_clarification.py::test_guided_unit_recovery | đạt, có PostgreSQL |
| J05 | thiếu quyền | tests/test_handoff_outcome.py::test_only_the_staff_of_this_agency_read_the_handoff | đạt, có PostgreSQL |
| J05 | người tiếp quản | tests/test_handoff_outcome.py::test_the_customers_decision_reaches_the_run_and_the_editor | đạt, có PostgreSQL |
| J06 | thành công | tests/test_localization.py::test_a_translation_with_another_locale_and_unit_is_handed_over_only_when_nothing_was_lost | đạt, có PostgreSQL |
| J06 | thất bại | tests/test_localization.py::test_a_translation_with_another_locale_and_unit_is_handed_over_only_when_nothing_was_lost | đạt, có PostgreSQL |
| J06 | thiếu dữ liệu | tests/test_localization.py::test_an_english_text_becomes_vietnamese_and_unstated_terms_are_confirmed | đạt, có PostgreSQL |
| J06 | thiếu quyền | tests/test_localization.py::test_who_may_translate_and_what_stops_a_stale_text | đạt, có PostgreSQL |
| J06 | người tiếp quản | tests/test_localization.py::test_a_translation_with_another_locale_and_unit_is_handed_over_only_when_nothing_was_lost | đạt, có PostgreSQL |
| J07 | thành công | tests/test_quarter_strategy.py::test_a_campaign_plan_serves_the_approved_strategy_and_falls_with_it | đạt, có PostgreSQL |
| J07 | thành công | tests/test_budget_burn.py::test_burn_and_the_unmeasured_share_are_reported_for_the_approved_plan | đạt, có PostgreSQL |
| J07 | thất bại | tests/test_campaign_commission.py::test_conflicting_commissions_require_new_approved_inputs | đạt, có PostgreSQL |
| J07 | thất bại | tests/test_spend_lock.py::test_no_action_spends_before_its_forecast_cap_and_owner_are_locked | đạt, có PostgreSQL |
| J07 | thiếu dữ liệu | tests/test_quarter_strategy.py::test_a_plan_without_a_complete_primary_kpi_is_not_approved | đạt, có PostgreSQL |
| J07 | thiếu quyền | tests/test_quarter_strategy.py::test_only_the_team_of_the_brand_reads_and_decides | đạt, có PostgreSQL |
| J07 | người tiếp quản | tests/test_quarter_strategy.py::test_a_quarter_strategy_is_approved_by_somebody_else_on_its_exact_revision | đạt, có PostgreSQL |
| J07 | người tiếp quản | tests/test_spend_lock.py::test_no_action_spends_before_its_forecast_cap_and_owner_are_locked | đạt, có PostgreSQL |
| J08 | thành công | tests/test_owner_overview.py::test_the_owner_sees_money_work_customers_revenue_risks_and_decisions_of_a_month_on_one_screen | đạt, có PostgreSQL |
| J08 | thất bại | tests/test_owner_overview.py::test_a_new_plan_a_failed_action_a_lost_approver_and_an_unpaid_invoice_are_named_with_their_source | đạt, có PostgreSQL |
| J08 | thiếu dữ liệu | tests/test_owner_overview.py::test_the_owner_sees_money_work_customers_revenue_risks_and_decisions_of_a_month_on_one_screen | đạt, có PostgreSQL |
| J08 | thiếu quyền | tests/test_weekly_handover.py::test_only_approvers_hand_over_and_other_customers_and_tenants_reach_nothing | đạt, có PostgreSQL |
| J08 | thiếu quyền | tests/test_owner_overview.py::test_only_the_owner_and_admins_of_the_tenant_read_it_and_a_customer_filter_stays_inside | đạt, có PostgreSQL |
| J08 | người tiếp quản | tests/test_weekly_handover.py::test_late_work_and_rework_are_handed_to_a_person_with_a_new_day_who_accepts | đạt, có PostgreSQL |
| J09 | thành công | tests/test_quotes.py::test_a_client_orders_a_sent_quote_and_a_staff_member_writes_the_statement_of_work_from_the_order | đạt, có PostgreSQL |
| J09 | thất bại | tests/test_commercial.py::test_a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision | đạt, có PostgreSQL |
| J09 | thiếu dữ liệu | tests/test_discovery_brief.py::test_no_plan_is_approved_against_a_returned_brief_or_after_its_time_of_use | đạt, có PostgreSQL |
| J09 | thiếu dữ liệu | tests/test_quotes.py::test_a_value_of_spaces_alone_is_an_invalid_body | đạt, có PostgreSQL |
| J09 | thiếu quyền | tests/test_quotes.py::test_only_this_tenant_and_this_client_see_change_send_or_order_a_quote | đạt, có PostgreSQL |
| J09 | người tiếp quản | tests/test_quotes.py::test_a_client_orders_a_sent_quote_and_a_staff_member_writes_the_statement_of_work_from_the_order | đạt, có PostgreSQL |
| J10 | thành công | tests/test_owner_overview.py::test_the_owner_sees_money_work_customers_revenue_risks_and_decisions_of_a_month_on_one_screen | đạt, có PostgreSQL |
| J10 | thành công | tests/test_weekly_report.py::test_a_customer_gets_one_weekly_report_that_is_approved_shared_and_revised_after_a_late_correction | đạt, có PostgreSQL |
| J10 | thất bại | tests/test_period_report.py::test_a_refund_counts_in_the_month_it_happened_and_the_month_of_the_sale_names_it | đạt, có PostgreSQL |
| J10 | thiếu dữ liệu | tests/test_service_finance.py::test_service_cost_rework_and_the_unmeasured_amount_are_reconciled_per_customer | đạt, có PostgreSQL |
| J10 | thiếu dữ liệu | tests/test_period_report.py::test_the_report_states_its_boundary_and_refuses_a_range_it_cannot_measure | đạt, có PostgreSQL |
| J10 | thiếu quyền | tests/test_weekly_report.py::test_only_approvers_of_this_customer_reach_the_report | đạt, có PostgreSQL |
| J10 | người tiếp quản | tests/test_weekly_report.py::test_a_customer_gets_one_weekly_report_that_is_approved_shared_and_revised_after_a_late_correction | đạt, có PostgreSQL |
<!-- END AMC GENERATED JOURNEY MAP -->
