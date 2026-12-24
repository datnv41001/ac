"""Run 120 (AD-59f, item AD-59): the closing script of a PAGE RUN — the page of part two of AD-59, the trial input, the
proration preview and the credits ledger of `#/billing`, with the THIRD Chromium journey in `tests/browser_billing.py`.
Two commits exist before this script: the sheet amendment (fields 8 and 11, before the page) and the item commit
(exactly four files: the three static files and the journey file). NO fingerprint is recorded (static files and tests
lie outside the runtime fingerprint: three checks APPROVED, no append log, the lock record keeps 220 fingerprints with
`abed244c30bd…` the newest); NO migrate runs and the lab keeps the billing line at level 3. The floor KEEPS its numbers
(1270/776/494/43 at `39e913e`): the head of «Sàn test» and the row «Kiểm thử» are NOT moved, one archive measurement
row says «sàn không đổi số»; the same holds for the row «Fingerprint runtime». Counters, schedule, «Lượt trước»,
«Hạng mục đang làm», «Việc kế», «Kế tiếp», the checkpoint, the sheet (fields 5, 10, 11, 14, 15), the section 7 row,
the journal row of archive part A, three measurement rows and one lesson are updated. AD-59 stays IN_PROGRESS (the
`except` mutations of part two, the fixed acceptance journey of part two and part three are still owed). The FIXES
block keeps the mechanism of r119.py (empty list + READNOTE; the main session fills it from its full read of the
ledger). Every number is read by command from Git, the files or the logs of the run (prefix `AD-59f`).
Usage: r120.py <repo> <W> [--dry] [--suite-running]"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
RUNNING = "--suite-running" in sys.argv[3:]
REHEARSAL = os.environ.get("REHEARSAL") == "1"  # the rehearsal commits the placeholder page: the real-run page asserts are gated
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM = "AD-59f", "24b7299", "AD-59"
RELEASE = "AD-59e-release.log"  # the release log of run 119, the run before this one (the gap is measured from its release)
FILES = ["app/static/billing-desk.js", "app/static/billing-desk.css", "app/static/index.html", "tests/browser_billing.py"]
ABED = "abed244c30bde083a70528bcbe0930aba33cffde131e76d56769f84ae614677c"  # the newest key the lock record must still keep (asserted from the record)
FLOOROLD = [1270, 776, 494, 43]  # the floor of run 119: the default suite of this run must equal it (asserted from the log and the ledger)
ITEM39 = "39e913e"  # the item commit of the code of part two (run 119): the floor head «Sàn test» names it and stays
LESSON_TEXT = ("Trang thêm mục mới mà các hành trình cũ khẳng định đúng danh sách nút thì mọi điều khiển mới phải đứng ngoài các khối được đếm chính xác "
               "và chỉ hiện khi thuê bao đã có: nút mới không được mang tên của nút cũ («Đăng ký», «Cấp việc», «Đổi gói», «Hủy thuê bao», «Phát hành», «Vô hiệu»), "
               "nhãn mới không được chứa từ của tra tiếp xúc con không phân biệt hoa thường («Gói»), và mục mới của người quyết phải ẩn với `editor` và không có "
               "nút hay mẫu cho `viewer` để các phép đếm bằng không của hành trình cũ vẫn đúng; mục đọc một lần rồi không đọc lại sau một phép tính không ghi gì, "
               "nên hành trình khẳng định thêm việc thuê bao không đổi sau lần tính. Bài học tạm viết trước khóa từ ràng buộc của hai hành trình cũ, chưa có lần "
               "chạy đỏ nào dạy nó; phiên chính đọc và vá. Lượt 120.")
c = Closing(repo, W, DRY, "r120")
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


def verdict(name):
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log; None where the line names none."""
    line = next(part for part in reversed(c.log(name).split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(**{name: (take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s"))})[name]


# --- FIXES: the counted repairs this run's full read of the ledger asks for (the mechanism of r119.py) -------------------------------
# The reader agent reads the wrapped ledger (W/tmp/r120-ledger-w.txt) and reports to the MAIN SESSION, not here. When its
# findings arrive, the main session patches this block: every repair enters FIXES as one short string, every number in the
# repair text is counted by command (never typed), and READNOTE becomes the sentence written into «Lượt trước». Empty for
# now: the rehearsal runs with no repair of this kind. The three repairs of run 119 stay repaired (asserted by the counts).
VK0 = c.rows[c._line("| Việc kế |")]
CP0 = c.rows[c._line("**Checkpoint cho lượt kế")]
N117 = c.fact(r117_before=VK0.count("`$W/tmp/r117.py` cho lượt vẽ trang"))["r117_before"]
N116 = c.fact(r116_before=VK0.count("`$W/tmp/r116.py` cho lượt viết mã"))["r116_before"]
N78 = c.fact(r78_before=CP0.count("r78.py"))["r78_before"]
assert (N117, N116, N78) == (1, 1, 1), (N117, N116, N78)  # the repairs of run 119 stand: once each before this run edits


def clock_of_commit(short, subject_start):
    assert git(repo, "log", "-1", "--format=%s", short).startswith(subject_start), short
    return git(repo, "show", "-s", "--format=%ci", short).strip()[11:16]


T116 = c.fact(sheet116=clock_of_commit("c42ed19", "AD-59 run 116 sheet:"))["sheet116"]
T117 = c.fact(sheet117=clock_of_commit("5f73371", "AD-59 run 117 sheet:"))["sheet117"]
assert (T116, T117) == ("00:13", "01:30"), (T116, T117)  # the sheet times of runs 116 and 117, read from Git as r119.py did
FIXES = []  # counted repairs of this run's full read of the ledger; printed and written to the facts; the main session fills it
READNOTE = ""  # «Lượt trước» gains this sentence when FIXES is non-empty (each repair named with its counted numbers)
if FIXES:
    assert READNOTE, "fill READNOTE when FIXES is non-empty: the counted repairs of this run's full read (the mechanism of r119.py)"
    READNOTE += " "

# --- facts: Git (the item commit on top of the sheet commit on top of the records of run 119) -----------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 120 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part two page:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> 24b7299"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})  # run_close keys the commits by their short hash
DIFFJ = git(repo, "diff", f"{PREV}..{CODEFULL}", "--numstat", "--", "tests/browser_billing.py").strip()
ADDS_J, DELES_J = (int(x) for x in DIFFJ.split("\t")[:2]) if DIFFJ else (0, 0)  # numstat: additions, deletions, path
assert DELES_J == 0, (ADDS_J, DELES_J)  # the two existing journeys stay byte-identical (append only)
JOURNEYS = len(re.findall(r"^def (test_\w+)", (repo / "tests/browser_billing.py").read_text(encoding="utf-8"), re.M))
if REHEARSAL:
    assert JOURNEYS == 2, JOURNEYS  # the placeholder journey file is the committed one plus a comment: no third journey yet
else:
    assert JOURNEYS == 3, JOURNEYS  # the real page: exactly one journey appended
    DESK = (repo / "app/static/billing-desk.js").read_text(encoding="utf-8")
    for key in ("billing-preview", "billing-credits", "Số ngày dùng thử", "Dùng thử: đến", "Ghi một dòng tín dụng", "kỳ dùng thử không tính tiền"):
        assert key in DESK, key  # the page carries the trial input, the preview section and the credits section
    INDEX = (repo / "app/static/index.html").read_text(encoding="utf-8")
    assert 'id="billing-preview"' in INDEX and 'id="billing-credits"' in INDEX, "the two new containers of the page"
assert ADDS_J >= 1, ADDS_J  # the journey file only ever grows: the real page appends the third journey, the rehearsal a comment
c.fact(files_count=len(FILES), journeys=JOURNEYS, journey_append=ADDS_J, billing_versions=[1, 2, 3], trial_range=[0, 30], review14=14, px=[1440, 820, 390], refused404=404, refused409=409)
# the sheet was amended and committed BEFORE the page: its rows name the time of that commit, not the time of this write
SHEET_STAMP = git(repo, "show", "-s", "--format=%ci", SHEET_COMMIT).strip()
SHEET_AT = c.fact(sheet_at=SHEET_STAMP[11:16])["sheet_at"]
SHEET_DAY = datetime.strptime(SHEET_STAMP[8:10] + "/" + SHEET_STAMP[5:7] + "/" + SHEET_STAMP[0:4], "%d/%m/%Y").strftime("%d/%m/%Y")
assert git(repo, "show", "-s", "--format=%ct", SHEET_COMMIT) < git(repo, "show", "-s", "--format=%ct", CODEFULL), "the sheet commit must be older than the item commit"

# --- the lock, the release of run 119, the gap, the model, the automation ----------------------------------------------------------------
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

# --- the fingerprint: UNCHANGED (no record in this run): three checks APPROVED, no append log, the record keeps 220 ------------------
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
assert "RESULT: APPROVED" in HEADCHK and "APPROVABLE" not in HEADCHK and "REFUSED" not in HEADCHK, HEADCHK[-200:]
CHECKLOG = c.log(f"{PREFIX}-fp-check.out")
assert "RESULT: APPROVED" in CHECKLOG and "APPROVABLE" not in CHECKLOG and "REFUSED" not in CHECKLOG, CHECKLOG[-200:]  # the page files lie outside the scope
COMMITTED = c.log(f"{PREFIX}-fp-check-committed.out")
assert "RESULT: APPROVED" in COMMITTED and "APPROVABLE" not in COMMITTED and "REFUSED" not in COMMITTED, COMMITTED[-200:]
assert not list((W / "logs").glob(f"{PREFIX}-fp-append*.out")), "this run records NO fingerprint: no append log may exist"
assert not (W / "logs" / f"{PREFIX}-lab-migrate.log").exists() and not list((W / "logs").glob(f"{PREFIX}-labver*.out")), "NO migrate and no lab version read in this run"
PYVER = c.fact(python=re.search(r"python                     : (\S+)", CHECKLOG).group(1))["python"]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
FPFULL = KEYS[-1]
assert FPCOUNT == 220 and FPFULL == ABED and len(FPFULL) == 64, (FPCOUNT, FPFULL)  # the record of run 119 stands untouched
FP = FPFULL[:12]
assert FPFULL in CHECKLOG and FPFULL in COMMITTED, "the checks name the fingerprint the record keeps"
fp_row = c.rows[c._line("| Fingerprint runtime |")]
FPROW_BEFORE = fp_row
FPHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) .*?, (\d+) fingerprint trong tệp khóa", fp_row)
assert FPHEAD and FPHEAD.group(1) == FP and FPHEAD.group(4) == str(FPCOUNT), FPHEAD and FPHEAD.groups()
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, fingerprint_recorded=False)

# --- the page of part two: the journey red on the old page, green with the timings of the observation file ----------------------------
RED = verdict(f"{PREFIX}-journey-red.log")
assert int(RED[0]) >= 1, RED  # the third journey is red on the old page
J = c.pytest_log(f"{PREFIX}-journey-1.log", tree=CODE)["pytest"]
assert J["exit"] == 0 and J["passed"] == 3 and "failed" not in J["line"] and "error" not in J["line"], J
assert c.log(f"{PREFIX}-journey-1.log").split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | browser journey tests/browser_billing.py (three journeys), AMC_TEST_PG unset, started ")
RED_S = c.fact(red_seconds=RED[4].replace(".", ","))["red_seconds"]
J_S = c.fact(journey_seconds=J["seconds"].replace(".", ","))["journey_seconds"]
SCREENS = W / "evidence" / "AD-59" / "screens-120"
OBS_BAL = json.loads((SCREENS / "browser-observations-balance.json").read_text(encoding="utf-8"))
TIM = c.fact(preview_ms=OBS_BAL["steps"]["preview_to_lines_ms"], credit_ms=OBS_BAL["steps"]["credit_to_ledger_ms"])
RD = OBS_BAL.get("readings", [])
if isinstance(RD, dict):
    READS = sorted(RD)
    READN = sum(RD.values()) if all(isinstance(v, int) for v in RD.values()) else len(RD)
    WIDS, THEMES = [], []
else:  # a list of readings (one entry per contrast reading of the approachability audit)
    READS, READN = sorted({str(row.get("stage")) for row in RD}), len(RD)
    WIDS = sorted({int(row["viewport"][0]) for row in RD})
    THEMES = sorted({row["theme"] for row in RD})
assert len(READS) >= 1 and READN == len(READS) * 3 * 2, (READS, READN)  # stages x 3 widths x 2 themes
assert (not WIDS and not THEMES) or (WIDS == [390, 820, 1440] and THEMES == ["dark", "light"]), (WIDS, THEMES)
BROWSER = c.fact(browser=OBS_BAL.get("browser") or "")["browser"]
PICS_ALL = len(list(SCREENS.glob("*.png")))
PICS_BAL = len(list(SCREENS.glob("balance-*.png")))
assert PICS_BAL >= len(READS) * 3 * 2, (PICS_BAL, READS)
c.fact(pictures_all=PICS_ALL, pictures_balance=PICS_BAL, readn=READN)

# --- the targeted suites on SQLite (tree sheet+page, uncommitted=4) and on the lab, ruff ------------------------------------------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
assert FIRST_SQL.startswith(f"tree {SHEET}+page uncommitted=4 | AD-59 part two page, targeted tests on SQLite, AMC_TEST_PG unset, started "), FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith(f"tree {CODE} uncommitted=0 | AD-59 part two page, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log", tree=CODE)["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (SV, LV)  # the lab arm runs what SQLite skips
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))

# --- the default suite: finished (the floor keeps its numbers, the head of «Sàn test» is NOT moved) or still running ---------------------
DEFLOG = f"{PREFIX}-default-1.log"
FLOOR_ROW_BEFORE = c.rows[c._line("| Sàn test |")]
KT_ROW_BEFORE = c.rows[c._line("| Kiểm thử |")]
k = c._line("| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
assert HEADM and HEADM.group(3) == ITEM39 and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
OLDHEAD7 = HEADM.group(3)
assert OLDFLOOR == FLOOROLD, (OLDFLOOR, FLOOROLD)  # the floor the ledger names is the one this run must keep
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
    assert FLOOR == OLDFLOOR, (FLOOR, OLDFLOOR)  # the floor keeps its numbers: sàn không đổi số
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
assert values == [119, 117, 2, 27, 4, 20], values
RUN = values[0] + 1
assert RUN == 120, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 121, NEXT
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [120, 118, 2, 27, 5, 21], NEW_COUNTERS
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
assert words(120) == "một trăm hai mươi" and words(118) == "một trăm mười tám" and words(32) == "ba mươi hai", (words(120), words(118), words(32))
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)
ORDINAL = words_to_number(ACTIVE.group(7)) if ACTIVE else None
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=ORDINAL + 1)["ordinal_before"], ORDINAL + 1
assert words(ORD_BEFORE) == ACTIVE.group(7) and ORD_AFTER == 32, (ACTIVE.group(7), ORD_AFTER)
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
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "Bổ sung ở lượt 120" in ROW8 and "Số ngày dùng thử" in ROW8 and "Xem trước khi đổi gói" in ROW8 and "«Tín dụng»" in ROW8, "the sheet amendment of this run stands in field 8"
assert "Bổ sung ở lượt 120" in ROW11 and "screens-120" in ROW11, "the sheet amendment of this run stands in field 11"
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
AMEND11 = BEFORE_LEN["11"] - RUN_BEFORE["11"]  # the whole-run growth of field 11 before the progress note (the amendment, its space included)
NOTE_BUDGET = c.fact(note_budget=500 - AMEND11 - 1)["note_budget"]
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit trang phần hai; cha là commit bổ sung phiếu `{SHEET}`, ông là `{PREV}` ghi sổ của lượt 119; "
        f"không fingerprint mới — các tệp dưới `app/static` và phép thử nằm ngoài fingerprint, fingerprint runtime giữ `{FP}`, {FPCOUNT} trong tệp khóa; không migrate, lab vẫn chạy dòng thanh toán ở mức 3). "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest); head của «Sàn test» giữ cây `{OLDHEAD7}`." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo; head của «Sàn test» giữ cây `{OLDHEAD7}`."))
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, trang phần hai ở `{CODE}`): mẫu đăng ký có ô «Số ngày dùng thử (0 đến 30)» gửi `trial_days`; thẻ thuê bao ghi «Dùng thử: đến …» và nói rõ kỳ dùng thử không có hóa đơn; "
           f"mục «Xem trước khi đổi gói» chỉ với `admin`, `owner` khi thuê bao đang dùng, tính mà không ghi gì, từ chối 409 thì đọc lại trang; mục «Tín dụng»: `viewer` đọc, `admin` và `owner` ghi, `editor` không có mục, "
           f"sổ mới nhất trước, hóa đơn đã dùng tín dụng không có lệnh «Vô hiệu»; ba hành trình Chromium đạt ở ba bề rộng, sáng và tối, bằng bàn phím. "
           f"Chưa làm: đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai, phần ba.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run (the sheet touches field 10 never)
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
if not RUNNING:
    FIELD11_REC = (f"Lượt {RUN}: ba hành trình Chromium đạt ({J_S} s), ba bề rộng, sáng và tối, bằng bàn phím; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, lab {LV['passed']} đạt; "
                   f"bộ mặc định sàn không đổi số; ảnh ở `$W/evidence/AD-59/screens-120/`.")
else:
    FIELD11_REC = (f"Lượt {RUN}: ba hành trình Chromium đạt ({J_S} s), ba bề rộng, sáng và tối, bằng bàn phím; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, lab {LV['passed']} đạt; "
                   f"bộ mặc định khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ.")
assert len(FIELD11_REC) <= NOTE_BUDGET, (len(FIELD11_REC), NOTE_BUDGET)  # the progress note must fit what the amendment left of 500
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59f-*` (không kể tệp chứa token); ảnh và số đo ở `$W/evidence/AD-59/screens-120/`; công cụ `$W/tmp/r120.py`, `$W/tmp/r120_sheet.py`, `$W/tmp/r120_messages.py`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))  # the sheet of AD-59 only: two ledger rows carry this prefix
OLD15 = ("Lượt 120 vẽ trang phần hai với bước mới trong `tests/browser_billing.py` (bổ sung trường 8 cho trang TRƯỚC khi vẽ trang: các mục xem trước, dùng thử và tín dụng), "
         "rồi ở một lượt sau đo đột biến nhánh `except` của các đường mới và chốt hành trình nghiệm thu cố định của phần hai, rồi phần ba (`004_payments.sql`).")
assert c.rows[F15].count(OLD15) == 1, c.rows[F15].count(OLD15)
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[F15]))
c.rows[F15] = c.rows[F15].replace(OLD15, f"Lượt {RUN} bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang, và vẽ trang phần hai ở `{CODE}` (mẫu đăng ký với ô dùng thử, thẻ «Dùng thử: đến …», "
                                        f"mục «Xem trước khi đổi gói» không ghi gì, mục «Tín dụng» chỉ thêm có thứ tự; không fingerprint mới).")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: trang phần hai ở `{CODE}` (mục xem trước không ghi gì, tín dụng chỉ thêm có thứ tự, ba hành trình Chromium; không fingerprint mới — fingerprint giữ `{FP}`). "
        f"Lượt {NEXT} đo đột biến nhánh `except` của các đường của phần hai (xem trước, tín dụng) rồi chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, "
        f"rồi phần ba (`004_payments.sql`).")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL, GROWN)  # the caps of review 12 count the whole run (sheet amendment included)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN  # only the five fields of a closing grow here

# --- section 7: the row of AD-59 names the page of part two -----------------------------------------------------------------------------
OLD_TAIL = "còn trang phần hai, đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai và phần ba | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"trang phần hai ở `{CODE}` (lượt {AT} ngày {WDAY}: ba hành trình Chromium đạt ở ba bề rộng, sáng và tối, bằng bàn phím; "
        f"SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, ruff đạt; fingerprint runtime giữ `{FP}`); "
        f"còn đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai và phần ba | IN_PROGRESS |")

# --- archive: the journal row (NO decision row: the page follows the decision of part two of 16/12/2026), the measurements, one lesson ----
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Trang phần hai `#/billing` của AD-59 (`{CODE}`; phiếu bổ sung trường 8 và trường 11 trước trang ở `{SHEET}`): mẫu đăng ký có ô «Số ngày dùng thử (0 đến 30)» gửi `trial_days`; "
    f"thẻ thuê bao ghi «Dùng thử: đến …» và nói rõ kỳ dùng thử không có hóa đơn; mục «Xem trước khi đổi gói» (`#billing-preview`, chỉ `admin`/`owner` khi thuê bao đang dùng) tính trước mà không ghi gì, từ chối 409 thì đọc lại trang; "
    f"mục «Tín dụng» (`#billing-credits`; `viewer` đọc, `admin` và `owner` ghi, `editor` không có mục): số dư, đã hết hạn, hóa đơn mở với đã dùng tín dụng và còn phải trả, sổ tín dụng mới nhất trước, mẫu «Ghi một dòng tín dụng» theo loại; "
    f"hóa đơn đã dùng tín dụng không có lệnh «Vô hiệu». "
    f"Hành trình Chromium thứ ba ở `tests/browser_billing.py`: đỏ trên trang cũ ({RED[0]} lỗi), ba hành trình đạt dưới khóa ({J['passed']} đạt, {J_S} s); bước xem trước đến các dòng {TIM['preview_ms']} ms, ghi tín dụng đến sổ {TIM['credit_ms']} ms; "
    f"{READN} lần đọc ({', '.join(READS)}); {PICS_BAL} ảnh `balance-` ở `$W/evidence/AD-59/screens-120/` (tổng {PICS_ALL} ảnh của ba hành trình ở lần chạy này)." + (f" Chromium {BROWSER}." if BROWSER else "") + " "
    f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; không fingerprint mới — các tệp dưới `app/static` và phép thử nằm ngoài fingerprint, "
    f"fingerprint runtime giữ `{FP}` ({FPCOUNT} trong tệp khóa); không migrate. "
    + (f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn không đổi số." if not RUNNING else
       f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác.")
    + f" Không gọi mô hình. "
    f"| `{SHEET}` (bổ sung phiếu trước trang) và `{CODE}` (bốn tệp: ba tệp giao diện tĩnh và tệp hành trình) và commit sổ của lượt này | `$W/logs/AD-59f-*` (không kể tệp chứa token) | "
    f"Lượt {NEXT}: đột biến nhánh `except` của các đường của phần hai (xem trước, tín dụng) và hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, rồi phần ba (`004_payments.sql`)" + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
c.measure(f"| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai, không đổi), SQLite rồi PostgreSQL lab, cây `{SHEET}`+trang chưa commit được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; "
          f"không fingerprint mới — tệp dưới `app/static` và phép thử nằm ngoài fingerprint, `auto_runtime_lock.py check` trả APPROVED ở đầu lượt, trên cây chưa commit và trên cây đã commit, fingerprint giữ `{FP}` ({FPCOUNT} trong tệp khóa); không migrate |")
c.measure(f"| Hành trình Chromium «Tín dụng» của trang phần hai (`tests/browser_billing.py`, ba hành trình; mã trang ở `{CODE}`, đỏ lúc còn trên trang cũ) | đỏ trên trang cũ ({RED[0]} lỗi, {RED_S} s); ba hành trình đạt dưới khóa ({J_S} s); "
          f"bước xem trước đến các dòng {TIM['preview_ms']} ms, ghi tín dụng đến sổ {TIM['credit_ms']} ms; {READN} lần đọc ({', '.join(READS)}) ở ba bề rộng, sáng và tối" + (f"; Chromium {BROWSER}" if BROWSER else "") + f"; {PICS_BAL} ảnh `balance-` ở `$W/evidence/AD-59/screens-120/` (tổng {PICS_ALL} ảnh của ba hành trình) |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của bốn tệp hạng mục), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); sàn không đổi số (trang và hành trình không thêm phép thử nào vào bộ mặc định); "
              f"head của dòng «Sàn test» giữ cây `{OLDHEAD7}` ({OLDFLOOR[0]}, {OLDFLOOR[1]}, {OLDFLOOR[2]}, {OLDFLOOR[3]}) |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của bốn tệp hạng mục), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")

# --- the ledger: counters (the floor rows, the row «Kiểm thử» and the row «Fingerprint runtime» stay as run 119 wrote them) ---------------
c.counters(*NEW_COUNTERS, review_note)
assert c.rows[c._line("| Sàn test |")] == FLOOR_ROW_BEFORE, "the head of «Sàn test» stays (sàn không đổi số)"
assert c.rows[c._line("| Kiểm thử |")] == KT_ROW_BEFORE, "the row «Kiểm thử» stays"
assert c.rows[c._line("| Fingerprint runtime |")] == FPROW_BEFORE, "the row «Fingerprint runtime» stays (no record in this run)"

# --- the agents of this run (their usage files appear in <W>/tmp the moment each one finishes; whichever exists is named) ----------------
FAILED, ERRKIND = {}, {}  # the agents of this run whose usage file reports another status than completed: named with status and error, never skipped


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


READER, PAGEW, RECORDER = agent("r120-agent-meta.json"), agent("r120-page-agent-meta.json"), agent("r120-records-agent-meta.json")
assert READER or PAGEW or RECORDER, "at least one agent usage file of this run must exist"
READ_LINES = len((W / "tmp" / "r120-ledger-w.txt").read_text(encoding="utf-8").splitlines()) if (W / "tmp" / "r120-ledger-w.txt").exists() else 0
c.fact(read_lines=READ_LINES)
AGENTS_TEXT = ""
if READER:
    WRAPPED = f"({READ_LINES} dòng bọc; " if READ_LINES else "("
    AGENTS_TEXT += f"Sổ đọc trọn bởi một tác tử chỉ đọc {WRAPPED}{READER['agent_tokens']} token và {READER['agent_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += "Sổ đọc trọn của lượt này do một tác tử chỉ đọc làm, tệp sử dụng của nó chưa có lúc ghi sổ; "
if PAGEW:
    AGENTS_TEXT += f"trang phần hai do một tác tử viết trên bản sao, không phải trong repo thật ({PAGEW['page_tokens']} token và {PAGEW['page_tools']} lần dùng công cụ); "
elif "page" in FAILED:
    AGENTS_TEXT += (f"trang phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó ghi trạng thái `{FAILED['page']}` vì {ERRKIND['page']}, "
                    "không có số token vì bị dừng giữa chừng); phiên chính kiểm trang trên bản sao, chạy hành trình đỏ trên trang cũ rồi xanh trên trang mới và tập dượt pha khóa trước khi lấy khóa; ")
else:
    AGENTS_TEXT += "trang phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó chưa có lúc ghi sổ); "
if RECORDER:
    AGENTS_TEXT += f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += ("script chốt của lượt do một tác tử viết trên bản sao (tệp sử dụng của nó chưa có lúc ghi sổ); "
                    "phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa rồi vá và tập dượt trên bản sao tạm trước khi lấy khóa; ")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Trang phần hai `#/billing` của AD-59 (`{CODE}`): phiếu bổ sung trường 8 và trường 11 trước trang ({SHEET_AT} ngày {SHEET_DAY}); "
    f"mẫu đăng ký có ô «Số ngày dùng thử (0 đến 30)» gửi `trial_days`, thẻ thuê bao ghi «Dùng thử: đến …» và nói rõ kỳ dùng thử không có hóa đơn; mục «Xem trước khi đổi gói» chỉ với `admin`, `owner` khi thuê bao đang dùng, tính mà không ghi gì, từ chối 409 thì đọc lại; "
    f"mục «Tín dụng»: `viewer` đọc, `admin` và `owner` ghi, `editor` không có mục, sổ mới nhất trước, hóa đơn đã dùng tín dụng không có lệnh «Vô hiệu»; "
    f"hành trình Chromium thứ ba ở `tests/browser_billing.py`: đỏ trên trang cũ ({RED[0]} lỗi) rồi xanh (ba hành trình đạt), số đo bước ở lưu trữ; "
    f"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; không fingerprint mới — tệp dưới `app/static` và phép thử nằm ngoài fingerprint, fingerprint runtime giữ `{FP}` ({FPCOUNT} trong tệp khóa); không có migrate. "
    + READNOTE
    + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), sàn không đổi số, head của «Sàn test» giữ cây `{OLDHEAD7}`. " if not RUNNING else
       f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
    + f"Phiếu được bổ sung trước trang ({SHEET_AT} ngày {SHEET_DAY}): trường 8 có trang phần hai, trường 11 có hành trình thứ ba. " + AGENTS_TEXT + f"ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
c.replace(HD, (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): phần một đủ (mã ở `b9b207c` từ lượt 00:30 ngày 16/12/2026, trang `#/billing` ở `802bb3b` từ lượt 01:42 ngày 16/12/2026, phép thử và đột biến ở `84c635d` từ lượt 03:13 ngày 16/12/2026), "
    f"phần hai có mã ở `39e913e` từ lượt 05:05 ngày 16/12/2026 (migration `003_balance.sql` nâng dòng thanh toán lên `[1, 2, 3]`, xem trước tính tiền theo tỷ lệ thuần trong `app/billing_balance.py`, dùng thử 0 đến 30 ngày không mở hóa đơn, tín dụng chỉ thêm có thứ tự), "
    f"trang phần hai ở `{CODE}` từ lượt {AT} ngày {WDAY} (mẫu đăng ký có ô «Số ngày dùng thử (0 đến 30)» gửi `trial_days`, thẻ thuê bao ghi «Dùng thử: đến …», mục «Xem trước khi đổi gói» không ghi gì, mục «Tín dụng» chỉ thêm có thứ tự; "
    f"hành trình Chromium ba hành trình; mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; không fingerprint mới — fingerprint runtime giữ `{FP}`). "
    f"Phiếu bổ sung trước mã: trường 8 ở lượt {T116} ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`), trường 8, trường 11 ở lượt {T117} ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`) "
    f"và trường 8, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (trang phần hai; commit phiếu `{SHEET}`). "
    f"Việc kế: lượt {NEXT} đo đột biến nhánh `except` của các đường của phần hai (xem trước, tín dụng) rồi chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, rồi phần ba. "
    f"`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng). "
    f"Phần ba chưa viết mã; hai việc chờ chủ dự án (bảng điều khiển `/operator/*`, nối cổng cấp việc vào đường điều phối thật); quyết định thiết kế ở lưu trữ phần B |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = ("`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:13 ngày 16/12/2026, "
          "bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026, bổ sung phần hai ở lượt 04:55 ngày 16/12/2026), 8 quyết định ở lưu trữ phần B;")
PLAN = re.search(r"Việc kế: lượt 120 lấy khóa bằng mã `AD-59` rồi vẽ trang phần hai theo phiếu \(bổ sung trường 8 cho trang trước khi vẽ trang: các mục xem trước, dùng thử và tín dụng; "
                 r"phần hai có mã ở `39e913e` từ lượt 05:05 ngày 16/12/2026: migration `003_balance\.sql` `\[1, 2, 3\]`, xem trước, dùng thử, tín dụng; phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `84c635d`; "
                 r"mẫu `\$W/tmp/r119\.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới và `\$W/tmp/r118\.py` cho lượt phép thử và đột biến của một phần đã mở; "
                 r"các mẫu khác của dòng này đứng ở danh sách mẫu chung, mỗi mẫu một câu\);", vk)
assert vk.count(OPEN59) == 1 and PLAN, (vk.count(OPEN59), bool(PLAN))
c.swap(VK, OPEN59, f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:13 ngày 16/12/2026, "
                   f"bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026, bổ sung phần hai ở lượt 04:55 ngày 16/12/2026, bổ sung trang phần hai ở lượt {SHEET_AT} ngày {SHEET_DAY}), 8 quyết định ở lưu trữ phần B;")
c.swap(VK, PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần hai (xem trước, tín dụng) và chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, rồi phần ba theo phiếu "
                          f"(trang phần hai ở `{CODE}` từ lượt {AT} ngày {WDAY}: mẫu dùng thử, thẻ «Dùng thử: đến …», mục «Xem trước khi đổi gói», mục «Tín dụng»; phần hai có mã ở `39e913e`, phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `84c635d`; "
                          f"mẫu `$W/tmp/r118.py` cho lượt phép thử và đột biến của một phần đã mở và `$W/tmp/r119.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới; "
                          "các mẫu khác của dòng này đứng ở danh sách mẫu chung, mỗi mẫu một câu);")
VKNEW = c.rows[c._line(VK)]
assert VKNEW.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and VKNEW.count("`$W/tmp/r116.py` cho lượt viết mã") == 1, "the two template sentences of r117 and r116 stand once each (the repair of run 119)"
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): trang phần hai của AD-59 (`{CODE}`): mẫu đăng ký với ô dùng thử, thẻ «Dùng thử: đến …», mục «Xem trước khi đổi gói» không ghi gì, mục «Tín dụng» có thứ tự "
       f"(SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt), ruff đạt, không fingerprint mới (giữ `{FP}`)"
       + (f", bộ mặc định sàn không đổi số" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 120 lấy khóa bằng mã `AD-59` \(đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; phần hai có mã ở `39e913e` từ lượt 05:05 ngày 16/12/2026: "
                 r"migration `003_balance\.sql` `\[1, 2, 3\]`, xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng\) và vẽ trang phần hai theo phiếu: bổ sung trường 8 cho trang trước khi vẽ trang \(các mục xem trước, dùng thử và tín dụng\), "
                 r"fingerprint runtime, hành trình Chromium, rồi đột biến nhánh `except` của các đường mới và hành trình nghiệm thu cố định của phần hai ở một lượt sau, rồi phần ba", cp)
RUN119ROW = ("Lượt 119 bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã, và viết mã phần hai ở `39e913e` (xem trước tính tiền theo tỷ lệ, dùng thử, tín dụng; migration `003_balance.sql` `[1, 2, 3]`). ")
LICHCP = f"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi"
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEGIN = re.search(r"Bắt đầu bằng: phiếu `AD-59` ở mục 8 \(bổ sung trường 8 cho trang phần hai trước khi vẽ trang: các mục xem trước, dùng thử và tín dụng\), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` \(mã\), `802bb3b` \(trang\), `84c635d` \(phép thử và đột biến\), phần hai có mã ở `39e913e`: "
                  r"`app/static/` \(trang phần hai\), `tests/browser_billing\.py`, `tests/test_billing_balance\.py`, "
                  r"`\$W/tmp/r119\.py` \(lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới\), "
                  r"`\$W/tmp/r117\.py` \(lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có: mục mới của trang, sàn không đổi số, một fingerprint mới\), "
                  r"`\$W/tmp/r118\.py` \(lượt phép thử và đột biến của một phần đã mở\), "
                  r"`\$W/tmp/r116\.py` \(lượt viết mã của một phần đã mở kèm migration và phiên bản mới\)\.", cp)
assert PRIO and BEGIN and cp.count(RUN119ROW) == 1 and cp.count(LICHCP) == 1 and cp.count(AUTOCHECK) == 1, (bool(PRIO), bool(BEGIN), cp.count(RUN119ROW), cp.count(LICHCP), cp.count(AUTOCHECK))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; phần hai có mã ở `39e913e`, trang phần hai ở `{CODE}` từ lượt {AT} ngày {WDAY}: "
                        f"mẫu đăng ký với ô dùng thử, thẻ «Dùng thử: đến …», mục «Xem trước khi đổi gói», mục «Tín dụng», ba hành trình Chromium; không fingerprint mới vì tệp tĩnh và phép thử nằm ngoài fingerprint) "
                        f"và đo đột biến nhánh `except` của các đường của phần hai (xem trước, tín dụng) rồi chốt hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, rồi phần ba (`004_payments.sql`)"
                        + (RUNNING_NOTE if RUNNING else "")),
        (RUN119ROW, f"Lượt {RUN} bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang, và vẽ trang phần hai ở `{CODE}` (mẫu đăng ký với ô dùng thử, thẻ «Dùng thử: đến …», mục «Xem trước khi đổi gói» không ghi gì, mục «Tín dụng»). " + RUN119ROW),
        (LICHCP, f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        (BEGIN.group(0), f"Bắt đầu bằng: phiếu `AD-59` ở mục 8 (trường 8: trang phần hai với mẫu dùng thử, mục xem trước và mục tín dụng; trường 10: kết quả của trang và hành trình), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` (mã), `802bb3b` (trang), `84c635d` (phép thử và đột biến), phần hai có mã ở `39e913e`, trang phần hai ở `{CODE}`: "
                         f"`app/static/` (trang phần hai), `tests/browser_billing.py`, `tests/test_billing_balance.py`, "
                         f"`$W/tmp/r119.py` (lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới), `$W/tmp/r117.py` (lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có: mục mới của trang, sàn không đổi số, một fingerprint mới), "
                         f"`$W/tmp/r118.py` (lượt phép thử và đột biến của một phần đã mở), `$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"
assert CPNEW.count("`$W/tmp/r117.py`") == 1, "r117.py stands once in the checkpoint"
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in CPNEW
assert RUN119ROW in CPNEW and CPNEW.index(f"Lượt {RUN} bổ sung trường 8 và trường 11") < CPNEW.index(RUN119ROW), "the run-120 sentence stands before the run-119 sentence"
c.lesson(LESSON_TEXT)
FACTS = {"run": RUN, "label": PREFIX, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": "page of part two (trial input, proration preview, credits ledger, third Chromium journey; NO fingerprint record — static files and tests are outside it; the sheet amended before the page)",
         "mode": MODE, "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(FILES), "files_count": len(FILES),
         "sheet": {"at": SHEET_AT, "day": SHEET_DAY, "amend11": AMEND11, "note_budget": NOTE_BUDGET, "amend8": BEFORE_LEN["8"] - RUN_BEFORE["8"]},
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "items": {"total": len(items), "done": DONE, "tally": tb},
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"],
                   "journey_red": [RED[0], RED[1], RED[4]], "journey_green": [J["passed"], J["seconds"]], "timings": TIM,
                   "readings": READS, "read_n": READN, "pictures_balance": PICS_BAL, "pictures_all": PICS_ALL, "browser": BROWSER},
         "fingerprint": {"recorded": False, "fp": FP, "full": FPFULL, "count": FPCOUNT, "python": PYVER, "checks": ["head", "copied", "committed"], "append": False},
         "next_run": NEXT, "next_review_run": int(sched.group(5)), "next_r32": int(ra32.group(4)),
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10),
         "agents": {"reader": READER, "page": PAGEW, "records": RECORDER, "wrapped_lines": READ_LINES, "failed": {k: {"status": FAILED[k], "error": ERRKIND[k]} for k in FAILED}},
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"],
                      "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR, "old_head": OLDHEAD7, "floor_unchanged": True} if not RUNNING else
                     {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 121 records the result before any other code"}),
         "fixes": FIXES,
         "fixes_numbers": {"r117_before": N117, "r116_before": N116, "r78_before": N78, "sheet116": T116, "sheet117": T117}}
print("FIXES:", *FIXES, sep="\n  ") if FIXES else print(f"FIXES: none yet (counts before the edit: r117 {N117}, r116 {N116}, r78 {N78} — the repairs of run 119 stay repaired)")
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
