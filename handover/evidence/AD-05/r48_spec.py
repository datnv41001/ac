"""Closing spec of run 48, generated from the spec of run 47. The counts come from the facts of run 47, the classification file and the
mutation logs; the six counters of ledger section 0 are read from the previous records commit and increased by one (lesson 78).
Every «old» text of a swap is cut from the real row of the ledger at the previous records commit, never typed.
Usage: r48_spec.py <r47.json> <classification json> <repo> <W> <out r48.json>"""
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
assert (P["swept_after"], P["unswept_after"], P["unchecked_after"], P["extra"], P["extra_routes"], P["partial"]) == (29, 6, 10, 4, 4, 3), P
assert (P["not_applied"], P["studio_routes"], P["new_left"], P["new_fields_left"], P["reasoned_after"], P["routes"], P["fields"], P["previous_run"]) == (1, 5, 1, 3, 2, 39, 108, 46), P
assert (C["fields"], C["tested"], C["tested_run_46"], C["tested_run_47"], C["tested_run_48"], C["tested_existing"], C["reason"], C["open"], C["open_in_swept_routes"],
        C["open_in_partial_route"], C["open_routes"]) == (29, 24, 17, 3, 3, 1, 1, 4, 1, 3, 1), C
assert C["fields"] == C["tested"] + C["reason"] + C["open"], C
TEST = "tests/test_reviewer_qualification_scope.py"
THIS_RUN = [e for e in classes["fields"] if e["status"] == "tested" and TEST in e["lookup"]]
GROUP_ROUTES = len({e["route"] for e in THIS_RUN})
GROUP_FIELDS = len(THIS_RUN)  # the fields of this run's group; the file lists all 29
assert (GROUP_ROUTES, GROUP_FIELDS) == (3, C["tested_run_48"]) == (3, 3), (GROUP_ROUTES, GROUP_FIELDS)
tests = re.findall(r"^def (test_\w+)", (repo / TEST).read_text(encoding="utf-8"), re.M)
assert len(tests) == 2, tests
RUNS = {"unscoped": "AD-05ac-mutation-mandate-unscoped.log", "file_pg": "AD-05ac-mutation-mandate-unscoped-pg-file-wrong-reason.log",
        "memory": "AD-05ac-mutation-mandate-unscoped-pg-memory.log", "two": "AD-05ac-mutation-mandate-two-layers.log",
        "trace_v1": "AD-05ac-mutation-mandate-two-layers-trace-v1-no-output.log", "trace": "AD-05ac-mutation-mandate-two-layers-trace.log"}
BROKEN = "AD-05ac-mutation-mandate-unscoped-pg-memory-v1-no-fixture.log"


def text_of(log):
    return (W / "logs" / log).read_text(encoding="utf-8")


def run(log):
    """Failed count, the arms that failed and the duration of one run, read from its own log."""
    line, seconds = summary_of(text_of(log))
    failed = re.search(r"(\d+) failed", line)
    return {"red": int(failed.group(1)) if failed else 0, "arms": sorted(re.findall(r"^FAILED .+?\[(sqlite|postgres)\]", text_of(log), re.M)), "line": line,
            "seconds": f"{float(seconds):.2f}".replace(".", ",")}


r_ = {name: run(log) for name, log in RUNS.items()}
assert [r_["unscoped"]["arms"], r_["two"]["arms"]] == [["sqlite"], ["sqlite"]] and len(r_["file_pg"]["arms"]) == 1, r_
assert [r_[name]["line"].split(" in ")[0] for name in RUNS] == ["1 failed, 2 skipped", "2 failed, 1 skipped", "1 passed", "1 failed, 2 skipped", "1 passed, 1 skipped", "1 passed, 1 skipped"], r_
FAILED_ITEMS = sorted(re.findall(r"^FAILED \S+?::(test_\w+)", text_of(RUNS["file_pg"]), re.M))
assert FAILED_ITEMS == sorted(tests), FAILED_ITEMS  # the PostgreSQL test failed there for the wrong reason: the commission fixture broke
assert "Unsupported adapter, role or skill version for director" in text_of(RUNS["file_pg"])
assert text_of(BROKEN).rstrip().split("\n")[-1].startswith("1 error") and "fixture 'api_for_research' not found" in text_of(BROKEN)
TRACE = [line for line in text_of(RUNS["memory"]).splitlines() if line.startswith("TRACE lookup ")]
NONE = [line.endswith("none") for line in TRACE]
# Four sends on the instruction route (two documents, two each) and two on the handoff route name a foreign qualification; the rest are the controls.
assert len(TRACE) == 11 and NONE == [True] * 4 + [False] * 3 + [True] * 2 + [False] * 2, TRACE
DEEP = (W / "logs" / "AD-05ac-mutation-mandate-two-layers-trace.txt").read_text(encoding="utf-8").strip().splitlines()
assert DEEP[0].endswith('-> 409 {"detail":"Revision lacks current approved authority"}') and DEEP[1] == "decisions recorded afterwards -> 0", DEEP
MUTATION_LOGS = sorted(p.name for p in (W / "logs").glob("AD-05ac-mutation-*.log"))
MUTATION_SPECS = sorted(p.name for p in (W / "evidence" / "AD-05").glob("r48-mutation-*.json"))
assert MUTATION_LOGS == sorted([*RUNS.values(), BROKEN]) and len(MUTATION_SPECS) == 2, (MUTATION_LOGS, MUTATION_SPECS)
for name in ("AD-05ac-sqlite.log", "AD-05ac-postgres.log", "AD-05ac-ruff.log", "AD-05ac-ruff-v1.log"):
    assert (W / "logs" / name).is_file(), name
for name in ("r48_classify.py", "r48_spec.py", "r48.json"):
    assert (W / "evidence" / "AD-05" / name).is_file(), name

X = {
    "routes": P["routes"], "fields": P["fields"], "group_routes": GROUP_ROUTES, "group_fields": GROUP_FIELDS, "fields_listed": C["fields"], "tested": C["tested"],
    "tested_46": C["tested_run_46"], "tested_47": C["tested_run_47"], "tested_48": C["tested_run_48"], "tested_existing": C["tested_existing"], "reasoned": C["reason"],
    "open_listed": C["open"], "reasoned_after": P["reasoned_after"], "swept_after": P["swept_after"], "unswept_after": P["unswept_after"],
    "unchecked_before": P["unchecked_after"], "unchecked_after": P["unchecked_after"] - C["tested_run_48"],
    "extra_before": P["extra"], "extra": P["extra"] - C["tested_run_48"], "extra_routes": C["open_routes"], "partial": P["partial"], "partial_routes": P["partial_routes"],
    "not_applied": P["not_applied"], "studio_routes": P["studio_routes"], "new_left": P["new_left"], "new_fields_left": P["new_fields_left"],
    "previous_run": P["previous_run"], "run_before": spec["run"], "next_run": spec["run"] + 2, "mutation_logs": len(MUTATION_LOGS), "mutation_specs": len(MUTATION_SPECS),
    "mutations": len(MUTATION_LOGS), "red_runs": 3, "green_runs": 1, "broken_runs": 1, "trace_runs": len([name for name in RUNS if name.startswith("trace")]), "trace_none": sum(NONE),
}
assert X["trace_none"] == 6, X
assert X["mutations"] == X["red_runs"] + X["green_runs"] + X["broken_runs"] + X["trace_runs"], X
assert X["unchecked_after"] == X["extra"] + X["partial"] + X["new_fields_left"], X
assert X["unswept_after"] == X["studio_routes"] + X["new_left"] and X["open_listed"] == X["extra"] + X["partial"], X
assert X["extra"] == C["open_in_swept_routes"] and X["partial"] == C["open_in_partial_route"] and X["extra"] == X["extra_before"] - X["tested_48"], X
X.update({"m_" + name: value["seconds"] for name, value in r_.items()})
assert (X["partial_routes"], X["not_applied"], X["studio_routes"], X["previous_run"], X["run_before"], X["next_run"]) == (1, 1, 5, 46, 47, 49), X


def sentence(text):
    """The same fragment when it follows a period instead of a colon."""
    return text[0].upper() + text[1:]


spec.update(tag="r48", log_prefix="AD-05ac", run=48, test_file=TEST, codes=[404, 200, 409], matrix_names_test=True)
E = spec["expect"]
OLD_DEFAULT = dict(E["default"])
PREV_CODE = E["code_commit"]
assert (OLD_DEFAULT["passed"], OLD_DEFAULT["skipped"], OLD_DEFAULT["subtests"]) == (681, 384, 43), OLD_DEFAULT
E.update(head="57c3cd1", record_commit_before="c5565f3", code_commit="57c3cd1", code_commit_before="c5565f3")
E["floor_before"] = {"old_passed": OLD_DEFAULT["passed"], "old_skipped": OLD_DEFAULT["skipped"], "old_collected": OLD_DEFAULT["passed"] + OLD_DEFAULT["skipped"]}
# The resolution test has a SQLite variant and a skipped PostgreSQL one (the content gate lab is SQLite-only); the commission test is one item that runs on PostgreSQL lab only.
E["new"] = {"functions": len(tests), "passed_added": 1, "skipped_added": 2}
E["default"] = {"passed": OLD_DEFAULT["passed"] + E["new"]["passed_added"], "skipped": OLD_DEFAULT["skipped"] + E["new"]["skipped_added"], "subtests": OLD_DEFAULT["subtests"]}
E["postgres"] = {"log": "AD-05ac-postgres.log", "passed": 2}
E["arms"] = {"L": {"log": "AD-05ac-sqlite.log", "passed": 1, "failed": 0}}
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
assert locked == productive == spec["run"] - 1 and failed == 0 and (nolock, since8, since32) == (10, 5, 14), (locked, productive, failed, nolock, since8, since32)
COUNTS = [locked + 1, productive + 1, failed, nolock, since8 + 1, since32 + 1]
spec["counters"] = COUNTS + ["Sau review quản trị lần thứ 5; review gần nhất ở đầu lượt 15:27 ngày 12/12/2026"]
tally = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
unfolded = len([line for line in tally[folded:] if " BUSY " in line or " BLOCKED " in line])
assert folded == nolock, (folded, nolock)
NOLock = nolock + unfolded
UNITS = ["", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def words(value):
    unit = {4: "tư", 5: "lăm"}.get(value % 10, UNITS[value % 10])
    if value < 10:
        return UNITS[value]
    return "mười" + ("" if value == 10 else " " + unit) if value < 20 else UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


LEFT8 = 8 - COUNTS[4]
X["review8_run"] = spec["run"] + LEFT8
assert LEFT8 == 2 and X["review8_run"] == 50, (LEFT8, X["review8_run"])
assert (words(47), words(48), words(10), words(2)) == ("bốn mươi bảy", "bốn mươi tám", "mười", "hai"), words(48)

WORK = ("quét nhóm trường `qualification_revision` của dòng 3 ({X[group_fields]} trường ở {X[group_routes]} route: `content-evidence/resolutions`, `content-evidence/research-instructions`, "
        "`studio/content-handoff`): cả {X[tested_48]} trường có phép thử đối chiếu trong hai phép thử âm mới của `{TEST}` (`{C[code]}`) — qualification thật của tenant khác đưa vào thân yêu cầu thì 404 "
        "(«Knowledge resource not found») ở cả hai lần gửi và không quyết định nào được ghi; đối chứng: cùng thân với qualification của chính người duyệt thì được chấp nhận. Route giải quyết đo trên SQLite; "
        "route chỉ dẫn nghiên cứu và route bàn giao Studio đo trên PostgreSQL lab (fixture ủy thác chạy với vai trò PostgreSQL hợp lệ)")
REMAIN = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), một thao tác quét một phần (`sandbox/commands`), "
          "{X[unchecked_after]} trường chưa đối chiếu với phép thử ({X[extra]} trường ở {X[extra_routes]} route đã quét, {X[partial]} trường của `sandbox/commands`, {X[new_fields_left]} trường `distribution.*` còn mở)")
REMAIN_ONCE = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), "
               "{X[unchecked_after]} trường chưa đối chiếu với phép thử ({X[extra]} trường ở {X[extra_routes]} route đã quét, {X[partial]} trường của `sandbox/commands`, {X[new_fields_left]} trường `distribution.*` còn mở)")
MUT_BODY = ("gỡ bộ lọc phạm vi ở câu tra qualification (`store.get` thành câu tra thẳng theo `id`) thì đỏ trên SQLite ({X[m_unscoped]} s; 409 «The reviewer needs an active qualification for this claim category» "
            "thay cho 404: lớp thứ hai là qualification phải do chính người duyệt ký); gỡ cả lớp đó nữa thì vẫn đỏ ({X[m_two]} s; 409 «Revision lacks current approved authority»: lớp thứ ba là kho tri thức "
            "kiểm lại quyền khi ghi lệnh; phép thăm dò có ghi vết cho thấy 0 quyết định được ghi). Chạy đột biến bằng tệp với cờ PostgreSQL ({X[m_file_pg]} s) thì biến thể SQLite đỏ đúng chỗ nhưng phép thử "
            "PostgreSQL đỏ sai lý do: sửa tệp dưới `app/` đổi fingerprint runtime nên fixture ủy thác gãy trước khi phép thử chạy. Đột biến trong bộ nhớ có ghi vết ngay câu tra trên PostgreSQL thì phép thử còn xanh "
            "({X[m_memory]} s): câu tra không còn bộ lọc phạm vi vẫn ra rỗng với qualification của tenant khác ở cả {X[trace_none]} lần gửi, tức lớp cơ sở dữ liệu giữ. {X[broken_runs]} phép thăm dò hỏng (tệp thăm dò thiếu fixture) "
            "và {X[trace_runs]} phép thăm dò câu trả lời của lớp thứ ba (lần đầu không in được, lần sau ghi ra tệp) giữ lại, không tính là bằng chứng riêng")
MUT = ("kiểm đột biến trên `app/c3_evidence_review.py`, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh trên PostgreSQL, "
       "{X[broken_runs]} lần thăm dò hỏng, {X[trace_runs]} lần thăm dò có ghi vết): ") + MUT_BODY
DESCRIPTIONS = {
    "test_resolution_cannot_stand_on_a_qualification_of_another_tenant": (
        "route `content-evidence/resolutions` của tài liệu của tenant này với `qualification_revision` là qualification thật (bản restricted do admin của tenant đó ký) của tenant khác: "
        "404 «Knowledge resource not found» ở cả hai lần gửi; danh sách quyết định trống; đối chứng: cùng thân với qualification của chính người duyệt được chấp nhận, danh sách có một quyết định"),
    "test_instruction_decision_and_content_handoff_cannot_name_a_qualification_of_another_tenant": (
        "hai ủy thác nghiên cứu của hai tenant: route `content-evidence/research-instructions` của mỗi tài liệu với qualification của tenant kia → 404 ở cả hai lần gửi theo cả hai chiều, "
        "danh sách quyết định trống; route `studio/content-handoff` của tài liệu thứ hai với qualification của tenant thứ nhất → 404 ở cả hai lần gửi, chưa có quyết định bàn giao (trạng thái `needs_decision`); "
        "đối chứng: quyết định chỉ dẫn với qualification của chính người duyệt được chấp nhận và ghi tên người duyệt đó; bàn giao với qualification của mình được chấp nhận, đúng người nhận được liệt kê"),
}
assert sorted(DESCRIPTIONS) == sorted(tests), tests
CLASSIFY = ("Bảng xếp loại {X[fields_listed]} trường cập nhật ở lượt {T[run]} (`$W/evidence/AD-05/row3-unchecked-fields-classification.json`, dựng lại bằng `r48_classify.py` từ bảng của lượt {X[run_before]}): "
            "{X[tested]} trường có phép thử đối chiếu ({X[tested_46]} trường của lượt {X[previous_run]}, {X[tested_47]} trường của lượt {X[run_before]}, {X[tested_48]} trường của lượt này, {X[tested_existing]} trường đã có "
            "phép thử ở `tests/test_clarification_proposal_scope.py`), {X[reasoned]} trường ghi lý do, {X[open_listed]} trường còn mở: `intake_fields.id` của `engine/plans`; `actor_key`, `details.schema_id`, "
            "`lines.allocation_id` của `sandbox/commands`.")
spec["matrix"] = [
    "Lượt {T[run]}: nhóm trường `qualification_revision` của dòng 3, `{TEST}` ({S[functions]} phép thử, `{C[code]}`): " + "; ".join("`" + name + "`: " + DESCRIPTIONS[name] for name in tests) + ".",
    "",
    CLASSIFY,
    "",
    "Kiểm đột biến trên `app/c3_evidence_review.py`, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh trên PostgreSQL, {X[broken_runs]} lần thăm dò hỏng, "
    "{X[trace_runs]} lần thăm dò có ghi vết): " + MUT_BODY + ". Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[reasoned_after]} thao tác đóng bằng lý do, {X[not_applied]} không áp dụng, "
    "{X[partial_routes]} quét một phần (`sandbox/commands`); " + REMAIN_ONCE + ".",
    "",
]
assert "row3-unchecked-fields-classification.json" in spec["matrix"][2]
spec["floor"] = ("Mặc định (SQLite): chạy lại ở lượt {at} ngày {T[today]} trên cây `{C[code]}` (thêm {S[functions]} phép thử của `{TEST}`, không đổi tệp dưới `app/`): "
                 "{D[collected]} phép thử thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s). So với sàn trước đó ({OLD[old_passed]} đạt, {OLD[old_skipped]} bỏ qua): "
                 "thêm {S[passed_added]} phép thử đạt và {S[skipped_added]} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL của phép thử giải quyết (lab cổng nội dung chỉ có ở SQLite) và phép thử "
                 "chỉ chạy trên PostgreSQL lab, bỏ qua khi `AMC_TEST_PG` không đặt, và đo riêng trên lab ({P[passed]} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")


def span(prefix, start, end):
    """The text of the one ledger row that starts with `prefix`, from `start` up to the end of `end`; `start` must occur once in the row."""
    rows = [row for row in previous.split("\n") if row.startswith(prefix)]
    assert len(rows) == 1, (prefix, len(rows))
    row = rows[0]
    assert row.count(start) == 1, (prefix, start, row.count(start))
    at = row.index(start)
    stop = row.index(end, at) + len(end)
    return row[at:stop]


def once(text, old, new):
    """Replace the one occurrence of `old` in a template carried over from the previous spec."""
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


STATE = " | IN_PROGRESS |"
BLOCKER = "| Chín dòng thiếu của ma trận chưa đóng hết (AD-05,"
MILESTONE_OLD = span("| Milestone |", "nhóm trường của route ủy quyền tri thức có phép thử từ lượt 17:53: biên nhận của tenant khác không làm được giấy trước cho manifest của tenant này (404)",
                     "đạt trên SQLite và PostgreSQL lab) |")
ITEM_KEEP = span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử;", "| IN_PROGRESS |")
assert ITEM_KEEP.endswith(STATE) and ITEM_KEEP.count("| IN_PROGRESS |") == 1, ITEM_KEEP[-120:]
ITEM_KEEP = ITEM_KEEP[:-len(STATE)]  # the state cell is written once, at the end of the new text
KIEM_THU_OLD = (f"Mặc định {OLD_DEFAULT['passed'] + OLD_DEFAULT['skipped']} phép thử trên SQLite: {OLD_DEFAULT['passed']} đạt, {OLD_DEFAULT['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
                f"{OLD_DEFAULT['subtests']} subtest đạt (lượt 17:53 ngày 12/12/2026, cây `{PREV_CODE}`;")
KE_TIEP_OLD = f"M3: AD-05 tiếp tục ({P['unswept_after']} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {P['unchecked_after']} trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8"
HEAD_OLD, TAIL_OLD = f"{sentence(words(locked))} lượt định kỳ có tiến triển tính đến lượt này;", f"review kế tiếp sau {words(8 - since8)} lượt có tiến triển nữa"
SCHEDULE_OLD = span("| Lịch |", HEAD_OLD, TAIL_OLD)
NOLock_OLD = f"{words(nolock)} lượt không có khóa; "
MIDDLE = SCHEDULE_OLD[SCHEDULE_OLD.index(NOLock_OLD) + len(NOLock_OLD):SCHEDULE_OLD.rindex(", review kế tiếp sau ")]  # the review anchor is carried over, never typed
SCHEDULE_NEW = (f"{sentence(words(productive + 1))} lượt định kỳ có tiến triển tính đến lượt này; {words(NOLock)} lượt không có khóa; " + MIDDLE + f", review kế tiếp sau {words(LEFT8)} lượt có tiến triển nữa")
assert MIDDLE.startswith("review 8 gần nhất ở đầu lượt "), MIDDLE
spec["swaps"] = [
    {"prefix": "| Milestone |", "old": MILESTONE_OLD,
     "new": MILESTONE_OLD[:-len(") |")] + "; nhóm trường `qualification_revision` của dòng 3 có phép thử từ lượt {at}: qualification của tenant khác không đứng tên được cho quyết định giải quyết, chỉ dẫn nghiên cứu "
            "hay bàn giao Studio (404), đạt trên SQLite và PostgreSQL lab) |"},
    {"prefix": "| AD-05 |", "old": span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử;", "| IN_PROGRESS |"),
     "new": ITEM_KEEP + "; lượt {at} ngày {T[today]}: " + WORK + ", đạt trên SQLite và PostgreSQL lab; " + REMAIN + STATE},
    {"prefix": BLOCKER, "old": span(BLOCKER, f"dòng 3 có phép thử cho {P['swept_after']} trên {P['routes']} thao tác nhận mã từ thân", "trường chưa từng đối chiếu với phép thử;"),
     "new": "dòng 3 có phép thử cho {X[swept_after]} trên {X[routes]} thao tác nhận mã từ thân, {X[reasoned_after]} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items`), một thao tác quét một phần (`sandbox/commands`), "
            "một không áp dụng, {X[unswept_after]} chưa có phép thử dòng 3 ghi trong ma trận, và {X[unchecked_after]} trường chưa từng đối chiếu với phép thử;"},
    {"prefix": BLOCKER, "old": span(BLOCKER, f"số của dòng 3 cập nhật ở lượt {spec['run'] - 1} (lượt 17:53);", f"số của dòng 3 cập nhật ở lượt {spec['run'] - 1} (lượt 17:53);"),
     "new": "số của dòng 3 cập nhật ở lượt {T[run]} (lượt {at});"},
    {"prefix": "| Kiểm thử |", "old": span("| Kiểm thử |", KIEM_THU_OLD, f"cây `{PREV_CODE}`;"),
     "new": "Mặc định {D[collected]} phép thử trên SQLite: {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt (lượt {at} ngày {T[today]}, cây `{C[code]}`;"},
    {"prefix": "| Kế tiếp |", "old": span("| Kế tiếp |", KE_TIEP_OLD, KE_TIEP_OLD),
     "new": "M3: AD-05 tiếp tục ({X[unswept_after]} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {X[unchecked_after]} trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8"},
    {"prefix": "| Lịch |", "old": SCHEDULE_OLD, "new": SCHEDULE_NEW},
]
for step in spec["swaps"]:
    assert step["old"] != step["new"] and "{" not in step["old"] and "}" not in step["old"], step["prefix"]
    # A swap must neither add nor remove a cell of its row.
    assert step["new"].count("|") == step["old"].count("|") and step["new"].count(STATE) == step["old"].count(STATE) == (1 if step["prefix"] == "| AD-05 |" else 0), step["prefix"]
assert SCHEDULE_OLD.startswith("Bốn mươi bảy lượt định kỳ") and SCHEDULE_OLD.endswith("sau ba lượt có tiến triển nữa"), SCHEDULE_OLD
assert SCHEDULE_NEW.startswith("Bốn mươi tám lượt định kỳ") and SCHEDULE_NEW.endswith("review kế tiếp sau hai lượt có tiến triển nữa"), SCHEDULE_NEW

PLAN = once(spec["replace"]["| Việc kế |"],
            "(1) {X[extra]} trường chưa đối chiếu ở {X[extra_routes]} route đã quét (`intake_fields.id` của `engine/plans`; `qualification_revision` của `content-evidence/research-instructions`, `content-evidence/resolutions`, "
            "`studio/content-handoff`, đi qua `approved_mandate`) và {X[partial]} trường của `sandbox/commands`",
            "(1) {X[extra]} trường chưa đối chiếu ở {X[extra_routes]} route đã quét (`intake_fields.id` của `engine/plans`) và {X[partial]} trường của `sandbox/commands`")
PLAN = once(PLAN, "mẫu `$W/tmp/r47.json`, dựng bằng `$W/tmp/r47_spec.py <r46.json> <classification json> <repo> <W> <out>`",
            "mẫu `$W/tmp/r48.json`, dựng bằng `$W/tmp/r48_spec.py <r47.json> <classification json> <repo> <W> <out>`")
PLAN = once(PLAN, "một lớp còn xanh nghĩa là còn lớp khác giữ, và ở PostgreSQL lớp đó có thể là RLS: ghi vết ngay câu tra để chứng minh (`$W/tmp/r45_probe_mutation.py`), chỉ bỏ thêm lớp ứng dụng khi vết cho thấy; ",
            "một lớp còn xanh nghĩa là còn lớp khác giữ, và ở PostgreSQL lớp đó có thể là RLS: ghi vết ngay câu tra để chứng minh (`$W/tmp/r45_probe_mutation.py`), chỉ bỏ thêm lớp ứng dụng khi vết cho thấy; "
            "fixture ủy thác (`commission_lab`) gãy khi một tệp dưới `app/` đổi (cần fingerprint runtime), nên với hành trình đó đột biến bằng tệp cho đỏ sai lý do: dùng đột biến trong bộ nhớ (`monkeypatch`, một proxy chỉ thay `get` của store) trong một tệp thăm dò; ")
CHECKPOINT = once(spec["replace"]["**Checkpoint cho lượt kế"], "mẫu `$W/tmp/r47.json`", "mẫu `$W/tmp/r48.json`")
CHECKPOINT = once(CHECKPOINT, "một lần đỏ chỉ là bằng chứng khi vết đỏ đúng dòng phép so của phép thử; ",
                 "một lần đỏ chỉ là bằng chứng khi vết đỏ đúng dòng phép so của phép thử; với hành trình cần fingerprint runtime, đột biến trong bộ nhớ thay cho đột biến bằng tệp; ")
spec["replace"] = {
    "| Hạng mục đang làm |": (
        "| Hạng mục đang làm | `AD-05` đang làm (IN_PROGRESS) từ lượt 00:25 ngày 12/12/2026. Lượt này: " + WORK + ". Dòng 3: " + REMAIN + ". "
        "Không sửa mã sản phẩm. Thứ tự việc còn lại ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"),
    "| Việc kế |": PLAN,
    "| Lượt trước |": (
        "| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: `AD-05` (IN_PROGRESS), không gọi mô hình (container mô hình không chạy trong lượt này). " + WORK[0].upper() + WORK[1:]
        + ". " + sentence(MUT) + ". Không sửa mã sản phẩm. Bộ mặc định trên cây `{C[code]}`: "
        "{D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, {D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s) |"),
    "**Checkpoint cho lượt kế": CHECKPOINT,
}
spec["brief"] = {
    "6. Scope": ("Lượt {at} ngày {T[today]}: " + WORK + ". Còn thiếu cho tiêu chí «mọi dòng thiếu có phép thử»: {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, "
                 "phần dở của dòng 8, nhánh «khối đúng được chấp nhận», các đường còn lại của dòng 1, 2, 4, 7."),
    "10. Acceptance criteria": ("Tiến độ lượt {at}: dòng 3 có {X[swept_after]} thao tác có phép thử và {X[reasoned_after]} thao tác đóng bằng lý do; chưa đạt tiêu chí «mọi dòng thiếu có phép thử» "
                                "(còn {X[unswept_after]} thao tác của dòng 3 và {X[unchecked_after]} trường mã, phần dở của dòng 8 và các đường chưa quét của dòng 1, 2, 4, 7)."),
    "11. Test requirements": ("Lý do số bỏ qua tăng thêm ở lượt {at}: {S[skipped_added]} phép thử bỏ qua khi `AMC_TEST_PG` không đặt — biến thể nhánh PostgreSQL của phép thử giải quyết (fixture cổng nội dung chỉ có ở SQLite) "
                              "và phép thử chỉ dẫn và bàn giao (chỉ có nhánh PostgreSQL lab). Trên lab: {P[passed]} đạt ({psec} s); nhánh SQLite: {L[passed]} đạt ({Lsec} s). " + sentence(MUT) + "."),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05ac-sqlite.log`, `AD-05ac-postgres.log`, `AD-05ac-ruff.log`, `AD-05ac-ruff-v1.log` (trước khi sửa cảnh báo nhập fixture), `AD-05ac-default.log`, "
                              "{X[mutation_logs]} tệp `AD-05ac-mutation-*.log` ({X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh trên PostgreSQL, {X[broken_runs]} lần thăm dò hỏng, {X[trace_runs]} lần thăm dò có ghi vết), "
                              "`AD-05ac-mutation-mandate-two-layers-trace.txt` (câu trả lời của lớp thứ ba); `$W/evidence/AD-05/` giữ `row3-unchecked-fields-classification.json` (bảng xếp loại, dựng lại bởi `r48_classify.py`), "
                              "{X[mutation_specs]} tệp `r48-mutation-*.json` và bản sao của `r48_classify.py`, `r48_spec.py`, `r48.json`."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt {X[next_run]} làm {X[open_listed]} trường mã còn chưa đối chiếu của dòng 3 theo dòng «Việc kế», không mở đầu bằng review "
                                    "(lần thứ sáu mở ở lượt {X[review8_run]}); {X[new_fields_left]} trường `distribution.*` của route sửa storyboard chờ đường ống worker pool; lab đang chạy, container mô hình không chạy."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + WORK[0].upper() + WORK[1:] + ". " + sentence(MUT)
    + ". Không gọi mô hình (container mô hình không chạy). | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, "
    "{D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); `$W/logs/AD-05ac-*` | Lượt {X[next_run]}: các trường mã còn chưa đối chiếu của dòng 3 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập {D[collected]}. "
                   "`{TEST}` SQLite {L[passed]} đạt ({Lsec} s), với `AMC_TEST_PG=1` trên lab: {P[passed]} đạt ({psec} s); {X[mutations]} lần chạy đột biến trên `app/c3_evidence_review.py`: "
                   "{X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh trên PostgreSQL, {X[broken_runs]} lần thăm dò hỏng, {X[trace_runs]} lần thăm dò có ghi vết |")
spec["lessons"] = [
    "Với hành trình cần fingerprint runtime (fixture ủy thác `commission_lab`), đột biến bằng tệp cho đỏ sai lý do: ở lượt {T[run]} sửa `app/c3_evidence_review.py` làm fixture gãy với "
    "«Unsupported adapter, role or skill version for director» trước khi phép thử PostgreSQL chạy, nghĩa là lần đỏ đó không nói gì về phép thử. Trước khi chạy đột biến bằng tệp trên nhánh PostgreSQL, "
    "xem fixture của phép thử có dựng adapter không; nếu có thì đột biến trong bộ nhớ (`monkeypatch` hàm cần thử, hoặc một proxy chỉ thay `get` của store) trong một tệp thăm dò gọi thẳng hàm phép thử. "
    "Công cụ đột biến chặn đầu ra chuẩn của pytest, nên phép thăm dò ghi vết vào một tệp thay vì `print`.",
]
assert (X["swept_after"], X["reasoned_after"], X["not_applied"], X["partial_routes"], X["unswept_after"], X["unchecked_after"], X["extra"], X["new_fields_left"]) == (29, 2, 1, 1, 6, 7, 1, 3), X
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", {k: v for k, v in X.items() if not k.startswith("m_")}, "| counters", COUNTS, "| fires without a lock since the folded number:", unfolded, "| schedule:", SCHEDULE_NEW)
