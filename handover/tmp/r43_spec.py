"""Closing spec of run 43, generated from the spec of run 41; the counts come from the third inventory, the facts of the fifth review,
the classification file and the mutation logs. From this run the per-run notes in the brief hold only what changed.
Usage: r43_spec.py <r41.json> <third inventory json> <review8-5-facts json> <classification json> <W> <repo> <out r43.json>"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import summary_of

model, third, review, group, W, repo, out = (Path(name) for name in sys.argv[1:8])
spec = json.loads(model.read_text(encoding="utf-8"))
v3 = {(r["method"].upper() + " " + r["path"]): sorted(r["fields"]) for r in json.loads(third.read_text(encoding="utf-8")) if r["fields"]}
R3 = json.loads(review.read_text(encoding="utf-8"))["row3"]
classes = json.loads(group.read_text(encoding="utf-8"))
C = classes["counts"]
assert len(v3) == R3["routes"] and sum(len(f) for f in v3.values()) == R3["fields"]
assert C["fields"] == C["tested"] + C["reason"] + C["open"] and C["routes"] == C["routes_tested"] + C["routes_reasoned"]
TEST = "tests/test_knowledge_identifier_scope.py"
tests = re.findall(r"^def (test_\w+)", (repo / TEST).read_text(encoding="utf-8"), re.M)
assert len(tests) == 4, tests
LOGS = {"preferred": "AD-05w-mutation-preferred.log", "claims_one": "AD-05w-mutation-claims-one-layer.log", "claims_two": "AD-05w-mutation-claims-two-layers.log",
        "target_one": "AD-05w-mutation-target.log", "target_two": "AD-05w-mutation-target-two-layers.log", "draft": "AD-05w-mutation-draft.log", "objective": "AD-05w-mutation-objective.log"}
runs = {}
for name, log in LOGS.items():
    line, seconds = summary_of((W / "logs" / log).read_text(encoding="utf-8"))
    failed = re.search(r"(\d+) failed", line)
    runs[name] = {"red": int(failed.group(1)) if failed else 0, "seconds": f"{float(seconds):.2f}".replace(".", ",")}
assert [runs[name]["red"] for name in LOGS] == [1, 1, 1, 0, 1, 1, 1], runs

X = {
    "routes": R3["routes"], "fields": R3["fields"], "group_routes": C["routes"], "group_fields": C["fields"], "tested": C["tested"], "reasoned": C["reason"], "open_fields": C["open"],
    "routes_tested": C["routes_tested"], "routes_reasoned": C["routes_reasoned"], "copy_fields": sum(1 for e in classes["fields"] if e["status"] == "reason" and e["field"].startswith("assertion.")),
    "swept_after": R3["swept"]["routes"] + C["routes_tested"], "unswept_after": R3["unswept"] - C["routes_tested"] - C["routes_reasoned"],
    "unchecked_before": R3["unchecked_total"], "unchecked_after": R3["unchecked_total"] - C["tested"] - C["reason"],
    "extra": R3["unchecked_swept_fields"], "extra_routes": R3["unchecked_swept_routes"], "partial": R3["unchecked_partial_fields"], "partial_routes": R3["partial"]["routes"],
    "not_applied": R3["not_applied"]["routes"], "studio_routes": R3["studio"]["routes"], "new_left": R3["new"]["routes"] - C["routes"],
    "mutations": len(LOGS), "red_runs": sum(runs[name]["red"] > 0 for name in LOGS), "green_runs": sum(runs[name]["red"] == 0 for name in LOGS),
}
assert X["unchecked_after"] == R3["new"]["fields"] - C["tested"] - C["reason"] + R3["unchecked_swept_fields"] + R3["unchecked_partial_fields"], X
assert X["unswept_after"] == X["studio_routes"] + X["new_left"], X
X.update({"m_" + name: runs[name]["seconds"] for name in LOGS})


def sentence(text):
    """The same fragment when it follows a period instead of a colon."""
    return text[0].upper() + text[1:]


spec.update(tag="r43", log_prefix="AD-05w", run=43, test_file=TEST)
E = spec["expect"]
E.update(head="c2f2732", record_commit_before="7cebea5", code_commit="c2f2732", code_commit_before="7cebea5")
E["default"] = {"passed": 673, "skipped": 376, "subtests": 43}
E["floor_before"] = {"old_passed": 669, "old_skipped": 372, "old_collected": 669 + 372}
E["new"] = {"functions": 4, "passed_added": 4, "skipped_added": 4}
E["postgres"] = {"log": "AD-05w-postgres.log", "passed": 8}
E["arms"] = {"L": {"log": "AD-05w-sqlite.log", "passed": 4, "failed": 0}}
spec["facts"] = X

WORK = ("nhóm tri thức của dòng 3 ({X[group_routes]} route): bốn route có phép thử âm trong `{TEST}` (`{C[code]}`), hai route đóng bằng lý do ở ma trận "
        "(`knowledge/revisions`, `…/catalog/items`)")
REMAIN_HEAD = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba)")
REMAIN_TAIL = "{X[unchecked_after]} trường chưa đối chiếu với phép thử"
REMAIN = REMAIN_HEAD + ", một thao tác quét một phần (`sandbox/commands`), " + REMAIN_TAIL
REMAIN_ONCE = REMAIN_HEAD + ", " + REMAIN_TAIL  # for a sentence that already names the partial operation
MUT = ("bỏ phạm vi ở tra `preferred_revision` thì đỏ ({X[m_preferred]} s; 409 thay cho 404); bỏ phạm vi ở `resolved` của `claims` thì đỏ ngay sau một lớp ({X[m_claims_one]} s; 409: "
       "lịch sử sự kiện được tra theo phạm vi nên bản của scope khác coi như chưa duyệt); bỏ thêm lớp tra tham chiếu có phạm vi của `claims` thì vẫn đỏ với cùng thông báo 409 ({X[m_claims_two]} s); "
       "bỏ một lớp của `target` (tra brief không lọc tenant, khách, nhãn hiệu) thì phép thử còn xanh "
       "({X[m_target_one]} s), vì brief phải thuộc campaign nêu trong target và campaign được tra theo tenant và nhãn hiệu; bỏ cả hai lớp thì đỏ ({X[m_target_two]} s; 409: người nhận brief "
       "không còn quyền trong scope); bỏ phạm vi ở tra `source_revision` thì đỏ ({X[m_draft]} s; 409); bỏ phạm vi tenant và khách ở tra chủ đề mục tiêu công ty thì đỏ ({X[m_objective]} s; 201: bản ghi được tạo)")
DESCRIPTIONS = {
    "test_event_cannot_prefer_a_revision_of_another_scope": ("sự kiện của một bản chính sách với `preferred_revision` là bản của khách khác trong cùng tenant hoặc của tenant khác: 404 ở cả hai lần gửi cùng một mã lệnh, "
                                                             "lịch sử sự kiện không đổi, phiếu lệnh không tồn tại; đối chứng: bản thay thế trong cùng scope được chấp nhận và lịch sử ghi `preferred_revision`"),
    "test_preview_cannot_use_claims_or_a_target_of_another_scope": ("`claims` của preview chứa nhận định của khách khác hoặc của tenant khác, hoặc `target` ghi brief và campaign của tenant khác, brief của người khác với campaign của mình, "
                                                                    "campaign của người khác với brief của mình: 404 và danh sách bản xem trước phụ thuộc không đổi; người của tenant khác cũng không dùng được target của tenant này; đối chứng: nhận định và brief của mình trả 201, gửi lại cùng mã lệnh trả cùng kết quả"),
    "test_claim_draft_cannot_bind_a_source_of_another_scope": ("bản nháp nhận định trỏ `source_revision` là nguồn của khách khác hoặc của tenant khác: 404, không có phiếu lệnh, danh sách nhận định không đổi; đối chứng: nguồn của mình tạo nhận định và có phiếu lệnh"),
    "test_company_objective_cannot_revise_a_subject_of_another_client_or_tenant": ("sửa mục tiêu công ty với `subject` là chủ đề của khách khác trong cùng tenant, của tenant khác, hoặc (người của tenant khác) chủ đề của tenant này: 404, không có phiếu lệnh, "
                                                                                  "danh sách mục tiêu của cả ba nơi không đổi; đối chứng: chủ đề của mình tạo bản thứ hai"),
}
assert sorted(DESCRIPTIONS) == sorted(tests), tests
spec["matrix"] = [
    "Lượt {T[run]}: nhóm tri thức của dòng 3, `{TEST}` ({S[functions]} phép thử, `{C[code]}`), đều đạt trên SQLite và PostgreSQL lab: "
    + "; ".join("`" + name + "`: " + DESCRIPTIONS[name] for name in tests) + ".",
    "",
    ("Xếp loại {X[group_fields]} trường mã của {X[group_routes]} route theo cách tra trong handler (bảng ở `$W/evidence/AD-05/row3-knowledge-group-classification.json`): {X[tested]} trường chọn bản ghi và có phép thử ở trên; "
     "{X[reasoned]} trường ghi lý do — `subject` của `knowledge/revisions`, `knowledge/claim-desk/drafts` và `…/catalog/items` là tên của một dòng dữ liệu trong phạm vi, không chọn được bản ghi của scope khác (bản trước đó được tra bằng câu select có phạm vi); "
     "{X[copy_fields]} mã trong `assertion` của bản nháp phải trùng với mục chứng cứ đã lưu của nguồn trong phạm vi (khác thì 409), rồi được tra có phạm vi khi ghi binding và nhận định. "
     "Một trường còn mở: `qualification_revision` ở route sự kiện, tra bằng cùng hàm có phạm vi với `preferred_revision` nhưng chỉ đi tới khi duyệt một nhận định nhạy cảm. "
     "Mã tham chiếu nằm trong `data` tự do của hai route đóng bằng lý do không thuộc kiểm kê (trường là từ điển tự do) và đã được phép thử có sẵn từ chối: "
     "`tests/test_knowledge_commercial.py::test_cross_scope_binding_and_snapshot_history` (binding của khách khác, nhãn hiệu khác, tenant khác → 404), "
     "`tests/test_company_objectives.py::test_shared_company_brand_campaign_and_cross_scope` (`company_parent` và `parent` của scope khác → 404)."),
    "",
    "Kiểm đột biến trên SQLite, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ, {X[green_runs]} lần còn xanh sau một lớp): " + MUT + ". "
    "Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[routes_reasoned]} thao tác đóng bằng lý do, {X[not_applied]} không áp dụng, {X[partial_routes]} quét một phần (`sandbox/commands`); " + REMAIN_ONCE + ".",
    "",
]
spec["floor"] = ("Mặc định (SQLite): chạy lại ở lượt {at} ngày {T[today]} trên cây `{C[code]}` (thêm {S[functions]} phép thử của `{TEST}`, không đổi tệp dưới `app/`): "
                 "{D[collected]} phép thử thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s). So với sàn trước đó ({OLD[old_passed]} đạt, {OLD[old_skipped]} bỏ qua): "
                 "thêm {S[passed_added]} phép thử đạt và {S[skipped_added]} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, "
                 "và đo riêng trên lab ({P[passed]} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")
spec["swaps"] = [
    {"prefix": "| Milestone |", "old": "route và trường được ghim trong một phép thử của bộ mặc định) |",
     "new": "route và trường được ghim trong một phép thử của bộ mặc định; nhóm tri thức của dòng 3 có phép thử từ lượt {at}: mã định danh của scope khác trong thân của bốn route (`knowledge/revisions/<revision_id>/events`, `knowledge/previews`, `knowledge/claim-desk/drafts`, `company-objectives`) bị từ chối với 404 và không ghi gì, đạt trên SQLite và PostgreSQL lab) |"},
    {"prefix": "| Chờ chủ dự án |", "old": "không có đề xuất nào chờ duyệt",
     "new": "ba đề xuất chờ duyệt ở lưu trữ phần G: G-7 (phiên giữ khóa bị gián đoạn rồi tiếp tục), G-8 (một lượt nghiên cứu của AD-20 xen giữa các nhóm của AD-05) và G-9 (độ rộng của phép quét dòng 3)"},
    {"prefix": "| AD-05 |", "old": "không có phép thử mới | IN_PROGRESS |",
     "new": "không có phép thử mới; lượt {at} ngày {T[today]}: nhóm tri thức của dòng 3 có phép thử ở `{TEST}` (`{C[code]}`) cho bốn route, đạt trên SQLite và PostgreSQL lab, hai route đóng bằng lý do ở ma trận; " + REMAIN + " | IN_PROGRESS |"},
    {"prefix": "| Chín dòng thiếu của ma trận chưa đóng hết (AD-05,",
     "old": "dòng 3 có phép thử cho 21 trên 39 thao tác nhận mã từ thân, một thao tác quét một phần (`sandbox/commands`), một không áp dụng, 16 chưa có phép thử dòng 3 ghi trong ma trận, và 54 trường chưa từng đối chiếu với phép thử;",
     "new": "dòng 3 có phép thử cho {X[swept_after]} trên {X[routes]} thao tác nhận mã từ thân, {X[routes_reasoned]} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items`), một thao tác quét một phần (`sandbox/commands`), một không áp dụng, {X[unswept_after]} chưa có phép thử dòng 3 ghi trong ma trận, và {X[unchecked_after]} trường chưa từng đối chiếu với phép thử;"},
    {"prefix": "| Chín dòng thiếu của ma trận chưa đóng hết (AD-05,", "old": "Dòng này viết lại ở review lần thứ 5 (lượt 15:27); trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026",
     "new": "Dòng này viết lại ở review lần thứ 5 (lượt 15:27), số của dòng 3 cập nhật ở lượt {T[run]} (lượt {at}); trước đó nó mô tả trạng thái từ lượt 00:22 ngày 12/12/2026"},
    {"prefix": "| Kiểm thử |", "old": "Mặc định 1041 phép thử trên SQLite: 669 đạt, 372 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 15:00 ngày 12/12/2026, cây `3aa97b5`;",
     "new": "Mặc định {D[collected]} phép thử trên SQLite: {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt (lượt {at} ngày {T[today]}, cây `{C[code]}`;"},
    {"prefix": "| Kế tiếp |", "old": "M3: AD-05 tiếp tục (16 thao tác của dòng 3 chưa có phép thử ghi trong ma trận và 54 trường mã chưa đối chiếu với phép thử (sửa ở review lần thứ 5; lượt 41 ghi 17), rồi phần dở của dòng 8",
     "new": "M3: AD-05 tiếp tục ({X[unswept_after]} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {X[unchecked_after]} trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8"},
    {"prefix": "| Lịch |", "old": "Bốn mươi hai lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 15:27 ngày 12/12/2026, review kế tiếp sau tám lượt có tiến triển nữa",
     "new": "Bốn mươi ba lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 15:27 ngày 12/12/2026, review kế tiếp sau bảy lượt có tiến triển nữa"},
]
spec["replace"] = {
    "| Hạng mục đang làm |": (
        "| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: " + WORK + " — {X[group_fields]} trường mã xếp theo cách tra trong handler: {X[tested]} trường có phép thử, {X[reasoned]} trường ghi lý do, một trường còn mở. "
        + "Dòng 3: " + REMAIN + ". Không sửa mã sản phẩm. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"),
    "| Việc kế |": (
        "| Việc kế | `AD-05`, một nhóm tài nguyên một lượt; mỗi nhóm bắt đầu bằng đọc handler và xếp trường mã theo loại tham chiếu (quyết định ở lưu trữ phần B; đề xuất G-9; mẫu của một nhóm ở `$W/evidence/AD-05/row3-knowledge-group-classification.json`): "
        "(1) nhóm không gian làm việc: `business-workspace/briefs`, `marketing/clarifications/approve` (đã có `tests/test_c3_clarification.py` gọi POST), `business-desk/grants` (phép tìm chỉ thấy hành trình `tests/browser_role_desk.py` gọi POST); "
        "(2) nhóm workforce: `workforce/briefs/<bid>/run` (phép tìm không thấy chỗ gọi POST), `workforce/runs/<rid>/storyboard-edition` (đã có `tests/test_video_storyboard.py` và `tests/test_storyboard_distribution.py` gọi POST), cùng `qualification_revision` ở route sự kiện tri thức (cần một nhận định nhạy cảm do người khác duyệt); "
        "(3) {X[extra]} trường chưa đối chiếu ở {X[extra_routes]} route đã quét và {X[partial]} trường của `sandbox/commands` (danh sách ở `$W/evidence/AD-05/review8-5-facts.json`, khóa `extra`); "
        "(4) năm thao tác sản xuất studio dưới `…/deliverables/<did>/studio/production/`; (5) phần dở của dòng 8: các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực; "
        "(6) nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`; (7) các đường workforce còn lại của dòng 4 và dòng 7; (8) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. "
        "Sau (1) đến (5): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao. Mỗi nhóm: từ chối ở mọi thao tác của nhóm, một phép đối chứng dương, chạy trên SQLite và PostgreSQL lab, hoặc ghi lý do vì sao một nhánh không áp dụng; "
        "ghi chép ngắn: mỗi lượt chỉ ghi vào trường 6, 10 và 15 của phiếu phần đã đổi của lượt đó. Kiểm đột biến: một thay đổi dùng `$W/tmp/code_mutate.py`, nhiều thay đổi dùng `$W/tmp/r40_mutate_multi.py`; "
        "một lớp còn xanh nghĩa là còn lớp khác giữ: bỏ thêm lớp cho tới khi đỏ, ghi lại số lớp và dòng đỏ; chạy đột biến trước bộ mặc định. Route mới hoặc trường mã mới làm `tests/test_body_identifier_inventory.py` đỏ: khi đó quét route hoặc trường đó, hoặc ghi lý do, rồi mới sửa bảng ghim. "
        "Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r43.json`, dựng bằng `$W/tmp/r43_spec.py`; quét bằng `$W/tmp/spec_scan.py`; đếm ô của từng dòng bảng bằng `$W/tmp/r38_check_preview.py`; "
        "khi tệp phép thử đã có trong ma trận thì đặc tả phải khai báo `matrix_names_test`); văn bản sàn test phải giữ câu kết «Lý do ghi ở trường 11 của phiếu AD-05.»; chạy `--dry` và đọc bản xem trước rồi mới ghi. "
        "Bài học chỉ ghi khi đổi được hành động của lượt sau. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. "
        "Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi `migrate` (hai container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. "
        "Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7, G-8 và G-9. "
        "Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |"),
    "| Lượt trước |": (
        "| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). " + WORK[0].upper() + WORK[1:]
        + ": {X[group_fields]} trường mã xếp theo cách tra trong handler — {X[tested]} trường có phép thử, {X[reasoned]} trường ghi lý do, một trường còn mở. " + sentence(MUT) + ". Không sửa mã sản phẩm. Bộ mặc định trên cây `{C[code]}`: "
        "{D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, {D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s) |"),
    "**Checkpoint cho lượt kế": (
        "**Checkpoint cho lượt kế (ghi lúc {at} ngày {T[today]}).** Việc ưu tiên: `AD-05`, nhóm không gian làm việc của dòng 3 (`business-workspace/briefs`, `marketing/clarifications/approve`, `business-desk/grants`) theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-05`. "
        "Không mở đầu bằng review (review tám lượt viết ở lượt 42). Bắt đầu bằng: dòng «Việc kế», bảng xếp loại mẫu ở `$W/evidence/AD-05/row3-knowledge-group-classification.json`, phép thử có sẵn của các route ở `$W/evidence/AD-05/row3-new-routes-existing-tests.json`, "
        "phần «Dòng thêm bởi AD-05» trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`. Bước đầu: đọc handler, xếp trường mã theo loại tham chiếu; chỉ trường chọn được bản ghi của scope khác cần phép thử; chứng minh «không ghi gì» bằng quan sát qua API kèm đối chứng dương. "
        "Việc dang: không có; cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/test_run_close.py` với tệp đặc tả JSON (mẫu `$W/tmp/r43.json`), chạy `--dry` trước; tham số đường dẫn viết dạng `<role>`; đột biến: `$W/tmp/code_mutate.py` với một tệp JSON, `$W/tmp/r40_mutate_multi.py` với nhiều tệp; chạy trước bộ mặc định. "
        "Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. Fingerprint runtime `APPROVED`. "
        "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới."),
}
spec["counters"] = [43, 43, 0, 10, 1, 9, "Sau review quản trị lần thứ 5; review gần nhất ở đầu lượt 15:27 ngày 12/12/2026"]
spec["brief"] = {
    "6. Scope": ("Lượt {at} ngày {T[today]}: " + WORK + " — {X[tested]} trường mã có phép thử, {X[reasoned]} trường ghi lý do ở ma trận, một trường còn mở. "
                 "Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, phần dở của dòng 8, nhánh «khối đúng được chấp nhận», các đường còn lại của dòng 1, 2, 4, 7."),
    "10. Acceptance criteria": ("Tiến độ lượt {at}: dòng 3 có {X[swept_after]} thao tác có phép thử và {X[routes_reasoned]} thao tác đóng bằng lý do; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» "
                                "(còn {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, phần dở của dòng 8 và các đường chưa quét của dòng 1, 2, 4, 7)."),
    "11. Test requirements": ("Lý do số bỏ qua tăng thêm ở lượt {at}: {S[skipped_added]} biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P[passed]} đạt ({psec} s); nhánh SQLite: {L[passed]} đạt ({Lsec} s). "
                              "Không ghi gì được chứng minh bằng quan sát qua API kèm đối chứng dương, vì fixture SQLite chạy trên một engine riêng nên phép đếm dòng qua `app.database.engine` luôn bằng 0 (bản đầu của phép thử đỏ ở đúng bước đối chứng). Kiểm đột biến trên SQLite: " + MUT + "."),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05w-sqlite.log`, `AD-05w-postgres.log`, bảy tệp `AD-05w-mutation-*.log`, `AD-05w-ruff.log`, `AD-05w-default.log`; "
                              "`$W/evidence/AD-05/` giữ `row3-knowledge-group-classification.json` (bảng xếp loại), bảy tệp `r43-mutation-*.json` và bản sao của `r43_classify.py`, `r43_mutations.py`, `r43_mutation_target_campaign.py`, `r43_spec.py`, `r43.json`."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt 44 làm nhóm không gian làm việc của dòng 3, không mở đầu bằng review; bước đầu là xếp trường mã theo loại tham chiếu "
                                     "(mẫu ở `$W/evidence/AD-05/row3-knowledge-group-classification.json`); lab đang chạy, container mô hình không chạy."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + WORK[0].upper() + WORK[1:] + ": {X[group_fields]} trường mã xếp theo cách tra trong handler — {X[tested]} trường có phép thử, {X[reasoned]} trường ghi lý do, một trường còn mở. "
    + sentence(MUT) + ". Không gọi mô hình (container mô hình không chạy). | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); "
    "phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); `$W/logs/AD-05w-*` | Lượt 44: nhóm không gian làm việc của dòng 3 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập {D[collected]}. "
                   "`{TEST}` SQLite {L[passed]} đạt ({Lsec} s), với `AMC_TEST_PG=1` trên lab: {P[passed]} đạt ({psec} s); {X[mutations]} lần đột biến: {X[red_runs]} lần đỏ, {X[green_runs]} lần còn xanh sau một lớp |")
spec["lessons"] = [
    "Trước khi viết phép thử cho một nhóm route, xếp từng trường mã theo cách tra trong handler: trường chỉ là tên trong phạm vi thì ghi lý do, trường chọn bản ghi của scope khác thì viết phép thử. "
    "Nhóm tri thức: {X[group_fields]} trường, chỉ {X[tested]} trường cần phép thử.",
    "Khi fixture chạy trên một engine riêng (SQLite trong bộ nhớ của fixture), phép đếm dòng qua `app.database.engine` luôn bằng 0 và phép đếm «không đổi» là rỗng nghĩa. Chứng minh «không ghi gì» bằng quan sát qua API "
    "(phiếu lệnh không tồn tại với mã đã gửi, gửi lại cùng mã vẫn bị từ chối, lịch sử không đổi) và giữ một đối chứng dương làm các quan sát đó đổi; đối chứng bắt được lỗi này ở bản đầu của phép thử.",
]
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", {k: v for k, v in X.items() if not k.startswith("m_")})
