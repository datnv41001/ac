"""Run 119 (AD-59e, item AD-59): the closing script of a CODE RUN WITH A SHEET COMMIT — part two of AD-59 (the proration
preview that writes nothing, the trial of 0 to 30 days that opens no invoice, the append-only credits ledger of one tenant
with the order rule; migration `003_balance.sql` raises the billing line to versions [1, 2, 3]) is committed on its own
before this script runs, on top of the sheet amendment commit of this run (fields 8, 9 and 11 written into the ledger
BEFORE any code). The sheet grows (fields 5, 10, 11, 14, 15; the caps of review 12 count the WHOLE run: 700 in field 10
and 500 in field 11, the amendment of field 11 included), its section 7 row gains the code, the runtime fingerprint row of
the ledger and the fingerprint table of archive part D get the new fingerprint (no. 220, recorded BEFORE the lab migrated);
the floor rows get the new floor ONLY when the default suite has finished (mode `--suite-running`: the floor rows stay, the
journal, the measurement and the checkpoint say that the suite is still running and that run 120 records its result before
any other code); counters, schedule, «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp» and the checkpoint are
updated; the archive gains the journal row, ONE decision row for the design of part two, the measurements and one lesson.
AD-59 stays IN_PROGRESS (the page of part two, the `except` mutations of part two, the fixed acceptance journey of part
two and part three are still owed). Every number is read by command from Git, the files or the logs of the run
(prefix `AD-59e`).
Usage: r119.py <repo> <W> [--dry] [--suite-running]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
RUNNING = "--suite-running" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM = "AD-59e", "046bb7a", "AD-59"
RELEASE = "AD-59d-release.log"  # the release log of run 118, the run before this one (the gap is measured from its release)
ITEM_COPIED = ["app/billing.py", "app/billing_balance.py", "app/billing_invoicing.py", "app/billing_models.py", "app/main.py",
               "migrations/apply.py", "migrations/billing/003_balance.sql", "migrations/billing_contract.py", "tests/test_billing.py",
               "tests/test_billing_balance.py", "tests/test_body_identifier_inventory.py"]  # copied from the code clone (tmp/r119-item-files.txt)
# migrations/apply.py is part of the item: the publisher registers 003_balance.sql there and it lies inside the fingerprint
# scope. The design brief had omitted it; the main session added the registration on the clone before the lab rehearsal.
LOCKREC = "migrations/registry-runtime.lock.json"  # produced by the append itself, never copied
FILES = sorted(ITEM_COPIED + [LOCKREC])
UNCOMMITTED = len(FILES)  # the tree part FP tested on: the 11 item files plus the lock record the append wrote
c = Closing(repo, W, DRY, "r119")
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


def stamp_of(day, hhmmss):
    y, m, d = map(int, day.split("-"))
    return datetime(y, m, d, *map(int, hhmmss.split(":")))


# --- FIXES: the counted repairs this run's full read of the ledger asks for (the mechanism of r118.py) -------------------------------
# The reader agent reads the wrapped ledger (W/tmp/r119-ledger-w.txt, 509 wrapped lines) and reports to the MAIN SESSION,
# not here. When its findings arrive, the main session patches this block: every repair enters FIXES as one short string,
# every number in the repair text is counted by command (never typed), and READNOTE becomes the sentence written into
# «Lượt trước» (each repair named with its counted numbers). Empty for now: the rehearsal runs with no repair of this kind.
# Every number of a repair is counted here by command, from the rows the closing has not touched yet.
VK0 = c.rows[c._line("| Việc kế |")]
CP0 = c.rows[c._line("**Checkpoint cho lượt kế")]
HD0 = c.rows[c._line("| Hạng mục đang làm |")]
N117 = c.fact(r117_before=VK0.count("`$W/tmp/r117.py` cho lượt vẽ trang"))["r117_before"]
N116 = c.fact(r116_before=VK0.count("`$W/tmp/r116.py` cho lượt viết mã"))["r116_before"]
N78 = c.fact(r78_before=CP0.count("r78.py"))["r78_before"]
assert (N117, N116, N78) == (2, 2, 2), (N117, N116, N78)


def clock_of_commit(short, subject_start):
    assert git(repo, "log", "-1", "--format=%s", short).startswith(subject_start), short
    return git(repo, "show", "-s", "--format=%ci", short).strip()[11:16]


T116 = c.fact(sheet116=clock_of_commit("c42ed19", "AD-59 run 116 sheet:"))["sheet116"]
T117 = c.fact(sheet117=clock_of_commit("5f73371", "AD-59 run 117 sheet:"))["sheet117"]
R116 = c.fact(records116=clock_of_commit("a41a73b", "AD-59 run 116 records:"))["records116"]
assert (T116, T117, R116) == ("00:13", "01:30", "00:30"), (T116, T117, R116)
NR116 = c.fact(r116_before=HD0.count(f"trường 8 ở lượt {R116} ngày 16/12/2026") + VK0.count(f"bổ sung hai đường tỷ lệ thuế ở lượt {R116} ngày 16/12/2026"))["r116_before"]
assert NR116 == 2, NR116  # the records time of run 116 stood where the time of its sheet commit belongs, in two rows
HDOLD = re.search(r"trường 8 ở lượt (\d\d:\d\d) ngày 16/12/2026 \(hai đường tỷ lệ thuế\) và trường 8, trường 11 ở lượt (\d\d:\d\d) ngày 16/12/2026 \(trang phần một\)", HD0)
assert HDOLD and (HDOLD.group(1), HDOLD.group(2)) == (R116, T117), HDOLD and HDOLD.groups()
FIXES = [  # counted repairs of this run's full read of the ledger; printed and written to the facts
    f"«Việc kế»: câu mẫu của `r117.py` và câu mẫu của `r116.py` mỗi câu đứng hai lần (đếm bằng lệnh: {N117} và {N116}), một lần ở danh sách mẫu chung "
    f"và một lần trong câu kế hoạch của `AD-59`; câu kế hoạch mới của lượt này chỉ gọi mẫu của hạng mục này (`r119.py`, `r118.py`), mỗi câu mẫu còn lại một lần",
    f"checkpoint: `r78.py` đứng hai lần (đếm bằng lệnh: {N78}), trong danh sách «Bắt đầu bằng» và trong danh sách mẫu; danh sách «Bắt đầu bằng» mới bỏ mục đó, còn lại một lần",
    f"«Hạng mục đang làm» và câu mở của `AD-59` trong «Việc kế»: giờ của commit bổ sung phiếu ở lượt 116 ghi {R116} ở {NR116} chỗ (đó là giờ ghi sổ của lượt 116, commit `a41a73b`) "
    f"trong khi Git ghi commit phiếu `c42ed19` lúc {T116} và trường 8 của phiếu cũng ghi {T116}; hai dòng mới ghi {T116}, «Hạng mục đang làm» giữ {T117} của lượt 117 (commit phiếu `5f73371`)",
]
READNOTE = ("Ba lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này: " + "; ".join(FIXES)
            + "; chỉ báo, chưa sửa: dòng «Lượt trước» ghi ngày hai kiểu trong cùng một dòng (ngày ISO ở phần đầu «Lượt định kỳ», ngày tháng-năm trong các câu), "
              "lượt này giữ nguyên phần đầu vì lượt kế đọc nó bằng mẫu cố định.")
if FIXES:
    assert READNOTE, "fill READNOTE when FIXES is non-empty: the counted repairs of this run's full read (the mechanism of r118.py)"
    READNOTE += " "


# --- facts: Git (the item commit on top of the sheet commit on top of the records of run 118) -----------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 119 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part two code:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> 046bb7a"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})  # run_close keys the commits by their short hash
c.fact(files_count=len(FILES), billing_versions=[1, 2, 3], trial_range=[0, 30], review14=14)
# the sheet was amended and committed BEFORE the code: its rows name the time of that commit, not the time of this write
SHEET_STAMP = git(repo, "show", "-s", "--format=%ci", SHEET_COMMIT).strip()
SHEET_AT = c.fact(sheet_at=SHEET_STAMP[11:16])["sheet_at"]
SHEET_DAY = datetime.strptime(SHEET_STAMP[8:10] + "/" + SHEET_STAMP[5:7] + "/" + SHEET_STAMP[0:4], "%d/%m/%Y").strftime("%d/%m/%Y")
assert git(repo, "show", "-s", "--format=%ct", SHEET_COMMIT) < git(repo, "show", "-s", "--format=%ct", CODEFULL), "the sheet commit must be older than the item commit"

# --- the lock, the release of run 118, the gap, the model, the automation ----------------------------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]  # the run is labelled by its lock start (the write may fall on the next day)
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log(RELEASE)).group(1))["prev_release"]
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

# --- the fingerprint: check APPROVED at the head, check APPROVABLE on the item files, ONE append (no draft), APPROVED again ----
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
assert "RESULT: APPROVED" in HEADCHK and "REFUSED" not in HEADCHK and "APPROVABLE" not in HEADCHK, HEADCHK[-200:]
CHECKLOG = c.log(f"{PREFIX}-fp-check.out")
assert "RESULT: APPROVABLE" in CHECKLOG and "RESULT: APPROVED" not in CHECKLOG and "REFUSED" not in CHECKLOG, CHECKLOG[-200:]
APPENDLOG, CHECK2 = c.log(f"{PREFIX}-fp-append.out"), c.log(f"{PREFIX}-fp-check-2.out")
COMMITTED = c.log(f"{PREFIX}-fp-check-committed.out")
assert "RESULT: APPROVED" in CHECK2 and "RESULT: APPROVED" in COMMITTED, (CHECK2[-200:], COMMITTED[-200:])
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", APPENDLOG).group(1)
assert FPFULL in CHECKLOG and FPFULL in COMMITTED, "the check and the append name the same fingerprint"
assert re.search(r"^recorded [0-9a-f]{64} for", APPENDLOG, re.M), "the append recorded the fingerprint"
assert "REFUSED" not in APPENDLOG, APPENDLOG[-200:]
PYVER = c.fact(python=re.search(r"python                     : (\S+)", CHECKLOG).group(1))["python"]
FP = FPFULL[:12]
# the time of the record is the modification time of the append log of this run (the moment the append wrote its last line),
# read from the clock of the file system; the committer date of the item commit lies minutes later, after the two test arms
APPDT = datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime)
APPEND = c.fact(appended=APPDT.strftime("%H:%M"))["appended"]
APPEND_DAY = c.fact(append_day=APPDT.strftime("%d/%m/%Y"))["append_day"]
assert not (W / "logs" / f"{PREFIX}-fp-append-1.out").exists(), "this run records the fingerprint exactly once (no draft)"
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64, "the appended fingerprint is the newest key of the lock file"
fp_row = c.rows[c._line("| Fingerprint runtime |")]
OLDFPCOUNT = int(re.search(r"(\d+) fingerprint trong tệp khóa", fp_row).group(1))
assert FPCOUNT == OLDFPCOUNT + 1 == 220, (FPCOUNT, OLDFPCOUNT)
c.trusted.update(m.group(0) for m in re.finditer(r"\d+", FPFULL))
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, old_fpcount=OLDFPCOUNT)
FPOLDHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) (sau khi .*?), (\d+) fingerprint trong tệp khóa; ", fp_row)
assert FPOLDHEAD and FPOLDHEAD.group(1) != FP and FPOLDHEAD.group(1) == "e63a9293b3a9" and FPOLDHEAD.group(5) == str(OLDFPCOUNT), FPOLDHEAD and FPOLDHEAD.groups()
# the migration must come AFTER the fingerprint append (the ledger's risk row says so): the mtimes of the logs say it did
assert (W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime < (W / "logs" / f"{PREFIX}-lab-migrate.log").stat().st_mtime, "the fingerprint is recorded before the migrate"

# --- the code of part two: the contract, the migration, the new module, the trial, the credits (read from Git, never typed) ------------
CONTRACT = (repo / "migrations/billing_contract.py").read_text(encoding="utf-8")
assert "[1, 2, 3]" in CONTRACT and re.search(r"==\s*\[1,\s*2,\s*3\]", CONTRACT), "the startup gate demands [1, 2, 3]"
SQL = (repo / "migrations/billing/003_balance.sql").read_text(encoding="utf-8")
TABLES = sum(1 for line in SQL.split("\n") if line.startswith("CREATE TABLE"))
RLS = sum(1 for line in SQL.split("\n") if "ENABLE ROW LEVEL SECURITY" in line)
assert "CREATE TABLE public.billing_credits" in SQL and "trial_end" in SQL, "the migration of part two carries the credits table and the trial end"
assert SQL.rstrip().endswith("INSERT INTO amc_acl.billing_versions VALUES (3);"), "the migration ends with the version row"
for path, needle in (("app/billing_balance.py", "prorated"), ("app/billing.py", "trial_days"), ("app/billing.py", "trial_end"),
                     ("app/billing_models.py", "BillingCredit"), ("app/billing_models.py", "trial_end"),
                     ("app/billing_invoicing.py", "trial_end"), ("app/main.py", "billing_balance"),
                     ("tests/test_body_identifier_inventory.py", "billing/credits")):
    assert needle in (repo / path).read_text(encoding="utf-8"), (path, needle)
BAL = (repo / "app/billing_balance.py").read_text(encoding="utf-8")
ROUTES_BAL = len(re.findall(r"@router\.(?:post|get|put|patch|delete)\(", BAL, re.M))
DIFF = git(repo, "diff", f"{SHEET_COMMIT}..{CODEFULL}", "--", "app/billing_models.py")
CLASSES = len(re.findall(r"^\+class ", DIFF, re.M))
assert CLASSES == 1 and "+class BillingCredit" in DIFF, (CLASSES, "+class BillingCredit" in DIFF)
TESTBAL = (repo / "tests/test_billing_balance.py").read_text(encoding="utf-8")
FUNCS_BAL = len(re.findall(r"^def (test_\w+)", TESTBAL, re.M))
assert FUNCS_BAL >= 4, FUNCS_BAL
INVENTORY = (repo / "tests/test_body_identifier_inventory.py").read_text(encoding="utf-8")
assert '"POST /api/tenants/{tenant_id}/billing/credits"' in INVENTORY and "invoice_id" in INVENTORY, "the inventory pins POST /credits"
c.fact(tables_003=TABLES, rls_003=RLS, routes_balance=ROUTES_BAL, classes=CLASSES, funcs_balance=FUNCS_BAL)

# --- the targeted suites on both branches (the item commit is not made yet when they run: tree SHEET+part2, uncommitted=11) ------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
assert FIRST_SQL.startswith(f"tree {SHEET}+part2 uncommitted={UNCOMMITTED} | AD-59 part two, targeted tests on SQLite, AMC_TEST_PG unset, started "), FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith(f"tree {SHEET}+part2 uncommitted={UNCOMMITTED} | AD-59 part two, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log")["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (SV, LV)  # the lab arm runs what SQLite skips
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log"), "the lab is migrated after the fingerprint"
# The lab of this workspace already ran 003_balance.sql BEFORE the lock: the rehearsal of this run applied it from the clone
# (the clone's own lock record had received the fingerprint of the same runtime tree first). The migrate of the lock phase
# therefore ended «current» and applied nothing more. Both facts are read from files, never typed.
REHLOG = W / "tmp" / "r119-w0" / "logs" / "AD-59e-rehearsal-2-lab-migrate.out"
REHDT = datetime.fromtimestamp(REHLOG.stat().st_mtime) if REHLOG.exists() else None
VERLOG = W / "logs" / f"{PREFIX}-labver-after-migrate.out"
LABVER = c.log(VERLOG.name).strip().splitlines()[-1] if VERLOG.exists() else None
assert LABVER is None or LABVER.endswith("[1, 2, 3]"), LABVER
MIGRATED = ((f"migration `003_balance.sql` áp lên lab lần đầu ở lượt tập dượt trước khóa ({REHDT.strftime('%H:%M')} ngày {REHDT.strftime('%d/%m/%Y')}, trên bản sao có bản ghi khóa riêng), "
             f"nên lệnh migrate dưới khóa thấy hiện hành và không áp gì thêm; lab trả `{LABVER}`")
            if REHDT is not None else "migration `003_balance.sql` đã áp lên lab ở lượt tập dượt trước khóa trên bản sao, nên lệnh migrate dưới khóa thấy hiện hành")
c.fact(rehearsal_migrate=(REHDT.strftime("%H:%M") if REHDT else None), labver=LABVER)
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))

# --- the default suite: finished (the floor head moves to a NEW floor) or still running (the floor rows stay) ----------------------------
DEFLOG = f"{PREFIX}-default-1.log"
if not RUNNING:
    DEFTXT = c.log(DEFLOG)
    assert DEFTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), DEFTXT.split("\n")[0]
    A = c.pytest_log(DEFLOG, tree=CODE)["pytest"]
    assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"], A  # the suite finished with 0 failures
    FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
    assert FLOOR[0] == FLOOR[1] + FLOOR[2], (FLOOR, A["line"])  # 0 failed and 0 xfail: collected is passed plus skipped
    DEFSTAT = (W / "logs" / DEFLOG).stat()
    SUITE_AT = c.fact(suite_at=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%H:%M"))["suite_at"]
    SUITE_DAY = c.fact(suite_day=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%d/%m/%Y"))["suite_day"]  # may be the day after the lock
    LOCKDT = stamp_of(LOCKDAY, LOCKFULL.group(3))
    assert DEFSTAT.st_mtime >= LOCKDT.timestamp(), "the default suite ended after the lock was taken"
    c.fact(default_seconds=A["seconds"].replace(".", ","))
    k = c._line("| Sàn test |")
    HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
    assert HEADM and HEADM.group(3) == "84c635d" and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
    OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
    OLDHEAD7 = HEADM.group(3)
    assert OLDFLOOR == [1257, 769, 488, 43], OLDFLOOR
    assert FLOOR[3] == OLDFLOOR[3], (FLOOR, OLDFLOOR)  # subtests stay
    G0, G1 = FLOOR[1] - OLDFLOOR[1], FLOOR[2] - OLDFLOOR[2]
    DELTA = c.fact(delta_collected=FLOOR[0] - OLDFLOOR[0], delta_passed=G0, delta_skipped=G1)["delta_collected"]
    assert DELTA == G0 + G1 and (G0 > 0 or G1 > 0), (DELTA, G0, G1)  # every new item is a pass or a skip; the numbers moved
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
assert values == [118, 116, 2, 27, 3, 19], values
RUN = values[0] + 1
assert RUN == 119, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 120, NEXT
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [119, 117, 2, 27, 4, 20], NEW_COUNTERS
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 14; review gần nhất ở đầu lượt 23:15 ngày 15/12/2026", review_note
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
assert words(119) == "một trăm mười chín" and words(117) == "một trăm mười bảy" and words(31) == "ba mươi mốt", (words(119), words(117), words(31))
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)
ORDINAL = words_to_number(ACTIVE.group(7)) if ACTIVE else None
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=ORDINAL + 1)["ordinal_before"], ORDINAL + 1
assert words(ORD_BEFORE) == ACTIVE.group(7) and ORD_AFTER == 31, (ACTIVE.group(7), ORD_AFTER)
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
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and f"lượt thứ {words(ORD_AFTER)} liên tiếp" in NEW_LICH, NEW_LICH[:400]

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow; the caps of review 12 count the whole run (sheet included) ---------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW9 = next(r for r in c.rows[start:end] if r.startswith("| 9. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "Bổ sung ở lượt 119" in ROW8 and "POST /subscription/change/preview" in ROW8 and "POST /credits" in ROW8, "the sheet amendment of this run stands in field 8"
assert "Bổ sung ở lượt 119" in ROW9 and "[1, 2, 3]" in ROW9, "the sheet amendment of this run stands in field 9"
assert "Bổ sung ở lượt 119" in ROW11 and "test_billing_balance.py" in ROW11, "the sheet amendment of this run stands in field 11"
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "9", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
AMEND11 = BEFORE_LEN["11"] - RUN_BEFORE["11"]  # the whole-run growth of field 11 before the progress note (the amendment, its space included)
NOTE_BUDGET = c.fact(note_budget=500 - AMEND11 - 1)["note_budget"]
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit mã phần hai; cha là commit bổ sung phiếu `{SHEET}`, ông là `{PREV}` ghi sổ của lượt 118; "
        f"fingerprint runtime `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY}, {FPCOUNT} trong tệp khóa), lab chạy dòng thanh toán ở mức 3. "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo."))
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, mã phần hai ở `{CODE}`): xem trước tính tiền theo tỷ lệ trả dòng âm và dòng dương đúng số tay (làm tròn nửa lên ở dòng) và không ghi gì; "
           f"kỳ dùng thử cấp việc trong hạn mức của gói và không mở hóa đơn; tín dụng dùng theo thứ tự các hóa đơn mở theo số và không bao giờ âm. "
           f"Chưa làm: trang phần hai, đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai, phần ba.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run (the sheet touches field 10 never)
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
if not RUNNING:
    FIELD11_REC = (f"Lượt {RUN}: `tests/test_billing_balance.py` mới: SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, lab {LV['passed']} đạt; "
                   f"sàn mới {FLOOR[0]} ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua) vì tệp mới +{DELTA}.")
else:
    FIELD11_REC = (f"Lượt {RUN}: `tests/test_billing_balance.py` mới: SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, lab {LV['passed']} đạt; "
                   f"bộ mặc định khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ.")
assert len(FIELD11_REC) <= NOTE_BUDGET, (len(FIELD11_REC), NOTE_BUDGET)  # the progress note must fit what the amendment left of 500
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59e-*` (không kể tệp chứa token); công cụ `$W/tmp/r119.py`, `$W/tmp/r119_messages.py`, `$W/tmp/r119_sheet.py`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))  # the sheet of AD-59 only: two ledger rows carry this prefix
OLD15 = ("Lượt 119 mở phần hai theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `003_balance.sql` đưa dòng thanh toán lên `[1, 2, 3]`, "
         "fingerprint runtime, nhánh lab, rồi trang phần hai.")
assert c.rows[F15].count(OLD15) == 1, c.rows[F15].count(OLD15)
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[F15]))
c.rows[F15] = c.rows[F15].replace(OLD15, f"Lượt {RUN} bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã, và viết mã phần hai ở `{CODE}` (xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng; "
                                        f"migration `003_balance.sql` đưa dòng thanh toán lên `[1, 2, 3]`, fingerprint số {FPCOUNT}).")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần hai ở `{CODE}` (xem trước không ghi, dùng thử 0 đến 30 ngày không mở hóa đơn, tín dụng chỉ thêm có thứ tự, migration `003_balance.sql` `[1, 2, 3]`, fingerprint `{FP}`). "
        f"Lượt {NEXT} vẽ trang phần hai với bước mới trong `tests/browser_billing.py` (bổ sung trường 8 cho trang TRƯỚC khi vẽ trang: các mục xem trước, dùng thử và tín dụng), "
        f"rồi ở một lượt sau đo đột biến nhánh `except` của các đường mới và chốt hành trình nghiệm thu cố định của phần hai, rồi phần ba (`004_payments.sql`).")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL, GROWN)  # the caps of review 12 count the whole run (sheet amendment included)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN  # only the five fields of a closing grow here

# --- section 7: the row of AD-59 names the code of part two -----------------------------------------------------------------------------
OLD_TAIL = "còn phần hai và phần ba | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"phần hai có mã ở `{CODE}` (lượt {AT} ngày {WDAY}: migration `003_balance.sql` nâng dòng thanh toán lên `[1, 2, 3]`, xem trước tính tiền theo tỷ lệ không ghi gì, "
        f"dùng thử 0 đến 30 ngày không mở hóa đơn, tín dụng chỉ thêm có thứ tự; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, ruff đạt); "
        f"còn trang phần hai, đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai và phần ba | IN_PROGRESS |")

# --- archive: the journal row, ONE decision row (the design of part two), the fingerprint row of part D, the measurements, one lesson ----
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Mã phần hai của AD-59 (`{CODE}`; phiếu bổ sung trường 8, trường 9, trường 11 trước mã ở `{SHEET}`): migration `003_balance.sql` của dòng thanh toán lên phiên bản 3 "
    f"(cột `trial_end` của đăng ký ghi một lần lúc đăng ký, bảng `billing_credits` chỉ thêm ghi qua hàm `SECURITY DEFINER` giữ khóa của tenant, hợp đồng `[1, 2, 3]`), xem trước tính tiền theo tỷ lệ thuần trong `app/billing_balance.py` "
    f"(không khóa, không ghi, không sự kiện audit; gói mới vẫn có hiệu lực từ kỳ kế tiếp), dùng thử 0 đến 30 ngày theo `trial_days` không mở hóa đơn, tín dụng chỉ thêm theo thứ tự các hóa đơn mở theo số và không bao giờ âm. "
    f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi trước khi migrate lab ({FPCOUNT} trong tệp khóa); {MIGRATED}. "
    + (f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — tệp mới `tests/test_billing_balance.py` thêm {DELTA} phép thử; lý do ghi ở trường 11 của phiếu AD-59."
        if not RUNNING else
        f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác.")
    + f" Không gọi mô hình. "
    f"| `{SHEET}` (bổ sung phiếu trước mã) và `{CODE}` ({len(FILES)} tệp: mã, migration, bộ áp migration, hợp đồng, bản ghi khóa runtime, ba tệp phép thử) và commit sổ của lượt này | `$W/logs/AD-59e-*` (không kể tệp chứa token) | "
    f"Lượt {NEXT}: trang phần hai (trường 8 trước trang, hành trình Chromium), rồi đột biến nhánh `except` và hành trình nghiệm thu cố định của phần hai ở một lượt sau, rồi phần ba" + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
c.decision(
    f"| 16/12/2026 | Thiết kế của phần hai AD-59, chốt khi phiếu được bổ sung trước mã ở `{SHEET}` và mã phần hai vào ở `{CODE}`: xem trước tính tiền theo tỷ lệ là phép tính thuần (không khóa, không ghi, không sự kiện audit; "
    f"gói mới vẫn có hiệu lực từ kỳ kế tiếp theo quyết định 15/12/2026), dùng thử là kỳ 1 dài 0 đến 30 ngày theo `trial_days` (cấp việc trong hạn mức của gói, không hóa đơn, `trial_end` ghi một lúc đăng ký), "
    f"tín dụng là sổ chỉ thêm của một tenant với luật thứ tự (`use` chỉ nhận khi mọi hóa đơn mở có số nhỏ hơn đã được tín dụng đủ và tổng tín dụng của hóa đơn không vượt số tiền của hóa đơn; số dư không bao giờ âm; "
    f"cùng khóa cùng nội dung không ghi lần hai; hóa đơn đã dùng tín dụng không vô hiệu được, 409 ở đường `void_invoice` trước mọi lần ghi: luật thêm khi duyệt thiết kế, vì vô hiệu hóa đơn đã trả bằng tín dụng làm mất tín dụng của tenant) | Sandbox không có tiền thật: ba mảnh phải kiểm được bằng số tay và đảo ngược được như một quyết định kỹ thuật của vòng tự động | "
    f"tính tiền theo tỷ lệ ghi luôn vào thuê bao; dùng thử mở hóa đơn như kỳ thường; tín dụng ghi thẳng vào hóa đơn không qua một sổ chỉ thêm | "
    f"người xem trước đọc kết quả là số sẽ phải trả (note của đáp án nói rõ đây chỉ là phép tính và gói mới có hiệu lực từ kỳ kế tiếp); "
    f"luật «hóa đơn đã dùng tín dụng không vô hiệu được» nằm ở đường và không khóa dòng: trên PostgreSQL một `use` và một `void` của cùng hóa đơn chạy cùng lúc có thể cùng qua; luật ở mức cơ sở dữ liệu thuộc phần ba | "
    f"Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
di = c._table("| Lần | Commit | Interpreter | Fingerprint | Lý do |", lambda s: s == "|---|---|---|---|---|")
assert c.arows[di + 2].startswith(f"| {OLDFPCOUNT} | trước `802bb3b`"), c.arows[di + 2][:60]
FPREASON = ("AD-59: mã phần hai (xem trước tính tiền theo tỷ lệ thuần, dùng thử 0 đến 30 ngày, sổ tín dụng chỉ thêm với luật thứ tự: `app/billing_balance.py`, `app/billing.py`, `app/billing_models.py`, "
            "`app/billing_invoicing.py`, `app/main.py`, `migrations/apply.py`, `migrations/billing/003_balance.sql`, `migrations/billing_contract.py`)")
c.arows[di + 2:di + 2] = [f"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | {PYVER} | `{FPFULL}` | {FPREASON} |"]
c.measure(f"| Mục tiêu AD-59 phần hai (`tests/test_billing_balance.py` mới, chạy kèm `tests/test_billing.py`, `tests/test_billing_invoicing.py`, `tests/test_body_identifier_inventory.py`), SQLite rồi PostgreSQL lab, "
          f"cây chưa commit lúc chạy được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; "
          f"fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab; migrate kết thúc «Migrations and releases are current.»; {MIGRATED} |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): "
              f"thêm {G0} đạt và {G1} bỏ qua, đều do tệp mới `tests/test_billing_balance.py` của phần hai; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]} |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")

# --- the ledger: counters, schedule, floors (finished only), fingerprint, previous run, rows, checkpoint ----------------------------------
c.counters(*NEW_COUNTERS, review_note)
if not RUNNING:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (mã phần hai của AD-59: `app/billing_balance.py`, `app/billing.py`, `app/billing_models.py`, "
           f"`app/billing_invoicing.py`, `app/main.py`, `migrations/apply.py`, `migrations/billing/003_balance.sql`, `migrations/billing_contract.py`, `tests/test_billing_balance.py`, `tests/test_billing.py`, `tests/test_body_identifier_inventory.py`, fingerprint runtime `{FP}`): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). "
           f"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {G0} đạt và {G1} bỏ qua, đều do tệp mới `tests/test_billing_balance.py` của phần hai; lý do ghi ở trường 11 của phiếu AD-59 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEAD = (f"Mặc định {OLDFLOOR[0]} phép thử trên SQLite: {OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {OLDFLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {HEADM.group(1)} ngày {HEADM.group(2)}, cây `{HEADM.group(3)}`, "
             f"sàn mới sau khi thêm bốn phép thử chỉ chạy trên lab của phần một AD-59; ")
    assert kt.count(KHEAD) == 1, kt[:400]
    c.swap("| Kiểm thử |", KHEAD, f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, "
           f"sàn mới sau khi thêm tệp `tests/test_billing_balance.py` của phần hai AD-59; lượt {HEADM.group(1)} ngày {HEADM.group(2)}, cây `{HEADM.group(3)}`, sàn mới sau khi thêm bốn phép thử chỉ chạy trên lab của phần một AD-59; ")
fp = c.rows[c._line("| Fingerprint runtime |")]
c.swap("| Fingerprint runtime |", FPOLDHEAD.group(0), f"fingerprint mới nhất `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} sau khi thêm mã phần hai của AD-59 (xem trước tính tiền theo tỷ lệ thuần, dùng thử 0 đến 30 ngày, "
       + f"sổ tín dụng chỉ thêm với luật thứ tự: `app/billing_balance.py`, `app/billing.py`, `app/billing_models.py`, `app/billing_invoicing.py`, `app/main.py`, `migrations/apply.py`, `migrations/billing/003_balance.sql`, `migrations/billing_contract.py`), {FPCOUNT} fingerprint trong tệp khóa; "
       + f"trước đó fingerprint `{FPOLDHEAD.group(1)}` ghi ở lượt {FPOLDHEAD.group(2)} ngày {FPOLDHEAD.group(3)} {FPOLDHEAD.group(4)}, {OLDFPCOUNT} fingerprint trong tệp khóa lúc đó; ")

# --- the agents of this run (their usage files appear in <W>/tmp the moment each one finishes; whichever exists is named) ----------------
FAILED, ERRKIND = {}, {}  # the agents of this run whose usage file reports another status than completed: named with status and error


def agent(name):
    path = W / "tmp" / name
    if not path.exists():
        return None
    meta = json.loads(path.read_text(encoding="utf-8"))
    if meta.get("status") != "completed" or meta.get("totalTokens") is None:
        assert meta.get("status") and meta.get("error"), (name, meta.get("status"))  # a failed agent is reported, never hidden
        kind = "hết hạn mức sử dụng của tài khoản mô hình" if "Usage limit reached" in meta["error"] else "lỗi khác"
        key = name.split("-")[1]
        FAILED[key] = c.fact(**{key + "_status": meta["status"], key + "_error": kind})[key + "_status"]
        ERRKIND[key] = kind
        return None
    return c.fact(**{name.split("-")[1] + "_tokens": meta["totalTokens"], name.split("-")[1] + "_tools": meta["totalToolUseCount"]})


READER, CODER, RECORDER = agent("r119-agent-meta.json"), agent("r119-code-agent-meta.json"), agent("r119-records-agent-meta.json")
assert READER or CODER or RECORDER, "at least one agent usage file of this run must exist"
READ_LINES = len((W / "tmp" / "r119-ledger-w.txt").read_text(encoding="utf-8").splitlines()) if (W / "tmp" / "r119-ledger-w.txt").exists() else 0
c.fact(read_lines=READ_LINES)
AGENTS_TEXT = ""
if READER:
    WRAPPED = f"({READ_LINES} dòng bọc; " if READ_LINES else "("
    AGENTS_TEXT += f"Sổ đọc trọn bởi một tác tử chỉ đọc {WRAPPED}{READER['agent_tokens']} token và {READER['agent_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += "Sổ đọc trọn của lượt này do một tác tử chỉ đọc làm, tệp sử dụng của nó chưa có lúc ghi sổ; "
if CODER:
    AGENTS_TEXT += f"mã phần hai do một tác tử viết trên bản sao, không phải trong repo thật ({CODER['code_tokens']} token và {CODER['code_tools']} lần dùng công cụ); "
elif "code" in FAILED:
    AGENTS_TEXT += (f"mã phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó ghi trạng thái `{FAILED['code']}` vì {ERRKIND['code']}, "
                    "không có số token vì bị dừng giữa chừng); phiên chính kiểm mã từng tệp, bổ sung phần đăng ký migration `003` trong `migrations/apply.py` "
                    "mà bản thiết kế bỏ sót, chạy phép thử trên SQLite và tập dượt nhánh lab trên bản sao trước khi lấy khóa; ")
else:
    AGENTS_TEXT += "mã phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó chưa có lúc ghi sổ); "
if RECORDER:
    AGENTS_TEXT += f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += ("script chốt của lượt do một tác tử viết trên bản sao (tệp sử dụng của nó chưa có lúc ghi sổ); "
                    "phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa rồi vá và tập dượt trên bản sao tạm trước khi lấy khóa; ")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần hai của AD-59 (`{CODE}`): phiếu bổ sung trường 8, trường 9, trường 11 trước mã ({SHEET_AT} ngày {SHEET_DAY}); "
    f"migration `003_balance.sql` nâng dòng thanh toán lên `[1, 2, 3]` (cột `trial_end` của đăng ký ghi một lần, bảng `billing_credits` chỉ thêm qua hàm `SECURITY DEFINER` giữ khóa của tenant); "
    f"xem trước tính tiền theo tỷ lệ thuần không khóa và không ghi gì, dùng thử 0 đến 30 ngày không mở hóa đơn, tín dụng chỉ thêm theo thứ tự các hóa đơn mở và không bao giờ âm; "
    f"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa) rồi lệnh migrate lab: {MIGRATED}. "
    + READNOTE
    + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), sàn mới — tệp mới thêm {DELTA} phép thử. " if not RUNNING else
       f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
    + AGENTS_TEXT + f"ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
c.replace(HD, (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): phần một đủ (mã ở `b9b207c` từ lượt 00:30 ngày 16/12/2026, trang `#/billing` ở `802bb3b` từ lượt 01:42 ngày 16/12/2026, phép thử và đột biến ở `84c635d` từ lượt 03:13 ngày 16/12/2026), "
    f"phần hai có mã ở `{CODE}` từ lượt {AT} ngày {WDAY} (migration `003_balance.sql` nâng dòng thanh toán lên `[1, 2, 3]`, cột `trial_end` của đăng ký và bảng `billing_credits` chỉ thêm, xem trước tính tiền theo tỷ lệ thuần trong `app/billing_balance.py`, "
    f"dùng thử 0 đến 30 ngày không mở hóa đơn, tín dụng chỉ thêm có thứ tự; mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}`). "
    f"Phiếu bổ sung trước mã: trường 8 ở lượt {T116} ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`), trường 8, trường 11 ở lượt {T117} ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`) "
    f"và trường 8, trường 9, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (phần hai; commit phiếu `{SHEET}`). "
    f"Việc kế: lượt {NEXT} vẽ trang phần hai (bổ sung trường 8 cho trang trước khi vẽ trang: các mục xem trước, dùng thử và tín dụng; hành trình Chromium; rồi đột biến nhánh `except` và hành trình nghiệm thu cố định của phần hai ở một lượt sau, rồi phần ba). "
    f"`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng). "
    f"Phần ba chưa viết mã; hai việc chờ chủ dự án (bảng điều khiển `/operator/*`, nối cổng cấp việc vào đường điều phối thật); quyết định thiết kế ở lưu trữ phần B |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = ("`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:30 ngày 16/12/2026, "
          "bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026), 8 quyết định ở lưu trữ phần B;")
PLAN = re.search(r"Việc kế: lượt 119 lấy khóa bằng mã `AD-59` rồi mở phần hai theo phiếu \(bổ sung trường 8, trường 9, trường 11 trước mã: tên bảng, hàm, tệp phép thử; migration `003_balance\.sql` đưa dòng thanh toán lên `\[1, 2, 3\]`, "
                 r"fingerprint runtime, nhánh lab, rồi trang phần hai; phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `84c635d` từ lượt 03:13 ngày 16/12/2026; "
                 r"mẫu `\$W/tmp/r118\.py` cho lượt phép thử và đột biến của một phần đã mở \(bốn hàm chỉ lab, mười đột biến nhánh `except`, sàn mới, không fingerprint mới\), "
                 r"`\$W/tmp/r117\.py` cho lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có \(mục mới của trang, sàn không đổi số, một fingerprint mới\), "
                 r"`\$W/tmp/r116\.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới\);", vk)
assert vk.count(OPEN59) == 1 and PLAN, (vk.count(OPEN59), bool(PLAN))
c.swap(VK, OPEN59, f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt {T116} ngày 16/12/2026, "
                   f"bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026, bổ sung phần hai ở lượt {SHEET_AT} ngày {SHEET_DAY}), 8 quyết định ở lưu trữ phần B;")
c.swap(VK, PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi vẽ trang phần hai theo phiếu (bổ sung trường 8 cho trang trước khi vẽ trang: các mục xem trước, dùng thử và tín dụng; "
                          f"phần hai có mã ở `{CODE}` từ lượt {AT} ngày {WDAY}: migration `003_balance.sql` `[1, 2, 3]`, xem trước, dùng thử, tín dụng; phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `84c635d`; "
                          f"mẫu `$W/tmp/r119.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới và `$W/tmp/r118.py` cho lượt phép thử và đột biến của một phần đã mở; "
                          "các mẫu khác của dòng này đứng ở danh sách mẫu chung, mỗi mẫu một câu);")
VKNEW = c.rows[c._line(VK)]
assert VKNEW.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and VKNEW.count("`$W/tmp/r116.py` cho lượt viết mã") == 1, "the two template sentences stand once each"
assert VKNEW.count("bổ sung hai đường tỷ lệ thuế ở lượt 00:30 ngày 16/12/2026") == 0 and VKNEW.count(f"bổ sung hai đường tỷ lệ thuế ở lượt {T116} ngày 16/12/2026") == 1, "the sheet time of run 116"
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): mã phần hai của AD-59 (`{CODE}`): migration `003_balance.sql` `[1, 2, 3]`, xem trước tính tiền theo tỷ lệ không ghi gì, dùng thử không mở hóa đơn, tín dụng có thứ tự "
       f"(SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt), ruff đạt, fingerprint `{FP}`"
       + (f", bộ mặc định sàn mới {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua)" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 119 lấy khóa bằng mã `AD-59` \(đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử về cuộc đua và lỗi khác loại cùng mười đột biến ở `84c635d` từ lượt 03:13 ngày 16/12/2026\) "
                 r"và mở phần hai theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã \(tên bảng, hàm, tệp phép thử\), migration `003_balance\.sql` đưa dòng thanh toán lên `\[1, 2, 3\]`, fingerprint runtime, nhánh lab, rồi trang phần hai", cp)
RUN118ROW = ("Lượt 118 thêm bốn hàm phép thử chỉ chạy trên lab của phần một ở `84c635d` (một cuộc đua, ba lỗi khác loại), đo mười đột biến nhánh `except` trên lab, chốt hành trình nghiệm thu của phần một ở lưu trữ phần B. ")
LICHCP = f"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi"
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEGIN = re.search(r"Bắt đầu bằng: phiếu `AD-59` ở mục 8 \(bổ sung trường 8, trường 9, trường 11 cho phần hai trước mã: tên bảng, hàm và tệp phép thử\), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` \(mã\), `802bb3b` \(trang\), `84c635d` \(phép thử và đột biến\): "
                  r"`migrations/billing/003_balance\.sql`, `app/billing_invoicing\.py`, `app/billing_models\.py`, `tests/test_billing_balance\.py`, "
                  r"`\$W/tmp/r118\.py` \(lượt phép thử và đột biến của một phần đã mở: bốn hàm chỉ lab, mười đột biến nhánh `except`, sàn mới, không fingerprint mới\), "
                  r"`\$W/tmp/r117\.py` \(lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có: mục mới của trang, sàn không đổi số, một fingerprint mới\), `\$W/tmp/r78\.py` \(lượt chỉ giao diện của một hạng mục đã mở\), "
                  r"`\$W/tmp/r116\.py` \(lượt viết mã của một phần đã mở kèm migration và phiên bản mới\)\.", cp)
assert PRIO and BEGIN and cp.count(RUN118ROW) == 1 and cp.count(LICHCP) == 1 and cp.count(AUTOCHECK) == 1, (bool(PRIO), bool(BEGIN), cp.count(RUN118ROW), cp.count(LICHCP), cp.count(AUTOCHECK))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; phần hai có mã ở `{CODE}` từ lượt {AT} ngày {WDAY}: "
                        f"migration `003_balance.sql` `[1, 2, 3]`, xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng) và vẽ trang phần hai theo phiếu: bổ sung trường 8 cho trang trước khi vẽ trang (các mục xem trước, dùng thử và tín dụng), "
                        f"fingerprint runtime, hành trình Chromium, rồi đột biến nhánh `except` của các đường mới và hành trình nghiệm thu cố định của phần hai ở một lượt sau, rồi phần ba"
                        + (RUNNING_NOTE if RUNNING else "")),
        (RUN118ROW, f"Lượt {RUN} bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã, và viết mã phần hai ở `{CODE}` (xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng; migration `003_balance.sql` `[1, 2, 3]`). " + RUN118ROW),
        (LICHCP, f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        ("của thanh toán ở mức 2", "của thanh toán ở mức 3"),  # the migrate of this run brings the billing line of the lab to version 3
        (BEGIN.group(0), f"Bắt đầu bằng: phiếu `AD-59` ở mục 8 (bổ sung trường 8 cho trang phần hai trước khi vẽ trang: các mục xem trước, dùng thử và tín dụng), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` (mã), `802bb3b` (trang), `84c635d` (phép thử và đột biến), phần hai có mã ở `{CODE}`: "
                         f"`app/static/` (trang phần hai), `tests/browser_billing.py`, `tests/test_billing_balance.py`, "
                         f"`$W/tmp/r119.py` (lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới), `$W/tmp/r117.py` (lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có: mục mới của trang, sàn không đổi số, một fingerprint mới), "
                         f"`$W/tmp/r118.py` (lượt phép thử và đột biến của một phần đã mở), `$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the checkpoint"
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in c.rows[c._line(CP)]
c.lesson(f"Một phép tính tiền theo tỷ lệ chỉ đúng về luật khi phần nguyên làm tròn theo cùng một phía ở cả hai dấu: hàm thuần `prorated` làm tròn nửa lên ở dòng dương và đi xa số không ở dòng âm "
         f"(q = (|hiệu| * còn lại * 2 + độ dài) // (2 * độ dài) với còn lại và độ dài lấy bằng vi giây của hai khoảng thời gian), nên một nửa ngày lẻ ra 13 và -13 chứ không ra 12 và -12, "
         f"và thời gian còn lại được kẹp vào 0..độ dài trước khi nhân; hai phép thử số tay 13 và -13 của thiết kế đứng cạnh nhau nên hai phía của phép làm tròn không thể trôi tách rời. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": "code of part two (proration preview, trial and credits; migration 003_balance.sql to versions [1, 2, 3]; one fingerprint record before the migrate; the sheet amended before the code)",
         "mode": MODE, "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(FILES), "files_count": len(FILES),
         "sheet": {"at": SHEET_AT, "day": SHEET_DAY, "amend11": AMEND11, "note_budget": NOTE_BUDGET, "amend8": BEFORE_LEN["8"] - RUN_BEFORE["8"], "amend9": BEFORE_LEN["9"] - RUN_BEFORE["9"]},
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "items": {"total": len(items), "done": DONE, "tally": tb},
         "code": {"versions": [1, 2, 3], "tables_003": TABLES, "rls_003": RLS, "routes_balance": ROUTES_BAL, "classes": CLASSES, "funcs_balance": FUNCS_BAL},
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"]},
         "fingerprint": {"fp": FP, "full": FPFULL, "count": FPCOUNT, "old_count": OLDFPCOUNT, "python": PYVER, "appended": APPEND, "append_day": APPEND_DAY, "draft": False},
         "next_run": NEXT, "next_review_run": int(sched.group(5)), "next_r32": int(ra32.group(4)),
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10),
         "agents": {"reader": READER, "code": CODER, "records": RECORDER, "wrapped_lines": READ_LINES, "failed": {k: {"status": FAILED[k], "error": ERRKIND[k]} for k in FAILED}},
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"],
                      "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR, "old_head": OLDHEAD7,
                      "delta_collected": DELTA, "delta_passed": G0, "delta_skipped": G1} if not RUNNING else
                     {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 120 records the result before any other code"}),
         "fixes": FIXES,
         "fixes_numbers": {"r117_before": N117, "r116_before": N116, "r78_before": N78, "sheet116": T116, "sheet117": T117, "records116": R116},
         "lab": {"rehearsal_migrate_at": (REHDT.strftime("%H:%M") if REHDT else None), "version_after_migrate": LABVER}}
print("FIXES:", *FIXES, sep="\n  ") if FIXES else print("FIXES: none (the full read of the ledger of this run asked for no repair yet)")
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
