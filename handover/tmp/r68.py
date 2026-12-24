"""Run 68: AD-08 (SAA-05 Subscription & Billing in the sandbox, no payment provider) is opened with its sheet committed before
any code; the data and the API of the module exist with tests green on SQLite and on the PostgreSQL lab; the runtime fingerprint
was recorded before each lab migrate; the page, the two module documents and the closing are left to the next run. Every number
comes from the test logs, the lock logs, the lab facts, the code, the ledger row it replaces or the clock.
Usage: r68.py <repo> <W> [--dry]"""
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
PREFIX = "AD-08a"
BRIEF = "### AD-08 · SAA-05 Subscription & Billing trong sandbox"
AUDIT_TEST = "test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none"
ACCEPT_TEST = "test_a_plan_change_and_a_cancellation_reconcile_the_entitlement_before_work_is_granted"
NEGATIVE_TEST = "test_only_staff_of_this_tenant_read_change_cancel_or_grant_work"
INVENTORY_TEST = "test_every_identifier_field_of_every_mutating_route_is_on_the_pinned_list"
POLICY_ERROR = 'missing FROM-clause entry for table "old"'
c = Closing(repo, W, DRY, "r68")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))


def git(*args):
    import subprocess
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    """The last pytest summary line of one log: counts and seconds."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 68 → «sáu mươi tám»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


# --- commits: read from Git, never typed ----------------------------------------------------------------------------------------------------------
LAST = git("log", "-4", "--format=%h").split()
MODULE, SHEET_COMMIT, PREV, BEFORE = LAST
HEAD = MODULE
assert len(set(LAST)) == 4 and git("log", "-1", "--format=%s", SHEET_COMMIT).startswith("Open AD-08") and git("log", "-1", "--format=%s", PREV).startswith("Record run 67"), LAST
assert MODULE == git("log", "--format=%h", "-1", "--", "app/billing.py"), LAST
OPENED = git("log", "--format=%h", "-S", BRIEF, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
assert OPENED == SHEET_COMMIT, (OPENED, SHEET_COMMIT)
CODE = MODULE

# --- facts from logs, files and Git ----------------------------------------------------------------------------------------------------------
D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
assert D["exit"] == 0 and D["failed"] == 0 and D["xfail"] == 0, D
LAB = c.pytest_log(f"{PREFIX}-lab.log", tree=CODE)["pytest"]
assert LAB["exit"] == 0 and "failed" not in LAB["line"], LAB
c.fact(lab_seconds_text=str(LAB["seconds"]).replace(".", ","))
BROWSER = c.pytest_log(f"{PREFIX}-browser.log", tree=CODE)["pytest"]
assert BROWSER["exit"] == 0 and "failed" not in BROWSER["line"], BROWSER
c.fact(browser_seconds_text=str(BROWSER["seconds"]).replace(".", ","))
SQLITE = [log(f"{PREFIX}-sqlite-{n}.log") for n in range(1, 7)]
LAB_RUNS = [log(f"{PREFIX}-lab-{n}.log") for n in (1, 2)]
EXITS = [re.search(r"^pytest exit=(\d+)", c.log(name), re.M).group(1) for name in [f"{PREFIX}-sqlite-{n}.log" for n in range(1, 7)] + [f"{PREFIX}-lab-{n}.log" for n in (1, 2)]]
assert EXITS == ["1", "1", "1", "1", "1", "0", "1", "0"], EXITS
c.fact(exit_codes=EXITS)
A = c.fact(sqlite_runs=[{"failed": row["failed"], "passed": row["passed"], "skipped": row["skipped"]} for row in SQLITE],
           lab_runs=[{"failed": row["failed"], "passed": row["passed"]} for row in LAB_RUNS])
assert [(row["failed"], row["passed"]) for row in SQLITE] == [(2, 3), (1, 4), (1, 4), (1, 4), (1, 4), (0, 5)], SQLITE
assert [(row["failed"], row["passed"]) for row in LAB_RUNS] == [(1, 7), (0, 8)], LAB_RUNS
assert (LAB["passed"], BROWSER["passed"]) == (26, 2), (LAB, BROWSER)
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")


def mutation(name, trace, failed, variants):
    text = c.log(name)
    head = re.search(r"^tree ([0-9a-f]{7}) uncommitted=(\d+)", text, re.M)
    summary = re.search(r"^(\d+) failed, (?:(\d+) skipped, )?(\d+) warning", text, re.M)
    assert head and summary and int(summary.group(1)) == failed, text[-400:]
    assert all(f"FAILED ::test_probe[{variant}] - AssertionError" in text for variant in variants), variants
    assert c.log(trace).split("\n")[0] == "RED" and "assert [] == [(" in c.log(trace), c.log(trace)[:200]
    return {"tree": head.group(1), "uncommitted": int(head.group(2)), "failed": int(summary.group(1)), "skipped": int(summary.group(2) or 0)}


MUT = c.fact(mutation={"sqlite": mutation(f"{PREFIX}-mutation.log", f"{PREFIX}-mutation-trace.txt", 1, ["sqlite"]),
                       "lab": mutation(f"{PREFIX}-mutation-pg.log", f"{PREFIX}-mutation-trace-pg.txt", 2, ["sqlite", "postgres"])})
assert MUT["mutation"]["sqlite"]["tree"] == SHEET_COMMIT and MUT["mutation"]["lab"]["tree"] == SHEET_COMMIT, MUT
TEST = (repo / "tests" / "test_billing.py").read_text(encoding="utf-8")
APP = (repo / "app" / "billing.py").read_text(encoding="utf-8")
MODELS = (repo / "app" / "billing_models.py").read_text(encoding="utf-8")
SQL = (repo / "migrations" / "billing" / "001_subscription.sql").read_text(encoding="utf-8")
PIN = (repo / "tests" / "test_body_identifier_inventory.py").read_text(encoding="utf-8")
events = re.findall(r'audit\(db, user, "(billing\.[a-z_]+)"', APP)
tested = set(re.findall(r'"(billing\.[a-z_]+)"', TEST))
plans_sql = sorted((code, int(days), int(grants)) for code, days, grants in re.findall(r"\('([a-z-]+)', '[^']+', (\d+), (\d+)\)", SQL))
plans_code = sorted((code, int(days), int(grants)) for code, days, grants in re.findall(r'"([a-z-]+)": \("[^"]+", (\d+), (\d+)\)', MODELS))
assert plans_sql == plans_code == [("sandbox-scale", 30, 500), ("sandbox-starter", 30, 20), ("sandbox-team", 30, 100)], (plans_sql, plans_code)
C = c.fact(tests=len(re.findall(r"^def test_", TEST, re.M)), api_tests=len(re.findall(r"^def test_\w+\(api, clock", TEST, re.M)), events=len(events),
           event_names=events, operations=len(re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", APP, re.M)),
           tables=len([name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", SQL) if not name.endswith("_versions")]),
           policies=len(re.findall(r"CREATE POLICY", SQL)), triggers=len(re.findall(r"^CREATE TRIGGER", SQL, re.M)), pinned=len(re.findall(r'^    "(?:POST|PUT|PATCH) ', PIN, re.M)),
           plans=plans_code, audit_test=AUDIT_TEST, accept_test=ACCEPT_TEST, negative_test=NEGATIVE_TEST, inventory_test=INVENTORY_TEST,
           stage=3, fields=15, codes=["SAA-05", "WF-24", "L3"], limit=1500, long_fields=[6, 10, 11, 14, 15], schema=27, version=1, refused=[404, 409, 422, 42501],
           widths=[1440, 820, 390])
assert (C["tests"], C["api_tests"], C["events"], C["operations"], C["tables"], C["policies"], C["triggers"], C["pinned"]) == (5, 3, 4, 6, 4, 9, 5, 42), C
assert set(events) == tested == {"billing.subscribed", "billing.plan_changed", "billing.canceled", "billing.work_granted"}, (sorted(tested), events)
assert ACCEPT_TEST in TEST and NEGATIVE_TEST in TEST and "/billing" not in PIN and "    def test_" not in TEST
for code in C["refused"]:
    assert str(code) in APP or str(code) in TEST or str(code) in SQL, code
LF = c.fact(**json.loads((W / "evidence" / "AD-08" / "lab-facts.json").read_text(encoding="utf-8")))
assert (LF["support_versions"], LF["commercial_versions"], LF["billing_versions"]) == ([1], [1], [1]) and len(LF["policies"]) == C["policies"], LF
assert [row[0] for row in LF["tables"]] == ["billing_plans", "subscription_periods", "subscriptions", "work_grants"] and all(row[1] for row in LF["tables"]), LF
assert sorted((row[0], row[1], row[2]) for row in LF["plans"]) == C["plans"] and len(LF["triggers"]) == C["triggers"], LF
registry = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
FP = c.fact(fingerprints=len(registry), fp=list(registry)[-1], fp_short=list(registry)[-1][:12])
assert FP["fingerprints"] == 191 and FP["fp"] in c.log(f"{PREFIX}-lock-check-after-2.log"), FP
APPEND = sorted((W / "logs").glob(f"{PREFIX}-lock-append*.log"), key=lambda p: p.stat().st_mtime)
assert [p.name for p in APPEND] == [f"{PREFIX}-lock-append.log", f"{PREFIX}-lock-append-2.log"], [p.name for p in APPEND]
assert all("APPROVABLE" in c.log(f"{PREFIX}-lock-check-{n}.log") for n in (1, 2)) and all("APPROVED" in p.read_text(encoding="utf-8", errors="replace") for p in APPEND)
FP_AT = c.fact(fp_at=datetime.fromtimestamp(APPEND[-1].stat().st_mtime).strftime("%H:%M"))["fp_at"]
MIG = sorted((W / "logs").glob(f"{PREFIX}-lab-migrate-*.log"), key=lambda p: p.stat().st_mtime)
assert [p.name for p in MIG] == [f"{PREFIX}-lab-migrate-1.log", f"{PREFIX}-lab-migrate-2.log"], [p.name for p in MIG]
FAILED_MIG = [p for p in MIG if "migrate exit=1" in p.read_text(encoding="utf-8", errors="replace") and POLICY_ERROR in p.read_text(encoding="utf-8", errors="replace")]
OK_MIG = [p for p in MIG if "migrate exit=0" in p.read_text(encoding="utf-8", errors="replace")]
assert len(FAILED_MIG) == 1 and len(OK_MIG) == 1 and FAILED_MIG[0].stat().st_mtime < OK_MIG[0].stat().st_mtime, MIG
# The order the notes ask for: the fingerprint was recorded before each attempt of the lab migrate, this time.
assert APPEND[0].stat().st_mtime < FAILED_MIG[0].stat().st_mtime < APPEND[1].stat().st_mtime < OK_MIG[0].stat().st_mtime, "fingerprint before migrate"
MIGF = c.fact(migrate_failed=len(FAILED_MIG), migrate_ok=len(OK_MIG), migrate_logs=[p.name for p in MIG])
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_day=old.group(2), floor_code=old.group(3))
collected, passed, skipped = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"]
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [67, 67, 0, 12, 1, 2], values
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 8; review gần nhất ở đầu lượt 09:19 ngày 13/12/2026", review_note
c.fact(review_note=review_note)
N = c.fact(
    run=values[0] + 1, prev=values[0], next_run=values[0] + 2, review8_run=74, next_r32=97, prefix=PREFIX, code=CODE, prev_code=PREV, module=MODULE, sheet_commit=SHEET_COMMIT,
    opened=OPENED, collected=collected, passed=passed, skipped=skipped, failed=D["failed"], subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)),
    widths=[1440, 820, 390], lab_tests=LAB["passed"], lab_seconds=LAB["seconds"], browser_tests=BROWSER["passed"], browser_seconds=BROWSER["seconds"])
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2), old.group(1)) == (1115, 703, 412, 43, "5e66d86", "13/12/2026", "09:45"), N
# The module adds five test functions: three on the two-branch fixture (six variants), one pure one and one that runs on the
# PostgreSQL lab only (eight variants: four pass and four are skipped by the default suite).
assert (N["added_passed"], N["added_skipped"], N["added_collected"]) == (4, 4, 8), N
assert (N["run"], N["prev"], N["next_run"], N["review8_run"], N["next_r32"]) == (68, 67, 69, 74, 97), N
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
LOCK_DAY = re.search(r"started=(\d{4}-\d\d-\d\d)T", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
c.fact(started=started, lock_day=LOCK_DAY, time_now=AT)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 67; it is rewritten after this run's records commit.
assert H["head"] == MODULE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {SHEET_COMMIT: ["docs/AMC-AUTO-DEV-LEDGER.md"],
                 MODULE: ["app/billing.py", "app/billing_models.py", "app/database.py", "app/main.py", "migrations/apply.py", "migrations/billing/001_subscription.sql",
                          "migrations/billing_contract.py", "migrations/registry-runtime.lock.json", "tests/test_billing.py"]})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
assert (words(N["run"]), words(values[3]), words(N["added_collected"])) == ("sáu mươi tám", "mười hai", "tám"), (words(N["run"]), words(values[3]), words(N["added_collected"]))
FIXES = c.fact(code_fixes=4, test_fixes=4, sqlite_runs=len(SQLITE), lab_runs=len(LAB_RUNS))
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"ba tệp `tests/test_billing.py`, `tests/test_commercial.py` và `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['passed']} đạt ({d(LAB['seconds'])} s); "
           f"hai hành trình Chromium `tests/browser_commercial.py` và `tests/browser_support_desk.py` trên cây đã commit: {BROWSER['passed']} đạt ({d(BROWSER['seconds'])} s); "
           f"cùng phép thử audit với ghi audit tắt trong bộ nhớ: {MUT['mutation']['sqlite']['failed']} biến thể lỗi ở SQLite và {MUT['mutation']['lab']['failed']} trên lab (phép thử phát hiện sự kiện bị thiếu)")

# --- AD-08 stays IN_PROGRESS: section 7, section 0 -----------------------------------------------------------------------------------------------
item_row = c.rows[c._line("| AD-08 |")]
opened_in = re.search(r"mở ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-08`\) \| IN_PROGRESS \|$", item_row)
assert opened_in, item_row[-200:]
BRIEF_AT = c.fact(brief_at=opened_in.group(1), brief_day=opened_in.group(2))["brief_at"]
c.swap("| AD-08 |", "(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-08`) | IN_PROGRESS |",
       f"(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-08`); lượt {AT} ngày {DAY['day']}: dữ liệu và API của SAA-05 với phép thử đạt trên SQLite và PostgreSQL lab (`{MODULE}`); còn giao diện và phần đóng | IN_PROGRESS |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (58, 17, 37, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
c.items(len(items), DONE)
ITEMS_ROW = f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |"
assert c.rows[c._line("| Hạng mục của vòng tự động |")] == ITEMS_ROW, c.rows[c._line("| Hạng mục của vòng tự động |")]
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-08` đang làm (IN_PROGRESS) từ lượt {BRIEF_AT} ngày {DAY['day']} (phiếu ở mục 8, lập trước khi viết mã): sau lượt {AT} đã có dữ liệu và API của SAA-05 (thuê bao theo kỳ, đổi gói, hủy, cổng cấp việc có đối chiếu theo kỳ) với phép thử đạt trên SQLite và PostgreSQL lab; còn giao diện và phần đóng ở lượt sau. "
          f"Lượt này không mở đầu bằng review (lần thứ 9 mở ở lượt {N['review8_run']}). Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.swap("| Việc kế |", "`AD-08`, `AD-09` (mỗi module:",
       f"`AD-08` (SAA-05 Subscription & Billing, sandbox; mở ở lượt {N['run']}, lập phiếu trước khi làm; sau lượt {AT} đã có dữ liệu, API và phép thử: còn giao diện với hành trình duyệt, rồi rà sáu tiêu chí và đóng hạng mục, xem trường 15 của phiếu), `AD-09` (mỗi module còn lại:")
OLD_MODELS = re.search(r"\(mẫu: `\$W/tmp/r67\.py.*?lần rà 32\)", c.rows[c._line("| Việc kế |")]).group(0)
PAIR = "`$W/tmp/r66.py` và `$W/tmp/r66_brief.py` cho lượt mở một module mới có mã,"
assert OLD_MODELS.count(PAIR) == 1, OLD_MODELS
NEW_MODELS = OLD_MODELS.replace(PAIR, f"`$W/tmp/r{N['run']}.py` và `$W/tmp/r{N['run']}_brief.py` cho lượt mở một module mới có mã,")
c.fact(tool_runs=sorted({int(x) for x in re.findall(r"/r(\d\d)", NEW_MODELS)}))
c.swap("| Việc kế |", OLD_MODELS, NEW_MODELS)
c.pipe("| Việc kế |", f"AD-08 đã có dữ liệu và API của SAA-05 ở lượt {AT} ngày {DAY['day']} (`{MODULE}`).")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ {LOCK_DAY}, {started} đến {AT}: `AD-08` (IN_PROGRESS), không gọi mô hình. Mở AD-08 bằng phiếu {C['fields']} trường (`{SHEET_COMMIT}`) trước khi viết mã; thêm module thanh toán SAA-05 trong sandbox, không PSP (`{MODULE}`): {C['tables']} bảng có {C['policies']} chính sách dòng trong một dòng migration riêng, {C['operations']} thao tác API, "
          f"một sự kiện audit cho mỗi thao tác ghi của nhân viên, cổng khởi động, phép thử. Lần chạy đầu trên SQLite đỏ {SQLITE[0]['failed']} phép thử; đạt ở lần thứ {FIXES['sqlite_runs']} ({FIXES['code_fixes']} lỗi của mã và {FIXES['test_fixes']} lỗi của phép thử kể cả trên lab). "
          f"Công cụ migrate của lab dừng ở lần đầu vì chính sách dòng dùng `OLD` và `NEW` trong biểu thức WITH CHECK; dời luật vào trigger, ghi lại fingerprint, đạt. {RESULTS} |")
lich = c.rows[c._line("| Lịch |")]
r32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\)", lich)
review_part = re.search(r"review 8 gần nhất ở đầu lượt 09:19 ngày 13/12/2026 \(lần thứ 8\), lần thứ 9 mở ở lượt 74", lich)
assert r32 and review_part, lich[-260:]
c.fact(r32_at=r32.group(1), r32_day=r32.group(2), review_part=review_part.group(0))
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có tiến triển tính đến lượt này; "
          f"{words(values[3])} lượt không có khóa; {review_part.group(0)}; lần rà 32 gần nhất ở đầu lượt {r32.group(1)} ngày {r32.group(2)} (lần thứ hai), lần kế ở đầu lượt {N['next_r32']} |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, review_note)
c.pipe("| Chờ chủ dự án |",
       f"Thêm từ lượt {AT} ngày {DAY['day']} (AD-08): đổi gói ở sandbox chỉ có hiệu lực từ kỳ kế tiếp và không tính tiền theo tỷ lệ vì chưa có PSP; hủy giữ quyền tới hết kỳ hiện tại; cổng cấp việc chưa nối vào đường điều phối thật và gói chỉ mang một hạn mức, không có giá; "
       "cần quyết đổi gói có hiệu lực khi nào, đường điều phối nào phải qua cổng và tenant chưa có thuê bao hiểu thế nào, hạn mức và giá của các gói thật.")
KEEP = "Lý do ghi ở trường 11 của phiếu AD-07, nay ở lưu trữ phần E."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1 and span.count(KEEP) == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (thêm {N['added_collected']} phép thử thu thập: {C['api_tests']} hàm phép thử của AD-08 dùng fixture có hai nhánh cơ sở dữ liệu, {C['tests'] - C['api_tests'] - 1} hàm không dùng fixture, {C['tests'] - C['api_tests'] - 1} hàm chỉ chạy trên PostgreSQL lab; "
       f"ở bộ mặc định {N['added_passed']} biến thể đạt và {N['added_skipped']} bị bỏ qua; có đổi tệp dưới `app/` và `migrations/`, fingerprint mới đã ghi): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là nhánh PostgreSQL lab của phép thử AD-08, chạy riêng trên lab (dòng «Bộ đầy đủ có PostgreSQL»). Lý do ghi ở trường 11 của phiếu AD-08.")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Sau thay đổi của lượt {AT} (AD-08: có đổi tệp dưới `app/` và `migrations/`, thêm dòng migration của module thanh toán) bộ này vẫn chưa chạy lại, chạy lại khi kết thúc giai đoạn bốn module; nhánh PostgreSQL lab của ba tệp `tests/test_billing.py`, `tests/test_commercial.py` và `tests/test_support_desk.py` chạy lại trên cây `{CODE}`: {LAB['passed']} đạt ({d(LAB['seconds'])} s)")
c.replace("| Fingerprint runtime |",
          f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP['fp_short']}` ghi ở lượt {FP_AT} ngày {DAY['day']} sau khi thêm module thanh toán của SAA-05 và dời luật giữ editor vào trigger (`app/billing.py`, `app/billing_models.py`, `app/database.py`, `app/main.py`, `migrations/apply.py`, `migrations/billing/`, `migrations/billing_contract.py`), "
          f"{FP['fingerprints']} fingerprint trong tệp khóa; phép thử và tài liệu của lượt không đổi fingerprint. Trong lượt này fingerprint được ghi trước mỗi lần chạy migrate của lab, đúng thứ tự của quy tắc; công cụ này chỉ phát hành được registry sau khi fingerprint của cây đã ghi |")
c.replace("| Lab |",
          f"| Lab | Đo ở lượt {AT} ngày {DAY['day']}: `amc-auto-pg` đang chạy trên loopback (lược đồ {C['schema']}; dòng migration của support desk ở mức {LF['support_versions'][0]}, của thương mại ở mức {LF['commercial_versions'][0]} và của thanh toán ở mức {LF['billing_versions'][0]}), `amc-auto-model` không chạy, chỉ dựng lại bằng `model-up` khi phiếu ở mục 8 cho phép gọi mô hình. "
          f"`auto_lab.py migrate` đạt ở lần thử thứ hai: lần đầu dừng vì chính sách dòng của module mới dùng `OLD` và `NEW` trong biểu thức WITH CHECK, điều PostgreSQL không nhận (`$W/logs/{MIGF['migrate_logs'][0]}`); fingerprint được ghi trước cả hai lần, lần sau đạt (`$W/logs/{MIGF['migrate_logs'][1]}`). Nếu máy khởi động lại thì đầu lượt phải `up` rồi `migrate`, sau khi kiểm và ghi fingerprint của cây |")
CP = "**Checkpoint cho lượt kế (ghi lúc"
trust_text(c.rows[c._line(CP)])
REST_START = "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`"
rest = c.rows[c._line(CP)]
assert rest.count(REST_START) == 1
REST = rest[rest.index(REST_START):]
assert REST.endswith("không tự tạo lịch mới."), REST[-60:]
OLD_LAB_REST = "(lược đồ 27 cộng dòng migration của support desk ở mức 1 và của thương mại ở mức 1;"
assert REST.count(OLD_LAB_REST) == 1
REST = REST.replace(OLD_LAB_REST, f"(lược đồ {C['schema']} cộng dòng migration của support desk ở mức {LF['support_versions'][0]}, của thương mại ở mức {LF['commercial_versions'][0]} và của thanh toán ở mức {LF['billing_versions'][0]};")
W0, W1, W2 = N["widths"]
c.replace(CP,
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: lượt {N['next_run']} lấy khóa với mã `AD-08` (SAA-05 Subscription & Billing trong sandbox, không PSP; lượt này không mở đầu bằng review, lần thứ 9 mở ở lượt {N['review8_run']}): "
          f"làm giao diện của module thanh toán; phiếu đã có ở mục 8, ghi tiến độ vào trường 10 và trường 15. "
          f"Bắt đầu bằng: `app/billing.py` ({C['operations']} thao tác API) và `migrations/billing/001_subscription.sql` (mã của module), `app/static/commercial-desk.js` và `tests/browser_commercial.py` (mẫu một trang của giai đoạn này và hành trình của nó), "
          f"`$W/tmp/r67.py` (lượt giao diện rồi đóng hạng mục), `$W/tmp/r{N['run']}.py` (lượt mở một module). "
          f"Giao diện: trang thuê bao cho nhân viên (đọc gói, kỳ hiện tại và entitlement; chủ tenant và admin đăng ký, đổi gói, hủy; nhân viên từ vai editor cấp việc), đạt ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím; người liên hệ của khách không có gì ở trang này. "
          f"Rồi rà sáu tiêu chí của giai đoạn ở mục 9, cập nhật hai tài liệu của module và đóng hạng mục ở mức L3 trong lab (phiếu chuyển sang lưu trữ phần E kèm «Kết quả» và «Thách thức dành cho người phản biện»). "
          f"Mỗi module có thể mở, làm giao diện và đóng trong ít lượt hơn khi sáu tiêu chí đã đủ bằng chứng (AD-07 đóng trong lượt có giao diện). Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS}; {REST}")

# --- the sheet: one sentence to each of the five long fields ---------------------------------------------------------------------------------
FIELDS = ["6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"]
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
assert len(before) == 5 and max(before.values()) <= C["limit"], before
for k in range(h, e):
    trust_text(c.rows[k])
c.brief(BRIEF, "6. Scope", f"Có từ lượt {AT}: (1), (2) và (3) trong `{MODULE}`.")
c.brief(BRIEF, "10. Acceptance criteria", f"Tiến độ lượt {AT}: tiêu chí (1), (2), (3) đạt trên SQLite và PostgreSQL lab (đột biến audit đỏ ở cả hai nơi); cổng khởi động và ruff đạt; sàn mới ({N['collected']} thu thập, {N['passed']} đạt); fingerprint `{FP['fp_short']}` ghi. Chưa làm: giao diện, tài liệu, phần đóng.")
c.brief(BRIEF, "11. Test requirements", f"Tiến độ lượt {AT}: `{C['tests']}` hàm phép thử ({C['api_tests']} dùng fixture `api`), nhánh PostgreSQL lab của tệp này cùng hai tệp của module hỗ trợ và của module thương mại: {LAB['passed']} đạt ({d(LAB['seconds'])} s). Sáu lần chạy trên SQLite và hai lần trên lab mới đạt: bốn lỗi của mã, bốn lỗi của phép thử (ghi ở bảng lượt của lưu trữ). Phép thử kiểm kê mã định danh chạy riêng: đạt; route mới không có trường mã định danh nên không cần ghim.")
c.brief(BRIEF, "14. Required evidence", f"Thêm ở lượt {AT}: `lab-facts.json`, `closing-facts-{N['run']}.json`, `summary-lines-{N['run']}.txt`, công cụ của lượt trong danh sách hash; `$W/logs/{PREFIX}-*`.")
c.brief(BRIEF, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: lượt {N['next_run']} làm giao diện (trang thuê bao cho nhân viên, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím), cập nhật hai tài liệu của module, rồi rà sáu tiêu chí và đóng (có thể trong cùng lượt). Lab đã cài dòng migration này (mức {LF['billing_versions'][0]}).")
after = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
GROWN = c.fact(grown={field: after[field] - before[field] for field in FIELDS}, lengths=list(after.values()))["grown"]
assert len(GROWN) == 5 and max(after.values()) <= C["limit"], (GROWN, after)

# --- section 11 and 12 -------------------------------------------------------------------------------------------------------------------------
risk_anchor = "| AGY-03 ở sandbox (AD-07, lượt 09:19):"
assert c.rows[c._line(risk_anchor) + 1] == "", c.rows[c._line(risk_anchor) + 1][:60]
RISK = (f"| SAA-05 ở sandbox (AD-08, lượt {AT}): cổng cấp việc là một đơn vị của module, chưa nối vào đường điều phối thật; đổi gói chỉ có hiệu lực từ kỳ kế tiếp và không tính tiền theo tỷ lệ vì không có PSP; hủy giữ quyền tới hết kỳ hiện tại; gói chỉ mang một hạn mức (số lần cấp việc mỗi kỳ) và không có giá; chưa có giao diện nên chưa rà và chưa đóng "
        f"| Người đọc «cấp việc» của sandbox thành cổng thật của đường điều phối, hoặc đọc hạn mức của sandbox thành giá gói | Vòng tự động; chủ dự án quyết đổi gói có hiệu lực khi nào, đường điều phối nào phải qua cổng và tenant chưa có thuê bao hiểu thế nào, hạn mức và giá của các gói thật | Mở từ lượt {BRIEF_AT} ngày {DAY['day']} |")
c.after(risk_anchor, [RISK])
OLD_TEST = (f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`; "
            "sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06 và AD-07, nay ở lưu trữ phần E).")
assert c.rows[c._line("| Kiểm thử |")].count(OLD_TEST) == 1, c.rows[c._line("| Kiểm thử |")][:400]
c.swap("| Kiểm thử |", OLD_TEST,
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`; "
       "sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06 và AD-07, nay ở lưu trữ phần E, và của phiếu AD-08).")
c.swap("| Giai đoạn |", "hiện tại hai module còn lại trong sandbox (AD-08 và AD-09);",
       f"AD-08 mở ở lượt {BRIEF_AT} ngày {DAY['day']} và đã có dữ liệu, API với phép thử (còn giao diện và phần đóng); hiện tại hai module còn lại trong sandbox (AD-08 và AD-09);")
ke = c.rows[c._line("| Kế tiếp |")]
OLD_KE = re.search(r"Lượt 67 \(09:45\): giao diện của module thương mại với hành trình Chromium và đóng AD-07 ở mức L3 trong lab \(`[0-9a-f]{7}`\)$", ke.rstrip()[:-2].rstrip())
assert OLD_KE, ke[-300:]
trust_text(OLD_KE.group(0))
c.swap("| Kế tiếp |", OLD_KE.group(0),
       f"{OLD_KE.group(0)}; Lượt {N['run']} ({AT}): mở AD-08 bằng phiếu (`{SHEET_COMMIT}`), dữ liệu và API của SAA-05 với phép thử đạt trên SQLite và PostgreSQL lab (`{MODULE}`)")

# --- the archive: the journal row, four decision rows, one measurement row; four lessons ----------------------------------------------------
c.journal(f"| {LOCK_DAY}, {started} đến {AT} | AD-08 | Mở `AD-08` bằng phiếu {C['fields']} trường ở mục 8, commit trước khi viết mã (`{SHEET_COMMIT}`). Thêm module thanh toán SAA-05 trong sandbox, không PSP (`{MODULE}`): một dòng migration riêng với {C['tables']} bảng và {C['policies']} chính sách dòng (danh mục gói chung, chỉ đọc với vai runtime; thuê bao của tenant; sổ các kỳ; các lần cấp việc chỉ nhận thêm), {C['triggers']} trigger giữ các bước chuyển ở cả hai nhánh; "
          f"{C['operations']} thao tác API (đọc danh mục gói, đăng ký gói, đọc thuê bao với kỳ và gói đang có hiệu lực, đổi gói có hiệu lực từ kỳ kế tiếp, hủy giữ quyền tới hết kỳ hiện tại, cấp một đơn vị việc sau khi đối chiếu sổ các kỳ với đồng hồ, có khóa yêu cầu); {C['events']} sự kiện audit cho thao tác của nhân viên; cổng khởi động; "
          f"phép thử: chuỗi nghiệm thu, cô lập tenant và người liên hệ của khách ở API và ở SQL thô, audit, số học của kỳ, cổng khởi động. Lần chạy đầu trên SQLite đỏ {SQLITE[0]['failed']} phép thử; đạt ở lần thứ {FIXES['sqlite_runs']}: {FIXES['code_fixes']} lỗi của mã (trigger SQLite viết ngược điều kiện ở bước gói chờ thành gói hiện hành; cấp việc chỉ được nhận khi thuê bao còn active trong khi phiếu ghi hủy giữ quyền tới hết kỳ; đối chiếu cố kết thúc một thuê bao đã kết thúc; chính sách dòng dùng `OLD` và `NEW` trong WITH CHECK) và {FIXES['test_fixes']} lỗi của phép thử. "
          f"Trên lab lần đầu đỏ {LAB_RUNS[0]['failed']} phép thử: sau khi một câu lệnh thô bị từ chối và giao dịch được hoàn tác, chứng minh danh nhân mất theo; mỗi câu lệnh thô chạy trong một phiên riêng. Công cụ migrate của lab dừng ở lần đầu vì lỗi chính sách dòng nói trên: dời luật giữ editor vào trigger, ghi lại fingerprint rồi đạt; fingerprint được ghi trước mỗi lần chạy migrate. "
          f"Tắt ghi audit trong bộ nhớ (không đổi tệp trên đĩa; cây `{MUT['mutation']['sqlite']['tree']}` với {MUT['mutation']['sqlite']['uncommitted']} tệp chưa commit): phép thử audit đỏ ở phép so đầu tiên, {MUT['mutation']['sqlite']['failed']} biến thể lỗi ở SQLite và {MUT['mutation']['lab']['failed']} trên lab. "
          f"Phép thử kiểm kê mã định danh chạy riêng: đạt; route mới không có trường mã định danh nên không cần ghim. Không làm trong lượt này: giao diện với hành trình duyệt, hai tài liệu của module, phần đóng; không chạy: bộ PostgreSQL đầy đủ. "
          f"| `{SHEET_COMMIT}` (phiếu), `{MODULE}` (mã, phép thử, fingerprint); phần ghi sổ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: giao diện của module thanh toán với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím, rồi rà sáu tiêu chí và đóng hạng mục |")
c.decision(f"| {DAY['day']} | Trong sandbox của SAA-05 (AD-08) một đổi gói có hiệu lực từ kỳ kế tiếp và một lần hủy giữ quyền tới hết kỳ hiện tại; mỗi lần cấp việc đối chiếu sổ các kỳ với đồng hồ trước, gửi lại cùng khóa yêu cầu không tính hai lần | Không có PSP nên không có tính tiền theo tỷ lệ; «graceful limit» của WF-24 nghĩa là dừng ở ranh giới kỳ, không cắt giữa kỳ quyền đã có | Đổi gói tức thì có tính tiền theo tỷ lệ (cần PSP và giá, thuộc chủ dự án); dừng cấp việc ngay khi hủy (mất quyền của kỳ đã có) | Người đọc «đã hủy» là «hết quyền ngay»; chủ dự án chưa quyết thời điểm có hiệu lực khi có PSP | Vòng tự động (không đổi lộ trình đã duyệt) |")
c.decision(f"| {DAY['day']} | Cấp việc là một đơn vị của module: route riêng có khóa yêu cầu, chưa nối vào đường điều phối thật; tenant chưa có thuê bao không bị module này chặn | Vài tệp của đường điều phối nằm ở nguồn đóng băng ở mục 6 và cần quyết định của chủ dự án về tenant chưa có thuê bao | Nối cổng vào đường điều phối ngay trong lượt này (sửa tệp đóng băng và đổi hành vi của mọi tenant) | Người đọc cổng của sandbox thành cổng thật | Vòng tự động; chủ dự án quyết các đường phải qua cổng |")
c.decision(f"| {DAY['day']} | Luật giữ editor vào những bước do đồng hồ tạo ra (gói chờ thành gói hiện hành, thuê bao đã hủy kết thúc) đặt ở trigger của bảng thuê bao; cấp việc được nhận trong kỳ đang mở của một thuê bao chưa kết thúc | Một chính sách dòng của PostgreSQL không nhận `OLD` và `NEW` trong biểu thức WITH CHECK (lần migrate đầu của lab dừng ở đó); phiếu ghi hủy giữ quyền tới hết kỳ, nên chính sách chỉ cho «active» trái với phiếu | Giữ luật trong chính sách dòng (không chạy được); dừng cấp việc ngay khi hủy (trái trường 8 của phiếu) | Lệch giữa hai nhánh: SQLite không có vai, luật ở đó do ứng dụng giữ | Vòng tự động |")
c.decision(f"| {DAY['day']} | Trường `plan_code` trong thân của hai route không nằm ở bảng kiểm kê mã định danh trong thân yêu cầu | Nó chọn một dòng của danh mục chung cho mọi tenant, không phải bản ghi của scope khác; mã lạ trả 404 cho mọi người như nhau (phép thử kiểm kê chạy riêng đạt, {C['pinned']} route vẫn ghim) | Ghim thêm vào bảng kiểm kê (sai định nghĩa của bảng: tên không kết thúc bằng id, kiểu không phải mã định danh) | Một danh mục gói của người vận hành về sau cần phép thử riêng khi có trường chọn theo tenant | Vòng tự động (cách đọc (2) của tiêu chí dòng 3 như G-9) |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. "
          f"Ba tệp `tests/test_billing.py`, `tests/test_commercial.py` và `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['passed']} đạt ({d(LAB['seconds'])} s); hai hành trình Chromium `tests/browser_commercial.py` và `tests/browser_support_desk.py`: {BROWSER['passed']} đạt ({d(BROWSER['seconds'])} s). "
          f"Cùng phép thử audit với `app.billing.audit` tắt trong bộ nhớ: {MUT['mutation']['sqlite']['failed']} lỗi và {MUT['mutation']['sqlite']['skipped']} bỏ qua ở SQLite, {MUT['mutation']['lab']['failed']} lỗi trên lab. Ruff trên bốn thư mục đạt. Fingerprint runtime `{FP['fp_short']}` ghi ở lượt {FP_AT}, {FP['fingerprints']} fingerprint |")
c.lesson(f"Trên PostgreSQL một chính sách dòng không nhận `OLD` và `NEW` trong biểu thức WITH CHECK (lượt {N['run']}: migration của lab dừng ở lần đầu với «missing FROM-clause entry for table old»). Luật phụ thuộc dòng cũ và dòng mới thì đặt ở trigger, nơi hai tên đó hợp lệ; chính sách chỉ giữ điều kiện theo vai và theo tenant.")
c.lesson(f"Chứng minh danh nhân (`sign_actor`) chỉ sống trong một giao dịch. Sau `rollback()` của một câu lệnh thô bị từ chối, câu lệnh kế tiếp trong cùng phiên không thấy dòng nào và phép thử nhận «DID NOT RAISE» (lượt {N['run']}, nhánh PostgreSQL). Mỗi câu lệnh thô trong một phép thử âm chạy trong một phiên riêng có chứng minh riêng.")
c.lesson(f"Trước khi lên lab, chạy phép thử đi hết tín hiệu nghiệm thu trên SQLite: lượt {N['run']} bắt được ở đó một trigger viết ngược điều kiện (`IS NOT` thay vì `IS`) và một bước đối chiếu «kết thúc lần hai». Rồi đối chiếu từng câu của trường 8 phiếu với từng chính sách và trigger: phiếu ghi «hủy giữ quyền tới hết kỳ» trong khi chính sách chỉ cho thuê bao active.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh), "a dict repr leaked into a new line"
# The library does not count the cells of a decision, risk or measurement row: a "|" typed inside a cell would break the table.
for line in fresh:
    if line.startswith(f"| {DAY['day']} | ") and "`" in line:
        assert line.count(" | ") == 5, ("a decision row must have six cells", line[:90])
    if line.startswith("| SAA-05 ở sandbox (AD-08"):
        assert line.count(" | ") == 3, ("a risk row must have four cells", line[:90])
    if line.startswith("| Bộ mặc định, cây "):
        assert line.count(" | ") == 1, ("a measurement row must have two cells", line[:90])
    if line.startswith(f"| {LOCK_DAY}, {started} đến {AT} | AD-08 |"):
        assert line.count(" | ") == 5, ("the journal row must have six cells", line[:90])
print(c.write())
FACTS = {"run": N["run"], "prefix": PREFIX, "day": DAY["day"], "at": AT, "started": started, "lock_day": LOCK_DAY, "item": "AD-08", "brief_at": BRIEF_AT,
         "commits": {"sheet": SHEET_COMMIT, "module": MODULE, "prev": PREV, "records": "after this script"},
         "default": {"collected": N["collected"], "passed": N["passed"], "skipped": N["skipped"], "failed": N["failed"], "subtests": N["subtests"], "seconds": D["seconds"]},
         "floor_before": {"collected": N["old_collected"], "passed": N["old_passed"], "skipped": N["old_skipped"], "subtests": N["old_subtests"]},
         "lab": {"passed": LAB["passed"], "seconds": LAB["seconds"], "files": 3}, "browser": {"passed": BROWSER["passed"], "seconds": BROWSER["seconds"]},
         "mutation": MUT["mutation"], "sqlite_runs": A["sqlite_runs"], "lab_runs": A["lab_runs"], "fixes": FIXES,
         "code": {key: C[key] for key in ("tests", "api_tests", "events", "event_names", "operations", "tables", "policies", "triggers", "plans", "pinned")},
         "fingerprint": {"short": FP["fp_short"], "count": FP["fingerprints"], "at": FP_AT}, "migrate": MIGF, "lab_facts": LF,
         "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1], "items": [len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]],
         "growth": GROWN, "lengths": after, "sheet_growth_max": max(GROWN.values())}
if not DRY:
    (W / "evidence" / "AD-08" / f"closing-facts-{N['run']}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("facts written")
