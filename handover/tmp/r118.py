"""Run 118 (AD-59d, item AD-59): the closing script of a TESTS AND MUTATIONS RUN — part one of AD-59 is completed with tests
and a measurement, and its acceptance journey is fixed. ONE commit exists before this script: the item commit, exactly
`tests/test_billing_invoicing.py` (four new lab-only test functions through the new fixture `lab`: the PostgreSQL arm alone —
a rival's write between the API's read and its write raises SQLSTATE 55000, the API answers 409 and the loser records nothing;
a failure of another kind, SQLSTATE 08006, is NOT turned into a 409: the request fails with 500 and nothing is recorded).
NOTHING under `app/` changes, so the runtime fingerprint STAYS (number 219, `e63a9293b3a9`): NO check-append, NO migrate —
`auto_runtime_lock.py check` must answer APPROVED at the head of the run and again in part LAB. There is NO sheet commit in this
run (field 11 already asked for these tests). The ten mutations of the three `except` branches of the writing routes (four in
`add_tax_rate`, three in `issue_invoice`, three in `void_invoice`) are applied IN MEMORY by `probe_mutate.py` and measured on the
lab; three null-mutation controls must stay green. The floor MOVES to a NEW head: the default suite gains the four lab-only
functions as skips (1257 / 769 / 488 / 43), and the reason of the higher skipped count is written in the sheet (field 11) and in
the floor row. AD-59 stays IN_PROGRESS (parts two and three are not made); the fixed acceptance journey of part one goes into
archive part B as ONE decision row (decided 15/12/2026: each part closes with one fixed journey).
Counters, schedule, «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp», the floor rows (finished only), the checkpoint, the
sheet (fields 5, 10, 11, 14, 15), the section 7 row, the journal row of archive part A, one decision row, three measurement rows
and one lesson are updated. The «Fingerprint runtime» row is NOT touched. Every number is read by command from Git, the files or
the logs of the run (prefix `AD-59d`).
Usage: r118.py <repo> <W> [--dry] [--suite-running]"""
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

PREFIX, PREV, ITEM = "AD-59d", "3e48298", "AD-59"
RELEASE = "AD-59c-release.log"  # the release log of run 117, the run before this one (the gap is measured from its release)
FILES = ["tests/test_billing_invoicing.py"]
c = Closing(repo, W, DRY, "r118")
AT = c.clock()["at"]
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]  # the write may fall on the day after the lock
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
FIXES = []  # the counted repairs of this run's read of the ledger; printed and written to the facts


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


# --- facts: Git (the item commit on top of the records commit of run 117; no sheet commit in this run) ---------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 1, hist
CODEFULL = hist[0]
CODE = CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part one tests:"), "this is the item commit of run 118"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip().startswith(PREV), "the item commit sits on the records of run 117"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(FILES)})  # exactly ONE file: the test file of part one

# --- the test file: four new lab-only functions, read from Git, never typed -------------------------------------------------------------
TEST_OLD = git(repo, "show", f"{PREV}:tests/test_billing_invoicing.py")
TEST_NEW = (repo / "tests/test_billing_invoicing.py").read_text(encoding="utf-8")
FUNCS_OLD = len(re.findall(r"^def test_\w+", TEST_OLD, re.M))
FUNCS_NEW = len(re.findall(r"^def test_\w+", TEST_NEW, re.M))
NEWFUNCS = c.fact(new_funcs=FUNCS_NEW - FUNCS_OLD)["new_funcs"]
assert NEWFUNCS == 4, NEWFUNCS
for name in ("test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_rate", "test_a_database_failure_of_another_kind_is_not_a_refusal_on_an_issue", "test_a_database_failure_of_another_kind_is_not_a_refusal_on_a_void"):
    assert re.search(rf"^def {name}\(", TEST_NEW, re.M), name
assert "def test_a_write_that_lost_the_race_is_refused_and_the_loser_records_nothing" in TEST_NEW
assert TEST_NEW.count("def lab(") == 1 and 'AMC_TEST_PG") != "1"' in TEST_NEW.replace("'", '"'), "the lab fixture skips without AMC_TEST_PG"
assert "08006" in TEST_NEW and 'sqlstate' in TEST_NEW, "the failure of another kind carries SQLSTATE 08006"
c.fact(sqlstate_race=55000, sqlstate_other="08006", refused409=409, refused404=404, px=[1440, 820, 390])

# --- the lock, the release of run 117, the gap, the model, the automation ----------------------------------------------------------------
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

# --- the runtime fingerprint stays: APPROVED at the head of the run and again in part LAB, no append, no migrate -------------------------
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
LABCHK = c.log(f"{PREFIX}-fp-check.out")
assert "RESULT: APPROVED" in HEADCHK and "RESULT: APPROVED" in LABCHK, (HEADCHK[-200:], LABCHK[-200:])
assert "REFUSED" not in HEADCHK and "REFUSED" not in LABCHK and "APPROVABLE" not in HEADCHK and "APPROVABLE" not in LABCHK, "nothing to record: app/ and migrations/ are unchanged"
assert not (W / "logs" / f"{PREFIX}-fp-append.out").exists(), "this run must NOT append a fingerprint"
assert not (W / "logs" / f"{PREFIX}-lab-migrate.log").exists(), "this run must NOT migrate the lab"
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
FPKEEP = c.fact(fp_keep=KEYS[-1][:12], fp_count=FPCOUNT)["fp_keep"]
assert FPCOUNT == 219 and FPKEEP == "e63a9293b3a9", (FPCOUNT, FPKEEP)  # the fingerprint of run 117, unchanged
fp_row = c.rows[c._line("| Fingerprint runtime |")]  # this run NEVER touches the row; the head below is run 117's
assert fp_row.startswith("| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `") and f"`{FPKEEP}`" in fp_row[:160] \
    and f"{FPCOUNT} fingerprint trong tệp khóa" in fp_row and "trước đó fingerprint `ca75c9b93a41`" in fp_row, fp_row[:220]
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(fp_row))  # the untouched row's numbers stay readable

# --- the targeted suites on both branches (the item commit is not made yet when they run: tree PREV+tests, uncommitted=1) ---------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
assert FIRST_SQL.startswith(f"tree {PREV}+tests uncommitted=1 | AD-59 part one, targeted tests on SQLite, AMC_TEST_PG unset, started "), FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith(f"tree {PREV}+tests uncommitted=1 | AD-59 part one, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log")["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (SV, LV)  # the lab arm runs what SQLite skips
PREV_SQL = re.search(r"(\d+) passed, (\d+) skipped", c.log("AD-59c-sqlite-1.log"))
assert PREV_SQL and int(PREV_SQL.group(1)) == int(SV["passed"]) and int(PREV_SQL.group(2)) == int(SV["skipped"]) - NEWFUNCS, (PREV_SQL and PREV_SQL.groups(), SV)
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))

# --- the mutations of the three except branches, measured on the lab by the in-memory probe ----------------------------------------------
MUTTXT = c.log(f"{PREFIX}-mutate.log")
assert MUTTXT.split("\n")[0].startswith(f"tree {PREV}+tests uncommitted=1 | mutations of the except branches of app/billing_invoicing.py in memory (probe_mutate.py), started "), MUTTXT.split("\n")[0]
MUTS = re.findall(r"mutation (\d+) \((\w+), (.*?)\): (KILLED|SURVIVED|SKIPPED|BROKEN) \| pytest exit (\d+)", MUTTXT)
CTLS = re.findall(r"control (\S+) \((\S+), no change at all\): (SURVIVED|KILLED|SKIPPED|BROKEN) \| pytest exit (\d+)", MUTTXT)
MUTSUM = c.fact(mutations=MUTS, controls=CTLS)["mutations"]
assert len(MUTS) == 10 and len(CTLS) == 3, (len(MUTS), len(CTLS))
assert all(v == "KILLED" for _n, _f, _m, v, _e in MUTS) and all(v == "SURVIVED" for _t, _s, v, _e in CTLS), (MUTS, CTLS)
FUNCS_OF = c.fact(mut_funcs=sorted({f for _n, f, _m, _v, _e in MUTS}))["mut_funcs"]
assert FUNCS_OF == ["add_tax_rate", "issue_invoice", "void_invoice"], FUNCS_OF
MUT_RESULT = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", MUTTXT)
assert MUT_RESULT, MUTTXT[-300:]
KILLED, TOTALM, GREEN, TOTALC = (int(MUT_RESULT.group(n)) for n in range(1, 5))
assert (KILLED, TOTALM, GREEN, TOTALC) == (len(MUTS), 10, len(CTLS), 3), MUT_RESULT.groups()
c.fact(killed=KILLED, total_mut=TOTALM, controls_green=GREEN, controls_total=TOTALC, mut_ids=[n for n, *_ in MUTS])
# Each variant's outcome, read from the driver's line (the trace file holds the last variant only): a mutant is killed when the
# test is red on the arm its mutated line belongs to; on the other arm the line is not on the path.
ARMS = {int(n): v for n, v in re.findall(r"^mutation (\d+) \(\w+, .*?\): KILLED \| pytest exit \d+ \| (.*)$", MUTTXT, re.M)}
assert len(ARMS) == 10, ARMS
pg = sorted(n for n, v in ARMS.items() if "test_probe[postgres] red" in v and "test_probe[sqlite] red" not in v)
lite = sorted(n for n, v in ARMS.items() if "test_probe[sqlite] red" in v and "test_probe[postgres] red" not in v)
both = sorted(n for n, v in ARMS.items() if "test_probe[sqlite] red" in v and "test_probe[postgres] red" in v)
alone = sorted(n for n, v in ARMS.items() if v == "test_probe red")
assert sorted(pg + lite + both + alone) == list(range(1, 11)) and not both, (pg, lite, both, alone)
c.fact(arms={"postgres_only": pg, "sqlite_only": lite, "lab_only": alone})
ARMSNOTE = (f"đỏ ở nhánh PostgreSQL của fixture `api`: đột biến {', '.join(map(str, pg))}; đỏ ở nhánh SQLite: đột biến {', '.join(map(str, lite))}; "
            f"đỏ ở phép thử chỉ chạy trên lab: đột biến {', '.join(map(str, alone))} (đột biến {', '.join(map(str, sorted(pg + lite)))} chạy trên cả hai nhánh: mỗi dòng bị đổi nằm ở một nhánh của route, nên nhánh kia còn xanh)")
MUTLINE = "; ".join(f"đột biến {n} ({fn}): {v}" for n, fn, _m, v, _e in MUTS)
MUTTREE = re.search(r"tree before the mutations: \[(.*)\] \| after: \[(.*)\]", MUTTXT)
assert MUTTREE and MUTTREE.group(1).strip("'") == MUTTREE.group(2).strip("'") == " M tests/test_billing_invoicing.py", MUTTREE and MUTTREE.groups()
assert re.search(r"^mutate exit=0$", MUTTXT, re.M), MUTTXT[-100:]

# --- the default suite: finished (the floor head moves to a NEW floor) or still running (the floor rows stay) ----------------------------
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
    LOCKDT = stamp_of(LOCKDAY, LOCKFULL.group(3))
    assert DEFSTAT.st_mtime >= LOCKDT.timestamp(), "the default suite ended after the lock was taken"
    c.fact(default_seconds=A["seconds"].replace(".", ","))
    k = c._line("| Sàn test |")
    HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
    assert HEADM and HEADM.group(3) == "802bb3b" and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
    OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
    assert OLDFLOOR == [1253, 769, 484, 43], OLDFLOOR
    assert FLOOR[1] == OLDFLOOR[1] and FLOOR[3] == OLDFLOOR[3], (FLOOR, OLDFLOOR)  # passed and subtests stay
    assert FLOOR[0] == OLDFLOOR[0] + NEWFUNCS and FLOOR[2] == OLDFLOOR[2] + NEWFUNCS, (FLOOR, OLDFLOOR)  # +4 collected, +4 skipped: the lab-only functions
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
assert values == [117, 115, 2, 27, 2, 18], values
RUN = values[0] + 1
assert RUN == 118, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 119, NEXT
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [118, 116, 2, 27, 3, 19], NEW_COUNTERS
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
c.fact(review14=14, decisions=9, billing_versions=[1, 2, 3])  # the review the «since review 8» counter names; AD-59's decisions in part B grow by this run's row; the part-two migration level
assert words(118) == "một trăm mười tám" and words(116) == "một trăm mười sáu" and words(30) == "ba mươi", (words(118), words(116), words(30))
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)
ORDINAL = words_to_number(ACTIVE.group(7)) if ACTIVE else None
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=ORDINAL + 1)["ordinal_before"], ORDINAL + 1
assert words(ORD_BEFORE) == ACTIVE.group(7) and ORD_AFTER == 30, (ACTIVE.group(7), ORD_AFTER)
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
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and "lượt thứ ba mươi liên tiếp" in NEW_LICH, NEW_LICH[:400]

# --- the repairs this run's full read asks for: every number counted here, before any row is rewritten ----------------------------------------------
ROUTES = c.fact(writing_routes=len(re.findall(r"^@router\.post\(", (repo / "app" / "billing_invoicing.py").read_text(encoding="utf-8"), re.M)))["writing_routes"]
assert ROUTES == 3, ROUTES  # /tax-rates, /invoices/<id>/issue, /invoices/<id>/void: three writing routes, not four
FOURROWS = c.fact(four_rows=[n for n, r in enumerate(c.rows) if "bốn đường ghi" in r])["four_rows"]
assert len(FOURROWS) == 3 and all("lượt 118" in c.rows[n] for n in FOURROWS), FOURROWS  # «Hạng mục đang làm», the checkpoint, field 15
REPORT = W / "evidence" / "AD-59" / "agent-118-read.txt"  # the reader's report, saved verbatim
READLINES = c.fact(read_lines=int(re.search(r"^READ (\d+) LINES: yes$", REPORT.read_text(encoding="utf-8"), re.M).group(1)))["read_lines"]
BL = c._line("| Hạng mục | Blocker |")
BEND = BL + 1
while BEND < len(c.rows) and c.rows[BEND].startswith("|"):
    BEND += 1
HEADERCELLS = c.fact(header_cells=len(c.rows[BL].rstrip().rstrip("|").split("|")) - 1)["header_cells"]
SHORTROWS = c.fact(short_rows=[r for r in c.rows[BL + 2:BEND] if len(r.rstrip().rstrip("|").split("|")) - 1 == 4])["short_rows"]
SHORTCELLS = c.fact(short_cells=4)["short_cells"]
assert HEADERCELLS == 5 and len(SHORTROWS) == 10, (HEADERCELLS, len(SHORTROWS))
READNOTE = (f"Bản đọc trọn sổ của lượt này ({READLINES} dòng bọc) kiểm bằng lệnh: «bốn đường ghi của phần một» đứng ở {len(FOURROWS)} dòng trong khi `app/billing_invoicing.py` có {ROUTES} route `POST` "
            f"(`/tax-rates`, `/invoices/<id>/issue`, `/invoices/<id>/void`) — sửa ở dòng «Hạng mục đang làm», ở checkpoint và ở trường 15; câu «Việc kế» của lượt {values[0]} bỏ bước ghi hành trình nghiệm thu (câu mới của lượt này ghi đủ). "
            f"Chỉ báo, chưa sửa: ở mục 11, sau dòng «Chưa có» của bảng blocker ({HEADERCELLS} cột) là {len(SHORTROWS)} dòng rủi ro có {SHORTCELLS} ô và không có dòng tiêu đề riêng (sổ trước chỉ ghi dòng thứ hai); "
            f"dòng «Milestone» vẫn ghi «M2 · năng lực AI đang làm» trong khi phần còn lại của M2 chờ chủ dự án; dòng rủi ro của hành trình `browser_billing` ghi người quyết là AD-08 (đã đóng); "
            f"dòng mục 10 «Thanh toán: PSP, hóa đơn, thuế» đã cũ (mục 10 được bảo vệ). ")
FIXES.extend(["«bốn đường ghi» -> «ba đường ghi» (three rows; three POST routes counted)", "the journey step named in the handoff of this run"])

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow; the caps of review 12 count the whole run (no sheet commit here) -----
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "cho trang của phần một" in ROW8 and "GET /plans" in ROW8, "the sheet amendment of run 117 stands in field 8"
assert "Lượt 117:" in ROW11, "the test note of run 117 stands in field 11"
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == [], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}  # no sheet commit in this run
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit phép thử của phần một; cha là `{PREV}` ghi sổ của lượt {values[0]}; "
        f"không fingerprint mới vì không có tệp nào dưới `app/` hay `migrations/` đổi — fingerprint runtime giữ `{FPKEEP}`, {FPCOUNT} trong tệp khóa). "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo."))
JOURNEY = ("Hành trình nghiệm thu cố định của phần một (đầy đủ ở lưu trữ phần B): mỗi kỳ một hóa đơn nháp ở giá giả định → thêm tỷ lệ thuế rồi phát hành theo `expected_version` "
           "(tên, tỷ lệ và ba tổng ghi vào hóa đơn, số tăng dần; tỷ lệ đổi sau không sửa nó) → vô hiệu có lý do; nháp và bản đã vô hiệu không phát được; "
           "phiên bản cũ và đối thủ ghi trước đều trả 409, không ghi gì; chéo tenant và người liên hệ của khách nhận 404; trang `#/billing` ở ba bề rộng, sáng và tối, bằng bàn phím.")
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phép thử ở `{CODE}`): bốn phép thử chỉ chạy trên lab (một cuộc đua, ba lỗi khác loại); mười đột biến nhánh `except` của ba đường ghi đều bị bắt. "
           + JOURNEY + " Chưa làm: phần hai, phần ba.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
FIELD11_REC = (f"Lượt {RUN}: thêm bốn hàm phép thử chỉ chạy trên lab (fixture `lab`: một cuộc đua, ba lỗi khác loại): SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, "
               f"PostgreSQL lab {LV['passed']} đạt; mười đột biến nhánh `except` đo trên lab bằng `probe_mutate.py` (đổi trong bộ nhớ): {KILLED} bị bắt, "
               f"{GREEN} phép đối chứng không đổi gì thì xanh; "
               + (f"bộ mặc định {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua): số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab." if not RUNNING else
                  f"bộ mặc định khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác."))
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59d-*` (không kể tệp chứa token); công cụ `$W/tmp/r118.py`, `$W/tmp/r118_messages.py`, `$W/tmp/r118_mutate.py`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))  # the sheet of AD-59 only: two ledger rows carry this prefix
OLDFOUR = "lượt 118 đo đột biến nhánh `except` của bốn đường ghi của phần một trên lab"
assert c.rows[F15].count(OLDFOUR) == 1, c.rows[F15].count(OLDFOUR)
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[F15]))
c.rows[F15] = c.rows[F15].replace(OLDFOUR, f"lượt 118 đo đột biến nhánh `except` của ba đường ghi của phần một (sửa ở lượt {RUN}: đếm bằng lệnh {ROUTES} route `POST`, bản cũ ghi «bốn») trên lab")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: phần một đủ (mã `b9b207c`, trang `802bb3b`, phép thử về cuộc đua và lỗi khác loại ở `{CODE}`, {KILLED} trên {TOTALM} đột biến, hành trình nghiệm thu ở lưu trữ phần B). "
        f"Lượt {NEXT} mở phần hai theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `003_balance.sql` đưa dòng thanh toán lên `[1, 2, 3]`, "
        f"fingerprint runtime, nhánh lab, rồi trang phần hai.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500 and max(TOTAL.values()) <= 900, (TOTAL, GROWN)  # the caps of review 12 count the whole run
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN

# --- section 7: the row of AD-59 names the tests and the mutations ----------------------------------------------------------------------
OLD_TAIL = "còn đột biến nhánh `except`, phần hai và phần ba | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"phép thử phần một về cuộc đua và về lỗi khác loại ở `{CODE}` (lượt {AT} ngày {WDAY}: bốn hàm mới chỉ chạy trên lab qua fixture `lab`; "
        f"SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; mười đột biến nhánh `except` của ba đường ghi đều bị bắt trên lab, "
        f"ba phép đối chứng xanh; ruff đạt; hành trình nghiệm thu của phần một chốt ở lưu trữ phần B); còn phần hai và phần ba | IN_PROGRESS |")

# --- archive: the journal row, ONE decision row (the fixed journey), three measurement rows, one lesson ----------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Phép thử và đột biến của phần một AD-59 (`{CODE}`; một tệp `tests/test_billing_invoicing.py` thêm bốn hàm chỉ chạy trên lab qua fixture `lab` — "
    f"một cuộc đua giữa lúc đọc và lúc ghi của API: hàm PostgreSQL trả 55000, API trả 409, bên thua không ghi gì; ba lỗi cơ sở dữ liệu khác loại không bị đổi thành 409; "
    f"không tệp nào dưới `app/` hay `migrations/` đổi, không fingerprint mới, không migration). Mười đột biến nhánh `except` của ba đường ghi (bốn ở thêm tỷ lệ thuế, ba ở phát hành, "
    f"ba ở vô hiệu) đo trên lab bằng `probe_mutate.py` đổi trong bộ nhớ: mười bị bắt, ba phép đối chứng không đổi gì thì xanh; cây giữ nguyên trước và sau. "
    f"Hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B (quyết định 15/12/2026: mỗi phần đóng bằng một hành trình). "
    + (f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — số bỏ qua tăng bốn vì bốn phép thử chỉ lab; lý do ghi ở trường 11 của phiếu AD-59."
        if not RUNNING else
        f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác.")
    + f" Không gọi mô hình. "
    f"| `{CODE}` (một tệp phép thử) và commit sổ của lượt này | `$W/logs/AD-59d-*` (không kể tệp chứa token) | Lượt {NEXT}: mở phần hai theo phiếu — bổ sung trường 8, trường 9, trường 11 trước mã, "
    f"migration `003_balance.sql` đưa dòng thanh toán lên `[1, 2, 3]`, fingerprint runtime, nhánh lab, rồi trang phần hai" + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
c.decision(
    f"| 15/12/2026 | Hành trình nghiệm thu cố định của phần một AD-59 (giá giả định, hóa đơn, tỷ lệ thuế là dữ liệu), chốt sau khi mã (`b9b207c`), trang (`802bb3b`) và phép thử về cuộc đua và về lỗi khác loại (`{CODE}`) đều xanh: "
    f"(1) chủ tenant đăng ký một gói sandbox; mỗi kỳ có đúng một hóa đơn nháp với một dòng ở giá giả định của gói; (2) nhập tỷ lệ thuế rồi phát hành: tên, tỷ lệ và ba tổng ghi vào hóa đơn, số hóa đơn tăng dần; "
    f"đổi tỷ lệ về sau không sửa hóa đơn đã phát hành; (3) vô hiệu có lý do; nháp và bản đã vô hiệu không phát được; (4) một trang gửi phiên bản cũ nhận 409 và không ghi gì; một đối thủ ghi trước giữa lúc đọc và lúc ghi: "
    f"hàm PostgreSQL trả 55000, API trả 409, bên thua không để lại sự kiện audit; (5) một lỗi cơ sở dữ liệu khác loại (08006) không bị đổi thành 409; (6) người của tenant khác và người liên hệ của khách nhận 404 ở API và ở SQL thô; "
    f"mỗi ghi của nhân viên đúng một sự kiện audit; (7) trên trang `#/billing`: chủ tenant và admin đọc và quyết định, người xem chỉ đọc, `editor` không có mục; 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím; "
    f"(8) mười đột biến nhánh `except` của ba đường ghi (bốn ở thêm tỷ lệ thuế, ba ở phát hành, ba ở vô hiệu) đều bị phép thử bắt trên lab, phép đối chứng không đổi gì thì xanh. | "
    f"Quyết định 15/12/2026: mỗi phần đóng bằng một hành trình nghiệm thu cố định; trường 10 của phiếu không đủ chỗ cho ba hành trình | "
    f"Để hành trình chỉ trong các phép thử mà không chốt; viết đủ ba hành trình vào phiếu | Hành trình chốt theo mã hiện tại: đổi luật thuế hay thêm trạng thái thì phải chốt lại | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.measure(f"| Mục tiêu AD-59 phần một (`tests/test_billing_invoicing.py` kiểm thêm cuộc đua và lỗi khác loại, chạy kèm `tests/test_billing.py`), SQLite rồi PostgreSQL lab, cây chưa commit lúc chạy được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s; bỏ qua tăng {NEWFUNCS} vì bốn hàm mới chỉ chạy trên lab); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; "
          f"`auto_runtime_lock.py check` trả APPROVED ở đầu lượt và ở phần lab, không append, không migrate, fingerprint giữ `{FPKEEP}` |")
c.measure(f"| Đột biến nhánh `except` của ba đường ghi của phần một AD-59 (`app/billing_invoicing.py`: bốn ở thêm tỷ lệ thuế, ba ở phát hành, ba ở vô hiệu), đo trên lab bằng `probe_mutate.py` đổi trong bộ nhớ, cây không đổi, lượt {AT} ngày {WDAY} | "
          f"{TOTALM} đột biến, {KILLED} bị bắt: {MUTLINE}; {GREEN} phép đối chứng không đổi gì thì xanh (replay, race, lost-issue); {ARMSNOTE}; kết quả «RESULT: {KILLED} of {TOTALM} mutations killed; controls that stayed green: {GREEN} of {TOTALC}» ở `$W/logs/{PREFIX}-mutate.log` |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của một tệp phép thử), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); sàn mới: số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab "
              f"(fixture `lab`: một cuộc đua, ba lỗi khác loại); lý do ghi ở trường 11 của phiếu AD-59 ở mục 8 |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của một tệp phép thử), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")

# --- the ledger: counters, schedule, floors (finished only), previous run, rows, checkpoint ----------------------------------------------
c.counters(*NEW_COUNTERS, review_note)
if not RUNNING:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (phép thử phần một của AD-59: một tệp `tests/test_billing_invoicing.py` "
           f"thêm bốn hàm chỉ chạy trên lab qua fixture `lab`; không tệp nào dưới `app/` hay `migrations/` đổi, fingerprint runtime giữ `{FPKEEP}`): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). "
           f"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab (một cuộc đua, ba lỗi khác loại); lý do ghi ở trường 11 của phiếu AD-59 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEAD = f"Mặc định {OLDFLOOR[0]} phép thử trên SQLite: {OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {OLDFLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {HEADM.group(1)} ngày {HEADM.group(2)}, cây `{HEADM.group(3)}`, sàn không đổi số; "
    assert kt.count(KHEAD) == 1, kt[:400]
    c.swap("| Kiểm thử |", KHEAD, f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, "
           f"sàn mới sau khi thêm bốn phép thử chỉ chạy trên lab của phần một AD-59; lượt {HEADM.group(1)} ngày {HEADM.group(2)}, cây `{HEADM.group(3)}`, sàn không đổi số; ")

# --- the agents of this run (their usage files appear in <W>/tmp the moment each one finishes; whichever exists is named) ----------------
def agent(name):
    path = W / "tmp" / name
    if not path.exists():
        return None
    meta = json.loads(path.read_text(encoding="utf-8"))
    assert meta["status"] == "completed", (name, meta["status"])
    return c.fact(**{name.split("-")[1] + "_tokens": meta["totalTokens"], name.split("-")[1] + "_tools": meta["totalToolUseCount"]})


READER, CODER, RECORDER = agent("r118-agent-meta.json"), agent("r118-code-agent-meta.json"), agent("r118-records-agent-meta.json")
assert READER or CODER or RECORDER, "at least one agent usage file of this run must exist"
AGENTS_TEXT = ""
if READER:
    AGENTS_TEXT += f"Sổ đọc trọn bởi một tác tử chỉ đọc ({READER['agent_tokens']} token và {READER['agent_tools']} lần dùng công cụ); "
if CODER:
    AGENTS_TEXT += f"phép thử phần một do một tác tử viết trên bản sao, không phải trong repo thật ({CODER['code_tokens']} token và {CODER['code_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += "phép thử phần một của lượt này do phiên chính viết trên bản sao, không phải trong repo thật; "
if RECORDER:
    AGENTS_TEXT += f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += "script chốt của lượt do một tác tử viết trên bản sao và bị dừng trước khi xong tập dượt (tệp sử dụng của nó không có số token vì bị dừng giữa chừng); phiên chính đọc script đó, vá và tập dượt lại trước khi lấy khóa; "
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Phép thử và đột biến của phần một AD-59 (`{CODE}`): bốn hàm phép thử mới chỉ chạy trên lab qua fixture `lab` — "
    f"một cuộc đua giữa lúc đọc và lúc ghi của API (hàm PostgreSQL trả 55000, API trả 409, bên thua không ghi gì) và ba lỗi cơ sở dữ liệu khác loại không bị đổi thành 409; "
    f"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; mười đột biến nhánh `except` của ba đường ghi đo trên lab bằng `probe_mutate.py` (đổi trong bộ nhớ): mười bị bắt, "
    f"ba phép đối chứng xanh; hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B (quyết định 15/12/2026) và chép vào trường 10; ruff đạt; không fingerprint mới, không migrate. "
    + READNOTE
    + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), sàn mới — số bỏ qua tăng bốn vì bốn phép thử chỉ lab. " if not RUNNING else
       f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
    + AGENTS_TEXT + f"ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
c.replace(HD, (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): phần một có mã ở `b9b207c` từ lượt 00:30 ngày 16/12/2026 (migration `002_invoicing.sql` nâng dòng thanh toán lên `[1, 2]`, 3 bảng mới với chính sách dòng và trigger, "
    f"sáu đường hóa đơn và tỷ lệ thuế trong `app/billing_invoicing.py`, 7 trigger SQLite mới trong GUARDS, 8 hàm phép thử mới), trang phần một `#/billing` ở `802bb3b` từ lượt 01:42 ngày 16/12/2026, "
    f"phép thử phần một ở `{CODE}` từ lượt {AT} ngày {WDAY} (bốn hàm mới chỉ chạy trên lab qua fixture `lab`: một cuộc đua giữa lúc đọc và lúc ghi — hàm PostgreSQL trả 55000, API trả 409, bên thua không ghi gì; "
    f"ba lỗi cơ sở dữ liệu khác loại không bị đổi thành 409; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; mười đột biến nhánh `except` của ba đường ghi đều bị bắt trên lab bằng `probe_mutate.py`, "
    f"ba phép đối chứng xanh; ruff đạt; hành trình nghiệm thu của phần một chốt ở lưu trữ phần B). "
    f"Phiếu bổ sung trước mã: trường 8 ở lượt 00:30 ngày 16/12/2026 (hai đường tỷ lệ thuế) và trường 8, trường 11 ở lượt 01:30 ngày 16/12/2026 (trang phần một). "
    f"Việc kế: lượt {NEXT} mở phần hai theo phiếu — bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `003_balance.sql` đưa dòng thanh toán lên `[1, 2, 3]`, fingerprint runtime, nhánh lab, rồi trang phần hai. "
    f"`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng). "
    f"Phần hai và phần ba chưa viết mã; hai việc chờ chủ dự án (bảng điều khiển `/operator/*`, nối cổng cấp việc vào đường điều phối thật); quyết định thiết kế ở lưu trữ phần B |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = "`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:30 ngày 16/12/2026, bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026), 8 quyết định ở lưu trữ phần B;"
PLAN = re.search(r"Việc kế: lượt 118 lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường ghi của phần một, rồi phần hai và phần ba theo phiếu \(phần một có mã ở `b9b207c`, trang ở `802bb3b` từ lượt 01:42 ngày 16/12/2026; "
                 r"mẫu `\$W/tmp/r117\.py` cho lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có \(mục mới của trang, sàn không đổi số, một fingerprint mới\), "
                 r"`\$W/tmp/r116\.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới\);", vk)
assert vk.count(OPEN59) == 1 and PLAN, (vk.count(OPEN59), bool(PLAN))
# the opening sentence of AD-59 in «Việc kế» stays as it is: this run amends no sheet field and adds no design decision
c.swap(VK, PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi mở phần hai theo phiếu (bổ sung trường 8, trường 9, trường 11 trước mã: tên bảng, hàm, tệp phép thử; migration `003_balance.sql` đưa dòng thanh toán lên `[1, 2, 3]`, "
                         f"fingerprint runtime, nhánh lab, rồi trang phần hai; phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `{CODE}` từ lượt {AT} ngày {WDAY}; "
                         f"mẫu `$W/tmp/r118.py` cho lượt phép thử và đột biến của một phần đã mở (bốn hàm chỉ lab, mười đột biến nhánh `except`, sàn mới, không fingerprint mới), "
                         f"`$W/tmp/r117.py` cho lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có (mục mới của trang, sàn không đổi số, một fingerprint mới), "
                         f"`$W/tmp/r116.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới);")
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): phép thử và đột biến của phần một AD-59 (`{CODE}`): bốn hàm chỉ lab, mười đột biến nhánh `except` đều bị bắt, ba đối chứng xanh, hành trình nghiệm thu chốt ở lưu trữ phần B "
       f"(SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt)" + (f", bộ mặc định sàn mới {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua)" if not RUNNING else ", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt " + str(NEXT) + " ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 118 lấy khóa bằng mã `AD-59` .*?rồi phần hai và phần ba theo phiếu", cp)
RUN117ROW = "Lượt 117 bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang, và vẽ trang phần một `#/billing` ở `802bb3b` (mục «Hóa đơn», giá giả định cạnh mỗi gói)."
LICHCP = f"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi"
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEGIN = re.search(r"Bắt đầu bằng: phiếu `AD-59` ở mục 8 \(trường 8: các đường của phần một kể cả hai đường tỷ lệ thuế và trang phần một; trường 10: kết quả của phần một và của trang\), quyết định thiết kế ở lưu trữ phần B, "
                  r"mã phần một ở `b9b207c`, trang phần một ở `802bb3b`: .*?\$W/tmp/r116\.py` \(lượt viết mã của một phần đã mở kèm migration và phiên bản mới\)\.", cp)
assert PRIO and BEGIN and cp.count(RUN117ROW) == 1 and cp.count(LICHCP) == 1 and cp.count(AUTOCHECK) == 1, (bool(PRIO), bool(BEGIN), cp.count(RUN117ROW), cp.count(LICHCP), cp.count(AUTOCHECK))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử về cuộc đua và lỗi khác loại cùng mười đột biến ở `{CODE}` từ lượt {AT} ngày {WDAY}) "
                        f"và mở phần hai theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `003_balance.sql` đưa dòng thanh toán lên `[1, 2, 3]`, fingerprint runtime, nhánh lab, rồi trang phần hai"
                        + (RUNNING_NOTE if RUNNING else "")),
        (RUN117ROW, f"Lượt {RUN} thêm bốn hàm phép thử chỉ chạy trên lab của phần một ở `{CODE}` (một cuộc đua, ba lỗi khác loại), đo mười đột biến nhánh `except` trên lab, chốt hành trình nghiệm thu của phần một ở lưu trữ phần B. " + RUN117ROW),
        (LICHCP, f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        (BEGIN.group(0), f"Bắt đầu bằng: phiếu `AD-59` ở mục 8 (bổ sung trường 8, trường 9, trường 11 cho phần hai trước mã: tên bảng, hàm và tệp phép thử), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` (mã), `802bb3b` (trang), `{CODE}` (phép thử và đột biến): "
                         f"`migrations/billing/003_balance.sql`, `app/billing_invoicing.py`, `app/billing_models.py`, `tests/test_billing_balance.py`, "
                         f"`$W/tmp/r118.py` (lượt phép thử và đột biến của một phần đã mở: bốn hàm chỉ lab, mười đột biến nhánh `except`, sàn mới, không fingerprint mới), "
                         f"`$W/tmp/r117.py` (lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có: mục mới của trang, sàn không đổi số, một fingerprint mới), `$W/tmp/r78.py` (lượt chỉ giao diện của một hạng mục đã mở), "
                         f"`$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in c.rows[c._line(CP)]
c.lesson(f"Một cuộc đua mà chỉ cơ sở dữ liệu thấy được (đối thủ ghi giữa lúc đọc và lúc ghi của API) tới được trong phép thử bằng một cái móc vào đúng chỗ trình điều khiển gửi câu lệnh của API (móc vào `Session.execute` thì không thấy route đọc bằng `Session.scalar`): lần gọi đó chạy trước một giao dịch của đối thủ gọi cùng hàm cơ sở dữ liệu và commit, "
         f"hàm trả SQLSTATE 55000 cho bên đến sau và API phải trả 409; một lỗi khác loại (08006) cài cùng chỗ đó và phải ra 500, không phải 409. Cả hai phép thử chỉ chạy trên lab (fixture `lab`) và bỏ qua trên SQLite, "
         f"nên số bỏ qua của bộ mặc định tăng đúng bằng số của chúng — lý do phải ghi vào phiếu (trường 11) và vào dòng «Sàn test». Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM, "kind": "tests and mutations of part one (four lab-only test functions through the lab fixture; ten in-memory mutations of the three except branches measured on the lab; the fixed acceptance journey of part one in archive part B; no app change, no fingerprint, no migration)", "mode": MODE,
         "head": CODE, "head_full": CODEFULL, "prev": PREV, "files": sorted(FILES), "lock": LOCKFULL.group(0), "lock_day": LOCKDAY,
         "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS,
         "items": {"total": len(items), "done": DONE, "tally": tb},
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"], "new_funcs": NEWFUNCS},
         "mutations": {"killed": KILLED, "total": TOTALM, "controls_green": GREEN, "controls_total": TOTALC, "functions": FUNCS_OF, "verdicts": {n: v for n, _f, _m, v, _e in MUTS}, "variants": ARMS, "rows": [[n, fn, v] for n, fn, _m, v, _e in MUTS], "control_verdicts": {t: v for t, _s, v, _e in CTLS}},
         "fingerprint": {"fp": FPKEEP, "count": FPCOUNT, "unchanged": True},
         "next_run": NEXT, "next_review_run": int(sched.group(5)), "next_r32": int(ra32.group(4)),
         "grown": GROWN, "total_growth": TOTAL,
         "agents": {"reader": READER, "code": CODER, "records": RECORDER},
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"], "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR} if not RUNNING else {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 119 records the result before any other code"}),
         "fixes": FIXES}
print("FIXES:", *FIXES, sep="\n  ")
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
