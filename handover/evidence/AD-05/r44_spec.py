"""Closing spec of run 44, generated from the spec of run 43. The counts come from the facts of run 43, the classification file and the
mutation logs; the six counters of ledger section 0 are read from the previous records commit and increased by one (lesson 78).
Usage: r44_spec.py <r43.json> <classification json> <repo> <W> <out r44.json>"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import summary_of

model, group, repo, W, out = (Path(name) for name in sys.argv[1:6])
spec = json.loads(model.read_text(encoding="utf-8"))
P = spec["facts"]
classes = json.loads(group.read_text(encoding="utf-8"))
C = classes["counts"]
assert (P["swept_after"], P["unswept_after"], P["unchecked_after"]) == (25, 10, 39), P
assert C["fields"] == C["tested"] + C["reason"] + C["open"] and C["routes"] == C["routes_tested"] + C["routes_reasoned"], C
TEST = "tests/test_workspace_identifier_scope.py"
tests = re.findall(r"^def (test_\w+)", (repo / TEST).read_text(encoding="utf-8"), re.M)
assert len(tests) == 3, tests
LOGS = {"pin": "AD-05y-mutation-pin.log", "approve_one": "AD-05y-mutation-approve-one-layer.log", "approve_three": "AD-05y-mutation-approve-three-layers.log",
        "approve_four": "AD-05y-mutation-approve-four-layers.log", "mandate": "AD-05y-mutation-mandate.log", "grant": "AD-05y-mutation-grant.log"}
runs = {}
for name, log in LOGS.items():
    line, seconds = summary_of((W / "logs" / log).read_text(encoding="utf-8"))
    failed = re.search(r"(\d+) failed", line)
    runs[name] = {"red": int(failed.group(1)) if failed else 0, "seconds": f"{float(seconds):.2f}".replace(".", ",")}
assert [runs[name]["red"] for name in LOGS] == [1, 0, 0, 1, 1, 1], runs
WRONG = {"AD-05y-mutation-pin-nameerror.log": "NameError", "AD-05y-mutation-pin-unbalanced.log": "SyntaxError"}
for log, error in WRONG.items():
    assert error in (W / "logs" / log).read_text(encoding="utf-8"), (log, error)

CLOSED_OPEN = 1  # qualification_revision of the knowledge events route: the same lookup in change_state, refused by the new test on both routes
X = {
    "routes": P["routes"], "fields": P["fields"], "group_routes": C["routes"], "group_fields": C["fields"], "tested": C["tested"], "reasoned": C["reason"], "open_fields": C["open"],
    "routes_tested": C["routes_tested"], "routes_reasoned": C["routes_reasoned"], "reasoned_after": P["routes_reasoned"] + C["routes_reasoned"],
    "swept_after": P["swept_after"] + C["routes_tested"], "unswept_after": P["unswept_after"] - C["routes_tested"] - C["routes_reasoned"],
    "unchecked_before": P["unchecked_after"], "unchecked_after": P["unchecked_after"] - C["tested"] - C["reason"] - CLOSED_OPEN,
    "extra": P["extra"], "extra_routes": P["extra_routes"], "partial": P["partial"], "partial_routes": P["partial_routes"],
    "not_applied": P["not_applied"], "studio_routes": P["studio_routes"], "new_left": P["new_left"] - C["routes"],
    "closed_open": CLOSED_OPEN, "previous_run": 43, "next_run": 45,
    "mutations": len(LOGS) + len(WRONG) + 1, "red_runs": sum(runs[name]["red"] > 0 for name in LOGS), "green_runs": sum(runs[name]["red"] == 0 for name in LOGS),
    "wrong_runs": len(WRONG) + 1,
}
X["new_fields_left"] = P["unchecked_after"] - P["extra"] - P["partial"] - CLOSED_OPEN - C["fields"]
assert X["unchecked_after"] == X["extra"] + X["partial"] + X["new_fields_left"], X
assert X["unswept_after"] == X["studio_routes"] + X["new_left"], X
X.update({"m_" + name: runs[name]["seconds"] for name in LOGS})


def sentence(text):
    """The same fragment when it follows a period instead of a colon."""
    return text[0].upper() + text[1:]


spec.update(tag="r44", log_prefix="AD-05y", run=44, test_file=TEST)
E = spec["expect"]
OLD_DEFAULT = dict(E["default"])
E.update(head="91f8f83", record_commit_before="b911835", code_commit="91f8f83", code_commit_before="b911835")
E["floor_before"] = {"old_passed": OLD_DEFAULT["passed"], "old_skipped": OLD_DEFAULT["skipped"], "old_collected": OLD_DEFAULT["passed"] + OLD_DEFAULT["skipped"]}
E["new"] = {"functions": len(tests), "passed_added": len(tests), "skipped_added": len(tests)}
E["default"] = {"passed": OLD_DEFAULT["passed"] + len(tests), "skipped": OLD_DEFAULT["skipped"] + len(tests), "subtests": OLD_DEFAULT["subtests"]}
E["postgres"] = {"log": "AD-05y-postgres.log", "passed": 2 * len(tests)}
E["arms"] = {"L": {"log": "AD-05y-sqlite.log", "passed": len(tests), "failed": 0}}
spec["facts"] = X

# The six counters of ledger section 0: read from the records commit of the previous run, then this run is added (lesson 78).
previous = subprocess.run(["git", "-C", str(repo), "show", E["record_commit_before"] + ":docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n")


def counter(prefix):
    rows = [row for row in previous.split("\n") if row.startswith(prefix)]
    assert len(rows) == 1, (prefix, rows)
    return int(rows[0].split("|")[2].strip())


locked, productive, failed, nolock, since8, since32 = (counter(prefix) for prefix in (
    "| Lượt đã lấy khóa, tính dồn | ", "| Trong đó có tiến triển | ", "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng | ",
    "| Lượt BUSY hoặc BLOCKED: không có khóa | ", "| Lượt có tiến triển từ review 8 gần nhất | ", "| Lượt có tiến triển từ lần rà 32 gần nhất | "))
assert locked == productive == spec["run"] - 1 and failed == 0 and (since8, since32) == (1, 10), (locked, productive, failed, nolock, since8, since32)
COUNTS = [locked + 1, productive + 1, failed, nolock, since8 + 1, since32 + 1]
spec["counters"] = COUNTS + ["Sau review quản trị lần thứ 5; review gần nhất ở đầu lượt 15:27 ngày 12/12/2026"]
UNITS = ["", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
def words(value):
    unit = {4: "tư"}.get(value % 10, UNITS[value % 10])  # 44 reads «bốn mươi tư»
    if value < 10:
        return UNITS[value]
    return "mười" + ("" if value == 10 else " " + unit) if value < 20 else UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)
assert (words(43), words(44), words(10), words(6), words(7)) == ("bốn mươi ba", "bốn mươi tư", "mười", "sáu", "bảy"), words(44)
LEFT8 = 8 - COUNTS[4]
assert LEFT8 == 6

WORK_HEAD = "nhóm không gian làm việc của dòng 3 ({X[group_routes]} route): ba route có phép thử âm trong `{TEST}` (`{C[code]}`)"
WORK = WORK_HEAD + " — {X[group_fields]} trường mã xếp theo cách tra trong handler: {X[tested]} trường có phép thử, {X[reasoned]} trường ghi lý do"
REMAIN = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), "
          "một thao tác quét một phần (`sandbox/commands`), {X[unchecked_after]} trường chưa đối chiếu với phép thử")
REMAIN_HEAD = "còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba)"
REMAIN_ONCE = REMAIN_HEAD + ", {X[unchecked_after]} trường chưa đối chiếu với phép thử"
CLOSED = "trường còn mở của lượt {X[previous_run]} (`qualification_revision` ở route sự kiện tri thức) đóng ở lượt này"
MUT = ("bỏ phạm vi ở tra bản được chọn của brief (`pin` không lọc theo scope) thì đỏ ({X[m_pin]} s; 201 thay cho 422: brief được tạo cùng bản của tenant khác); "
       "bỏ một lớp ở tra đề xuất của route duyệt thì phép thử còn xanh ({X[m_approve_one]} s); bỏ ba lớp (đề xuất, nhận định gốc, bốn bản được nêu trong đề xuất) thì vẫn còn xanh "
       "({X[m_approve_three]} s), vì bản chào giá của nhận định gốc vẫn được tra có phạm vi; bỏ bốn lớp thì đỏ ({X[m_approve_four]} s; 409 thay cho 404: lịch sử sự kiện được tra theo "
       "phạm vi nên nhận định của tenant khác coi như chưa duyệt); bỏ phạm vi ở tra bản chứng nhận trong `change_state` thì đỏ ({X[m_mandate]} s; 409 thay cho 404: bản của tenant khác "
       "không thuộc người duyệt này); bỏ điều kiện tenant khi tra thành viên ở route cấp quyền thì đỏ ({X[m_grant]} s; 200 thay cho 404: quyền được cấp cho người của tenant khác). "
       "Ba lần chạy đầu của `pin` đỏ sai lý do vì tệp đặc tả của tôi (dư dấu ngoặc, tên `select` chưa được nhập ở module đó, rồi mất dấu ngoặc); bộ sinh đặc tả giờ kiểm biên dịch từng thay đổi trước khi chạy")
DESCRIPTIONS = {
    "test_workspace_brief_cannot_pin_a_revision_of_another_tenant": (
        "brief làm việc với `selections` trỏ bản của tenant khác (chỉ bản đó, hoặc kèm bản của mình ở slot khác): 422 ở cả hai lần gửi cùng một mã lệnh, không có phiếu lệnh, danh sách brief không đổi; "
        "đối chứng: bản của mình trả 201 và hiện trong danh sách"),
    "test_unit_approval_cannot_use_a_proposal_or_a_qualification_of_another_tenant": (
        "duyệt đơn giá với `proposal` là đề xuất đang chờ của tenant khác, hoặc với `qualification_revision` là bản chứng nhận của tenant khác: 404 ở cả hai lần gửi cùng một mã lệnh; bốn bản của đề xuất "
        "(chào giá, nguồn, binding, nhận định) vẫn là nháp, đề xuất vẫn chờ duyệt; route sự kiện tri thức cũng từ chối bản chứng nhận của tenant khác với 404; đối chứng: bản chứng nhận của scope này đi qua "
        "bước tra (409 vì binding chưa được duyệt), rồi lệnh duyệt đúng được chấp nhận, gửi lại trả cùng kết quả, bốn bản đều được duyệt"),
    "test_campaign_grant_cannot_name_a_subject_without_an_internal_role": (
        "cấp quyền bàn làm việc với `subject` là người của tenant khác hoặc người chỉ có vai trò khách của tenant này: 404 ở cả hai lần gửi cùng một mã lệnh, danh sách cấp quyền không đổi; "
        "đối chứng: biên tập viên của tenant này được cấp quyền, gửi lại trả cùng kết quả, danh sách có một dòng có hiệu lực"),
}
assert sorted(DESCRIPTIONS) == sorted(tests), tests
spec["matrix"] = [
    "Lượt {T[run]}: nhóm không gian làm việc của dòng 3, `{TEST}` ({S[functions]} phép thử, `{C[code]}`), đều đạt trên SQLite và PostgreSQL lab: "
    + "; ".join("`" + name + "`: " + DESCRIPTIONS[name] for name in tests) + ".",
    "",
    ("Xếp loại {X[group_fields]} trường mã của {X[group_routes]} route theo cách tra trong handler (bảng ở `$W/evidence/AD-05/row3-workspace-group-classification.json`): {X[tested]} trường chọn bản ghi và có phép thử ở trên; "
     "{X[reasoned]} trường ghi lý do — `key` của route cấp quyền là khóa lệnh của chính người gọi, được tra trong lệnh của scope này và của chính người này. Phép thử có sẵn: `tests/test_brief_knowledge.py` "
     "đã từ chối bản của khách khác, bản hạn chế và bản sai slot ở route brief (422); `tests/test_campaign_role_desk.py` đã từ chối người của khách khác ở route cấp quyền (404); "
     "`tests/test_c3_clarification.py` đã đi đường duyệt với bản chứng nhận đúng. " + sentence(CLOSED) + ": cùng một hàm tra trong `change_state`, phép thử mới gửi bản chứng nhận của tenant khác ở cả hai route."),
    "",
    "Kiểm đột biến trên SQLite, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh, {X[wrong_runs]} lần đỏ sai lý do): " + MUT + ". "
    "Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[reasoned_after]} thao tác đóng bằng lý do, {X[not_applied]} không áp dụng, {X[partial_routes]} quét một phần (`sandbox/commands`); " + REMAIN_ONCE + ".",
    "",
]
assert "đã đi đường duyệt với bản chứng nhận đúng. trường còn mở" not in spec["matrix"][2]
spec["floor"] = ("Mặc định (SQLite): chạy lại ở lượt {at} ngày {T[today]} trên cây `{C[code]}` (thêm {S[functions]} phép thử của `{TEST}`, không đổi tệp dưới `app/`): "
                 "{D[collected]} phép thử thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s). So với sàn trước đó ({OLD[old_passed]} đạt, {OLD[old_skipped]} bỏ qua): "
                 "thêm {S[passed_added]} phép thử đạt và {S[skipped_added]} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, "
                 "và đo riêng trên lab ({P[passed]} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")
spec["swaps"] = [
    {"prefix": "| Milestone |", "old": "bị từ chối với 404 và không ghi gì, đạt trên SQLite và PostgreSQL lab) |",
     "new": "bị từ chối với 404 và không ghi gì, đạt trên SQLite và PostgreSQL lab; nhóm không gian làm việc của dòng 3 có phép thử từ lượt {at}: brief làm việc không ghim được bản của tenant khác (422), "
            "duyệt đơn giá không dùng được đề xuất hoặc bản chứng nhận của tenant khác (404, kể cả ở route sự kiện tri thức), cấp quyền bàn làm việc không nêu được người không có vai trò nội bộ của tenant này (404), "
            "và không ghi gì, đạt trên SQLite và PostgreSQL lab) |"},
    {"prefix": "| AD-05 |", "old": "hai route đóng bằng lý do ở ma trận; còn 10 thao tác chưa có phép thử dòng 3 ghi trong ma trận (5 thao tác sản xuất studio và 5 route mới của kiểm kê ba), một thao tác quét một phần (`sandbox/commands`), 39 trường chưa đối chiếu với phép thử | IN_PROGRESS |",
     "new": "hai route đóng bằng lý do ở ma trận; lượt {at} ngày {T[today]}: nhóm không gian làm việc của dòng 3 có phép thử ở `{TEST}` (`{C[code]}`) cho ba route, đạt trên SQLite và PostgreSQL lab, "
            "trường còn mở của route sự kiện tri thức cũng có phép thử; " + REMAIN + " | IN_PROGRESS |"},
    {"prefix": "| Chín dòng thiếu của ma trận chưa đóng hết (AD-05,",
     "old": "dòng 3 có phép thử cho 25 trên 39 thao tác nhận mã từ thân, 2 thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items`), một thao tác quét một phần (`sandbox/commands`), một không áp dụng, 10 chưa có phép thử dòng 3 ghi trong ma trận, và 39 trường chưa từng đối chiếu với phép thử;",
     "new": "dòng 3 có phép thử cho {X[swept_after]} trên {X[routes]} thao tác nhận mã từ thân, {X[reasoned_after]} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items`), một thao tác quét một phần (`sandbox/commands`), một không áp dụng, {X[unswept_after]} chưa có phép thử dòng 3 ghi trong ma trận, và {X[unchecked_after]} trường chưa từng đối chiếu với phép thử;"},
    {"prefix": "| Chín dòng thiếu của ma trận chưa đóng hết (AD-05,", "old": "số của dòng 3 cập nhật ở lượt 43 (lượt 15:56);",
     "new": "số của dòng 3 cập nhật ở lượt {T[run]} (lượt {at});"},
    {"prefix": "| Kiểm thử |", "old": "Mặc định 1049 phép thử trên SQLite: 673 đạt, 376 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 15:56 ngày 12/12/2026, cây `c2f2732`;",
     "new": "Mặc định {D[collected]} phép thử trên SQLite: {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt (lượt {at} ngày {T[today]}, cây `{C[code]}`;"},
    {"prefix": "| Kế tiếp |", "old": "M3: AD-05 tiếp tục (10 thao tác của dòng 3 chưa có phép thử ghi trong ma trận và 39 trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8",
     "new": "M3: AD-05 tiếp tục ({X[unswept_after]} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {X[unchecked_after]} trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8"},
    {"prefix": "| Lịch |", "old": "Bốn mươi ba lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 15:27 ngày 12/12/2026, review kế tiếp sau bảy lượt có tiến triển nữa",
     "new": "Bốn mươi tư lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; review 8 gần nhất ở đầu lượt 15:27 ngày 12/12/2026, review kế tiếp sau sáu lượt có tiến triển nữa"},
]
NEXT = "(1) nhóm workforce: `workforce/briefs/<bid>/run` (phép tìm không thấy chỗ gọi POST), `workforce/runs/<rid>/storyboard-edition` (đã có `tests/test_video_storyboard.py` và `tests/test_storyboard_distribution.py` gọi POST); "
spec["replace"] = {
    "| Hạng mục đang làm |": (
        "| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: " + WORK + " (`key` của route cấp quyền). " + CLOSED[0].upper() + CLOSED[1:] + ". "
        + "Dòng 3: " + REMAIN + ". Không sửa mã sản phẩm. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"),
    "| Việc kế |": (
        "| Việc kế | `AD-05`, một nhóm tài nguyên một lượt; mỗi nhóm bắt đầu bằng đọc handler và xếp trường mã theo loại tham chiếu (quyết định ở lưu trữ phần B; đề xuất G-9; mẫu của một nhóm ở "
        "`$W/evidence/AD-05/row3-workspace-group-classification.json`): " + NEXT +
        "(2) {X[extra]} trường chưa đối chiếu ở {X[extra_routes]} route đã quét và {X[partial]} trường của `sandbox/commands` (danh sách ở `$W/evidence/AD-05/review8-5-facts.json`, khóa `extra`); "
        "(3) năm thao tác sản xuất studio dưới `…/deliverables/<did>/studio/production/`; (4) phần dở của dòng 8: các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực; "
        "(5) nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`; (6) các đường workforce còn lại của dòng 4 và dòng 7; (7) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. "
        "Sau (1) đến (4): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao. Mỗi nhóm: từ chối ở mọi thao tác của nhóm, một phép đối chứng dương, chạy trên SQLite và PostgreSQL lab, hoặc ghi lý do vì sao một nhánh không áp dụng; "
        "ghi chép ngắn: mỗi lượt chỉ ghi vào trường 6, 10 và 15 của phiếu phần đã đổi của lượt đó. Kiểm đột biến: một thay đổi dùng `$W/tmp/code_mutate.py`, nhiều thay đổi dùng `$W/tmp/r40_mutate_multi.py` (một tệp JSON cho mỗi thay đổi); "
        "một lớp còn xanh nghĩa là còn lớp khác giữ: bỏ thêm lớp cho tới khi đỏ, ghi lại số lớp và dòng đỏ; tệp đặc tả phải được kiểm biên dịch trước khi chạy và mỗi lần chạy giữ một log riêng; chạy đột biến trước bộ mặc định. "
        "Route mới hoặc trường mã mới làm `tests/test_body_identifier_inventory.py` đỏ: khi đó quét route hoặc trường đó, hoặc ghi lý do, rồi mới sửa bảng ghim. "
        "Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r44.json`, dựng bằng `$W/tmp/r44_spec.py <r43.json> <classification json> <repo> <W> <out>`; sáu bộ đếm của mục 0 do bộ sinh đọc từ commit ghi sổ của lượt trước rồi cộng một; "
        "quét bằng `$W/tmp/spec_scan.py`; đọc bản xem trước bằng `$W/tmp/r43_preview_rows.py <preview> <repo> <out>`; đếm ô của từng dòng bảng bằng `$W/tmp/r38_check_preview.py`; "
        "khi tệp phép thử đã có trong ma trận thì đặc tả phải khai báo `matrix_names_test`); văn bản sàn test phải giữ câu kết «Lý do ghi ở trường 11 của phiếu AD-05.»; chạy `--dry` và đọc bản xem trước rồi mới ghi. "
        "Bài học chỉ ghi khi đổi được hành động của lượt sau. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. "
        "Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi `migrate` (hai container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. "
        "Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7, G-8 và G-9. "
        "Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |"),
    "| Lượt trước |": (
        "| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). " + WORK[0].upper() + WORK[1:]
        + " (`key` của route cấp quyền). " + sentence(CLOSED) + ". " + sentence(MUT) + ". Không sửa mã sản phẩm. Bộ mặc định trên cây `{C[code]}`: "
        "{D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, {D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s) |"),
    "**Checkpoint cho lượt kế": (
        "**Checkpoint cho lượt kế (ghi lúc {at} ngày {T[today]}).** Việc ưu tiên: `AD-05`, nhóm workforce của dòng 3 (`workforce/briefs/<bid>/run`, `workforce/runs/<rid>/storyboard-edition`) theo dòng «Việc kế»; "
        "khóa lượt kế lấy bằng mã `AD-05`. Không mở đầu bằng review (review tám lượt viết ở lượt 42). Bắt đầu bằng: dòng «Việc kế», bảng xếp loại mẫu ở `$W/evidence/AD-05/row3-workspace-group-classification.json`, "
        "phép thử có sẵn của các route ở `$W/evidence/AD-05/row3-new-routes-existing-tests.json`, phần «Dòng thêm bởi AD-05» trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`. "
        "Bước đầu: đọc handler, xếp trường mã theo loại tham chiếu; chỉ trường chọn được bản ghi của scope khác cần phép thử; mã định danh lạ trong phép thử phải là bản ghi thật của scope khác (mã ngẫu nhiên cũng cho 404 nhưng không chứng minh được phạm vi); "
        "chứng minh «không ghi gì» bằng quan sát qua API kèm đối chứng dương. Việc dang: không có; cây sạch sau commit ghi sổ. Khâu chốt: `$W/tmp/test_run_close.py` với tệp đặc tả JSON (mẫu `$W/tmp/r44.json`), chạy `--dry` trước; "
        "sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; tham số đường dẫn viết dạng `<role>`; đột biến: `$W/tmp/code_mutate.py` với một tệp JSON cho mỗi thay đổi, `$W/tmp/r40_mutate_multi.py` với nhiều tệp; "
        "tệp đặc tả được kiểm biên dịch trước khi chạy; chạy trước bộ mặc định. "
        "Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. "
        "Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới."),
}
spec["brief"] = {
    "6. Scope": ("Lượt {at} ngày {T[today]}: " + WORK_HEAD + " — {X[group_fields]} trường mã xếp theo cách tra trong handler: {X[tested]} trường có phép thử, {X[reasoned]} trường ghi lý do ở ma trận. " + sentence(CLOSED) + ". "
                 "Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, phần dở của dòng 8, nhánh «khối đúng được chấp nhận», các đường còn lại của dòng 1, 2, 4, 7."),
    "10. Acceptance criteria": ("Tiến độ lượt {at}: dòng 3 có {X[swept_after]} thao tác có phép thử và {X[reasoned_after]} thao tác đóng bằng lý do; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» "
                                "(còn {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, phần dở của dòng 8 và các đường chưa quét của dòng 1, 2, 4, 7)."),
    "11. Test requirements": ("Lý do số bỏ qua tăng thêm ở lượt {at}: {S[skipped_added]} biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P[passed]} đạt ({psec} s); "
                              "nhánh SQLite: {L[passed]} đạt ({Lsec} s). Kiểm đột biến trên SQLite: " + MUT + "."),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05y-sqlite.log`, `AD-05y-postgres.log`, sáu tệp `AD-05y-mutation-*.log` đỏ đúng chỗ hoặc còn xanh, hai tệp `AD-05y-mutation-pin-nameerror.log` và "
                              "`AD-05y-mutation-pin-unbalanced.log` (đỏ sai lý do), `AD-05y-ruff.log`, `AD-05y-default.log`; `$W/evidence/AD-05/` giữ `row3-workspace-group-classification.json` (bảng xếp loại), "
                              "mười một tệp `r44-mutation-*.json` và bản sao của `r44_classify.py`, `r44_mutations.py`, `r44_spec.py`, `r44.json`."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt {X[next_run]} làm nhóm workforce của dòng 3, không mở đầu bằng review; bước đầu là xếp trường mã theo loại tham chiếu "
                                     "(mẫu ở `$W/evidence/AD-05/row3-workspace-group-classification.json`); lab đang chạy, container mô hình không chạy."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + WORK[0].upper() + WORK[1:] + " (`key` của route cấp quyền). " + sentence(CLOSED) + ". " + sentence(MUT)
    + ". Không gọi mô hình (container mô hình không chạy). | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, "
    "{D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); `$W/logs/AD-05y-*` | Lượt {X[next_run]}: nhóm workforce của dòng 3 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập {D[collected]}. "
                   "`{TEST}` SQLite {L[passed]} đạt ({Lsec} s), với `AMC_TEST_PG=1` trên lab: {P[passed]} đạt ({psec} s); {X[mutations]} lần đột biến: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh, {X[wrong_runs]} lần đỏ sai lý do |")
spec["lessons"] = [
    "Tệp đặc tả đột biến phải được kiểm biên dịch trước khi chạy: văn bản thay thế giữ đúng số dấu ngoặc mở của văn bản bị thay, và ở module không nhập `select` thì dùng `Session.query`. "
    "Ba lần chạy đầu của một đột biến ở lượt {T[run]} đỏ sai lý do (dư dấu ngoặc, tên chưa nhập, mất dấu ngoặc), mỗi lần khoảng một phút, và lần sau ghi đè log của lần trước; từ giờ mỗi lần chạy giữ một log riêng.",
]
assert "ghi đè log của lần trước" in spec["lessons"][0]
assert "{X[routes_reasoned]} thao tác đóng bằng lý do" not in json.dumps(spec, ensure_ascii=False), "the count of routes closed by reason is cumulative"
assert (X["swept_after"], X["reasoned_after"], X["not_applied"], X["partial_routes"], X["unswept_after"]) == (28, 2, 1, 1, 7), X
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", {k: v for k, v in X.items() if not k.startswith("m_")}, "| counters", COUNTS)
