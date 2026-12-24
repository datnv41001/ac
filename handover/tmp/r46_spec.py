"""Closing spec of run 46, generated from the spec of run 45. The counts come from the facts of run 45, the classification file and the
mutation logs; the six counters of ledger section 0 are read from the previous records commit and increased by one (lesson 78). Every
«old» text of a swap is cut from the real row of the ledger at the previous records commit, never typed.
Usage: r46_spec.py <r45.json> <classification json> <repo> <W> <out r46.json>"""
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
assert (P["swept_after"], P["unswept_after"], P["unchecked_after"], P["extra"], P["extra_routes"]) == (29, 6, 32, 26, 8), P
assert C["fields"] == C["tested"] + C["reason"] + C["open"] and C["tested"] == C["tested_new"] + C["tested_existing"], C
assert (C["fields"], C["tested"], C["tested_new"], C["tested_existing"], C["reason"], C["open"], C["open_in_swept_routes"], C["open_in_partial_route"], C["open_routes"]) == (29, 18, 17, 1, 1, 10, 7, 3, 5), C
GROUP_ROUTES = len({e["route"] for e in classes["fields"] if e["status"] in ("tested", "reason")})
GROUP_FIELDS = len([e for e in classes["fields"] if e["status"] in ("tested", "reason")])  # the fields of this run's group; the list holds more
assert (GROUP_ROUTES, GROUP_FIELDS) == (3, 19), (GROUP_ROUTES, GROUP_FIELDS)
TEST = "tests/test_marketing_selection_scope.py"
tests = re.findall(r"^def (test_\w+)", (repo / TEST).read_text(encoding="utf-8"), re.M)
assert len(tests) == 2, tests
FINAL = {"select_row": "AD-05aa-mutation-select-row-final.log", "claims": "AD-05aa-mutation-claims-resolved-final.log", "target_one": "AD-05aa-mutation-target-brief-final.log",
         "target_two": "AD-05aa-mutation-target-both-final.log", "target_four": "AD-05aa-mutation-target-four-layers.log"}
FIRST = {"select_row": "AD-05aa-mutation-select-row.log", "claims": "AD-05aa-mutation-claims-resolved.log", "target_one": "AD-05aa-mutation-target-brief.log", "target_two": "AD-05aa-mutation-target-both.log"}
PROBE = "AD-05aa-mutation-target-both-probe.log"


def runs_of(table):
    found = {}
    for name, log in table.items():
        line, seconds = summary_of((W / "logs" / log).read_text(encoding="utf-8"))
        failed = re.search(r"(\d+) failed", line)
        found[name] = {"red": int(failed.group(1)) if failed else 0, "seconds": f"{float(seconds):.2f}".replace(".", ",")}
    return found


final, first = runs_of(FINAL), runs_of(FIRST)
assert [final[name]["red"] for name in FINAL] == [2, 1, 0, 2, 2] and [first[name]["red"] for name in FIRST] == [2, 1, 0, 0], (final, first)
probe_line, probe_seconds = summary_of((W / "logs" / PROBE).read_text(encoding="utf-8"))
assert "1 passed" in probe_line and "failed" not in probe_line, probe_line
TRACE = (W / "logs" / "AD-05aa-mutation-target-both-trace.txt").read_text(encoding="utf-8").strip().splitlines()
assert len(TRACE) == 6 and TRACE[0].startswith("readiness whole -> 200") and TRACE[1].startswith("manifests whole -> 409"), TRACE
MUTATION_LOGS = sorted(p.name for p in (W / "logs").glob("AD-05aa-mutation-*.log"))
MUTATION_SPECS = sorted(p.name for p in (W / "evidence" / "AD-05").glob("r46-mutation-*.json"))
assert MUTATION_LOGS == sorted([*FINAL.values(), *FIRST.values(), PROBE]) and len(MUTATION_SPECS) == 6, (MUTATION_LOGS, MUTATION_SPECS)
for name in ("AD-05aa-sqlite.log", "AD-05aa-postgres.log", "AD-05aa-sqlite-v1-vacuous-control.log", "AD-05aa-postgres-v1-vacuous-control.log", "AD-05aa-sqlite-v2-without-whole-target.log",
             "AD-05aa-postgres-v2-without-whole-target.log", "AD-05aa-ruff.log"):
    assert (W / "logs" / name).is_file(), name
for name in ("r46_classify.py", "r46_mutations.py", "r46_spec.py", "r46.json"):
    assert (W / "evidence" / "AD-05" / name).is_file(), name

X = {
    "routes": P["routes"], "fields": P["fields"], "group_routes": GROUP_ROUTES, "group_fields": GROUP_FIELDS, "fields_listed": C["fields"], "tested": C["tested"], "tested_new": C["tested_new"],
    "tested_existing": C["tested_existing"], "reasoned": C["reason"], "open_listed": C["open"],
    "reasoned_after": P["reasoned_after"], "swept_after": P["swept_after"], "unswept_after": P["unswept_after"],
    "unchecked_before": P["unchecked_after"], "unchecked_after": P["unchecked_after"] - C["tested"] - C["reason"],
    "extra_before": P["extra"], "extra": P["extra"] - C["tested"] - C["reason"], "extra_routes": C["open_routes"], "partial": P["partial"], "partial_routes": P["partial_routes"],
    "not_applied": P["not_applied"], "studio_routes": P["studio_routes"], "new_left": P["new_left"], "new_fields_left": P["new_fields_left"],
    "previous_run": 45, "next_run": 47, "mutation_logs": len(MUTATION_LOGS), "mutation_specs": len(MUTATION_SPECS),
    "mutations": len(FINAL) + len(FIRST), "red_runs": sum(r["red"] > 0 for r in final.values()) + sum(r["red"] > 0 for r in first.values()),
    "green_runs": sum(r["red"] == 0 for r in final.values()) + sum(r["red"] == 0 for r in first.values()), "probe_runs": 1,
    "final_red": sum(r["red"] > 0 for r in final.values()), "final_green": sum(r["red"] == 0 for r in final.values()), "first_runs": len(FIRST),
}
assert X["unchecked_after"] == X["extra"] + X["partial"] + X["new_fields_left"], X
assert X["unswept_after"] == X["studio_routes"] + X["new_left"], X
assert X["extra"] == C["open_in_swept_routes"] and X["partial"] == C["open_in_partial_route"], X
X.update({"m_" + name: value["seconds"] for name, value in final.items()})
assert (X["partial_routes"], X["not_applied"], X["studio_routes"]) == (1, 1, 5), X


def sentence(text):
    """The same fragment when it follows a period instead of a colon."""
    return text[0].upper() + text[1:]


spec.update(tag="r46", log_prefix="AD-05aa", run=46, test_file=TEST)
E = spec["expect"]
OLD_DEFAULT = dict(E["default"])
assert (OLD_DEFAULT["passed"], OLD_DEFAULT["skipped"], OLD_DEFAULT["subtests"]) == (677, 380, 43), OLD_DEFAULT
E.update(head="fe97488", record_commit_before="af7e2d3", code_commit="fe97488", code_commit_before="af7e2d3", code_commits=["ec90ad1", "fe97488"])
E["floor_before"] = {"old_passed": OLD_DEFAULT["passed"], "old_skipped": OLD_DEFAULT["skipped"], "old_collected": OLD_DEFAULT["passed"] + OLD_DEFAULT["skipped"]}
E["new"] = {"functions": len(tests), "passed_added": len(tests), "skipped_added": len(tests)}
E["default"] = {"passed": OLD_DEFAULT["passed"] + len(tests), "skipped": OLD_DEFAULT["skipped"] + len(tests), "subtests": OLD_DEFAULT["subtests"]}
E["postgres"] = {"log": "AD-05aa-postgres.log", "passed": 2 * len(tests)}
E["arms"] = {"L": {"log": "AD-05aa-sqlite.log", "passed": len(tests), "failed": 0}}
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
assert locked == productive == spec["run"] - 1 and failed == 0 and (nolock, since8, since32) == (10, 3, 12), (locked, productive, failed, nolock, since8, since32)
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
assert LEFT8 == 4 and X["review8_run"] == 50 and (words(45), words(46), words(10), words(4), words(5)) == ("bốn mươi lăm", "bốn mươi sáu", "mười", "bốn", "năm"), words(46)
REVIEW8_AT = "review 8 gần nhất ở đầu lượt 15:27 ngày 12/12/2026"
SCHEDULE_OLD = f"{sentence(words(locked))} lượt định kỳ có tiến triển tính đến lượt này; {words(nolock)} lượt không có khóa; {REVIEW8_AT}, review kế tiếp sau {words(8 - since8)} lượt có tiến triển nữa"
SCHEDULE_NEW = f"{sentence(words(productive + 1))} lượt định kỳ có tiến triển tính đến lượt này; {words(nolock)} lượt không có khóa; {REVIEW8_AT}, review kế tiếp sau {words(LEFT8)} lượt có tiến triển nữa"
assert SCHEDULE_OLD.startswith("Bốn mươi lăm lượt định kỳ") and SCHEDULE_OLD.endswith("sau năm lượt có tiến triển nữa"), SCHEDULE_OLD

WORK_HEAD = "quét cấp trường của dòng 3: {X[group_fields]} trường ở {X[group_routes]} route marketing của không gian làm việc, {X[tested]} trường có phép thử đối chiếu ({X[tested_new]} trường trong hai phép thử mới của `{TEST}`, `{C[code]}`)"
WORK = ("quét cấp trường của dòng 3 ({X[group_fields]} trường ở {X[group_routes]} route marketing của không gian làm việc): {X[tested]} trường có phép thử đối chiếu — {X[tested_new]} trường trong hai phép thử âm mới của `{TEST}` (`{C[code]}`), "
        "{X[tested_existing]} trường (`claim` của route đề xuất) đã có phép thử ở `tests/test_clarification_proposal_scope.py`; {X[reasoned]} trường ghi lý do (`guidelines` của route đề xuất)")
REMAIN = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), một thao tác quét một phần (`sandbox/commands`), "
          "{X[unchecked_after]} trường chưa đối chiếu với phép thử ({X[extra]} trường ở {X[extra_routes]} route đã quét, {X[partial]} trường của `sandbox/commands`, {X[new_fields_left]} trường `distribution.*` còn mở)")
REMAIN_ONCE = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), "
               "{X[unchecked_after]} trường chưa đối chiếu với phép thử ({X[extra]} trường ở {X[extra_routes]} route đã quét, {X[partial]} trường của `sandbox/commands`, {X[new_fields_left]} trường `distribution.*` còn mở)")
MUT_BODY = ("bỏ phạm vi ở câu tra `market`, `kpi`, `guidelines` (`select_row`) thì đỏ ({X[m_select_row]} s; readiness trả 200 «needs_input» với thị trường của tenant khác); "
            "bỏ phạm vi ở `resolved` của `claims` thì đỏ ({X[m_claims]} s; 409 thay cho 404 ở route manifest, route đề xuất còn xanh nhờ lớp khác); "
            "bỏ một lớp tra `target` (brief không lọc tenant, khách, nhãn hiệu) thì còn xanh ({X[m_target_one]} s); bỏ hai lớp (brief và campaign) thì đỏ ({X[m_target_two]} s; readiness trả 200 «needs_input» và manifests trả 409: "
            "lớp thứ ba là quyền của người nhận brief trong tenant này); bỏ bốn lớp (cả tra thành viên và tenant theo tenant của brief) thì đỏ ({X[m_target_four]} s; 409 «Select an approved objective and KPI for this exact campaign»: "
            "lớp giữ tiếp theo là mục tiêu và KPI phải thuộc campaign của target). {X[first_runs]} lần chạy trên bản đầu của phép thử cho cùng kết quả ở ba đột biến, còn «bỏ hai lớp» còn xanh vì bản đầu chưa gửi biến thể cả `target` của người khác; "
            "phép thăm dò có ghi vết cho thấy lớp giữ, bản cuối bổ sung biến thể đó và đột biến đó đỏ")
MUT = "kiểm đột biến trên SQLite, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh, {X[probe_runs]} lần thăm dò có ghi vết): " + MUT_BODY
DESCRIPTIONS = {
    "test_manifest_and_readiness_cannot_select_records_of_another_tenant": (
        "gửi `market`, `kpi`, `claims`, `guidelines` hoặc `target` (cả target, riêng campaign, riêng brief) là bản ghi thật của tenant khác đến route readiness và route manifest: 404 ở cả hai lần gửi cùng một mã lệnh; "
        "đối chứng: thân của mình qua readiness (200 «ready») và tạo manifest (201), nghĩa là các lần từ chối không để lại lệnh nào dưới mã lệnh đó; sau khi ghi, cùng mã lệnh với đầu vào khác trả 409"),
    "test_proposal_selection_cannot_name_records_of_another_workspace": (
        "đề xuất sửa đơn giá với `selection` mang `market`, `kpi`, `claims` hoặc `target` của workspace khác: 404 ở cả hai lần gửi; danh sách đề xuất của brief trống; "
        "đối chứng: đề xuất đúng được chấp nhận (201) và danh sách có một đề xuất"),
}
assert sorted(DESCRIPTIONS) == sorted(tests), tests
CLASSIFY = ("Xếp loại {X[fields_listed]} trường chưa đối chiếu (bảng ở `$W/evidence/AD-05/row3-unchecked-fields-classification.json`; danh sách gốc ở `$W/evidence/AD-05/review8-5-facts.json`, khóa `row3.extra`): "
            "{X[tested]} trường có phép thử đối chiếu ({X[tested_new]} trường mới, {X[tested_existing]} trường đã có ở `tests/test_clarification_proposal_scope.py`); {X[reasoned]} trường ghi lý do — `guidelines` của route đề xuất "
            "không được đọc với quy trình Marketing (409 trước khi tra) và fixture không có vấn đề cần làm rõ cho quy trình nhiệm vụ; {X[open_listed]} trường còn mở: `intake_fields.id` của `engine/plans`; `previous_receipt`, "
            "`target.brief_id`, `target.campaign_id` của `knowledge/authorize`; `qualification_revision` của ba route `content-evidence/research-instructions`, `content-evidence/resolutions`, `studio/content-handoff` (đi qua "
            "`approved_mandate`); `actor_key`, `details.schema_id`, `lines.allocation_id` của `sandbox/commands`. {X[open_listed]} trường còn mở này ở lượt này mới đọc qua grep, chưa có phép thử.")
spec["matrix"] = [
    "Lượt {T[run]}: quét cấp trường của dòng 3, `{TEST}` ({S[functions]} phép thử, `{C[code]}`): " + "; ".join("`" + name + "`: " + DESCRIPTIONS[name] for name in tests) + ".",
    "",
    CLASSIFY,
    "",
    "Kiểm đột biến trên SQLite, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh, {X[probe_runs]} lần thăm dò có ghi vết): " + MUT_BODY + ". "
    "Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[reasoned_after]} thao tác đóng bằng lý do, {X[not_applied]} không áp dụng, {X[partial_routes]} quét một phần (`sandbox/commands`); " + REMAIN_ONCE + ".",
    "",
]
assert "row3.extra" in spec["matrix"][2] and "chưa có phép thử" in spec["matrix"][2]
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
ITEM_KEEP = span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử;", " đạt trên PostgreSQL lab;")
spec["swaps"] = [
    {"prefix": "| Milestone |", "old": span("| Milestone |", "nhóm workforce của dòng 3 có phép thử từ lượt ", "ở SQLite route từ chối trước khi tra manifest) |"),
     "new": span("| Milestone |", "nhóm workforce của dòng 3 có phép thử từ lượt ", "ở SQLite route từ chối trước khi tra manifest) |")[:-len(") |")]
            + "; quét cấp trường của dòng 3 có phép thử từ lượt {at}: ba route marketing của không gian làm việc không chọn được thị trường, KPI, dữ kiện, hướng dẫn hay mục tiêu của tenant khác (404), đạt trên SQLite và PostgreSQL lab) |"},
    {"prefix": "| AD-05 |", "old": span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử;", "| IN_PROGRESS |"),
     "new": ITEM_KEEP + " lượt {at} ngày {T[today]}: " + WORK + ", đạt trên SQLite và PostgreSQL lab; " + REMAIN + " | IN_PROGRESS |"},
    {"prefix": BLOCKER, "old": span(BLOCKER, "dòng 3 có phép thử cho 29 trên 39 thao tác nhận mã từ thân", "trường chưa từng đối chiếu với phép thử;"),
     "new": "dòng 3 có phép thử cho {X[swept_after]} trên {X[routes]} thao tác nhận mã từ thân, {X[reasoned_after]} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items`), một thao tác quét một phần (`sandbox/commands`), "
            "một không áp dụng, {X[unswept_after]} chưa có phép thử dòng 3 ghi trong ma trận, và {X[unchecked_after]} trường chưa từng đối chiếu với phép thử;"},
    {"prefix": BLOCKER, "old": span(BLOCKER, "số của dòng 3 cập nhật ở lượt 45 (lượt 17:01);", "số của dòng 3 cập nhật ở lượt 45 (lượt 17:01);"),
     "new": "số của dòng 3 cập nhật ở lượt {T[run]} (lượt {at});"},
    {"prefix": "| Kiểm thử |", "old": span("| Kiểm thử |", "Mặc định 1057 phép thử trên SQLite: 677 đạt, 380 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 17:01 ngày 12/12/2026, cây `19505d4`;",
                                            "cây `19505d4`;"),
     "new": "Mặc định {D[collected]} phép thử trên SQLite: {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt (lượt {at} ngày {T[today]}, cây `{C[code]}`;"},
    {"prefix": "| Kế tiếp |", "old": span("| Kế tiếp |", "M3: AD-05 tiếp tục (6 thao tác của dòng 3 chưa có phép thử ghi trong ma trận và 32 trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8",
                                          "rồi phần dở của dòng 8"),
     "new": "M3: AD-05 tiếp tục ({X[unswept_after]} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {X[unchecked_after]} trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8"},
    {"prefix": "| Lịch |", "old": span("| Lịch |", SCHEDULE_OLD, SCHEDULE_OLD), "new": SCHEDULE_NEW},
]
for step in spec["swaps"]:
    assert step["old"] != step["new"] and "{" not in step["old"] and "}" not in step["old"], step["prefix"]
assert SCHEDULE_NEW.startswith("Bốn mươi sáu lượt định kỳ") and SCHEDULE_NEW.endswith("review kế tiếp sau bốn lượt có tiến triển nữa"), SCHEDULE_NEW
LEFT = ("(1) {X[extra]} trường chưa đối chiếu ở {X[extra_routes]} route đã quét (`intake_fields.id` của `engine/plans`; `previous_receipt`, `target.brief_id`, `target.campaign_id` của `knowledge/authorize`; `qualification_revision` của "
        "`content-evidence/research-instructions`, `content-evidence/resolutions`, `studio/content-handoff`) và {X[partial]} trường của `sandbox/commands` (`actor_key`, `details.schema_id`, `lines.allocation_id`), "
        "bảng xếp loại ở `$W/evidence/AD-05/row3-unchecked-fields-classification.json`: với mỗi trường, đọc trong handler cách nó được tra, gửi bản ghi thật của scope khác (cả đối tượng cha lẫn từng con với trường lồng), "
        "ghi lý do cho trường không chọn được bản ghi của scope khác; ")
spec["replace"] = {
    "| Hạng mục đang làm |": (
        "| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: " + WORK + ". Dòng 3: " + REMAIN + ". "
        "Không sửa mã sản phẩm. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"),
    "| Việc kế |": (
        "| Việc kế | `AD-05`, mỗi lượt một nhóm trường mã; mỗi nhóm bắt đầu bằng đọc handler và xếp trường mã theo loại tham chiếu (quyết định ở lưu trữ phần B; đề xuất G-9; mẫu của một nhóm ở "
        "`$W/evidence/AD-05/row3-workforce-group-classification.json`): " + LEFT +
        "(2) {X[studio_routes]} thao tác sản xuất studio dưới `…/deliverables/<did>/studio/production/` và {X[new_fields_left]} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition` "
        "(cùng cần đường ống worker pool: fixture `pool` của `tests/test_registry.py`); (3) phần dở của dòng 8: các router ngoài `app/main.py`, phản hồi 422 của route ngoài xác thực; "
        "(4) nhánh «khối đúng được chấp nhận» của chính sách `review_plan_context`; (5) các đường workforce còn lại của dòng 4 và dòng 7; (6) các đường duyệt khác của dòng 2 và phần ghi tri thức giữa hai tenant. "
        "Sau (1) đến (3): đối chiếu năm tiêu chí của M3 ở mục 9, viết báo cáo đóng M3 nêu dòng nào còn thiếu và vì sao. Mỗi nhóm: từ chối ở mọi thao tác của nhóm, một phép đối chứng dương, chạy trên SQLite và PostgreSQL lab, hoặc ghi lý do vì sao một nhánh không áp dụng; "
        "ghi chép ngắn: mỗi lượt chỉ ghi vào trường 6, 10 và 15 của phiếu phần đã đổi của lượt đó. Kiểm đột biến: một thay đổi dùng `$W/tmp/code_mutate.py` (chỉ chạy SQLite: công cụ gỡ `AMC_TEST_PG`), nhiều thay đổi dùng `$W/tmp/r40_mutate_multi.py` (một tệp JSON cho mỗi thay đổi; "
        "vài thay đổi trong cùng một tệp thì mỗi tệp JSON một thay đổi); phép thử có hiệu lực ở nhánh PostgreSQL dùng `$W/tmp/code_mutate_pg.py <repo> <tệp phép thử> <spec.json> <log>` (giữ `AMC_TEST_PG`, chạy trong môi trường lab); "
        "một lớp còn xanh nghĩa là còn lớp khác giữ, và ở PostgreSQL lớp đó có thể là RLS: ghi vết ngay câu tra để chứng minh (`$W/tmp/r45_probe_mutation.py`), chỉ bỏ thêm lớp ứng dụng khi vết cho thấy; ghi lại số lớp và dòng đỏ; "
        "tệp đặc tả phải được kiểm biên dịch trước khi chạy và mỗi lần chạy giữ một log riêng; chạy đột biến trước bộ mặc định. "
        "Route mới hoặc trường mã mới làm `tests/test_body_identifier_inventory.py` đỏ: khi đó quét route hoặc trường đó, hoặc ghi lý do, rồi mới sửa bảng ghim. "
        "Khâu chốt: `$W/tmp/test_run_close.py` với một tệp đặc tả JSON (mẫu `$W/tmp/r46.json`, dựng bằng `$W/tmp/r46_spec.py <r45.json> <classification json> <repo> <W> <out>`; sáu bộ đếm của mục 0 do bộ sinh đọc từ commit ghi sổ của lượt trước rồi cộng một; "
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
        "**Checkpoint cho lượt kế (ghi lúc {at} ngày {T[today]}).** Việc ưu tiên: `AD-05`, {X[open_listed]} trường mã còn chưa đối chiếu của dòng 3 ({X[extra]} trường ở {X[extra_routes]} route đã quét và {X[partial]} trường của `sandbox/commands`) theo dòng «Việc kế»; "
        "khóa lượt kế lấy bằng mã `AD-05`. Không mở đầu bằng review (review tám lượt viết ở lượt 42; lần thứ sáu mở ở lượt {X[review8_run]}). Bắt đầu bằng: dòng «Việc kế», bảng xếp loại ở `$W/evidence/AD-05/row3-unchecked-fields-classification.json`, "
        "phép thử có sẵn của các route ở `$W/evidence/AD-05/row3-new-routes-existing-tests.json`, phần «Dòng thêm bởi AD-05» trong `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`. "
        "Bước đầu: với mỗi trường, đọc cách handler tra nó; chỉ trường chọn được bản ghi của scope khác cần phép thử; mã định danh lạ trong phép thử phải là bản ghi thật của scope khác (mã ngẫu nhiên cũng cho 404 nhưng không chứng minh được phạm vi), "
        "với trường lồng gửi cả đối tượng cha lẫn từng con; chứng minh «không ghi gì» bằng quan sát qua API kèm đối chứng dương đã kiểm cả chiều dương. "
        "Việc dang: {X[new_fields_left]} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition` còn mở, chờ đường ống worker pool (cùng fixture với {X[studio_routes]} route sản xuất studio); cây sạch sau commit ghi sổ. "
        "Khâu chốt: `$W/tmp/test_run_close.py` với tệp đặc tả JSON (mẫu `$W/tmp/r46.json`), chạy `--dry` trước; sáu bộ đếm của mục 0 lấy bằng script từ dòng của lượt trước rồi cộng một; tham số đường dẫn viết dạng `<role>`; "
        "đột biến: `$W/tmp/code_mutate.py` chỉ chạy SQLite, `$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG` cho phép thử có hiệu lực ở nhánh PostgreSQL; một lớp còn xanh trên PostgreSQL có thể do RLS, ghi vết ngay câu tra; "
        "tệp đặc tả được kiểm biên dịch trước khi chạy; chạy trước bộ mặc định. "
        "Lab: `amc-auto-pg` đang chạy (lược đồ 27), `amc-auto-model` không chạy; nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`. Cảnh báo giữ lại: không để lệnh `env` đứng một mình, nó in toàn bộ biến môi trường gồm cả giá trị mật. "
        "Fingerprint runtime `APPROVED`. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới."),
}
spec["brief"] = {
    "6. Scope": ("Lượt {at} ngày {T[today]}: " + WORK + ". Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, "
                 "phần dở của dòng 8, nhánh «khối đúng được chấp nhận», các đường còn lại của dòng 1, 2, 4, 7."),
    "10. Acceptance criteria": ("Tiến độ lượt {at}: dòng 3 có {X[swept_after]} thao tác có phép thử và {X[reasoned_after]} thao tác đóng bằng lý do; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» "
                                "(còn {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, phần dở của dòng 8 và các đường chưa quét của dòng 1, 2, 4, 7)."),
    "11. Test requirements": ("Lý do số bỏ qua tăng thêm ở lượt {at}: {S[skipped_added]} biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P[passed]} đạt ({psec} s); "
                              "nhánh SQLite: {L[passed]} đạt ({Lsec} s). " + sentence(MUT) + "."),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05aa-sqlite.log`, `AD-05aa-postgres.log`, {X[mutation_logs]} tệp `AD-05aa-mutation-*.log` ({X[final_red]} lần đỏ và {X[final_green]} lần còn xanh trên bản cuối, "
                              "{X[first_runs]} lần trên bản đầu, {X[probe_runs]} lần thăm dò), `AD-05aa-mutation-target-both-trace.txt` (vết dưới đột biến hai lớp), `AD-05aa-ruff.log`, `AD-05aa-default.log`; bản đầu của phép thử: "
                              "`AD-05aa-sqlite-v1-vacuous-control.log` và `AD-05aa-postgres-v1-vacuous-control.log` (đối chứng sai: lệnh tra lệnh của không gian làm việc không thấy lệnh của route marketing), "
                              "`AD-05aa-sqlite-v2-without-whole-target.log` và `AD-05aa-postgres-v2-without-whole-target.log`; `$W/evidence/AD-05/` giữ `row3-unchecked-fields-classification.json` (bảng xếp loại), "
                              "{X[mutation_specs]} tệp `r46-mutation-*.json` và bản sao của `r46_classify.py`, `r46_mutations.py`, `r46_spec.py`, `r46.json`."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt {X[next_run]} làm {X[open_listed]} trường mã còn chưa đối chiếu của dòng 3 theo dòng «Việc kế», không mở đầu bằng review; "
                                    "{X[new_fields_left]} trường `distribution.*` của route sửa storyboard chờ đường ống worker pool; lab đang chạy, container mô hình không chạy."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + WORK[0].upper() + WORK[1:] + ". " + sentence(MUT)
    + ". Không gọi mô hình (container mô hình không chạy). | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, "
    "{D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); `$W/logs/AD-05aa-*` | Lượt {X[next_run]}: các trường mã còn chưa đối chiếu của dòng 3 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập {D[collected]}. "
                   "`{TEST}` SQLite {L[passed]} đạt ({Lsec} s), với `AMC_TEST_PG=1` trên lab: {P[passed]} đạt ({psec} s); {X[mutations]} lần đột biến trên SQLite: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh, {X[probe_runs]} lần thăm dò |")
spec["lessons"] = [
    "Một đối chứng phải được kiểm cả chiều dương trước khi dùng nó để chứng minh «không ghi gì»: ở lượt {T[run]} lệnh tra `…/business-workspace/commands/<key>` trả 404 cả sau khi manifest đã được tạo, "
    "nên nó không thấy lệnh của route marketing; đối chứng đúng là chính khóa lệnh (thân của mình còn được chấp nhận với cùng khóa sau các lần từ chối; sau khi ghi thì 409). "
    "Với trường lồng, gửi cả đối tượng cha của người khác lẫn từng con riêng: bản đầu của phép thử thiếu biến thể «cả target là của người khác», nên đột biến bỏ hai lớp tra còn xanh.",
]
assert "{X[routes_reasoned]} thao tác đóng bằng lý do" not in json.dumps(spec, ensure_ascii=False), "the count of routes closed by reason is cumulative"
assert (X["swept_after"], X["reasoned_after"], X["not_applied"], X["partial_routes"], X["unswept_after"], X["unchecked_after"], X["extra"], X["new_fields_left"]) == (29, 2, 1, 1, 6, 13, 7, 3), X
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", {k: v for k, v in X.items() if not k.startswith("m_")}, "| counters", COUNTS)
