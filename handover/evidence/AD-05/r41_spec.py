"""Closing spec of run 41, generated from the spec of run 40; the counts come from the inventory files.
Usage: r41_spec.py <r40.json> <second inventory json> <third inventory json> <out r41.json>"""
import json
import sys
from pathlib import Path

model, second, third, out = (Path(name) for name in sys.argv[1:5])
spec = json.loads(model.read_text(encoding="utf-8"))
v2 = {(r["method"].upper(), r["path"]): r for r in json.loads(second.read_text(encoding="utf-8")) if r["ids"]}
v3 = {(r["method"].upper(), r["path"]): r["fields"] for r in json.loads(third.read_text(encoding="utf-8")) if r["fields"]}
old_rule = lambda where: where.split(".")[-1].endswith("id") or where.split(".")[-1].endswith("_ids")
NEW = {key: fields for key, fields in v3.items() if key not in v2}
MORE = {key: [w for w in fields if not old_rule(w)] for key, fields in v3.items() if key in v2 and "sandbox/commands" not in key[1]
        and any(not old_rule(w) for w in fields)}
assert len(v2) == 28 and len(v3) == 39 and len(NEW) == 11 and len(MORE) == 7, (len(v2), len(v3), len(NEW), len(MORE))

spec.update(tag="r41", log_prefix="AD-05u", run=41, test_file="tests/test_body_identifier_inventory.py", matrix_names_test=True)
E = spec["expect"]
E.update(head="3aa97b5", record_commit_before="cd08d28", code_commit="3aa97b5", code_commit_before="cd08d28")
E["default"] = {"passed": 669, "skipped": 372, "subtests": 43}
E["floor_before"] = {"old_passed": 669, "old_skipped": 372, "old_collected": 669 + 372}
E["new"] = {"functions": 1, "passed_added": 0, "skipped_added": 0}
E["postgres"] = {"log": "AD-05u-postgres.log", "passed": 1}
E["arms"] = {"L": {"log": "AD-05u-sqlite.log", "passed": 1, "failed": 0}}
spec["facts"] = {"operations": 80, "routes": len(v3), "fields": sum(len(f) for f in v3.values()), "nested": sum(1 for f in v3.values() for w in f if "." in w),
                 "old_routes": len(v2), "new_routes": len(NEW), "new_fields": sum(len(f) for f in NEW.values()), "more_routes": len(MORE),
                 "more_fields": sum(len(f) for f in MORE.values()), "unswept": 5 + len(NEW), "swept": 21, "partial": 1, "review8_run": 42, "since8": 7}

THIRD = ("kiểm kê lần ba của dòng 3 theo kiểu trường và mô hình lồng: {X[routes]} route nhận mã định danh từ thân với {X[fields]} trường, "
         "trong đó {X[nested]} trường nằm trong mô hình lồng; với tiêu chí cũ phép đọc này tái lập đúng {X[old_routes]} route của kiểm kê hai")
# The matrix paragraph names the third inventory in its first sentence; its figures follow without the name a second time.
FIGURES = THIRD.partition(": ")[2]
STATE = ("theo kiểm kê ba: 21 thao tác đã quét theo tiêu chí cũ, 1 không áp dụng, 1 quét một phần (`sandbox/commands`), "
         "{X[unswept]} thao tác chưa có phép thử dòng 3 ghi trong ma trận (năm thao tác sản xuất studio và {X[new_routes]} route mới tìm thấy)")
MORE_CLAUSE = ("{X[more_routes]} route đã quét còn {X[more_fields]} trường không bị quy tắc tên bắt, chưa đối chiếu với phép thử")


def sentence(text):
    """The same text, starting a sentence."""
    return text[0].upper() + text[1:]
NEW_LIST = ("nhóm tri thức (`knowledge/claim-desk/drafts` với `source_revision`, `subject` và các mã trong `assertion`; `knowledge/previews`; "
            "`knowledge/revisions`; `knowledge/revisions/<revision_id>/events`; `company-objectives`; `…/catalog/items`), "
            "nhóm không gian làm việc (`business-workspace/briefs`; `clarifications/approve`; `business-desk/grants`), "
            "nhóm workforce (`workforce/briefs/<bid>/run`; `workforce/runs/<rid>/storyboard-edition`)")
MORE_LIST = ("`claim`, `claims`, `guidelines`, `kpi`, `market` ở `clarifications/propose`, `marketing/manifests`, `marketing/readiness`; "
             "`previous_receipt` ở `knowledge/authorize`; `qualification_revision` ở `content-evidence/research-instructions`, `content-evidence/resolutions`, "
             "`studio/content-handoff`")

spec["matrix"] = [
    "Kiểm kê lần ba của lượt {T[run]}: tiêu chí rộng hơn — một trường là mã định danh khi tên kết thúc bằng `id` hoặc `_ids`, hoặc khi kiểu của trường "
    "nói lên điều đó bất kể tên (tham chiếu 36 ký tự, hoặc mẫu `Id`), và phép đọc đi vào mô hình lồng của thân. Trên {X[operations]} thao tác ghi: " + FIGURES
    + ". So với kiểm kê hai: thêm {X[new_routes]} route với {X[new_fields]} trường — " + NEW_LIST + "; " + MORE_CLAUSE + " (" + MORE_LIST
    + "). Danh sách route và trường được ghim trong `{TEST}` (`{C[code]}`): route mới hoặc trường mới làm phép thử đỏ cho tới khi được quét hoặc có lý do "
    "ghi rõ (đã kiểm bằng thay đổi trong bộ nhớ: thêm một route có mã trong mô hình lồng, tên không đuôi `id` → đỏ, nêu đúng route; thêm một trường mã vào "
    "route có sẵn → đỏ, nêu đúng route và trường; log `AD-05u-diag.log`). Lượt này không có phép thử âm mới. Trạng thái dòng 3: " + STATE + ".",
    "",
]
spec["floor"] = ("Mặc định (SQLite): chạy lại ở lượt {at} ngày {T[today]} trên cây `{C[code]}` (viết lại `{TEST}`, không đổi tệp dưới `app/`): "
                 "{D[collected]} phép thử thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s). So với sàn "
                 "trước đó ({OLD[old_passed]} đạt, {OLD[old_skipped]} bỏ qua): không đổi, vì phép thử ghim kiểm kê được viết lại chứ không thêm phép thử; "
                 "phép thử đó chạy một lần trên cả hai nhánh (lab: {P[passed]} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")
spec["swaps"] = [
    {"prefix": "| Milestone |",
     "old": "route đề xuất làm rõ đơn giá của dòng 3 có phép thử từ lượt 14:43: brief làm việc hoặc dữ kiện của nơi khác trong đề xuất không dùng được ở đây, đạt trên SQLite và PostgreSQL lab) |",
     "new": "route đề xuất làm rõ đơn giá của dòng 3 có phép thử từ lượt 14:43: brief làm việc hoặc dữ kiện của nơi khác trong đề xuất không dùng được ở đây, "
            "đạt trên SQLite và PostgreSQL lab; " + THIRD + "; route và trường được ghim trong một phép thử của bộ mặc định) |"},
    {"prefix": "| Lịch |",
     "old": "Bốn mươi lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 10:49 ngày 12/12/2026, review kế tiếp sau hai lượt có tiến triển nữa",
     "new": "Bốn mươi một lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 10:49 ngày 12/12/2026, review kế tiếp sau một lượt có tiến triển nữa"},
    {"prefix": "| AD-05 |",
     "old": "; còn 5 thao tác của dòng 3 chưa quét (năm thao tác sản xuất studio), một thao tác quét một phần (`sandbox/commands`), phần dở của dòng 8,",
     "new": "; lượt {at} ngày {T[today]}: " + THIRD + ", ghim trong `{TEST}` (`{C[code]}`); chưa có phép thử dòng 3 ghi trong ma trận cho {X[unswept]} thao tác "
            "(năm thao tác sản xuất studio và {X[new_routes]} route mới tìm thấy), một thao tác quét một phần (`sandbox/commands`), {X[more_routes]} route đã quét "
            "còn {X[more_fields]} trường mã chưa đối chiếu, phần dở của dòng 8,"},
    {"prefix": "| Kiểm thử |",
     "old": "Mặc định 1041 phép thử trên SQLite: 669 đạt, 372 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 14:43 ngày 12/12/2026, cây `f2efb24`;",
     "new": "Mặc định {D[collected]} phép thử trên SQLite: {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt (lượt {at} ngày {T[today]}, cây `{C[code]}`;"},
    {"prefix": "| Kế tiếp |",
     "old": "M3: AD-05 tiếp tục (5 thao tác còn lại của dòng 3 chưa quét và phần dư của `sandbox/commands`, rồi phần dở của dòng 8",
     "new": "M3: AD-05 tiếp tục ({X[unswept]} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {X[more_fields]} trường mã chưa đối chiếu, rồi phần dở của dòng 8"},
]
spec["replace"] = {
    "| Hạng mục đang làm |": (
        "| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: " + THIRD + ". " + sentence(STATE) + "; " + MORE_CLAUSE
        + ". Danh sách {X[routes]} route và {X[fields]} trường được ghim trong `{TEST}` (`{C[code]}`), một phép thử của bộ mặc định; "
        "không có phép thử âm mới trong lượt này. Việc dang, làm tiếp theo thứ tự rủi ro: " + NEW_LIST + "; rồi " + MORE_LIST + "; rồi năm thao tác sản xuất studio; "
        "rồi phần dư của `sandbox/commands` (chín trường mã chưa thử và ba trường chưa từng được đọc: `actor_key`, `details.schema_id`, `lines.allocation_id`); "
        "phần dở của dòng 8; nhánh «khối đúng được chấp nhận» của chính sách; các đường workforce còn lại của dòng 4 và dòng 7; các đường duyệt khác của dòng 2; "
        "phần ghi tri thức giữa hai tenant. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"),
    "| Việc kế |": (
        "| Việc kế | `AD-05`. Lượt 42 mở đầu bằng review quản trị tám lượt (lần thứ năm): sau lượt này bộ đếm «từ review 8» là {X[since8]}, nên lượt 42 là lượt thứ tám. "
        "Số liệu lấy bằng script (thời gian theo dòng nhật ký, số commit và loại theo đường dẫn chạm vào; mẫu `$W/tmp/r34_facts.py`), kết luận ghi vào lưu trữ phần A, "
        "đặt lại bộ đếm; rồi mới làm việc. Thứ tự rủi ro sau review, mỗi nhóm đọc phép thử có sẵn của route trước khi viết và chỉ quét phần thiếu: "
        "(1) {X[new_routes]} route mới tìm thấy — " + NEW_LIST + "; danh sách trường ở `$W/evidence/AD-05/body-id-routes-v3.json`; "
        "(2) {X[more_fields]} trường chưa đối chiếu ở {X[more_routes]} route đã quét — " + MORE_LIST + "; "
        "(3) năm thao tác sản xuất studio dưới `…/deliverables/<did>/studio/production/` (`<pid>/visits` và `<pid>/submissions`: `visit_id` phải là lượt mở trang của "
        "chính người gọi và của gói landing này, 409; `<pid>/storyboard-distributions`: `storyboard_document_id` tra trong tenant rồi bắt cùng campaign, khách và nhãn hiệu "
        "với landing, 404, lệch `expected_run_id` thì 412; `<pid>/storyboard-distributions/<ident>/visits` và `<ident>/submissions`; đọc `tests/test_storyboard_distribution.py` "
        "và `tests/test_production_studios.py` trước; fixture nặng (`pool` của `tests/test_registry.py`), đột biến trong bộ nhớ nếu fixture cần adapter); "
        "(4) phần dư của `sandbox/commands`; (5) phần dở của dòng 8: các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực; (6) bổ sung của phép thử ở cấp SQL: "
        "nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`; (7) các đường workforce còn lại của dòng 4 và dòng 7; (8) các đường duyệt khác của dòng 2 và "
        "phần ghi tri thức giữa hai tenant. Sau (1) đến (5): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao; khi đó sửa lại dòng "
        "blocker «sáu trong tám dòng…» ở mục 11. Mỗi nhóm: đọc kiểm tra trong handler trước, từ chối ở mọi thao tác của nhóm, một phép đối chứng dương cho mỗi loại thân yêu cầu, "
        "chạy trên SQLite và PostgreSQL lab, hoặc ghi lý do vì sao một nhánh không áp dụng. Kiểm đột biến: một thay đổi dùng `$W/tmp/code_mutate.py`, nhiều thay đổi dùng "
        "`$W/tmp/r40_mutate_multi.py`; đột biến từng lớp còn xanh nghĩa là còn lớp khác giữ: bỏ thêm lớp cho tới khi đỏ, ghi lại số lớp và dòng đỏ; fixture cần adapter thì "
        "đột biến trong bộ nhớ (mẫu `$W/tmp/_diag_handoff.py`); không chạy đột biến bằng tệp khi bộ mặc định đang chạy. Route mới hoặc trường mã mới làm `{TEST}` đỏ: khi đó "
        "quét route hoặc trường đó, hoặc ghi lý do, rồi mới sửa bảng ghim. Nếu chủ dự án duyệt G-8: soạn phiếu ở mục 8 cho đề tài đầu tiên của AD-20 rồi dành trọn một lượt "
        "cho đề tài đó. Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r41.json`, dựng bằng `$W/tmp/r41_spec.py`; quét bằng `$W/tmp/spec_scan.py`; "
        "đếm ô của từng dòng bảng bằng `$W/tmp/r38_check_preview.py`; khi tệp phép thử đã có trong ma trận thì đặc tả phải khai báo `matrix_names_test`); văn bản sàn test "
        "phải giữ câu kết «Lý do ghi ở trường 11 của phiếu AD-05.»; `$W/tmp/run_close.py` với script của lượt cho lượt có review (mẫu `$W/tmp/r34.py`); chạy `--dry` và đọc "
        "bản xem trước rồi mới ghi. Bài học chỉ ghi khi đổi được hành động của lượt sau. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi "
        "`append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi "
        "`migrate` (hai container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng (xảy ra một lần ở lượt 31). Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận "
        "webhook. Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách "
        "đọc câu cổng), đề xuất G-7 và đề xuất G-8. Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); "
        "thứ tự nâng cấp (AD-45). |"),
    "| Lượt trước |": (
        "| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này), không có phép thử âm mới. "
        + THIRD[0].upper() + THIRD[1:] + " (tệp `body-id-routes-v3.json` trong `$W/evidence/AD-05/`). So với kiểm kê hai: thêm {X[new_routes]} route với {X[new_fields]} trường; "
        "{X[more_routes]} route đã quét còn {X[more_fields]} trường không bị quy tắc tên bắt. Danh sách {X[routes]} route và {X[fields]} trường được ghim trong `{TEST}` (`{C[code]}`); "
        "kiểm bằng thay đổi trong bộ nhớ: route mới → đỏ, trường mới → đỏ. " + STATE[0].upper() + STATE[1:] + ". Không sửa mã sản phẩm. Bộ mặc định trên cây `{C[code]}`: "
        "{D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, {D[subtests]} subtest đạt ({sec} s); phép thử ghim: SQLite {L[passed]} đạt ({Lsec} s), "
        "lab {P[passed]} đạt ({psec} s) |"),
    "**Checkpoint cho lượt kế": (
        "**Checkpoint cho lượt kế (ghi lúc {at} ngày {T[today]}).** Lượt 42 mở đầu bằng review quản trị tám lượt (lần thứ năm), rồi làm việc theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. "
        "Bắt đầu bằng: dòng «Việc kế», mục 9, trường 6 và 15 của phiếu AD-05 ở mục 8, phần «Dòng thêm bởi AD-05» trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, bảng ghim trong "
        "`{TEST}`, tệp `$W/evidence/AD-05/body-id-routes-v3.json`, và `$W/tmp/r34.py` với `$W/tmp/r34_facts.py` cho review. Trước khi viết phép thử cho một route: đọc phép thử có sẵn "
        "của route đó và chỉ quét phần thiếu. Việc kế: đọc kiểm tra trong handler trước khi viết; không gọi mô hình. Số liệu của review lấy bằng script, không chép tay; đối chiếu hai "
        "dòng đếm ở mục 0 trước khi viết. Khâu chốt của lượt thêm phép thử: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r41.json`), chạy `--dry` trước; tham số "
        "đường dẫn viết dạng `<role>` (giữa hai dấu nhỏ hơn và lớn hơn), không dùng ngoặc nhọn; đếm ô của từng dòng bảng trong bản xem trước; tệp khóa che token lấy từ đầu ra của "
        "`run-status` (lọc dòng token), không lấy từ đầu ra của `run-begin`; kiểm đột biến: một thay đổi dùng `$W/tmp/code_mutate.py`, nhiều thay đổi dùng `$W/tmp/r40_mutate_multi.py`; "
        "đột biến từng lớp còn xanh thì bỏ thêm lớp cho tới khi đỏ ở dòng từ chối; fixture cần adapter thì đột biến trong bộ nhớ (mẫu `$W/tmp/_diag_handoff.py`); không chạy đột biến "
        "bằng tệp khi bộ mặc định đang chạy. Chạy ruff, phép thử nhắm tới trên SQLite và PostgreSQL lab, bộ mặc định khi có thay đổi mã. Không có thao tác dang dở trong repo; cây sạch "
        "sau commit ghi sổ. Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: "
        "không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); "
        "khâu chốt dùng `$W/tmp/run_close.py` hoặc `$W/tmp/test_run_close.py`, không viết công cụ chốt mới. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. "
        "Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới."),
}
spec["counters"] = [41, 41, 0, 10, 7, 8, "Sau review quản trị lần thứ tư; review gần nhất ở đầu lượt 10:49 ngày 12/12/2026"]
spec["brief"] = {
    "6. Scope": ("Tiến độ ở lượt {at} ngày {T[today]}: " + THIRD + "; danh sách route và trường được ghim trong `{TEST}` (`{C[code]}`); không có phép thử âm mới. " + STATE[0].upper()
                 + STATE[1:] + ". Việc còn lại của dòng 3: " + NEW_LIST + "; " + MORE_LIST + "; năm thao tác sản xuất studio; phần dư của `sandbox/commands`. Ngoài dòng 3: phần dở của "
                 "dòng 8, nhánh «khối đúng được chấp nhận» ở cấp SQL, các đường workforce còn lại của dòng 4 và dòng 7, các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant."),
    "10. Acceptance criteria": ("Làm rõ ở lượt {at} theo kiểm kê ba: dòng 3 có {X[routes]} thao tác nhận mã định danh từ thân với {X[fields]} trường, nhiều hơn {X[old_routes]} thao tác của kiểm kê hai. "
                                + sentence(STATE) + ". Chưa đạt tiêu chí «mọi dòng thiếu có phép thử»; phần còn lại lớn hơn những gì ghi ở các lượt trước."),
    "11. Test requirements": ("Phép thử ghim của lượt {at} được viết lại theo tiêu chí mới, không thêm phép thử nên số bỏ qua không đổi: `{TEST}` không dùng fixture `api`, chạy một lần trên cả hai nhánh: "
                              "SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s). Đây là phép ghim kiểm kê, không phải phép thử âm, nên không có đột biến; kiểm nó bằng hai thay đổi "
                              "trong bộ nhớ: thêm một route có mã trong mô hình lồng → đỏ, nêu đúng route; thêm một trường mã vào route có sẵn → đỏ, nêu đúng route và trường (log `AD-05u-diag.log`)."),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05u-inventory.log` (so sánh ba kiểm kê), `AD-05u-facts.log` (số liệu dòng 3 lấy từ hai tệp kiểm kê), `AD-05u-diag.log`, `AD-05u-sqlite.log`, "
                              "`AD-05u-postgres.log`, `AD-05u-ruff.log`, `AD-05u-default.log`; `$W/evidence/AD-05/` giữ `body-id-routes-v3.json` (kiểm kê ba) và bản sao của `r41_inventory.py`, "
                              "`r41_make_test.py`, `r41_diag_inventory.py`, `r41_facts.py`, `r41_spec.py`, `r41.json` và `test_run_close.py` (bản của lượt này, thêm khai báo `matrix_names_test`)."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt 42 mở đầu bằng review quản trị tám lượt (lần thứ năm), rồi quét {X[new_routes]} route mới tìm thấy (nhóm tri thức trước), "
                                    "rồi đối chiếu {X[more_fields]} trường chưa bị quy tắc tên bắt, rồi năm thao tác sản xuất studio, rồi phần dư của `sandbox/commands`; trước khi viết, đọc phép thử có sẵn của "
                                    "route; lab đang chạy (lược đồ 27), container mô hình không chạy."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS; không có phép thử âm mới. " + THIRD[0].upper() + THIRD[1:] + ". So với kiểm kê hai: thêm {X[new_routes]} route với "
    "{X[new_fields]} trường; {X[more_routes]} route đã quét còn {X[more_fields]} trường không bị quy tắc tên bắt. Danh sách {X[routes]} route và {X[fields]} trường được ghim trong `{TEST}` (`{C[code]}`); "
    "kiểm bằng thay đổi trong bộ nhớ: route mới → đỏ, trường mới → đỏ. " + sentence(STATE) + ". Không gọi mô hình (container mô hình không chạy). Khâu chốt dùng script chung `test_run_close.py` với tệp đặc tả `r41.json`. | "
    "`{C[code]}` (phép thử ghim), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt "
    "({sec} s); phép thử ghim: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); `$W/logs/AD-05u-*` | Lượt 42: review quản trị tám lượt, rồi quét {X[new_routes]} route mới tìm thấy, "
    "rồi {X[more_fields]} trường chưa đối chiếu, rồi năm thao tác sản xuất studio; rồi phần dư của `sandbox/commands` và phần dở của dòng 8 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập {D[collected]}. "
                   "`{TEST}` (phép ghim kiểm kê, viết lại): SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); route mới và trường mới thêm trong bộ nhớ được báo |")
spec["lessons"] = [
    "Ghim cả từng trường mã của thân yêu cầu, không chỉ route: một route đã được quét vẫn có thể nhận thêm trường mã mà không ai thấy. Khi mở rộng tiêu chí kiểm kê, đọc lại bằng tiêu chí cũ và "
    "đối chiếu với con số đã biết trước khi tin con số mới.",
]
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", spec["facts"])
