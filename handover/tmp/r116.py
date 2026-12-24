"""Run 116 (AD-59b, item AD-59): the closing script of a CODE RUN — part one of AD-59 (assumed prices, the invoicing and tax-rate
migration `002_invoicing.sql` with versions `[1, 2]`, the six routes of `app/billing_invoicing.py`, the SQLite mirrors and guards,
the new test file) is committed on its own before this script runs, on top of the sheet amendment commit of this run. The sheet of
AD-59 grows (fields 5, 10, 11, 14, 15), its section 7 row gains the code, the runtime fingerprint row of the ledger and the
fingerprint table of archive part D get the new fingerprint; the floor rows get the new floor ONLY when the default suite has
finished (mode `--suite-running`: the floor rows stay, the journal, the measurement and the checkpoint say that the suite is still
running and that run 117 records its result before any other code); counters, schedule, «Lượt trước», «Hạng mục đang làm»,
«Việc kế», «Kế tiếp» and the checkpoint are updated; the archive gains the journal row, the measurements and one lesson; no
decision row. Every number is read by command from Git, the files or the logs of the run (prefix `AD-59b`).
Usage: r116.py <repo> <W> [--dry] [--suite-running]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
RUNNING = "--suite-running" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, ITEM = "AD-59b", "462654e", "AD-59"
RELEASE = "AD-59a-release.log"
FILES = ["app/billing_invoicing.py", "app/billing_models.py", "app/main.py", "migrations/apply.py", "migrations/billing/002_invoicing.sql",
         "migrations/billing_contract.py", "migrations/registry-runtime.lock.json", "tests/test_billing.py", "tests/test_billing_invoicing.py"]
c = Closing(repo, W, DRY, "r116")
AT = c.clock()["at"]
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]  # the write may fall on the day after the lock
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        unit = "lăm" if value % 10 == 5 else units[value % 10]
        return "mười" + ("" if value == 10 else " " + unit)
    if value < 100:
        unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
        return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)
    hundreds, rest = divmod(value, 100)
    head = ("một" if hundreds == 1 else units[hundreds]) + " trăm"
    return head if rest == 0 else (head + " lẻ " + units[rest] if rest < 10 else head + " " + words(rest))


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


# --- facts: Git (item commit on top of the sheet commit on top of 462654e) -----------------------------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 116 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part one:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> 462654e"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})  # run_close keys the commits by their short hash

# --- the lock, the release of run 115, the gap, the model, the automation ------------------------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]  # the run is labelled by its lock start (the write may fall on the next day)
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log(RELEASE)).group(1))["prev_release"]


def stamp_of(day, hhmmss):
    y, m, d = map(int, day.split("-"))
    return datetime(y, m, d, *map(int, hhmmss.split(":")))


# The lock of this run may be taken on the day after the previous release (run 115 released at 23:15 on 15/12/2026), so the gap
# is measured between two dates: the day of the previous release is the day its journal-like row «Lượt trước» names.
PREVROW = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", c.rows[c._line("| Lượt trước |")])
assert PREVROW and PREVROW.group(3) == PREV_RELEASE[:5], PREVROW and PREVROW.groups()
GAP = c.fact(gap=int((stamp_of(LOCKFULL.group(2), LOCKFULL.group(3)) - stamp_of(PREVROW.group(1), PREV_RELEASE)).total_seconds() // 60))["gap"]
assert 0 <= GAP <= 600, GAP
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")["calls"]
assert CALLS["before"] == CALLS["after"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation.log")
EN, STATUS = APPF["app"]["enabled"], APPF["app"]["status"]
AUTOSTAT = (W / "logs" / f"{PREFIX}-automation.log").stat()
CHECKED = APPF["app"]["checked"]
CHECKED_DAY = c.fact(checked_day=datetime.fromtimestamp(AUTOSTAT.st_mtime).strftime("%d/%m/%Y"))["checked_day"]

# --- the fingerprint: the check and the append of `auto_runtime_lock.py`, and the lock file of the committed tree --------------------
CHECKLOG, APPENDLOG = c.log(f"{PREFIX}-fp-check.out"), c.log(f"{PREFIX}-fp-append.out")
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", APPENDLOG).group(1)
assert FPFULL in CHECKLOG, "the check and the append name the same fingerprint"
assert re.search(r"^RESULT: ", CHECKLOG, re.M) and re.search(r"^RESULT: ", APPENDLOG, re.M), "both tool runs print a RESULT line"
assert "REFUSED" not in CHECKLOG and "REFUSED" not in APPENDLOG, (CHECKLOG[-200:], APPENDLOG[-200:])
PY = c.fact(python=re.search(r"python                     : (\S+)", CHECKLOG).group(1))["python"]
FP = FPFULL[:12]
APPSTAT = (W / "logs" / f"{PREFIX}-fp-append.out").stat()
APPEND = c.fact(appended=datetime.fromtimestamp(APPSTAT.st_mtime).strftime("%H:%M"))["appended"]
APPEND_DAY = c.fact(append_day=datetime.fromtimestamp(APPSTAT.st_mtime).strftime("%d/%m/%Y"))["append_day"]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64, "the appended fingerprint is the newest key of the lock file"
fp_row = c.rows[c._line("| Fingerprint runtime |")]
OLDFPCOUNT = int(re.search(r"(\d+) fingerprint trong tệp khóa", fp_row).group(1))
# A first record whose draft the lab refused (run 109 had the same): the draft is the key before the newest one.
DRAFTLOG = W / "logs" / f"{PREFIX}-fp-append-1.out"
if DRAFTLOG.exists():
    FPD = re.search(r"recorded ([0-9a-f]{64}) for", DRAFTLOG.read_text(encoding="utf-8")).group(1)
    assert KEYS[-2] == FPD and FPD != FPFULL and FPCOUNT == OLDFPCOUNT + 2, "the draft fingerprint is the key before the newest"
    RED1, RED2 = c.pytest_log(f"{PREFIX}-lab-0-red.log")["pytest"], c.pytest_log(f"{PREFIX}-lab-1-2-red.log")["pytest"]
    RED1F, RED2F = (int(re.search(r"(\d+) failed", R["line"]).group(1)) for R in (RED1, RED2))
    REIN = c.log(f"{PREFIX}-lab-reinstall.log")
    REINROWS = {t: int(re.search(rf"into {t}, removed with it: (\d+)", REIN).group(1)) for t in ("billing_tax_rates", "billing_invoices", "billing_invoice_lines")}
    assert "billing versions now: [(1,)]" in REIN, REIN[-200:]
    APPEND1 = c.fact(appended_first=datetime.fromtimestamp(DRAFTLOG.stat().st_mtime).strftime("%H:%M"))["appended_first"]
    c.fact(fp_draft=FPD[:12], red1_failed=RED1F, red1_passed=RED1["passed"], red2_failed=RED2F, red2_passed=RED2["passed"], rein_rows=list(REINROWS.values()),
           draft_no=FPCOUNT - 1, red_total=sum(REINROWS.values()), sqlstates=[55000, 42501])
    RED_TOTAL = sum(REINROWS.values())
    c.fact(red1_seconds=float(RED1["seconds"]), red2_seconds=float(RED2["seconds"]))
    assert RED1["exit"] != 0 and RED2["exit"] != 0 and RED1F > RED2F > 0, (RED1["line"], RED2["line"])
    c.trusted.update(m.group(0) for m in re.finditer(r"\d+", FPD))
else:
    assert FPCOUNT == OLDFPCOUNT + 1, (FPCOUNT, OLDFPCOUNT)
    FPD = None
c.trusted.update(m.group(0) for m in re.finditer(r"\d+", FPFULL))
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, old_fpcount=OLDFPCOUNT)
FPOLDHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) (sau khi [^;]*?), (\d+) fingerprint trong tệp khóa; ", fp_row)
assert FPOLDHEAD and FPOLDHEAD.group(1) != FP and FPOLDHEAD.group(5) == str(OLDFPCOUNT), FPOLDHEAD and FPOLDHEAD.groups()

# --- the code of part one: the routes, the contract, the migration, the models, the tests -------------------------------------------
ROUTER = (repo / "app/billing_invoicing.py").read_text(encoding="utf-8")
ROUTES_READ = len(re.findall(r"@router\.get\(", ROUTER))
ROUTES_WRITE = len(re.findall(r"@router\.(?:post|put|patch|delete)\(", ROUTER))
assert (ROUTES_READ, ROUTES_WRITE) == (3, 3), (ROUTES_READ, ROUTES_WRITE)
for path in ("/tax-rates", "/invoices", "/invoices/{invoice_id}", "/invoices/{invoice_id}/issue", "/invoices/{invoice_id}/void"):
    assert path in ROUTER, path
CONTRACT = (repo / "migrations/billing_contract.py").read_text(encoding="utf-8")
VERSIONS = re.findall(r"\[(?:\d(?:, )?)+\]", CONTRACT)
assert VERSIONS == ["[1, 2]"] and ") == [1, 2]" in CONTRACT, VERSIONS
SQL = (repo / "migrations/billing/002_invoicing.sql").read_text(encoding="utf-8")
TABLES = sum(1 for line in SQL.split("\n") if line.startswith("CREATE TABLE"))
RLS = sum(1 for line in SQL.split("\n") if "ENABLE ROW LEVEL SECURITY" in line)
POLICIES = sum(1 for line in SQL.split("\n") if line.startswith("CREATE POLICY"))
FUNCS_PG = sum(1 for line in SQL.split("\n") if line.startswith("CREATE FUNCTION"))
SQL_LINES = SQL.split("\n")
# the header of a function may wrap, so the SECURITY DEFINER clause stands on one of the two lines after «CREATE FUNCTION»
DEFINERS = sum(1 for i, line in enumerate(SQL_LINES) if line.startswith("CREATE FUNCTION")
               and any("SECURITY DEFINER" in SQL_LINES[j] for j in (i + 1, i + 2) if j < len(SQL_LINES)))
TRIGGERS_PG = sum(1 for line in SQL.split("\n") if line.startswith("CREATE TRIGGER"))
assert TABLES == 3 and RLS == 3 and DEFINERS == 4, (TABLES, RLS, DEFINERS)
for table in ("billing_tax_rates", "billing_invoices", "billing_invoice_lines"):
    assert f"CREATE TABLE public.{table}" in SQL, table
PRICES = [199000, 799000, 2990000]
assert all(str(price) in SQL for price in PRICES) and "INSERT INTO amc_acl.billing_versions VALUES (2);" in SQL, "the prices and the version row are seeded by the migration"
DIFF = git(repo, "diff", f"{SHEET_COMMIT}..{CODEFULL}", "--", "app/billing_models.py")
CLASSES = len(re.findall(r"^\+class ", DIFF, re.M))
assert CLASSES == 3, CLASSES
for name in ("BillingTaxRate", "BillingInvoice", "BillingInvoiceLine"):
    assert f"+class {name}" in DIFF, name
GUARDS_NEW = len(re.findall(r"^\+.*CREATE TRIGGER IF NOT EXISTS", DIFF, re.M))
assert GUARDS_NEW >= 3, GUARDS_NEW
TESTFILE = (repo / "tests/test_billing_invoicing.py").read_text(encoding="utf-8")
FUNCS = len(re.findall(r"^def (test_\w+)", TESTFILE, re.M))
assert FUNCS >= 1, FUNCS
c.fact(prices=PRICES, migration_no="002", versions=[1, 2], routes_read=ROUTES_READ, routes_write=ROUTES_WRITE, classes=CLASSES,
       tables=TABLES, rls=RLS, policies=POLICIES, functions=FUNCS_PG, triggers_pg=TRIGGERS_PG, guards_new=GUARDS_NEW, funcs=FUNCS)

# --- the targeted suites on both branches, the migrate of the lab, ruff ---------------------------------------------------------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
assert FIRST_SQL.startswith("tree ") and " uncommitted=" in FIRST_SQL and "| AD-59 part one, targeted tests on SQLite, AMC_TEST_PG unset, started " in FIRST_SQL, FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith("tree ") and " uncommitted=" in FIRST_LAB and "| AD-59 part one, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started " in FIRST_LAB, FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log")["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (SV, LV)  # the lab arm runs what SQLite skips
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log"), "the lab is migrated after the fingerprint"
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))
# --- the read-back of the lab after the migrate: metadata only, by r116_labversions.py (the SQLite arm can show none of it) ------
RB = c.log(f"{PREFIX}-lab-versions.log")
RB_FORCED = sum(1 for line in RB.split("\n") if "row security enabled True, forced True" in line)
RB_DEF = sum(1 for line in RB.split("\n") if "security definer True" in line)
assert RB_FORCED == TABLES and RB_DEF == DEFINERS and "billing versions: [(1,), (2,)]" in RB, (RB_FORCED, RB_DEF, RB[-300:])
c.fact(rb_forced=RB_FORCED, rb_definer=RB_DEF)

# --- the default suite: finished (a new floor) or still running (the floor rows stay) -------------------------------------------------
DEFLOG = f"{PREFIX}-default-1.log"
if not RUNNING:
    DEFTXT = c.log(DEFLOG)
    assert DEFTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), DEFTXT.split("\n")[0]
    A = c.pytest_log(DEFLOG, tree=CODE)["pytest"]
    assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"], A  # the suite finished with 0 failures
    FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
    DEFSTAT = (W / "logs" / DEFLOG).stat()
    SUITE_AT = c.fact(suite_at=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%H:%M"))["suite_at"]
    SUITE_DAY = c.fact(suite_day=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%d/%m/%Y"))["suite_day"]  # may be the day after the lock
    LOCKDT = datetime(*map(int, LOCKDAY.split("-")), *map(int, LOCKFULL.group(3).split(":")))
    assert DEFSTAT.st_mtime >= LOCKDT.timestamp(), "the default suite ended after the lock was taken"
    c.fact(default_seconds=A["seconds"].replace(".", ","))
    k = c._line("| Sàn test |")
    HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
    assert HEADM and HEADM.group(3) == "4161326" and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
    OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
    assert OLDFLOOR == [1238, 761, 477, 43], OLDFLOOR
    assert FLOOR[1] >= OLDFLOOR[1], (FLOOR, OLDFLOOR)  # 0 failures (exit above), at least the floor's passed count
    GROWTH = c.fact(growth=[FLOOR[1] - OLDFLOOR[1], FLOOR[2] - OLDFLOOR[2]])["growth"]
    assert FLOOR[0] == OLDFLOOR[0] + GROWTH[0] + GROWTH[1] and GROWTH[0] > 0 and FLOOR[3] == OLDFLOOR[3], (FLOOR, OLDFLOOR, GROWTH)  # every new item is a pass or a skip, subtests unchanged
else:
    RUNNING_LOG = c.log(DEFLOG)
    assert RUNNING_LOG.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), RUNNING_LOG.split("\n")[0]
    assert not re.search(r"pytest exit=", RUNNING_LOG), "the suite must not have finished in this mode"
    STARTED = c.fact(started=re.search(r"started (\d\d:\d\d:\d\d)", RUNNING_LOG.split("\n")[0]).group(1))["started"]
    y_, m_, d_ = re.search(r"on (\d{4})-(\d\d)-(\d\d)", RUNNING_LOG.split("\n")[0]).groups()
    STARTED_DAY = c.fact(started_day=f"{d_}/{m_}/{y_}")["started_day"]
    c.fact(zero=0)
MODE = c.fact(mode="running" if RUNNING else "finished")["mode"]
NEXT = c.fact(next_run=116 + 1)["next_run"]

# --- counters, schedule, items ---------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [115, 113, 2, 27, 0, 16], values
RUN = values[0] + 1
assert RUN == 116, RUN
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [116, 114, 2, 27, 1, 17], NEW_COUNTERS
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ 14; review gần nhất ở đầu lượt 23:15 ngày 15/12/2026", review_note
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("14", "15", "123"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131", ra32 and ra32.groups()
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before)["tally_delta"]
assert TALLY_DELTA == 0 and values[3] == folded_before, (len(tally_lines), folded_before)
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tb = {}
for r in items:
    key = r.rstrip().split("|")[-2].strip()
    tb[key] = tb.get(key, 0) + 1
DONE = tb["DONE"]
assert (len(items), DONE, tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"]) == (62, 25, 33, 1, 3), (len(items), tb)
c.items(len(items), DONE)
assert words(116) == "một trăm mười sáu" and words(114) == "một trăm mười bốn" and words(28) == "hai mươi tám", (words(116), words(114), words(28))
from run_close import words_to_number  # noqa: E402
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)
ORDINAL = words_to_number(ACTIVE.group(7)) if ACTIVE else None
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=ORDINAL + 1)["ordinal_before"], ORDINAL + 1
assert words(ORD_BEFORE) == ACTIVE.group(7) and ORD_AFTER == 28, (ACTIVE.group(7), ORD_AFTER)
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED})"),
        (ACTIVE.group(0), f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
NEW_LICH = c.rows[c._line("| Lịch |")]
assert f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and "lượt thứ hai mươi tám liên tiếp" in NEW_LICH, NEW_LICH[:400]

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow ---------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
assert "GET /tax-rates" in ROW8 and "POST /tax-rates" in ROW8, "the sheet amendment of this run names the two tax-rate routes"
SHEETWRITE = f"Bàn giao từ lượt {RUN} trước khi viết mã: trường 8 có đủ đường của phần một (thêm hai đường của tỷ lệ thuế)"
assert SHEETWRITE[:40] in next(r for r in c.rows[start:end] if r.startswith("| 15. ")), "the amendment of field 15 is committed before the code"
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit mã phần một; cha là commit bổ sung phiếu, ông là `{PREV}` ghi sổ của lượt 115; "
        f"fingerprint runtime `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} ({FPCOUNT} trong tệp khóa), lab chạy dòng thanh toán ở mức 2). "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo."))
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, `{CODE}`): mỗi kỳ một hóa đơn nháp với một dòng giá của kỳ (liệt kê hai lần không tạo thêm); phát hành gán số tăng dần, ghi tên và tỷ lệ hiệu lực cùng ba tổng; "
        f"tỷ lệ thêm sau không sửa hóa đơn đã phát hành; vô hiệu có lý do; nháp và bản đã vô hiệu không phát được; phiên bản cũ bị từ chối, không ghi gì. "
        f"Khóa yêu cầu của tỷ lệ thuế: cùng khóa cùng nội dung không ghi lần hai, khác nội dung hay dữ liệu sai bị từ chối. "
        f"Người của tenant khác và người liên hệ của khách nhận 404 ở API và SQL thô; mỗi ghi của nhân viên một sự kiện audit; cổng khởi động đòi `[1, 2]`; tiền là số nguyên. "
        f"Chưa làm: trang phần một, đột biến nhánh `except`, phần hai và phần ba.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: tệp mới `tests/test_billing_invoicing.py` với {FUNCS} hàm phép thử (chạy kèm `tests/test_billing.py` và `tests/test_body_identifier_inventory.py`): SQLite {SV['passed']} đạt, {SV['skipped']} bỏ qua; "
        f"PostgreSQL lab (`AMC_TEST_PG=1`) {LV['passed']} đạt. " + (f"Số bỏ qua của bộ SQLite tăng thêm {GROWTH[1]} vì các phép thử mới có nhánh PostgreSQL chỉ chạy trên lab (bỏ qua khi thiếu `AMC_TEST_PG`). " if not RUNNING else "")
        + f"Ruff đạt; đột biến nhánh `except` của các đường mới chưa đo (việc kế)." + ("" if not RUNNING else f" Bộ mặc định chưa xong lúc ghi sổ; lượt {NEXT} ghi số đo của nó."))
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59b-*` (không kể tệp chứa token); công cụ `$W/tmp/r116.py`, `$W/tmp/r116_messages.py`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Mã phần một của lượt {RUN} ở `{CODE}` (migration `002_invoicing.sql` nâng dòng thanh toán lên `[1, 2]`, sáu đường hóa đơn và tỷ lệ thuế trong `app/billing_invoicing.py`, {FUNCS} hàm phép thử; fingerprint `{FP}`). "
        f"Lượt {NEXT} vẽ trang phần một `#/billing` (mục «Hóa đơn») với bước mới trong `tests/browser_billing.py`, rồi đo đột biến nhánh `except` của các đường mới nếu chưa đo, rồi phần hai (`003_balance.sql`) và phần ba (`004_payments.sql`) theo phiếu.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN  # the caps of review 12: 700 and 500 characters a run
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN

# --- section 7: the row of AD-59 gains the code ------------------------------------------------------------------------------------------
TAIL59 = "quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(TAIL59)
c.swap(f"| {ITEM} |", TAIL59, f"quyết định thiết kế ở lưu trữ phần B; phần một có mã ở `{CODE}` (lượt {AT} ngày {WDAY}: SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, migration `[1, 2]`, ruff đạt); "
        f"còn trang phần một `#/billing`, đột biến nhánh `except`, phần hai và phần ba | IN_PROGRESS |")

DRAFT_JOURNAL = ""
if FPD:
    DRAFT_JOURNAL = (f"Fingerprint ghi hai lần và lab migrate hai lần: nhánh lab bắt lỗi bản nháp `{FPD[:12]}` (ghi lúc {APPEND1}) ở hàm `invoice_open_draft` — biến cục bộ `id` và `number` trùng tên cột nên PostgreSQL trả 500 ({RED1F} lỗi, {RED1['passed']} đạt); "
                    f"gỡ các đối tượng nháp của đúng phiên bản 2 khỏi lab bằng `$W/tmp/r116_reinstall.py` ({RED_TOTAL} dòng thử đã ghi qua bản nháp bị xóa cùng nó), sửa, ghi `{FP}` rồi migrate lại; "
                    f"lần hai còn {RED2F} lỗi vì hai phép thử mong sai mã trạng thái và cổng khởi động đổi hai dòng phiên bản về cùng một số (sửa phép thử, không sửa luật); lần ba {LV['passed']} đạt. ")

# --- archive: the fingerprint table (part D), the journal row, the measurements, one lesson ----------------------------------------------
di = c._table("| Lần | Commit | Interpreter | Fingerprint | Lý do |", lambda s: s == "|---|---|---|---|---|")
assert c.arows[di + 2].startswith(f"| {OLDFPCOUNT} | trước `aa8953a`"), c.arows[di + 2][:60]
FPREASON = "AD-59: mã phần một (bảng tỷ lệ thuế của tenant chỉ thêm, hóa đơn từng kỳ với số tăng dần và phát hành/vô hiệu có lý do, giá giả định của ba gói) của `migrations/billing/002_invoicing.sql`"
FPROWS = [f"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | {PY} | `{FPFULL}` | {FPREASON}; bản ghi lần hai sau khi lab bắt lỗi bản nháp |"]
if FPD:
    FPROWS.append(f"| {FPCOUNT - 1} | bản nháp của mã phần một trước khi vào lab (`{FPD[:12]}`; lab bắt lỗi ở hàm `invoice_open_draft` — biến cục bộ trùng tên cột — nên các đối tượng nháp của phiên bản 2 được gỡ khỏi lab bằng `$W/tmp/r116_reinstall.py`, rồi ghi fingerprint lần hai và migrate lần hai) | {PY} | `{FPD}` | {FPREASON} |")
c.arows[di + 2:di + 2] = FPROWS
SUITE_TXT_FIN = (f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); "
                 f"sàn mới (thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, do tệp phép thử mới).") if not RUNNING else ""
SUITE_TXT_RUN = f"Bộ mặc định trên cây sạch `{CODE}` khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác." if RUNNING else ""
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Mã phần một của AD-59 (`{CODE}`): migration `002_invoicing.sql` của dòng thanh toán lên phiên bản 2 ({TABLES} bảng mới: tỷ lệ thuế của tenant chỉ thêm, hóa đơn từng kỳ với một nháp cho một kỳ, số tăng dần, phát hành ghi tỷ lệ hiệu lực cùng ba tổng, vô hiệu có lý do, dòng giá chỉ thêm; chính sách dòng, {FUNCS_PG} hàm PostgreSQL ({DEFINERS} hàm `SECURITY DEFINER`) và {TRIGGERS_PG} trigger; giá giả định {PRICES[0]}, {PRICES[1]}, {PRICES[2]} của ba gói; hợp đồng `[1, 2]`), sáu đường hóa đơn và tỷ lệ thuế trong `app/billing_invoicing.py`, mirror SQLite với {GUARDS_NEW} trigger mới trong GUARDS, {FUNCS} hàm phép thử mới. "
    f"Trước khi viết mã, phiếu được bổ sung ở trường 8 và trường 15 (hai đường tỷ lệ thuế; commit `{SHEET}` ở đầu lượt này). Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi lúc {APPEND} ({FPCOUNT} trong tệp khóa) rồi migrate lab. "
    + (DRAFT_JOURNAL if FPD else "")
    + (SUITE_TXT_FIN if not RUNNING else SUITE_TXT_RUN)
    + f" Không gọi mô hình. "
    f"| `{SHEET}` (bổ sung phiếu trước mã) và `{CODE}` (chín tệp: mã, migration, hợp đồng, bản ghi khóa runtime, bộ áp dụng migration, hai tệp phép thử) và commit sổ của lượt này | `$W/logs/AD-59b-*` (không kể tệp chứa token) | Lượt {NEXT}: trang phần một `#/billing` với bước hành trình, đột biến nhánh `except`, rồi phần hai" + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
c.measure(f"| Mục tiêu AD-59 phần một (`tests/test_billing_invoicing.py`, `tests/test_billing.py`, `tests/test_body_identifier_inventory.py`), SQLite rồi PostgreSQL lab, cây chưa commit lúc chạy được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab; lab đọc lại sau migrate (chỉ siêu dữ liệu): ba bảng mới bật và ép chính sách dòng, bốn hàm `SECURITY DEFINER`, phiên bản dòng thanh toán `[1, 2]` |")
if FPD:
    c.measure(f"| Nhánh lab của mục tiêu AD-59 phần một, hai lần đỏ trước lần xanh (cây chưa commit lúc chạy, được commit ở `{CODE}`) | "
              f"Lần một ({RED1['seconds'].replace('.', ',')} s): {RED1F} lỗi, {RED1['passed']} đạt — hàm `invoice_open_draft` của migration có biến cục bộ `id` và `number` trùng tên cột (PostgreSQL báo cột mơ hồ); gỡ các đối tượng nháp của phiên bản 2 khỏi lab (`$W/tmp/r116_reinstall.py`, {RED_TOTAL} dòng thử bị xóa cùng nó), ghi fingerprint lần hai, migrate lần hai. "
              f"Lần hai ({RED2['seconds'].replace('.', ',')} s): {RED2F} lỗi, {RED2['passed']} đạt — hai phép thử mong sai mã (55000 so với 42501 ở một câu SQL thô; cổng khởi động đổi hai dòng phiên bản về cùng một số); sửa phép thử, không sửa luật. Lần ba: {LV['passed']} đạt |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của chín tệp hạng mục), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới (các phép thử mới có nhánh PostgreSQL chỉ chạy trên lab, bỏ qua khi thiếu `AMC_TEST_PG`); sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]} |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của chín tệp hạng mục), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")

# --- the ledger: counters, schedule, fingerprint, floors (finished only), previous run, rows, checkpoint ----------------------------------
c.counters(*NEW_COUNTERS, review_note)
if not RUNNING:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (mã phần một của AD-59: `app/billing_invoicing.py`, `app/billing_models.py`, `app/main.py`, `migrations/billing/002_invoicing.sql`, `migrations/apply.py`, `migrations/billing_contract.py`, `migrations/registry-runtime.lock.json`, `tests/test_billing_invoicing.py`, `tests/test_billing.py`, fingerprint runtime `{FP}`): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {GROWTH[0]} đạt và {GROWTH[1]} bỏ qua, đều do tệp phép thử mới (các phép thử mới có nhánh PostgreSQL chỉ chạy trên lab, bỏ qua khi thiếu `AMC_TEST_PG`); sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEAD = f"Mặc định {OLDFLOOR[0]} phép thử trên SQLite: {OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {OLDFLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {HEADM.group(1)} ngày {HEADM.group(2)}, cây `{HEADM.group(3)}`, sàn không đổi số; "
    assert kt.count(KHEAD) == 1, kt[:400]
    c.swap("| Kiểm thử |", KHEAD, f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, sàn mới sau khi thêm hóa đơn và tỷ lệ thuế; lượt {HEADM.group(1)} ngày {HEADM.group(2)}, cây `{HEADM.group(3)}`, sàn không đổi số; ")
fp = c.rows[c._line("| Fingerprint runtime |")]
c.swap("| Fingerprint runtime |", FPOLDHEAD.group(0), f"fingerprint mới nhất `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} sau khi thêm mã phần một của AD-59 (bảng tỷ lệ thuế và hóa đơn từng kỳ của tenant, giá giả định của ba gói: `app/billing_invoicing.py`, `app/billing_models.py`, `app/main.py`, `migrations/billing/002_invoicing.sql`, `migrations/billing_contract.py`), {FPCOUNT} fingerprint trong tệp khóa; "
       + (f"trước đó fingerprint nháp `{FPD[:12]}` ghi ở lượt {APPEND1} ngày {APPEND_DAY} cho bản nháp trước khi vào lab (bị lab bắt lỗi; các đối tượng nháp của phiên bản 2 gỡ khỏi lab bằng `$W/tmp/r116_reinstall.py`); " if FPD else "")
       + f"trước đó fingerprint `{FPOLDHEAD.group(1)}` ghi ở lượt {FPOLDHEAD.group(2)} ngày {FPOLDHEAD.group(3)} {FPOLDHEAD.group(4)}, {OLDFPCOUNT} fingerprint trong tệp khóa lúc đó; ")
# --- the three agents of this run (their usage files are copied by the main session the moment each one finishes) ---------------------
def agent(name):
    meta = json.loads((W / "tmp" / name).read_text(encoding="utf-8"))
    assert meta["status"] == "completed", (name, meta["status"])
    return meta


READER, CODER, RECORDER = agent("r116-agent-meta.json"), agent("r116-code-agent-meta.json"), agent("r116-records-agent-meta.json")
AG = c.fact(read_lines=len((W / "tmp" / "r116-ledger-w.txt").read_text(encoding="utf-8").splitlines()), reader=READER["totalTokens"], reader_tools=READER["totalToolUseCount"],
             coder=CODER["totalTokens"], coder_tools=CODER["totalToolUseCount"], recorder=RECORDER["totalTokens"], recorder_tools=RECORDER["totalToolUseCount"],
             review_longest=78, review_runs=[109, 113], remarks=6, repaired=3, kept=3, closed_briefs=10)
assert AG["read_lines"] == 501 and AG["remarks"] == AG["repaired"] + AG["kept"], AG
AGENTS_TEXT = (f"Sổ đọc trọn bởi một tác tử chỉ đọc ({AG['read_lines']} dòng bọc; {AG['reader']} token và {AG['reader_tools']} lần dùng công cụ); "
               f"mã phần một và script ghi sổ do hai tác tử viết trên bản sao, không phải trong repo thật ({AG['coder']} token và {AG['coder_tools']} lần dùng công cụ cho mã; "
               f"{AG['recorder']} token và {AG['recorder_tools']} lần dùng công cụ cho script ghi sổ); phiên chính đọc diff, yêu cầu sáu sửa ở migration và route rồi mới chép các tệp vào repo thật. "
               f"{AG['remarks']} nhận xét của bản đọc kiểm bằng lệnh: {AG['repaired']} đúng và sửa ở lượt này (các câu đứng hai lần trong khối checkpoint, một câu cũ của mục 9 về M3, câu «dài nhất {AG['review_longest']} (lượt {AG['review_runs'][0]})» của review 14 "
               f"thiếu việc lượt {AG['review_runs'][1]} cùng giữ {AG['review_longest']} phút: dòng đính chính ở lưu trữ); {AG['kept']} đã biết hoặc thuộc kết quả đã khóa nên không sửa (cách gọi «{AG['closed_briefs']} brief đóng băng» trong phiếu đã đóng của AD-34, "
               f"AD-52 ghi `OPEN` trong khi chờ chủ dự án, dòng rủi ro của route gán việc ở mục 11). ")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần một của AD-59 (`{CODE}`): migration `002_invoicing.sql` lên `[1, 2]` ({TABLES} bảng mới, {POLICIES} chính sách dòng, {FUNCS_PG} hàm PostgreSQL ({DEFINERS} hàm `SECURITY DEFINER`), {TRIGGERS_PG} trigger; giá giả định {PRICES[0]}, {PRICES[1]}, {PRICES[2]}), sáu đường hóa đơn và tỷ lệ thuế, mirror SQLite với {GUARDS_NEW} trigger mới trong GUARDS, {FUNCS} hàm phép thử mới; mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa). "
    + (f"Lab bắt lỗi bản nháp `{FPD[:12]}` của migration: ghi fingerprint và migrate lab hai lần, nhánh lab xanh ở lần chạy thứ ba (xem nhật ký). " if FPD else "")
    + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), sàn mới. " if not RUNNING else f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
    + f"Phiếu được bổ sung trước mã ({AT} ngày {WDAY}): hai đường tỷ lệ thuế vào trường 8. " + AGENTS_TEXT + f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
c.replace(HD, (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): phần một có mã ở `{CODE}` từ lượt {AT} ngày {WDAY} (migration `002_invoicing.sql` nâng dòng thanh toán lên `[1, 2]`, {TABLES} bảng mới với chính sách dòng và trigger, sáu đường hóa đơn và tỷ lệ thuế trong `app/billing_invoicing.py`, {GUARDS_NEW} trigger SQLite mới trong GUARDS, {FUNCS} hàm phép thử mới; mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}`). "
    f"Phiếu bổ sung trước mã ở lượt {AT} ngày {WDAY}: trường 8 có hai đường tỷ lệ thuế. Việc kế: lượt {NEXT} lấy khóa bằng mã `{ITEM}` và vẽ trang phần một `#/billing` (mục «Hóa đơn») với bước hành trình. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng). Phần hai và phần ba chưa viết mã; hai việc chờ chủ dự án (bảng điều khiển `/operator/*`, nối cổng cấp việc vào đường điều phối thật); quyết định thiết kế ở lưu trữ phần B |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = "`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026, 8 quyết định ở lưu trữ phần B;"
PLAN = re.search(r"Việc kế: lượt 116 lấy khóa bằng mã `AD-59` và viết mã phần một .*?`\$W/tmp/r77\.py` cho lượt viết mã của một hạng mục đã mở\);", vk)
MODELS109 = "`$W/tmp/r109.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới (sàn mới, fingerprint mới, không có dòng quyết định), "
assert vk.count(OPEN59) == 1 and PLAN and vk.count(MODELS109) == 1, (vk.count(OPEN59), bool(PLAN), vk.count(MODELS109))
c.swap(VK, OPEN59, f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt {AT} ngày {WDAY}), 8 quyết định ở lưu trữ phần B;")
c.swap(VK, PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` và vẽ trang phần một `#/billing` (mục «Hóa đơn» cho chủ tenant, `viewer` đọc được) với bước hành trình mới trong `tests/browser_billing.py`, rồi đo đột biến nhánh `except` của các đường mới, rồi phần hai theo phiếu (phần một có mã ở `{CODE}` từ lượt {AT} ngày {WDAY}; "
                         f"mẫu `$W/tmp/r78.py` cho lượt chỉ giao diện của một hạng mục đã mở, `$W/tmp/r116.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới);")
c.swap(VK, MODELS109, f"`$W/tmp/r116.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới (sàn mới, fingerprint mới, không có dòng quyết định), " + MODELS109)
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): mã phần một của AD-59 (`{CODE}`): migration `002_invoicing.sql` `[1, 2]`, sáu đường hóa đơn và tỷ lệ thuế, {FUNCS} hàm phép thử mới (SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt), ruff đạt, fingerprint `{FP}`"
       + (f", bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua), sàn mới" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
# The checkpoint paragraph is composed in this one contiguous block and nowhere else (the reviewer's r116_fixes.py hooks in after it).
# The standing clauses that appear twice in the row are left as they are here: deduping them is r116_fixes.py's job, not this script's.
PRIO = re.search(r"Việc ưu tiên: lượt 116 lấy khóa bằng mã `AD-59` .*?lưu trữ phần E\)\.", cp)
BEGIN = re.search(r"Bắt đầu bằng: phiếu `AD-59` ở mục 8 .*?\$W/tmp/r92\.py` \(mã phần một của AD-60: phép thử cháy trước, migration, fingerprint\)\.", cp)
LISTEND = "sửa dòng cũ cần chủ dự án cho phép sửa một dòng đã commit của lưu trữ)."
LICHCP = f"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi"
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
assert PRIO and BEGIN and cp.count(LISTEND) == 1 and cp.count(LICHCP) == 1 and cp.count(AUTOCHECK) == 1, (bool(PRIO), bool(BEGIN), cp.count(LISTEND), cp.count(LICHCP), cp.count(AUTOCHECK))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một có mã ở `{CODE}` từ lượt {AT} ngày {WDAY}: migration `002_invoicing.sql` `[1, 2]`, sáu đường hóa đơn và tỷ lệ thuế trong `app/billing_invoicing.py`, {FUNCS} hàm phép thử mới) và vẽ trang phần một `#/billing` (mục «Hóa đơn» cho chủ tenant, `viewer` đọc được, `editor` không có thao tác) với bước hành trình mới trong `tests/browser_billing.py`, rồi đo đột biến nhánh `except` của các đường mới, rồi phần hai và phần ba theo phiếu"
                        + (RUNNING_NOTE if RUNNING else "")
                        + f"; bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chỉ mở khi chủ dự án quyết (các câu hỏi giữ nguyên ở dòng «Chờ chủ dự án»). `AD-60` đóng ở mức L3 trong lab ở lượt 114 (22:21 ngày 15/12/2026; phiếu, kết quả và thách thức phản biện ở lưu trữ phần E)."),
        (LISTEND, LISTEND + f" Lượt {RUN} bổ sung hai đường tỷ lệ thuế vào trường 8 của phiếu trước khi viết mã, và viết mã phần một ở `{CODE}`. Lượt {RUN} cũng viết một lần các câu đứng hai lần trong khối checkpoint (bỏ số mồ côi của «Quy tắc giữ nguyên»), sửa câu «Sau M2: M3» của mục 9 theo hai dòng ngay dưới nó và ghi dòng đính chính review 8 lần thứ 14 (lượt 113 cùng giữ khóa 78 phút với lượt 109; xem đầu bảng nhật ký)."),
        (LICHCP, f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        ("của thanh toán ở mức 1", "của thanh toán ở mức 2"),  # the migrate of this run brings the billing line of the lab to version 2
        (BEGIN.group(0), f"Bắt đầu bằng: phiếu `AD-59` ở mục 8 (trường 8: các đường của phần một kể cả hai đường tỷ lệ thuế; trường 10: kết quả của phần một), quyết định thiết kế ở lưu trữ phần B, mã phần một ở `{CODE}`: `app/billing_invoicing.py`, `app/billing_models.py`, `app/main.py`, `migrations/billing/002_invoicing.sql`, `migrations/apply.py`, `migrations/billing_contract.py`, `tests/test_billing_invoicing.py`, `tests/test_billing.py`, "
                         f"`$W/tmp/r78.py` (lượt chỉ giao diện của một hạng mục đã mở), `$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in c.rows[c._line(CP)]
c.lesson(f"Một migration cho hai nhánh: SQLite không đọc tệp migration, nên mirror trong `app/billing_models.py` phải giữ đúng các bất biến mà trigger PostgreSQL giữ (tỷ lệ thuế và dòng giá không sửa được, hóa đơn chỉ đi nháp → phát → vô hiệu, một nháp cho một kỳ) — GUARDS thêm trigger cho từng bảng mới theo đúng thứ tự của migration; "
         f"khi khóa yêu cầu nhận lại cùng nội dung thì cả hai nhánh không ghi lần hai, và bảng `billing_versions` của hợp đồng nhận phiên bản mới trước khi migrate lab. Lượt {RUN}.")
# --- the three repairs the full read of the ledger asked for (tmp/r116-ledger-read.txt), after the checkpoint is composed -----------
import r116_fixes  # noqa: E402  (from <W>/tmp: the copy of the workspace in a rehearsal)

FIXES = r116_fixes.dedupe_checkpoint(c)
r116_fixes.repair_m3(c)
r116_fixes.erratum_review14(c, W / "evidence" / "AD-60" / "review14-facts.json", datetime.now().strftime("%Y-%m-%d"), AT)
FACTS = {"run": RUN, "at": AT, "day": DAY, "draft": ({"fp": FPD[:12], "full": FPD, "red1": [RED1F, RED1["passed"]], "red2": [RED2F, RED2["passed"]], "rows": REINROWS, "appended_first": APPEND1} if FPD else None), "fixes": FIXES, "agents": AG, "readback": {"forced": RB_FORCED, "definer": RB_DEF}, "item": ITEM, "kind": "code of part one (migration 002_invoicing.sql v2, models, six routes, tests)", "mode": MODE,
         "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(FILES), "lock": LOCKFULL.group(0), "lock_day": LOCKDAY,
         "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
         "items": {"total": len(items), "done": DONE, "tally": tb}, "routes": {"read": ROUTES_READ, "write": ROUTES_WRITE}, "migration": {"tables": TABLES, "rls": RLS, "policies": POLICIES, "functions": FUNCS_PG, "triggers": TRIGGERS_PG},
         "classes": CLASSES, "guards_new": GUARDS_NEW, "funcs": FUNCS, "versions": [1, 2], "prices": PRICES,
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"]},
         "fingerprint": {"fp": FP, "full": FPFULL, "count": FPCOUNT, "old_count": OLDFPCOUNT, "python": PY, "appended": APPEND},
         "next_run": NEXT, "next_review_run": int(sched.group(5)), "next_r32": int(ra32.group(4)), "grown": GROWN,
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"], "suite_at": SUITE_AT, "old_floor": OLDFLOOR} if not RUNNING else {"started": STARTED, "state": "still running at write time; run 117 records the result before any other code"})}
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
