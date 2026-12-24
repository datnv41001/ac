"""Run 117 (AD-59c, item AD-59): the closing script of a PAGE RUN — the page of part one of AD-59, the «Hóa đơn» section of
`#/billing` (assumed prices beside each plan via the two new answer fields of `GET /plans` in `app/billing.py`, tax rates,
invoices per period with lines, «Phát hành» on a draft, «Vô hiệu» with a reason), with the new Chromium journey in
`tests/browser_billing.py`. Two commits exist before this script: the sheet amendment (fields 8 and 11, before the page) and the
item commit (six files + the runtime lock record). The floor KEEPS its numbers (1253/769/484/43: no default-suite test is added);
the runtime fingerprint gains ONE record (number 219: `app/billing.py` is in its scope, `app/static` and the tests are not);
there is NO migration (the lab keeps the billing line at level 2 and `migrate` ends «Migrations and releases are current.»).
AD-59 stays IN_PROGRESS (the mutations of the `except` branches, part two and part three are still owed).
Counters, schedule, «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp», the fingerprint row, the floor rows (finished only),
the checkpoint, the sheet (fields 5, 10, 11, 14, 15), the section 7 row, the journal row of archive part A, the fingerprint row of
part D, three measurement rows and one lesson are updated. Every number is read by command from Git, the files or the logs of the
run (prefix `AD-59c`).
Usage: r117.py <repo> <W> [--dry] [--suite-running]"""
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

PREFIX, PREV, ITEM = "AD-59c", "a41a73b", "AD-59"
RELEASE = "AD-59b-release.log"
FILES = ["app/billing.py", "app/static/billing-desk.js", "app/static/billing-desk.css", "app/static/index.html",
         "migrations/registry-runtime.lock.json", "tests/browser_billing.py", "tests/test_billing_invoicing.py"]
c = Closing(repo, W, DRY, "r117")
AT = c.clock()["at"]
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]  # the write may fall on the day after the lock
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
FIXES = []  # the counted repairs of the full read of the ledger of this run (R1-R3) and the risk-row update (R4); printed and written to the facts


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


def verdict(name):
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log; None where the line names none."""
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


# --- facts: Git (item commit on top of the sheet commit on top of a41a73b) ------------------------------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
# the sheet was amended and committed BEFORE the code: its rows name the time of that commit, not the time of this write
SHEET_STAMP = git(repo, "show", "-s", "--format=%ci", SHEET_COMMIT).strip()
SHEET_AT = c.fact(sheet_at=SHEET_STAMP[11:16])["sheet_at"]
SHEET_DAY = datetime.strptime(SHEET_STAMP[8:10] + "/" + SHEET_STAMP[5:7] + "/" + SHEET_STAMP[0:4], "%d/%m/%Y").strftime("%d/%m/%Y")
assert git(repo, "show", "-s", "--format=%ct", SHEET_COMMIT) < git(repo, "show", "-s", "--format=%ct", CODEFULL), "the sheet commit must be older than the item commit"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 117 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part one page:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> a41a73b"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})  # run_close keys the commits by their short hash

# --- the lock, the release of run 116, the gap, the model, the automation ---------------------------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]  # the run is labelled by its lock start (the write may fall on the next day)
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log(RELEASE)).group(1))["prev_release"]


def stamp_of(day, hhmmss):
    y, m, d = map(int, day.split("-"))
    return datetime(y, m, d, *map(int, hhmmss.split(":")))


# The lock of this run may be taken on the day after the previous release (run 116 released at 00:30:49 on 16/12/2026), so the gap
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

# --- the fingerprint: one record of this run (no draft), read from the append and from the committed lock file ------------------------
CHECKLOG, APPENDLOG = c.log(f"{PREFIX}-fp-check.out"), c.log(f"{PREFIX}-fp-append.out")
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", APPENDLOG).group(1)
assert FPFULL in CHECKLOG, "the check and the append name the same fingerprint"
assert re.search(r"^RESULT: ", CHECKLOG, re.M) and re.search(r"^RESULT: ", APPENDLOG, re.M), "both tool runs print a RESULT line"
assert "REFUSED" not in CHECKLOG and "REFUSED" not in APPENDLOG, (CHECKLOG[-200:], APPENDLOG[-200:])
PYVER = c.fact(python=re.search(r"python                     : (\S+)", CHECKLOG).group(1))["python"]
FP = FPFULL[:12]
APPSTAT = (W / "logs" / f"{PREFIX}-fp-append.out").stat()
APPEND = c.fact(appended=datetime.fromtimestamp(APPSTAT.st_mtime).strftime("%H:%M"))["appended"]
APPEND_DAY = c.fact(append_day=datetime.fromtimestamp(APPSTAT.st_mtime).strftime("%d/%m/%Y"))["append_day"]
assert not (W / "logs" / f"{PREFIX}-fp-append-1.out").exists(), "this run records the fingerprint exactly once"
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64, "the appended fingerprint is the newest key of the lock file"
fp_row = c.rows[c._line("| Fingerprint runtime |")]
OLDFPCOUNT = int(re.search(r"(\d+) fingerprint trong tệp khóa", fp_row).group(1))
assert FPCOUNT == OLDFPCOUNT + 1, (FPCOUNT, OLDFPCOUNT)
c.trusted.update(m.group(0) for m in re.finditer(r"\d+", FPFULL))
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, old_fpcount=OLDFPCOUNT)
FPOLDHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) (sau khi [^;]*?), (\d+) fingerprint trong tệp khóa; ", fp_row)
assert FPOLDHEAD and FPOLDHEAD.group(1) != FP and FPOLDHEAD.group(5) == str(OLDFPCOUNT), FPOLDHEAD and FPOLDHEAD.groups()

# --- the page of part one: the answer fields, the section, the journey file ------------------------------------------------------------
BILL = (repo / "app/billing.py").read_text(encoding="utf-8")
PRICES = [199000, 799000, 2990000]
assert '"price_minor": plan.price_minor' in BILL and '"price_kind": plan.price_kind' in BILL, "list_plans returns exactly the two new answer fields, read from the plan"
assert all(str(price) not in BILL for price in PRICES), "the prices stay seeded by the migration, not typed in the route"
DESK = (repo / "app/static/billing-desk.js").read_text(encoding="utf-8")
PAGEF = c.fact(hoa_don=DESK.count("Hóa đơn"), price_label=DESK.count("giá giả định của sandbox"),
               issue_label=DESK.count("Phát hành"), void_label=DESK.count("Vô hiệu"))
assert PAGEF["hoa_don"] >= 1 and PAGEF["price_label"] >= 1 and PAGEF["issue_label"] >= 1 and PAGEF["void_label"] >= 1, PAGEF
JOURNEYF = (repo / "tests/browser_billing.py").read_text(encoding="utf-8")
FUNCS_J = len(re.findall(r"^def (test_\w+)", JOURNEYF, re.M))
assert FUNCS_J == 2, FUNCS_J  # the journey of AD-08 and the new journey of the invoices
for key in ("rate_to_list_ms", "issue_to_list_ms", "stale_issue_to_list_ms", "void_to_list_ms", "browser-observations-invoices.json"):
    assert key in JOURNEYF, key
c.fact(journeys=FUNCS_J)

# --- the journeys: red on the old page, then green with the timings of the two observation files ---------------------------------------
RED = verdict(f"{PREFIX}-journey-red.log")
J = c.pytest_log(f"{PREFIX}-journey-1.log")["pytest"]
assert J["exit"] == 0 and J["passed"] == 2 and "failed" not in J["line"] and "error" not in J["line"], J
assert c.log(f"{PREFIX}-journey-1.log").split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | browser journey tests/browser_billing.py (two journeys), AMC_TEST_PG unset, started ")
assert int(RED[0]) >= 1, RED  # the new journey is red on the old page (its AD-08 neighbour may or may not be named in the same line)
RED_S = c.fact(red_seconds=RED[4].replace(".", ","))["red_seconds"]
J_S = c.fact(journey_seconds=J["seconds"].replace(".", ","))["journey_seconds"]
CLONEJ = json.loads((W / "tmp" / "r117-journey-clone.json").read_text(encoding="utf-8"))  # the runs of the journey on the scratch clone BEFORE the lock (main session)
assert set(CLONEJ) >= {"red", "green"} and CLONEJ["red"] >= 1 and CLONEJ["green"] >= 1, CLONEJ
TESTRED = int(CLONEJ.get("new_page_red_runs", 0))  # red runs with the NEW page on the clone before the green one (both sides)
TESTRED_T = int(CLONEJ.get("new_page_red_test_side", 0))  # of them, faults of the TEST file
TESTRED_P = int(CLONEJ.get("new_page_red_page_side", 0))  # of them, faults of the PAGE (how a date is written)
assert TESTRED == TESTRED_T + TESTRED_P, (TESTRED, TESTRED_T, TESTRED_P)
c.fact(test_side_red_attempts_with_new_page=TESTRED, test_side_red_test_file=TESTRED_T, test_side_red_page=TESTRED_P)
SCREENS = W / "evidence" / "AD-59" / "screens-117"
OBS_INV = json.loads((SCREENS / "browser-observations-invoices.json").read_text(encoding="utf-8"))
TIM = c.fact(rate_ms=OBS_INV["steps"]["rate_to_list_ms"], issue_ms=OBS_INV["steps"]["issue_to_list_ms"],
             stale_issue_ms=OBS_INV["steps"]["stale_issue_to_list_ms"], void_ms=OBS_INV["steps"]["void_to_list_ms"])
OBS_OLD = json.loads((SCREENS / "browser-observations.json").read_text(encoding="utf-8"))
OLDSTEPS = c.fact(old_steps=len(OBS_OLD["steps"]), **{f"old_{k}": v for k, v in OBS_OLD["steps"].items()})["old_steps"]
c.fact(readings_old=OBS_OLD.get("readings", {}))
RD = OBS_INV.get("readings", [])
if isinstance(RD, dict):
    READS = sorted(RD)
    READN = sum(RD.values()) if all(isinstance(v, int) for v in RD.values()) else len(RD)
    assert {"rated", "issued", "read"} <= set(READS), READS  # the audit readings of the new journey (voided may join)
else:  # a list of readings (one entry per contrast reading of the approachability audit)
    READS, READN = sorted({str(row.get("stage")) for row in RD}), len(RD)  # a list: one entry per reading, named by its stage
assert {"rated", "issued", "read"} <= set(READS), READS  # whatever the shape, the stages of the new journey are named
c.fact(reads=READS, readn=READN)
BROWSER = c.fact(browser=OBS_INV.get("browser") or OBS_OLD.get("browser") or "")["browser"]
PICS_ALL = len(list(SCREENS.glob("*.png")))
PICS_NEW = len(list(SCREENS.glob("invoices-*.png")))
PICS = c.fact(pictures=PICS_ALL, pictures_new=PICS_NEW)["pictures"]

# --- the targeted suites on both branches, the migrate of the lab (no migration), ruff --------------------------------------------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
assert FIRST_SQL.startswith("tree ") and " uncommitted=" in FIRST_SQL and "| AD-59 part one page, targeted tests on SQLite, AMC_TEST_PG unset, started " in FIRST_SQL, FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith("tree ") and " uncommitted=" in FIRST_LAB and "| AD-59 part one page, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started " in FIRST_LAB, FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log")["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (SV, LV)  # the lab arm runs what SQLite skips
MIGLOG = c.log(f"{PREFIX}-lab-migrate.log")
assert "Migrations and releases are current." in MIGLOG, "the lab is migrated after the fingerprint; no migration to apply"
assert APPSTAT.st_mtime < (W / "logs" / f"{PREFIX}-lab-migrate.log").stat().st_mtime, "the fingerprint is recorded before the migrate"
COMMITTED = c.log(f"{PREFIX}-fp-check-committed.out")
assert "RESULT: APPROVED" in COMMITTED and FPFULL in COMMITTED, "the committed tree carries the recorded fingerprint"
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))

# --- the default suite: finished (the floor head moves, the numbers stay) or still running (the floor rows stay) -------------------------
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
    assert HEADM and HEADM.group(3) == "b9b207c" and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
    OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
    assert OLDFLOOR == [1253, 769, 484, 43], OLDFLOOR
    assert FLOOR == OLDFLOOR, (FLOOR, OLDFLOOR)  # the page adds no default-suite test: every number stays
else:
    RUNNING_LOG = c.log(DEFLOG)
    assert RUNNING_LOG.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), RUNNING_LOG.split("\n")[0]
    assert not re.search(r"pytest exit=", RUNNING_LOG), "the suite must not have finished in this mode"
    STARTED = c.fact(started=re.search(r"started (\d\d:\d\d:\d\d)", RUNNING_LOG.split("\n")[0]).group(1))["started"]
    y_, m_, d_ = re.search(r"on (\d{4})-(\d\d)-(\d\d)", RUNNING_LOG.split("\n")[0]).groups()
    STARTED_DAY = c.fact(started_day=f"{d_}/{m_}/{y_}")["started_day"]
    c.fact(zero=0)
MODE = c.fact(mode="running" if RUNNING else "finished")["mode"]

# --- counters, schedule, items ---------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [116, 114, 2, 27, 1, 17], values
RUN = values[0] + 1
assert RUN == 117, RUN
NEXT = c.fact(next_run=RUN + 1)["next_run"]  # the run after this one
assert NEXT == 118, NEXT
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [117, 115, 2, 27, 2, 18], NEW_COUNTERS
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
assert words(117) == "một trăm mười bảy" and words(115) == "một trăm mười lăm" and words(29) == "hai mươi chín", (words(117), words(115), words(29))
from run_close import words_to_number  # noqa: E402
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)
ORDINAL = words_to_number(ACTIVE.group(7)) if ACTIVE else None
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=ORDINAL + 1)["ordinal_before"], ORDINAL + 1
assert words(ORD_BEFORE) == ACTIVE.group(7) and ORD_AFTER == 29, (ACTIVE.group(7), ORD_AFTER)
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
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and "lượt thứ hai mươi chín liên tiếp" in NEW_LICH, NEW_LICH[:400]

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow; the caps of review 12 count the whole run ---------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "cho trang của phần một" in ROW8 and "GET /plans" in ROW8, "the sheet amendment of this run stands in field 8"
assert "Lượt 117:" in ROW11, "the sheet amendment of this run stands in field 11"
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
PRE_GROWN = c.fact(pre_code_growth={n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in ("8", "11")})["pre_code_growth"]
c.fact(px=[1440, 820, 390], refused404=404)
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit trang phần một; cha là commit bổ sung phiếu, ông là `{PREV}` ghi sổ của lượt 116; "
        f"fingerprint runtime `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} ({FPCOUNT} trong tệp khóa), lab vẫn chạy dòng thanh toán ở mức 2 — lượt này không có migration). "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo."))
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, trang phần một ở `{CODE}`): trang `#/billing` ghi giá giả định cạnh mỗi gói và có mục «Hóa đơn»: chủ tenant thêm tỷ lệ thuế, phát hành hóa đơn nháp (tên và tỷ lệ thuế cùng ba tổng hiện ra), "
        f"vô hiệu hóa đơn đã phát hành có lý do; trang mở từ trước bị từ chối và đọc lại; người xem chỉ đọc, `editor` không có mục, người liên hệ của khách nhận 404 ở API; "
        f"hành trình Chromium xanh ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím. Chưa làm: đo đột biến nhánh `except`, phần hai và phần ba.")
FIELD11_REC = "Ruff đạt; hai nhánh xanh."
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59c-*` (không kể tệp chứa token); ảnh và số đo ở `$W/evidence/AD-59/screens-117/`; công cụ `$W/tmp/r117.py`, `$W/tmp/r117_messages.py`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: trang phần một ở `{CODE}` (mục «Hóa đơn» của `#/billing`, hành trình ở `tests/browser_billing.py`); lượt {NEXT} đo đột biến nhánh `except` của bốn đường ghi của phần một trên lab rồi ghi hành trình nghiệm thu cố định của phần một vào trường 10 và lưu trữ phần B, "
        f"rồi phần hai (`003_balance.sql`), rồi phần ba (`004_payments.sql`).")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500 and max(TOTAL.values()) <= 900, (TOTAL, GROWN)  # the caps of review 12 count the whole run
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN

# --- section 7: the row of AD-59 names the page ------------------------------------------------------------------------------------------
OLD_TAIL = "còn trang phần một `#/billing`, đột biến nhánh `except`, phần hai và phần ba | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"trang phần một `#/billing` ở `{CODE}` (lượt {AT} ngày {WDAY}: mục «Hóa đơn» với giá giả định cạnh mỗi gói, hành trình Chromium hai hành trình đạt; "
        f"SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, ruff đạt); còn đột biến nhánh `except`, phần hai và phần ba | IN_PROGRESS |")
# R4: the OPEN risk row of the browser journey gains what run 117 observed; the row stays open («chưa sửa gốc»).
c.fact(refused409=409)
RISKROW = "| Hành trình `tests/browser_billing.py` bước 4: "
assert c.rows[c._line(RISKROW)].rstrip().endswith("đạt; chưa sửa |")
c.pipe(RISKROW, f"Lượt {RUN}: trang `#/billing` có thêm mục «Hóa đơn» và hành trình thứ hai trong tệp; tệp chạy xanh trên cây `{CODE}` dưới khóa (hai phép thử, {J_S} giây) "
                f"và bước «trang mở từ trước» của cả hai hành trình bị máy chủ trả 409 như thiết kế; chạy riêng trên bản sao trước khóa: đỏ trên trang cũ {CLONEJ['red']} lần, "
                f"xanh {CLONEJ['green']} lần"
                + (f"; với trang mới trên bản sao {TESTRED} lần chạy đỏ nữa trước lần xanh cả tệp ({TESTRED_T} ở phía phép thử: số tiền gõ tay, nhãn tra không phải chuỗi con của nhãn, thứ tự danh sách do máy chủ quyết; {TESTRED_P} ở phía trang: cách ghi ngày)" if TESTRED else "")
                + "; chưa sửa gốc")
FIXES.append("R4 section 11 risk row of the browser journey: the green run under the lock and the clone runs appended; the row stays open («chưa sửa gốc»)")

# --- archive: the fingerprint table (part D), the journal row, the measurements, one lesson ------------------------------------------------
di = c._table("| Lần | Commit | Interpreter | Fingerprint | Lý do |", lambda s: s == "|---|---|---|---|---|")
assert c.arows[di + 2].startswith(f"| {OLDFPCOUNT} | trước `b9b207c`"), c.arows[di + 2][:60]
FPREASON = "AD-59: trang phần một (mục «Hóa đơn» của `#/billing`; `GET /plans` trả thêm giá giả định `price_minor` và `price_kind`) của `app/billing.py`; tệp dưới `app/static` và các tệp phép thử không nằm trong fingerprint"
c.arows[di + 2:di + 2] = [f"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | {PYVER} | `{FPFULL}` | {FPREASON} |"]
SUITE_TXT_FIN = (f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); sàn không đổi số.") if not RUNNING else ""
SUITE_TXT_RUN = f"Bộ mặc định trên cây sạch `{CODE}` khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác." if RUNNING else ""
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Trang phần một `#/billing` của AD-59 (`{CODE}`; phiếu bổ sung trường 8 và trường 11 trước mã ở `{SHEET}`): mục «Hóa đơn» cho chủ tenant — giá giả định của sandbox ghi cạnh mỗi gói (`GET /plans` trả thêm `price_minor`, `price_kind` trong `app/billing.py`), danh sách tỷ lệ thuế với mẫu thêm, hóa đơn theo kỳ với dòng giá, «Phát hành» trên hóa đơn nháp (tên và tỷ lệ hiệu lực cùng ba tổng hiện ra), «Vô hiệu» có lý do trên hóa đơn đã phát hành; trang mở từ trước bị từ chối và đọc lại; `viewer` chỉ đọc, `editor` không có mục, người liên hệ của khách nhận 404. "
    f"Hành trình Chromium mới ở `tests/browser_billing.py`: đỏ trên trang cũ ({RED[0]} lỗi), với trang mới trên bản sao {TESTRED} lần chạy đỏ nữa ({TESTRED_T} ở phía phép thử, {TESTRED_P} ở phía trang) trước lần xanh cả tệp, hai hành trình đạt dưới khóa ({J['passed']} đạt, {J_S} s); bước thêm tỷ lệ đến danh sách {TIM['rate_ms']} ms, phát hành {TIM['issue_ms']} ms, trang cũ bị từ chối {TIM['stale_issue_ms']} ms, vô hiệu {TIM['void_ms']} ms; {READN} lần đọc ({', '.join(READS) if READS else 'kiểm tiếp cận'})" + (f"; Chromium {BROWSER}" if BROWSER else "") + f"; {PICS} ảnh ở `$W/evidence/AD-59/screens-117/` ({PICS_NEW} của hành trình mới); hành trình cũ của AD-08 chạy lại ({OLDSTEPS} bước). "
    f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi lúc {APPEND} ({FPCOUNT} trong tệp khóa) rồi migrate lab — không migration mới, dòng thanh toán giữ mức 2. "
    + (SUITE_TXT_FIN if not RUNNING else SUITE_TXT_RUN)
    + f" Không gọi mô hình. "
    f"| `{SHEET}` (bổ sung phiếu trước mã) và `{CODE}` (bảy tệp: một module đáp án, ba tệp giao diện tĩnh, tệp hành trình, một tệp phép thử, bản ghi khóa runtime) và commit sổ của lượt này | `$W/logs/AD-59c-*` (không kể tệp chứa token) | Lượt {NEXT}: đột biến nhánh `except` của bốn đường ghi của phần một trên lab, rồi hành trình nghiệm thu cố định của phần một vào trường 10 và lưu trữ phần B, rồi phần hai" + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
c.measure(f"| Mục tiêu AD-59 phần một (`tests/test_billing_invoicing.py` kiểm thêm giá ở `/plans`, chạy kèm `tests/test_billing.py`), SQLite rồi PostgreSQL lab, cây chưa commit lúc chạy được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab; migrate kết thúc «Migrations and releases are current.» (không migration mới) |")
c.measure(f"| Hành trình Chromium «Hóa đơn» của trang phần một (`tests/browser_billing.py`, hai hành trình; mã trang ở `{CODE}`, đỏ lúc còn trên trang cũ) | đỏ trên trang cũ ({RED[0]} lỗi, {RED_S} s); với trang mới trên bản sao {TESTRED} lần chạy đỏ nữa ({TESTRED_T} ở phía phép thử, {TESTRED_P} ở phía trang) trước lần xanh cả tệp; hai hành trình đạt dưới khóa ({J_S} s); "
          f"bước thêm tỷ lệ đến danh sách {TIM['rate_ms']} ms, phát hành đến danh sách {TIM['issue_ms']} ms, trang mở từ trước bị từ chối {TIM['stale_issue_ms']} ms, vô hiệu đến danh sách {TIM['void_ms']} ms; {READN} lần đọc ({', '.join(READS) if READS else 'kiểm tiếp cận'})" + (f"; Chromium {BROWSER}" if BROWSER else "") + f"; {PICS} ảnh ở `$W/evidence/AD-59/screens-117/` ({PICS_NEW} của hành trình mới); hành trình cũ của AD-08 chạy lại ({OLDSTEPS} bước) |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của bảy tệp hạng mục), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); sàn không đổi số (hai tệp phép thử đổi nhưng số thu thập không đổi) |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của bảy tệp hạng mục), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")

# --- the ledger: counters, schedule, fingerprint, floors (finished only), previous run, rows, checkpoint ----------------------------------
c.counters(*NEW_COUNTERS, review_note)
if not RUNNING:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (trang phần một của AD-59: `app/billing.py`, `app/static/billing-desk.js`, `app/static/billing-desk.css`, `app/static/index.html`, `tests/browser_billing.py` ngoài bộ mặc định, fingerprint runtime `{FP}`): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); sàn không đổi số (trang và hành trình không thêm phép thử nào vào bộ mặc định). " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEAD = f"Mặc định {OLDFLOOR[0]} phép thử trên SQLite: {OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {OLDFLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {HEADM.group(1)} ngày {HEADM.group(2)}, cây `{HEADM.group(3)}`, sàn mới sau khi thêm hóa đơn và tỷ lệ thuế; "
    assert kt.count(KHEAD) == 1, kt[:400]
    c.swap("| Kiểm thử |", KHEAD, f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, sàn không đổi số; lượt {HEADM.group(1)} ngày {HEADM.group(2)}, cây `{HEADM.group(3)}`, sàn mới sau khi thêm hóa đơn và tỷ lệ thuế; ")
fp = c.rows[c._line("| Fingerprint runtime |")]
c.swap("| Fingerprint runtime |", FPOLDHEAD.group(0), f"fingerprint mới nhất `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} sau khi đổi trang phần một của AD-59 (`GET /plans` trả thêm giá giả định cho mục «Hóa đơn»: `app/billing.py`; tệp dưới `app/static` và các tệp phép thử không nằm trong fingerprint), {FPCOUNT} fingerprint trong tệp khóa; "
       + f"trước đó fingerprint `{FPOLDHEAD.group(1)}` ghi ở lượt {FPOLDHEAD.group(2)} ngày {FPOLDHEAD.group(3)} {FPOLDHEAD.group(4)}, {OLDFPCOUNT} fingerprint trong tệp khóa lúc đó; ")

# --- the agents of this run (their usage files appear in <W>/tmp the moment each one finishes; whichever exists is named) --------------
def agent(name):
    path = W / "tmp" / name
    if not path.exists():
        return None
    meta = json.loads(path.read_text(encoding="utf-8"))
    assert meta["status"] == "completed", (name, meta["status"])
    return c.fact(**{name.split("-")[1] + "_tokens": meta["totalTokens"], name.split("-")[1] + "_tools": meta["totalToolUseCount"]})


READER, CODER, RECORDER = agent("r117-agent-meta.json"), agent("r117-code-agent-meta.json"), agent("r117-records-agent-meta.json")
assert READER or CODER or RECORDER, "at least one agent usage file of this run must exist"
AG = c.fact(read_lines=len((W / "tmp" / "r117-ledger-w.txt").read_text(encoding="utf-8").splitlines()) if (W / "tmp" / "r117-ledger-w.txt").exists() else 0)["read_lines"]
AGENTS_TEXT = ""
if READER:
    WRAPPED = f"({AG} dòng bọc; " if AG else "("
    AGENTS_TEXT += f"Sổ đọc trọn bởi một tác tử chỉ đọc {WRAPPED}{READER['agent_tokens']} token và {READER['agent_tools']} lần dùng công cụ); "
if CODER:
    AGENTS_TEXT += f"trang phần một do một tác tử viết trên bản sao, không phải trong repo thật ({CODER['code_tokens']} token và {CODER['code_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += "trang phần một và hành trình Chromium của lượt này do phiên chính viết trên bản sao, không phải trong repo thật; "
if RECORDER:
    AGENTS_TEXT += f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); "
REMARKS = (f"bản đọc trọn nêu chỗ cũ hoặc mâu thuẫn và chỗ diễn đạt; kiểm bằng lệnh: {c.fact(remarks_repaired=3)['remarks_repaired']} đúng và sửa ở lượt này (câu «Chưa có người chấm.» đứng hai lần ở dòng «Chất lượng đầu ra» của mục 12; cụm «không tự tạo lịch mới» đứng hai lần trong khối checkpoint; câu «Việc kế» thiếu «phần ba», viết lại ở bàn giao của lượt này); "
           "chỉ báo, chưa sửa: dòng «Milestone» vẫn ghi «M2 · năng lực AI đang làm» trong khi phần còn lại của M2 chờ chủ dự án; dòng rủi ro của hành trình `browser_billing` ghi người quyết là AD-08 (đã đóng); dòng mục 10 «Thanh toán: PSP, hóa đơn, thuế» đã cũ (mục 10 được bảo vệ). ")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Trang phần một `#/billing` của AD-59 (`{CODE}`): mục «Hóa đơn» cho chủ tenant — giá giả định của sandbox cạnh mỗi gói (`GET /plans` trả thêm `price_minor`, `price_kind`), danh sách tỷ lệ thuế với mẫu thêm, hóa đơn theo kỳ với dòng giá, «Phát hành» cho nháp, «Vô hiệu» có lý do cho hóa đơn đã phát hành; trang mở từ trước bị từ chối và đọc lại; `viewer` chỉ đọc, `editor` không có mục, người liên hệ của khách nhận 404; "
    f"hành trình Chromium mới ở `tests/browser_billing.py`: đỏ trên trang cũ rồi xanh (hai hành trình đạt), số đo bước ở lưu trữ; mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa); migrate lab không cài gì mới (dòng thanh toán giữ mức 2). "
    + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), sàn không đổi số. " if not RUNNING else f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
    + f"Phiếu được bổ sung trước mã ({SHEET_AT} ngày {SHEET_DAY}): trường 8 có trang phần một, trường 11 có hành trình và phép thử giá. " + AGENTS_TEXT + REMARKS + f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
c.replace(HD, (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): phần một có mã ở `b9b207c` từ lượt 00:30 ngày 16/12/2026 (migration `002_invoicing.sql` nâng dòng thanh toán lên `[1, 2]`, 3 bảng mới với chính sách dòng và trigger, sáu đường hóa đơn và tỷ lệ thuế trong `app/billing_invoicing.py`, 7 trigger SQLite mới trong GUARDS, 8 hàm phép thử mới), trang phần một `#/billing` ở `{CODE}` từ lượt {AT} ngày {WDAY} "
    f"(mục «Hóa đơn» cho chủ tenant với giá giả định cạnh mỗi gói từ `GET /plans` (`price_minor`, `price_kind`), tỷ lệ thuế, hóa đơn theo kỳ với dòng giá, «Phát hành», «Vô hiệu» có lý do; hành trình Chromium ở `tests/browser_billing.py` đỏ trên trang cũ rồi xanh; mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}`). "
    f"Phiếu bổ sung trước mã: trường 8 ở lượt 00:30 ngày 16/12/2026 (hai đường tỷ lệ thuế) và trường 8, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (trang phần một). Việc kế: lượt {NEXT} lấy khóa bằng mã `{ITEM}`, đo đột biến nhánh `except` của bốn đường ghi của phần một trên lab rồi ghi hành trình nghiệm thu cố định của phần một vào trường 10 và lưu trữ phần B. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng). "
    f"Phần hai và phần ba chưa viết mã; hai việc chờ chủ dự án (bảng điều khiển `/operator/*`, nối cổng cấp việc vào đường điều phối thật); quyết định thiết kế ở lưu trữ phần B |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = "`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:30 ngày 16/12/2026), 8 quyết định ở lưu trữ phần B;"
PLAN = re.search(r"Việc kế: lượt 117 lấy khóa bằng mã `AD-59` và vẽ trang phần một .*?kèm migration và phiên bản mới\);", vk)
MODELS116 = "`$W/tmp/r116.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới (sàn mới, fingerprint mới, không có dòng quyết định), "
assert vk.count(OPEN59) == 1 and PLAN and vk.count(MODELS116) == 1, (vk.count(OPEN59), bool(PLAN), vk.count(MODELS116))
c.swap(VK, OPEN59, f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:30 ngày 16/12/2026, bổ sung trang phần một ở lượt {SHEET_AT} ngày {SHEET_DAY}), 8 quyết định ở lưu trữ phần B;")
c.swap(VK, PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường ghi của phần một, rồi phần hai và phần ba theo phiếu (phần một có mã ở `b9b207c`, trang ở `{CODE}` từ lượt {AT} ngày {WDAY}; "
                         f"mẫu `$W/tmp/r117.py` cho lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có (mục mới của trang, sàn không đổi số, một fingerprint mới), `$W/tmp/r116.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới);")
c.swap(VK, MODELS116, "`$W/tmp/r117.py` cho lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có (mục mới của trang, sàn không đổi số, một fingerprint mới), " + MODELS116)
FIXES.append("R1 «Việc kế»: the handoff now names the whole remaining order (mutations of the except branches, then part two AND part three)")
# R2 (repair 2): the sentence «Chưa có người chấm.» stood twice in the «Chất lượng đầu ra» row; the first goes, the closing one stays.
R2OLD = "lỗi điển hình là chép câu có sẵn. Chưa có người chấm. Cùng một yêu cầu đã cho tới"
assert c.rows[c._line("| Chất lượng đầu ra |")].count(R2OLD) == 1 and c.rows[c._line("| Chất lượng đầu ra |")].count("Chưa có người chấm.") == 2
c.swap("| Chất lượng đầu ra |", R2OLD, "lỗi điển hình là chép câu có sẵn. Cùng một yêu cầu đã cho tới")
assert c.rows[c._line("| Chất lượng đầu ra |")].count("Chưa có người chấm.") == 1
FIXES.append("R2 «Chất lượng đầu ra»: the first of the two «Chưa có người chấm.» sentences removed; the closing one stays")
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): trang phần một `#/billing` của AD-59 (`{CODE}`): mục «Hóa đơn» với giá giả định cạnh mỗi gói, hành trình Chromium hai hành trình đạt (SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt), ruff đạt, fingerprint `{FP}`"
       + (f", bộ mặc định sàn không đổi số" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 117 lấy khóa bằng mã `AD-59` .*?rồi phần hai và phần ba theo phiếu", cp)
BEGIN = re.search(r"Bắt đầu bằng: phiếu `AD-59` ở mục 8 .*?\$W/tmp/r116\.py` \(lượt viết mã của một phần đã mở kèm migration và phiên bản mới\)\.", cp)
LISTEND = "sửa dòng cũ cần chủ dự án cho phép sửa một dòng đã commit của lưu trữ)."
LICHCP = f"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi"
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
R3OLD = "nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới. Lịch:"
R3NEW = "nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án. Lịch:"
assert PRIO and BEGIN and cp.count(LISTEND) == 1 and cp.count(LICHCP) == 1 and cp.count(AUTOCHECK) == 1 and cp.count(R3OLD) == 1, (bool(PRIO), bool(BEGIN), cp.count(LISTEND), cp.count(LICHCP), cp.count(AUTOCHECK), cp.count(R3OLD))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một có mã ở `b9b207c`, trang phần một `#/billing` ở `{CODE}` từ lượt {AT} ngày {WDAY}: mục «Hóa đơn» với giá giả định cạnh mỗi gói, hành trình ở `tests/browser_billing.py`) "
                        f"và đo đột biến nhánh `except` của bốn đường ghi của phần một trên lab, rồi ghi hành trình nghiệm thu cố định của phần một vào trường 10 và lưu trữ phần B, rồi phần hai và phần ba theo phiếu"
                        + (RUNNING_NOTE if RUNNING else "")),
        (LISTEND, LISTEND + f" Lượt {RUN} bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang, và vẽ trang phần một `#/billing` ở `{CODE}` (mục «Hóa đơn», giá giả định cạnh mỗi gói)."),
        (LICHCP, f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (R3OLD, R3NEW),  # repair 3: «không tự tạo lịch mới» ended two adjacent sentences of the checkpoint; the last one keeps it
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        (BEGIN.group(0), f"Bắt đầu bằng: phiếu `AD-59` ở mục 8 (trường 8: các đường của phần một kể cả hai đường tỷ lệ thuế và trang phần một; trường 10: kết quả của phần một và của trang), quyết định thiết kế ở lưu trữ phần B, mã phần một ở `b9b207c`, trang phần một ở `{CODE}`: "
                         f"`app/billing.py`, `app/static/billing-desk.js`, `app/static/billing-desk.css`, `app/static/index.html`, `tests/browser_billing.py`, `tests/test_billing_invoicing.py`, "
                         f"`$W/tmp/r117.py` (lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có: sàn không đổi số, một fingerprint mới), `$W/tmp/r78.py` (lượt chỉ giao diện của một hạng mục đã mở), `$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in c.rows[c._line(CP)]
FIXES.append("R3 checkpoint: «không tự tạo lịch mới» ended two adjacent sentences; the first loses it, the closing «automation_check.py» sentence keeps it")
c.lesson(f"Gán lại một hàm theo tên riêng của module thì vá đồng hồ của module kia không đủ: `app/billing_invoicing.py` nhập `clock` của `.billing` thành tên riêng của mình, nên vá `app.billing.clock` không đổi được đồng hồ mà các đường đọc — "
         f"hành trình đặt đồng hồ phải vá mọi module đọc nó, nếu không các đường của module đó đọc ngày thật trong khi trang đọc ngày giả. Phát hiện khi đọc mã trước khi viết hành trình, nên fixture vá cả hai ngay và không có lần chạy đỏ nào cho lỗi này; "
         f"{words(TESTRED) if TESTRED else 'không có'} lần chạy đỏ khác trên bản sao chia hai phía: {words(TESTRED_T)} ở phía phép thử (số tiền gõ tay thay vì tính, nhãn tra không phải chuỗi con của nhãn, thứ tự danh sách do máy chủ quyết) và {words(TESTRED_P)} ở phía trang (cách ghi ngày): phép thử mới và trang mới phải được kiểm như nhau. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM, "kind": "page of part one (Hoa don section of #/billing, assumed prices in GET /plans, Chromium journey; one fingerprint record, no migration)", "mode": MODE,
         "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(FILES), "lock": LOCKFULL.group(0), "lock_day": LOCKDAY,
         "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
         "items": {"total": len(items), "done": DONE, "tally": tb}, "page": {"hoa_don": PAGEF["hoa_don"], "price_label": PAGEF["price_label"], "issue_label": PAGEF["issue_label"], "void_label": PAGEF["void_label"], "journeys": FUNCS_J},
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"],
                   "journey_red": [RED[0], RED[1], RED[4]], "journey_green": [J["passed"], J["seconds"]], "timings": TIM, "readings": READS, "read_n": READN, "pictures": PICS, "old_steps": OLDSTEPS},
         "fingerprint": {"fp": FP, "full": FPFULL, "count": FPCOUNT, "old_count": OLDFPCOUNT, "python": PYVER, "appended": APPEND, "reason": FPREASON},
         "next_run": NEXT, "next_review_run": int(sched.group(5)), "next_r32": int(ra32.group(4)),
         "pre_growth": PRE_GROWN, "grown": GROWN, "total_growth": TOTAL,
         "agents": {"reader": READER, "code": CODER, "records": RECORDER, "wrapped_lines": AG},
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"], "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR} if not RUNNING else {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 118 records the result before any other code"}),
         "fixes": FIXES, "clone_journey": CLONEJ}
print("FIXES:", *FIXES, sep="\n  ")
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
