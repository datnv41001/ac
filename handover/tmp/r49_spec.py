"""Closing spec of run 49, generated from the spec of run 48. The counts come from the facts of run 48, the classification file and the
mutation log; the six counters of ledger section 0 are read from the previous records commit and increased by one (lesson 78).
Every «old» text of a swap is cut from the real row of the ledger at the previous records commit, never typed.
Usage: r49_spec.py <r48.json> <classification json> <repo> <W> <out r49.json>"""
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
assert (P["swept_after"], P["unswept_after"], P["unchecked_after"], P["extra"], P["extra_routes"], P["partial"], P["partial_routes"]) == (29, 6, 7, 1, 1, 3, 1), P
assert (P["not_applied"], P["studio_routes"], P["new_left"], P["new_fields_left"], P["reasoned_after"], P["routes"], P["fields"], P["tested"], P["previous_run"], P["run_before"]) == (1, 5, 1, 3, 2, 39, 108, 24, 46, 47), P
assert (C["fields"], C["tested"], C["tested_run_46"], C["tested_run_47"], C["tested_run_48"], C["tested_run_49"], C["tested_existing"], C["reason"], C["open"], C["open_in_swept_routes"],
        C["open_in_partial_route"], C["open_routes"]) == (29, 26, 17, 3, 3, 2, 1, 3, 0, 0, 0, 0), C
assert C["fields"] == C["tested"] + C["reason"] + C["open"], C
TEST = "tests/test_vocabulary_identifier_scope.py"
THIS_RUN = [e for e in classes["fields"] if e["status"] == "tested" and TEST in e["lookup"]]
GROUP_ROUTES = len({e["route"] for e in THIS_RUN})
GROUP_FIELDS = len(THIS_RUN)  # the fields of this run's group with a test; the file lists all 29
assert (GROUP_ROUTES, GROUP_FIELDS) == (2, C["tested_run_49"]) == (2, 2), (GROUP_ROUTES, GROUP_FIELDS)
tests = re.findall(r"^def (test_\w+)", (repo / TEST).read_text(encoding="utf-8"), re.M)
assert len(tests) == 1, tests
RUNS = {"id_str": "AD-05ad-mutation-intake-id-str.log"}


def text_of(log):
    return (W / "logs" / log).read_text(encoding="utf-8")


def run(log):
    """Failed count, the arms that failed and the duration of one run, read from its own log."""
    line, seconds = summary_of(text_of(log))
    failed = re.search(r"(\d+) failed", line)
    return {"red": int(failed.group(1)) if failed else 0, "arms": sorted(re.findall(r"^FAILED .+?\[(sqlite|postgres)\]", text_of(log), re.M)), "line": line,
            "seconds": f"{float(seconds):.2f}".replace(".", ",")}


r_ = {name: run(log) for name, log in RUNS.items()}
assert r_["id_str"]["arms"] == ["sqlite"] and r_["id_str"]["line"].split(" in ")[0] == "1 failed, 1 skipped", r_
assert "KeyError" in text_of(RUNS["id_str"])
MUTATION_LOGS = sorted(p.name for p in (W / "logs").glob("AD-05ad-mutation-*.log"))
MUTATION_SPECS = sorted(p.name for p in (W / "evidence" / "AD-05").glob("r49-mutation-*.json"))
assert MUTATION_LOGS == sorted(RUNS.values()) and len(MUTATION_SPECS) == 1, (MUTATION_LOGS, MUTATION_SPECS)
for name in ("AD-05ad-sqlite.log", "AD-05ad-postgres.log", "AD-05ad-ruff.log"):
    assert (W / "logs" / name).is_file(), name
for name in ("r49_classify.py", "r49_spec.py", "r49.json"):
    assert (W / "evidence" / "AD-05" / name).is_file(), name

REASONED_NEW = [e for e in classes["fields"] if e["status"] == "reason" and "sandbox/commands" in e["route"]]
assert len(REASONED_NEW) == 2 and {e["field"] for e in REASONED_NEW} == {"actor_key", "lines.allocation_id"}, REASONED_NEW
X = {
    "routes": P["routes"], "fields": P["fields"], "group_routes": GROUP_ROUTES, "group_fields": P["extra"] + P["partial"], "fields_listed": C["fields"], "tested": C["tested"],
    "tested_46": C["tested_run_46"], "tested_47": C["tested_run_47"], "tested_48": C["tested_run_48"], "tested_49": C["tested_run_49"], "tested_existing": C["tested_existing"],
    "reasoned_total": C["reason"], "reasoned_new": len(REASONED_NEW), "open_listed": C["open"],
    "reasoned_after": P["reasoned_after"], "swept_after": P["swept_after"] + P["partial_routes"], "unswept_after": P["unswept_after"],
    "unchecked_before": P["unchecked_after"], "unchecked_after": P["unchecked_after"] - C["tested_run_49"] - len(REASONED_NEW),
    "extra": C["open_in_swept_routes"], "extra_routes": C["open_routes"], "partial": C["open_in_partial_route"], "partial_routes": C["open_routes"],
    "not_applied": P["not_applied"], "studio_routes": P["studio_routes"], "new_left": P["new_left"], "new_fields_left": P["new_fields_left"],
    "r46": 46, "r47": 47, "r48": 48, "previous_run": P["run_before"], "next_run": spec["run"] + 2, "mutation_logs": len(MUTATION_LOGS), "mutation_specs": len(MUTATION_SPECS),
    "mutations": len(MUTATION_LOGS), "red_runs": len(RUNS),
}
assert X["swept_after"] + X["reasoned_after"] + X["not_applied"] + X["partial_routes"] + X["unswept_after"] == X["routes"], X
assert X["unchecked_after"] == X["extra"] + X["partial"] + X["new_fields_left"] and X["open_listed"] == X["extra"] + X["partial"], X
assert X["unchecked_before"] == P["unchecked_after"] and X["unchecked_before"] - X["unchecked_after"] == X["tested_49"] + X["reasoned_new"], X
assert X["group_fields"] == X["tested_49"] + X["reasoned_new"], X
assert X["mutations"] == X["red_runs"], X
X.update({"m_" + name: value["seconds"] for name, value in r_.items()})
assert (X["partial_routes"], X["not_applied"], X["studio_routes"], X["previous_run"], X["next_run"]) == (0, 1, 5, 47, 50), X  # the next run opens with the sixth review


def sentence(text):
    """The same fragment when it follows a period instead of a colon."""
    return text[0].upper() + text[1:]


spec.update(tag="r49", log_prefix="AD-05ad", run=49, test_file=TEST, codes=[422, 201, 200, 409, 404], matrix_names_test=True)
E = spec["expect"]
OLD_DEFAULT = dict(E["default"])
PREV_CODE = E["code_commit"]
assert (OLD_DEFAULT["passed"], OLD_DEFAULT["skipped"], OLD_DEFAULT["subtests"]) == (682, 386, 43), OLD_DEFAULT
E.update(head="c6b89d3", record_commit_before="877bce1", code_commit="c6b89d3", code_commit_before="877bce1")
E["floor_before"] = {"old_passed": OLD_DEFAULT["passed"], "old_skipped": OLD_DEFAULT["skipped"], "old_collected": OLD_DEFAULT["passed"] + OLD_DEFAULT["skipped"]}
E["new"] = {"functions": len(tests), "passed_added": len(tests), "skipped_added": len(tests)}  # one SQLite variant and one skipped PostgreSQL variant
E["default"] = {"passed": OLD_DEFAULT["passed"] + len(tests), "skipped": OLD_DEFAULT["skipped"] + len(tests), "subtests": OLD_DEFAULT["subtests"]}
E["postgres"] = {"log": "AD-05ad-postgres.log", "passed": 2 * len(tests)}
E["arms"] = {"L": {"log": "AD-05ad-sqlite.log", "passed": len(tests), "failed": 0}}
assert E["items"] == [55, 13, 38, 1, 3], E["items"]
spec["facts"] = X

# The six counters of ledger section 0: read from the records commit of the previous run, then this run is added (lesson 78).
previous = subprocess.run(["git", "-C", str(repo), "show", E["record_commit_before"] + ":docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n")


def counter(prefix):
    rows = [row for row in previous.split("\n") if row.startswith(prefix)]
    assert len(rows) == 1, (prefix, len(rows))
    return int(rows[0].split("|")[2].strip())


locked, productive, failed, nolock, since8, since32 = (counter(prefix) for prefix in (
    "| Lượt đã lấy khóa, tính dồn | ", "| Trong đó có tiến triển | ", "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng | ",
    "| Lượt BUSY hoặc BLOCKED: không có khóa | ", "| Lượt có tiến triển từ review 8 gần nhất | ", "| Lượt có tiến triển từ lần rà 32 gần nhất | "))
assert locked == productive == spec["run"] - 1 and failed == 0 and (nolock, since8, since32) == (12, 6, 15), (locked, productive, failed, nolock, since8, since32)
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
assert LEFT8 == 1 and X["review8_run"] == 50, (LEFT8, X["review8_run"])
assert (words(48), words(49), words(10), words(1)) == ("bốn mươi tám", "bốn mươi chín", "mười", "một"), words(49)

WORK = ("xếp nốt {X[group_fields]} trường mã còn lại của dòng 3 ở {X[group_routes]} route (`engine/plans`, `sandbox/commands`): {X[tested_49]} trường có phép thử đối chiếu trong một phép thử âm mới của "
        "`{TEST}` (`{C[code]}`) — `intake_fields.id` và `details.schema_id` là tên trong một từ vựng cố định: mã kế hoạch thật của tenant khác đưa vào trường đó thì bị 422 ở khâu kiểm đầu vào, trước mọi "
        "câu tra, và không để lại kế hoạch hay lệnh nào; đối chứng: cùng mã yêu cầu với tên hợp lệ được chấp nhận và dựng hợp đồng của chính tenant này; {X[reasoned_new]} trường ghi lý do vì không chọn "
        "được bản ghi của scope khác — `actor_key` là nhãn khách ẩn danh do người gọi đặt, chỉ được chép vào sự kiện của campaign này; `lines.allocation_id` là mã lát cắt hóa đơn, chỉ dùng để kiểm trùng "
        "giữa các sự kiện của campaign này (hai trường này mới đọc handler, chưa có phép thử). Route `sandbox/commands` hết trạng thái quét một phần")
REMAIN = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), {X[unchecked_after]} trường chưa "
          "đối chiếu với phép thử ({X[new_fields_left]} trường `distribution.*` còn mở của route sửa storyboard); phần còn lại của dòng 3 đều cần đường ống worker pool")
MUT_BODY = ("nới kiểu của `intake_fields.id` từ bảy tên cố định thành chuỗi tùy ý (`Literal` thành `str`) thì đỏ trên SQLite ({X[m_id_str]} s: mã kế hoạch của tenant khác lượt qua khâu kiểm đầu vào và làm "
            "handler sập với `KeyError` ở bảng tra tên trường), nghĩa là lớp duy nhất giữ trường này là kiểu, không có câu tra theo phạm vi phía sau. Trường `details.schema_id` không có đột biến trong lượt này")
MUT = ("kiểm đột biến trên SQLite, đã hoàn nguyên ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ): ") + MUT_BODY
DESCRIPTIONS = {
    "test_a_record_of_another_scope_is_not_a_vocabulary_value_and_is_refused_before_any_lookup": (
        "mã kế hoạch thật của tenant khác đưa vào `intake_fields[].id` của route tạo kế hoạch engine (422, không để lại kế hoạch nào) và vào `details.schema_id` của lệnh sandbox (422, không để lại gì "
        "dưới mã yêu cầu đó); đối chứng: cùng mã yêu cầu với tên trường hợp lệ tạo được kế hoạch của tenant này (`intake_contract.selection` là `plan`), lệnh báo giá hợp lệ được chấp nhận"),
}
assert sorted(DESCRIPTIONS) == sorted(tests), tests
CLASSIFY = ("Bảng xếp loại {X[fields_listed]} trường đóng ở lượt {T[run]} (`$W/evidence/AD-05/row3-unchecked-fields-classification.json`, dựng lại bằng `r49_classify.py`): {X[tested]} trường có phép thử đối chiếu "
            "({X[tested_46]} trường của lượt {X[r46]}, {X[tested_47]} trường của lượt {X[r47]}, {X[tested_48]} trường của lượt {X[r48]}, {X[tested_49]} trường của lượt này, {X[tested_existing]} trường đã có phép thử ở "
            "`tests/test_clarification_proposal_scope.py`), {X[reasoned_total]} trường ghi lý do (`guidelines` của route đề xuất; `actor_key` và `lines.allocation_id` của `sandbox/commands`: nhãn trong một campaign, "
            "không được dùng để tra bản ghi). Không trường nào còn mở trong bảng này")
spec["matrix"] = [
    "Lượt {T[run]}: nhóm trường từ vựng của dòng 3, `{TEST}` ({S[functions]} phép thử, `{C[code]}`): " + "; ".join("`" + name + "`: " + DESCRIPTIONS[name] for name in tests) + ".",
    "",
    CLASSIFY,
    "",
    "Kiểm đột biến trên SQLite, đã hoàn nguyên ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ): " + MUT_BODY + ". Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[reasoned_after]} thao tác đóng bằng lý do, "
    "{X[not_applied]} không áp dụng; " + REMAIN + ".",
    "",
]
assert "row3-unchecked-fields-classification.json" in spec["matrix"][2] and "Không trường nào còn mở" in spec["matrix"][2]
spec["floor"] = ("Mặc định (SQLite): chạy lại ở lượt {at} ngày {T[today]} trên cây `{C[code]}` (thêm {S[functions]} phép thử của `{TEST}`, không đổi tệp dưới `app/`): "
                 "{D[collected]} phép thử thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s). So với sàn trước đó ({OLD[old_passed]} đạt, {OLD[old_skipped]} bỏ qua): "
                 "thêm {S[passed_added]} phép thử đạt và {S[skipped_added]} phép thử bỏ qua của tệp mới; phép thử bỏ qua là nhánh PostgreSQL, bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, "
                 "và đo riêng trên lab ({P[passed]} đạt). Lý do ghi ở trường 11 của phiếu AD-05.")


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
MILESTONE_OLD = span("| Milestone |", "nhóm trường `qualification_revision` của dòng 3 có phép thử từ lượt 18:35: qualification của tenant khác không đứng tên được", "đạt trên SQLite và PostgreSQL lab) |")
ITEM_KEEP = span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử;", "| IN_PROGRESS |")
assert ITEM_KEEP.endswith(STATE) and ITEM_KEEP.count("| IN_PROGRESS |") == 1, ITEM_KEEP[-120:]
ITEM_KEEP = ITEM_KEEP[:-len(STATE)]  # the state cell is written once, at the end of the new text
KIEM_THU_OLD = (f"Mặc định {OLD_DEFAULT['passed'] + OLD_DEFAULT['skipped']} phép thử trên SQLite: {OLD_DEFAULT['passed']} đạt, {OLD_DEFAULT['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
                f"{OLD_DEFAULT['subtests']} subtest đạt (lượt 18:35 ngày 12/12/2026, cây `{PREV_CODE}`;")
KE_TIEP_OLD = f"M3: AD-05 tiếp tục ({P['unswept_after']} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {P['unchecked_after']} trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8"
HEAD_OLD, TAIL_OLD = f"{sentence(words(locked))} lượt định kỳ có tiến triển tính đến lượt này;", f"review kế tiếp sau {words(8 - since8)} lượt có tiến triển nữa"
SCHEDULE_OLD = span("| Lịch |", HEAD_OLD, TAIL_OLD)
NOLock_OLD = f"{words(nolock)} lượt không có khóa; "
MIDDLE = SCHEDULE_OLD[SCHEDULE_OLD.index(NOLock_OLD) + len(NOLock_OLD):SCHEDULE_OLD.rindex(", review kế tiếp sau ")]  # the review anchor is carried over, never typed
SCHEDULE_NEW = (f"{sentence(words(productive + 1))} lượt định kỳ có tiến triển tính đến lượt này; {words(NOLock)} lượt không có khóa; " + MIDDLE + f", review kế tiếp sau {words(LEFT8)} lượt có tiến triển nữa")
assert MIDDLE.startswith("review 8 gần nhất ở đầu lượt "), MIDDLE
spec["swaps"] = [
    {"prefix": "| Milestone |", "old": MILESTONE_OLD,
     "new": MILESTONE_OLD[:-len(") |")] + "; nhóm trường từ vựng của dòng 3 có phép thử từ lượt {at}: mã kế hoạch thật của tenant khác làm tên trường nhập hay schema chi tiết đều bị 422 trước khi tra, đạt trên SQLite và PostgreSQL lab) |"},
    {"prefix": "| AD-05 |", "old": span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử;", "| IN_PROGRESS |"),
     "new": ITEM_KEEP + "; lượt {at} ngày {T[today]}: " + WORK + ", đạt trên SQLite và PostgreSQL lab; " + REMAIN + STATE},
    {"prefix": BLOCKER, "old": span(BLOCKER, f"dòng 3 có phép thử cho {P['swept_after']} trên {P['routes']} thao tác nhận mã từ thân", "trường chưa từng đối chiếu với phép thử;"),
     "new": "dòng 3 có phép thử cho {X[swept_after]} trên {X[routes]} thao tác nhận mã từ thân, {X[reasoned_after]} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items`), một không áp dụng, "
            "{X[unswept_after]} chưa có phép thử dòng 3 ghi trong ma trận, và {X[unchecked_after]} trường chưa từng đối chiếu với phép thử;"},
    {"prefix": BLOCKER, "old": span(BLOCKER, f"số của dòng 3 cập nhật ở lượt {spec['run'] - 1} (lượt 18:35);", f"số của dòng 3 cập nhật ở lượt {spec['run'] - 1} (lượt 18:35);"),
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
assert SCHEDULE_OLD.startswith("Bốn mươi tám lượt định kỳ") and SCHEDULE_OLD.endswith("sau hai lượt có tiến triển nữa"), SCHEDULE_OLD
assert SCHEDULE_NEW.startswith("Bốn mươi chín lượt định kỳ") and SCHEDULE_NEW.endswith("review kế tiếp sau một lượt có tiến triển nữa"), SCHEDULE_NEW

# The order of the remaining work: the field group (1) is done, so the list starts with the worker-pool group and is numbered again.
PLAN = spec["replace"]["| Việc kế |"]
a, b = PLAN.index("(1) {X[extra]} trường chưa đối chiếu ở"), PLAN.index("(2) {X[studio_routes]} thao tác sản xuất studio")
PLAN = PLAN[:a] + PLAN[b:]
for old, new in (("(2) {X[studio_routes]} thao tác sản xuất studio", "(1) {X[studio_routes]} thao tác sản xuất studio"),
                 ("(cùng cần đường ống worker pool: fixture `pool` của `tests/test_registry.py`)",
                  "(cùng cần đường ống worker pool: fixture `pool` của `tests/test_registry.py`; bảng xếp loại {X[fields_listed]} trường đã đóng ở `$W/evidence/AD-05/row3-unchecked-fields-classification.json`, không trường nào còn mở)"),
                 ("(3) phần dở của dòng 8", "(2) phần dở của dòng 8"), ("(4) nhánh «khối đúng được chấp nhận»", "(3) nhánh «khối đúng được chấp nhận»"),
                 ("(5) các đường workforce còn lại của dòng 4 và dòng 7", "(4) các đường workforce còn lại của dòng 4 và dòng 7"),
                 ("(6) các đường duyệt khác của dòng 2", "(5) các đường duyệt khác của dòng 2"), ("Sau (1) đến (3): ", "Sau (1) đến (2): "),
                 ("mẫu `$W/tmp/r48.json`, dựng bằng `$W/tmp/r48_spec.py <r47.json> <classification json> <repo> <W> <out>`", "mẫu `$W/tmp/r49.json`, dựng bằng `$W/tmp/r49_spec.py <r48.json> <classification json> <repo> <W> <out>`")):
    PLAN = once(PLAN, old, new)
CHECKPOINT = spec["replace"]["**Checkpoint cho lượt kế"]
HEAD_START, HEAD_END = "Việc ưu tiên: `AD-05`, {X[open_listed]} trường mã còn chưa đối chiếu của dòng 3", "cây sạch sau commit ghi sổ. "
assert CHECKPOINT.count(HEAD_START) == 1 and CHECKPOINT.index(HEAD_START) < CHECKPOINT.index(HEAD_END)
CHECKPOINT = CHECKPOINT[:CHECKPOINT.index(HEAD_START)] + (
    "Việc ưu tiên: `AD-05`, phần còn lại của dòng 3 cần đường ống worker pool ({X[studio_routes]} thao tác sản xuất studio và {X[new_fields_left]} trường `distribution.*` của route sửa storyboard) theo dòng «Việc kế»; "
    "khóa lượt kế lấy bằng mã `AD-05`. Lượt kế mở đầu bằng review quản trị tám lượt (lần thứ sáu; lần thứ năm viết ở lượt 42), rồi làm việc trên. Bắt đầu bằng: dòng «Việc kế», bảng xếp loại {X[fields_listed]} trường đã đóng ở "
    "`$W/evidence/AD-05/row3-unchecked-fields-classification.json`, phép thử có sẵn của các route ở `$W/evidence/AD-05/row3-new-routes-existing-tests.json`, phần «Dòng thêm bởi AD-05» trong "
    "`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`. Bước đầu với nhóm còn lại: dựng được đường ống worker pool của fixture `pool` (`tests/test_registry.py`) cho {X[studio_routes]} route sản xuất studio và route sửa storyboard, "
    "rồi với mỗi trường gửi bản ghi thật của scope khác (cả đối tượng cha lẫn từng con), chứng minh «không ghi gì» bằng quan sát qua API kèm đối chứng dương đã kiểm cả chiều dương; không dựng được thì ghi rõ đường nào thiếu và vì sao. "
    "Việc dang: {X[new_fields_left]} trường `distribution.*` của `workforce/runs/<rid>/storyboard-edition` còn mở, chờ đường ống worker pool (cùng fixture với {X[studio_routes]} route sản xuất studio); ") + CHECKPOINT[CHECKPOINT.index(HEAD_END):]
CHECKPOINT = once(CHECKPOINT, "mẫu `$W/tmp/r48.json`", "mẫu `$W/tmp/r49.json`")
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
    "11. Test requirements": ("Lý do số bỏ qua tăng thêm ở lượt {at}: {S[skipped_added]} biến thể nhánh PostgreSQL của `{TEST}` bỏ qua khi `AMC_TEST_PG` không đặt; nhánh đó đo riêng trên lab: {P[passed]} đạt ({psec} s); "
                              "nhánh SQLite: {L[passed]} đạt ({Lsec} s). " + sentence(MUT) + "."),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05ad-sqlite.log`, `AD-05ad-postgres.log`, `AD-05ad-ruff.log`, `AD-05ad-default.log`, tệp `AD-05ad-mutation-intake-id-str.log`; "
                              "`$W/evidence/AD-05/` giữ `row3-unchecked-fields-classification.json` (bảng xếp loại, đóng bởi `r49_classify.py`), `r49-mutation-intake-id-str.json` và bản sao của `r49_classify.py`, `r49_spec.py`, `r49.json`."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt {X[next_run]} mở đầu bằng review quản trị tám lượt (lần thứ sáu), rồi làm phần còn lại của dòng 3 cần đường ống worker pool "
                                    "({X[studio_routes]} thao tác sản xuất studio và {X[new_fields_left]} trường `distribution.*` của route sửa storyboard); lab đang chạy, container mô hình không chạy."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + WORK[0].upper() + WORK[1:] + ". " + sentence(MUT)
    + ". Không gọi mô hình (container mô hình không chạy). | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, "
    "{D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); `$W/logs/AD-05ad-*` | Lượt {X[next_run]}: review tám lượt, rồi phần còn lại của dòng 3 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập {D[collected]}. "
                   "`{TEST}` SQLite {L[passed]} đạt ({Lsec} s), với `AMC_TEST_PG=1` trên lab: {P[passed]} đạt ({psec} s); {X[mutations]} lần chạy đột biến trên SQLite: {X[red_runs]} lần đỏ đúng chỗ |")
spec["lessons"] = [
    "Trước khi dựng hành trình cho một trường có tên kết thúc bằng `id`, đọc kiểu của trường trong hợp đồng: ở lượt {T[run]} bốn trường còn lại của dòng 3 hóa ra không chọn bản ghi nào — "
    "`intake_fields.id` và `details.schema_id` là `Literal` (tên trong từ vựng cố định), `actor_key` và `lines.allocation_id` là nhãn trong một campaign. Kiểm kê theo tên chắc chắn liệt kê thừa những trường như vậy; "
    "phép thử thích hợp cho trường kiểu `Literal` là gửi mã thật của scope khác và nhận 422, còn trường nhãn thì ghi lý do kèm vị trí trong handler.",
]
assert (X["swept_after"], X["reasoned_after"], X["not_applied"], X["partial_routes"], X["unswept_after"], X["unchecked_after"], X["extra"], X["new_fields_left"]) == (30, 2, 1, 0, 6, 3, 0, 3), X
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", {k: v for k, v in X.items() if not k.startswith("m_")}, "| counters", COUNTS, "| fires without a lock since the folded number:", unfolded, "| schedule:", SCHEDULE_NEW)
