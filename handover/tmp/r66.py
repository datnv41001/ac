"""Run 66: the eighth eight-run review at the head of the run (archive part A: ten questions; ledger section 0: the review counter
reset; section 12: where the next reviews open), then the progress of AD-07 (AGY-03 Commercial in the sandbox): data and API of
the module exist with tests green on SQLite and on the PostgreSQL lab; the first default run was red on the pinned inventory of
body identifier fields, the route is pinned and the suite is green again; the lab migrate tool failed four times because it ran
before the runtime fingerprint was recorded and passed after. Every number comes from the test logs, the lock logs, the three
fact files, the catalog, the ledger row it replaces or the clock.
Usage: r66.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
PREFIX, CODE, PREV, MODULE, SHEET_COMMIT = "AD-07a", "060b128", "09ab1a4", "d75599b", "434c5b9"
BRIEF = "### AD-07 · AGY-03 Commercial trong sandbox"
AUDIT_TEST = "test_every_staff_write_leaves_one_audit_event_and_a_client_signoff_leaves_none"
SWEEP_TEST = "test_a_client_of_another_tenant_named_in_the_body_cannot_receive_a_statement_of_work"
INVENTORY_TEST = "test_every_identifier_field_of_every_mutating_route_is_on_the_pinned_list"
ROUTE = "POST /api/tenants/{tenant_id}/commercial/sows"
PUBLISH_ERROR = "Unsupported adapter, role or skill version for director"
c = Closing(repo, W, DRY, "r66")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))
NOW = datetime.now()


def git(*args):
    import subprocess
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def d1(value):
    return f"{value:.1f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 66 → «sáu mươi sáu»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def vi(iso):
    """«2026-12-13 02:51» → «02:51 ngày 13/12/2026»."""
    day, clock = iso.split(" ")
    y, m, dd = day.split("-")
    return f"{clock} ngày {dd}/{m}/{y}"


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


# --- facts from logs, files and Git ----------------------------------------------------------------------------------------------------------
RED_LOG = f"{PREFIX}-default-red.log"
assert c.log(RED_LOG).split("\n")[0] == f"tree {MODULE} uncommitted=0", c.log(RED_LOG).split("\n")[0]
RED = c.fact(first_default=log(RED_LOG))["first_default"]
assert (RED["passed"], RED["failed"], RED["skipped"]) == (701, 1, 411) and f"FAILED tests/test_body_identifier_inventory.py::{INVENTORY_TEST}" in c.log(RED_LOG), RED
D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
assert D["exit"] == 0 and D["failed"] == 0 and D["xfail"] == 0, D
LAB = c.pytest_log(f"{PREFIX}-lab.log", tree=CODE)["pytest"]
assert (LAB["passed"], LAB["skipped"], LAB["exit"]) == (18, 0, 0) and "failed" not in LAB["line"], LAB
c.fact(lab_seconds_text=str(LAB["seconds"]).replace(".", ","))
FIRST = c.fact(first_lab=log(f"{PREFIX}-lab-1.log"))["first_lab"]
assert (FIRST["passed"], FIRST["failed"]) == (5, 3), FIRST
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
MUT = c.log(f"{PREFIX}-mutation.log")
mut = re.search(r"^tree ([0-9a-f]{7}) uncommitted=(\d+)", MUT, re.M)
mut_summary = re.search(r"^(\d+) failed, (\d+) skipped, (\d+) deselected", MUT, re.M)
assert "MUTATION: app.commercial.audit replaced by a no-op in memory" in MUT and mut and mut_summary, MUT[:300]
assert f"FAILED tests/test_commercial.py::{AUDIT_TEST}[sqlite]" in MUT and "assert [] == [(" in MUT, MUT[-600:]
M = c.fact(mutation={"tree": mut.group(1), "uncommitted": int(mut.group(2)), "failed": int(mut_summary.group(1)), "skipped": int(mut_summary.group(2)),
                     "deselected": int(mut_summary.group(3))})
assert (M["mutation"]["failed"], M["mutation"]["skipped"], M["mutation"]["deselected"], M["mutation"]["tree"]) == (1, 1, 6, SHEET_COMMIT), M
F = c.fact(**json.loads((W / "evidence" / "AD-07" / "review8-8-facts.json").read_text(encoding="utf-8")))
F2 = c.fact(**json.loads((W / "evidence" / "AD-07" / "review8-8-facts2.json").read_text(encoding="utf-8")))
assert (F["run_rows_window"], F["items"], F["commits_since"], F["commit_kinds"], F["code_commits"]) == (
    8, {"AD-06": 3, "AD-05": 3, "AD-55": 1, "M3": 1}, 20, {"tests only": 5, "records and docs": 12, "product code": 3}, ["a6c6d2d", "3740781", "08f04f6"]), F["items"]
assert sum(F["commit_kinds"].values()) == F["commits_since"] and len(F2["records"]) == len(F2["per_run"]) == 8 and F2["records"][0] == PREV, F2["records"]
assert F["floor_then"]["cost_calls"] == F["floor_now"]["cost_calls"], "the model-call row of the ledger changed inside the window"
RUNS = {}
for index, run in enumerate(F2["per_run"]):
    RUNS.setdefault(run["item"], []).append(index + 1)
c.fact(runs=RUNS)
assert sorted(RUNS) == sorted(F["items"]) and [len(RUNS[item]) for item in F["items"]] == list(F["items"].values()), RUNS
GROWTH = c.fact(growth=[run["sheet_growth"] for run in F2["per_run"] if run["sheet_growth"] is not None])["growth"]
assert len(GROWTH) == F2["growth_measured"] == 5 and not F2["growth_over_1500"] and max(GROWTH) <= 1500, GROWTH
DRY_LOGS = c.fact(dry_per_run=[run["dry_logs"] for run in F2["per_run"]])["dry_per_run"]
assert sum(DRY_LOGS) == F2["dry_logs_total"] == 76, DRY_LOGS
assert sum(run["new_tool_scripts"] for run in F2["per_run"]) == F2["new_tool_scripts_total"] == 120
TEST = (repo / "tests" / "test_commercial.py").read_text(encoding="utf-8")
APP = (repo / "app" / "commercial.py").read_text(encoding="utf-8")
SQL = (repo / "migrations" / "commercial" / "001_sow.sql").read_text(encoding="utf-8")
PIN = (repo / "tests" / "test_body_identifier_inventory.py").read_text(encoding="utf-8")
events = re.findall(r'audit\(db, membership, user, "(commercial\.[a-z_]+)"', APP)
tested = set(re.findall(r'"(commercial\.[a-z_]+)"', TEST))
C = c.fact(tests=len(re.findall(r"^def test_", TEST, re.M)), api_tests=len(re.findall(r"^def test_\w+\(api, agency\)", TEST, re.M)), events=len(events),
           event_names=events, operations=len(re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", APP, re.M)),
           tables=len([name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", SQL) if not name.endswith("_versions")]),
           policies=len(re.findall(r"CREATE POLICY", SQL)), pinned=len(re.findall(r'^    "(?:POST|PUT|PATCH) ', PIN, re.M)), audit_test=AUDIT_TEST, sweep_test=SWEEP_TEST,
           stage=3, fields=15, codes=["AGY-03", "WF-01", "WF-21"], route=ROUTE, limit=1500, long_fields=[6, 10, 11, 14, 15], minutes=[20, 30, 60], schema=27)
assert (C["tests"], C["api_tests"], C["events"], C["operations"], C["tables"], C["policies"], C["pinned"]) == (6, 4, 2, 5, 3, 7, 42), C
assert set(events) == tested == {"commercial.sow_created", "commercial.sow_revised"}, (sorted(tested), events)
assert f'"{ROUTE}": (' in PIN and SWEEP_TEST in TEST and "    def test_" not in TEST
ROLES = json.loads((repo / "catalog" / "agent_roles.json").read_text(encoding="utf-8"))
WORKFLOWS = json.loads((repo / "catalog" / "workflows.json").read_text(encoding="utf-8"))
TRACE = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
PR9_TABLE = TRACE[TRACE.index("## 49 module"):] if "## 49 module" in TRACE else ""
module_ids = sorted(set(re.findall(r"\b(?:SAA|AGY|MKT|[A-Z]{3,4})-\d\d\b", PR9_TABLE.split("\n## ")[0])))
K = c.fact(roles=len(ROLES), workflows=len(WORKFLOWS), roles_spec=sum(r.get("status") == "specification_only" for r in ROLES),
           workflows_spec=sum(w.get("status") == "specification_only" for w in WORKFLOWS), modules=len(module_ids))
assert (K["roles"], K["workflows"], K["modules"]) == (37, 24, 49), K
registry = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
FP = c.fact(fingerprints=len(registry), fp=list(registry)[-1], fp_short=list(registry)[-1][:12])
assert FP["fp_short"] == "2dccd09d4328" and FP["fingerprints"] == 189 and FP["fingerprints"] == C["pinned"] + 147, FP
assert "APPROVABLE" in c.log(f"{PREFIX}-lock-check-fence.log") and "APPROVED" in c.log(f"{PREFIX}-lock-append.log")
APPEND = (W / "logs" / f"{PREFIX}-lock-append.log").stat().st_mtime
FP_AT = c.fact(fp_at=datetime.fromtimestamp(APPEND).strftime("%H:%M"))["fp_at"]
MIG = sorted((W / "logs").glob(f"{PREFIX}-lab-migrate-*.log"))
FAILED_MIG = [p for p in MIG if PUBLISH_ERROR in p.read_text(encoding="utf-8", errors="replace")]
OK_MIG = [p for p in MIG if "migrate exit=0" in p.read_text(encoding="utf-8", errors="replace")]
assert len(MIG) == 5 and len(FAILED_MIG) == 4 and len(OK_MIG) == 1, ([p.name for p in MIG], [p.name for p in FAILED_MIG], [p.name for p in OK_MIG])
assert all(p.stat().st_mtime < APPEND for p in FAILED_MIG) and all(p.stat().st_mtime > APPEND for p in OK_MIG), "the order of the attempts and the fingerprint"
MIGF = c.fact(migrate_failed=len(FAILED_MIG), migrate_from=datetime.fromtimestamp(min(p.stat().st_mtime for p in FAILED_MIG)).strftime("%H:%M"),
              migrate_to=datetime.fromtimestamp(max(p.stat().st_mtime for p in FAILED_MIG)).strftime("%H:%M"))
assert (MIGF["migrate_from"], MIGF["migrate_to"], FP_AT) == ("08:48", "08:55", "08:56"), MIGF
LF = c.fact(**json.loads((W / "evidence" / "AD-07" / "lab-facts.json").read_text(encoding="utf-8")))
assert (LF["support_versions"], LF["commercial_versions"], LF["commercial_tables"], LF["commercial_policies"], LF["containers"]) == ([1], [1], 3, 7, {"amc-auto-pg": "running"}), LF
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_day=old.group(2), floor_code=old.group(3))
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [65, 65, 0, 12, 7, 0], values
review_no = int(re.search(r"Sau review quản trị lần thứ (\d+)", c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")]).group(1))
assert values[4] + 1 == review_no + 1 == 8, (values, review_no)
OPENED = git("log", "--format=%h", "-S", BRIEF, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
N = c.fact(
    run=values[0] + 1, prev=values[0], next_run=values[0] + 2, first_run=values[0] + 1 - F["run_rows_window"], review_no=review_no, this_review=review_no + 1,
    next_review_no=review_no + 2, review8_run=values[0] + 9, next_r32=97, prefix=PREFIX, code=CODE, prev_code=PREV, module=MODULE, sheet_commit=SHEET_COMMIT, opened=OPENED,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)),
    from_red_collected=collected - (RED["passed"] + RED["skipped"] + RED["failed"]), from_red_passed=passed - RED["passed"], from_red_skipped=skipped - RED["skipped"],
    hours=F["hours"], first_vi=vi(F["first"]), open58_vi=vi(F["last"].split(" ")[0] + " " + F["review_run_opened"]), widths=[1440, 820, 390],
)
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2), old.group(1)) == (1105, 698, 407, 43, "33915f9", "13/12/2026", "08:27"), N
# The module adds six test functions: four on the two-branch fixture (ten variants: five pass and five are skipped by the default suite).
assert (N["added_passed"], N["added_skipped"], N["added_collected"], N["from_red_collected"], N["from_red_passed"], N["from_red_skipped"]) == (5, 5, 10, 2, 2, 1), N
assert (N["run"], N["prev"], N["next_run"], N["first_run"], N["review8_run"], N["next_r32"], N["this_review"], N["next_review_no"]) == (66, 65, 67, 58, 74, 97, 8, 9), N
assert OPENED == SHEET_COMMIT, OPENED
assert (RUNS["AD-06"], RUNS["AD-05"], RUNS["AD-55"], RUNS["M3"]) == ([6, 7, 8], [1, 2, 3], [5], [4]), RUNS
RUN = {item: [N["first_run"] + index - 1 for index in indexes] for item, indexes in RUNS.items()}
c.fact(run_numbers=RUN)
assert (RUN["AD-06"], RUN["AD-05"], RUN["AD-55"], RUN["M3"]) == ([63, 64, 65], [58, 59, 60], [62], [61]), RUN
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 65; it is rewritten after this run's records commit.
assert H["head"] == CODE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {SHEET_COMMIT: ["docs/AMC-AUTO-DEV-LEDGER.md"], MODULE: ["app/commercial.py", "app/commercial_models.py", "app/database.py", "app/main.py", "docs/IMPLEMENTATION_STATUS.md",
                                                                             "docs/PR9-TRACEABILITY.md", "migrations/apply.py", "migrations/commercial/001_sow.sql", "migrations/commercial_contract.py",
                                                                             "migrations/registry-runtime.lock.json", "tests/test_commercial.py"],
                 CODE: ["tests/test_body_identifier_inventory.py", "tests/test_commercial.py"]})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
assert (words(N["run"]), words(values[3]), words(N["this_review"])) == ("sáu mươi sáu", "mười hai", "tám"), (words(N["run"]), words(values[3]), words(N["this_review"]))
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"lần chạy đầu trên cây `{MODULE}` đỏ {RED['failed']} phép thử ({RED['passed']} đạt, {RED['skipped']} bỏ qua): bảng kiểm kê mã định danh trong thân yêu cầu chưa có route lập SOW, ghim ở `{CODE}`; "
           f"hai tệp `tests/test_commercial.py` và `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['passed']} đạt ({d(LAB['seconds'])} s); "
           f"cùng phép thử audit với ghi audit tắt trong bộ nhớ: {M['mutation']['failed']} lỗi, {M['mutation']['skipped']} bỏ qua (phép thử phát hiện sự kiện bị thiếu)")
T, TN = F["floor_then"], F["floor_now"]
ITEMS_TXT = "; ".join(f"{code}: {count} dòng" for code, count in F["items"].items())
W0, W1, W2 = N["widths"]

# --- the eighth eight-run review: archive part A ---------------------------------------------------------------------------------------------
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {N['this_review']}) · viết lúc {AT} ngày {DAY['day']} ở đầu lượt {N['run']} · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    "",
    f"Phạm vi: tám lượt định kỳ có tiến triển, từ lượt {N['first_run']} (mở lúc {N['open58_vi']}) đến lượt {N['prev']} (mở lúc {N['first_vi']}); hạng mục của tám dòng: {ITEMS_TXT} (dòng `M3` là lượt chốt milestone). "
    f"Số lấy bằng script từ bảng lượt của phần A, từ Git (từ `{F['base']}` đến commit ghi sổ của lượt {N['prev']}: {F['commits_since']} commit, trong đó {F['commit_kinds']['product code']} commit chạm mã sản phẩm) và từ tệp của sổ tại các commit ghi sổ: "
    f"`$W/tmp/r66_review_facts.py` và `$W/tmp/r66_review_facts2.py`, kết quả ở `$W/evidence/AD-07/review8-8-facts.json` và `review8-8-facts2.json`. "
    f"Chiến lược đã ghi ở lần rà 32 lần thứ hai (đầu lượt {N['prev']}), không lặp lại. Sổ của lượt này do một tác tử chỉ đọc đọc trọn; phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt trước và đọc lại từng dòng mình sửa.",
    "",
    f"1. **Giá trị đã tạo.** (a) M3 chốt ở mức L3 trong lab (lượt {RUN['M3'][0]}), báo cáo tám câu. (b) Bộ PostgreSQL đầy đủ chạy lại trên cây sau M3 và AD-55 đóng ở mức L3 trong lab (lượt {RUN['AD-55'][0]}). "
    f"(c) Module hỗ trợ sự cố (SAA-09) đi tới tín hiệu nghiệm thu trong sandbox rồi đóng ở mức L3 trong lab (lượt {RUN['AD-06'][0]}, {RUN['AD-06'][1]} và {RUN['AD-06'][2]}: dữ liệu và API; giao diện với hành trình Chromium; phép thử audit). "
    f"(d) Bộ mặc định từ {T['collected']} phép thử thu thập ({T['passed']} đạt, {T['skipped']} bỏ qua) lên {TN['collected']} ({TN['passed']} đạt, {TN['skipped']} bỏ qua) tại sàn của lượt {N['prev']}.",
    "",
    f"2. **Thời gian.** Tám lượt giữ khóa {F['minutes_total']} phút ({d1(F['hours'])} giờ): trung bình {F['minutes_mean']} phút, dài nhất {F['minutes_longest']}, ngắn nhất {F['minutes_shortest']}; "
    f"{F['over_20']} lượt trên {C['minutes'][0]} phút, {F['over_30']} lượt trên {C['minutes'][1]} phút, {F['over_60']} lượt quá {C['minutes'][2]} phút. "
    f"Tám lượt trước đó dùng {d1(F2['review7_minutes'])} phút (ghi ở review lần thứ {N['review_no']}), ít hơn: cửa sổ này có {F['commit_kinds']['product code']} commit chạm mã sản phẩm của hai module mới và một lượt chốt milestone. Cả tám lượt không gọi mô hình.",
    "",
    f"3. **Vấn đề lặp lại.** (a) Lỗi chỉ hiện trên PostgreSQL lab, không thấy trên SQLite: lượt {RUN['AD-06'][1]} (phép thử cổng khởi động gọi `begin()` trên kết nối đã tự mở giao dịch); lượt này (thao tác ký của khách giữ khóa dòng với `SELECT … FOR UPDATE`, mà PostgreSQL đòi dòng đó qua chính sách UPDATE chỉ dành cho nhân viên: {FIRST['failed']} phép thử đỏ trên lab, xanh trên SQLite). "
    f"(b) `auto_lab.py migrate` dừng ở bước phát hành lại registry (cũng gặp ở lượt {RUN['AD-06'][0]}; {len(FAILED_MIG)} lần ở lượt này): nguyên nhân là thứ tự, bước đó soát theo fingerprint runtime đã ghi trong tệp khóa và các lần thử đều chạy trước khi ghi fingerprint (lượt này: thử từ {MIGF['migrate_from']} đến {MIGF['migrate_to']}, ghi lúc {FP_AT}); chạy lại sau khi ghi thì đạt. Quy tắc «ghi fingerprint trước khi migrate» đã có trong ghi chú của phiên làm việc mà lượt này không làm theo. "
    f"(c) Khâu chốt vẫn tốn nhiều lần chạy thử: {F2['dry_logs_total']} tệp log có chữ «dry» trong tên trong tám lượt, nhiều nhất {max(DRY_LOGS)} ở một lượt; mỗi lượt vẫn sinh script riêng ({F2['new_tool_scripts_total']} tệp `rNN_*.py` mới, trong đó {F2['probe_or_debug_total']} tệp thăm dò, đột biến hoặc gỡ lỗi). "
    f"(d) Phép thử mới cần vài lần chạy vì kỳ vọng của người viết sai, không phải vì mã sai (lượt này: ba lần trên SQLite). (e) Lượt này bỏ quên một cổng kiểm kê đã có trong ghi chú: route mới có mã định danh trong thân phải ghim vào bảng kiểm kê; bộ mặc định đỏ một phép thử ở tệp lượt đó không chạm, ghim rồi chạy lại đạt.",
    "",
    f"4. **Quá phức tạp.** Ghi chép: sổ từ {F2['ledger_chars_then']} xuống {F2['ledger_chars_now']} ký tự nhờ hai phiếu (AD-05, AD-06) chuyển sang lưu trữ phần E; lưu trữ từ {F2['archive_chars_then']} lên {F2['archive_chars_now']} ký tự. "
    f"Thước đã hứa ở review lần thứ {N['review_no']} giữ được: năm trường dài ({C['long_fields'][0]}, {C['long_fields'][1]}, {C['long_fields'][2]}, {C['long_fields'][3]}, {C['long_fields'][4]}) của phiếu đang mở tăng nhiều nhất {max(GROWTH)} ký tự trong một lượt ({len(GROWTH)} lượt có số đo), không lượt nào quá {C['limit']} ký tự. Mỗi lượt mô tả việc đã làm đúng một lần ở bảng lượt.",
    "",
    f"5. **Đào sâu một trường hợp.** Không. AD-05 chấm dứt trong hai lượt sau review như đã quyết (lượt {RUN['AD-05'][1]} và {RUN['AD-05'][2]}), M3 chốt ở lượt kế; AD-06 dùng ba lượt như đã định (mở, giao diện, đóng). Lượt này là lượt đầu tiên của AD-07.",
    "",
    "6. **Chức năng quan trọng đang bị bỏ.** Như các lần trước: vòng khách duyệt hoặc từ chối bản bàn giao (AD-42); khối truy nguồn và trạng thái run sau khi chia sẻ (AD-39); nghiên cứu nhu cầu người dùng (AD-20, chờ đề xuất G-8); "
    "hai module còn lại của giai đoạn (AD-08, AD-09); năng lực AI chờ XD-02 (container mô hình không chạy, không lượt gọi nào). Hai lỗi thật đang mở: AD-53 (cần Linux) và AD-44 (ba phép thử của bản lịch sử).",
    "",
    f"7. **Test chỉ chứng minh fixture.** Phép thử mới của hai module đều là phép thử âm ở API kèm SQL thô trên PostgreSQL, có đối chứng dương; hai phép thử audit đỏ khi tắt ghi audit trong bộ nhớ (lượt {N['prev']} và lượt này). "
    "Đường dương cho người dùng chỉ được cho thấy bởi một hành trình Chromium với tài khoản tổng hợp (module hỗ trợ); module thương mại chưa có giao diện. Chưa phép thử nào cho thấy người dùng thật dùng được; mọi mức bằng chứng tối đa là L3 trong lab.",
    "",
    f"8. **Đơn giản hóa.** (a) Giữ: mô tả một lần mỗi lượt; phiếu chỉ nhận một câu ngắn mỗi trường. (b) Mỗi module còn lại của giai đoạn {C['stage']} làm trong ba lượt: mở với phiếu, dữ liệu và API; giao diện với hành trình; rà sáu tiêu chí rồi đóng. "
    "(c) Với module có thao tác ghi của phía khách: viết route cùng chính sách dòng và chạy nhánh PostgreSQL lab ngay sau lần xanh đầu tiên trên SQLite. (d) Route mới có mã định danh trong thân được ghim vào bảng kiểm kê ngay trong commit mở module, rồi chạy riêng phép thử kiểm kê. "
    "(e) Ghi fingerprint runtime trước khi chạy `auto_lab.py migrate` của lab.",
    "",
    f"9. **Chuyển trọng tâm.** Không đổi: đang ở giữa giai đoạn bốn module trong sandbox (AD-07 đang làm; AD-08, AD-09 kế), sau đó AD-56. Năng lực AI vẫn chờ XD-02; nếu quyết định đó được duyệt và container mô hình chạy lại được thì năng lực AI chiếm lại trọng tâm, như lần rà 32 lần thứ hai đã ghi.",
    "",
    f"10. **Đổi cách làm từ lượt {N['next_run']}.** (1) Thứ tự như mục 8. (2) Lượt {N['next_run']} làm giao diện của module thương mại (trang SOW cho nhân viên và cho người liên hệ của khách, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím), lấy trang hỗ trợ sự cố làm mẫu; lượt kế nữa rà sáu tiêu chí rồi đóng. "
    f"(3) Bộ đếm «từ review 8» đặt lại bằng review này; lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}. (4) Lượt này có ba commit trước khi ghi sổ: phiếu (`{SHEET_COMMIT}`), mã (`{MODULE}`), ghim và phép quét (`{CODE}`).",
]
assert len(REVIEW) == 23 and REVIEW[1::2] == [""] * 11 and [int(line.split(".")[0]) for line in REVIEW[4::2]] == list(range(1, 11)), [line[:12] for line in REVIEW]
c.review(REVIEW)
c.decision(f"| {DAY['day']} | Trong sandbox của AGY-03 (AD-07) một bản phạm vi công việc có các bản đánh số; chỉ người liên hệ của khách ký, bằng số bản và digest SHA-256 của bản đó; chỉ bản hiện tại ký được; hiệu lực tính lúc đọc | "
           "Tín hiệu nghiệm thu «Thay đổi giá hoặc phạm vi SOW. Yêu cầu signoff đúng revision» được chính sách dòng của bảng chữ ký tự kiểm trên PostgreSQL (khách của đúng tenant, đúng khách, đúng số bản hiện tại, đúng digest); không lưu trạng thái hiệu lực nên không có trạng thái để sai lệch | "
           "Cho nhân viên admin hoặc chủ tenant ký thay khách (mờ ranh giới hai phía ký); lưu một cột «có hiệu lực» phải sửa mỗi lần đổi bản | "
           "Đọc nhầm thành chữ ký có giá trị pháp lý; một bản một người ký; chủ dự án chưa quyết ai có thẩm quyền ký phía agency | Vòng tự động (quyết định kỹ thuật trong sandbox; chủ dự án có thể mở lại) |")
c.decision(f"| {DAY['day']} | Thao tác ký của khách không giữ khóa dòng SOW; chỉ thao tác đổi giá hoặc phạm vi của nhân viên giữ khóa | Trên PostgreSQL `SELECT … FOR UPDATE` chỉ khóa được dòng đã qua chính sách UPDATE, mà chính sách đó chỉ cho nhân viên; phép ký chỉ thêm một bản ghi và hiệu lực tính lúc đọc nên một phép ký trễ vẫn đọc là «đã bị thay» | "
           "Mở chính sách UPDATE cho người liên hệ của khách chỉ để khóa dòng (rộng quyền hơn mức cần) | Hai người ký cùng một bản cùng lúc: ràng buộc duy nhất giữ một bản ghi, người sau nhận 409 | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.decision(f"| {DAY['day']} | Giá của một bản SOW lưu bằng số nguyên đơn vị nhỏ nhất của tiền tệ; API nhận số thập phân có tối đa hai chữ số thập phân | Không có số thực trong digest hay trong so sánh; SQLite của bộ mặc định không lưu kiểu thập phân chính xác | Cột Numeric (SQLite trả về số thực kèm cảnh báo) | "
           "Tiền tệ không có đơn vị nhỏ nhất vẫn nhân 100; chưa có thuế | Vòng tự động (chủ dự án quyết thuế và tiền tệ) |")
c.decision(f"| {DAY['day']} | Từ review 8 lần thứ {N['this_review']}: mỗi module còn lại của giai đoạn {C['stage']} (AD-07 đến AD-09) làm trong ba lượt (mở với phiếu, dữ liệu và API; giao diện với hành trình; rà sáu tiêu chí rồi đóng); route mới có mã định danh trong thân ghim vào bảng kiểm kê ngay trong commit mở module; ghi fingerprint runtime trước khi chạy `auto_lab.py migrate` | "
           f"Tám lượt vừa qua: {F['commits_since']} commit trong đó {F['commit_kinds']['product code']} commit chạm mã sản phẩm; lượt này mất {len(FAILED_MIG)} lần chạy migrate và một lần bộ mặc định đỏ vì bỏ quên hai quy tắc đã có trong ghi chú | Lập hạng mục riêng cho từng quy tắc quy trình (thêm ghi chép, không thêm giá trị) | "
           "Một module cần nhiều hơn ba lượt thì phần dở ghi ở trường 15 của phiếu và hạng mục giữ IN_PROGRESS | Vòng tự động (không đổi lộ trình đã duyệt) |")

# --- AD-07 stays IN_PROGRESS: section 7, the sheet, section 0 -------------------------------------------------------------------------------
item_row = c.rows[c._line("| AD-07 |")]
opened_in = re.search(r"mở ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-07`\) \| IN_PROGRESS \|$", item_row)
assert opened_in, item_row[-200:]
BRIEF_AT = c.fact(brief_at=opened_in.group(1), brief_day=opened_in.group(2))["brief_at"]
c.swap("| AD-07 |", "(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-07`) | IN_PROGRESS |",
       f"(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-07`); lượt {AT} ngày {DAY['day']}: dữ liệu và API của AGY-03 với phép thử đạt trên SQLite và PostgreSQL lab (`{MODULE}`), route lập SOW ghim vào bảng kiểm kê mã định danh (`{CODE}`); còn giao diện và phần đóng | IN_PROGRESS |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (58, 16, 38, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
c.items(len(items), DONE)
ITEMS_ROW = f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |"
assert c.rows[c._line("| Hạng mục của vòng tự động |")] == ITEMS_ROW, c.rows[c._line("| Hạng mục của vòng tự động |")]
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-07` đang làm (IN_PROGRESS) từ lượt {BRIEF_AT} ngày {DAY['day']} (phiếu ở mục 8, lập trước khi viết mã): sau lượt {AT} đã có dữ liệu và API của AGY-03 (SOW có các bản đánh số, ký đúng bản hiện tại) với phép thử đạt trên SQLite và PostgreSQL lab; còn giao diện và phần đóng ở lượt sau. "
          f"Review 8 lần thứ {N['this_review']} viết ở đầu lượt này (lưu trữ phần A). Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.swap("| Việc kế |", f"`AD-07` (AGY-03 Commercial, sandbox; mở ở lượt {N['run']} sau review 8 lần thứ {N['this_review']}, lập phiếu trước khi làm),",
       f"`AD-07` (AGY-03 Commercial, sandbox; mở ở lượt {N['run']} sau review 8 lần thứ {N['this_review']}, lập phiếu trước khi làm; sau lượt {AT} đã có dữ liệu, API và phép thử: còn giao diện với hành trình duyệt, rồi rà sáu tiêu chí và đóng hạng mục, xem trường 15 của phiếu),")
OLD_MODELS = re.search(r"\(mẫu: `\$W/tmp/r64\.py.*?lần rà 32\)", c.rows[c._line("| Việc kế |")]).group(0)
assert OLD_MODELS.count("`$W/tmp/r63.py` và `$W/tmp/r63_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r58.py` cho lượt review 8,") == 1, OLD_MODELS
NEW_MODELS = OLD_MODELS.replace("`$W/tmp/r63.py` và `$W/tmp/r63_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r58.py` cho lượt review 8,",
                                f"`$W/tmp/r{N['run']}.py` và `$W/tmp/r{N['run']}_brief.py` cho lượt mở một module mới có mã, `$W/tmp/r{N['run']}.py` cho lượt review 8,")
c.fact(tool_runs=sorted({int(x) for x in re.findall(r"/r(\d\d)", NEW_MODELS)}))
c.swap("| Việc kế |", OLD_MODELS, NEW_MODELS)
c.swap("| Việc kế |", f"Review quản trị lần thứ {N['this_review']} mở ở lượt {N['run']}, lần rà 32 kế tiếp ở đầu lượt {N['next_r32']}.",
       f"Review quản trị lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}, lần rà 32 kế tiếp ở đầu lượt {N['next_r32']}.")
c.pipe("| Việc kế |", f"AD-07 đã có dữ liệu và API của AGY-03 ở lượt {AT} ngày {DAY['day']} (`{MODULE}`, `{CODE}`); review 8 lần thứ {N['this_review']} ở đầu lượt này.")
c.swap("| Milestone |", f"Review quản trị sau tám lượt có tiến triển: lần thứ {N['review_no']} viết ở lượt 23:07 ngày 12/12/2026, lần thứ 6 ở lượt 19:40 (lưu trữ phần A).",
       f"Review quản trị sau tám lượt có tiến triển: lần thứ {N['this_review']} viết ở lượt {AT} ngày {DAY['day']}, lần thứ {N['review_no']} ở lượt 23:07 ngày 12/12/2026 (lưu trữ phần A).")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {started} đến {AT}: `AD-07` (IN_PROGRESS), không gọi mô hình. Review 8 lần thứ {N['this_review']} ở đầu lượt (mười câu ở lưu trữ phần A; cách làm mới cho ba module còn lại), "
          f"rồi mở AD-07 bằng phiếu {C['fields']} trường (`{SHEET_COMMIT}`) trước khi viết mã; thêm module thương mại AGY-03 trong sandbox (`{MODULE}`): {C['tables']} bảng có {C['policies']} chính sách dòng trong một dòng migration riêng, {C['operations']} thao tác API, "
          f"một sự kiện audit cho mỗi thao tác ghi của nhân viên, cổng khởi động, phép thử. Bộ mặc định lần đầu trên cây `{MODULE}` đỏ một phép thử: bảng kiểm kê mã định danh trong thân yêu cầu chưa có route lập SOW; ghim route và thêm phép quét hai chiều (`{CODE}`), chạy lại đạt. "
          f"Công cụ migrate của lab đạt sau khi fingerprint runtime được ghi. {RESULTS} |")
lich = c.rows[c._line("| Lịch |")]
r32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\)", lich)
assert r32 and "review 8 gần nhất ở đầu lượt 23:07 ngày 12/12/2026 (lần thứ 7), lần thứ 8 mở ở lượt 66" in lich, lich[-260:]
c.fact(r32_at=r32.group(1), r32_day=r32.group(2))
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; review 8 gần nhất ở đầu lượt {AT} ngày {DAY['day']} (lần thứ {N['this_review']}), lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}; "
          f"lần rà 32 gần nhất ở đầu lượt {r32.group(1)} ngày {r32.group(2)} (lần thứ hai), lần kế ở đầu lượt {N['next_r32']} |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], 0, values[5] + 1, f"Sau review quản trị lần thứ {N['this_review']}; review gần nhất ở đầu lượt {AT} ngày {DAY['day']}")
KEEP = "Lý do ghi ở trường 11 của phiếu AD-06, nay ở lưu trữ phần E."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1 and span.count(KEEP) == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (thêm {N['added_collected']} phép thử thu thập: {C['api_tests']} hàm phép thử của AD-07 dùng fixture có hai nhánh cơ sở dữ liệu, {C['tests'] - C['api_tests']} hàm không dùng fixture, trong đó một hàm chỉ chạy trên PostgreSQL lab; "
       f"ở bộ mặc định {N['added_passed']} biến thể đạt và {N['added_skipped']} bị bỏ qua; "
       f"tệp `tests/browser_support_desk.py` không thuộc bộ mặc định, chạy riêng bằng tên; có đổi tệp dưới `app/` và `migrations/`, fingerprint mới đã ghi): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là nhánh PostgreSQL lab của phép thử AD-07, chạy riêng trên lab (dòng «Bộ đầy đủ có PostgreSQL»). "
       f"Lần chạy đầu trên cây `{MODULE}` đỏ {RED['failed']} phép thử ở `tests/test_body_identifier_inventory.py` (route lập SOW chưa ghim vào bảng kiểm kê), sửa ở `{CODE}` rồi chạy lại. Lý do ghi ở trường 11 của phiếu AD-07.")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Sau thay đổi của lượt {AT} (AD-07: có đổi tệp dưới `app/` và `migrations/`, thêm dòng migration của module thương mại) bộ này vẫn chưa chạy lại, chạy lại khi kết thúc giai đoạn bốn module; nhánh PostgreSQL lab của hai tệp `tests/test_commercial.py` và `tests/test_support_desk.py` chạy lại trên cây `{CODE}`: {LAB['passed']} đạt ({d(LAB['seconds'])} s)")
c.replace("| Fingerprint runtime |",
          f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP['fp_short']}` ghi ở lượt {FP_AT} ngày {DAY['day']} sau khi thêm module thương mại của AGY-03 (`app/commercial.py`, `app/commercial_models.py`, `app/database.py`, `app/main.py`, `migrations/apply.py`, `migrations/commercial/`, `migrations/commercial_contract.py`), "
          f"{FP['fingerprints']} fingerprint trong tệp khóa; phép thử và tài liệu của lượt không đổi fingerprint. Công cụ `auto_lab.py migrate` của lab chỉ phát hành được registry sau khi fingerprint của cây đã ghi: các lần thử trước lúc ghi đều dừng ở bước đó |")
c.replace("| Lab |",
          f"| Lab | Đo ở lượt {AT} ngày {DAY['day']}: `amc-auto-pg` đang chạy trên loopback (lược đồ {C['schema']}; dòng migration của support desk ở mức {LF['support_versions'][0]} và của thương mại ở mức {LF['commercial_versions'][0]}), `amc-auto-model` không chạy, chỉ dựng lại bằng `model-up` khi phiếu ở mục 8 cho phép gọi mô hình. "
          f"`auto_lab.py migrate` đạt sau khi fingerprint runtime được ghi; {len(FAILED_MIG)} lần thử trước lúc ghi dừng ở bước phát hành lại registry (`$W/logs/{PREFIX}-lab-migrate-1.log` đến `-4.log`), lần sau lúc ghi đạt (`$W/logs/{PREFIX}-lab-migrate-5.log`). Nếu máy khởi động lại thì đầu lượt phải `up` rồi `migrate`, sau khi kiểm và ghi fingerprint của cây |")
CP = "**Checkpoint cho lượt kế (ghi lúc"
trust_text(c.rows[c._line(CP)])
REST_START = "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`"
rest = c.rows[c._line(CP)]
assert rest.count(REST_START) == 1
REST = rest[rest.index(REST_START):]
assert REST.endswith("không tự tạo lịch mới."), REST[-60:]
OLD_LAB_REST = "(lược đồ 27 cộng dòng migration của support desk ở mức 1)"
assert REST.count(OLD_LAB_REST) == 1
REST = REST.replace(OLD_LAB_REST, f"(lược đồ {C['schema']} cộng dòng migration của support desk ở mức {LF['support_versions'][0]} và của thương mại ở mức {LF['commercial_versions'][0]}; ghi fingerprint runtime của cây trước khi chạy `migrate`, nếu không bước phát hành lại registry dừng)")
c.replace(CP,
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: lượt {N['next_run']} lấy khóa với mã `AD-07` (AGY-03 Commercial trong sandbox; lượt này không mở đầu bằng review, lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}): "
          f"làm giao diện của module thương mại; phiếu đã có ở mục 8, ghi tiến độ vào trường 10 và trường 15. "
          f"Bắt đầu bằng: `app/commercial.py` ({C['operations']} thao tác API) và `migrations/commercial/001_sow.sql` (mã của module), trang hỗ trợ sự cố trong `app/static` (mẫu một trang của giai đoạn này cho nhân viên và cho người liên hệ của khách), `$W/tmp/r{N['prev'] - 1}.py` (lượt giao diện và hành trình), `$W/tmp/r{N['run']}.py` (lượt này: review 8 cùng lúc mở một module). "
          f"Giao diện: trang SOW cho nhân viên (lập, đổi giá hoặc phạm vi, đọc các bản và chữ ký) và cho người liên hệ của khách (đọc bản hiện tại, ký bằng số bản và digest của bản đó), đạt ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím; hành trình Chromium theo mẫu `tests/browser_support_desk.py`. "
          f"Rồi rà sáu tiêu chí của giai đoạn ở mục 9, cập nhật hai tài liệu của module và đóng hạng mục ở mức L3 trong lab (phiếu chuyển sang lưu trữ phần E kèm «Kết quả» và «Thách thức dành cho người phản biện»). "
          f"Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS}; {REST}")

# --- the sheet: one sentence to each of the five long fields ---------------------------------------------------------------------------------
FIELDS = ["6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"]
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
assert len(before) == 5 and max(before.values()) <= C["limit"], before
for k in range(h, e):
    trust_text(c.rows[k])
c.brief(BRIEF, "6. Scope", f"Thêm ở lượt {AT}: phép quét dòng 3 của trường `client_id` ở route lập SOW (route ghim vào bảng kiểm kê mã định danh trong thân yêu cầu), `{CODE}`.")
c.brief(BRIEF, "10. Acceptance criteria", f"Tiến độ lượt {AT}: chuỗi nghiệm thu và phép thử âm đạt trên SQLite và PostgreSQL lab; mỗi thao tác ghi của nhân viên có một sự kiện audit (phép thử đỏ khi tắt ghi audit trong bộ nhớ); cổng khởi động đạt trên PostgreSQL lab; ruff đạt; bộ mặc định trên sàn mới ({N['collected']} thu thập, {N['passed']} đạt); fingerprint `{FP['fp_short']}` ghi. Chưa làm: giao diện với hành trình duyệt, tài liệu ghi mức L, phần đóng.")
c.brief(BRIEF, "11. Test requirements", f"Tiến độ lượt {AT}: `{C['tests']}` hàm phép thử ({C['api_tests']} dùng fixture `api`), nhánh PostgreSQL lab của tệp này cùng tệp của module hỗ trợ: {LAB['passed']} đạt ({d(LAB['seconds'])} s). Lần chạy đầu của bộ mặc định trên cây `{MODULE}` đỏ {RED['failed']} phép thử ở tệp khác: bảng kiểm kê mã định danh yêu cầu ghim route mới; ghim rồi chạy lại, đạt.")
c.brief(BRIEF, "14. Required evidence", f"Thêm ở lượt {AT}: `review8-8-facts.json`, `review8-8-facts2.json`, `lab-facts.json`, `closing-facts-{N['run']}.json`, `summary-lines-{N['run']}.txt`, công cụ của lượt trong danh sách hash; `$W/logs/{PREFIX}-*`.")
c.brief(BRIEF, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: lượt {N['next_run']} làm giao diện (trang SOW cho nhân viên và cho người liên hệ của khách, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím; mẫu trang hỗ trợ sự cố), cập nhật hai tài liệu của module; lượt kế nữa rà sáu tiêu chí rồi đóng. Lab đã cài dòng migration này (mức {LF['commercial_versions'][0]}).")
after = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
GROWN = c.fact(grown={field: after[field] - before[field] for field in FIELDS}, lengths=list(after.values()))["grown"]
assert len(GROWN) == 5 and max(after.values()) <= C["limit"], (GROWN, after)

# --- section 11 and 12 -------------------------------------------------------------------------------------------------------------------------
risk_anchor = "| SAA-09 ở sandbox (AD-06):"
risk_last = c.rows[c._line(risk_anchor)]
assert c.rows[c._line(risk_anchor) + 1] == "" and risk_last.endswith("| Mở từ lượt 02:47 ngày 13/12/2026 |"), risk_last[-60:]
RISKS = [
    f"| `auto_lab.py migrate` của lab chỉ phát hành được registry khi fingerprint của cây đã ghi vào `migrations/registry-runtime.lock.json`; làm ngược thứ tự thì lệnh dừng ở bước cuối dù dòng migration đã cài (`{PUBLISH_ERROR}`) | Lượt mất thời gian thử lại; sổ có thể ghi nhầm «lab lỗi» trong khi nguyên nhân là thứ tự | Vòng tự động: sau khi đổi `app/` hay `migrations/` thì `auto_runtime_lock.py check` rồi `append --reason` trước, `migrate` sau | Đã gặp ở lượt {RUN['AD-06'][0]} và lượt {N['run']} ({len(FAILED_MIG)} lần thử trước lúc ghi, lần sau lúc ghi đạt); rõ nguyên nhân ở lượt {N['run']} |",
    f"| AGY-03 ở sandbox (AD-07, lượt {AT}): chữ ký là một bản ghi trong sandbox (người liên hệ của khách nêu số bản và digest), không phải chữ ký có giá trị pháp lý; một bản chỉ một người ký; chưa có thuế; tiền tệ nào cũng nhân 100; chưa có giao diện nên chưa rà và chưa đóng | Khách hoặc nhân viên đọc bản ghi chữ ký của sandbox thành cam kết có hiệu lực | Vòng tự động; chủ dự án quyết ai có thẩm quyền ký phía agency, một SOW cần những trường nào, thuế và tiền tệ | Mở từ lượt {BRIEF_AT} ngày {DAY['day']} |",
]
c.fact(hundred=[100], status=[409], digest_bits=[256], review_files=["review8-8-facts.json", "review8-8-facts2.json"])
c.after(risk_anchor, RISKS)
c.swap("| Kiểm thử |", f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05 và AD-06, nay ở lưu trữ phần E).",
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06 và AD-07; hai phiếu đầu nay ở lưu trữ phần E).")
c.swap("| Giai đoạn |", "hiện tại ba module còn lại trong sandbox (AD-07 đến AD-09);",
       f"AD-07 mở ở lượt {BRIEF_AT} ngày {DAY['day']} và đã có dữ liệu, API với phép thử (còn giao diện và phần đóng); hiện tại ba module còn lại trong sandbox (AD-07 đến AD-09);")
c.swap("| Kế tiếp |", f"lần thứ {N['this_review']} mở ở lượt {N['run']}.",
       f"lần thứ {N['this_review']} viết ở đầu lượt {N['run']} ({AT} ngày {DAY['day']}): sổ ngắn từ {F2['ledger_chars_then']} xuống {F2['ledger_chars_now']} ký tự nhờ hai phiếu chuyển sang lưu trữ; thước {C['limit']} ký tự một lượt cho năm trường dài của phiếu giữ được (lớn nhất {max(GROWTH)}); cách làm mới cho ba module còn lại: mỗi module trong ba lượt; lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}.")
c.tail("| Kế tiếp |", "và đóng AD-06 ở mức L3 trong lab",
       f"và đóng AD-06 ở mức L3 trong lab; Lượt {N['run']} ({AT}): review 8 lần thứ {N['this_review']}, mở AD-07 bằng phiếu (`{SHEET_COMMIT}`), dữ liệu và API của AGY-03 với phép thử đạt trên SQLite và PostgreSQL lab (`{MODULE}`), ghim route vào bảng kiểm kê (`{CODE}`)")

# --- the archive: the journal row, one measurement row; three lessons ------------------------------------------------------------------------
c.journal(f"| 2026-12-13, {started} đến {AT} | AD-07 | Review 8 lần thứ {N['this_review']} ở đầu lượt: tám lượt {N['first_run']} đến {N['prev']} giữ khóa {F['minutes_total']} phút, {F['commits_since']} commit trong đó {F['commit_kinds']['product code']} commit chạm mã sản phẩm; "
          f"nhận xét chính: lỗi chỉ hiện trên PostgreSQL lab, công cụ migrate của lab chạy trước khi ghi fingerprint nên dừng ở bước registry, mỗi lượt vẫn sinh script riêng; mười câu ở phần A; cách làm mới từ lượt {N['next_run']}: mỗi module còn lại của giai đoạn trong ba lượt. "
          f"Mở `AD-07` bằng phiếu {C['fields']} trường ở mục 8, commit trước khi viết mã (`{SHEET_COMMIT}`). Thêm module thương mại AGY-03 trong sandbox (`{MODULE}`): một dòng migration riêng với {C['tables']} bảng và {C['policies']} chính sách dòng, hai bảng lịch sử chỉ nhận thêm; "
          f"{C['operations']} thao tác API (lập SOW kèm bản đầu, đọc danh sách, đọc một SOW, đổi giá hoặc phạm vi thành bản mới, ký bằng số bản và digest); chỉ người liên hệ của khách ký được, chỉ ký được bản hiện tại, hiệu lực tính lúc đọc; {C['events']} sự kiện audit (lập, đổi) cho thao tác của nhân viên, không có cho thao tác ký; cổng khởi động; "
          f"phép thử: chuỗi nghiệm thu, cô lập tenant và khách ở API và ở SQL thô, audit, cổng khởi động. {FIRST['failed']} phép thử đỏ ở lần chạy đầu trên lab vì thao tác ký giữ khóa dòng (`SELECT … FOR UPDATE` đòi qua chính sách UPDATE chỉ dành cho nhân viên): bỏ khóa ở thao tác ký, sau đó đạt. "
          f"Tắt ghi audit trong bộ nhớ (không đổi tệp trên đĩa; cây `{M['mutation']['tree']}` với {M['mutation']['uncommitted']} tệp chưa commit): phép thử audit đỏ ở phép so đầu tiên (danh sách rỗng nơi phải có sự kiện), {M['mutation']['failed']} biến thể lỗi và {M['mutation']['skipped']} bỏ qua. "
          f"Bộ mặc định lần đầu trên cây `{MODULE}` đỏ {RED['failed']} phép thử ở `tests/test_body_identifier_inventory.py`: bảng kiểm kê mã định danh trong thân yêu cầu chưa có route lập SOW; ghim route và thêm phép quét hai chiều có đối chứng dương (`{CODE}`), chạy lại đạt. "
          f"Công cụ migrate của lab: {len(FAILED_MIG)} lần thử trước lúc ghi fingerprint dừng ở bước phát hành lại registry, lần sau lúc ghi đạt. Fingerprint `{FP['fp_short']}` ghi sau khi thêm module. Không chạy trong lượt này: hành trình Chromium (chưa có giao diện), bộ PostgreSQL đầy đủ. "
          f"| `{SHEET_COMMIT}` (phiếu), `{MODULE}` (mã, phép thử, tài liệu của module), `{CODE}` (ghim và phép quét); phần ghi sổ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: giao diện của module thương mại với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. Lần chạy đầu trên cây `{MODULE}`: {RED['passed']} đạt, {RED['skipped']} bỏ qua, {RED['failed']} lỗi ({d(RED['seconds'])} s; `tests/test_body_identifier_inventory.py`: route mới chưa ghim). "
          f"`tests/test_commercial.py` và `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['passed']} đạt ({d(LAB['seconds'])} s). Cùng phép thử audit với `app.commercial.audit` tắt trong bộ nhớ: {M['mutation']['failed']} lỗi, {M['mutation']['skipped']} bỏ qua. Ruff trên bốn thư mục đạt. "
          f"Fingerprint runtime `{FP['fp_short']}` ghi ở lượt {FP_AT}, {FP['fingerprints']} fingerprint |")
c.lesson(f"Trên PostgreSQL `SELECT … FOR UPDATE` chỉ khóa được dòng đã qua chính sách UPDATE. Một thao tác ghi của phía khách (chính sách chỉ cho INSERT) không được giữ khóa dòng cha: xanh trên SQLite, đỏ trên lab (lượt {N['run']}: {FIRST['failed']} phép thử). Khóa ở nơi nhân viên ghi, hoặc không khóa khi phép ghi chỉ thêm một dòng và luật được kiểm bằng chính sách và ràng buộc duy nhất.")
c.lesson(f"Thứ tự sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`, rồi `append --reason`, rồi mới `auto_lab.py migrate` của lab; bước phát hành lại registry soát theo fingerprint đã ghi. Lượt {N['run']} làm ngược nên lệnh dừng {len(FAILED_MIG)} lần, dù dòng migration đã cài và quy tắc này đã có trong ghi chú của phiên làm việc.")
c.lesson(f"Route mới có trường mã định danh trong thân thì ghim vào bảng kiểm kê (`tests/test_body_identifier_inventory.py`) ngay trong commit mở module và chạy riêng phép thử kiểm kê (vài giây). Lượt {N['run']} quên nên bộ mặc định đỏ một phép thử ở tệp lượt đó không chạm, phải commit thêm và chạy lại cả bộ.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh), "a dict repr leaked into a new line"
# The library does not count the cells of a decision, risk or measurement row: a "|" typed inside a cell would break the table.
for line in fresh:
    if line.startswith(f"| {DAY['day']} | "):
        assert line.count(" | ") == 5, ("a decision row must have six cells", line[:90])
    if line.startswith("| Bộ mặc định, cây "):
        assert line.count(" | ") == 1, ("a measurement row must have two cells", line[:90])
    if line.startswith(f"| 2026-12-13, {started} đến "):
        assert line.count(" | ") == 5, ("the journal row must have six cells", line[:90])
    if line.startswith(("| `auto_lab.py migrate` của lab", f"| AGY-03 ở sandbox (AD-07,")):
        assert line.count(" | ") == risk_last.count(" | ") == 3, ("a risk row must have four cells", line[:90])
STALE = ["lần thứ 8 mở ở lượt 66", "lần thứ 7 viết ở lượt 23:07", "review 8 gần nhất ở đầu lượt 23:07", "Sáu mươi lăm lượt", "Sáu mươi lăm",
         "lần thứ 7; review gần nhất", "mẫu `$W/tmp/r58.py`; ghi gọn", "fingerprint mới nhất `99b81f5d8492`", "Đo lúc 14:05 ngày 12/12/2026"]
left = [(phrase, n + 1) for phrase in STALE for n, line in enumerate(c.rows) if phrase in line]
assert not left, left
print(json.dumps({"N": {k: N[k] for k in ("run", "prev", "next_run", "first_run", "this_review", "next_review_no", "review8_run", "collected", "passed", "skipped", "added_passed", "added_skipped", "added_collected", "opened")},
                  "review": {k: F[k] for k in ("run_rows_window", "hours", "minutes_mean", "minutes_longest", "minutes_shortest", "over_20", "over_30", "over_60", "items", "commits_since", "commit_kinds")},
                  "run_numbers": RUN, "module": C, "mutation": M, "tally": dict(tally), "counters": [values[0] + 1, values[1] + 1, values[2], values[3], 0, values[5] + 1],
                  "review_lines": len(REVIEW), "grown": GROWN, "calls": CALLS, "app": APPF["app"], "fp": FP, "started": started, "migrate": MIGF}, ensure_ascii=False, default=str))
print(c.write())
if not DRY:
    facts = {"head": H["head"], "backup": H["backup"], "at": AT, "day": DAY["day"], "read_at": NOW.strftime("%Y-%m-%d %H:%M:%S"), "run": N["run"], "default": D, "default_first": RED, "lab": LAB, "first_lab": FIRST,
             "mutation": M, "module": C, "catalog": K, "lab_facts": LF, "migrate": MIGF,
             "review": {k: F[k] for k in ("run_rows_window", "hours", "minutes_mean", "minutes_longest", "minutes_shortest", "over_20", "over_30", "over_60", "items", "commits_since", "commit_kinds", "code_commits", "first", "last", "base")},
             "review2": {k: F2[k] for k in ("records", "ledger_chars_then", "ledger_chars_now", "archive_chars_then", "archive_chars_now", "review7_minutes", "growth_over_1500", "growth_measured", "dry_logs_total", "new_tool_scripts_total", "probe_or_debug_total")},
             "run_numbers": RUN, "floor": {"then": T, "now": TN, "old": [old.group(n) for n in range(1, 9)]}, "fingerprint": FP, "tally": dict(tally), "items": {"total": len(items), "done": DONE},
             "counters": [values[0] + 1, values[1] + 1, values[2], values[3], 0, values[5] + 1], "counters_before": values, "review_lines": len(REVIEW), "sheet_growth": GROWN,
             "calls": CALLS, "app": APPF["app"], "started": started}
    (W / "evidence" / "AD-07" / f"closing-facts-{N['run']}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
