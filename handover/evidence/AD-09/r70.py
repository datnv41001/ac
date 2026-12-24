"""Run 70: AD-09 (MKT-14 PR & Influence in the sandbox) is opened with its sheet committed before any code; the data and the
API of the module exist with tests green on SQLite and on the PostgreSQL lab; the runtime fingerprint was recorded before each
lab migrate; the page, the two module documents and the closing are left to the next run. Every number comes from the test logs,
the lock logs, the lab facts, the code, the ledger row it replaces or the clock.
Usage: r70.py <repo> <W> [--dry]"""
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
PREFIX = "AD-09a"
BRIEF = "### AD-09 · MKT-14 PR & Influence trong sandbox"
AUDIT_TEST = "test_every_staff_write_leaves_one_audit_event_and_a_client_approval_leaves_none"
ACCEPT_TEST = "test_the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over"
NEGATIVE_TEST = "test_only_staff_write_and_only_the_contact_of_this_client_reads_and_approves"
INVENTORY_TEST = "test_every_identifier_field_of_every_mutating_route_is_on_the_pinned_list"
c = Closing(repo, W, DRY, "r70")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))


def git(*args):
    import subprocess
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    """The last pytest summary line of one log: counts and seconds (a run that stopped at collection has errors instead)."""
    lines = [line for line in c.log(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)]
    assert lines, name
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?|error)", lines[-1])}
    return {"seconds": float(re.search(r"in ([\d.]+)s", lines[-1]).group(1)), "passed": 0, "failed": 0, "skipped": 0,
            "errors": counts.get("errors", counts.get("error", 0)), **{kind: value for kind, value in counts.items() if kind in ("passed", "failed", "skipped")}}


def exit_of(name):
    return re.search(r"^pytest exit=(\d+)", c.log(name), re.M).group(1)


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 70 → «bảy mươi»)."""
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
assert len(set(LAST)) == 4 and git("log", "-1", "--format=%s", SHEET_COMMIT).startswith("Open AD-09") and git("log", "-1", "--format=%s", PREV).startswith("Record run 69"), LAST
assert MODULE == git("log", "--format=%h", "-1", "--", "app/influence.py"), LAST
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
RUFF = c.log(f"{PREFIX}-ruff-final.log")
assert "All checks passed!" in RUFF and f"tree {CODE} uncommitted=0" in RUFF and "ruff exit=0" in RUFF, RUFF
SQLITE = [log(f"{PREFIX}-sqlite-{n}.log") for n in range(1, 9)]
LAB_RUNS = [log(f"{PREFIX}-lab-{n}.log") for n in (1, 2)]
NAMES = [f"{PREFIX}-sqlite-{n}.log" for n in range(1, 9)] + [f"{PREFIX}-lab-{n}.log" for n in (1, 2, 3)] + [f"{PREFIX}-lab.log"]
EXITS = c.fact(exit_codes=[exit_of(name) for name in NAMES])["exit_codes"]
assert EXITS == ["2", "1", "1", "1", "1", "0", "0", "0", "1", "1", "0", "0"], EXITS
A = c.fact(sqlite_runs=[{"failed": row["failed"], "passed": row["passed"], "skipped": row["skipped"]} for row in SQLITE],
           lab_runs=[{"failed": row["failed"], "passed": row["passed"]} for row in LAB_RUNS])
assert [(row["errors"], row["failed"], row["passed"]) for row in SQLITE] == [(1, 0, 0), (0, 1, 3), (0, 1, 3), (0, 1, 3), (0, 1, 3), (0, 0, 4), (0, 0, 4), (0, 0, 4)], SQLITE
assert [(row["failed"], row["passed"]) for row in LAB_RUNS] == [(2, 31), (1, 32)], LAB_RUNS
assert (LAB["passed"], BROWSER["passed"]) == (33, 3), (LAB, BROWSER)


def mutation(name, trace, failed, variants, first="RED"):
    text = c.log(name)
    head = re.search(r"^tree ([0-9a-f]{7}) uncommitted=(\d+)", text, re.M)
    summary = re.search(r"^(\d+) failed, (?:(\d+) skipped, )?(\d+) warning", text, re.M)
    assert head and summary and int(summary.group(1)) == failed, text[-400:]
    assert all(f"FAILED ::test_probe[{variant}] - AssertionError" in text for variant in variants), variants
    assert c.log(trace).split("\n")[0] == first, c.log(trace)[:200]
    return {"tree": head.group(1), "uncommitted": int(head.group(2)), "failed": int(summary.group(1)), "skipped": int(summary.group(2) or 0), "first": first}


MUT = c.fact(mutation={"audit": {"sqlite": mutation(f"{PREFIX}-mutation-audit.log", f"{PREFIX}-mutation-audit-trace.txt", 1, ["sqlite"]),
                                 "lab": mutation(f"{PREFIX}-mutation-audit-pg.log", f"{PREFIX}-mutation-audit-trace-pg.txt", 2, ["sqlite", "postgres"])},
                      "scope": {"sqlite": mutation(f"{PREFIX}-mutation-scope.log", f"{PREFIX}-mutation-scope-trace.txt", 1, ["sqlite"]),
                                "lab": mutation(f"{PREFIX}-mutation-scope-pg.log", f"{PREFIX}-mutation-scope-trace-pg.txt", 2, ["sqlite", "postgres"], "stayed green")}})
SITES = re.findall(r"^(\d{3}): ", c.log(f"{PREFIX}-mutation-scope-trace-pg.txt"), re.M)
HELD = c.fact(held_http=int(re.search(r"HTTP errors raised: (\d+)", c.log(f"{PREFIX}-mutation-scope-trace-pg.txt")).group(1)),
              held_codes=sorted(set(SITES)), held_sites=[SITES.count(code) for code in sorted(set(SITES))])
assert HELD["held_http"] == 48 and HELD["held_codes"] == ["403", "404"] and HELD["held_sites"] == [1, 11], HELD
# The trace names each raising place once: the 404 of `fetch` is the row policy holding the line the application no longer filters.
assert "404: fetch:" in c.log(f"{PREFIX}-mutation-scope-trace-pg.txt") and "403: approve_item:" in c.log(f"{PREFIX}-mutation-scope-trace-pg.txt")
S403, S404 = HELD["held_sites"]
C404, C403 = c.fact(c404="404", c403="403")["c404"], c.fact(c403="403")["c403"]
HELD_BY = f"{HELD['held_http']} lỗi HTTP: {S404} chỗ trả {C404} trong đó `fetch` không còn lọc theo khách mà vẫn không thấy dòng, một chỗ trả {C403} ở cổng vai của ứng dụng"
assert all(row["tree"] == SHEET_COMMIT and row["uncommitted"] == 10 for group in MUT["mutation"].values() for row in group.values()), MUT
assert "assert [] == [('influence" in c.log(f"{PREFIX}-mutation-audit-trace.txt") and "assert [] == [('influence" in c.log(f"{PREFIX}-mutation-audit-trace-pg.txt")
assert "assert 200 == 404" in c.log(f"{PREFIX}-mutation-scope-trace.txt")
FIRST_MUT = [p.name for p in sorted((W / "logs").glob(f"{PREFIX}-mutation-attempt1-*.log"), key=lambda p: p.stat().st_mtime)]
assert FIRST_MUT == [f"{PREFIX}-mutation-attempt1-audit-without-test-pg.log", f"{PREFIX}-mutation-attempt1-scope-without-test-pg.log"], FIRST_MUT
c.fact(first_mutation_logs=FIRST_MUT)
TEST = (repo / "tests" / "test_influence.py").read_text(encoding="utf-8")
APP = (repo / "app" / "influence.py").read_text(encoding="utf-8")
MODELS = (repo / "app" / "influence_models.py").read_text(encoding="utf-8")
SQL = (repo / "migrations" / "influence" / "001_briefs.sql").read_text(encoding="utf-8")
PIN = (repo / "tests" / "test_body_identifier_inventory.py").read_text(encoding="utf-8")
events = re.findall(r'audit\(db, membership, user, "(influence\.[a-z_]+)"', APP)
tested = set(re.findall(r'"(influence\.[a-z_]+)"', TEST))
kinds = re.findall(r"KINDS = \(([^)]*)\)", MODELS)[0]
KINDS = re.findall(r'"([a-z]+)"', kinds)
assert KINDS == ["image", "claim", "statement"], KINDS
width_sql, width_code = int(re.search(r"kind varchar\((\d+)\)", SQL).group(1)), int(re.search(r"kind: Mapped\[str\] = mapped_column\(String\((\d+)\)\)", MODELS).group(1))
assert width_sql == width_code == 16, (width_sql, width_code)
C = c.fact(tests=len(re.findall(r"^def test_", TEST, re.M)), api_tests=len(re.findall(r"^def test_\w+\(api, agency", TEST, re.M)), events=len(events),
           event_names=events, operations=len(re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", APP, re.M)),
           tables=len([name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", SQL) if not name.endswith("_versions")]),
           policies=len(re.findall(r"CREATE POLICY", SQL)), triggers=len(re.findall(r"^CREATE TRIGGER", SQL, re.M)), guards=len(re.findall(r"CREATE TRIGGER IF NOT EXISTS", MODELS)),
           pinned=len(re.findall(r'^    "(?:POST|PUT|PATCH) ', PIN, re.M)), kinds=KINDS, audit_test=AUDIT_TEST, accept_test=ACCEPT_TEST, negative_test=NEGATIVE_TEST,
           inventory_test=INVENTORY_TEST, stage=3, fields=15, codes=["MKT-14", "WF-15", "L3"], limit=1500, long_fields=[6, 10, 11, 14, 15], schema=27, version=1,
           refused=[403, 404, 409, 422, 42501], server_error=500, widths=[1440, 820, 390], kind_width=width_sql, kind_width_before=8, kind_longest=max(len(kind) for kind in KINDS),
           tool_runs=[70, 68], functions=3)
assert (C["tests"], C["api_tests"], C["events"], C["operations"], C["tables"], C["policies"], C["triggers"], C["guards"], C["pinned"]) == (4, 3, 4, 7, 4, 10, 4, 14, 43), C
assert set(events) == tested == {"influence.brief_created", "influence.item_added", "influence.item_revised", "influence.handed_over"}, (sorted(tested), events)
assert ACCEPT_TEST in TEST and NEGATIVE_TEST in TEST and AUDIT_TEST in TEST
assert '    "POST /api/tenants/{tenant_id}/influence/briefs": (\n        "brand_id",\n        "client_id",\n    ),\n' in PIN
for code in C["refused"]:
    assert str(code) in APP or str(code) in TEST or str(code) in SQL or code == C["kind_width_before"], code
LF = c.fact(**json.loads((W / "evidence" / "AD-09" / "lab-facts.json").read_text(encoding="utf-8")))
assert (LF["support_versions"], LF["commercial_versions"], LF["billing_versions"], LF["influence_versions"]) == ([1], [1], [1], [1]), LF
assert [row[0] for row in LF["tables"]] == ["influence_approvals", "influence_briefs", "influence_item_revisions", "influence_items"] and all(row[1] and row[2] for row in LF["tables"]), LF
assert len(LF["policies"]) == C["policies"] and len(LF["triggers"]) == C["triggers"] and len(LF["functions"]) == C["functions"] and LF["kind_width"] == C["kind_width"], LF
assert sorted(row[1] for row in LF["policies"]) == sorted(["influence_approval_add", "influence_approval_read", "influence_brief_add", "influence_brief_change", "influence_brief_read",
                                                          "influence_item_add", "influence_item_change", "influence_item_read", "influence_revision_add", "influence_revision_read"]), LF["policies"]
registry = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
FP = c.fact(fingerprints=len(registry), fp=list(registry)[-1], fp_short=list(registry)[-1][:12])
assert FP["fingerprints"] == 193, FP
APPEND = sorted((W / "logs").glob(f"{PREFIX}-lock-append*.log"), key=lambda p: p.stat().st_mtime)
assert [p.name for p in APPEND] == [f"{PREFIX}-lock-append-1.log", f"{PREFIX}-lock-append-2.log"], [p.name for p in APPEND]
assert all("APPROVABLE" in c.log(f"{PREFIX}-lock-check-{n}.log") for n in (1, 3)), "check before each append"
assert all("APPROVED" in p.read_text(encoding="utf-8", errors="replace") for p in APPEND) and "APPROVED" in c.log(f"{PREFIX}-lock-check-2.log")
FP_FIRST = c.fact(fp_first_at=datetime.fromtimestamp(APPEND[0].stat().st_mtime).strftime("%H:%M"))["fp_first_at"]
FP_AT = c.fact(fp_at=datetime.fromtimestamp(APPEND[-1].stat().st_mtime).strftime("%H:%M"))["fp_at"]
MIG = sorted((W / "logs").glob(f"{PREFIX}-lab-migrate-*.log"), key=lambda p: p.stat().st_mtime)
assert [p.name for p in MIG] == [f"{PREFIX}-lab-migrate-1.log", f"{PREFIX}-lab-migrate-2.log"], [p.name for p in MIG]
# The first migrate log ends with the publisher's own last line (its exit code was read on the console only); the second also holds the exit code.
DONE_LINE = "Migrations and releases are current."
tails = [[part for part in p.read_text(encoding="utf-8", errors="replace").split("\n") if part.strip()][-2:] for p in MIG]
assert [tail[-1] for tail in tails] == [DONE_LINE, "migrate exit=0"] and tails[1][0] == DONE_LINE, tails
REINSTALL = W / "logs" / f"{PREFIX}-lab-reinstall.log"
reinstall = REINSTALL.read_text(encoding="utf-8", errors="replace")
assert reinstall.count("dropped; objects named influence* left: 0") == 1 and "looked" in reinstall, reinstall[-300:]
ROWS = {name: int(number) for name, number in re.findall(r"^table (influence_\w+) rows (\d+)$", reinstall, re.M)}
assert sorted(ROWS) == ["influence_approvals", "influence_briefs", "influence_item_revisions", "influence_items"], ROWS
# The order the rule asks for: a fingerprint was recorded before each run of the lab migrate; the line was removed between the second
# fingerprint and the second migrate, after the first migrate.
assert APPEND[0].stat().st_mtime < MIG[0].stat().st_mtime < APPEND[1].stat().st_mtime < REINSTALL.stat().st_mtime < MIG[1].stat().st_mtime, "fingerprint before migrate"
MIGF = c.fact(migrate_runs=len(MIG), migrate_ok=len(MIG), migrate_logs=[p.name for p in MIG] + [REINSTALL.name], reinstall_rows=[ROWS[name] for name in sorted(ROWS)])
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_day=old.group(2), floor_code=old.group(3))
collected, passed, skipped = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"]
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [69, 69, 0, 12, 3, 4], values
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 8; review gần nhất ở đầu lượt 09:19 ngày 13/12/2026", review_note
c.fact(review_note=review_note)
N = c.fact(
    run=values[0] + 1, prev=values[0], next_run=values[0] + 2, review8_run=74, next_r32=97, prefix=PREFIX, code=CODE, prev_code=PREV, module=MODULE, sheet_commit=SHEET_COMMIT,
    opened=OPENED, collected=collected, passed=passed, skipped=skipped, failed=D["failed"], subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)),
    widths=[1440, 820, 390], lab_tests=LAB["passed"], lab_seconds=LAB["seconds"], browser_tests=BROWSER["passed"], browser_seconds=BROWSER["seconds"])
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2), old.group(1)) == (1123, 707, 416, 43, "10f6481", "13/12/2026", "11:07"), N
# The module adds four test functions: three on the two-branch fixture (six variants) and one that runs on the PostgreSQL lab only
# (seven variants: three pass and four are skipped by the default suite).
assert (N["added_passed"], N["added_skipped"], N["added_collected"]) == (3, 4, 7), N
assert (N["run"], N["prev"], N["next_run"], N["review8_run"], N["next_r32"]) == (70, 69, 71, 74, 97), N
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
LOCK_DAY = re.search(r"started=(\d{4}-\d\d-\d\d)T", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
c.fact(started=started, lock_day=LOCK_DAY, time_now=AT)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 69; it is rewritten after this run's records commit.
assert H["head"] == MODULE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {SHEET_COMMIT: ["docs/AMC-AUTO-DEV-LEDGER.md"],
                 MODULE: ["app/database.py", "app/influence.py", "app/influence_models.py", "app/main.py", "migrations/apply.py", "migrations/influence/001_briefs.sql",
                          "migrations/influence_contract.py", "migrations/registry-runtime.lock.json", "tests/test_body_identifier_inventory.py", "tests/test_influence.py"]})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
assert (words(N["run"]), words(values[3]), words(N["added_collected"])) == ("bảy mươi", "mười hai", "bảy"), (words(N["run"]), words(values[3]), words(N["added_collected"]))
FIXES = c.fact(code_fixes=1, width_files=2, test_fixes=6, test_fixes_sqlite=4, test_fixes_lab=2, sqlite_runs=6, lab_runs=3)
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"bốn tệp `tests/test_influence.py`, `tests/test_billing.py`, `tests/test_commercial.py` và `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['passed']} đạt ({d(LAB['seconds'])} s); "
           f"ba hành trình Chromium `tests/browser_billing.py`, `tests/browser_commercial.py` và `tests/browser_support_desk.py` trên cây đã commit: {BROWSER['passed']} đạt ({d(BROWSER['seconds'])} s); "
           f"ruff trên bốn thư mục đạt")

# --- AD-09 stays IN_PROGRESS: section 7, section 0 -----------------------------------------------------------------------------------------------
item_row = c.rows[c._line("| AD-09 |")]
opened_in = re.search(r"mở ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-09`\) \| IN_PROGRESS \|$", item_row)
assert opened_in, item_row[-200:]
BRIEF_AT = c.fact(brief_at=opened_in.group(1), brief_day=opened_in.group(2))["brief_at"]
c.swap("| AD-09 |", "(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-09`) | IN_PROGRESS |",
       f"(phiếu ở mục 8, khóa lượt lấy bằng mã `AD-09`); lượt {AT} ngày {DAY['day']}: dữ liệu và API của MKT-14 với phép thử đạt trên SQLite và PostgreSQL lab (`{MODULE}`); còn giao diện và phần đóng | IN_PROGRESS |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (58, 18, 36, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
c.items(len(items), DONE)
ITEMS_ROW = f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |"
assert c.rows[c._line("| Hạng mục của vòng tự động |")] == ITEMS_ROW, c.rows[c._line("| Hạng mục của vòng tự động |")]
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | `AD-09` đang làm (IN_PROGRESS) từ lượt {BRIEF_AT} ngày {DAY['day']} (phiếu ở mục 8, lập trước khi viết mã): sau lượt {AT} đã có dữ liệu và API của MKT-14 (brief truyền thông với mục ba loại, bản đánh số của một mục, lần duyệt của người liên hệ theo số bản và digest, lượt bàn giao được giữ) với phép thử đạt trên SQLite và PostgreSQL lab; còn giao diện và phần đóng ở lượt sau. "
          f"Lượt này không mở đầu bằng review (lần thứ 9 mở ở lượt {N['review8_run']}). Mô tả ở bảng lượt của lưu trữ; việc kế ở dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.swap("| Việc kế |", "`AD-09` (mỗi module còn lại:",
       f"`AD-09` (MKT-14 PR & Influence, sandbox; mở ở lượt {N['run']}, lập phiếu trước khi làm; sau lượt {AT} đã có dữ liệu, API và phép thử: còn giao diện với hành trình duyệt, rồi rà sáu tiêu chí và đóng hạng mục, xem trường 15 của phiếu; một module mới thì:")
PAIR = "`$W/tmp/r68.py` và `$W/tmp/r68_brief.py` cho lượt mở một module mới có mã"
NEW_PAIR = f"`$W/tmp/r{N['run']}.py` và `$W/tmp/r{N['run']}_brief.py` cho lượt mở một module mới có mã (trước đó `$W/tmp/r68.py` và `$W/tmp/r68_brief.py`)"
assert c.rows[c._line("| Việc kế |")].count(PAIR) == 1, "the model pair is named once in Việc kế"
c.swap("| Việc kế |", PAIR, NEW_PAIR)
c.pipe("| Việc kế |", f"AD-09 đã có dữ liệu và API của MKT-14 ở lượt {AT} ngày {DAY['day']} (`{MODULE}`).")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ {LOCK_DAY}, {started} đến {AT}: `AD-09` (IN_PROGRESS), không gọi mô hình. Mở AD-09 bằng phiếu {C['fields']} trường (`{SHEET_COMMIT}`) trước khi viết mã; thêm module PR & Influence MKT-14 trong sandbox (`{MODULE}`): {C['tables']} bảng có {C['policies']} chính sách dòng trong một dòng migration riêng, {C['operations']} thao tác API, "
          f"một sự kiện audit cho mỗi thao tác ghi của nhân viên, cổng khởi động, phép thử. Lần chạy đầu trên SQLite đỏ ở bước thu thập (chưa có module); đạt ở lần thứ {FIXES['sqlite_runs']} ({FIXES['test_fixes']} lỗi của phép thử kể cả trên lab, {FIXES['code_fixes']} lỗi của mã). "
          f"Trên lab phép thử nghiệm thu nhận lỗi {C['server_error']}: cột `kind` nhận không đủ giá trị `statement`; sửa tệp migration trước khi commit, gỡ dòng đó khỏi lab rồi cài lại bằng công cụ migrate, ghi lại fingerprint trước cả hai lần, đạt. {RESULTS} |")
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
       f"Thêm từ lượt {AT} ngày {DAY['day']} (AD-09): người duyệt một mục của brief là người liên hệ của khách trong tenant, nên tenant không có người liên hệ của khách (in-house) chưa có ai duyệt; chưa có bước duyệt nội bộ của agency trước khi thương hiệu duyệt; "
       "«bàn giao» của brief mới là một lượt chuyển trạng thái của module, chưa nối vào đường bàn giao bản giao; "
       "cần quyết ai duyệt ở tenant in-house, có cần bước duyệt nội bộ không, mẫu phát ngôn và «giữ đúng phạm vi» do ai duyệt.")
KEEP = "Lý do ghi ở trường 11 của phiếu AD-08, nay ở lưu trữ phần E."
second = floor_row.index(KEEP, old.end()) + len(KEEP)
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1 and span.count(KEEP) == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (thêm {N['added_collected']} phép thử thu thập: {C['api_tests']} hàm phép thử của AD-09 dùng fixture có hai nhánh cơ sở dữ liệu, {C['tests'] - C['api_tests']} hàm chỉ chạy trên PostgreSQL lab; "
       f"ở bộ mặc định {N['added_passed']} biến thể đạt và {N['added_skipped']} bị bỏ qua; có đổi tệp dưới `app/` và `migrations/`, fingerprint mới đã ghi): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): thêm {N['added_passed']} phép thử đạt và {N['added_skipped']} phép thử bỏ qua; phép thử bỏ qua là nhánh PostgreSQL lab của phép thử AD-09, chạy riêng trên lab (dòng «Bộ đầy đủ có PostgreSQL»). Lý do ghi ở trường 11 của phiếu AD-09.")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Sau thay đổi của lượt {AT} (AD-09: có đổi tệp dưới `app/` và `migrations/`, thêm dòng migration của module PR & Influence) bộ này vẫn chưa chạy lại, chạy lại khi kết thúc giai đoạn bốn module; nhánh PostgreSQL lab của bốn tệp `tests/test_influence.py`, `tests/test_billing.py`, `tests/test_commercial.py` và `tests/test_support_desk.py` chạy lại trên cây `{CODE}`: {LAB['passed']} đạt ({d(LAB['seconds'])} s)")
c.replace("| Fingerprint runtime |",
          f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP['fp_short']}` ghi ở lượt {FP_AT} ngày {DAY['day']} sau khi nới độ rộng cột `kind` của một mục brief (cột `varchar({C['kind_width_before']})` nhận không đủ giá trị `statement`), sau một fingerprint khác ở lượt {FP_FIRST} khi thêm module PR & Influence của MKT-14 (`app/influence.py`, `app/influence_models.py`, `app/database.py`, `app/main.py`, `migrations/apply.py`, `migrations/influence/`, `migrations/influence_contract.py`), "
          f"{FP['fingerprints']} fingerprint trong tệp khóa; phép thử và tài liệu của lượt không đổi fingerprint. Trong lượt này fingerprint được ghi trước mỗi lần chạy migrate của lab, đúng thứ tự của quy tắc; công cụ này chỉ phát hành được registry sau khi fingerprint của cây đã ghi |")
c.replace("| Lab |",
          f"| Lab | Đo ở lượt {AT} ngày {DAY['day']}: `amc-auto-pg` đang chạy trên loopback (lược đồ {C['schema']}; dòng migration của support desk ở mức {LF['support_versions'][0]}, của thương mại ở mức {LF['commercial_versions'][0]}, của thanh toán ở mức {LF['billing_versions'][0]} và của PR & Influence ở mức {LF['influence_versions'][0]}), `amc-auto-model` không chạy, chỉ dựng lại bằng `model-up` khi phiếu ở mục 8 cho phép gọi mô hình. "
          f"`auto_lab.py migrate` đạt ở cả hai lần. Lần đầu cài dòng migration của module mới với cột `kind varchar({C['kind_width_before']})`; phép thử nghiệm thu trên lab nhận lỗi {C['server_error']} vì giá trị `statement` dài hơn cột, điều SQLite không bắt. Tệp migration được sửa trước khi commit, dòng đó được gỡ khỏi lab chỉ gồm bốn bảng, ba hàm và bảng phiên bản của chính dòng (`$W/logs/{MIGF['migrate_logs'][2]}`), fingerprint được ghi lại rồi lần hai cài lại đúng (`$W/logs/{MIGF['migrate_logs'][1]}`); fingerprint được ghi trước cả hai lần (`$W/logs/{MIGF['migrate_logs'][0]}`). Nếu máy khởi động lại thì đầu lượt phải `up` rồi `migrate`, sau khi kiểm và ghi fingerprint của cây |")
CP = "**Checkpoint cho lượt kế (ghi lúc"
trust_text(c.rows[c._line(CP)])
REST_START = "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`"
rest = c.rows[c._line(CP)]
assert rest.count(REST_START) == 1
REST = rest[rest.index(REST_START):]
assert REST.endswith("không tự tạo lịch mới."), REST[-60:]
NEW_MODELS = re.search(r"\(mẫu: `\$W/tmp/r67\.py.*?lần rà 32\)", c.rows[c._line("| Việc kế |")]).group(0)
assert NEW_MODELS.count(NEW_PAIR) == 1 and PAIR not in NEW_MODELS
OLD_LAB_REST = "(lược đồ 27 cộng dòng migration của support desk ở mức 1, của thương mại ở mức 1 và của thanh toán ở mức 1;"
assert REST.count(OLD_LAB_REST) == 1
REST = REST.replace(OLD_LAB_REST, f"(lược đồ {C['schema']} cộng dòng migration của support desk ở mức {LF['support_versions'][0]}, của thương mại ở mức {LF['commercial_versions'][0]}, của thanh toán ở mức {LF['billing_versions'][0]} và của PR & Influence ở mức {LF['influence_versions'][0]};")
W0, W1, W2 = N["widths"]
c.replace(CP,
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: lượt {N['next_run']} lấy khóa với mã `AD-09` (MKT-14 PR & Influence trong sandbox; lượt này không mở đầu bằng review, lần thứ 9 mở ở lượt {N['review8_run']}): "
          f"làm giao diện của module PR & Influence; phiếu đã có ở mục 8, ghi tiến độ vào trường 11 và trường 15 (trường 10 của phiếu này chỉ còn chút ít dưới thước {C['limit']} ký tự nên chỉ trỏ sang). "
          f"Bắt đầu bằng: `app/influence.py` ({C['operations']} thao tác API) và `migrations/influence/001_briefs.sql` (mã của module), `app/static/commercial-desk.js` và `tests/browser_commercial.py` (mẫu một trang của giai đoạn này và hành trình của nó), "
          f"`$W/tmp/r{N['prev']}.py` (lượt giao diện rồi đóng hạng mục), `$W/tmp/r{N['run']}.py` (lượt mở một module). "
          f"Giao diện: trang brief truyền thông cho nhân viên (lập brief, thêm mục ba loại, sửa một mục thành bản mới, bàn giao khi mọi mục đã được duyệt ở bản hiện tại) và cho người liên hệ của khách (đọc từng bản, duyệt theo số bản và digest của bản hiện tại), đạt ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím. "
          f"Rồi rà sáu tiêu chí của giai đoạn ở mục 9, cập nhật hai tài liệu của module và đóng hạng mục ở mức L3 trong lab (phiếu chuyển sang lưu trữ phần E kèm «Kết quả» và «Thách thức dành cho người phản biện»); sau đó là AD-56. "
          f"Mỗi module có thể mở, làm giao diện và đóng trong ít lượt hơn khi sáu tiêu chí đã đủ bằng chứng (AD-07 và AD-08 đóng trong lượt có giao diện). Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS}; {REST}")

# --- the sheet: one sentence to each of the five long fields ---------------------------------------------------------------------------------
FIELDS = ["6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"]
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
assert len(before) == 5 and max(before.values()) <= C["limit"], before
for k in range(h, e):
    trust_text(c.rows[k])
c.brief(BRIEF, "6. Scope", f"Có từ lượt {AT}: (1), (2) và (3) trong `{MODULE}`.")
# Field 10 was written with 1462 characters by the sheet script, so it has no room under the measure of 1500: its progress goes to
# field 11, and the sentence that announced it here points there.
OLD_POINTER = "Tiến độ theo từng lượt ghi thêm ở cuối trường này."
field10 = next(k for k in range(h, e) if c.rows[k].startswith("| 10. Acceptance criteria |"))
assert c.rows[field10].count(OLD_POINTER) == 1
c.rows[field10] = c.rows[field10].replace(OLD_POINTER, f"Tiến độ ghi ở trường 11 và trường 15 (trường này gần hết thước {C['limit']} ký tự).")
c.brief(BRIEF, "11. Test requirements", f"Tiến độ lượt {AT}: tiêu chí (1), (2), (3) đạt trên SQLite và PostgreSQL lab (đột biến audit đỏ ở cả hai nơi; đột biến bỏ bộ lọc theo khách của ứng dụng đỏ ở SQLite, trên lab được chính sách dòng giữ); cổng khởi động và ruff đạt; sàn mới ({N['collected']} thu thập, {N['passed']} đạt); fingerprint `{FP['fp_short']}` ghi. Chưa làm: giao diện, tài liệu, phần đóng. "
       f"`{C['tests']}` hàm phép thử ({C['api_tests']} dùng fixture `api`), nhánh PostgreSQL lab của tệp này cùng ba tệp của module hỗ trợ, thương mại và thanh toán: {LAB['passed']} đạt ({d(LAB['seconds'])} s). Tám lần chạy trên SQLite và ba lần trên lab mới đạt: {FIXES['code_fixes']} lỗi của mã và {FIXES['test_fixes']} lỗi của phép thử (ghi ở bảng lượt của lưu trữ). Phép thử kiểm kê mã định danh chạy riêng: đạt; route lập brief ghim với `brand_id` và `client_id`.")
c.brief(BRIEF, "14. Required evidence", f"Thêm ở lượt {AT}: `lab-facts.json`, `closing-facts-{N['run']}.json`, `summary-lines-{N['run']}.txt`, công cụ của lượt trong danh sách hash; `$W/logs/{PREFIX}-*`.")
c.brief(BRIEF, "15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: lượt {N['next_run']} làm giao diện (trang brief cho nhân viên và cho người liên hệ của khách, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím), cập nhật hai tài liệu của module, rồi rà sáu tiêu chí và đóng (có thể trong cùng lượt). Lab đã cài dòng migration này (mức {LF['influence_versions'][0]}), cài lại sau khi sửa độ rộng cột `kind`.")
after = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
GROWN = c.fact(grown={field: after[field] - before[field] for field in FIELDS}, lengths=list(after.values()))["grown"]
assert len(GROWN) == 5 and max(after.values()) <= C["limit"], (GROWN, after)

# --- section 11 and 12 -------------------------------------------------------------------------------------------------------------------------
risk_anchor = "| SAA-05 ở sandbox (AD-08, lượt 10:32):"
assert c.rows[c._line(risk_anchor) + 1] == "", c.rows[c._line(risk_anchor) + 1][:60]
RISK = (f"| MKT-14 ở sandbox (AD-09, lượt {AT}): «bàn giao» của brief chỉ là một lượt chuyển trạng thái của module, chưa nối vào đường bàn giao bản giao hay đường điều phối thật; người duyệt là người liên hệ của khách trong tenant, tenant không có người liên hệ của khách thì chưa có ai duyệt; chưa có bước duyệt nội bộ của agency; chưa có giao diện nên chưa rà và chưa đóng "
        f"| Người đọc «đã bàn giao» của brief thành bản giao thật đã đi; tenant in-house đọc module là dùng được ngay | Vòng tự động; chủ dự án quyết ai duyệt ở tenant in-house, có cần bước duyệt nội bộ không | Mở từ lượt {BRIEF_AT} ngày {DAY['day']} |")
c.after(risk_anchor, [RISK])
OLD_TEST = (f"Mặc định {N['old_collected']} phép thử trên SQLite: {N['old_passed']} đạt, {N['old_skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['old_subtests']} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`; "
            "sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07 và AD-08, nay ở lưu trữ phần E).")
assert c.rows[c._line("| Kiểm thử |")].count(OLD_TEST) == 1, c.rows[c._line("| Kiểm thử |")][:400]
c.swap("| Kiểm thử |", OLD_TEST,
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`; "
       "sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07 và AD-08, nay ở lưu trữ phần E, và của phiếu AD-09).")
c.swap("| Giai đoạn |", "hiện tại một module còn lại trong sandbox (AD-09);",
       f"AD-09 mở ở lượt {BRIEF_AT} ngày {DAY['day']} và đã có dữ liệu, API với phép thử (còn giao diện và phần đóng); hiện tại một module còn lại trong sandbox (AD-09);")
ke = c.rows[c._line("| Kế tiếp |")]
OLD_KE = re.search(r"Lượt 69 \(11:07\): giao diện của module thanh toán với hành trình Chromium và đóng AD-08 ở mức L3 trong lab \(`[0-9a-f]{7}`\)$", ke.rstrip()[:-2].rstrip())
assert OLD_KE, ke[-300:]
trust_text(OLD_KE.group(0))
c.swap("| Kế tiếp |", OLD_KE.group(0),
       f"{OLD_KE.group(0)}; Lượt {N['run']} ({AT}): mở AD-09 bằng phiếu (`{SHEET_COMMIT}`), dữ liệu và API của MKT-14 với phép thử đạt trên SQLite và PostgreSQL lab (`{MODULE}`)")

# --- the archive: the journal row, five decision rows, one measurement row; five lessons ----------------------------------------------------
AUD, SCOPE = MUT["mutation"]["audit"], MUT["mutation"]["scope"]
c.journal(f"| {LOCK_DAY}, {started} đến {AT} | AD-09 | Mở `AD-09` bằng phiếu {C['fields']} trường ở mục 8, commit trước khi viết mã (`{SHEET_COMMIT}`). Thêm module PR & Influence của MKT-14 trong sandbox (`{MODULE}`): một dòng migration riêng với {C['tables']} bảng và {C['policies']} chính sách dòng (brief của một khách; mục ba loại; bản của một mục và lần duyệt của người liên hệ chỉ nhận thêm), {C['triggers']} trigger giữ bước con trỏ bản và lượt bàn giao ở PostgreSQL và {C['guards']} trigger ở SQLite; "
          f"{C['operations']} thao tác API (đọc danh sách, lập brief, đọc một brief, thêm mục, sửa một mục thành bản mới, duyệt một mục theo số bản và digest, bàn giao); {C['events']} sự kiện audit cho thao tác của nhân viên; cổng khởi động; "
          f"phép thử: chuỗi nghiệm thu, cô lập tenant, khách và thương hiệu ở API và ở SQL thô, audit, cổng khởi động. Lần chạy đầu trên SQLite đỏ ở bước thu thập (chưa có module); SQLite đạt ở lần thứ {FIXES['sqlite_runs']} sau {FIXES['test_fixes_sqlite']} lỗi của phép thử (một danh sách đọc được là rỗng chứ không phải {C['refused'][1]}; phép thử gộp cả lần duyệt hợp lệ của người liên hệ vào phần bị từ chối; từ điển tham số làm đối chứng nhầm bản ghi; dấu thời gian cùng giây làm trigger im lặng). "
          f"Trên lab lần đầu đỏ {LAB_RUNS[0]['failed']} phép thử: cột `kind` rộng {C['kind_width_before']} ký tự nhận không đủ giá trị `statement` ({C['kind_longest']} ký tự), trả lỗi {C['server_error']} mà SQLite không bắt; tệp migration được sửa trước khi commit, dòng đó gỡ khỏi lab rồi cài lại bằng công cụ migrate, fingerprint được ghi lại trước. Lần hai đỏ {LAB_RUNS[1]['failed']} phép thử vì {FIXES['test_fixes_lab']} lời chờ của phép thử âm ở SQL thô (một lần duyệt hợp lệ của người liên hệ bị chờ là từ chối; họ bị tính là scope khác), lần ba đạt. "
          f"Tắt ghi audit trong bộ nhớ (không đổi tệp trên đĩa; cây `{AUD['sqlite']['tree']}` với {AUD['sqlite']['uncommitted']} tệp chưa commit): phép thử audit đỏ, {AUD['sqlite']['failed']} biến thể lỗi ở SQLite và {AUD['lab']['failed']} trên lab. "
          f"Bỏ bộ lọc theo khách của ứng dụng trong bộ nhớ: phép thử âm đỏ ở SQLite (người liên hệ của khách khác đọc được brief), trên lab vẫn xanh vì chính sách dòng giữ ({HELD_BY}), ghi «lớp khác giữ». "
          f"Phép thử kiểm kê mã định danh chạy riêng: đạt; route lập brief ghim với `brand_id` và `client_id` và có phép quét. Không làm trong lượt này: giao diện với hành trình duyệt, hai tài liệu của module, phần đóng; không chạy: bộ PostgreSQL đầy đủ. "
          f"| `{SHEET_COMMIT}` (phiếu), `{MODULE}` (mã, phép thử, fingerprint); phần ghi sổ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: giao diện của module PR & Influence với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím, rồi rà sáu tiêu chí và đóng hạng mục |")
c.decision(f"| {DAY['day']} | Trong sandbox của MKT-14 (AD-09) người duyệt một mục là người liên hệ của khách của brief; lần duyệt gọi số bản và digest, chỉ nhận cho bản hiện tại; nhân viên không tự duyệt được | Tín hiệu nghiệm thu: «Duyệt quyền hình ảnh, claim và phát ngôn KOL trước khi bàn giao»; vai của điều phối là «chốt quyền hình ảnh và phát ngôn» rồi «brand duyệt» | Cho nhân viên nội bộ duyệt thay (mất ranh giới người làm và người duyệt); duyệt cả bản cũ (duyệt hết hiệu lực khi nội dung đổi) | Tenant không có người liên hệ của khách thì chưa có ai duyệt | Vòng tự động; chủ dự án quyết ai duyệt ở tenant in-house |")
c.decision(f"| {DAY['day']} | Một mục của brief có các bản đánh số; sửa một mục ghi bản mới, lần duyệt của bản trước vẫn ghi lại nhưng hết tính; nội dung không đổi trả {C['refused'][3]} | Một lần duyệt phải nói rõ duyệt nội dung nào; digest của bản cho phép so khớp ở cả ứng dụng và chính sách dòng | Lưu trạng thái «đã duyệt» trên mục (phải nhớ xóa khi nội dung đổi, dễ sai) | Người đọc «đã duyệt» của bản cũ là duyệt cho nội dung mới | Vòng tự động |")
c.decision(f"| {DAY['day']} | Lượt «bàn giao» của brief chỉ là một lượt chuyển trạng thái: nhận khi brief còn nháp, có ít nhất một mục và mọi mục được duyệt ở bản hiện tại; sau đó brief không đổi; trigger giữ ở cả hai nhánh | Tín hiệu nghiệm thu dừng ở «trước khi bàn giao»; đường bàn giao bản giao và đường điều phối thật thuộc hạng mục riêng | Nối vào đường bàn giao thật trong lượt này (đụng `app/delivery.py` và hành vi của mọi tenant) | Người đọc «đã bàn giao» của brief thành bản giao thật đã đi | Vòng tự động |")
c.decision(f"| {DAY['day']} | Bỏ bộ lọc theo khách của ứng dụng trong bộ nhớ: phép thử âm đỏ ở SQLite, vẫn xanh trên lab vì chính sách dòng của PostgreSQL từ chối (phép đọc qua `fetch` không còn lọc theo khách vẫn không thấy dòng) | Hai lớp giữ cùng một ranh giới; SQLite không có chính sách dòng nên ứng dụng phải giữ ở đó | Bỏ bộ lọc của ứng dụng vì cơ sở dữ liệu đã giữ (SQLite mất ranh giới) | Một đột biến còn xanh trên PostgreSQL dễ bị đọc là phép thử yếu; tệp vết cho thấy lớp nào giữ | Vòng tự động |")
c.decision(f"| {DAY['day']} | Tệp migration của dòng mới được sửa trước lần commit đầu tiên và cài lại trong lab bằng một script chỉ gỡ đúng bốn bảng, ba hàm và bảng phiên bản của dòng đó | Cột `kind` rộng {C['kind_width_before']} ký tự nhận không đủ giá trị `statement`; dòng chưa commit, chưa phát hành, chỉ có dữ liệu thử của chính lượt | Thêm một migration thứ hai chỉ để nới một cột (lịch sử giả cho một dòng chưa từng được commit); `reset` của lab (đổ cả dữ liệu và đổi bí mật của lab) | Lần sau cần gỡ một dòng đã commit thì phải qua migration đánh số, không qua script gỡ | Vòng tự động |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']}. "
          f"Bốn tệp `tests/test_influence.py`, `tests/test_billing.py`, `tests/test_commercial.py` và `tests/test_support_desk.py` trên PostgreSQL lab: {LAB['passed']} đạt ({d(LAB['seconds'])} s); ba hành trình Chromium `tests/browser_billing.py`, `tests/browser_commercial.py` và `tests/browser_support_desk.py`: {BROWSER['passed']} đạt ({d(BROWSER['seconds'])} s). "
          f"Đột biến trong bộ nhớ: tắt ghi audit, phép thử audit đỏ ({AUD['sqlite']['failed']} lỗi và {AUD['sqlite']['skipped']} bỏ qua ở SQLite, {AUD['lab']['failed']} lỗi trên lab); bỏ bộ lọc theo khách của ứng dụng, phép thử âm đỏ ở SQLite ({SCOPE['sqlite']['failed']} lỗi) và vẫn xanh trên lab nhờ chính sách dòng (biến thể PostgreSQL báo «còn xanh»; {HELD['held_http']} lỗi HTTP). Ruff trên bốn thư mục đạt. Fingerprint runtime `{FP['fp_short']}` ghi ở lượt {FP_AT}, {FP['fingerprints']} fingerprint |")
c.lesson(f"Trước khi lên lab, soát độ rộng của mọi cột varchar theo giá trị dài nhất thực tế: lượt {N['run']} cột `kind varchar({C['kind_width_before']})` của mục brief nhận `statement` ({C['kind_longest']} ký tự); SQLite không bắt, PostgreSQL trả lỗi {C['server_error']} ở đúng phép thử nghiệm thu. Dòng migration chưa commit thì sửa tệp rồi cài lại dòng đó trong lab bằng script chỉ gỡ đúng các đối tượng của dòng; đã commit rồi thì phải qua migration đánh số.")
c.lesson(f"Trong phép thử âm ở SQL thô, đừng ghi «người của scope khác» bao cả người của scope đó: lượt {N['run']} phép thử chờ người liên hệ của chính khách bị từ chối ở SQL thô trong khi chính sách dòng nhận đúng lần duyệt đó, và phép thử đếm số dòng của họ bằng không. Liệt kê từng (người, câu lệnh, lý do bị từ chối); lần duyệt hợp lệ của người liên hệ là phần đối chứng.")
c.lesson(f"Đột biến tắt bộ lọc theo khách của ứng dụng: đỏ ở SQLite, còn xanh trên lab vì chính sách dòng giữ (lượt {N['run']}: {HELD['held_http']} lỗi HTTP, {S404} chỗ trả {C404} và {S403} chỗ trả {C403}). Một đột biến còn xanh trên PostgreSQL nghĩa là lớp khác giữ: ghi «lớp khác giữ» kèm tệp vết, không sửa phép thử cho đỏ.")
c.lesson(f"Ghép hai từ điển tham số bằng `raw | values` khi `values` chứa lại cùng các khóa (`b`, `i`) với giá trị cũ: câu lệnh ghi vào bản ghi cũ, câu lệnh kế nhắm bản ghi mới rồi bị từ chối, và phần đối chứng đổ lỗi oan cho trigger (lượt {N['run']}, nhánh SQLite). Từ điển dùng chung chỉ chứa các khóa mới; khóa chọn bản ghi ghép ở bước cuối. Ở SQLite `CURRENT_TIMESTAMP` chỉ đúng đến giây: một câu UPDATE đặt lại đúng giá trị vừa ghi trong cùng giây không làm điều kiện WHEN của trigger đúng.")
c.lesson(f"Chạy đột biến trên lab phải có `AMC_TEST_PG=1`: lượt {N['run']} hai lần chạy đầu chỉ nạp môi trường của lab mà quên biến này nên nhánh PostgreSQL bị bỏ qua (một lỗi, một bỏ qua); hai log đó đổi tên thành «attempt1» và giữ lại, chạy lại với biến đặt đúng.")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh), "a dict repr leaked into a new line"
# The library does not count the cells of a decision, risk or measurement row: a "|" typed inside a cell would break the table.
for line in fresh:
    if line.startswith(f"| {DAY['day']} | ") and "`" in line:
        assert line.count(" | ") == 5, ("a decision row must have six cells", line[:90])
    if line.startswith("| MKT-14 ở sandbox (AD-09"):
        assert line.count(" | ") == 3, ("a risk row must have four cells", line[:90])
    if line.startswith("| Bộ mặc định, cây "):
        assert line.count(" | ") == 1, ("a measurement row must have two cells", line[:90])
    if line.startswith(f"| {LOCK_DAY}, {started} đến {AT} | AD-09 |"):
        assert line.count(" | ") == 5, ("the journal row must have six cells", line[:90])
print(c.write())
FACTS = {"run": N["run"], "prefix": PREFIX, "day": DAY["day"], "at": AT, "started": started, "lock_day": LOCK_DAY, "item": "AD-09", "brief_at": BRIEF_AT,
         "commits": {"sheet": SHEET_COMMIT, "module": MODULE, "prev": PREV, "records": "after this script"},
         "default": {"collected": N["collected"], "passed": N["passed"], "skipped": N["skipped"], "failed": N["failed"], "subtests": N["subtests"], "seconds": D["seconds"]},
         "floor_before": {"collected": N["old_collected"], "passed": N["old_passed"], "skipped": N["old_skipped"], "subtests": N["old_subtests"]},
         "lab": {"passed": LAB["passed"], "seconds": LAB["seconds"], "files": 4}, "browser": {"passed": BROWSER["passed"], "seconds": BROWSER["seconds"]},
         "mutation": MUT["mutation"], "held": HELD, "sqlite_runs": A["sqlite_runs"], "lab_runs": A["lab_runs"], "fixes": FIXES, "exit_codes": EXITS,
         "code": {key: C[key] for key in ("tests", "api_tests", "events", "event_names", "operations", "tables", "policies", "triggers", "guards", "pinned", "kinds", "kind_width", "kind_width_before", "kind_longest")},
         "fingerprint": {"short": FP["fp_short"], "count": FP["fingerprints"], "at": FP_AT, "first_at": FP_FIRST}, "migrate": MIGF, "lab_facts": LF,
         "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1], "items": [len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]],
         "growth": GROWN, "lengths": after, "sheet_growth_max": max(GROWN.values())}
if not DRY:
    (W / "evidence" / "AD-09" / f"closing-facts-{N['run']}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("facts written")
