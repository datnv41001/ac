"""Closing spec of run 40, generated from the spec of run 39; times of the red mutation runs are read from the logs.
Usage: r40_spec.py <r39.json> <W> <out r40.json>"""
import json
import re
import sys
from pathlib import Path

model, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
spec = json.loads(model.read_text(encoding="utf-8"))


def seconds(name, pattern=r"1 failed, 1 skipped in (\d+\.\d+)s"):
    """Duration of a red (mutated) run, from the pytest summary line, written the way the ledger writes durations."""
    return f"{float(re.search(pattern, (W / 'logs' / name).read_text(encoding='utf-8', errors='replace')).group(1)):.2f}".replace(".", ",")


spec.update(tag="r40", log_prefix="AD-05t", run=40, test_file="tests/test_clarification_proposal_scope.py")
E = spec["expect"]
E.update(head="f2efb24", record_commit_before="a89e30f", code_commit="f2efb24", code_commit_before="a89e30f")
E["default"] = {"passed": 669, "skipped": 372, "subtests": 43}
E["floor_before"] = {"old_passed": 668, "old_skipped": 371, "old_collected": 668 + 371}
E["new"] = {"functions": 1, "passed_added": 1, "skipped_added": 1}
E["postgres"] = {"log": "AD-05t-postgres.log", "passed": 2}
E["arms"] = {"L": {"log": "AD-05t-sqlite.log", "passed": 1, "failed": 0}}
spec["facts"] = {"remaining": 5, "partial": 1, "swept": 21, "single": 4, "mut_claim": seconds("AD-05t-mutation-claim-two-layers.log"),
                 "mut_brief": seconds("AD-05t-mutation-brief-three-layers.log"), "review8_run": 42}

ROUTE = "`…/business-workspace/marketing/clarifications/propose`"
DONE = "route đề xuất làm rõ đơn giá của dòng 3 có phép thử"
REST = ("còn {X[remaining]} thao tác chưa quét của dòng 3 (năm thao tác sản xuất studio), phần dư của `sandbox/commands` (chín trường mã chưa thử), "
        "phần dở của dòng 8, nhánh «khối đúng được chấp nhận» ở cấp SQL, các đường workforce còn lại của dòng 4 và dòng 7, các đường duyệt khác của dòng 2 "
        "và phần ghi tri thức giữa hai tenant")
LAYERS = ("Kiểm đột biến trên SQLite: {X[single]} đột biến từng lớp một đều để phép thử xanh, vì mỗi lớp bị bỏ thì lớp khác vẫn từ chối bằng 404 "
          "(điều kiện dữ kiện nằm trong lựa chọn; tra dữ kiện theo scope của kho tri thức; tra brief làm việc theo nhãn hiệu và người tạo, gọi lần thứ hai "
          "trong hàm dựng; bộ lọc tenant và khách hàng của không gian làm việc). Bỏ hai lớp của dữ kiện cùng lúc thì đỏ đúng ở dòng từ chối dữ kiện "
          "({X[mut_claim]} s; 409 thay cho 404); bỏ ba lớp của brief cùng lúc thì đỏ đúng ở dòng từ chối brief ({X[mut_brief]} s; 409 thay cho 404). "
          "Công cụ: `$W/tmp/r40_mutate_multi.py`.")

spec["matrix"] = [
    "Lượt {T[run]}: `{TEST}` — dòng 3, route " + ROUTE + " (thân `selection` và `correction`). Hai tenant, mỗi bên một brief bị chặn ở thẻ giá dùng đơn vị «service». "
    "`claim` thật của workspace kia trong `correction`, không nằm trong `selection.claims` → 404; `workspace_brief_id` thật của workspace kia hoặc không tồn tại "
    "trong `selection` → 404. Không ghi gì ở cả hai workspace, hộp thư người duyệt thương mại không có đề xuất; đối chứng dương: đề xuất đúng được nhận, gửi lại "
    "cho cùng kết quả. Từ chối tenant khác đã có ở `tests/test_c3_clarification.py`. SQLite {L[passed]} đạt, lab {P[passed]} đạt. " + LAYERS
    + " Ghi chú về kiểm kê: route này vào kiểm kê nhờ trường `workspace_brief_id`; trường `claim` cũng là mã định danh nhưng tên không kết thúc bằng `id`, "
    "và kiểm kê chỉ đọc trường ở tầng trên cùng của thân. Cần kiểm kê theo kiểu trường và đi vào mô hình lồng.",
    "",
]
spec["floor"] = ("Mặc định (SQLite): chạy lại ở lượt {at} ngày {T[today]} trên cây `{C[code]}` (thêm {S[functions]} phép thử của `{TEST}`, không đổi tệp dưới "
                 "`app/`): {D[collected]} phép thử thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s). So với "
                 "sàn trước đó ({OLD[old_passed]} đạt, {OLD[old_skipped]} bỏ qua): thêm {S[passed_added]} phép thử đạt và {S[skipped_added]} phép bỏ qua của tệp mới, vì "
                 "biến thể nhánh PostgreSQL của phép thử mới bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab ({P[passed]} đạt). "
                 "Lý do ghi ở trường 11 của phiếu AD-05.")
spec["swaps"] = [
    {"prefix": "| Milestone |",
     "old": "mã hồ sơ hoặc kế hoạch của campaign khách hàng khác trong thân yêu cầu không dùng được ở đây, đạt trên SQLite và PostgreSQL lab) |",
     "new": "mã hồ sơ hoặc kế hoạch của campaign khách hàng khác trong thân yêu cầu không dùng được ở đây, đạt trên SQLite và PostgreSQL lab; "
            + DONE + " từ lượt {at}: brief làm việc hoặc dữ kiện của nơi khác trong đề xuất không dùng được ở đây, đạt trên SQLite và PostgreSQL lab) |"},
    {"prefix": "| Lịch |",
     "old": "Ba mươi chín lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 10:49 ngày 12/12/2026, review kế tiếp sau ba lượt có tiến triển nữa",
     "new": "Bốn mươi lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 10:49 ngày 12/12/2026, review kế tiếp sau hai lượt có tiến triển nữa"},
    {"prefix": "| AD-05 |",
     "old": "; còn 6 thao tác của dòng 3 chưa quét (năm thao tác sản xuất studio, `clarifications/propose`), một thao tác quét một phần (`sandbox/commands`), phần dở của dòng 8,",
     "new": "; lượt {at} ngày {T[today]}: " + DONE + " ở `{TEST}` (`{C[code]}`), đạt trên SQLite và PostgreSQL lab; còn {X[remaining]} thao tác của dòng 3 chưa quét "
            "(năm thao tác sản xuất studio), một thao tác quét một phần (`sandbox/commands`), phần dở của dòng 8,"},
    {"prefix": "| Kiểm thử |",
     "old": "Mặc định 1039 phép thử trên SQLite: 668 đạt, 371 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 14:22 ngày 12/12/2026, cây `39b2cfb`;",
     "new": "Mặc định {D[collected]} phép thử trên SQLite: {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt (lượt {at} ngày {T[today]}, cây `{C[code]}`;"},
    {"prefix": "| Kế tiếp |",
     "old": "M3: AD-05 tiếp tục (6 thao tác còn lại của dòng 3 chưa quét và phần dư của `sandbox/commands`, rồi phần dở của dòng 8",
     "new": "M3: AD-05 tiếp tục ({X[remaining]} thao tác còn lại của dòng 3 chưa quét và phần dư của `sandbox/commands`, rồi phần dở của dòng 8"},
]
spec["replace"] = {
    "| Hạng mục đang làm |": (
        "| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: " + DONE + " ở `{TEST}` (`{C[code]}`): dữ kiện ngoài lựa chọn "
        "và brief làm việc của workspace khác trong đề xuất → 404, không ghi gì; đạt trên SQLite và PostgreSQL lab. Mỗi lớp từ chối bị bỏ riêng thì lớp khác vẫn giữ; "
        "bỏ hai lớp (dữ kiện) hoặc ba lớp (brief) cùng lúc thì phép thử đỏ. Việc dang, làm tiếp theo thứ tự rủi ro: " + REST + ". Ghi chú: kiểm kê của dòng 3 chọn trường "
        "theo tên kết thúc bằng `id` và chỉ ở tầng trên cùng của thân; trường như `claim` và trường trong mô hình lồng chưa được kiểm kê. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"),
    "| Việc kế |": (
        "| Việc kế | `AD-05` theo thứ tự rủi ro đã ghi ở review lần thứ ba và lần thứ tư (lưu trữ phần A): (0) kiểm kê lần ba của dòng 3 theo kiểu trường thay vì theo tên: "
        "đi vào mô hình lồng của thân (ví dụ `Selection.target`), lấy cả trường kiểu `Ref` và `Id` có tên không kết thúc bằng `id` (ví dụ `claim`), đối chiếu với 28 route "
        "trong `$W/evidence/AD-05/body-id-routes-v2.json`; route mới tìm thấy thì đọc phép thử có sẵn của route đó trước, rồi cập nhật danh sách ghim trong "
        "`tests/test_body_identifier_inventory.py` kèm tiêu chí mới. (1) năm thao tác chưa quét của dòng 3, nhóm sản xuất studio dưới "
        "`…/deliverables/<did>/studio/production/`: `<pid>/visits` và `<pid>/submissions` (qua `production_studios.intake`: `visit_id` phải là lượt mở trang của chính người gọi "
        "và của gói landing này, 409), `<pid>/storyboard-distributions` (`Commission`: `storyboard_document_id` tra trong tenant rồi bắt cùng campaign, khách và nhãn hiệu với "
        "landing, 404; lệch `expected_run_id` thì 412), `<pid>/storyboard-distributions/<ident>/visits` và `<ident>/submissions`; trước khi viết đọc `tests/test_storyboard_distribution.py` "
        "và `tests/test_production_studios.py` và chỉ quét phần thiếu; fixture nặng (`pool` của `tests/test_registry.py`, cần `AMC_MIGRATION_DSN` của lab PostgreSQL), nên dùng "
        "đột biến trong bộ nhớ nếu fixture cần adapter. (2) phần dư của `sandbox/commands`: chín trường chưa thử (`deliverable_id`, `rfq_id`, `session_id`, `appointment_id`, "
        "`assignee_id`, `package_id`, `product_id`, `proposal_id`, `review_id`) và mã hành động thật của campaign khác. (3) phần dở của dòng 8: các router ngoài `app/main.py`, "
        "phản hồi 422 của route ngoài xác thực; (4) bổ sung của phép thử ở cấp SQL: nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`, cần một run đã lưu có "
        "commission; (5) các đường workforce còn lại của dòng 4 và dòng 7 (registry binding, DAG); (6) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. "
        "Sau (0) đến (3): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao; khi đó sửa lại dòng blocker «sáu trong tám dòng…» ở mục 11, "
        "còn ghi trạng thái của lượt 00:22. Mỗi nhóm: đọc kiểm tra trong handler trước, từ chối ở mọi thao tác của nhóm, một phép đối chứng dương cho mỗi loại thân yêu cầu, chạy "
        "trên SQLite và PostgreSQL lab, hoặc ghi lý do vì sao một nhánh không áp dụng. Kiểm đột biến: `$W/tmp/code_mutate.py` với một tệp JSON cho một thay đổi, "
        "`$W/tmp/r40_mutate_multi.py` cho nhiều thay đổi cùng lúc; đột biến từng lớp mà phép thử còn xanh nghĩa là còn lớp khác giữ: bỏ thêm lớp cho tới khi đỏ, ghi lại số lớp "
        "và dòng đỏ; chú thích trong `new` phải đứng ngoài cặp ngoặc chưa đóng; nếu fixture của phép thử cần adapter thì đột biến trong bộ nhớ theo mẫu `$W/tmp/_diag_handoff.py`; "
        "đọc xem đỏ ở dòng nào trước khi ghi; không chạy đột biến bằng tệp khi bộ mặc định đang chạy. Route mới có mã trong thân làm `tests/test_body_identifier_inventory.py` đỏ: "
        "khi đó quét route đó hoặc ghi lý do rồi mới sửa danh sách ghim. Nếu chủ dự án duyệt G-8: soạn phiếu ở mục 8 cho đề tài đầu tiên của AD-20 rồi dành trọn một lượt cho đề tài đó. "
        "Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r40.json`, dựng bằng `$W/tmp/r40_spec.py`; quét bằng `$W/tmp/spec_scan.py`; đếm ô của từng dòng "
        "bảng bằng `$W/tmp/r38_check_preview.py`); văn bản sàn test phải giữ câu kết «Lý do ghi ở trường 11 của phiếu AD-05.»; `$W/tmp/run_close.py` với script của lượt cho lượt có "
        "review (mẫu `$W/tmp/r34.py`); chạy `--dry` và đọc bản xem trước rồi mới ghi. Review quản trị tám lượt mở ở lượt 42: lượt đó mở đầu bằng review, số liệu lấy bằng script "
        "(mẫu `$W/tmp/r34_facts.py`), rồi mới làm việc. Bài học chỉ ghi khi đổi được hành động của lượt sau. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` "
        "rồi `append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi `migrate` "
        "(hai container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng (xảy ra một lần ở lượt 31). Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. Chờ chủ dự án: "
        "XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7 và đề "
        "xuất G-8. Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |"),
    "| Lượt trước |": (
        "| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). " + DONE[0].upper()
        + DONE[1:] + " ở `{TEST}` (`{C[code]}`): dữ kiện ngoài lựa chọn và brief làm việc của workspace khác trong đề xuất → 404, không ghi gì ở cả hai workspace; đối chứng dương đạt. "
        "{X[single]} đột biến từng lớp để phép thử xanh; bỏ hai lớp của dữ kiện hoặc ba lớp của brief cùng lúc thì đỏ ở đúng dòng từ chối. Ghi chú: kiểm kê của dòng 3 chưa bắt trường "
        "kiểu `claim` và trường trong mô hình lồng. Không sửa mã sản phẩm. Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, "
        "{D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s) |"),
    "**Checkpoint cho lượt kế": (
        "**Checkpoint cho lượt kế (ghi lúc {at} ngày {T[today]}).** Việc ưu tiên: `AD-05`. Lượt kế làm kiểm kê lần ba của dòng 3 theo kiểu trường và mô hình lồng, rồi nhóm sản xuất studio; "
        "khóa lượt kế lấy bằng mã `AD-05`. Review quản trị tám lượt (lần thứ năm) mở ở lượt {X[review8_run]}, không phải lượt kế: lượt đó mở đầu bằng review, số liệu lấy bằng script. "
        "Bắt đầu bằng: dòng «Việc kế», "
        "mục 9, trường 6 và 15 của phiếu AD-05 ở mục 8, phần «Dòng thêm bởi AD-05» trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, danh sách route trong "
        "`tests/test_body_identifier_inventory.py`, và script kiểm kê `$W/tmp/r38_inventory.py`. Trước khi viết: đọc phép thử có sẵn của route (`tests/test_storyboard_distribution.py`, "
        "`tests/test_production_studios.py`) và chỉ quét phần thiếu. Việc kế: đọc kiểm tra trong handler trước khi viết; không gọi mô hình. Số liệu của các review lấy bằng script (thời gian "
        "theo dòng nhật ký, số commit và loại theo đường dẫn chạm vào), không chép tay; mẫu script: `$W/tmp/r34_facts.py`; đối chiếu hai dòng đếm ở mục 0 trước khi viết. Khâu chốt của lượt "
        "thêm phép thử: "
        "`$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r40.json`), chạy `--dry` trước; tham số đường dẫn viết dạng `<role>` (giữa hai dấu nhỏ hơn và lớn hơn), không dùng "
        "ngoặc nhọn; đếm ô của từng dòng bảng trong bản xem trước; tệp khóa che token lấy từ đầu ra của `run-status` (lọc dòng token), không lấy từ đầu ra của `run-begin`; kiểm đột biến: "
        "một thay đổi dùng `$W/tmp/code_mutate.py`, nhiều thay đổi dùng `$W/tmp/r40_mutate_multi.py`; đột biến từng lớp còn xanh thì bỏ thêm lớp cho tới khi đỏ ở dòng từ chối; fixture "
        "cần adapter thì đột biến trong bộ nhớ (mẫu `$W/tmp/_diag_handoff.py`); không chạy đột biến bằng tệp khi bộ mặc định đang chạy. Chạy ruff, phép thử nhắm tới trên SQLite và "
        "PostgreSQL lab, bộ mặc định khi có thay đổi mã. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` "
        "không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. "
        "Fingerprint runtime `APPROVED`. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py` hoặc "
        "`$W/tmp/test_run_close.py`, không viết công cụ chốt mới. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với "
        "thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới."),
}
spec["counters"] = [40, 40, 0, 10, 6, 7, "Sau review quản trị lần thứ tư; review gần nhất ở đầu lượt 10:49 ngày 12/12/2026"]
spec["brief"] = {
    "6. Scope": ("Tiến độ ở lượt {at} ngày {T[today]}: " + DONE + " (1 phép thử, commit `{C[code]}`), đạt trên SQLite và PostgreSQL lab. " + REST[0].upper() + REST[1:]
                 + ". Thêm việc: kiểm kê lần ba của dòng 3 theo kiểu trường và mô hình lồng, vì kiểm kê hiện tại chọn theo tên kết thúc bằng `id` và chỉ ở tầng trên cùng."),
    "10. Acceptance criteria": ("Tiến độ lượt {at}: dòng 3 đạt trọn cho {X[swept]} thao tác (thêm route đề xuất làm rõ đơn giá), một không áp dụng, một quét một phần "
                                "(`sandbox/commands`), chưa quét {X[remaining]} thao tác. Chưa đạt tiêu chí «mọi dòng thiếu có phép thử»; tiêu chí (2) còn phụ thuộc kiểm kê lần ba."),
    "11. Test requirements": ("Lý do số bỏ qua tăng thêm ở lượt {at}: 1 biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: "
                              "{P[passed]} đạt ({psec} s); nhánh SQLite: {L[passed]} đạt ({Lsec} s). " + LAYERS),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05t-sqlite.log`, `AD-05t-postgres.log`, `AD-05t-mutation-claim.log`, `AD-05t-mutation-brief.log`, "
                              "`AD-05t-mutation-store.log`, `AD-05t-mutation-owned.log` (bốn đột biến từng lớp, phép thử còn xanh), `AD-05t-mutation-brief-two-layers.log` (hai lớp, còn xanh), "
                              "`AD-05t-mutation-claim-two-layers.log` và `AD-05t-mutation-brief-three-layers.log` (đỏ ở dòng từ chối), `AD-05t-ruff.log`, `AD-05t-default.log`; "
                              "`$W/evidence/AD-05/` giữ bản sao của năm tệp `r40-mutation-*.json`, `r40_mutate_multi.py`, `r40_spec.py` và `r40.json`."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt kế làm kiểm kê lần ba của dòng 3 theo kiểu trường và mô hình lồng, rồi năm thao tác sản xuất studio, "
                                    "rồi phần dư của `sandbox/commands`; trước khi viết, đọc phép thử có sẵn của route; review quản trị tám lượt mở ở lượt {X[review8_run]}, lượt đó mở đầu "
                                    "bằng review; lab đang chạy (lược đồ 27), container mô hình không chạy."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + DONE[0].upper() + DONE[1:] + " ở `{TEST}` (`{C[code]}`): dữ kiện ngoài lựa chọn và brief làm việc của "
    "workspace khác trong đề xuất → 404, không ghi gì ở cả hai workspace; đối chứng dương đạt. {X[single]} đột biến từng lớp để phép thử xanh; bỏ hai lớp (dữ kiện) hoặc ba lớp (brief) "
    "cùng lúc thì đỏ ở đúng dòng từ chối. Ghi chú: kiểm kê của dòng 3 chưa bắt trường kiểu `claim` và trường trong mô hình lồng; kiểm kê lần ba là việc kế. Không gọi mô hình (container mô "
    "hình không chạy). Khâu chốt dùng script chung `test_run_close.py` với tệp đặc tả `r40.json`. | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: "
    "{D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt "
    "({psec} s); bốn đột biến từng lớp xanh, hai đột biến nhiều lớp đỏ ở dòng từ chối; `$W/logs/AD-05t-*` | Lượt kế: kiểm kê lần ba của dòng 3 theo kiểu trường, rồi năm thao tác sản xuất "
    "studio; rồi phần dư của `sandbox/commands` và phần dở của dòng 8; review quản trị tám lượt mở ở lượt 42 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập "
                   "{D[collected]}. `{TEST}`: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); bốn đột biến từng lớp còn xanh, hai đột biến nhiều lớp đỏ ở dòng từ chối |")
spec["lessons"] = [
    "Một phép thử âm vẫn xanh khi một lớp bị bỏ là dấu hiệu còn lớp khác giữ, không phải phép thử yếu. Trước khi ghi «đột biến đỏ»: bỏ từng lớp, rồi bỏ thêm lớp cho tới khi phép thử đỏ, "
    "ghi lại số lớp và dòng đỏ; một đột biến một lớp còn xanh phải được ghi là «còn lớp khác», không ghi là «đỏ».",
    "Kiểm kê endpoint theo tên trường kết thúc bằng `id` và chỉ ở tầng trên cùng của thân thì bỏ sót mã định danh mang tên khác (như `claim`) và trường trong mô hình lồng. Kiểm kê theo kiểu "
    "trường và đi vào mô hình lồng, rồi ghim danh sách.",
]
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", spec["facts"])
