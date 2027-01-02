# AMC · Kiểm kê test bị bỏ qua

> Bản ghi ngày 11/12/2026. Số đo mới hơn và quyết định cho từng nhóm: [AMC-TEST-RISK.md](AMC-TEST-RISK.md).

Bộ mặc định chạy trên SQLite. Mọi phép thử cần PostgreSQL đều bị bỏ qua ở đó, nên số đạt của bộ mặc định không chứng nhận phần ấy của hệ thống. Tài liệu này liệt kê đủ những phép thử đó, lý do và điều kiện chạy. Chủ dự án yêu cầu kiểm soát cả số đạt, lỗi, bỏ qua và xfail, không chỉ số đạt (11/12/2026).

## Phạm vi và số đo

- Cây mã: `main` ngày 11/12/2026, sau khi thêm công cụ kiểm kê; commit ghi ở lưu trữ phần A của [sổ điều hành](AMC-AUTO-DEV-LEDGER.md).
- Bộ mặc định với `AMC_TEST_PG` không đặt: 934 phép thử thu thập, 601 đạt, 333 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt. Log: `$W/logs/ad33-pytest-final.log`.
- Phương pháp: pytest với plugin `scripts/skip_inventory.py` ghi lại từng báo cáo bị bỏ qua hoặc xfail. Bảng dưới do công cụ sinh từ `$W/evidence/AD-33/skip-inventory.json`, không chép tay.

<!-- BEGIN AMC GENERATED SKIP INVENTORY -->
Nguồn: `$W/evidence/AD-33/skip-inventory.json`. 333 báo cáo, 333 phép thử khác nhau; bỏ qua ở bước chuẩn bị 330, trong thân bài 3; xfail 0.

| Nhóm | Số phép | Lý do ghi trong test (số phép) |
|---|---|---|
| A · Nghiệm thu PostgreSQL nói chung; cần `AMC_TEST_PG=1` | 157 | "Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests" (157) |
| B · Cần registry, role và grant thật trên PostgreSQL | 99 | "PostgreSQL publisher" (1); "PostgreSQL registry" (80); "Real agency registry and PostgreSQL grants required" (1); "Real campaign registry and PostgreSQL grants required" (1); "Requires authorized synthetic PostgreSQL roles" (8); "Requires disposable PostgreSQL roles" (2); "Requires disposable authentic PostgreSQL roles" (6) |
| C · Cần database PostgreSQL dùng một lần | 61 | "Requires a disposable PostgreSQL database" (1); "Requires a disposable PostgreSQL runtime" (1); "Requires disposable PostgreSQL" (1); "requires PostgreSQL" (39); "requires disposable PostgreSQL" (19) |
| D · Cần giao dịch, khóa, phiên và row policy thật | 16 | "Real pool lease and scope locks required" (4); "Real reader edition and row policies required" (2); "Real scoped PostgreSQL dispatcher required" (1); "Requires isolated PostgreSQL dispatcher and scoped sessions" (3); "Requires separate real worker and Knowledge transactions" (6) |

| Nhóm tệp, phân theo tên tệp | Số phép |
|---|---|
| Danh tính, phiên thiết bị, quota, cô lập tenant | 46 |
| Phân quyền, nguồn tri thức, registry, grant | 58 |
| Worker, hàng đợi, lease, điều phối | 70 |
| Nội dung, chiến dịch, nghiệp vụ marketing, tài sản | 159 |

| Tệp | Số phép | Nhóm |
|---|---|---|
| `tests/test_c3_clarification.py` | 22 | A 22 |
| `tests/test_storyboard_semantics.py` | 14 | B 14 |
| `tests/test_verified_identity.py` | 14 | A 14 |
| `tests/test_adapter_rollout.py` | 13 | C 13 |
| `tests/test_pool_dispatch.py` | 13 | C 13 |
| `tests/test_device_sessions.py` | 11 | A 5 C 6 |
| `tests/test_diamond.py` | 9 | C 9 |
| `tests/test_node_leases.py` | 9 | C 9 |
| `tests/test_c3_operational_guards.py` | 8 | B 8 |
| `tests/test_registry.py` | 8 | B 8 |
| `tests/test_research_instruction.py` | 8 | B 8 |
| `tests/test_review_lifecycle.py` | 8 | A 8 |
| `tests/test_workforce.py` | 8 | A 8 |
| `tests/test_recipient_lifecycle.py` | 7 | A 7 |
| `tests/test_c3_races.py` | 6 | B 6 |
| `tests/test_client_isolation.py` | 6 | A 6 |
| `tests/test_identity_quota.py` | 6 | A 4 C 2 |
| `tests/test_knowledge_scope_aliases.py` | 6 | A 6 |
| `tests/test_product_guide_mailbox.py` | 6 | D 6 |
| `tests/test_strategy_runtime_handoff.py` | 6 | B 6 |
| `tests/test_onboarding.py` | 5 | A 5 |
| `tests/test_revision_evidence.py` | 5 | A 5 |
| `tests/test_rfq_material_units.py` | 5 | A 5 |
| `tests/test_rs02_contract_alignment.py` | 5 | A 3 B 2 |
| `tests/test_video_storyboard.py` | 5 | B 5 |
| `tests/test_c3_authority.py` | 4 | A 1 B 3 |
| `tests/test_company_objectives.py` | 4 | A 4 |
| `tests/test_knowledge_authority_race.py` | 4 | A 4 |
| `tests/test_knowledge_commerce_conditions.py` | 4 | A 4 |
| `tests/test_knowledge_commercial.py` | 4 | A 4 |
| `tests/test_knowledge_permissions.py` | 4 | A 4 |
| `tests/test_product_guide_fence.py` | 4 | D 4 |
| `tests/test_role_qa_rollout.py` | 4 | C 4 |
| `tests/test_storyboard_brief.py` | 4 | B 4 |
| `tests/test_wait_diagnostics.py` | 4 | B 4 |
| `tests/test_business_workspace.py` | 3 | A 3 |
| `tests/test_claim_desk.py` | 3 | A 3 |
| `tests/test_content_handoff_admission.py` | 3 | D 3 |
| `tests/test_knowledge_conflicting_authority.py` | 3 | A 3 |
| `tests/test_marketing_catalog.py` | 3 | A 3 |
| `tests/test_product_guide_order_qa.py` | 3 | B 3 |
| `tests/test_production_studios.py` | 3 | B 3 |
| `tests/test_business_knowledge_legacy.py` | 2 | A 2 |
| `tests/test_c3_internal_worker.py` | 2 | B 2 |
| `tests/test_c3_task_intent.py` | 2 | A 2 |
| `tests/test_campaign_operations.py` | 2 | A 2 |
| `tests/test_campaign_planner.py` | 2 | A 2 |
| `tests/test_content_pack_outputs.py` | 2 | A 2 |
| `tests/test_customer_assets_postgres.py` | 2 | B 2 |
| `tests/test_dynamic_execution.py` | 2 | C 2 |
| `tests/test_knowledge_validity.py` | 2 | A 2 |
| `tests/test_measurement_integrity.py` | 2 | A 2 |
| `tests/test_product_guide_production.py` | 2 | B 2 |
| `tests/test_product_guide_rollback.py` | 2 | D 2 |
| `tests/test_product_guide_runtime.py` | 2 | B 2 |
| `tests/test_recipients.py` | 2 | A 2 |
| `tests/test_research_strategy.py` | 2 | B 2 |
| `tests/test_storyboard_distribution.py` | 2 | B 2 |
| `tests/test_wf03_budget.py` | 2 | B 2 |
| `tests/test_adapter_fingerprint.py` | 1 | C 1 |
| `tests/test_brief_knowledge.py` | 1 | A 1 |
| `tests/test_business_authority_paths.py` | 1 | A 1 |
| `tests/test_business_knowledge.py` | 1 | A 1 |
| `tests/test_c3_content_gate.py` | 1 | B 1 |
| `tests/test_c3_skill_library.py` | 1 | B 1 |
| `tests/test_campaign_appointments.py` | 1 | A 1 |
| `tests/test_campaign_commission.py` | 1 | A 1 |
| `tests/test_campaign_role_desk.py` | 1 | A 1 |
| `tests/test_campaign_unit_ownership.py` | 1 | B 1 |
| `tests/test_channel_editions.py` | 1 | B 1 |
| `tests/test_company_operations.py` | 1 | C 1 |
| `tests/test_delivery.py` | 1 | A 1 |
| `tests/test_department_dispatch_integration.py` | 1 | B 1 |
| `tests/test_guide_dispatcher_restart.py` | 1 | C 1 |
| `tests/test_knowledge_target.py` | 1 | A 1 |
| `tests/test_optimization_scope.py` | 1 | A 1 |
| `tests/test_product_guide_authority.py` | 1 | D 1 |
| `tests/test_product_guide_studio.py` | 1 | B 1 |
| `tests/test_projection_approval.py` | 1 | A 1 |
| `tests/test_rfq_desk_authority.py` | 1 | B 1 |
| `tests/test_sales_journey_reliability.py` | 1 | B 1 |
| `tests/test_storyboard_editions.py` | 1 | B 1 |
| `tests/test_storyboard_runtime_compatibility.py` | 1 | B 1 |
| `tests/test_studio_postgres.py` | 1 | B 1 |
<!-- END AMC GENERATED SKIP INVENTORY -->

## Điều kiện chạy

- 331 trong 333 phép chạy khi đặt `AMC_TEST_PG=1` và nạp môi trường lab PostgreSQL theo mục 2 của sổ. Bằng chứng gần nhất: toàn bộ nhánh PostgreSQL ngày 11/12/2026 đạt 907, bỏ qua 2, trên cây `6ebd0e9` (lưu trữ phần D).
- Hai phép vẫn bỏ qua cả với PostgreSQL: `tests/test_device_sessions.py` dòng 104 và dòng 226. Chúng bỏ qua khi API chạy trong tiến trình thử (`http://testserver`) vì cần máy chủ HTTP thật cùng PostgreSQL. Chưa có quy trình chạy hai phép này trong vòng tự động.

## Ý nghĩa

- 333 phép bị bỏ qua chiếm 35,7% số phép thu thập. Chúng là các phép thử bảo mật và tương tranh: cô lập tenant, danh tính, quota, quyền tri thức, registry, grant, khóa lease, row policy, giao dịch thật. Chỉ nhánh PostgreSQL chứng minh được chúng.
- Quy trình chạy phép thử nhắm tới trên cả SQLite và PostgreSQL. Toàn bộ nhánh PostgreSQL mất khoảng 43 phút và chỉ chạy lúc kết thúc giai đoạn. Đổi một module dùng chung có thể làm hỏng phép thử PostgreSQL ở tệp khác mà bộ mặc định không thấy.
- Nhóm tệp được phân theo tên tệp, chưa được người có chuyên môn xét theo nghiệp vụ.

## Việc tiếp theo

AD-37: xếp tầm quan trọng từng nhóm; xác định bộ phép thử PostgreSQL phải chạy theo module bị đổi; quy trình chạy hai phép cần máy chủ HTTP thật.

## Sinh lại bảng

```bash
env -u AMC_TEST_PG AMC_SKIP_INVENTORY_OUT="$W/evidence/<mã>/skip-inventory.json" "$PY" -m pytest -q -p scripts.skip_inventory -p no:cacheprovider
"$PY" scripts/skip_inventory.py render "$W/evidence/<mã>/skip-inventory.json" --source '$W/evidence/<mã>/skip-inventory.json' --out docs/AMC-TEST-SKIP-INVENTORY.md
```

Số liệu ở mục "Phạm vi và số đo" ghi theo dòng cuối của log bộ test. Không được thêm dấu bỏ qua hay xfail để bảng đẹp hơn.
