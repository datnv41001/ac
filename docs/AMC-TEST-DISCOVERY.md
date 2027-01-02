# AD-38 · Tệp ngoài mẫu mặc định của pytest

Trong 233 tệp Python ngoài hai mẫu `test_*.py` và `*_test.py`, 111 tệp khai báo 203 hàm kiểm thử.

| Đối chiếu [ci.yml](../.github/workflows/ci.yml) | Tệp có phép thử | Hàm |
|---|---:|---:|
| Chưa thấy | 5 | 10 |
| Trực tiếp | 105 | 192 |
| Gián tiếp | 1 | 1 |

Đếm khai báo bằng AST ở cấp mô-đun và lớp `Test*`, chưa nhân theo tham số. Trực tiếp nghĩa là CI ghi đường dẫn tệp. Bộ lọc và điều kiện chạy có thể giới hạn số ca. Đã đối chiếu riêng lời gọi gián tiếp từ Studio v3. Các lời gọi động khác có thể chưa được nhận diện.

Lệnh chạy từ gốc kho. Với trình duyệt cần Chromium và môi trường thử tương ứng. Xem cấu hình `compose-browser` và `api-tests` trong CI. Chỉ dùng PostgreSQL lab đã migration. `browser_research_instruction.py` gọi PostgreSQL kể cả khi chưa bật `AMC_TEST_PG`. Kiểm tra `AMC_TEST_PG`, `AMC_BROWSER_TEST_URL`, `AMC_BROWSER_MAILBOX_PROJECT` và quyền trước khi chạy. Nhóm chiến lược dùng mô hình cần phê duyệt tài nguyên, `AMC_LOCAL_MODEL_URL` và đường dẫn bằng chứng phù hợp. Với script, bảng chỉ ghi điểm vào. Xem đối số và biến môi trường trước khi chạy trong lab cách ly. Chỉ dùng cơ sở dữ liệu thử dùng một lần cho chuyển đổi. Dấu — biểu thị không có tham chiếu trực tiếp hoặc tệp hỗ trợ.

Tạo lại bằng `python scripts/test_discovery_inventory.py --write`. Dùng `--check` để phát hiện thay đổi sau khi đưa tệp mới vào Git.

## Chưa thấy cổng CI, ưu tiên theo số hàm

| Tệp | Hàm | CI | Lệnh cục bộ hoặc điểm vào |
|---|---:|---|---|
| `tests/mailbox_retention_lab.py` | 5 | Chưa thấy | `python -m pytest -q -rs tests/mailbox_retention_lab.py` |
| `tests/browser_strategy_benchmark.py` | 2 | Chưa thấy | `python -m pytest -q -rs tests/browser_strategy_benchmark.py` |
| `tests/browser_strategy_model_return.py` | 1 | Chưa thấy | `python -m pytest -q -rs tests/browser_strategy_model_return.py` |
| `tests/browser_strategy_qa_share.py` | 1 | Chưa thấy | `python -m pytest -q -rs tests/browser_strategy_qa_share.py` |
| `tests/browser_strategy_stability.py` | 1 | Chưa thấy | `python -m pytest -q -rs tests/browser_strategy_stability.py` |

## Đã thấy cổng CI

| Tệp | Hàm | CI | Lệnh cục bộ hoặc điểm vào |
|---|---:|---|---|
| `tests/browser_ad_accounts.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_ad_accounts.py` |
| `tests/browser_amc_entry.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_amc_entry.py` |
| `tests/browser_amc_screens.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_amc_screens.py` |
| `tests/browser_amc_workspace.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_amc_workspace.py` |
| `tests/browser_auth_startup.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_auth_startup.py` |
| `tests/browser_billing.py` | 5 | Trực tiếp | `python -m pytest -q -rs tests/browser_billing.py` |
| `tests/browser_billing_callbacks.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_billing_callbacks.py` |
| `tests/browser_brand_kit.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_brand_kit.py` |
| `tests/browser_brand_memory.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_brand_memory.py` |
| `tests/browser_c3_clarification.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_c3_clarification.py` |
| `tests/browser_c3_content_gate.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_c3_content_gate.py` |
| `tests/browser_campaign_brief_pair.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_campaign_brief_pair.py` |
| `tests/browser_campaign_engine.py` | 3 | Trực tiếp | `python -m pytest -q -rs tests/browser_campaign_engine.py` |
| `tests/browser_campaign_lab.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_campaign_lab.py` |
| `tests/browser_case_split.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_case_split.py` |
| `tests/browser_change_points.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_change_points.py` |
| `tests/browser_change_sets.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_change_sets.py` |
| `tests/browser_channel_edition.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_channel_edition.py` |
| `tests/browser_claim_sheets.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_claim_sheets.py` |
| `tests/browser_commercial.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_commercial.py` |
| `tests/browser_contact_erasure.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_contact_erasure.py` |
| `tests/browser_contracts.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_contracts.py` |
| `tests/browser_customer_assets.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_customer_assets.py` |
| `tests/browser_decision_screens.py` | 3 | Trực tiếp | `python -m pytest -q -rs tests/browser_decision_screens.py` |
| `tests/browser_edge_guard.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_edge_guard.py` |
| `tests/browser_effect_preview.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_effect_preview.py` |
| `tests/browser_error_reference.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_error_reference.py` |
| `tests/browser_figure_snapshots.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_figure_snapshots.py` |
| `tests/browser_forecast.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_forecast.py` |
| `tests/browser_forecast_history.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_forecast_history.py` |
| `tests/browser_handoff_outcome.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_handoff_outcome.py` |
| `tests/browser_handoff_search.py` | 3 | Trực tiếp | `python -m pytest -q -rs tests/browser_handoff_search.py` |
| `tests/browser_hidden_characters.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_hidden_characters.py` |
| `tests/browser_http_limits.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_http_limits.py` |
| `tests/browser_icp_profile.py` | 3 | Trực tiếp | `python -m pytest -q -rs tests/browser_icp_profile.py` |
| `tests/browser_influence.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_influence.py` |
| `tests/browser_influence_execution.py` | 5 | Trực tiếp | `python -m pytest -q -rs tests/browser_influence_execution.py` |
| `tests/browser_intake_places.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_intake_places.py` |
| `tests/browser_knowledge_watch.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_knowledge_watch.py` |
| `tests/browser_lead_desk.py` | 6 | Trực tiếp | `python -m pytest -q -rs tests/browser_lead_desk.py` |
| `tests/browser_manual_post.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_manual_post.py` |
| `tests/browser_marketing_studio.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_marketing_studio.py` |
| `tests/browser_meeting_tasks.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_meeting_tasks.py` |
| `tests/browser_moc_rfq_to_sales.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_moc_rfq_to_sales.py` |
| `tests/browser_model_routing.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_model_routing.py` |
| `tests/browser_my_work.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_my_work.py` |
| `tests/browser_open_points.py` | 4 | Trực tiếp | `python -m pytest -q -rs tests/browser_open_points.py` |
| `tests/browser_optimization_questions.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_optimization_questions.py` |
| `tests/browser_owner_overview.py` | 4 | Trực tiếp | `python -m pytest -q -rs tests/browser_owner_overview.py` |
| `tests/browser_post_board.py` | 4 | Trực tiếp | `python -m pytest -q -rs tests/browser_post_board.py` |
| `tests/browser_post_check.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_post_check.py` |
| `tests/browser_posted_log.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_posted_log.py` |
| `tests/browser_price_form.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_price_form.py` |
| `tests/browser_product_guide.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_product_guide.py` |
| `tests/browser_product_guide_order.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_product_guide_order.py` |
| `tests/browser_production_studios.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_production_studios.py` |
| `tests/browser_quarter_strategy.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_quarter_strategy.py` |
| `tests/browser_quote_payment.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_quote_payment.py` |
| `tests/browser_quotes.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_quotes.py` |
| `tests/browser_request_reading.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_request_reading.py` |
| `tests/browser_research_desk.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_research_desk.py` |
| `tests/browser_research_instruction.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_research_instruction.py` |
| `tests/browser_review_scope.py` | 3 | Trực tiếp | `python -m pytest -q -rs tests/browser_review_scope.py` |
| `tests/browser_revision_rounds.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_revision_rounds.py` |
| `tests/browser_revops.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_revops.py` |
| `tests/browser_revops_reconciliation.py` | 3 | Trực tiếp | `python -m pytest -q -rs tests/browser_revops_reconciliation.py` |
| `tests/browser_rfq_aftercare.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_aftercare.py` |
| `tests/browser_rfq_alternatives.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_alternatives.py` |
| `tests/browser_rfq_card.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_card.py` |
| `tests/browser_rfq_complaints.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_complaints.py` |
| `tests/browser_rfq_consultation.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_consultation.py` |
| `tests/browser_rfq_coordination.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_coordination.py` |
| `tests/browser_rfq_handoff.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_handoff.py` |
| `tests/browser_rfq_qualification.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_qualification.py` |
| `tests/browser_rfq_quotes.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_quotes.py` |
| `tests/browser_rfq_solution.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_solution.py` |
| `tests/browser_rfq_support_queue.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rfq_support_queue.py` |
| `tests/browser_rival_prices.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_rival_prices.py` |
| `tests/browser_role_desk.py` | 6 | Trực tiếp | `python -m pytest -q -rs tests/browser_role_desk.py` |
| `tests/browser_run_again.py` | 3 | Trực tiếp | `python -m pytest -q -rs tests/browser_run_again.py` |
| `tests/browser_safe_errors.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_safe_errors.py` |
| `tests/browser_sales_capacity.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_sales_capacity.py` |
| `tests/browser_sales_planner.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_sales_planner.py` |
| `tests/browser_sales_targets.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_sales_targets.py` |
| `tests/browser_seo_qualifiers.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_seo_qualifiers.py` |
| `tests/browser_service_costs.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_service_costs.py` |
| `tests/browser_service_landing_edit.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_service_landing_edit.py` |
| `tests/browser_spend_lock.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_spend_lock.py` |
| `tests/browser_staff_names.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_staff_names.py` |
| `tests/browser_store_orders.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_store_orders.py` |
| `tests/browser_storyboard_workforce.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_storyboard_workforce.py` |
| `tests/browser_strategy_chain.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_strategy_chain.py` |
| `tests/browser_strategy_handoff.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_strategy_handoff.py` |
| `tests/browser_strategy_provenance.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_strategy_provenance.py` |
| `tests/browser_support_desk.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_support_desk.py` |
| `tests/browser_support_ops.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_support_ops.py` |
| `tests/browser_trace.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_trace.py` |
| `tests/browser_translation_handover.py` | 4 | Trực tiếp | `python -m pytest -q -rs tests/browser_translation_handover.py` |
| `tests/browser_unsaved_guard.py` | 14 | Trực tiếp | `python -m pytest -q -rs tests/browser_unsaved_guard.py` |
| `tests/browser_variance.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_variance.py` |
| `tests/browser_webhooks.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_webhooks.py` |
| `tests/browser_weekly_handover.py` | 8 | Trực tiếp | `python -m pytest -q -rs tests/browser_weekly_handover.py` |
| `tests/browser_weekly_report.py` | 1 | Trực tiếp | `python -m pytest -q -rs tests/browser_weekly_report.py` |
| `tests/browser_workspace_focus.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_workspace_focus.py` |
| `tests/browser_workspace_journey.py` | 2 | Trực tiếp | `python -m pytest -q -rs tests/browser_workspace_journey.py` |
| `tests/check_edition_actions.py` | 1 | Gián tiếp | `python tests/check_studio_cutover.py --from-version 3` |

## Script và tệp hỗ trợ

| Tệp | Hàm | CI | Lệnh cục bộ hoặc điểm vào |
|---|---:|---|---|
| `tests/agency_fixtures.py` | 0 | — | — |
| `tests/browser_c3.py` | 0 | Trực tiếp | `python tests/browser_c3.py` |
| `tests/browser_c3_task.py` | 0 | Trực tiếp | `python tests/browser_c3_task.py` |
| `tests/browser_catalog.py` | 0 | Trực tiếp | `python tests/browser_catalog.py` |
| `tests/browser_claim_desk.py` | 0 | Trực tiếp | `python tests/browser_claim_desk.py` |
| `tests/browser_delivery.py` | 0 | Trực tiếp | `python tests/browser_delivery.py` |
| `tests/browser_device_context.py` | 0 | — | `python tests/browser_device_context.py` |
| `tests/browser_knowledge.py` | 0 | Trực tiếp | `python tests/browser_knowledge.py` |
| `tests/browser_knowledge_center.py` | 0 | Trực tiếp | `python tests/browser_knowledge_center.py` |
| `tests/browser_objectives.py` | 0 | Trực tiếp | `python tests/browser_objectives.py` |
| `tests/browser_premium_ui.py` | 0 | Trực tiếp | `python tests/browser_premium_ui.py` |
| `tests/browser_stale_invitation.py` | 0 | — | — |
| `tests/browser_visual_checks.py` | 0 | — | — |
| `tests/c3_browser_themes.py` | 0 | — | — |
| `tests/c3_fixtures.py` | 0 | — | — |
| `tests/c3_task_fixtures.py` | 0 | — | — |
| `tests/campaign_capability_fixtures.py` | 0 | — | — |
| `tests/campaign_engine_browser.py` | 0 | — | — |
| `tests/campaign_operations_journey.py` | 0 | — | — |
| `tests/campaign_planner_editor.py` | 0 | — | — |
| `tests/campaign_planner_fixtures.py` | 0 | — | — |
| `tests/campaign_planner_journey.py` | 0 | Trực tiếp | `python tests/campaign_planner_journey.py` |
| `tests/check_c3_cutover.py` | 0 | Trực tiếp | `python tests/check_c3_cutover.py` |
| `tests/check_combined_upgrade.py` | 0 | Trực tiếp | `python tests/check_combined_upgrade.py` |
| `tests/check_consultation_cutover.py` | 0 | Trực tiếp | `python tests/check_consultation_cutover.py` |
| `tests/check_engine_receipts.py` | 0 | Trực tiếp | `python tests/check_engine_receipts.py` |
| `tests/check_guide_qa_receipt_cutover.py` | 0 | — | `python tests/check_guide_qa_receipt_cutover.py` |
| `tests/check_postgres_upgrade.py` | 0 | Trực tiếp | `python tests/check_postgres_upgrade.py` |
| `tests/check_product_guide_upgrade.py` | 0 | — | `python tests/check_product_guide_upgrade.py` |
| `tests/check_publisher_order.py` | 0 | — | `python tests/check_publisher_order.py` |
| `tests/check_sales_diagnostic.py` | 0 | — | `python tests/check_sales_diagnostic.py` |
| `tests/check_sandbox_journal.py` | 0 | Trực tiếp | `python tests/check_sandbox_journal.py` |
| `tests/check_studio_cutover.py` | 0 | Trực tiếp | `python tests/check_studio_cutover.py` |
| `tests/check_workspace_upgrade.py` | 0 | Trực tiếp | `python tests/check_workspace_upgrade.py` |
| `tests/conftest.py` | 0 | — | — |
| `tests/consultation_fixtures.py` | 0 | — | — |
| `tests/content_handoff_packet.py` | 0 | — | — |
| `tests/dispatcher_build.py` | 0 | — | — |
| `tests/evaluation/c3/build_practitioner_pilot.py` | 0 | — | `python tests/evaluation/c3/build_practitioner_pilot.py` |
| `tests/evaluation/c3/buyer_journey_playbooks.py` | 0 | — | — |
| `tests/evaluation/c3/candidate_fixture.py` | 0 | — | — |
| `tests/evaluation/c3/compare_practitioner_pilot.py` | 0 | — | `python tests/evaluation/c3/compare_practitioner_pilot.py` |
| `tests/evaluation/c3/compare_repeats.py` | 0 | — | `python tests/evaluation/c3/compare_repeats.py` |
| `tests/evaluation/c3/connection_inventory.py` | 0 | — | `python tests/evaluation/c3/connection_inventory.py` |
| `tests/evaluation/c3/grounded_composer_study.py` | 0 | — | `python tests/evaluation/c3/grounded_composer_study.py` |
| `tests/evaluation/c3/internal_qualification.py` | 0 | Trực tiếp | `python tests/evaluation/c3/internal_qualification.py` |
| `tests/evaluation/c3/product_qualification_summary.py` | 0 | — | `python tests/evaluation/c3/product_qualification_summary.py` |
| `tests/evaluation/c3/qualification.py` | 0 | Trực tiếp | `python tests/evaluation/c3/qualification.py` |
| `tests/evaluation/c3/recovery_fixture.py` | 0 | — | — |
| `tests/evaluation/c3/review_packet.py` | 0 | — | `python tests/evaluation/c3/review_packet.py` |
| `tests/evaluation/c3/run_comparison.py` | 0 | — | `python tests/evaluation/c3/run_comparison.py` |
| `tests/evaluation/c3/score_review.py` | 0 | — | `python tests/evaluation/c3/score_review.py` |
| `tests/evaluation/c3/stronger_role.py` | 0 | — | `python tests/evaluation/c3/stronger_role.py` |
| `tests/evaluation/c3/structured_fact_audit.py` | 0 | — | `python tests/evaluation/c3/structured_fact_audit.py` |
| `tests/evaluation/c3/summarize_qualification.py` | 0 | — | `python tests/evaluation/c3/summarize_qualification.py` |
| `tests/evaluation/c3/verify_receipts.py` | 0 | — | `python tests/evaluation/c3/verify_receipts.py` |
| `tests/evaluation/compare_guide_selections.py` | 0 | — | `python tests/evaluation/compare_guide_selections.py` |
| `tests/evaluation/department/advisory_score.py` | 0 | — | `python tests/evaluation/department/advisory_score.py` |
| `tests/evaluation/department/advisory_study.py` | 0 | — | `python tests/evaluation/department/advisory_study.py` |
| `tests/evaluation/department/channel.py` | 0 | — | — |
| `tests/evaluation/department/commissions.py` | 0 | — | — |
| `tests/evaluation/department/control_measure.py` | 0 | — | `python tests/evaluation/department/control_measure.py` |
| `tests/evaluation/department/creative_measurement.py` | 0 | — | `python tests/evaluation/department/creative_measurement.py` |
| `tests/evaluation/department/decode_storyboard_preview.py` | 0 | — | `python tests/evaluation/department/decode_storyboard_preview.py` |
| `tests/evaluation/department/four_arm_pilot.py` | 0 | — | `python tests/evaluation/department/four_arm_pilot.py` |
| `tests/evaluation/department/handoff_archive.py` | 0 | — | `python tests/evaluation/department/handoff_archive.py` |
| `tests/evaluation/department/handoff_baseline.py` | 0 | — | `python tests/evaluation/department/handoff_baseline.py` |
| `tests/evaluation/department/handoff_blind_read.py` | 0 | — | `python tests/evaluation/department/handoff_blind_read.py` |
| `tests/evaluation/department/handoff_comparison.py` | 0 | — | `python tests/evaluation/department/handoff_comparison.py` |
| `tests/evaluation/department/handoff_infer.py` | 0 | — | `python tests/evaluation/department/handoff_infer.py` |
| `tests/evaluation/department/handoff_score.py` | 0 | — | `python tests/evaluation/department/handoff_score.py` |
| `tests/evaluation/department/matching.py` | 0 | — | `python tests/evaluation/department/matching.py` |
| `tests/evaluation/department/official_pilot.py` | 0 | — | `python tests/evaluation/department/official_pilot.py` |
| `tests/evaluation/department/pack_advisory.py` | 0 | — | `python tests/evaluation/department/pack_advisory.py` |
| `tests/evaluation/department/pilot.py` | 0 | — | `python tests/evaluation/department/pilot.py` |
| `tests/evaluation/department/production_edits.py` | 0 | — | `python tests/evaluation/department/production_edits.py` |
| `tests/evaluation/department/production_storyboard.py` | 0 | — | `python tests/evaluation/department/production_storyboard.py` |
| `tests/evaluation/department/recovery.py` | 0 | — | — |
| `tests/evaluation/department/run.py` | 0 | — | `python tests/evaluation/department/run.py` |
| `tests/evaluation/department/score.py` | 0 | — | `python tests/evaluation/department/score.py` |
| `tests/evaluation/department/server.py` | 0 | — | — |
| `tests/evaluation/department/task-handoff/check.py` | 0 | — | `python tests/evaluation/department/task-handoff/check.py` |
| `tests/evaluation/department/task-handoff/clarification.py` | 0 | — | — |
| `tests/evaluation/department/task-handoff/native_grammar.py` | 0 | — | `python tests/evaluation/department/task-handoff/native_grammar.py` |
| `tests/evaluation/department/verify_archive.py` | 0 | — | `python tests/evaluation/department/verify_archive.py` |
| `tests/evaluation/research_instruction_budget.py` | 0 | — | `python tests/evaluation/research_instruction_budget.py` |
| `tests/evaluation/rs01_final.py` | 0 | — | `python tests/evaluation/rs01_final.py` |
| `tests/evaluation/rs01_pack.py` | 0 | — | `python tests/evaluation/rs01_pack.py` |
| `tests/evaluation/rs01_study.py` | 0 | — | `python tests/evaluation/rs01_study.py` |
| `tests/evaluation/rs01_verify.py` | 0 | — | `python tests/evaluation/rs01_verify.py` |
| `tests/evaluation/rs02_replay.py` | 0 | — | `python tests/evaluation/rs02_replay.py` |
| `tests/financial_upgrade_fixture.py` | 0 | — | — |
| `tests/fixture_model.py` | 0 | — | — |
| `tests/holdout_brief.py` | 0 | — | — |
| `tests/identifier_scope_scenarios.py` | 0 | — | — |
| `tests/identifier_scope_table.py` | 0 | — | — |
| `tests/identity_fixtures.py` | 0 | — | — |
| `tests/intake_previous_api.py` | 0 | — | — |
| `tests/knowledge_fixtures.py` | 0 | — | — |
| `tests/kpi_integrity_browser.py` | 0 | — | — |
| `tests/measure_failed_answers.py` | 0 | Trực tiếp | `python tests/measure_failed_answers.py` |
| `tests/measure_queries.py` | 0 | — | `python tests/measure_queries.py` |
| `tests/mi03_study.py` | 0 | — | `python tests/mi03_study.py` |
| `tests/mi03_verify.py` | 0 | — | `python tests/mi03_verify.py` |
| `tests/parallel_model_smoke.py` | 0 | Trực tiếp | `python tests/parallel_model_smoke.py` |
| `tests/pool_lab.py` | 0 | — | — |
| `tests/pool_model_smoke.py` | 0 | Trực tiếp | `python tests/pool_model_smoke.py` |
| `tests/product_guide_fixtures.py` | 0 | — | — |
| `tests/registry_model_smoke.py` | 0 | Trực tiếp | `python tests/registry_model_smoke.py` |
| `tests/registry_upgrade_fixture.py` | 0 | — | — |
| `tests/request_reading_cases.py` | 0 | — | — |
| `tests/rolling_upgrade.py` | 0 | — | — |
| `tests/route_inventory.py` | 0 | — | — |
| `tests/sales_order_fixtures.py` | 0 | — | — |
| `tests/schema_target.py` | 0 | — | — |
| `tests/screen_navigation.py` | 0 | — | — |
| `tests/staff_words.py` | 0 | — | — |
| `tests/strategy_measurement.py` | 0 | — | — |
| `tests/strategy_runtime_fixtures.py` | 0 | — | — |
| `tests/trade_fixtures.py` | 0 | — | — |
| `tests/twin_sweep.py` | 0 | — | — |
| `tests/workforce_compose_smoke.py` | 0 | Trực tiếp | `python tests/workforce_compose_smoke.py` |
