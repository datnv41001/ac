"""Closing spec of run 45, generated from the spec of run 44. The counts come from the facts of run 44, the classification file and the
mutation logs; the six counters of ledger section 0 are read from the previous records commit and increased by one (lesson 78). Every «old»
text of a swap is cut from the real row of the ledger at the previous records commit, never typed.
Usage: r45_spec.py <r44.json> <classification json> <repo> <W> <out r45.json>"""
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
assert (P["swept_after"], P["unswept_after"], P["unchecked_after"], P["new_left"]) == (28, 7, 33, 2), P
assert C["fields"] == C["tested"] + C["reason"] + C["open"] and C["routes"] == C["routes_tested"] + C["routes_reasoned"] + C["routes_open"], C
assert (C["routes"], C["fields"], C["tested"], C["reason"], C["open"], C["routes_tested"], C["routes_reasoned"], C["routes_open"]) == (2, 4, 1, 0, 3, 1, 0, 1), C
TEST = "tests/test_workforce_identifier_scope.py"
tests = re.findall(r"^def (test_\w+)", (repo / TEST).read_text(encoding="utf-8"), re.M)
assert len(tests) == 1, tests
GREEN = {"snapshot": "AD-05z-mutation-snapshot-final.log", "trace": "AD-05z-mutation-snapshot-trace-final.log",
         "first": "AD-05z-mutation-snapshot.log", "first_trace": "AD-05z-mutation-snapshot-trace-v2.log"}
WRONG = "AD-05z-mutation-snapshot-trace-500.log"
runs = {}
for name, log in GREEN.items():
    line, seconds = summary_of((W / "logs" / log).read_text(encoding="utf-8"))
    failed, red = re.search(r"(\d+) failed", line), re.search(r"(\d+) passed", line)
    runs[name] = {"red": int(failed.group(1)) if failed else 0, "passed": int(red.group(1)), "seconds": f"{float(seconds):.2f}".replace(".", ",")}
assert [runs[name]["red"] for name in GREEN] == [0, 0, 0, 0] and (runs["snapshot"]["passed"], runs["trace"]["passed"]) == (2, 2), runs
wrong_text = (W / "logs" / WRONG).read_text(encoding="utf-8")
assert "1 failed" in wrong_text and "500 == 404" in wrong_text, wrong_text[-300:]
TRACE = (W / "logs" / "AD-05z-mutation-snapshot-trace.txt").read_text(encoding="utf-8").strip().splitlines()
assert len(TRACE) == 3 and [line.split(" -> ")[1][:4] for line in TRACE] == ["Fals", "Fals", "True"] and all(line.endswith("rls (True, True)") for line in TRACE), TRACE
MUTATION_LOGS = sorted(p.name for p in (W / "logs").glob("AD-05z-mutation-*.log"))
MUTATION_SPECS = sorted(p.name for p in (W / "evidence" / "AD-05").glob("r45-mutation-*.json"))
assert MUTATION_LOGS == sorted([*GREEN.values(), WRONG]) and len(MUTATION_SPECS) == 3, (MUTATION_LOGS, MUTATION_SPECS)

X = {
    "routes": P["routes"], "fields": P["fields"], "group_routes": C["routes"], "group_fields": C["fields"], "tested": C["tested"], "reasoned": C["reason"], "open_fields": C["open"],
    "routes_tested": C["routes_tested"], "routes_reasoned": C["routes_reasoned"], "routes_open": C["routes_open"], "reasoned_after": P["reasoned_after"] + C["routes_reasoned"],
    "swept_after": P["swept_after"] + C["routes_tested"], "unswept_after": P["unswept_after"] - C["routes_tested"] - C["routes_reasoned"],
    "unchecked_before": P["unchecked_after"], "unchecked_after": P["unchecked_after"] - C["tested"] - C["reason"],
    "extra": P["extra"], "extra_routes": P["extra_routes"], "partial": P["partial"], "partial_routes": P["partial_routes"],
    "not_applied": P["not_applied"], "studio_routes": P["studio_routes"], "new_left": P["new_left"] - C["routes_tested"] - C["routes_reasoned"],
    "closed_open": 0, "previous_run": 44, "next_run": 46, "mutation_logs": len(MUTATION_LOGS), "mutation_specs": len(MUTATION_SPECS),
    "mutations": len(MUTATION_LOGS), "red_runs": sum(runs[name]["red"] > 0 for name in GREEN), "green_runs": sum(runs[name]["red"] == 0 for name in GREEN),
    "wrong_runs": 1,
}
X["new_fields_left"] = P["unchecked_after"] - P["extra"] - P["partial"] - X["closed_open"] - C["tested"] - C["reason"]
assert X["unchecked_after"] == X["extra"] + X["partial"] + X["new_fields_left"], X
assert X["unswept_after"] == X["studio_routes"] + X["new_left"], X
assert X["new_fields_left"] == C["open"], X
X.update({"m_" + name: runs[name]["seconds"] for name in ("snapshot", "trace")})
assert (X["partial_routes"], X["not_applied"], X["studio_routes"]) == (1, 1, 5), X


def sentence(text):
    """The same fragment when it follows a period instead of a colon."""
    return text[0].upper() + text[1:]


spec.update(tag="r45", log_prefix="AD-05z", run=45, test_file=TEST)
E = spec["expect"]
OLD_DEFAULT = dict(E["default"])
assert (OLD_DEFAULT["passed"], OLD_DEFAULT["skipped"], OLD_DEFAULT["subtests"]) == (676, 379, 43), OLD_DEFAULT
E.update(head="19505d4", record_commit_before="5135465", code_commit="19505d4", code_commit_before="5135465", code_commits=["c447bf1", "19505d4"])
E["floor_before"] = {"old_passed": OLD_DEFAULT["passed"], "old_skipped": OLD_DEFAULT["skipped"], "old_collected": OLD_DEFAULT["passed"] + OLD_DEFAULT["skipped"]}
E["new"] = {"functions": len(tests), "passed_added": 1, "skipped_added": 1}
E["default"] = {"passed": OLD_DEFAULT["passed"] + E["new"]["passed_added"], "skipped": OLD_DEFAULT["skipped"] + E["new"]["skipped_added"], "subtests": OLD_DEFAULT["subtests"]}
E["postgres"] = {"log": "AD-05z-postgres.log", "passed": 2}
E["arms"] = {"L": {"log": "AD-05z-sqlite.log", "passed": 1, "failed": 0}}
assert E["items"] == [55, 13, 38, 1, 3], E["items"]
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
assert locked == productive == spec["run"] - 1 and failed == 0 and (nolock, since8, since32) == (10, 2, 11), (locked, productive, failed, nolock, since8, since32)
COUNTS = [locked + 1, productive + 1, failed, nolock, since8 + 1, since32 + 1]
spec["counters"] = COUNTS + ["Sau review quản trị lần thứ 5; review gần nhất ở đầu lượt 15:27 ngày 12/12/2026"]
UNITS = ["", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
def words(value):
    unit = {4: "tư", 5: "lăm"}.get(value % 10, UNITS[value % 10])  # 44 reads «bốn mươi tư», 45 «bốn mươi lăm»
    if value < 10:
        return UNITS[value]
    return "mười" + ("" if value == 10 else " " + unit) if value < 20 else UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)
LEFT8 = 8 - COUNTS[4]
X["review8_run"] = spec["run"] + LEFT8
assert LEFT8 == 5 and X["review8_run"] == 50 and (words(44), words(45), words(10), words(5), words(6), words(15)) == ("bốn mươi tư", "bốn mươi lăm", "mười", "năm", "sáu", "mười lăm"), words(45)
REVIEW8_AT = "review 8 gần nhất ở đầu lượt 15:27 ngày 12/12/2026"
SCHEDULE_OLD = f"{sentence(words(locked))} lượt định kỳ có tiến triển tính đến lượt này; {words(nolock)} lượt không có khóa; {REVIEW8_AT}, review kế tiếp sau {words(8 - since8)} lượt có tiến triển nữa"
SCHEDULE_NEW = f"{sentence(words(productive + 1))} lượt định kỳ có tiến triển tính đến lượt này; {words(nolock)} lượt không có khóa; {REVIEW8_AT}, review kế tiếp sau {words(LEFT8)} lượt có tiến triển nữa"
assert SCHEDULE_OLD == f"Bốn mươi tư lượt định kỳ có tiến triển tính đến lượt này; mười lượt không có khóa; {REVIEW8_AT}, review kế tiếp sau sáu lượt có tiến triển nữa", SCHEDULE_OLD

WORK_HEAD = "nhóm workforce của dòng 3 ({X[group_routes]} route): một route có phép thử âm trong `{TEST}` (`{C[code]}`)"
WORK = WORK_HEAD + " — {X[group_fields]} trường mã xếp theo cách tra trong handler: {X[tested]} trường có phép thử, {X[open_fields]} trường còn mở (`distribution.*` của route sửa storyboard)"
REMAIN = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), "
          "một thao tác quét một phần (`sandbox/commands`), {X[unchecked_after]} trường chưa đối chiếu với phép thử")
REMAIN_ONCE = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), "
               "{X[unchecked_after]} trường chưa đối chiếu với phép thử")
MUT_BODY = ("bỏ phạm vi ở câu tra bản trong `unpack` thì phép thử còn xanh ({X[m_snapshot]} s); lần chạy có ghi vết ngay câu tra cũng còn xanh ({X[m_trace]} s) và cho thấy lý do: "
            "câu tra không phạm vi vẫn trả rỗng với manifest của tenant khác, vì bảng `knowledge_snapshots` có RLS bật và cưỡng bức ở PostgreSQL, tức lớp của cơ sở dữ liệu giữ khi lớp ứng dụng bị bỏ; "
            "ở SQLite route từ chối trước khi tra manifest, nên không có đột biến một lớp nào làm phép thử đỏ được. Lần đỏ sai lý do là lỗi của dòng ghi vết của tôi (câu truy vấn cờ RLS lỗi, 500)")
MUT = "kiểm đột biến trên lab, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh, {X[wrong_runs]} lần đỏ sai lý do): " + MUT_BODY
DESCRIPTION = ("gửi lệnh chạy brief với `knowledge_manifest.id` là manifest đã bắt cho tenant khác: 404 ở cả hai lần gửi, danh sách run không đổi (rỗng trước và sau); "
               "đối chứng: manifest của chính brief đi qua bước tra và dừng ở ghim registry (409, tenant mới của lab chưa vào worker pool), nên lượt này không có run nào trong danh sách để đối chứng; "
               "nhánh SQLite: route trả 409 «Dynamic planning requires the PostgreSQL worker pool» trước khi tra manifest, như nhau với manifest lạ và manifest của mình, không ghi run")
assert sorted([tests[0]]) == ["test_queue_cannot_use_a_knowledge_manifest_of_another_tenant"], tests
CLASSIFY = ("Xếp loại {X[group_fields]} trường mã của {X[group_routes]} route theo cách tra trong handler (bảng ở `$W/evidence/AD-05/row3-workforce-group-classification.json`): "
            "{X[tested]} trường chọn bản ghi và có phép thử ở trên (`knowledge_manifest.id`: `c3_boundaries.checked` rồi `c3_projection.unpack` tra `KnowledgeSnapshot` trong store có phạm vi tenant, khách và nhãn hiệu; "
            "manifest cùng scope nhưng khác campaign hoặc brief thì 409, điều này đọc từ mã, chưa quan sát); {X[open_fields]} trường còn mở, cùng chọn bản ghi: `distribution.distribution_id`, "
            "`distribution.landing_did`, `distribution.landing_pid` của route sửa storyboard được tra chung trong một câu lệnh theo tenant, mã lệnh, thao tác, tài liệu và gói landing (`storyboard_distribution.current`), "
            "rồi đến phạm vi của landing và của storyboard; phép thử cấp route cần một run storyboard có deliverable, chỉ đường ống worker pool tạo ra (cùng fixture với {X[studio_routes]} route sản xuất studio). "
            "Phép thử có sẵn: `tests/test_video_storyboard.py` và `tests/test_storyboard_distribution.py` đã gửi POST nhưng với đường dẫn của chính mình, chưa gửi mã của scope khác trong thân.")
spec["matrix"] = [
    "Lượt {T[run]}: nhóm workforce của dòng 3, `{TEST}` ({S[functions]} phép thử, `{C[code]}`): `" + tests[0] + "`: " + DESCRIPTION + ".",
    "",
    CLASSIFY,
    "",
    "Kiểm đột biến trên lab, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh, {X[wrong_runs]} lần đỏ sai lý do): " + MUT_BODY + ". "
    "Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[reasoned_after]} thao tác đóng bằng lý do, {X[not_applied]} không áp dụng, {X[partial_routes]} quét một phần (`sandbox/commands`); " + REMAIN_ONCE + ".",
    "",
]
assert "đường dẫn của chính mình, chưa gửi mã của scope khác trong thân" in spec["matrix"][2] and "đọc từ mã, chưa quan sát" in spec["matrix"][2]
spec["floor"] = ("Mặc định (SQLite): chạy lại ở lượt {at} ngày {T[today]} trên cây `{C[code]}` (thêm {S[functions]} phép thử của `{TEST}`, không đổi tệp dưới `app/`): "
                 "{D[collected]} phép thử thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s). So với sàn trước đó ({OLD[old_passed]} đạt, {OLD[old_skipped]} bỏ qua): "
                 "thêm {S[passed_added]} phép thử đạt và {S[skipped_added]} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, "
                 "và đo riêng trên lab ({P[passed]} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")


def span(prefix, start, end):
    """The text of the one ledger row that starts with `prefix`, from `start` up to the end of `end`; both must occur once in the row."""
    rows = [row for row in previous.split("\n") if row.startswith(prefix)]
    assert len(rows) == 1, (prefix, len(rows))
    row = rows[0]
    assert row.count(start) == 1, (prefix, start, row.count(start))
    at = row.index(start)
    stop = row.index(end, at) + len(end)
    return row[at:stop]


BLOCKER = "| Chín dòng thiếu của ma trận chưa đóng hết (AD-05,"
spec["swaps"] = [
    {"prefix": "| Milestone |", "old": span("| Milestone |", "nhóm không gian làm việc của dòng 3 có phép thử từ lượt ", "đạt trên SQLite và PostgreSQL lab) |"),
     "new": span("| Milestone |", "nhóm không gian làm việc của dòng 3 có phép thử từ lượt ", "đạt trên SQLite và PostgreSQL lab) |")[:-len(") |")]
            + "; nhóm workforce của dòng 3 có phép thử từ lượt {at}: lệnh chạy brief không dùng được manifest tri thức đã bắt cho tenant khác (404), đạt trên PostgreSQL lab; ở SQLite route từ chối trước khi tra manifest) |"},
    {"prefix": "| AD-05 |", "old": span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử; còn 7 thao tác", "| IN_PROGRESS |"),
     "new": "trường còn mở của route sự kiện tri thức cũng có phép thử; lượt {at} ngày {T[today]}: " + WORK + ", đạt trên PostgreSQL lab; " + REMAIN + " | IN_PROGRESS |"},
    {"prefix": BLOCKER, "old": span(BLOCKER, "dòng 3 có phép thử cho 28 trên 39 thao tác nhận mã từ thân", "trường chưa từng đối chiếu với phép thử;"),
     "new": "dòng 3 có phép thử cho {X[swept_after]} trên {X[routes]} thao tác nhận mã từ thân, {X[reasoned_after]} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items`), một thao tác quét một phần (`sandbox/commands`), "
            "một không áp dụng, {X[unswept_after]} chưa có phép thử dòng 3 ghi trong ma trận, và {X[unchecked_after]} trường chưa từng đối chiếu với phép thử;"},
    {"prefix": BLOCKER, "old": span(BLOCKER, "số của dòng 3 cập nhật ở lượt 44 (lượt 16:28);", "số của dòng 3 cập nhật ở lượt 44 (lượt 16:28);"),
     "new": "số của dòng 3 cập nhật ở lượt {T[run]} (lượt {at});"},
    {"prefix": "| Kiểm thử |", "old": span("| Kiểm thử |", "Mặc định 1055 phép thử trên SQLite: 676 đạt, 379 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 16:28 ngày 12/12/2026, cây `91f8f83`;",
                                            "cây `91f8f83`;"),
     "new": "Mặc định {D[collected]} phép thử trên SQLite: {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt (lượt {at} ngày {T[today]}, cây `{C[code]}`;"},
    {"prefix": "| Kế tiếp |", "old": span("| Kế tiếp |", "M3: AD-05 tiếp tục (7 thao tác của dòng 3 chưa có phép thử ghi trong ma trận và 33 trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8",
                                          "rồi phần dở của dòng 8"),
     "new": "M3: AD-05 tiếp tục ({X[unswept_after]} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {X[unchecked_after]} trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8"},
    {"prefix": "| Lịch |", "old": span("| Lịch |", SCHEDULE_OLD, SCHEDULE_OLD), "new": SCHEDULE_NEW},
]
for step in spec["swaps"]:
    assert step["old"] != step["new"] and "{" not in step["old"] and "}" not in step["old"], step["prefix"]
assert SCHEDULE_NEW.endswith("review kế tiếp sau năm lượt có tiến triển nữa") and SCHEDULE_NEW.startswith("Bốn mươi lăm lượt định kỳ"), SCHEDULE_NEW
spec["replace"] = {
    "| Hạng mục đang làm |": (
        "| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: " + WORK + ". Dòng 3: " + REMAIN + ". "
        "Không sửa mã sản phẩm. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"),
    "| Việc kế |": (
        "| Việc kế | `AD-05`, một nhóm tài nguyên một lượt; mỗi nhóm bắt đầu bằng đọc handler và xếp trường mã theo loại tham chiếu (quyết định ở lưu trữ phần B; đề xuất G-9; mẫu của một nhóm ở "
        "`$W/evidence/AD-05/row3-workforce-group-classification.json`): (1) {X[extra]} trường chưa đối chiếu ở {X[extra_routes]} route đã quét và {X[partial]} trường của `sandbox/commands` "
        "(danh sách ở `$W/evidence/AD-05/review8-5-facts.json`, khóa `extra`): với mỗi trường, đọc trong handler cách nó được tra, gửi bản ghi thật của scope khác, ghi lý do cho trường không chọn được bản ghi của scope khác; "
        "(2) {X[studio_routes]} thao tác sản xuất studio dưới `…/deliverables/<did>/studio/production/` và {X[open_fields]} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition` "
        "(cùng cần đường ống worker pool: fixture `pool` của `tests/test_registry.py`); (3) phần dở của dòng 8: các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực; "
        "(4) nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`; (5) các đường workforce còn lại của dòng 4 và dòng 7; (6) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. "
        "Sau (1) đến (3): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao. Mỗi nhóm: từ chối ở mọi thao tác của nhóm, một phép đối chứng dương, chạy trên SQLite và PostgreSQL lab, hoặc ghi lý do vì sao một nhánh không áp dụng; "
        "ghi chép ngắn: mỗi lượt chỉ ghi vào trường 6, 10 và 15 của phiếu phần đã đổi của lượt đó. Kiểm đột biến: một thay đổi dùng `$W/tmp/code_mutate.py` (chỉ chạy SQLite: công cụ gỡ `AMC_TEST_PG`), nhiều thay đổi dùng `$W/tmp/r40_mutate_multi.py` (một tệp JSON cho mỗi thay đổi); "
        "phép thử có hiệu lực ở nhánh PostgreSQL dùng `$W/tmp/code_mutate_pg.py <repo> <tệp phép thử> <spec.json> <log>` (giữ `AMC_TEST_PG`, chạy trong môi trường lab); một lớp còn xanh nghĩa là còn lớp khác giữ, và ở PostgreSQL lớp đó có thể là RLS: "
        "ghi vết ngay câu tra để chứng minh (`$W/tmp/r45_probe_mutation.py`), chỉ bỏ thêm lớp ứng dụng khi vết cho thấy; ghi lại số lớp và dòng đỏ; tệp đặc tả phải được kiểm biên dịch trước khi chạy và mỗi lần chạy giữ một log riêng; chạy đột biến trước bộ mặc định. "
        "Route mới hoặc trường mã mới làm `tests/test_body_identifier_inventory.py` đỏ: khi đó quét route hoặc trường đó, hoặc ghi lý do, rồi mới sửa bảng ghim. "
        "Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r45.json`, dựng bằng `$W/tmp/r45_spec.py <r44.json> <classification json> <repo> <W> <out>`; sáu bộ đếm của mục 0 do bộ sinh đọc từ commit ghi sổ của lượt trước rồi cộng một; "
        "hai commit phép thử trong một lượt thì khai `code_commits`); quét bằng `$W/tmp/spec_scan.py`; đọc bản xem trước bằng `$W/tmp/r43_preview_rows.py <preview> <repo> <out>`; đếm ô của từng dòng bảng bằng `$W/tmp/r38_check_preview.py`; "
        "khi tệp phép thử đã có trong ma trận thì đặc tả phải khai `matrix_names_test`); văn bản sàn test phải giữ câu kết «Lý do ghi ở trường 11 của phiếu AD-05.»; chạy `--dry` và đọc bản xem trước rồi mới ghi. "
        "Bài học chỉ ghi khi đổi được hành động của lượt sau. Sau khi đổi `app/` hay `migrations/` thì chạy `auto_runtime_lock.py check` rồi `append --reason` trước phép thử phụ thuộc adapter, và nhánh PostgreSQL của các tệp liên quan. "
        "Lab: nếu máy khởi động lại giữa hai lượt thì đầu lượt phải `up` rồi `migrate` (hai container chạy với `--rm`). Không bao giờ để lệnh `env` đứng một mình trên một dòng. Dòng 6 chờ AD-52, dòng 5 chờ bộ nhận webhook. "
        "Chờ chủ dự án: XD-02 (đã đủ giá; chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7, G-8 và G-9. "
        "Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). |"),
    "| Lượt trước |": (
        "| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). " + WORK[0].upper() + WORK[1:]
        + ". " + sentence(MUT) + ". Không sửa mã sản phẩm. Bộ mặc định trên cây `{C[code]}`: "
        "{D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, {D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s) |"),
    "**Checkpoint cho lượt kế": (
        "**Checkpoint cho lượt kế (ghi lúc {at} ngày {T[today]}).** Việc ưu tiên: `AD-05`, các trường mã chưa đối chiếu của dòng 3 ({X[extra]} trường ở {X[extra_routes]} route đã quét và {X[partial]} trường của `sandbox/commands`) theo dòng «Việc kế»; "
        "khóa lượt kế lấy bằng mã `AD-05`. Không mở đầu bằng review (review tám lượt viết ở lượt 42; lần thứ sáu mở ở lượt {X[review8_run]}). Bắt đầu bằng: dòng «Việc kế», danh sách trường ở `$W/evidence/AD-05/review8-5-facts.json` (khóa `extra`), "
        "bảng xếp loại mẫu ở `$W/evidence/AD-05/row3-workforce-group-classification.json`, phần «Dòng thêm bởi AD-05» trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`. "
        "Bước đầu: với mỗi trường, đọc cách handler tra nó; chỉ trường chọn được bản ghi của scope khác cần phép thử; mã định danh lạ trong phép thử phải là bản ghi thật của scope khác (mã ngẫu nhiên cũng cho 404 nhưng không chứng minh được phạm vi); "
        "chứng minh «không ghi gì» bằng quan sát qua API kèm đối chứng dương. Việc dang: {X[open_fields]} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition` còn mở, chờ đường ống worker pool (cùng fixture với {X[studio_routes]} route sản xuất studio); cây sạch sau commit ghi sổ. "
        "Khâu chốt: `$W/tmp/test_run_close.py` với tệp đặc tả JSON (mẫu `$W/tmp/r45.json`), chạy `--dry` trước; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; tham số đường dẫn viết dạng `<role>`; "
        "đột biến: `$W/tmp/code_mutate.py` chỉ chạy SQLite, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG` cho phép thử có hiệu lực ở nhánh PostgreSQL; một lớp còn xanh trên PostgreSQL có thể do RLS, ghi vết ngay câu tra; "
        "tệp đặc tả được kiểm biên dịch trước khi chạy; chạy trước bộ mặc định. "
        "Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. "
        "Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới."),
}
spec["brief"] = {
    "6. Scope": ("Lượt {at} ngày {T[today]}: " + WORK_HEAD + " — {X[group_fields]} trường mã xếp theo cách tra trong handler: {X[tested]} trường có phép thử, {X[open_fields]} trường còn mở ở ma trận "
                 "(`distribution.*` của route sửa storyboard, chờ đường ống worker pool). Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, "
                 "phần dở của dòng 8, nhánh «khối đúng được chấp nhận», các đường còn lại của dòng 1, 2, 4, 7."),
    "10. Acceptance criteria": ("Tiến độ lượt {at}: dòng 3 có {X[swept_after]} thao tác có phép thử và {X[reasoned_after]} thao tác đóng bằng lý do; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» "
                                "(còn {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, phần dở của dòng 8 và các đường chưa quét của dòng 1, 2, 4, 7)."),
    "11. Test requirements": ("Lý do số bỏ qua tăng thêm ở lượt {at}: {S[skipped_added]} biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P[passed]} đạt ({psec} s); "
                              "nhánh SQLite: {L[passed]} đạt ({Lsec} s). " + sentence(MUT) + "."),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05z-sqlite.log`, `AD-05z-postgres.log`, {X[mutation_logs]} tệp `AD-05z-mutation-*.log` ({X[green_runs]} lần còn xanh, {X[wrong_runs]} lần đỏ sai lý do), "
                              "`AD-05z-mutation-snapshot-trace.txt` (vết ở câu tra), `AD-05z-ruff.log`, `AD-05z-default.log`; bản đầu của phép thử (bỏ qua ở nhánh SQLite): `AD-05z-test-sqlite.log`, `AD-05z-test-lab.log`, "
                              "`AD-05z-default-stopped-c447bf1.log` (bộ mặc định dừng giữa chừng vì phép thử đổi). `$W/evidence/AD-05/` giữ `row3-workforce-group-classification.json` (bảng xếp loại), "
                              "{X[mutation_specs]} tệp `r45-mutation-*.json` và bản sao của `r45_classify.py`, `r45_mutations.py`, `r45_probe_mutation.py`, `r45_mutate_pg.py` (viết trùng `code_mutate_pg.py`), "
                              "`r45_spec.py`, `r45.json`, `test_run_close.py` (bản của lượt này, thêm khai báo `code_commits`)."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt {X[next_run]} làm các trường mã chưa đối chiếu của dòng 3 theo dòng «Việc kế», không mở đầu bằng review; "
                                    "{X[open_fields]} trường `distribution.*` của route sửa storyboard chờ đường ống worker pool; lab đang chạy, container mô hình không chạy."),
}
for name in ("AD-05z-sqlite.log", "AD-05z-postgres.log", "AD-05z-mutation-snapshot-trace.txt", "AD-05z-ruff.log", "AD-05z-default.log", "AD-05z-test-sqlite.log", "AD-05z-test-lab.log",
             "AD-05z-default-stopped-c447bf1.log"):
    assert (W / "logs" / name).is_file(), name
for name in ("r45_classify.py", "r45_mutations.py", "r45_probe_mutation.py", "r45_mutate_pg.py", "r45_spec.py", "r45.json", "test_run_close.py"):
    assert (W / "evidence" / "AD-05" / name).is_file(), name
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + WORK[0].upper() + WORK[1:] + ". " + sentence(MUT)
    + ". Không gọi mô hình (container mô hình không chạy). | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, "
    "{D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); `$W/logs/AD-05z-*` | Lượt {X[next_run]}: các trường mã chưa đối chiếu của dòng 3 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập {D[collected]}. "
                   "`{TEST}` SQLite {L[passed]} đạt ({Lsec} s), với `AMC_TEST_PG=1` trên lab: {P[passed]} đạt ({psec} s); {X[mutations]} lần đột biến: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh, {X[wrong_runs]} lần đỏ sai lý do |")
spec["lessons"] = [
    "Một đột biến bỏ phạm vi ở câu tra của ứng dụng còn xanh trên PostgreSQL thì chưa kết luận được phép thử thiếu nhạy: lớp thứ hai của cơ sở dữ liệu (RLS) có thể đang giữ. "
    "Trước khi bỏ thêm lớp ứng dụng, ghi vết ngay câu tra để chứng minh; ở lượt {T[run]} câu tra không phạm vi vẫn trả rỗng với bản của tenant khác. "
    "`code_mutate.py` gỡ `AMC_TEST_PG`, còn `$W/tmp/code_mutate_pg.py` (có từ lượt 35) giữ biến đó để chạy trên lab; tôi quên công cụ có sẵn và viết trùng một bản (`r45_mutate_pg.py`), "
    "nên trước khi viết công cụ mới phải tra danh sách hash của bằng chứng. "
    "Dòng ghi vết phải nằm trong hàm bắt lỗi: lần đầu câu truy vấn cờ của tôi lỗi và phép thử đỏ 500 vì công cụ vết, không phải vì hệ thống.",
]
assert "{X[routes_reasoned]} thao tác đóng bằng lý do" not in json.dumps(spec, ensure_ascii=False), "the count of routes closed by reason is cumulative"
assert (X["swept_after"], X["reasoned_after"], X["not_applied"], X["partial_routes"], X["unswept_after"], X["unchecked_after"], X["new_left"]) == (29, 2, 1, 1, 6, 32, 1), X
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", {k: v for k, v in X.items() if not k.startswith("m_")}, "| counters", COUNTS)
