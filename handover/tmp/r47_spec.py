"""Closing spec of run 47, generated from the spec of run 46. The counts come from the facts of run 46, the classification file, the
mutation logs and the run tally; the six counters of ledger section 0 are read from the previous records commit and increased by one (lesson 78).
Every «old» text of a swap is cut from the real row of the ledger at the previous records commit, never typed.
Usage: r47_spec.py <r46.json> <classification json> <repo> <W> <out r47.json>"""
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
assert (P["swept_after"], P["unswept_after"], P["unchecked_after"], P["extra"], P["extra_routes"], P["partial"]) == (29, 6, 13, 7, 5, 3), P
assert (P["not_applied"], P["studio_routes"], P["new_left"], P["new_fields_left"], P["reasoned_after"], P["routes"], P["fields"]) == (1, 5, 1, 3, 2, 39, 108), P
assert (C["fields"], C["tested"], C["tested_run_46"], C["tested_run_47"], C["tested_existing"], C["reason"], C["open"], C["open_in_swept_routes"], C["open_in_partial_route"],
        C["open_routes"]) == (29, 21, 17, 3, 1, 1, 7, 4, 3, 4), C
assert C["fields"] == C["tested"] + C["reason"] + C["open"], C
TEST = "tests/test_knowledge_authorize_identifier_scope.py"
THIS_RUN = [e for e in classes["fields"] if e["status"] == "tested" and TEST in e["lookup"]]
GROUP_ROUTES = len({e["route"] for e in THIS_RUN})
GROUP_FIELDS = len(THIS_RUN)  # the fields of this run's group; the file lists all 29
assert (GROUP_ROUTES, GROUP_FIELDS) == (1, C["tested_run_47"]) == (1, 3), (GROUP_ROUTES, GROUP_FIELDS)
tests = re.findall(r"^def (test_\w+)", (repo / TEST).read_text(encoding="utf-8"), re.M)
assert len(tests) == 2, tests
SQLITE = {"receipt": "AD-05ab-mutation-receipt-unscoped.log", "target": "AD-05ab-mutation-target-pair.log"}
PG = {"receipt": "AD-05ab-mutation-receipt-unscoped-pg.log", "target": "AD-05ab-mutation-target-pair-pg.log"}
BROKEN = "AD-05ab-mutation-receipt-lookup-broken-spec.log"
NOFLAG = ["AD-05ab-mutation-receipt-unscoped-no-pg-flag.log", "AD-05ab-mutation-target-pair-no-pg-flag.log"]


def run(log):
    """Failed count, the arms that failed and the duration of one mutation run, read from its own log."""
    text = (W / "logs" / log).read_text(encoding="utf-8")
    line, seconds = summary_of(text)
    return {"red": int(re.search(r"(\d+) failed", line).group(1)), "arms": sorted(re.findall(r"^FAILED .+?\[(sqlite|postgres)\]", text, re.M)), "line": line,
            "seconds": f"{float(seconds):.2f}".replace(".", ",")}


sqlite, pg = ({name: run(log) for name, log in table.items()} for table in (SQLITE, PG))
broken = run(BROKEN)
noflag = [run(log) for log in NOFLAG]
assert [sqlite[name]["arms"] for name in SQLITE] == [["sqlite"], ["sqlite"]] and [sqlite[name]["red"] for name in SQLITE] == [1, 1], sqlite
assert pg["receipt"]["arms"] == ["sqlite"] and pg["receipt"]["line"].startswith("1 failed, 3 passed"), pg["receipt"]
assert pg["target"]["arms"] == ["postgres", "sqlite"] and pg["target"]["line"].startswith("2 failed, 2 passed"), pg["target"]
assert broken["arms"] == ["sqlite"] and "AttributeError" in (W / "logs" / BROKEN).read_text(encoding="utf-8"), broken
assert [r["arms"] for r in noflag] == [["sqlite"], ["sqlite"]] and all("2 skipped" in r["line"] for r in noflag), noflag
for name, logs in (("receipt", SQLITE), ("target", SQLITE), ("receipt", PG), ("target", PG)):
    # The answer the mutated handler gave instead of the refused one is read from the assertion line of the log.
    assert ("Prior receipt covers a different operation or snapshot" if name == "receipt" else "Knowledge resource not found") in (W / "logs" / logs[name]).read_text(encoding="utf-8"), (logs[name], name)
RLS = (W / "logs" / "AD-05ab-rls-catalog.log").read_text(encoding="utf-8")
assert "table knowledge_commands rowsecurity True forcerowsecurity True" in RLS and "policy knowledge_commands knowledge_read SELECT" in RLS, RLS
MUTATION_LOGS = sorted(p.name for p in (W / "logs").glob("AD-05ab-mutation-*.log"))
MUTATION_SPECS = sorted(p.name for p in (W / "evidence" / "AD-05").glob("r47-mutation-*.json"))
assert MUTATION_LOGS == sorted([*SQLITE.values(), *PG.values(), BROKEN, *NOFLAG]) and len(MUTATION_SPECS) == 3, (MUTATION_LOGS, MUTATION_SPECS)
for name in ("AD-05ab-sqlite.log", "AD-05ab-postgres.log", "AD-05ab-ruff.log", "AD-05ab-probe1.log", "AD-05ab-probe2.log", "AD-05ab-rls-catalog.log"):
    assert (W / "logs" / name).is_file(), name
for name in ("r47_classify.py", "r47_spec.py", "r47.json"):
    assert (W / "evidence" / "AD-05" / name).is_file(), name

X = {
    "routes": P["routes"], "fields": P["fields"], "group_routes": GROUP_ROUTES, "group_fields": GROUP_FIELDS, "fields_listed": C["fields"], "tested": C["tested"],
    "tested_46": C["tested_run_46"], "tested_47": C["tested_run_47"], "tested_existing": C["tested_existing"], "reasoned": C["reason"], "open_listed": C["open"],
    "reasoned_after": P["reasoned_after"], "swept_after": P["swept_after"], "unswept_after": P["unswept_after"],
    "unchecked_before": P["unchecked_after"], "unchecked_after": P["unchecked_after"] - C["tested_run_47"],
    "extra_before": P["extra"], "extra": P["extra"] - C["tested_run_47"], "extra_routes": C["open_routes"], "partial": P["partial"], "partial_routes": P["partial_routes"],
    "not_applied": P["not_applied"], "studio_routes": P["studio_routes"], "new_left": P["new_left"], "new_fields_left": P["new_fields_left"],
    "previous_run": 46, "next_run": 48, "mutation_logs": len(MUTATION_LOGS), "mutation_specs": len(MUTATION_SPECS), "mutations": len(MUTATION_LOGS),
    "red_runs": sum(table[name]["red"] > 0 for table, name in ((sqlite, "receipt"), (sqlite, "target"), (pg, "target"))),
    "green_runs": int(pg["receipt"]["line"].startswith("1 failed, 3 passed")), "broken_runs": 1, "duplicate_runs": len(noflag),
}
assert X["unchecked_after"] == X["extra"] + X["partial"] + X["new_fields_left"], X
assert X["unswept_after"] == X["studio_routes"] + X["new_left"] and X["open_listed"] == X["extra"] + X["partial"], X
assert X["extra"] == C["open_in_swept_routes"] and X["partial"] == C["open_in_partial_route"] and X["extra"] == X["extra_before"] - X["tested_47"], X
X.update({"m_" + name: value["seconds"] for name, value in sqlite.items()})
X.update({"m_" + name + "_pg": value["seconds"] for name, value in pg.items()})
assert X["mutations"] == X["red_runs"] + X["green_runs"] + X["broken_runs"] + X["duplicate_runs"], X
assert (X["partial_routes"], X["not_applied"], X["studio_routes"]) == (1, 1, 5), X


def sentence(text):
    """The same fragment when it follows a period instead of a colon."""
    return text[0].upper() + text[1:]


spec.update(tag="r47", log_prefix="AD-05ab", run=47, test_file=TEST, codes=[404, 200, 409, 500], matrix_names_test=True)
E = spec["expect"]
OLD_DEFAULT = dict(E["default"])
PREV_CODE = E["code_commit"]
assert (OLD_DEFAULT["passed"], OLD_DEFAULT["skipped"], OLD_DEFAULT["subtests"]) == (679, 382, 43), OLD_DEFAULT
E.update(head="f88b191", record_commit_before="b9bf6e6", code_commit="f88b191", code_commit_before="b9bf6e6")
E.pop("code_commits", None)  # one test commit in this run
E["floor_before"] = {"old_passed": OLD_DEFAULT["passed"], "old_skipped": OLD_DEFAULT["skipped"], "old_collected": OLD_DEFAULT["passed"] + OLD_DEFAULT["skipped"]}
E["new"] = {"functions": len(tests), "passed_added": len(tests), "skipped_added": len(tests)}  # each function has a SQLite variant and a skipped PostgreSQL one
E["default"] = {"passed": OLD_DEFAULT["passed"] + len(tests), "skipped": OLD_DEFAULT["skipped"] + len(tests), "subtests": OLD_DEFAULT["subtests"]}
E["postgres"] = {"log": "AD-05ab-postgres.log", "passed": 2 * len(tests)}
E["arms"] = {"L": {"log": "AD-05ab-sqlite.log", "passed": len(tests), "failed": 0}}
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
assert locked == productive == spec["run"] - 1 and failed == 0 and (nolock, since8, since32) == (10, 4, 13), (locked, productive, failed, nolock, since8, since32)
COUNTS = [locked + 1, productive + 1, failed, nolock, since8 + 1, since32 + 1]
spec["counters"] = COUNTS + ["Sau review quản trị lần thứ 5; review gần nhất ở đầu lượt 15:27 ngày 12/12/2026"]
# The closing tool adds the fires without a lock that were tallied since the folded number to the fourth counter; the schedule row must name the same total.
tally = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
unfolded = len([line for line in tally[folded:] if " BUSY " in line or " BLOCKED " in line])
assert folded == nolock, (folded, nolock)
NOLock = nolock + unfolded
UNITS = ["", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def words(value):
    unit = {4: "tư", 5: "lăm"}.get(value % 10, UNITS[value % 10])  # 44 reads «bốn mươi tư», 45 «bốn mươi lăm»
    if value < 10:
        return UNITS[value]
    return "mười" + ("" if value == 10 else " " + unit) if value < 20 else UNITS[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


LEFT8 = 8 - COUNTS[4]
X["review8_run"] = spec["run"] + LEFT8
assert LEFT8 == 3 and X["review8_run"] == 50, (LEFT8, X["review8_run"])
assert (words(46), words(47), words(10), words(11), words(4), words(3), words(5)) == ("bốn mươi sáu", "bốn mươi bảy", "mười", "mười một", "bốn", "ba", "năm"), words(47)

WORK = ("quét nốt nhóm trường của route ủy quyền tri thức ({X[group_fields]} trường ở {X[group_routes]} route): {X[tested_47]} trường có phép thử đối chiếu trong hai phép thử âm mới của `{TEST}` (`{C[code]}`) — "
        "`previous_receipt`: biên nhận hàng đợi thật của tenant khác đưa làm giấy trước cho manifest của tenant này thì 404, cùng câu trả lời với một mã không tồn tại ở đâu; "
        "`target.campaign_id`, `target.brief_id`: campaign hoặc brief của scope khác đưa làm mục tiêu của manifest gắn campaign thì 409 ngay ở phép so cặp của handler, trước mọi câu tra; "
        "ở cả hai phép thử hai lần gửi cùng một mã lệnh đều bị từ chối và mã đó vẫn nhận đúng thân của mình sau đó (200)")
REMAIN = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), một thao tác quét một phần (`sandbox/commands`), "
          "{X[unchecked_after]} trường chưa đối chiếu với phép thử ({X[extra]} trường ở {X[extra_routes]} route đã quét, {X[partial]} trường của `sandbox/commands`, {X[new_fields_left]} trường `distribution.*` còn mở)")
REMAIN_ONCE = ("còn {X[unswept_after]} thao tác chưa có phép thử dòng 3 ghi trong ma trận ({X[studio_routes]} thao tác sản xuất studio và {X[new_left]} route mới của kiểm kê ba), "
               "{X[unchecked_after]} trường chưa đối chiếu với phép thử ({X[extra]} trường ở {X[extra_routes]} route đã quét, {X[partial]} trường của `sandbox/commands`, {X[new_fields_left]} trường `distribution.*` còn mở)")
MUT_BODY = ("gỡ phạm vi ở câu tra `previous_receipt` (`s.get` thành câu tra thẳng theo `id`) thì đỏ trên SQLite ({X[m_receipt]} s; 409 «Prior receipt covers a different operation or snapshot» thay cho 404) "
            "và còn xanh trên PostgreSQL ({X[m_receipt_pg]} s: trong cùng một lần chạy chỉ nhánh SQLite đỏ; bảng `knowledge_commands` bật và buộc RLS với chính sách `knowledge_read`, nên câu tra không còn bộ lọc phạm vi "
            "vẫn không thấy biên nhận của tenant khác — đọc từ catalog `pg_class` và `pg_policies` của lab, chưa ghi vết ngay câu tra trong lượt này); "
            "gỡ phép so cặp `target` (`if expected != supplied` thành `if False`) thì đỏ trên cả hai nhánh ({X[m_target]} s trên SQLite, {X[m_target_pg]} s trên lab; 404 thay cho 409: lớp tra `describe` của `app/knowledge_target.py` giữ tiếp). "
            "{X[broken_runs]} lần chạy với đặc tả hỏng cho đỏ sai chỗ (`s.db.get` thay cho `s.get`: câu gửi mã ngẫu nhiên thành 500 trước khi phép thử tới phép so; đặc tả sửa thành câu tra thẳng kèm `or missing()` rồi chạy lại) "
            "và {X[duplicate_runs]} lần lặp nhánh SQLite dưới tên log có đuôi `-pg` vì chưa đặt cờ `AMC_TEST_PG`; các log này giữ lại, không tính là bằng chứng riêng")
MUT = ("kiểm đột biến trên `app/business_knowledge.py`, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh trên nhánh PostgreSQL, "
       "{X[broken_runs]} lần đặc tả hỏng, {X[duplicate_runs]} lần lặp nhánh SQLite): ") + MUT_BODY
DESCRIPTIONS = {
    "test_authorization_cannot_stand_on_a_receipt_of_another_tenant": (
        "ủy quyền `qa` cho manifest của tenant này với `previous_receipt` là biên nhận hàng đợi thật của tenant khác: 404 «Knowledge resource not found» ở cả hai lần gửi cùng một mã lệnh, "
        "cùng câu trả lời với một mã không tồn tại ở đâu; đối chứng: cùng mã lệnh với biên nhận của chính tenant được chấp nhận (200, biên nhận ghi đúng `previous_receipt` đó, gửi lại trả cùng một biên nhận), "
        "và sau khi mã đã ghi thì biên nhận của tenant khác dưới mã đó trả 409 «Command key already used with different inputs»"),
    "test_authorization_cannot_point_at_the_target_of_another_scope": (
        "ủy quyền `queue` cho manifest gắn campaign của tenant này với `target` là campaign và brief của tenant khác (cả target, riêng campaign, riêng brief): "
        "409 «Snapshot target differs; a brand foundation receipt cannot authorize campaign work» ở cả hai lần gửi cùng một mã lệnh; "
        "đối chứng: cùng mã lệnh với target mà manifest được tạo cho thì được chấp nhận (200, `target.kind` là `campaign_brief`)"),
}
assert sorted(DESCRIPTIONS) == sorted(tests), tests
CLASSIFY = ("Bảng xếp loại {X[fields_listed]} trường cập nhật ở lượt {T[run]} (`$W/evidence/AD-05/row3-unchecked-fields-classification.json`, dựng lại bằng `r47_classify.py` từ bảng của lượt {X[previous_run]}): "
            "{X[tested]} trường có phép thử đối chiếu ({X[tested_46]} trường ở hai phép thử của lượt {X[previous_run]}, {X[tested_47]} trường ở hai phép thử của lượt này, {X[tested_existing]} trường đã có phép thử ở "
            "`tests/test_clarification_proposal_scope.py`), {X[reasoned]} trường ghi lý do, {X[open_listed]} trường còn mở: `intake_fields.id` của `engine/plans`; `qualification_revision` của ba route "
            "`content-evidence/research-instructions`, `content-evidence/resolutions`, `studio/content-handoff` (đi qua `approved_mandate`, một `store.get` có phạm vi); `actor_key`, `details.schema_id`, "
            "`lines.allocation_id` của `sandbox/commands`. {X[open_listed]} trường còn mở này chưa có phép thử: {X[extra]} trường đầu đã đọc handler, ba trường của `sandbox/commands` chưa đọc.")
spec["matrix"] = [
    "Lượt {T[run]}: nhóm trường của route ủy quyền tri thức, `{TEST}` ({S[functions]} phép thử, `{C[code]}`): " + "; ".join("`" + name + "`: " + DESCRIPTIONS[name] for name in tests) + ".",
    "",
    CLASSIFY,
    "",
    "Kiểm đột biến trên `app/business_knowledge.py`, đã hoàn nguyên sau mỗi lần ({X[mutations]} lần chạy: {X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh trên nhánh PostgreSQL, {X[broken_runs]} lần đặc tả hỏng, "
    "{X[duplicate_runs]} lần lặp nhánh SQLite): " + MUT_BODY + ". Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[reasoned_after]} thao tác đóng bằng lý do, {X[not_applied]} không áp dụng, "
    "{X[partial_routes]} quét một phần (`sandbox/commands`); " + REMAIN_ONCE + ".",
    "",
]
assert "row3-unchecked-fields-classification.json" in spec["matrix"][2] and "chưa có phép thử" in spec["matrix"][2]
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


def once(text, old, new):
    """Replace the one occurrence of `old` in a template carried over from the previous spec."""
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


BLOCKER = "| Chín dòng thiếu của ma trận chưa đóng hết (AD-05,"
MILESTONE_OLD = span("| Milestone |", "quét cấp trường của dòng 3 có phép thử từ lượt 17:26: ba route marketing của không gian làm việc", "đạt trên SQLite và PostgreSQL lab) |")
STATE = " | IN_PROGRESS |"
ITEM_KEEP = span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử;", "| IN_PROGRESS |")
assert ITEM_KEEP.endswith(STATE) and ITEM_KEEP.count("| IN_PROGRESS |") == 1, ITEM_KEEP[-120:]
ITEM_KEEP = ITEM_KEEP[:-len(STATE)]  # the state cell is written once, at the end of the new text
KIEM_THU_OLD = (f"Mặc định {OLD_DEFAULT['passed'] + OLD_DEFAULT['skipped']} phép thử trên SQLite: {OLD_DEFAULT['passed']} đạt, {OLD_DEFAULT['skipped']} bỏ qua, 0 lỗi, 0 xfail, "
                f"{OLD_DEFAULT['subtests']} subtest đạt (lượt 17:26 ngày 12/12/2026, cây `{PREV_CODE}`;")
KE_TIEP_OLD = f"M3: AD-05 tiếp tục ({P['unswept_after']} thao tác của dòng 3 chưa có phép thử ghi trong ma trận và {P['unchecked_after']} trường mã chưa đối chiếu với phép thử, rồi phần dở của dòng 8"
HEAD_OLD, TAIL_OLD = f"{sentence(words(locked))} lượt định kỳ có tiến triển tính đến lượt này;", f"review kế tiếp sau {words(8 - since8)} lượt có tiến triển nữa"
SCHEDULE_OLD = span("| Lịch |", HEAD_OLD, TAIL_OLD)
NOLock_OLD = f"{words(nolock)} lượt không có khóa; "
# The review anchor (date and time) is carried over from the previous row, never typed.
MIDDLE = SCHEDULE_OLD[SCHEDULE_OLD.index(NOLock_OLD) + len(NOLock_OLD):SCHEDULE_OLD.rindex(", review kế tiếp sau ")]
SCHEDULE_NEW = (f"{sentence(words(productive + 1))} lượt định kỳ có tiến triển tính đến lượt này; {words(NOLock)} lượt không có khóa; " + MIDDLE
                + f", review kế tiếp sau {words(LEFT8)} lượt có tiến triển nữa")
assert MIDDLE.startswith("review 8 gần nhất ở đầu lượt ") and " ngày 12/12/2026" in MIDDLE, MIDDLE
spec["swaps"] = [
    {"prefix": "| Milestone |", "old": MILESTONE_OLD,
     "new": MILESTONE_OLD[:-len(") |")] + "; nhóm trường của route ủy quyền tri thức có phép thử từ lượt {at}: biên nhận của tenant khác không làm được giấy trước cho manifest của tenant này (404), "
            "target của scope khác không đặt được cho manifest gắn campaign (409), đạt trên SQLite và PostgreSQL lab) |"},
    {"prefix": "| AD-05 |", "old": span("| AD-05 |", "trường còn mở của route sự kiện tri thức cũng có phép thử;", "| IN_PROGRESS |"),
     "new": ITEM_KEEP + "; lượt {at} ngày {T[today]}: " + WORK + ", đạt trên SQLite và PostgreSQL lab; " + REMAIN + STATE},
    {"prefix": BLOCKER, "old": span(BLOCKER, f"dòng 3 có phép thử cho {P['swept_after']} trên {P['routes']} thao tác nhận mã từ thân", "trường chưa từng đối chiếu với phép thử;"),
     "new": "dòng 3 có phép thử cho {X[swept_after]} trên {X[routes]} thao tác nhận mã từ thân, {X[reasoned_after]} thao tác đóng bằng lý do (`knowledge/revisions`, `…/catalog/items`), một thao tác quét một phần (`sandbox/commands`), "
            "một không áp dụng, {X[unswept_after]} chưa có phép thử dòng 3 ghi trong ma trận, và {X[unchecked_after]} trường chưa từng đối chiếu với phép thử;"},
    {"prefix": BLOCKER, "old": span(BLOCKER, f"số của dòng 3 cập nhật ở lượt {spec['run'] - 1} (lượt 17:26);", f"số của dòng 3 cập nhật ở lượt {spec['run'] - 1} (lượt 17:26);"),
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
assert SCHEDULE_OLD.startswith("Bốn mươi sáu lượt định kỳ") and SCHEDULE_OLD.endswith("sau bốn lượt có tiến triển nữa"), SCHEDULE_OLD
assert SCHEDULE_NEW.startswith("Bốn mươi bảy lượt định kỳ") and SCHEDULE_NEW.endswith("review kế tiếp sau ba lượt có tiến triển nữa"), SCHEDULE_NEW
assert f"{words(NOLock)} lượt không có khóa;" in SCHEDULE_NEW, SCHEDULE_NEW

OLD_PLAN = spec["replace"]["| Việc kế |"]
PLAN = once(OLD_PLAN, "(1) {X[extra]} trường chưa đối chiếu ở {X[extra_routes]} route đã quét (`intake_fields.id` của `engine/plans`; `previous_receipt`, `target.brief_id`, `target.campaign_id` của `knowledge/authorize`; `qualification_revision` của ",
            "(1) {X[extra]} trường chưa đối chiếu ở {X[extra_routes]} route đã quét (`intake_fields.id` của `engine/plans`; `qualification_revision` của ")
PLAN = once(PLAN, "`content-evidence/research-instructions`, `content-evidence/resolutions`, `studio/content-handoff`) và {X[partial]} trường của `sandbox/commands`",
            "`content-evidence/research-instructions`, `content-evidence/resolutions`, `studio/content-handoff`, đi qua `approved_mandate`) và {X[partial]} trường của `sandbox/commands`")
PLAN = once(PLAN, "mẫu `$W/tmp/r46.json`, dựng bằng `$W/tmp/r46_spec.py <r45.json> <classification json> <repo> <W> <out>`",
            "mẫu `$W/tmp/r47.json`, dựng bằng `$W/tmp/r47_spec.py <r46.json> <classification json> <repo> <W> <out>`")
PLAN = once(PLAN, "(giữ `AMC_TEST_PG`, chạy trong môi trường lab); ", "(giữ `AMC_TEST_PG`, chạy trong môi trường lab; tệp môi trường của lab không đặt biến này, phải `export AMC_TEST_PG=1` trong cùng một subshell); ")
PLAN = once(PLAN, "tệp đặc tả phải được kiểm biên dịch trước khi chạy và mỗi lần chạy giữ một log riêng; ",
            "tệp đặc tả phải được kiểm biên dịch trước khi chạy, giữ nguyên nhánh «không tìm thấy» của câu tra bị thay và mỗi lần chạy giữ một log riêng; ")
assert "previous_receipt" not in PLAN and "r47_spec.py" in PLAN and "export AMC_TEST_PG=1" in PLAN, PLAN
CHECKPOINT = spec["replace"]["**Checkpoint cho lượt kế"]
CHECKPOINT = once(CHECKPOINT, "mẫu `$W/tmp/r46.json`", "mẫu `$W/tmp/r47.json`")
CHECKPOINT = once(CHECKPOINT, "một lớp còn xanh trên PostgreSQL có thể do RLS, ghi vết ngay câu tra; ",
                 "một lớp còn xanh trên PostgreSQL có thể do RLS, ghi vết ngay câu tra; một lần đỏ chỉ là bằng chứng khi vết đỏ đúng dòng phép so của phép thử; ")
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
                              "nhánh SQLite: {L[passed]} đạt ({Lsec} s). Trong phép thử biên nhận, mã ngẫu nhiên chỉ dùng để so câu trả lời, còn phạm vi chứng minh bằng biên nhận thật của tenant khác kèm phép đối chứng dương. "
                              + sentence(MUT) + "."),
    "14. Required evidence": ("Thêm ở lượt {at}: `$W/logs/AD-05ab-sqlite.log`, `AD-05ab-postgres.log`, `AD-05ab-ruff.log`, `AD-05ab-default.log`, {X[mutation_logs]} tệp `AD-05ab-mutation-*.log` "
                              "({X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh trên nhánh PostgreSQL, {X[broken_runs]} lần đặc tả hỏng, {X[duplicate_runs]} lần lặp nhánh SQLite), "
                              "`AD-05ab-rls-catalog.log` (cờ RLS và tên chính sách của hai bảng `knowledge_commands`, `knowledge_snapshots` ở lab), hai phép thăm dò `AD-05ab-probe1.log` và `AD-05ab-probe2.log`; "
                              "`$W/evidence/AD-05/` giữ `row3-unchecked-fields-classification.json` (bảng xếp loại, dựng lại bởi `r47_classify.py`), {X[mutation_specs]} tệp `r47-mutation-*.json` "
                              "và bản sao của `r47_classify.py`, `r47_spec.py`, `r47.json`."),
    "15. Stop, rollback, handoff": ("Bàn giao từ lượt {at}: AD-05 giữ IN_PROGRESS; lượt {X[next_run]} làm {X[open_listed]} trường mã còn chưa đối chiếu của dòng 3 theo dòng «Việc kế», không mở đầu bằng review "
                                    "(lần thứ sáu mở ở lượt {X[review8_run]}); {X[new_fields_left]} trường `distribution.*` của route sửa storyboard chờ đường ống worker pool; lab đang chạy, container mô hình không chạy."),
}
spec["journal"] = (
    "| 2026-12-12, {started} đến {at} | AD-05 | `AD-05` giữ IN_PROGRESS. " + WORK[0].upper() + WORK[1:] + ". " + sentence(MUT)
    + ". Không gọi mô hình (container mô hình không chạy). | `{C[code]}` (phép thử), commit ghi sổ của lượt này | Bộ mặc định trên cây `{C[code]}`: {D[collected]} thu thập, {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, "
    "{D[subtests]} subtest đạt ({sec} s); phép thử mới: SQLite {L[passed]} đạt ({Lsec} s), lab {P[passed]} đạt ({psec} s); `$W/logs/AD-05ab-*` | Lượt {X[next_run]}: các trường mã còn chưa đối chiếu của dòng 3 |")
spec["measure"] = ("| Bộ mặc định, cây `{C[code]}`, lượt {at} ngày {T[today]} | {D[passed]} đạt, {D[skipped]} bỏ qua, 0 lỗi, 0 xfail, {D[subtests]} subtest đạt ({sec} s); thu thập {D[collected]}. "
                   "`{TEST}` SQLite {L[passed]} đạt ({Lsec} s), với `AMC_TEST_PG=1` trên lab: {P[passed]} đạt ({psec} s); {X[mutations]} lần chạy đột biến trên `app/business_knowledge.py`: "
                   "{X[red_runs]} lần đỏ đúng chỗ, {X[green_runs]} lần còn xanh trên nhánh PostgreSQL, {X[broken_runs]} lần đặc tả hỏng, {X[duplicate_runs]} lần lặp nhánh SQLite |")
spec["lessons"] = [
    "Một đặc tả đột biến phải giữ nguyên nhánh «không tìm thấy» của câu tra bị thay: ở lượt {T[run]} thay `s.get` bằng `s.db.get` làm cả mã không tồn tại thành 500, nên phép thử đỏ sai chỗ "
    "(ở câu gửi mã ngẫu nhiên, trước khi tới phép so của phép thử); dạng tương đương chỉ gỡ phạm vi là câu tra thẳng theo `id` kèm `or missing()`. "
    "Trước khi coi một lần đỏ là bằng chứng, đọc trong vết đúng dòng phép thử đã đỏ và câu trả lời trong phép so.",
    "`$W/tmp/code_mutate_pg.py` giữ `AMC_TEST_PG` nhưng tệp môi trường của lab không đặt biến này: phải `export AMC_TEST_PG=1` trong cùng một subshell, nếu không lần chạy lặp lại nhánh SQLite "
    "(kết quả «1 failed, 1 passed, 2 skipped» y như lần chạy SQLite) dưới tên log có đuôi `-pg`; đổi tên log đó và chạy lại, không xóa.",
]
assert (X["swept_after"], X["reasoned_after"], X["not_applied"], X["partial_routes"], X["unswept_after"], X["unchecked_after"], X["extra"], X["new_fields_left"]) == (29, 2, 1, 1, 6, 10, 4, 3), X
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("written", out.name, "| facts", {k: v for k, v in X.items() if not k.startswith("m_")}, "| counters", COUNTS, "| fires without a lock since the folded number:", unfolded, "| schedule:", SCHEDULE_NEW)
