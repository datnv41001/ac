"""Closing spec of run 39, generated from the model of run 38; times are read from the logs, nothing is copied by hand.
Usage: r39_spec.py <r38.json> <W> <out r39.json>"""
import json
import re
import sys
from pathlib import Path

model, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
spec = json.loads(model.read_text(encoding="utf-8"))


def seconds(name, pattern=r"1 failed, 1 skipped in (\d+\.\d+)s"):
    """Duration of the failing (mutated) run, from the pytest summary line."""
    return float(re.search(pattern, (W / "logs" / name).read_text(encoding="utf-8", errors="replace")).group(1))


spec.update(tag="r39", log_prefix="AD-05s", run=39, test_file="tests/test_business_desk_identifier_scope.py")
E = spec["expect"]
E.update(head="39b2cfb", record_commit_before="f1d52ce", code_commit="39b2cfb", code_commit_before="f1d52ce")
E["default"] = {"passed": 668, "skipped": 371, "subtests": 43}
E["floor_before"] = {"old_passed": 667, "old_skipped": 370, "old_collected": 1037}
E["new"] = {"functions": 1, "passed_added": 1, "skipped_added": 1}
E["postgres"] = {"log": "AD-05s-postgres.log", "passed": 2}
E["arms"] = {"L": {"log": "AD-05s-sqlite.log", "passed": 1, "failed": 0}}
def vietnamese(seconds_value):
    """A duration the way the ledger writes them: comma decimal, two places."""
    return f"{seconds_value:.2f}".replace(".", ",")


spec["facts"] = {"remaining": 6, "partial": 1, "swept": 20, "fields": 6, "tried": 4, "mut_record": vietnamese(seconds("AD-05s-mutation-record.log")),
                 "mut_plan": vietnamese(seconds("AD-05s-mutation-plan.log")), "review8_run": 42}

ROUTE = "`…/campaigns/<campaign_id>/business-desk/<role>/decisions`"
DONE = "route quyết định của bàn làm việc nghiệp vụ của dòng 3 có phép thử"
REST = ("còn {X[remaining]} thao tác chưa quét của dòng 3 (năm thao tác sản xuất studio, `marketing/clarifications/propose`), "
        "phần dư của `sandbox/commands` (chín trường mã chưa thử), phần dở của dòng 8, nhánh «khối đúng được chấp nhận» ở cấp SQL, "
        "các đường workforce còn lại của dòng 4 và dòng 7, các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant")
MUTATIONS = ("Kiểm đột biến trên SQLite: bỏ điều kiện mã hồ sơ khi tìm hồ sơ trong chiến dịch thì đỏ đúng ở dòng từ chối đầu tiên "
             "({X[mut_record]} s; 200 thay cho 404); bỏ phần so kế hoạch thì đỏ đúng ở dòng từ chối kế hoạch khác ({X[mut_plan]} s; "
             "409 thay cho 404: máy trạng thái vẫn từ chối ở lớp thứ hai, phép thử bắt được việc lớp thứ nhất bị mất). "
             "Lần chạy đầu của đột biến thứ nhất đỏ sai lý do (chú thích trong tệp đặc tả làm gãy cú pháp của mã bị đột biến); "
             "bỏ chú thích rồi chạy lại, cả hai đột biến chạy lại trên bản cuối của phép thử.")

spec["matrix"] = [
    "Lượt {T[run]}: `{TEST}` — dòng 3, route " + ROUTE + " (sáu trường mã: `appointment_id`, `assignee_id`, `entity_id`, `plan_id`, "
    "`request_id`, `rfq_id`). Hai khách hàng của cùng một tenant, mỗi campaign có kế hoạch đã duyệt, một lịch hẹn và một yêu cầu báo giá; "
    "người điều phối được cấp vai trò. `appointment_id` hoặc `rfq_id` thật của campaign khách hàng kia → 404; `plan_id` thật của campaign kia "
    "hoặc không tồn tại, kèm hồ sơ của campaign này → 404; `entity_id` của campaign kia trong phản hồi duyệt → 404. Không ghi gì ở cả hai "
    "campaign, hộp thư của hai vai đều không có phản hồi; bốn id yêu cầu vừa bị từ chối sau đó được nhận cho quyết định của campaign này (đối chứng dương). "
    "`assignee_id` của người xem của khách hàng kia, chưa được cấp vai → 409 đã có ở `tests/test_campaign_role_desk.py`. SQLite {L[passed]} đạt, lab {P[passed]} đạt. "
    + MUTATIONS + " Lượt này thử bốn trường; `assignee_id` do phép thử có sẵn giữ, `request_id` qua việc dùng lại id đã bị từ chối.",
    "",
]
spec["floor"] = ("Mặc định (SQLite): chạy lại ở lượt {at} ngày {T[today]} trên cây `{C[code]}` (thêm {S[functions]} phép thử của `{TEST}`, "
                 "không đổi tệp dưới `app/`): {D[collected]} phép thử thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, "
                 "{D[subtests]} subtest đạt ({sec} s). So với sàn trước đó ({OLD[old_passed]} đạt, {OLD[old_skipped]} bỏ qua): thêm "
                 "{S[passed_added]} phép thử đạt và {S[skipped_added]} phép bỏ qua của tệp mới, vì biến thể nhánh PostgreSQL của phép thử mới bỏ qua "
                 "khi `AMC_TEST_PG` không đặt, như các phép thử khác dùng fixture `api`; nhánh đó đo riêng trên lab ({P[passed]} đạt). "
                 "Lý do ghi ở trường 11 của phiếu AD-05.")
spec["swaps"] = [
    {"prefix": "| Milestone |",
     "old": "kiểm kê lại ở lượt 13:55 ghi 28 route nhận mã từ thân và danh sách này được ghim trong một phép thử của bộ mặc định) |",
     "new": "kiểm kê lại ở lượt 13:55 ghi 28 route nhận mã từ thân và danh sách này được ghim trong một phép thử của bộ mặc định; "
            + DONE + " từ lượt {at}: mã hồ sơ hoặc kế hoạch của campaign khách hàng khác trong thân yêu cầu không dùng được ở đây, "
            "đạt trên SQLite và PostgreSQL lab) |"},
    {"prefix": "| Lịch |",
     "old": "Ba mươi tám lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 10:49 ngày 12/12/2026, review kế tiếp sau bốn lượt có tiến triển nữa",
     "new": "Ba mươi chín lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 10:49 ngày 12/12/2026, review kế tiếp sau ba lượt có tiến triển nữa"},
    {"prefix": "| AD-05 |",
     "old": "; còn 7 thao tác của dòng 3 chưa quét (năm thao tác sản xuất studio, `clarifications/propose`, `business-desk/<role>/decisions`), "
            "một thao tác quét một phần (`sandbox/commands`), phần dở của dòng 8,",
     "new": "; lượt {at} ngày {T[today]}: " + DONE + " ở `{TEST}` (`{C[code]}`), đạt trên SQLite và PostgreSQL lab; còn {X[remaining]} thao tác của "
            "dòng 3 chưa quét (năm thao tác sản xuất studio, `clarifications/propose`), một thao tác quét một phần (`sandbox/commands`), phần dở của dòng 8,"},
    {"prefix": "| Kiểm thử |",
     "old": "Mặc định 1037 phép thử trên SQLite: 667 đạt, 370 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 13:55 ngày 12/12/2026, cây `83bdb35`;",
     "new": "Mặc định {D[collected]} phép thử trên SQLite: {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt "
            "(lượt {at} ngày {T[today]}, cây `{C[code]}`;"},
    {"prefix": "| Kế tiếp |",
     "old": "M3: AD-05 tiếp tục (7 thao tác còn lại của dòng 3 chưa quét và phần dư của `sandbox/commands`, rồi phần dở của dòng 8",
     "new": "M3: AD-05 tiếp tục ({X[remaining]} thao tác còn lại của dòng 3 chưa quét và phần dư của `sandbox/commands`, rồi phần dở của dòng 8"},
]
spec["replace"] = {
    "| Hạng mục đang làm |": (
        "| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: " + DONE + " ở `{TEST}` (`{C[code]}`): "
        "mã hồ sơ, kế hoạch và mã hồ sơ trong phản hồi duyệt của campaign khách hàng khác trong cùng tenant → 404, không ghi gì; đạt trên SQLite "
        "và PostgreSQL lab. Việc dang, làm tiếp theo thứ tự rủi ro: " + REST + ". `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"),
    "| Việc kế |": (
        "| Việc kế | `AD-05` theo thứ tự rủi ro đã ghi ở review lần thứ ba và lần thứ tư (lưu trữ phần A), danh sách theo kiểm kê ở "
        "`$W/evidence/AD-05/body-id-routes-v2.json`: (1) {X[remaining]} thao tác chưa quét của dòng 3 — trước khi viết, đọc phép thử có sẵn của "
        "route trong repo và chỉ quét phần thiếu: (a) `…/business-workspace/marketing/clarifications/propose` (đã có phép thử từ chối tenant khác "
        "ở `tests/test_c3_clarification.py`; còn thiếu: `workspace_brief_id` của scope khác trong `selection`, `claim` ngoài `selection.claims`; "
        "handler `app/c3_projection.py` hàm `propose_unit` rồi `app/c3_clarification.py` hàm `propose`; fixture `internal_workspace` và "
        "`start_recovery` của case `service-01`); (b) nhóm sản xuất studio, năm thao tác dưới `…/deliverables/<did>/studio/production/`: `<pid>/visits` "
        "và `<pid>/submissions` (qua `production_studios.intake`: `visit_id` phải là lượt mở trang của chính người gọi và của gói landing này, 409), "
        "`<pid>/storyboard-distributions` (`Commission`: `storyboard_document_id` tra trong tenant rồi bắt cùng campaign, khách và nhãn hiệu với "
        "landing, 404; lệch `expected_run_id` thì 412), `<pid>/storyboard-distributions/<ident>/visits` và `<ident>/submissions`; fixture nặng "
        "(`pool` của `tests/test_registry.py`, cần `AMC_MIGRATION_DSN` của lab PostgreSQL; `tests/test_storyboard_distribution.py`, "
        "`tests/test_production_studios.py`), nên đọc fixture trước và dùng đột biến trong bộ nhớ nếu fixture cần adapter. (2) phần dư của "
        "`sandbox/commands`: chín trường chưa thử (`deliverable_id`, `rfq_id`, `session_id`, `appointment_id`, `assignee_id`, `package_id`, "
        "`product_id`, `proposal_id`, `review_id`) và mã hành động thật của campaign khác. (3) phần dở của dòng 8: các router ngoài `app/main.py`, "
        "phản hồi 422 của route ngoài xác thực; (4) bổ sung của phép thử ở cấp SQL: nhánh «khối đúng được chấp nhận» của chính sách "
        "`review_plan_context`, cần một run đã lưu có commission; (5) các đường workforce còn lại của dòng 4 và dòng 7 (registry binding, DAG); "
        "(6) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. Sau (1) đến (3): đối chiếu năm tiêu chí của M3 ở mục 9, viết "
        "báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao; khi đó sửa lại dòng blocker «sáu trong tám dòng…» ở mục 11, còn ghi trạng thái của lượt 00:22. "
        "Mỗi nhóm: đọc kiểm tra trong handler trước, từ chối ở mọi thao tác của nhóm, một phép đối chứng dương cho mỗi loại thân yêu cầu, chạy trên "
        "SQLite và PostgreSQL lab, hoặc ghi lý do vì sao một nhánh không áp dụng. Kiểm đột biến: `$W/tmp/code_mutate.py` với một tệp JSON, nằm trên "
        "đường được thử; chú thích trong `new` phải đứng ngoài cặp ngoặc chưa đóng; nếu fixture của phép thử cần adapter thì đột biến trong bộ nhớ "
        "theo mẫu `$W/tmp/_diag_handoff.py`; đọc xem đỏ ở dòng nào trước khi ghi; không chạy đột biến bằng tệp khi bộ mặc định đang chạy. Route mới "
        "có mã trong thân làm `tests/test_body_identifier_inventory.py` đỏ: khi đó quét route đó hoặc ghi lý do rồi mới sửa danh sách ghim. Nếu chủ "
        "dự án duyệt G-8: soạn phiếu ở mục 8 cho đề tài đầu tiên của AD-20 rồi dành trọn một lượt cho đề tài đó. Khâu chốt: `$W/tmp/test_run_close.py` "
        "với một tệp đặc tả JSON (mẫu `$W/tmp/r39.json`, dựng bằng `$W/tmp/r39_spec.py`; quét bằng `$W/tmp/spec_scan.py`; đếm ô của từng dòng bảng "
        "bằng `$W/tmp/r38_check_preview.py`); văn bản sàn test phải giữ câu kết «Lý do ghi ở trường 11 của phiếu AD-05.»; `$W/tmp/run_close.py` với "
        "script của lượt cho lượt có review (mẫu `$W/tmp/r34.py`); chạy `--dry` và đọc bản xem trước rồi mới ghi. Bài học chỉ ghi khi đổi được hành "
        "động của lượt sau. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc "
        "adapter, và nhánh PostgreSQL của các tệp liên quan. Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi `migrate` (hai "
        "container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng (xảy ra một lần ở lượt 31). Dòng 6 chờ AD-52, dòng 5 chờ "
        "bộ nhận webhook. Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, "
        "AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7 và đề xuất G-8. Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu "
        "trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |"),
    "| Lượt trước |": (
        "| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong "
        "lượt này). " + DONE[0].upper() + DONE[1:] + " ở `{TEST}` (`{C[code]}`): {X[fields]} trường mã của route " + ROUTE + "; hai khách hàng của "
        "cùng một tenant; lượt này thử {X[tried]} trường (`appointment_id`, `rfq_id`, `plan_id`, `entity_id`) và việc dùng lại id yêu cầu đã bị từ chối; "
        "mã thật của campaign khách hàng khác → 404, không ghi gì ở cả hai campaign; đối chứng dương đạt. `assignee_id` đã do `tests/test_campaign_role_desk.py` "
        "giữ (409). Phép thử có sẵn của `clarifications/propose` đã có phép thử từ chối tenant khác, route này còn hai trường hợp thiếu. Không sửa mã "
        "sản phẩm. Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, {D[subtests]} subtest đạt "
        "({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s). Sửa dòng «Lab» ở mục 0 theo phép đo |"),
    "| Lab |": (
        "| Lab | Đo lúc 14:05 ngày 12/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27); `amc-auto-model` không chạy, chỉ dựng lại bằng "
        "`model-up` khi phiếu ở mục 8 cho phép gọi mô hình. Dòng này ghi «hai container đang chạy» trong khi phần bàn giao từ lượt 08:54 ngày "
        "12/12/2026 ghi «container mô hình không chạy»; sửa ở lượt {at} |"),
    "**Checkpoint cho lượt kế": (
        "**Checkpoint cho lượt kế (ghi lúc {at} ngày {T[today]}).** Việc ưu tiên: `AD-05`, {X[remaining]} thao tác chưa quét của dòng 3, bắt đầu bằng "
        "`clarifications/propose` (hai trường hợp thiếu) rồi nhóm sản xuất studio; khóa lượt kế lấy bằng mã `AD-05`. Bắt đầu bằng: dòng «Việc kế», mục 9, "
        "trường 6 và 15 của phiếu AD-05 ở mục 8, phần «Dòng thêm bởi AD-05» trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, danh sách route trong "
        "`tests/test_body_identifier_inventory.py`. Trước khi viết: đọc phép thử có sẵn của route (`tests/test_storyboard_distribution.py`, "
        "`tests/test_production_studios.py`, `tests/test_c3_clarification.py`) và chỉ quét phần thiếu. Việc kế: đọc kiểm tra trong handler trước khi "
        "viết; không gọi mô hình. Review quản trị 8 mở ở lượt {X[review8_run]}; số liệu của các review lấy bằng script (thời gian theo dòng nhật ký, số "
        "commit và loại theo đường dẫn chạm vào), không chép tay; mẫu script: `$W/tmp/r34_facts.py`; đối chiếu hai dòng đếm ở mục 0 trước khi viết. "
        "Khâu chốt của lượt thêm phép thử: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r39.json`), chạy `--dry` trước; tham số "
        "đường dẫn viết dạng `<role>` (giữa hai dấu nhỏ hơn và lớn hơn), không dùng ngoặc nhọn; đếm ô của từng dòng bảng trong bản xem trước; tệp khóa che token lấy từ đầu ra của "
        "`run-status` (lọc dòng token), không lấy từ đầu ra của `run-begin`; kiểm đột biến dùng `$W/tmp/code_mutate.py` với một tệp JSON, nằm trên đúng "
        "đường được thử và phải làm đỏ ở dòng từ chối, hoặc đột biến trong bộ nhớ khi fixture cần adapter (mẫu `$W/tmp/_diag_handoff.py`); không chạy "
        "đột biến bằng tệp khi bộ mặc định đang chạy. Chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định khi có thay đổi mã. Không "
        "có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy "
        "khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm "
        "cả giá trị mật. Fingerprint runtime `APPROVED`. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng "
        "`$W/tmp/run_close.py` hoặc `$W/tmp/test_run_close.py`, không viết công cụ chốt mới. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng "
        "`git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ "
        "dự án, không tự tạo lịch mới."),
}
spec["counters"] = [39, 39, 0, 10, 5, 6, "Sau review quản trị lần thứ tư; review gần nhất ở đầu lượt 10:49 ngày 12/12/2026"]
spec["brief"] = {
    "6. Scope": ("Tiến độ ở lượt {at} ngày {T[today]}: " + DONE + " (1 phép thử, commit `{C[code]}`), đạt trên SQLite và PostgreSQL lab. "
                 + REST[0].upper() + REST[1:] + "."),
    "10. Acceptance criteria": ("Tiến độ lượt {at}: dòng 3 đạt trọn cho {X[swept]} thao tác (thêm route quyết định của bàn làm việc nghiệp vụ), một không "
                                "áp dụng, một quét một phần (`sandbox/commands`), chưa quét {X[remaining]} thao tác. Chưa đạt tiêu chí «mọi dòng thiếu có phép thử»."),
    "11. Test requirements": ("Lý do số bỏ qua tăng thêm ở lượt {at}: 1 biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; "
                              "nhánh đó đo riêng trên lab: {P[passed]} đạt ({psec} s); nhánh SQLite: {L[passed]} đạt ({Lsec} s). " + MUTATIONS),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05s-sqlite.log`, `AD-05s-postgres.log`, `AD-05s-mutation-record.log` (đỏ ở đột biến đúng), "
                              "`AD-05s-mutation-plan.log` (đỏ ở đột biến đúng), `AD-05s-ruff.log`, `AD-05s-default.log`; `$W/evidence/AD-05/` giữ bản sao của "
                              "`r39-mutation-record.json`, `r39-mutation-plan.json`, `r39_spec.py` và `r39.json`."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế làm {X[remaining]} thao tác chưa quét của dòng 3, bắt đầu bằng "
                                    "`clarifications/propose` (hai trường hợp thiếu), rồi nhóm sản xuất studio, rồi phần dư của `sandbox/commands`; trước khi "
                                    "viết, đọc phép thử có sẵn của route; lab đang chạy (lược đồ 27), container mô hình không chạy; review quản trị 8 mở ở lượt "
                                    "{X[review8_run]}."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + DONE[0].upper() + DONE[1:] + " ở `{TEST}` (`{C[code]}`): {X[fields]} trường mã của route "
    + ROUTE + "; lượt này thử {X[tried]} trường; mã thật của campaign khách hàng khác trong cùng tenant → 404, không ghi gì ở cả hai campaign; đối chứng "
    "dương đạt. Phát hiện khi đọc phép thử có sẵn: hai route từng ghi «chưa quét» đã có phép thử từ chối; `clarifications/propose` còn hai trường hợp "
    "thiếu. Không gọi mô hình (container mô hình không chạy). Sửa dòng «Lab» ở mục 0. Khâu chốt dùng script chung `test_run_close.py` với tệp đặc tả "
    "`r39.json`. | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, "
    "{D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt "
    "({psec} s); hai đột biến đỏ ở dòng từ chối; `$W/logs/AD-05s-*` | Lượt kế: {X[remaining]} thao tác chưa quét của dòng 3 (`clarifications/propose`, "
    "năm thao tác sản xuất studio), rồi phần dư của `sandbox/commands`; rồi phần dở của dòng 8 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest "
                   "đạt ({sec} s); thu thập {D[collected]}. `{TEST}`: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); hai đột biến đỏ ở "
                   "dòng từ chối |")
spec["lessons"] = [
    "Trước khi ghi một route là «chưa quét», đọc phép thử có sẵn của route đó trong repo. Kiểm kê ghi bảy thao tác chưa quét, nhưng hai trong đó đã có "
    "phép thử trong bộ mặc định (từ chối tenant khác, vai trò sai, người được gán không đủ điều kiện); phần thật sự thiếu chỉ là mã thật của scope khác "
    "trong thân. Quét phần thiếu và ghi rõ phần nào đã có ở phép thử nào.",
]
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", spec["facts"])
