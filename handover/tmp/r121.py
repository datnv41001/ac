"""Run 121 (AD-59g, item AD-59): the closing script of a TESTS AND MUTATIONS RUN — part two of AD-59 gets its except-mutation
measurement and its FIXED ACCEPTANCE JOURNEY. ZERO or ONE commit exists before this script: the item commit, exactly the files
of tmp/r121-item-files.txt (expected: one line, tests/test_billing_balance.py — the tests of part two and their mutations).
The list may be EMPTY: then there is NO item commit and the records go straight onto the records of run 120 (`e10d011`);
both shapes are supported and every text names the shape it ran. NOTHING under `app/` or `migrations/` changes, so the
runtime fingerprint STAYS (number 220, `abed244c30bd…`): NO check-append, NO migrate — `auto_runtime_lock.py check` answers
APPROVED at the head and, with an item commit, on the tree that is committed. The mutations of part two are applied IN MEMORY
by the driver of the tests agent (`q121_mutate.py` through `probe_mutate.py`): the lab arm runs under the lock into
`$W/logs/AD-59g-mut-lab-N.log` (never overwritten: next number) and must end «RESULT: X of Y mutations killed; controls that
stayed green: Z of 3» with X = Y, Z = 3, exit 0 and the tree unchanged; the SQLite arm ran before the lock into
`$W/tmp/r121-w0/logs/AD-59g-mut-sqlite-N.log` (the newest is named, its verdict is stated). The targeted tests run on SQLite
(part A, tree `e10d011`+tests or `e10d011`) and on the lab (part LAB, clean tree): old numbers 20 passed 21 skipped / 41 passed,
new numbers read from the logs. The default suite on the clean tree: the floor may GROW because lab-only tests skip on SQLite
(collected and skipped grow by the same number, passed stays) — the head of «Sàn test» moves to the item commit ONLY when the
floor moved (old floor 1270/776/494/43 at `39e913e`), otherwise the rows stay as run 120 wrote them. The fixed acceptance
journey of part two goes into archive part B as ONE decision row (built from tmp/r121-journey.txt, placeholders {ITEM},
{KILLED} and {TOTAL} replaced from Git and the mutation log, no brace left) and ONE short sentence in field 10 of the sheet
(tmp/r121-journey-field10.txt). AD-59 stays IN_PROGRESS (part three `004_payments.sql` is not made). Counters, schedule,
«Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp», the checkpoint, the sheet (fields 5, 10, 11, 14, 15), the section 7
row, the journal row of archive part A, one decision row, three measurement rows and one lesson are updated. Sections 1, 3,
4, 5, 6 and 10 of the ledger are never edited. Every number is read by command from Git, the files or the logs of the run
(prefix `AD-59g`).
Usage: r121.py <repo> <W> [--dry] [--suite-running]"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
RUNNING = "--suite-running" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM = "AD-59g", "e10d011", "AD-59"
RELEASE = "AD-59f-release.log"  # the release log of run 120, the run before this one (the gap is measured from its release)
ABED = "abed244c30bde083a70528bcbe0930aba33cffde131e76d56769f84ae614677c"  # the newest key the lock record must still keep
OLDHEAD = "39e913e"  # the head of «Sàn test»: moves to the item commit only when the floor moved
ITEMFILES = [line.strip() for line in (W / "tmp" / "r121-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()] \
    if (W / "tmp" / "r121-item-files.txt").exists() else []
c = Closing(repo, W, DRY, "r121")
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


def stamp_of(day, hhmmss):
    y, m, d = map(int, day.split("-"))
    return datetime(y, m, d, *map(int, hhmmss.split(":")))


# --- facts: Git (zero or one item commit on top of the records of run 120) ---------------------------------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) <= 1, hist
ITEMCOMMIT = bool(hist)
CODEFULL = hist[0] if ITEMCOMMIT else git(repo, "rev-parse", "HEAD").strip()
CODE = CODEFULL[:7]
TREE = CODE if ITEMCOMMIT else PREV[:7]  # the tree the tests and the mutations ran on
assert git(repo, "rev-parse", "HEAD").strip() == CODEFULL, "nothing stands on the item commit (or on the records of run 120)"
if ITEMCOMMIT:
    assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part two tests and mutations:"), "this is the item commit of run 121"
    assert git(repo, "rev-parse", f"{CODEFULL}^").strip().startswith(PREV), "the item commit sits on the records of run 120"
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(ITEMFILES)} if ITEMCOMMIT else {})
c.fact(item_commit=CODE if ITEMCOMMIT else "none", item_files=ITEMFILES, files_count=len(ITEMFILES))
PIECE = f"ở `{CODE}`" if ITEMCOMMIT else f"đo trên cây `{PREV[:7]}` (không commit hạng mục: danh sách tệp hạng mục trống)"

# --- the test file of the item: the new lab-only test functions, read from Git, never typed ------------------------------------------------
NEWFUNCS = 0
NEWFUNC_NAMES = []
if ITEMCOMMIT:
    for name in ITEMFILES:
        added = [line[1:].rstrip("\r") for line in git(repo, "diff", "-U0", f"{PREV}..{CODEFULL}", "--", name).split("\n")
                 if line.startswith("+") and not line.startswith("+++")]
        NEWFUNC_NAMES += [m.group(1) for m in (re.match(r"def (test_\w+)", line) for line in added) if m]
    NEWFUNCS = len(NEWFUNC_NAMES)
    NEWBAL = (repo / "tests/test_billing_balance.py").read_text(encoding="utf-8")
    for name in NEWFUNC_NAMES:  # each new function stands in the committed file, read from Git
        assert re.search(rf"^def {name}\(", NEWBAL, re.M), name
    assert not re.search(r"^-def test_", git(repo, "diff", "-U0", f"{PREV}..{CODEFULL}", "--", *ITEMFILES), re.M), "no test function is removed by the item commit"
    c.fact(new_func_names=NEWFUNC_NAMES)
c.fact(new_funcs=NEWFUNCS, billing_versions=[1, 2, 3], next_versions=[1, 2, 3, 4], migrations=["migrations/billing/003_balance.sql", "migrations/billing/004_payments.sql"])

# --- the lock, the release of run 120, the gap, the model, the automation ----------------------------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]  # the run is labelled by its lock start (the write may fall on the next day)
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log(RELEASE)).group(1))["prev_release"]
PREVROW = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", c.rows[c._line("| Lượt trước |")])
assert PREVROW, PREVROW
assert stamp_of(PREVROW.group(1), PREV_RELEASE) >= stamp_of(PREVROW.group(1), PREVROW.group(3)), (PREVROW and PREVROW.groups(), PREV_RELEASE)  # the release of run 120 came after its ledger write (same day, minutes apart)
GAP = c.fact(gap=int((stamp_of(LOCKFULL.group(2), LOCKFULL.group(3)) - stamp_of(PREVROW.group(1), PREV_RELEASE)).total_seconds() // 60))["gap"]
assert 0 <= GAP <= 600, GAP
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")["calls"]
assert CALLS["before"] == CALLS["after"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation.log")
EN, STATUS = APPF["app"]["enabled"], APPF["app"]["status"]
AUTOSTAT = (W / "logs" / f"{PREFIX}-automation.log").stat()
CHECKED = APPF["app"]["checked"]
CHECKED_DAY = c.fact(checked_day=datetime.fromtimestamp(AUTOSTAT.st_mtime).strftime("%d/%m/%Y"))["checked_day"]

# --- the runtime fingerprint stays: APPROVED at the head and, with an item commit, on the committed tree; no append, no migrate ---------
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
assert "RESULT: APPROVED" in HEADCHK and "APPROVABLE" not in HEADCHK and "REFUSED" not in HEADCHK, HEADCHK[-200:]
CHECKS = ["head"]
if ITEMCOMMIT:
    COMMITTED = c.log(f"{PREFIX}-fp-check-committed.out")
    assert "RESULT: APPROVED" in COMMITTED and "APPROVABLE" not in COMMITTED and "REFUSED" not in COMMITTED, COMMITTED[-200:]
    CHECKS.append("committed")
assert not list((W / "logs").glob(f"{PREFIX}-fp-append*.out")), "this run records NO fingerprint: no append log may exist"
assert not (W / "logs" / f"{PREFIX}-lab-migrate.log").exists() and not list((W / "logs").glob(f"{PREFIX}-labver*.out")), "NO migrate and no lab version read in this run"
PYVER = c.fact(python=re.search(r"python                     : (\S+)", HEADCHK).group(1))["python"]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
FPFULL = KEYS[-1]
assert FPCOUNT == 220 and FPFULL == ABED and len(FPFULL) == 64, (FPCOUNT, FPFULL)  # the record of run 119 stands untouched
FP = FPFULL[:12]
assert FPFULL in HEADCHK and (not ITEMCOMMIT or FPFULL in COMMITTED), "the checks name the fingerprint the record keeps"
fp_row = c.rows[c._line("| Fingerprint runtime |")]
FPROW_BEFORE = fp_row
FPHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) .*?, (\d+) fingerprint trong tệp khóa", fp_row)
assert FPHEAD and FPHEAD.group(1) == FP and FPHEAD.group(4) == str(FPCOUNT), FPHEAD and FPHEAD.groups()
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, fingerprint_recorded=False, checks=CHECKS)

# --- the targeted suites on SQLite (tree PREV+tests or PREV) and on the lab (clean tree), ruff ------------------------------------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
SQLTREE = f"{PREV[:7]}+tests uncommitted={len(ITEMFILES)}" if ITEMCOMMIT else f"{PREV[:7]} uncommitted=0"
assert FIRST_SQL.startswith(f"tree {SQLTREE} | AD-59 part two tests, targeted tests on SQLite, AMC_TEST_PG unset, started "), FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith(f"tree {TREE} uncommitted=0 | AD-59 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log", tree=TREE)["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (SV, LV)  # the lab arm runs what SQLite skips
TESTLIST = [line.strip() for line in (W / "tmp" / "r121-item-tests.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert TESTLIST, "the test list of this run is empty"
OLD_FOUR = ["tests/test_billing_balance.py", "tests/test_billing.py", "tests/test_billing_invoicing.py", "tests/test_body_identifier_inventory.py"]
SAME_LIST = sorted(TESTLIST) == sorted(OLD_FOUR)  # the targeted numbers are comparable with run 120's only when the list is the same four files
c.fact(test_list=TESTLIST, same_list_as_run120=SAME_LIST, old_four=OLD_FOUR)
PREV_SQL = None  # run 120's targeted numbers (the same four test files), read in BOTH modes: the facts file names them
if SAME_LIST:
    PREV_SQL = re.search(r"(\d+) passed, (\d+) skipped", c.log("AD-59f-sqlite-1.log"))
    assert PREV_SQL, "the old targeted numbers of run 120 (the same four test files) must be readable from its log"
    c.fact(old_sqlite=[int(PREV_SQL.group(1)), int(PREV_SQL.group(2))])
if ITEMCOMMIT:  # the item-commit shape ran ruff on the whole project in part COMMIT; the no-item shape has no ruff log of this run
    assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"
    c.fact(ruff="All checks passed!")
RUFFTXT = "ruff đạt; " if ITEMCOMMIT else ""  # the no-item shape ran no ruff (part COMMIT skips it when the item list is empty)
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))

# --- the mutations of part two, measured on the lab by the in-memory driver of the tests agent --------------------------------------------
MUTLOGS = sorted((W / "logs").glob(f"{PREFIX}-mut-lab-*.log"), key=lambda p: p.stat().st_mtime)
assert MUTLOGS, "the lab mutation log of this run is missing"
MUTLOG = MUTLOGS[-1].name
MUTTXT = c.log(MUTLOG)
c.fact(mut_log=MUTLOG, mut_log_path=f"$W/logs/{MUTLOG}")
assert MUTTXT.split("\n")[0].startswith(f"tree {TREE} uncommitted=0 | mutations of part two on the lab (probe_mutate.py, in memory), started "), MUTTXT.split("\n")[0]
MUTS = re.findall(r"^mutation (\d+) \((\w+), (.*?)\): (KILLED|SURVIVED|BROKEN|SKIPPED) \| (.*)$", MUTTXT, re.M)
CTLS = re.findall(r"^control (\S+) \((.+)\): (SURVIVED|KILLED|BROKEN|SKIPPED) \| (.*)$", MUTTXT, re.M)
MUTSUM = c.fact(mutations=MUTS, controls=CTLS)["mutations"]
assert len(MUTS) >= 1 and len(CTLS) == 3, (len(MUTS), len(CTLS))
assert all(v == "KILLED" for _n, _f, _m, v, _t in MUTS) and all(v == "SURVIVED" for _t, _s, v, _e in CTLS), (MUTS, CTLS)
FUNCS_OF = c.fact(mut_funcs=sorted({f for _n, f, _m, _v, _t in MUTS}))["mut_funcs"]
BAL = (repo / "app/billing_balance.py").read_text(encoding="utf-8")
assert FUNCS_OF and all(re.search(rf"^def {f}\(", BAL, re.M) for f in FUNCS_OF), (FUNCS_OF, "the mutated functions are functions of part two (app/billing_balance.py)")
MUT_RESULT = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", MUTTXT)
assert MUT_RESULT, MUTTXT[-300:]
KILLED, TOTALM, GREEN, TOTALC = (int(MUT_RESULT.group(n)) for n in range(1, 5))
assert (KILLED, TOTALM, GREEN, TOTALC) == (len(MUTS), len(MUTS), len(CTLS), 3), MUT_RESULT.groups()
c.fact(killed=KILLED, total_mut=TOTALM, controls_green=GREEN, controls_total=TOTALC, mut_ids=[n for n, *_ in MUTS], driver="$W/tmp/q121_mutate.py")
MUTLINE = "; ".join(f"đột biến {n} ({fn}): {v}" for n, fn, _m, v, _t in MUTS)
MUTTREE = re.search(r"tree before the mutations: \[(.*)\] \| after: \[(.*)\]", MUTTXT)
assert MUTTREE and MUTTREE.group(1).strip() == MUTTREE.group(2).strip() == "", (MUTTREE and MUTTREE.groups(), "the mutations are applied in memory: the tree stays clean")
assert re.search(r"^exit=0$", MUTTXT, re.M), MUTTXT[-100:]
SQLDIR = W / "tmp" / "r121-w0" / "logs"
SQLLOGS = sorted(SQLDIR.glob(f"{PREFIX}-mut-sqlite-*.log"), key=lambda p: p.stat().st_mtime)
assert SQLLOGS, f"the SQLite arm of the mutation driver is missing under {SQLDIR}"
SQLNAME = SQLLOGS[-1].name
SQLTXT = (SQLDIR / SQLNAME).read_text(encoding="utf-8", errors="replace")
SQLRES = re.search(r"RESULT: (\d+) of (\d+) mutations killed(?:; controls that stayed green: (\d+) of (\d+))?", SQLTXT)
SQLEXITM = re.search(r"^exit=(\d+)$", SQLTXT, re.M)
assert SQLRES, (SQLNAME, SQLTXT[-200:])
SQLKILLED, SQLTOTAL = int(SQLRES.group(1)), int(SQLRES.group(2))
SQLSURV = len(re.findall(r"^mutation \d+ .*: SURVIVED \|", SQLTXT, re.M))  # a mutant of a branch that exists only on PostgreSQL stays green on SQLite
SQLSKIP = len(re.findall(r"^mutation \d+ .*: SKIPPED \|", SQLTXT, re.M))  # its killing test is lab-only and skips on SQLite
assert SQLKILLED + SQLSURV + SQLSKIP == SQLTOTAL, (SQLKILLED, SQLSURV, SQLSKIP, SQLTOTAL)
SQLEXIT = int(SQLEXITM.group(1)) if SQLEXITM else None  # the pre-lock arm was run without the wrapper: its log may carry no exit line
SQLTREEM = re.search(r"tree before the mutations: \[(.*)\] \| after: \[(.*)\]", SQLTXT)
assert SQLTREEM and SQLTREEM.group(1).strip() == SQLTREEM.group(2).strip(), (SQLNAME, "the SQLite arm must not change the tree either")
SQLWHY = (f"{SQLSURV} sống vì nhánh chỉ có ở PostgreSQL, {SQLSKIP} bỏ qua vì phép thử bắt chỉ chạy trên lab" if (SQLSURV or SQLSKIP)
          else "cả nhánh chỉ PostgreSQL cũng với tới được")
SQLVERDICT = (f"{SQLKILLED} trên {SQLTOTAL} bị bắt ({SQLWHY}), exit {SQLEXIT}" if SQLEXIT is not None else f"{SQLKILLED} trên {SQLTOTAL} bị bắt ({SQLWHY}; log không có dòng exit)")
c.fact(sql_arm_log=SQLNAME, sql_arm_path=f"$W/tmp/r121-w0/logs/{SQLNAME}", sql_arm_killed=SQLKILLED, sql_arm_total=SQLTOTAL, sql_arm_survived=SQLSURV,
       sql_arm_skipped=SQLSKIP, sql_arm_exit=SQLEXIT, sql_arm_verdict=SQLVERDICT)

# --- the default suite: the floor may GROW (lab-only tests skip on SQLite) or keep its numbers --------------------------------------------
DEFLOG = f"{PREFIX}-default-1.log"
FLOOR_ROW_BEFORE = c.rows[c._line("| Sàn test |")]
KT_ROW_BEFORE = c.rows[c._line("| Kiểm thử |")]
k = c._line("| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
assert HEADM and HEADM.group(3) == OLDHEAD and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
assert OLDFLOOR == [1270, 776, 494, 43], OLDFLOOR
if not RUNNING:
    DEFTXT = c.log(DEFLOG)
    assert DEFTXT.split("\n")[0].startswith(f"tree {TREE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), DEFTXT.split("\n")[0]
    A = c.pytest_log(DEFLOG, tree=TREE)["pytest"]
    assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"], A  # the suite finished with 0 failures
    FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
    assert FLOOR[0] == FLOOR[1] + FLOOR[2], (FLOOR, A["line"])  # 0 failed and 0 xfail: collected is passed plus skipped
    DEFSTAT = (W / "logs" / DEFLOG).stat()
    SUITE_AT = c.fact(suite_at=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%H:%M"))["suite_at"]
    SUITE_DAY = c.fact(suite_day=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%d/%m/%Y"))["suite_day"]  # may be the day after the lock
    LOCKDT = stamp_of(LOCKDAY, LOCKFULL.group(3))
    assert DEFSTAT.st_mtime >= LOCKDT.timestamp(), "the default suite ended after the lock was taken"
    c.fact(default_seconds=A["seconds"].replace(".", ","))
    FLOORMOVED = FLOOR != OLDFLOOR
    if FLOORMOVED:
        GROW = FLOOR[0] - OLDFLOOR[0]
        DPASS, DSKIP = FLOOR[1] - OLDFLOOR[1], FLOOR[2] - OLDFLOOR[2]
        assert FLOOR[0] > OLDFLOOR[0] and GROW == DPASS + DSKIP and FLOOR[1] >= OLDFLOOR[1] and FLOOR[2] >= OLDFLOOR[2] and FLOOR[3] == OLDFLOOR[3], (FLOOR, OLDFLOOR)
        assert ITEMCOMMIT and GROW >= NEWFUNCS > 0, (GROW, NEWFUNCS, "the floor grows only through the tests the item commit adds (new functions, parametrization included)")
        c.fact(floor_grow=GROW, floor_dpass=DPASS, floor_dskip=DSKIP)
        if SAME_LIST:  # the targeted run covers exactly the changed test file: its deltas must match the suite's deltas (both read from logs)
            assert (int(SV["passed"]), int(SV["skipped"])) == (int(PREV_SQL.group(1)) + DPASS, int(PREV_SQL.group(2)) + DSKIP), (SV, PREV_SQL and PREV_SQL.groups(), DPASS, DSKIP)
        if DPASS and DSKIP:
            FLOORREASON = f"thêm {DPASS} đạt và {DSKIP} bỏ qua, đều do các phép thử mới của phần hai trong `{', '.join(ITEMFILES)}`"
        elif DSKIP:
            FLOORREASON = f"bỏ qua tăng {DSKIP} vì các phép thử mới của phần hai chỉ chạy trên lab"
        else:
            FLOORREASON = f"đạt tăng {DPASS} vì các phép thử mới của phần hai chạy được trên SQLite"
        c.fact(floor_reason=FLOORREASON)
    else:
        assert not ITEMCOMMIT or NEWFUNCS == 0, (NEWFUNCS, "new test functions move the floor")
        if SAME_LIST:
            assert (int(SV["passed"]), int(SV["skipped"])) == (int(PREV_SQL.group(1)), int(PREV_SQL.group(2))), (SV, PREV_SQL and PREV_SQL.groups())
        DPASS = DSKIP = 0
        FLOORREASON = ""
else:
    RUNNING_LOG = c.log(DEFLOG)
    assert RUNNING_LOG.split("\n")[0].startswith(f"tree {TREE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), RUNNING_LOG.split("\n")[0]
    assert not re.search(r"pytest exit=", RUNNING_LOG), "the suite must not have finished in this mode"
    STARTED = c.fact(started=re.search(r"started (\d\d:\d\d:\d\d)", RUNNING_LOG.split("\n")[0]).group(1))["started"]
    y_, m_, d_ = re.search(r"on (\d{4})-(\d\d)-(\d\d)", RUNNING_LOG.split("\n")[0]).groups()
    STARTED_DAY = c.fact(started_day=f"{d_}/{m_}/{y_}")["started_day"]
    FLOORMOVED = False
    DPASS = DSKIP = 0
    FLOORREASON = ""
    c.fact(zero=0)
MODE = c.fact(mode="running" if RUNNING else "finished")["mode"]

# --- counters, schedule, items ---------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [120, 118, 2, 27, 5, 21], values
RUN = values[0] + 1
assert RUN == 121, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 122, NEXT
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [121, 119, 2, 27, 6, 22], NEW_COUNTERS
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
assert words(121) == "một trăm hai mươi mốt" and words(119) == "một trăm mười chín" and words(33) == "ba mươi ba", (words(121), words(119), words(33))
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)
ORDINAL = words_to_number(ACTIVE.group(7)) if ACTIVE else None
assert ACTIVE and (ACTIVE.group(2), ACTIVE.group(3)) == (str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ENOLD = re.search(r"Ứng dụng báo `enabled` (\d+), " + re.escape(ACTIVE.group(0)), lich)  # the enabled flag stands right before the status sentence
assert ENOLD, lich[:300]
PREV_STATUS = ACTIVE.group(1)
SAME = (PREV_STATUS == STATUS and int(ENOLD.group(1)) == EN)  # False when the schedule changed its state between the two runs
c.fact(app_enabled_before=int(ENOLD.group(1)), app_status_before=PREV_STATUS, app_enabled=EN, app_status=STATUS, app_state_same=int(SAME))
if SAME:
    ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=ORDINAL + 1)["ordinal_before"], ORDINAL + 1
    assert words(ORD_BEFORE) == ACTIVE.group(7) and ORD_AFTER == 33, (ACTIVE.group(7), ORD_AFTER)
else:  # the streak of the old state ended with the previous run; this run is the first with the new state
    ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=0)["ordinal_before"], 0
    assert words(ORD_BEFORE) == ACTIVE.group(7), (ACTIVE.group(7),)
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED})"),
        ((ACTIVE.group(0), f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại") if SAME else
         (ENOLD.group(0), f"Ứng dụng báo `enabled` {EN}, trạng thái `{STATUS}` ở đầu lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}); trước đó `enabled` {ENOLD.group(1)}, trạng thái `{PREV_STATUS}` ở đầu lượt {values[0] - 1} và lượt {values[0]}, sau {words(ORD_BEFORE)} lượt liên tiếp báo hoạt động trở lại")),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
NEW_LICH = c.rows[c._line("| Lịch |")]
LICHHEAD = (f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" if SAME else
            f"Ứng dụng báo `enabled` {EN}, trạng thái `{STATUS}` ở đầu lượt {RUN} (lượt {RUN} mở lúc {LOCK}")
assert LICHHEAD in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
LICHSTREAK = (f"lượt thứ {words(ORD_AFTER)} liên tiếp" if SAME else
              f"trạng thái `{PREV_STATUS}` ở đầu lượt {values[0] - 1} và lượt {values[0]}, sau {words(ORD_BEFORE)} lượt liên tiếp")
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and LICHSTREAK in NEW_LICH, NEW_LICH[:400]

# --- the repairs this run's full read asks for: every number counted here, before any row is rewritten -------------------------------------
# The main session fills FIXES, READNOTE and the marked slot below after its full read (the rehearsal runs with both empty).
FIXES = []          # the counted repairs of this run's full read of the ledger; printed and written to the facts
READNOTE = ""       # the report the «Lượt trước» row carries when FIXES is non-empty (filled with the main session's repairs)
VK0 = c.rows[c._line("| Việc kế |")]
CP0 = c.rows[c._line("**Checkpoint cho lượt kế")]
N118 = c.fact(r118_before=VK0.count("`$W/tmp/r118.py` cho lượt phép thử"))["r118_before"]
N119 = c.fact(r119_before=VK0.count("`$W/tmp/r119.py` cho lượt viết mã"))["r119_before"]
N117CP = c.fact(r117_cp=CP0.count("`$W/tmp/r117.py`"))["r117_cp"]
N78 = c.fact(r78_before=CP0.count("r78.py"))["r78_before"]
assert (N118, N119, N117CP, N78) == (1, 1, 1, 1), (N118, N119, N117CP, N78)  # the repairs of runs 119 and 120 stand: once each before this run edits
CLOSE_AT = "đóng ở mức L3 trong lab ở lượt 09:45 ngày 13/12/2026"  # the closing sentence of AD-07, AD-08 and AD-09 (report-only finding of run 120)
STAGE4_A = "kết thúc giai đoạn bốn module trong sandbox đã làm ở lượt 15:21 ngày 13/12/2026"
STAGE4_B = "Giai đoạn bốn module đã kết thúc ở lượt 15:21 ngày 13/12/2026"
SAME_DESC = "cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới (sàn mới, fingerprint mới, không có dòng quyết định)"
LOCK78 = "cùng giữ khóa 78 phút với lượt 109"
NCLOSE = c.fact(close_twice=VK0.count(CLOSE_AT))["close_twice"]
NS4A = c.fact(stage4_head=VK0.count(STAGE4_A))["stage4_head"]
NS4B = c.fact(stage4_tail=VK0.count(STAGE4_B))["stage4_tail"]
NDESC = c.fact(desc_twice=VK0.count(SAME_DESC))["desc_twice"]
N78CP = c.fact(lock78=CP0.count(LOCK78))["lock78"]
assert (NCLOSE, NS4A, NS4B, NDESC, N78CP) == (2, 1, 1, 2, 1), (NCLOSE, NS4A, NS4B, NDESC, N78CP)
DEC7 = c.fact(decisions_before=VK0.count("quyết định ở lưu trữ phần B;"))["decisions_before"]
LAB_ROW_NOW = c.rows[c._line("| Lab |")]
KT_ROW_NOW = c.rows[c._line("| Kiểm thử |")]
LAB_REPAIR = "dòng thanh toán ở mức 3 theo lần đọc lúc 05:48 ngày 16/12/2026"  # the repair of run 120 stands in «Lab»
KT_REPAIR = "phiếu AD-59 ở mục 8"  # the repair of run 120 stands in «Kiểm thử»
NLABFIX = c.fact(lab_repair=LAB_ROW_NOW.count(LAB_REPAIR))["lab_repair"]
NKTFIX = c.fact(kt_repair=KT_ROW_NOW.count(KT_REPAIR))["kt_repair"]
assert NLABFIX == 1 and NKTFIX == 1, (NLABFIX, NKTFIX)
c.fact(models=["$W/tmp/r119.py", "$W/tmp/r121.py", "$W/tmp/r118.py", "$W/tmp/r120.py"], driver_name="$W/tmp/q121_mutate.py")
# --- the counted repair of this run's full read: the amendment sentence of «Hạng mục đang làm» --------------------------------
trust_text(VK0, CP0)
HD0 = c.rows[c._line("| Hạng mục đang làm |")]
trust_text(HD0)
AMEND = re.search(r"Phiếu bổ sung trước mã và trước trang:(.*?)\. Việc kế:", HD0)
assert AMEND, "the amendment sentence of «Hạng mục đang làm» is not in the known form"
NAMED = c.fact(amendments_named=AMEND.group(1).count("commit phiếu `"))["amendments_named"]
_h59 = c._line(f"### {ITEM} · ")
_e59 = next(i for i in range(_h59 + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
F8 = next(r for r in c.rows[_h59:_e59] if r.startswith("| 8. "))
SHEETN = c.fact(amendments_in_sheet=len(re.findall(r"Bổ sung ở lượt \d+", F8)))["amendments_in_sheet"]
assert (NAMED, SHEETN) == (3, 4) and "4a01c99" not in AMEND.group(1), (NAMED, SHEETN)
CI119 = git(repo, "show", "-s", "--format=%ci", "4a01c99").strip()
assert git(repo, "log", "-1", "--format=%s", "4a01c99").startswith("AD-59 run 119 sheet:"), "4a01c99 is the sheet commit of run 119"
T119 = c.fact(sheet119=CI119[11:16])["sheet119"]
D119 = f"{CI119[8:10]}/{CI119[5:7]}/{CI119[0:4]}"
OLDAMEND = "trường 8, trường 11 ở lượt 01:30 ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`) và trường 8, trường 11 ở lượt 06:30 ngày 16/12/2026 (trang phần hai; commit phiếu `e6ab58f`)."
NEWAMEND = ("trường 8, trường 11 ở lượt 01:30 ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`), trường 8, trường 9, trường 11 ở lượt "
            + T119 + " ngày " + D119 + " (phần hai; commit phiếu `4a01c99`) và trường 8, trường 11 ở lượt 06:30 ngày 16/12/2026 (trang phần hai; commit phiếu `e6ab58f`).")
assert HD0.count(OLDAMEND) == 1, HD0.count(OLDAMEND)
c.swap("| Hạng mục đang làm |", OLDAMEND, NEWAMEND)
c.fact(amend_old=OLDAMEND, amend_new=NEWAMEND)
N60CP = c.fact(close60=VK0.count("đóng ở mức L3 trong lab ở lượt 114 (22:21 ngày 15/12/2026"))["close60"]
N57CP = c.fact(close57=VK0.count("đóng ở mức L3 trong lab ở lượt 10:37 ngày 14/12/2026"))["close57"]
N58CP = c.fact(close58=VK0.count("đóng ở mức L3 trong lab ở lượt 04:25 ngày 14/12/2026"))["close58"]
assert (N60CP, N57CP, N58CP) == (2, 2, 2), (N60CP, N57CP, N58CP)
FULLPG = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
NPG = c.fact(fullpg=VK0.count(FULLPG))["fullpg"]
ROWFULL = next(r for r in c.rows if "chạy lại ở lượt" in r and "cho lần đóng `AD-60`" in r)  # the risk row of section 11 that records the re-run at the closing of AD-60
trust_text(ROWFULL)
FULLPG_RUN = c.fact(fullpg_run=int(re.search(r"chạy lại ở lượt (\d+) ngày 15/12/2026 cho lần đóng `AD-60`", ROWFULL).group(1)))["fullpg_run"]
BLKHEAD = "| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"
_b = c._line(BLKHEAD)
BLK2 = c.rows[_b + 3]
NBLK = c.fact(blocker_row_cells=len(BLK2.strip()[1:-1].split("|")))["blocker_row_cells"]
assert NBLK == 4, (NBLK, BLK2[:80])
FIXES = [
    f"ở dòng «Hạng mục đang làm», câu về các lần bổ sung phiếu kể {NAMED} lần (đếm bằng lệnh) trong khi trường 8 của phiếu có {SHEETN} lần «Bổ sung ở lượt» (đếm bằng lệnh): "
    f"lần của lượt 119 (trường 8, trường 9, trường 11; commit phiếu `4a01c99`, {T119} ngày {D119}, giờ đọc từ Git) đã được thêm vào câu",
]
NTARGET = c.fact(sqlite_wording=c.rows[c._line("| Hạng mục đang làm |")].count("mục tiêu SQLite"))["sqlite_wording"]
assert NTARGET == 1, NTARGET  # the wording the reader reported; it stays as it is (report-only)
READNOTE = ("Một lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này: " + "; ".join(FIXES) + ". "
            f"Chỉ báo, chưa sửa: câu đóng của AD-07, AD-08 và AD-09 ({NCLOSE} chỗ), của AD-57, AD-58 và AD-60 (mỗi câu {N57CP} chỗ) và việc kết thúc giai đoạn bốn module "
            f"({NS4A} chỗ ở đầu dòng, {NS4B} chỗ ở cuối dòng) đều đứng trong «Việc kế» hai lần; `$W/tmp/r116.py` và `$W/tmp/r109.py` mang cùng một câu mô tả ({NDESC} chỗ); "
            f"câu «{FULLPG}» ({NPG} chỗ) chưa nói đến lần chạy lại ở lượt {FULLPG_RUN} khi đóng AD-60; câu của checkpoint về việc {LOCK78} ({N78CP} chỗ) không kiểm được từ sổ; "
            f"trường 6 của phiếu AD-59 chưa có câu trang cho phần hai; dòng thứ hai của bảng blocker ở mục 11 có {NBLK} ô cho năm cột; "
            f"cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» ({NTARGET} chỗ, câu chữ). ")
c.fact(fix_one="Một lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này")
assert not FIXES or READNOTE, "FIXES without READNOTE: the «Lượt trước» row must name the repairs"

# --- the fixed acceptance journey of part two: ONE decision row built from tmp/r121-journey.txt --------------------------------------------
JROW = (W / "tmp" / "r121-journey.txt").read_text(encoding="utf-8").rstrip("\n").rstrip("\r")
assert JROW.startswith("| ") and JROW.endswith(" |") and "\n" not in JROW, JROW[:80]
JCELLS = [cell.strip() for cell in JROW.strip("|").split(" | ")]
assert len(JCELLS) == 6, [cell[:40] for cell in JCELLS]
assert JCELLS[0] == DAY, (JCELLS[0], DAY)  # the journey day is the lock day, written day-first
JROW = JROW.replace("{ITEM}", CODE if ITEMCOMMIT else "chưa có phép thử mới").replace("{KILLED}", str(KILLED)).replace("{TOTAL}", str(TOTALM))
assert "{" not in JROW and "}" not in JROW, "the journey row still carries a placeholder"
assert str(KILLED) in JROW and str(TOTALM) in JROW, "the mutation counts stand in the journey row"
c.fact(journey_row=JROW, journey_day=JCELLS[0])
JOURNEY10 = (W / "tmp" / "r121-journey-field10.txt").read_text(encoding="utf-8").rstrip("\n").rstrip("\r")
assert JOURNEY10 and "{" not in JOURNEY10 and "|" not in JOURNEY10, JOURNEY10[:80]
c.fact(journey10=JOURNEY10)

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow; the caps of review 12 count the WHOLE run from e10d011 ----------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "Bổ sung ở lượt 120" in ROW8 and "Số ngày dùng thử" in ROW8, "the sheet amendment of run 120 stands in field 8"
assert "Lượt 120:" in ROW11 and "screens-120" in ROW11, "the test note of run 120 stands in field 11"
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == [], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}  # no sheet commit in this run
FLOOR5 = (f"Bộ mặc định mới nhất đo trên cây `{TREE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)"
          + (f"; head của «Sàn test» chuyển sang cây `{TREE}`." if FLOORMOVED else f"; head của «Sàn test» giữ cây `{OLDHEAD}`.") if not RUNNING else
          f"Bộ mặc định trên cây `{TREE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo; head của «Sàn test» giữ cây `{OLDHEAD}`.")
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): " + (f"`main` tại `{CODEFULL}` (commit phép thử và đột biến của phần hai: {len(ITEMFILES)} tệp, "
                                                         f"cha là `{PREV}` ghi sổ của lượt {values[0]}; "
                                                         f"không fingerprint mới vì không có tệp nào dưới `app/` hay `migrations/` đổi — fingerprint runtime giữ `{FP}`, {FPCOUNT} trong tệp khóa). "
                                                         if ITEMCOMMIT else
                                                         f"`main` giữ `{PREV}` (ghi sổ của lượt {values[0]}): lượt này KHÔNG có commit hạng mục — danh sách tệp hạng mục trống, không tệp nào đổi, "
                                                         f"phép thử và đột biến đo trên cây đã commit; không fingerprint mới — fingerprint runtime giữ `{FP}`, {FPCOUNT} trong tệp khóa. ")
        + FLOOR5)
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phép thử ở `{TREE}`): {KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai "
           f"({', '.join(FUNCS_OF)}) bị phép thử bắt trên lab, {GREEN} phép đối chứng không đổi gì thì xanh; cây giữ nguyên trước và sau. "
           + JOURNEY10 + " Chưa làm: phần ba.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run (no sheet amendment this run)
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
if not RUNNING:
    FIELD11_REC = (f"Lượt {RUN}: {KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai ({', '.join(FUNCS_OF)}) bị bắt trên lab bởi `q121_mutate.py` "
                   f"(đổi trong bộ nhớ), {GREEN} phép đối chứng không đổi gì thì xanh; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; "
                   + (f"bộ mặc định sàn mới {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua): {FLOORREASON}." if FLOORMOVED else
                      "bộ mặc định sàn không đổi số.")
                   + " Hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B.")
else:
    FIELD11_REC = (f"Lượt {RUN}: {KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai ({', '.join(FUNCS_OF)}) bị bắt trên lab bởi `q121_mutate.py` "
                   f"(đổi trong bộ nhớ), {GREEN} phép đối chứng không đổi gì thì xanh; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; "
                   f"bộ mặc định khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ; hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B.")
c.fact(field11_len=len(FIELD11_REC))
assert len(FIELD11_REC) <= 500, (len(FIELD11_REC))  # the whole growth of field 11 in this run (no sheet amendment this run)
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59g-*` (không kể tệp chứa token); công cụ `$W/tmp/r121.py`, `$W/tmp/r121_messages.py`, `$W/tmp/q121_mutate.py`"
        + (f", `$W/tmp/r121_item_message.py`" if ITEMCOMMIT else "")
        + f"; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))  # the sheet of AD-59 only: two ledger rows carry this prefix
OLD15 = ("Lượt 121 đo đột biến nhánh `except` của các đường của phần hai (xem trước, tín dụng) rồi chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, "
         "rồi phần ba (`004_payments.sql`).")
assert c.rows[F15].count(OLD15) == 1, c.rows[F15].count(OLD15)
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[F15]))
c.rows[F15] = c.rows[F15].replace(OLD15, f"Lượt {RUN} đo đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai {PIECE} "
                                         f"({KILLED} trên {TOTALM} bị bắt trên lab, {GREEN} phép đối chứng xanh) và chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: phần hai đủ (mã `39e913e`, trang `0bef152`, phép thử và đột biến {PIECE}, {KILLED} trên {TOTALM} đột biến, {GREEN} phép đối chứng xanh, "
        f"hành trình nghiệm thu của phần hai ở lưu trữ phần B; fingerprint giữ `{FP}`). "
        f"Lượt {NEXT} mở phần ba theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `004_payments.sql` đưa dòng thanh toán lên `[1, 2, 3, 4]`, "
        f"một fingerprint mới, nhánh lab, rồi trang phần ba.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500 and max(TOTAL.values()) <= 900, (TOTAL, GROWN)  # the caps of review 12 count the whole run
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN  # only the five fields of a closing grow here
print(f"sheet growth measured from the ledger of {PREV}: field 10 +{TOTAL['10']}, field 11 +{TOTAL['11']} characters (caps 700 and 500)")

# --- section 7: the row of AD-59 names the tests, the mutations and the fixed journey of part two ------------------------------------------
OLD_TAIL = "còn đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai và phần ba | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"phép thử và đột biến của phần hai {PIECE} (lượt {AT} ngày {WDAY}: {KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của "
        f"các hàm của phần hai đều bị bắt trên lab, {GREEN} phép đối chứng xanh; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, " + RUFFTXT +
        f"hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B); còn phần ba | IN_PROGRESS |")

# --- archive: the journal row, ONE decision row (the fixed journey of part two), three measurement rows, one lesson ------------------------
DEFFIRST = (f"Bộ mặc định trên cây sạch `{TREE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), "
            + (f"sàn mới — {FLOORREASON}; lý do ghi ở trường 11 của phiếu AD-59." if FLOORMOVED else "sàn không đổi số.")
            if not RUNNING else
            f"Bộ mặc định trên cây `{TREE}` khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác.")
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Phép thử và đột biến của phần hai AD-59 (`{TREE}`"
    + (f"; {len(ITEMFILES)} tệp hạng mục sửa: {', '.join('`' + f + '`' for f in ITEMFILES)} — thêm các phép thử của phần hai" if ITEMCOMMIT else "; không commit hạng mục — danh sách tệp hạng mục trống, không tệp nào đổi")
    + f"). {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai ({', '.join(FUNCS_OF)}) đo trên lab bằng `q121_mutate.py` đổi trong bộ nhớ: {KILLED} bị bắt, "
    f"{GREEN} phép đối chứng không đổi gì thì xanh; cây giữ nguyên trước và sau; hạng SQLite của cùng trình đột biến ở `{SQLNAME}`: {SQLVERDICT}. "
    f"Hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B (quyết định {DAY}) và chép một câu vào trường 10. "
    + DEFFIRST + f" Không gọi mô hình. "
    f"| " + (f"`{CODE}` ({len(ITEMFILES)} tệp phép thử) và commit sổ của lượt này" if ITEMCOMMIT else f"commit sổ của lượt này (không có commit hạng mục)") +
    f" | `$W/logs/AD-59g-*` (không kể tệp chứa token) | Lượt {NEXT}: mở phần ba theo phiếu — bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), "
    f"migration `004_payments.sql` đưa dòng thanh toán lên `[1, 2, 3, 4]`, một fingerprint mới, nhánh lab, rồi trang phần ba" + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
c.decision(JROW)
c.measure("| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai), SQLite rồi PostgreSQL lab, "
          + (f"cây chưa commit lúc chạy được commit ở `{CODE}`" if ITEMCOMMIT else f"cây sạch `{PREV[:7]}`, không commit hạng mục, ghi sổ của lượt trước ở `{PREV[:7]}`")
          + f", lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s"
          + f"); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); " + RUFFTXT +
          f"`auto_runtime_lock.py check` trả APPROVED ở đầu lượt" + (f" và trên cây được commit" if ITEMCOMMIT else "") + f", không append, không migrate, fingerprint giữ `{FP}` |")
c.measure(f"| Đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai AD-59 (`app/billing_balance.py`: {', '.join(FUNCS_OF)}), đo trên lab bằng `q121_mutate.py` đổi trong bộ nhớ "
          f"(`probe_mutate.py`), cây không đổi, lượt {AT} ngày {WDAY} | "
          f"{TOTALM} đột biến, {KILLED} bị bắt: {MUTLINE}; {GREEN} phép đối chứng không đổi gì thì xanh; hạng SQLite của cùng trình đột biến (`$W/tmp/r121-w0/logs/{SQLNAME}`, mới nhất): {SQLVERDICT}; "
          f"kết quả «RESULT: {KILLED} of {TOTALM} mutations killed; controls that stayed green: {GREEN} of {TOTALC}» ở `$W/logs/{MUTLOG}` |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{TREE}` (" + (f"commit của {len(ITEMFILES)} tệp phép thử" if ITEMCOMMIT else "không có commit hạng mục") + f"), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); "
              + (f"sàn mới: {FLOORREASON} (cây `{TREE}`); lý do ghi ở trường 11 của phiếu AD-59 ở mục 8; head cũ `{OLDHEAD}` ({OLDFLOOR[0]}, {OLDFLOOR[1]}, {OLDFLOOR[2]}, {OLDFLOOR[3]})."
                 if FLOORMOVED else
                 f"sàn không đổi số (các phép thử của phần hai không thêm phép thử nào mới vào bộ mặc định); head của dòng «Sàn test» giữ cây `{OLDHEAD}` ({OLDFLOOR[0]}, {OLDFLOOR[1]}, {OLDFLOOR[2]}, {OLDFLOOR[3]}).") + " |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{TREE}` (" + (f"commit của {len(ITEMFILES)} tệp phép thử" if ITEMCOMMIT else "không có commit hạng mục") + f"), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")

# --- the ledger: counters, floors (the head moves only when the floor moved), previous run, rows, checkpoint -------------------------------
c.counters(*NEW_COUNTERS, review_note)
if not RUNNING and FLOORMOVED:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{TREE}` (phép thử và đột biến của phần hai AD-59: "
           + (f"một tệp `tests/test_billing_balance.py` sửa thêm các phép thử của phần hai" if ITEMCOMMIT else "không tệp nào đổi")
           + f"; không tệp nào dưới `app/` hay `migrations/` đổi, fingerprint runtime giữ `{FP}`): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). "
           f"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): {FLOORREASON} (phần hai của AD-59); lý do ghi ở trường 11 của phiếu AD-59 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEADM = re.search(r"Mặc định (\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(lần đạt sàn gần nhất: lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, ([^;)]*); ", kt)
    assert KHEADM and (int(KHEADM.group(1)), int(KHEADM.group(2)), int(KHEADM.group(3)), int(KHEADM.group(4))) == tuple(OLDFLOOR) and KHEADM.group(7) == HEADM.group(3), KHEADM and KHEADM.groups()
    KHEAD = KHEADM.group(0)
    c.swap("| Kiểm thử |", KHEAD, f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{TREE}`, "
           f"sàn mới sau khi thêm các phép thử của phần hai AD-59; lượt {KHEADM.group(5)} ngày {KHEADM.group(6)}, cây `{KHEADM.group(7)}`, {KHEADM.group(8)}); ")
else:
    assert c.rows[c._line("| Sàn test |")] == FLOOR_ROW_BEFORE, "the head of «Sàn test» stays (sàn không đổi số)"
    assert c.rows[c._line("| Kiểm thử |")] == KT_ROW_BEFORE, "the row «Kiểm thử» stays (sàn không đổi số)"
assert c.rows[c._line("| Fingerprint runtime |")] == FPROW_BEFORE, "the row «Fingerprint runtime» stays (no record in this run)"

# --- the agents of this run (their usage files appear in <W>/tmp the moment each one finishes; whichever exists is named) ----------------
FAILED, ERRKIND, PARKED = {}, {}, {}  # an agent with another status than completed is named with its status; a parked one (stopped by the main session) with the totals the system reported


def agent(name):
    path = W / "tmp" / name
    if not path.exists():
        return None
    meta = json.loads(path.read_text(encoding="utf-8"))
    if meta.get("status") == "parked" and meta.get("totalTokens") is not None and meta.get("totalToolUseCount") is not None:
        key = name.split("-")[1]
        PARKED[key] = c.fact(**{key + "_status": "parked"})[key + "_status"]
        return c.fact(**{key + "_tokens": meta["totalTokens"], key + "_tools": meta["totalToolUseCount"]})
    if meta.get("status") != "completed" or meta.get("totalTokens") is None:
        assert meta.get("status") and meta.get("error"), (name, meta.get("status"))  # a failed agent is reported, never hidden
        kind = "hết hạn mức sử dụng của tài khoản mô hình" if "Usage limit reached" in meta["error"] else "lỗi khác"
        key = name.split("-")[1]
        FAILED[key] = c.fact(**{key + "_status": meta["status"], key + "_error": kind})[key + "_status"]
        ERRKIND[key] = kind
        return None
    return c.fact(**{name.split("-")[1] + "_tokens": meta["totalTokens"], name.split("-")[1] + "_tools": meta["totalToolUseCount"]})


READER, TESTSW, RECORDER = agent("r121-agent-meta.json"), agent("r121-tests-agent-meta.json"), agent("r121-records-agent-meta.json")
assert READER or TESTSW or RECORDER, "at least one agent usage file of this run must exist"
READ_LINES = len((W / "tmp" / "r121-ledger-w.txt").read_text(encoding="utf-8").splitlines()) if (W / "tmp" / "r121-ledger-w.txt").exists() else 0
c.fact(read_lines=READ_LINES)
REPAIRS_TEXT, REH = "", None  # the pre-lock lab rehearsal of the main session on the code clone (its three logs), when they exist
_w0 = W / "tmp" / "r121-w0" / "logs"
if all((_w0 / _n).exists() for _n in ("AD-59g-lab-rehearsal-1.log", "AD-59g-lab-rehearsal-3.log", "AD-59g-mut-lab-rehearsal-1.log")):
    _r1 = re.search(r"(\d+) failed, (\d+) passed in", (_w0 / "AD-59g-lab-rehearsal-1.log").read_text(encoding="utf-8", errors="replace"))
    _r3 = re.search(r"(\d+) passed in", (_w0 / "AD-59g-lab-rehearsal-3.log").read_text(encoding="utf-8", errors="replace"))
    _rm = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", (_w0 / "AD-59g-mut-lab-rehearsal-1.log").read_text(encoding="utf-8", errors="replace"))
    assert _r1 and _r3 and _rm, "the pre-lock rehearsal logs are not in the known shape"
    RF, RP, RA, RK, RT, RC_, RN = (int(x) for x in _r1.groups() + _r3.groups() + _rm.groups())
    REH = c.fact(reh_failed=RF, reh_passed_before=RP, reh_passed_after=RA, reh_killed=RK, reh_total=RT, reh_controls=RC_, reh_controls_n=RN)
    REPAIRS_TEXT = (f"trước khóa, phiên chính tập dượt nhánh lab trên bản sao: lần đầu {RP} đạt và {RF} lỗi ở hai phép thử chỉ lab; phiên chính sửa hai chỗ "
                    f"(câu INSERT của đối thủ gửi qua psycopg thô phải dùng tham số %s, và id của dòng tín dụng lấy từ thân JSON của câu trả lời), "
                    f"lần sau {RA} đạt và {RK} trong {RT} đột biến bị bắt với {RC_} trong {RN} phép đối chứng xanh; ")
AGENTS_TEXT = ""
if READER:
    WRAPPED = f"({READ_LINES} dòng bọc; " if READ_LINES else "("
    AGENTS_TEXT += f"Sổ đọc trọn bởi một tác tử chỉ đọc {WRAPPED}{READER['agent_tokens']} token và {READER['agent_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += "Sổ đọc trọn của lượt này do một tác tử chỉ đọc làm, tệp sử dụng của nó chưa có lúc ghi sổ; "
if TESTSW:
    AGENTS_TEXT += (f"phép thử và đột biến của phần hai do một tác tử viết trên bản sao, không phải trong repo thật ({TESTSW['tests_tokens']} token và {TESTSW['tests_tools']} lần dùng công cụ; "
                    f"tác tử đó không có lab — nhánh lab của phép thử và trình đột biến do phiên chính chạy dưới khóa); " + REPAIRS_TEXT)
elif "tests" in FAILED:
    AGENTS_TEXT += (f"phép thử và đột biến của phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó ghi trạng thái `{FAILED['tests']}` vì {ERRKIND['tests']}, "
                    "không có số token vì bị dừng giữa chừng); phiên chính đọc và vá tệp phép thử trên bản sao, chạy nhánh lab và trình đột biến dưới khóa rồi tập dượt pha khóa trước khi lấy khóa; ")
else:
    AGENTS_TEXT += ("phép thử và đột biến của phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó chưa có lúc ghi sổ; tác tử đó không có lab — "
                    "nhánh lab của phép thử và trình đột biến do phiên chính chạy dưới khóa); ")
if RECORDER and "records" in PARKED:
    NREH = c.fact(records_rehearsals=len(list((W / "tmp").glob("r121-rehearse-*.log"))))["records_rehearsals"]
    AGENTS_TEXT += (f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ theo thông báo của hệ thống; "
                    f"tệp sử dụng ghi trạng thái `parked`: phiên chính dừng nó sau {NREH} lần tập dượt của một hình dạng và tự làm phần còn lại — lỗi gieo, hình dạng thứ hai, công cụ bằng chứng); ")
elif RECORDER:
    AGENTS_TEXT += f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += ("script chốt của lượt do một tác tử viết trên bản sao (tệp sử dụng của nó chưa có lúc ghi sổ); "
                    "phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa rồi vá và tập dượt trên bản sao tạm trước khi lấy khóa; ")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Phép thử và đột biến của phần hai AD-59 {PIECE}: "
    f"{TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai ({', '.join(FUNCS_OF)}) đo trên lab bằng `q121_mutate.py` (đổi trong bộ nhớ): {KILLED} bị bắt, "
    f"{GREEN} phép đối chứng xanh; hạng SQLite của cùng trình đột biến ở `{SQLNAME}`: {SQLVERDICT}; "
    f"phép thử nhắm tới SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B (quyết định {DAY}) và chép một câu vào trường 10; " + RUFFTXT +
    f"không fingerprint mới, không migrate, fingerprint runtime giữ `{FP}` ({FPCOUNT} trong tệp khóa). "
    + READNOTE
    + (f"Bộ mặc định trên cây `{TREE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), "
       + (f"sàn mới — {FLOORREASON}, head của «Sàn test» chuyển sang cây `{TREE}`. " if FLOORMOVED else f"sàn không đổi số, head của «Sàn test» giữ cây `{OLDHEAD}`. ")
       if not RUNNING else
       f"Bộ mặc định trên cây `{TREE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
    + AGENTS_TEXT + f"ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
HD_ANCHOR = "ba hành trình Chromium đạt; mục tiêu SQLite 20 đạt 21 bỏ qua, PostgreSQL lab 41 đạt; ruff đạt; không fingerprint mới — fingerprint runtime giữ `abed244c30bd`). Phiếu bổ sung"
assert hd.count(HD_ANCHOR) == 1, hd.count(HD_ANCHOR)
c.swap(HD, HD_ANCHOR,
       f"ba hành trình Chromium đạt; mục tiêu SQLite 20 đạt 21 bỏ qua, PostgreSQL lab 41 đạt; ruff đạt; không fingerprint mới — fingerprint runtime giữ `{FP}`), phép thử và đột biến của phần hai {PIECE} từ lượt {AT} ngày {WDAY} "
       f"({KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai — {', '.join(FUNCS_OF)} — bị bắt trên lab bằng `q121_mutate.py` đổi trong bộ nhớ, {GREEN} phép đối chứng không đổi gì thì xanh; "
       f"SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; " + RUFFTXT + f"hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B). Phiếu bổ sung")
HD_PLAN = "Việc kế: lượt 121 đo đột biến nhánh `except` của các đường của phần hai (xem trước, tín dụng) rồi chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, rồi phần ba."
assert hd.count(HD_PLAN) == 1, hd.count(HD_PLAN)
c.swap(HD, HD_PLAN,
       f"Việc kế: lượt {NEXT} mở phần ba theo phiếu — bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `004_payments.sql` đưa dòng thanh toán lên `[1, 2, 3, 4]`, "
       f"một fingerprint mới, nhánh lab, rồi trang phần ba.")
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = ("`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:13 ngày 16/12/2026, "
          "bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026, bổ sung phần hai ở lượt 04:55 ngày 16/12/2026, bổ sung trang phần hai ở lượt 06:30 ngày 16/12/2026), 8 quyết định ở lưu trữ phần B;")
assert vk.count(OPEN59) == 1, vk.count(OPEN59)
c.swap(VK, OPEN59, f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:13 ngày 16/12/2026, "
                   f"bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026, bổ sung phần hai ở lượt 04:55 ngày 16/12/2026, bổ sung trang phần hai ở lượt 06:30 ngày 16/12/2026; "
                   f"hành trình nghiệm thu cố định của phần hai chốt ở lượt {AT} ngày {WDAY}), 9 quyết định ở lưu trữ phần B;")
PLAN = re.search(r"Việc kế: lượt 121 lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần hai \(xem trước, tín dụng\) và chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, rồi phần ba theo phiếu "
                 r"\(trang phần hai ở `0bef152` từ lượt 06:41 ngày 16/12/2026: mẫu dùng thử, thẻ «Dùng thử: đến …», mục «Xem trước khi đổi gói», mục «Tín dụng»; phần hai có mã ở `39e913e`, phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `84c635d`; "
                 r"mẫu `\$W/tmp/r118\.py` cho lượt phép thử và đột biến của một phần đã mở và `\$W/tmp/r119\.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới; "
                 r"các mẫu khác của dòng này đứng ở danh sách mẫu chung, mỗi mẫu một câu\);", vk)
assert PLAN, "the run-121 plan sentence of «Việc kế» is not in the known form"
c.swap(VK, PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi mở phần ba theo phiếu (bổ sung trường 8, trường 9, trường 11 trước mã: tên bảng, hàm, tệp phép thử; migration `004_payments.sql` đưa dòng thanh toán lên `[1, 2, 3, 4]`, "
                          f"một fingerprint mới, nhánh lab, rồi trang phần ba; phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến {PIECE} từ lượt {AT} ngày {WDAY}, phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `84c635d`; "
                          f"mẫu `$W/tmp/r119.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới, `$W/tmp/r121.py` và `$W/tmp/r118.py` cho lượt phép thử và đột biến của một phần đã mở, "
                          "`$W/tmp/r120.py` cho lượt vẽ trang của một phần đã mở; "
                          "các mẫu khác của dòng này đứng ở danh sách mẫu chung, mỗi mẫu một câu);")
VKNEW = c.rows[c._line(VK)]
assert VKNEW.count("`$W/tmp/r119.py` cho lượt viết mã") == 1 and VKNEW.count("`$W/tmp/r121.py` và `$W/tmp/r118.py` cho lượt phép thử") == 1 and VKNEW.count("`$W/tmp/r120.py` cho lượt vẽ trang") == 1, "the three model sentences stand once each"
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): phép thử và đột biến của phần hai AD-59 (`{TREE}`): {KILLED} trong {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh, hành trình nghiệm thu của phần hai chốt ở lưu trữ phần B "
       f"(SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt)" + (f", bộ mặc định sàn mới {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua)" if (not RUNNING and FLOORMOVED) else ", bộ mặc định sàn không đổi số" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 121 lấy khóa bằng mã `AD-59` \(đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; phần hai có mã ở `39e913e`, trang phần hai ở `0bef152` từ lượt 06:41 ngày 16/12/2026: "
                 r"mẫu đăng ký với ô dùng thử, thẻ «Dùng thử: đến …», mục «Xem trước khi đổi gói», mục «Tín dụng», ba hành trình Chromium; không fingerprint mới vì tệp tĩnh và phép thử nằm ngoài fingerprint\) "
                 r"và đo đột biến nhánh `except` của các đường của phần hai \(xem trước, tín dụng\) rồi chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, rồi phần ba", cp)
RUN120ROW = ("Lượt 120 bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang, và vẽ trang phần hai ở `0bef152` (mẫu đăng ký với ô dùng thử, thẻ «Dùng thử: đến …», mục «Xem trước khi đổi gói» không ghi gì, mục «Tín dụng»). ")
LICHCP = (f"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi" if SAME else
          f"Lịch: ứng dụng báo `enabled` {ENOLD.group(1)}, `{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi")
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEGIN = re.search(r"Bắt đầu bằng: phiếu `AD-59` ở mục 8 \(trường 8: trang phần hai với mẫu dùng thử, mục xem trước và mục tín dụng; trường 10: kết quả của trang và hành trình\), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` \(mã\), `802bb3b` \(trang\), `84c635d` \(phép thử và đột biến\), phần hai có mã ở `39e913e`, trang phần hai ở `0bef152`: "
                  r"`app/static/` \(trang phần hai\), `tests/browser_billing\.py`, `tests/test_billing_balance\.py`, "
                  r"`\$W/tmp/r119\.py` \(lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới\), "
                  r"`\$W/tmp/r117\.py` \(lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có: mục mới của trang, sàn không đổi số, một fingerprint mới\), "
                  r"`\$W/tmp/r118\.py` \(lượt phép thử và đột biến của một phần đã mở\), "
                  r"`\$W/tmp/r116\.py` \(lượt viết mã của một phần đã mở kèm migration và phiên bản mới\)\.", cp)
assert PRIO and BEGIN and cp.count(RUN120ROW) == 1 and cp.count(LICHCP) == 1 and cp.count(AUTOCHECK) == 1, (bool(PRIO), bool(BEGIN), cp.count(RUN120ROW), cp.count(LICHCP), cp.count(AUTOCHECK))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
P59 = ("phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến " + PIECE + f" từ lượt {AT} ngày {WDAY}: {KILLED} trên {TOTALM} đột biến bị bắt trên lab, {GREEN} đối chứng xanh, hành trình nghiệm thu của phần hai chốt ở lưu trữ phần B")
for old, new in (
        ("rồi phần ba (`004_payments.sql`); bảng điều khiển", "rồi phần ba; bảng điều khiển"),  # the migration is named in the new priority sentence
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; {P59}) "
                        f"và mở phần ba theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `004_payments.sql` đưa dòng thanh toán lên `[1, 2, 3, 4]`, một fingerprint mới, nhánh lab, rồi trang phần ba"
                        + (RUNNING_NOTE if RUNNING else "")),
        (RUN120ROW, f"Lượt {RUN} đo đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai {PIECE} ({KILLED} trên {TOTALM} bị bắt trên lab, {GREEN} đối chứng xanh), chốt hành trình nghiệm thu cố định của phần hai ở lưu trữ phần B. " + RUN120ROW),
        (LICHCP, f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi" if SAME else
                f"Lịch: ứng dụng báo `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN}, trước đó `{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        (BEGIN.group(0), f"Bắt đầu bằng: phiếu `AD-59` ở mục 8 (bổ sung trường 8, trường 9, trường 11 cho phần ba trước mã: tên bảng, hàm và tệp phép thử), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` (mã), `802bb3b` (trang), `84c635d` (phép thử và đột biến), phần hai đủ ở `39e913e` (mã), `0bef152` (trang), phép thử và đột biến của phần hai {PIECE}; phần ba chưa viết mã, khi viết sẽ thêm "
                         "`migrations/billing/004_payments.sql`, `tests/test_billing_payments.py`, với các mẫu "
                         f"`$W/tmp/r119.py` (lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới), `$W/tmp/r120.py` (lượt vẽ trang của một phần đã mở), "
                         f"`$W/tmp/r121.py` và `$W/tmp/r118.py` (lượt phép thử và đột biến của một phần đã mở), `$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"
assert CPNEW.count("`$W/tmp/r120.py`") == 1 and CPNEW.count("`$W/tmp/r117.py`") == 0, "the page-run model of the checkpoint is now r120.py (r117 moved to the general list of «Việc kế»)"
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in CPNEW
assert RUN120ROW in CPNEW and CPNEW.index(f"Lượt {RUN} đo đột biến") < CPNEW.index(RUN120ROW), "the run-121 sentence stands before the run-120 sentence"
REHLOGS = len(list((W / "tmp").glob("r121-rehearse-*.log")))  # the rehearsals of the records agent, counted from the folder
REHNOTE = f"{c.fact(records_rehearsals=REHLOGS)['records_rehearsals']} lần liên tiếp " if REHLOGS else ""
LESSON_TEXT = ("Một phép thử chỉ chạy trên môi trường đích phải được chạy thật trên môi trường đó trước khi kết luận: tác tử không có lab viết hai phép thử chỉ lab đều đỏ trên PostgreSQL (câu INSERT của đối thủ gửi qua psycopg thô mang tham số của SQLAlchemy; id của dòng lấy từ một câu trả lời chưa đọc thân), và tác tử đó viết trong báo cáo rằng mình chưa kiểm được; lần tập dượt nhánh lab trước khóa trên bản sao bắt hai lỗi đó ngay ở lần chạy đầu, và lần đo sau đó bắt đủ mọi đột biến. Một tác tử chốt sửa mỗi lần tập một vài khẳng định, " + REHNOTE + "mà chưa tới hình dạng thứ hai: dừng nó ở một trạng thái ổn định, lấy báo cáo, và tự làm phần còn lại. Lượt 121.")
c.lesson(LESSON_TEXT)
FACTS = {"run": RUN, "label": PREFIX, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": ("tests and mutations of part two (" + (f"{len(ITEMFILES)} item files committed" if ITEMCOMMIT else "NO item commit — the item file list was empty, the records go straight onto the records of run 120")
                  + "; the except/refusal mutations of the part-two functions measured on the lab in memory; the fixed acceptance journey of part two in archive part B; no app change, no fingerprint, no migration)"),
         "mode": MODE, "head": CODE, "head_full": CODEFULL, "item_commit": CODE if ITEMCOMMIT else "none", "tree": TREE, "prev": PREV,
         "files": sorted(ITEMFILES), "files_count": len(ITEMFILES), "new_funcs": NEWFUNCS, "new_func_names": NEWFUNC_NAMES,
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"], "app_before": {"enabled": int(ENOLD.group(1)), "status": PREV_STATUS, "state_same": SAME},
         "counters_before": values, "counters_after": NEW_COUNTERS, "items": {"total": len(items), "done": DONE, "tally": tb},
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"], "test_list": TESTLIST, "same_list_as_run120": SAME_LIST,
                   "old_sqlite": ([int(PREV_SQL.group(1)), int(PREV_SQL.group(2))] if SAME_LIST else None)},
         "mutations": {"killed": KILLED, "total": TOTALM, "controls_green": GREEN, "controls_total": TOTALC, "functions": FUNCS_OF,
                       "verdicts": {n: v for n, _f, _m, v, _t in MUTS}, "rows": [[n, fn, v] for n, fn, _m, v, _t in MUTS], "control_verdicts": {t: v for t, _s, v, _e in CTLS},
                       "log": MUTLOG, "log_path": f"$W/logs/{MUTLOG}", "exit": 0, "tree_unchanged": True,
                       "sqlite_arm": {"log": SQLNAME, "path": f"$W/tmp/r121-w0/logs/{SQLNAME}", "killed": SQLKILLED, "total": SQLTOTAL, "survived": SQLSURV, "skipped": SQLSKIP, "exit": SQLEXIT},
                       "driver": "$W/tmp/q121_mutate.py"},
         "journey": {"day": JCELLS[0], "cells": JCELLS, "row_source": "$W/tmp/r121-journey.txt", "field10_source": "$W/tmp/r121-journey-field10.txt",
                     "field10_text": JOURNEY10, "field10_len": len(JOURNEY10), "decision_added": True},
         "fingerprint": {"recorded": False, "fp": FP, "full": FPFULL, "count": FPCOUNT, "python": PYVER, "checks": CHECKS, "append": False},
         "next_run": NEXT, "next_review_run": int(sched.group(5)), "next_r32": int(ra32.group(4)),
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10), "field11_len": len(FIELD11_REC),
         "agents": {"reader": READER, "tests": TESTSW, "records": RECORDER, "wrapped_lines": READ_LINES, "failed": {k: {"status": FAILED[k], "error": ERRKIND[k]} for k in FAILED}, "parked": sorted(PARKED), "pre_lock_rehearsal": REH, "amend_new": NEWAMEND},
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"],
                      "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR, "old_head": OLDHEAD, "floor_moved": FLOORMOVED,
                      "grow": FLOOR[0] - OLDFLOOR[0] if FLOORMOVED else 0, "floor_dpass": DPASS, "floor_dskip": DSKIP} if not RUNNING else
                     {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 122 records the result before any other code"}),
         "fixes": FIXES,
         "fixes_numbers": {"r118_before": N118, "r119_before": N119, "r117_cp": N117CP, "r78_before": N78, "close_twice": NCLOSE, "stage4_head": NS4A,
                           "stage4_tail": NS4B, "desc_twice": NDESC, "lock78": N78CP, "lab_repair": NLABFIX, "kt_repair": NKTFIX, "decisions_before": DEC7}}
print("FIXES:", *FIXES, sep="\n  ") if FIXES else print(f"FIXES: none yet (the main session fills it; counts before the edit: r118 {N118}, r119 {N119}, r117-cp {N117CP}, r78 {N78}, "
                                                        f"close {NCLOSE}, stage4 {NS4A}/{NS4B}, desc {NDESC}, lock78 {N78CP}, lab-repair {NLABFIX}, kt-repair {NKTFIX})")
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
