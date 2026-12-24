"""Run 122 (AD-59h, item AD-59): the closing script of a CODE RUN WITH A SHEET COMMIT — part three of AD-59 (the ONE assumed
payment gateway in process that answers from `simulated_outcome` alone, payments written `pending` and decided in the same
transaction under a request key, refunds never above what was recorded as success, and dunning that makes a failed subscription
`past_due` at once and `unpaid` at the end of its schedule; migration `004_payments.sql` raises the billing line to versions
[1, 2, 3, 4]) is committed on its own before this script runs, on top of the sheet amendment commit of this run (fields 8, 9 and
11 written into the ledger BEFORE any code). The sheet grows (fields 5, 10, 11, 14, 15; the caps of review 12 count the WHOLE
run: 700 in field 10 and 500 in field 11, the amendment of field 11 included), its section 7 row gains the code, the runtime
fingerprint row of the ledger and the fingerprint table of archive part D get the new fingerprint (no. 221, recorded BEFORE the
lab migrated); the floor rows get the new floor ONLY when the default suite has finished (mode `--suite-running`: the floor rows
stay, the journal, the measurement and the checkpoint say that the suite is still running and that run 123 records its result
before any other code); counters, schedule (in either shape: the state stood or the state changed at the previous run),
«Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp» and the checkpoint are updated; the archive gains the journal row, ONE
decision row for the design of part three, ONE erratum row for the date of the part-one acceptance journey row, the measurements
and one lesson. `AD-59` stays IN_PROGRESS (the page of part three, the `except` mutations of part three and the fixed acceptance
journey of part three are still owed). Patch 5 (17/12/2026): the lab was rebuilt from empty before this run and the loop had been
stopped between the two locked runs; both are read from files and written into the «Lab» row, «Lịch», «Lượt trước», the journal, the
checkpoint and two risk rows of section 11; the lab arm was red twice on a scratch copy for two faults of the tests (said once). Every number is read by command from Git, the files or the logs of the run (prefix
`AD-59h`); the repairs of this run's full read are counted here before any row is rewritten.
Usage: r122.py <repo> <W> [--dry] [--suite-running]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
RUNNING = "--suite-running" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, cells, git, words_to_number  # noqa: E402
from run_docs_lib import summary_of  # noqa: E402

PREFIX, PREV, ITEM = "AD-59h", "52416d8", "AD-59"
RELEASE = "AD-59g-release.log"  # the release log of run 121, the run before this one (the gap is measured from its release)
ITEMFILES = [line.strip() for line in (W / "tmp" / "r122-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(ITEMFILES) == 11, ITEMFILES  # the eleven paths of the item of part three
LOCKREC = "migrations/registry-runtime.lock.json"  # produced by the append itself, never copied
FILES = sorted(ITEMFILES + [LOCKREC])
UNCOMMITTED = len(FILES)  # the tree part FP tested on: the 11 item files plus the lock record the append wrote
c = Closing(repo, W, DRY, "r122")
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


# --- FIXES: the counted repairs and verifications this run's full read of the ledger asks for (the mechanism of r118.py) -------------
# Findings of tmp/agent-122-read.txt, each verified by command in the main session; every number here is counted by command
# from the rows and files the closing has not touched yet, never typed.
VK0 = c.rows[c._line("| Việc kế |")]
HD0 = c.rows[c._line("| Hạng mục đang làm |")]
CP0 = c.rows[c._line("**Checkpoint cho lượt kế")]
NDEC_OLD = c.fact(ndec_before=VK0.count("9 quyết định ở lưu trữ phần B"))["ndec_before"]
assert NDEC_OLD == 1, NDEC_OLD  # the wrong count of the decisions of AD-59 stands exactly once before this run swaps it
N_A07 = c.fact(n_a07=VK0.count("đóng ở mức L3 trong lab ở lượt 09:45"))["n_a07"]
N_A08 = c.fact(n_a08=VK0.count("đóng ở mức L3 trong lab ở lượt 11:07"))["n_a08"]
N_A09 = c.fact(n_a09=VK0.count("đóng ở mức L3 trong lab ở lượt 14:04"))["n_a09"]
N_A57 = c.fact(n_a57=VK0.count("đóng ở mức L3 trong lab ở lượt 10:37"))["n_a57"]
N_A58 = c.fact(n_a58=VK0.count("đóng ở mức L3 trong lab ở lượt 04:25"))["n_a58"]
N_A60 = c.fact(n_a60=VK0.count("đóng ở mức L3 trong lab ở lượt 114"))["n_a60"]
N_S1 = c.fact(n_stage_head=VK0.count("kết thúc giai đoạn bốn module"))["n_stage_head"]
N_S2 = c.fact(n_stage_tail=VK0.count("Giai đoạn bốn module đã kết thúc"))["n_stage_tail"]
N_TPL = c.fact(n_tpl=VK0.count("cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới"))["n_tpl"]
N_PG = c.fact(n_pg=VK0.count("bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"))["n_pg"]
N_MT = c.fact(n_mt=HD0.count("mục tiêu SQLite"))["n_mt"]
h59 = c._line("### AD-59 · ")
e59 = next(i for i in range(h59 + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
ROW6 = next(r for r in c.rows[h59:e59] if r.startswith("| 6. Scope |"))
N_F6 = c.fact(n_field6_page=ROW6.count("trang phần hai"))["n_field6_page"]
bi = c._line("| Hạng mục | Blocker |")
N_BLOCK = c.fact(n_blocker_cells=cells(c.rows[bi + 3]))["n_blocker_cells"]
N_COLS = c.fact(n_blocker_cols=cells(c.rows[bi + 1]))["n_blocker_cols"]
assert (N_A07, N_A08, N_A09, N_A57, N_A58, N_A60) == (2, 2, 2, 2, 2, 2), (N_A07, N_A08, N_A09, N_A57, N_A58, N_A60)
assert (N_S1, N_S2, N_TPL, N_PG, N_MT, N_F6) == (1, 1, 2, 1, 1, 0), (N_S1, N_S2, N_TPL, N_PG, N_MT, N_F6)
assert N_BLOCK == 4 and N_COLS == 5, (N_BLOCK, N_COLS)  # the second row of the blocker table still has 4 cells for 5 columns
RV = json.loads((W / "evidence" / "AD-60" / "review14-facts.json").read_text(encoding="utf-8"))
HOLD109 = c.fact(hold_109=RV["hold_minutes"]["AD-60p"])["hold_109"]
HOLD113 = c.fact(hold_113=RV["hold_minutes"]["AD-60t"])["hold_113"]
assert HOLD109 == HOLD113 == 78, (HOLD109, HOLD113)  # the facts file of review 14 holds 78 for both labels
N_77 = c.fact(n_77=sum(1 for r in c.arows if "lượt 113 cũng 77 phút" in r))["n_77"]
N_FIX78 = c.fact(n_fix78=sum(1 for r in c.arows if "lượt 113 cũng giữ khóa 78 phút" in r))["n_fix78"]
assert (N_77, N_FIX78) == (1, 1), (N_77, N_FIX78)  # the 77 stands only in the text of review 14; the correction row of run 116 says 78
S116 = re.search(r"^(\d+) passed, (\d+) skipped", c.log("AD-59b-sqlite-1.log"), re.M)
S117 = re.search(r"^(\d+) passed, (\d+) skipped", c.log("AD-59c-sqlite-1.log"), re.M)
assert S116 and S117, (S116, S117)
P116, K116, P117, K117 = int(S116.group(1)), int(S116.group(2)), int(S117.group(1)), int(S117.group(2))
c.fact(s116=[P116, K116], s117=[P117, K117], dunning_days=[3, 7, 14])
assert (P116, K116, P117, K117) == (13, 11, 12, 11), (P116, K116, P117, K117)  # the drop between runs 116 and 117, read from the logs
F116 = len(re.findall(r"^def (test_\w+)", git(repo, "show", "b9b207c:tests/test_billing_invoicing.py"), re.M))
F117 = len(re.findall(r"^def (test_\w+)", git(repo, "show", "802bb3b:tests/test_billing_invoicing.py"), re.M))
assert F116 == F117 == 8, (F116, F117)  # no test function disappeared between the two commits
c.fact(funcs_116=F116, funcs_117=F117)
FIXES = [  # the counted verifications and repairs of this run's full read of the ledger; printed and written to the facts
    f"chỉ báo «câu của checkpoint về việc cùng giữ khóa {HOLD109} phút với lượt 109 (1 chỗ) không kiểm được từ sổ» đã kiểm được từ sổ: "
    f"tệp số liệu của review 14 (`$W/evidence/AD-60/review14-facts.json`) đọc bằng lệnh ghi cả hai nhãn `AD-60p` (lượt 109) và `AD-60t` (lượt 113) "
    f"giữ khóa {HOLD109} phút, câu của checkpoint đứng đúng; số 77 chỉ còn trong văn bản review 14 ({N_77} chỗ); dòng đính chính của lượt 116 "
    f"({N_FIX78} chỗ) đã nói hai lượt cùng giữ khóa {HOLD109} phút",
    f"khoảng chênh của phép thử phần một giữa lượt 116 ({P116} đạt {K116} bỏ qua) và lượt 117 ({P117} đạt {K117} bỏ qua) đã hiểu: danh sách phép thử "
    f"mục tiêu của lượt 116 có ba tệp (chạy thêm `tests/test_body_identifier_inventory.py`) và của lượt 117 hai tệp, còn `tests/test_billing_invoicing.py` "
    f"giữ {F116} hàm phép thử ở cả hai commit `b9b207c` và `802bb3b`, không hàm nào mất",
]
READNOTE = ("Hai việc của bản đọc trọn sổ xử lý ở lượt này: " + "; ".join(FIXES)
            + ". Chỉ báo, chưa sửa (mỗi số đếm lại bằng lệnh ở đầu lượt này): "
            f"câu đóng của AD-07, AD-08 và AD-09 ({N_A07}, {N_A08} và {N_A09} chỗ), của AD-57, AD-58 và AD-60 ({N_A57}, {N_A58} và {N_A60} chỗ) "
            f"và việc kết thúc giai đoạn bốn module ({N_S1} chỗ ở đầu dòng, {N_S2} chỗ ở cuối dòng) đều đứng trong «Việc kế» hai lần; "
            f"`$W/tmp/r116.py` và `$W/tmp/r109.py` mang cùng một câu mô tả ({N_TPL} chỗ); "
            f"câu «bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn» ({N_PG} chỗ) chưa nói đến lần chạy lại ở lượt 113 khi đóng AD-60; "
            "trường 6 của phiếu AD-59 chưa có câu trang cho phần hai; "
            f"dòng thứ hai của bảng blocker ở mục 11 có {N_BLOCK} ô cho {N_COLS} cột; "
            f"cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» ({N_MT} chỗ, câu chữ).")
assert READNOTE and "  " not in READNOTE
READNOTE += " "  # the sentence that follows (the default suite or the agents) needs its separating space


# --- facts: Git (the item commit on top of the sheet commit on top of the records of run 121) -----------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 122 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part three code:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> 52416d8"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})  # run_close keys the commits by their short hash
c.fact(prev=PREV, prev_full=git(repo, "rev-parse", PREV).strip(), files_count=len(FILES), files=FILES,
       billing_versions=[1, 2, 3, 4], migrations=["migrations/billing/004_payments.sql"])
# the sheet was amended and committed BEFORE the code: its rows name the time of that commit, not the time of this write
SHEET_STAMP = git(repo, "show", "-s", "--format=%ci", SHEET_COMMIT).strip()
SHEET_AT = c.fact(sheet_at=SHEET_STAMP[11:16])["sheet_at"]
SHEET_DAY = datetime.strptime(SHEET_STAMP[8:10] + "/" + SHEET_STAMP[5:7] + "/" + SHEET_STAMP[0:4], "%d/%m/%Y").strftime("%d/%m/%Y")
assert git(repo, "show", "-s", "--format=%ct", SHEET_COMMIT) < git(repo, "show", "-s", "--format=%ct", CODEFULL), "the sheet commit must be older than the item commit"

# --- the lock, the release of run 121, the gap, the model, the automation ----------------------------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]  # the run is labelled by its lock start (the write may fall on the next day)
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log(RELEASE)).group(1))["prev_release"]
PREVROW = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", c.rows[c._line("| Lượt trước |")])
assert PREVROW and PREVROW.group(3) == PREV_RELEASE[:5], PREVROW and PREVROW.groups()
GAP = c.fact(gap=int((stamp_of(LOCKFULL.group(2), LOCKFULL.group(3)) - stamp_of(PREVROW.group(1), PREV_RELEASE)).total_seconds() // 60))["gap"]
# The lock of this run came a day after the previous release: the loop was stopped from 14:27 on 16/12/2026 (three arrivals with the
# same environment error) until the schedule was enabled again, so the gap is read across the days (up to three of them).
PREV_DAY = c.fact(prev_release_day=f"{PREVROW.group(1)[8:]}/{PREVROW.group(1)[5:7]}/{PREVROW.group(1)[:4]}")["prev_release_day"]
assert 0 <= GAP <= 60 * 24 * 3 and (PREV_DAY == DAY or GAP > 600), (GAP, PREV_DAY, DAY)
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")["calls"]
assert CALLS["before"] == CALLS["after"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation.log")
EN, STATUS = APPF["app"]["enabled"], APPF["app"]["status"]
AUTOSTAT = (W / "logs" / f"{PREFIX}-automation.log").stat()
CHECKED = APPF["app"]["checked"]
CHECKED_DAY = c.fact(checked_day=datetime.fromtimestamp(AUTOSTAT.st_mtime).strftime("%d/%m/%Y"))["checked_day"]
# --- the stop between the two runs and how it ended: read from the state file of the run, from the CronList answer saved at the head of
# --- this arrival (tmp/r122m-resume-facts.json) and from the Docker listing of the same moment. The arrivals without a lock are counted
# --- further down, where the notes of their tally lines are read.
STATE = (W / "tmp" / "r122m-state.txt").read_text(encoding="utf-8")
STOPM = re.search(r"STOP STATE SINCE (\d\d:\d\d) ON (\d{4})-(\d\d)-(\d\d)", STATE)
RESETM = re.search(r"at (\d\d:\d\d:\d\d) «Reset to factory defaults» wiped", STATE)
DOWNM = re.search(r"«backend shutdown after signal» at (\d\d:\d\d:\d\d)", STATE)
OLDM = re.search(r"runCount (\d+), lastRunAt (\d\d:\d\d) local on (\d\d)/(\d\d)", STATE)
assert STOPM and RESETM and DOWNM and OLDM, (bool(STOPM), bool(RESETM), bool(DOWNM), bool(OLDM))
RESUMEF = json.loads((W / "tmp" / "r122m-resume-facts.json").read_text(encoding="utf-8"))
LASTM = re.search(r"(\d{4})-(\d\d)-(\d\d) (\d\d:\d\d):\d\d \+0700", RESUMEF["last_run_at_local"])
assert LASTM and RESUMEF["enabled"] is True and RESUMEF["lifecycle_status"] == "active", RESUMEF
STOP_DAY = f"{STOPM.group(4)}/{STOPM.group(3)}/{STOPM.group(2)}"
RESUME_DAY = f"{LASTM.group(3)}/{LASTM.group(2)}/{LASTM.group(1)}"
STOPF = c.fact(stop_at=STOPM.group(1), stop_day=STOP_DAY, reset_at=RESETM.group(1), down_at=DOWNM.group(1), old_runs=int(OLDM.group(1)),
               old_last_run=f"{OLDM.group(2)} ngày {STOP_DAY}", runs=RESUMEF["run_count"], resume_day=RESUME_DAY, resume_at=LASTM.group(4),
               docker=RESUMEF["docker_server_version"], containers_before=RESUMEF["containers_before_the_rebuild"],
               enabled_now=int(RESUMEF["enabled"]), enabled_before=0)
STOP_AT, RESET_AT, DOWN_AT, RESUME_AT = STOPF["stop_at"], STOPF["reset_at"], STOPF["down_at"], STOPF["resume_at"]
RUN_COUNT, OLD_RUN_COUNT, OLD_LAST_RUN, DOCKER_VERSION = STOPF["runs"], STOPF["old_runs"], STOPF["old_last_run"], STOPF["docker"]
N_CONTAINERS = c.fact(containers=len([line for line in c.log("labrebuild-1-docker-ps.out").split("\n") if line.strip()]))["containers"]
assert N_CONTAINERS == STOPF["containers_before"] and RESUME_DAY != STOP_DAY and STOP_DAY == PREV_DAY, (N_CONTAINERS, RESUME_DAY, STOP_DAY, PREV_DAY)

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
assert FPCOUNT == OLDFPCOUNT + 1 == 221, (FPCOUNT, OLDFPCOUNT)
c.trusted.update(m.group(0) for m in re.finditer(r"\d+", FPFULL))
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, old_fpcount=OLDFPCOUNT)
FPOLDHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) (sau khi .*?), (\d+) fingerprint trong tệp khóa; ", fp_row)
assert FPOLDHEAD and FPOLDHEAD.group(1) != FP and FPOLDHEAD.group(1) == "abed244c30bd" and FPOLDHEAD.group(5) == str(OLDFPCOUNT), FPOLDHEAD and FPOLDHEAD.groups()
# the migration must come AFTER the fingerprint append (the ledger's risk row says so): the mtimes of the logs say it did
assert (W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime < (W / "logs" / f"{PREFIX}-lab-migrate.log").stat().st_mtime, "the fingerprint is recorded before the migrate"

# --- the code of part three: the contract, the migration, the new module, the states (read from Git, never typed) ---------------------
CONTRACT = (repo / "migrations/billing_contract.py").read_text(encoding="utf-8")
assert "[1, 2, 3, 4]" in CONTRACT and re.search(r"==\s*\[1,\s*2,\s*3,\s*4\]", CONTRACT), "the startup gate demands [1, 2, 3, 4]"
SQL = (repo / "migrations/billing/004_payments.sql").read_text(encoding="utf-8")
TABLES = sum(1 for line in SQL.split("\n") if line.startswith("CREATE TABLE"))
RLS = sum(1 for line in SQL.split("\n") if "ENABLE ROW LEVEL SECURITY" in line)
assert "CREATE TABLE public.billing_payments" in SQL and "billing_dunning_policies" in SQL, "the migration of part three carries the four tables"
assert SQL.rstrip().endswith("INSERT INTO amc_acl.billing_versions VALUES (4);"), "the migration ends with the version row"
for path, needle in (("app/billing_payments.py", "class AssumedGateway"), ("app/billing_payments.py", "class Gateway"),
                     ("app/billing_payments.py", "invoice_void_covered"), ("app/billing.py", "past_due"), ("app/billing.py", "unpaid"),
                     ("app/billing_models.py", "BillingPayment"), ("app/billing_models.py", "BillingDunningPolicy"), ("app/billing_models.py", "paid_at"),
                     ("app/billing_invoicing.py", "paid_at"), ("app/billing_invoicing.py", "invoice_void_covered"),
                     ("app/billing_balance.py", "covered"), ("app/main.py", "billing_payments"),
                     ("migrations/apply.py", "004_payments.sql"), ("migrations/apply.py", "[(1,), (2,), (3,), (4,)]")):
    assert needle in (repo / path).read_text(encoding="utf-8"), (path, needle)
PAY = (repo / "app/billing_payments.py").read_text(encoding="utf-8")
ROUTES_PAY = len(re.findall(r"@router\.(?:post|get|put|patch|delete)\(", PAY, re.M))
assert ROUTES_PAY == 8, ROUTES_PAY  # the payment, its list, the refund, its decision and its record, the run, the schedule, the policy
assert not re.search(r"^\s*(?:import|from)\s+(?:socket|http|urllib|requests)\b", PAY, re.M), "the gateway module imports nothing that opens a connection"
DIFF = git(repo, "diff", f"{SHEET_COMMIT}..{CODEFULL}", "--", "app/billing_models.py")
CLASSES = len(re.findall(r"^\+class ", DIFF, re.M))
assert CLASSES == 4 and all(f"+class Billing{w}" in DIFF for w in ("Payment", "Refund", "DunningAttempt", "DunningPolicy")), (CLASSES, "+class BillingPayment" in DIFF)
GATEDIFF = git(repo, "diff", f"{SHEET_COMMIT}..{CODEFULL}", "--", "tests/test_billing.py")
assert "SET version = 5 WHERE version = 1" in GATEDIFF and "VALUES (6)" in GATEDIFF, "the gate test speaks version 5 where version = 1 and VALUES (6)"
TESTPAY = (repo / "tests/test_billing_payments.py").read_text(encoding="utf-8")
FUNCS_PAY = len(re.findall(r"^def (test_\w+)", TESTPAY, re.M))
assert FUNCS_PAY >= 10, FUNCS_PAY
INVENTORY = (repo / "tests/test_body_identifier_inventory.py").read_text(encoding="utf-8")
assert '"POST /api/tenants/{tenant_id}/billing/credits"' in INVENTORY and "billing/payments" not in INVENTORY, "the inventory keeps its entries; nothing of part three carries an identifier body field"
c.fact(tables_004=TABLES, rls_004=RLS, routes_payments=ROUTES_PAY, classes=CLASSES, funcs_payments=FUNCS_PAY)

# --- the targeted suites on both branches (the item commit is not made yet when they run: tree SHEET+part3, uncommitted=12) ------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
assert FIRST_SQL.startswith(f"tree {SHEET}+part3 uncommitted={UNCOMMITTED} | AD-59 part three, targeted tests on SQLite, AMC_TEST_PG unset, started "), FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith(f"tree {SHEET}+part3 uncommitted={UNCOMMITTED} | AD-59 part three, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log")["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (SV, LV)  # the lab arm runs what SQLite skips
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log"), "the lab is migrated after the fingerprint"
# The lab of this workspace already ran 004_payments.sql BEFORE the lock: the rehearsal of this run applied it from the clone
# (the clone's own lock record had received the fingerprint of the same runtime tree first). The migrate of the lock phase
# therefore ended «current» and applied nothing more. Both facts are read from files, never typed.
# --- the lab of this run was REBUILT from empty before anything else: Docker Desktop's «Reset to factory defaults» had wiped it.
# --- Every fact is read from the logs of the rebuild and of the scratch copy (prefix labrebuild-1-, no run label on purpose: a closing
# --- scans AD-59h-*); nothing is typed.
RB = "labrebuild-1-"
RBSTART = re.search(r"tree ([0-9a-f]{7}) clean \| rebuild start (\d{4})-(\d\d)-(\d\d) (\d\d:\d\d:\d\d)", c.log(RB + "head.out"))
assert RBSTART and RBSTART.group(1) == PREV, c.log(RB + "head.out")
RBST = stamp_of(f"{RBSTART.group(2)}-{RBSTART.group(3)}-{RBSTART.group(4)}", RBSTART.group(5))
RBSTAMP = c.fact(rebuild_day=f"{RBSTART.group(4)}/{RBSTART.group(3)}/{RBSTART.group(2)}", rebuild_at=RBSTART.group(5)[:5])
REBUILD_DAY, REBUILD_AT = RBSTAMP["rebuild_day"], RBSTAMP["rebuild_at"]
RBPORT = int(re.search(r"PostgreSQL ready on 127\.0\.0\.1:(\d+), database amc_test_auto", c.log(RB + "up.out")).group(1))
RBFP = c.log(RB + "fp-check.out")
RBFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", RBFP).group(1)
assert "RESULT: APPROVED" in RBFP and RBFULL[:12] == FPOLDHEAD.group(1), RBFP[-200:]
assert "Migrations and releases are current." in c.log(RB + "migrate.out")
RBVER = [line for line in c.log(RB + "versions.out").strip().splitlines() if line.strip()]
RBREAD = re.search(r"read at (\d\d:\d\d):\d\d on (\d{4})-(\d\d)-(\d\d)", RBVER[0])
assert RBREAD and f"{RBREAD.group(4)}/{RBREAD.group(3)}/{RBREAD.group(2)}" == REBUILD_DAY, RBVER[0]
RBCORE = re.search(r"amc_schema_versions \[([\d, ]+)\] \((\d+) rows\)", RBVER[1])
assert RBCORE and [int(x) for x in RBCORE.group(1).split(", ")] == list(range(2, 28)), RBVER[1]
RBTABLES = int(re.search(r"public tables (\d+) \|", RBVER[2]).group(1))
RBLINES = {m.group(1): json.loads(m.group(2)) for m in (re.match(r"(\w+_versions) (\[.*\])$", line) for line in RBVER[2:]) if m}
assert RBLINES == {"billing_versions": [1, 2, 3], "commercial_versions": [1], "influence_versions": [1, 2, 3, 4, 5, 6, 7], "quote_versions": [1, 2, 3, 4],
                   "support_versions": [1, 2, 3], "webhook_versions": [1]}, RBLINES
c.fact(rebuild_read_at=RBREAD.group(1), rebuild_port=RBPORT, rebuild_rows=int(RBCORE.group(2)), rebuild_tables=RBTABLES, rebuild_lines=RBLINES,
       rebuild_core=list(range(2, 28)), postgres_image_tag=16, rebuild_fingerprint=RBFULL[:12])
# --- 004_payments.sql ran for the FIRST time on a scratch copy of the rebuilt lab, and the lab arm of the item's test files was red
# --- twice there before it was green: two faults of the tests, none of the migration or of the code (read from the logs)
SCRLOG = W / "logs" / (RB + "scratch-apply.out")
SCM = re.search(r"004 applied in one transaction and committed on the scratch copy: versions \[1, 2, 3, 4\] \| new tables \[(.*?)\] \| new functions (\d+)", c.log(SCRLOG.name))
assert SCM and "scratch copy created from the lab database: billing versions [1, 2, 3]" in c.log(RB + "scratch-create.out"), c.log(SCRLOG.name)
SC_TABLES = re.findall(r"'(billing_\w+)'", SCM.group(1))
assert SC_TABLES == ["billing_dunning_attempts", "billing_dunning_policies", "billing_payments", "billing_refunds"], SC_TABLES
SCST = datetime.fromtimestamp(SCRLOG.stat().st_mtime)
SCRATCH = c.fact(scratch_day=SCST.strftime("%d/%m/%Y"), scratch_at=SCST.strftime("%H:%M"), scratch_tables=SC_TABLES, scratch_funcs=int(SCM.group(2)))
assert RBST < SCST and SCRATCH["scratch_day"] == REBUILD_DAY, (RBST, SCST)
ARMS = []  # each arm on the scratch copy: passed, failed, the minute its log line was stamped (when the arm ENDED), the day
for n in (1, 2, 3):
    stext = (W / "tmp" / "r122-w0" / "logs" / f"{PREFIX}-scratch-{n}-lab-1.log").read_text(encoding="utf-8")
    first = stext.split("\n")[0]
    ended = re.search(r"started (\d\d:\d\d):\d\d on (\d{4})-(\d\d)-(\d\d)", first)
    line, seconds = summary_of(stext)
    failed = int((re.search(r"(\d+) failed", line) or re.search(r"(0) failed", "0 failed")).group(1))
    passed = int(re.search(r"(\d+) passed", line).group(1))
    assert ended and "on the SCRATCH copy" in first and f"pytest exit={1 if failed else 0}" in stext, (first, line)
    ARMS.append(c.fact(**{f"scratch_arm{n}": [passed, failed, ended.group(1), f"{ended.group(4)}/{ended.group(3)}/{ended.group(2)}"]})[f"scratch_arm{n}"])
c.fact(scratch_arms=ARMS)
assert [(a[0], a[1]) for a in ARMS] == [(79, 2), (80, 1), (81, 0)] and ARMS[2][0] == int(LV["passed"]), ARMS
assert all(a[3] == SCRATCH["scratch_day"] for a in ARMS) and SCST.strftime("%H:%M") < ARMS[0][2] < ARMS[1][2] < ARMS[2][2], ARMS  # the stamps are HH:MM strings
REHLOGS = sorted((W / "tmp" / "r122-w0" / "logs").glob(f"{PREFIX}-rehearsal-*-lab-migrate.out")) if (W / "tmp" / "r122-w0" / "logs").exists() else []
REHDT = datetime.fromtimestamp(REHLOGS[-1].stat().st_mtime) if REHLOGS else None
assert REHDT is None or SCST < REHDT < stamp_of(LOCKFULL.group(2), LOCKFULL.group(3)), (SCST, REHDT)  # scratch copy, then the lab, then the lock
VERLOG = W / "logs" / f"{PREFIX}-labver-after-migrate.out"
LABVER = c.log(VERLOG.name).strip().splitlines()[-1] if VERLOG.exists() else None
assert LABVER is not None and LABVER.endswith("[1, 2, 3, 4]"), LABVER  # patch 5: the lab answers version 4 after the migrate (part FP reads it under the lock)
MIGRATED = ((f"migration `004_payments.sql` chạy lần đầu lúc {SCRATCH['scratch_at']} ngày {SCRATCH['scratch_day']} trên bản sao nháp của lab (`amc_test_r122_scratch`), "
             f"rồi áp lên lab ở lượt tập dượt trước khóa ({REHDT.strftime('%H:%M')} ngày {REHDT.strftime('%d/%m/%Y')}, trên bản sao có bản ghi khóa riêng), "
             f"nên lệnh migrate dưới khóa thấy hiện hành và không áp gì thêm; lab trả `{LABVER}`")
            if REHDT is not None else
            f"migration `004_payments.sql` chạy lần đầu lúc {SCRATCH['scratch_at']} ngày {SCRATCH['scratch_day']} trên bản sao nháp của lab (`amc_test_r122_scratch`), "
            f"rồi áp lên lab ở lượt tập dượt trước khóa trên bản sao, nên lệnh migrate dưới khóa thấy hiện hành")
c.fact(rehearsal_migrate=(REHDT.strftime("%H:%M") if REHDT else None), labver=LABVER)
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))
# the «Lab» row says the lab runs 004 since before the lock (the sentence the records owe, as run 119 did for 003)
LABOLD = "dòng thanh toán ở mức 3 theo lần đọc lúc 05:48 ngày 16/12/2026"
lab_row = c.rows[c._line("| Lab |")]
assert lab_row.count(LABOLD) == 1, lab_row.count(LABOLD)
c.swap("| Lab |", LABOLD, f"dòng thanh toán ở mức 4 ({MIGRATED})")
REBUILD_NOTE = (f"Lab dựng lại từ rỗng lúc {REBUILD_AT} ngày {REBUILD_DAY} sau khi Docker Desktop bị «Reset to factory defaults» lúc {RESET_AT} ngày {STOP_DAY} xóa mọi image, container và volume của Docker trên máy (không do vòng lặp; {N_CONTAINERS} container còn lại lúc kiểm trước khi dựng lại): "
                f"`auto_lab.py up` tạo lại `amc-auto-pg` từ `postgres:16-alpine` (tải lại; PostgreSQL sẵn sàng trên loopback ở cổng {RBPORT}), fingerprint của cây `{PREV}` (`{RBFULL[:12]}`) APPROVED trước khi migrate, `migrate` áp cả chuỗi lên cơ sở dữ liệu trống và kết thúc «Migrations and releases are current.»; "
                f"đọc bằng lệnh lúc {RBREAD.group(1)}: lõi 2 đến 27 ({RBCORE.group(2)} dòng), thanh toán [1, 2, 3], thương mại [1], PR & Influence [1 đến 7], support desk [1, 2, 3], bộ nhận webhook [1], báo giá [1, 2, 3, 4], {RBTABLES} bảng ở lược đồ public (`$W/logs/labrebuild-1-versions.out`); bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại. ")
c.swap("| Lab |", "| Lab | Đo ở lượt 13:58 ngày 15/12/2026: `amc-auto-pg` đang chạy trên loopback", f"| Lab | {REBUILD_NOTE}Đo ở lượt 13:58 ngày 15/12/2026: `amc-auto-pg` đang chạy trên loopback")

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
    assert HEADM and HEADM.group(3) == "9e40027" and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
    OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
    OLDHEAD7 = HEADM.group(3)
    assert OLDFLOOR == [1275, 778, 497, 43], OLDFLOOR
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
assert values == [121, 119, 2, 27, 6, 22], values
RUN = values[0] + 1
assert RUN == 122, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 123, NEXT
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
NEW_TALLY = tally_lines[folded_before:]  # the runs without a lock since the last closing: each adds one line before it ends (ledger, the line under the counters)
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d (BUSY|BLOCKED) AD-59$", line) for line in NEW_TALLY), (len(tally_lines), folded_before, NEW_TALLY)
# each run without a lock leaves a note for its own tally line (tmp/r122-lockless.json of this workspace: a list of {tally, at, kind, cause}); the closing quotes it
NOTES_PATH = W / "tmp" / "r122-lockless.json"
NOTES = json.loads(NOTES_PATH.read_text(encoding="utf-8")) if NOTES_PATH.exists() else []
assert all(sum(1 for note in NOTES if note["tally"] == line) == 1 for line in NEW_TALLY), (NEW_TALLY, NOTES)
GROUPS = []  # the runs without a lock in the order of their tally lines; an equal cause shares one bracket (the times together)
for line in NEW_TALLY:
    note = next(n for n in NOTES if n["tally"] == line)
    if GROUPS and (GROUPS[-1]["kind"], GROUPS[-1]["cause"]) == (note["kind"], note["cause"]):
        GROUPS[-1]["at"].append(note["at"])
    else:
        GROUPS.append({"at": [note["at"]], "kind": note["kind"], "cause": note["cause"]})
LOCKLESS_LIST = "; ".join(f"{', '.join(g['at'])}, {g['kind']}: {g['cause']}" for g in GROUPS)
c.fact(lockless_groups=len(GROUPS), lockless_lines=len(NEW_TALLY))
LOCKLESS_NOTE = f"Giữa lượt {values[0]} và lượt này có {words(TALLY_DELTA)} lượt không có khóa ({LOCKLESS_LIST}). " if TALLY_DELTA else ""
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [122, 120, 2, 27 + TALLY_DELTA, 7, 23], NEW_COUNTERS
# the arrivals without a lock since the last closing: the three that ended with the environment error and the ones of the stop state (their notes say which)
STOPCAUSE = (W / "tmp" / "r122-lockless-cause-stop.txt").read_text(encoding="utf-8").strip()
STOPTIMES = sorted(note["tally"] for note in NOTES if note["cause"] == STOPCAUSE)
ERRTIMES = sorted(note["tally"] for note in NOTES if note["cause"] != STOPCAUSE)
N_STOPF = c.fact(stop_arrivals=len(STOPTIMES), error_arrivals=len(ERRTIMES))
N_STOP, N_ERR = N_STOPF["stop_arrivals"], N_STOPF["error_arrivals"]
assert N_STOP + N_ERR == TALLY_DELTA and N_ERR == 3 and N_STOP > 0, (N_STOP, N_ERR, TALLY_DELTA)
assert all(t[:10] == f"{STOPM.group(2)}-{STOPM.group(3)}-{STOPM.group(4)}" for t in STOPTIMES + ERRTIMES), STOPTIMES + ERRTIMES
FIRST_STOP, LAST_STOP = STOPTIMES[0][11:16], STOPTIMES[-1][11:16]
SCRATCH_NOTE = (f"trên bản sao nháp đó `004_payments.sql` tạo {len(SC_TABLES)} bảng (`{'`, `'.join(SC_TABLES)}`) và {SCRATCH['scratch_funcs']} hàm mới; "
                f"nhánh lab của năm tệp phép thử trên bản sao nháp đỏ hai lần rồi xanh ({ARMS[0][0]} đạt {ARMS[0][1]} lỗi, xong lúc {ARMS[0][2]}; {ARMS[1][0]} đạt {ARMS[1][1]} lỗi, xong lúc {ARMS[1][2]}; "
                f"{ARMS[2][0]} đạt, xong lúc {ARMS[2][2]} ngày {ARMS[2][3]}) vì hai lỗi của phép thử, không phải của migration hay của mã: "
                "`tests/test_billing.py` ghim số chính sách dòng của bốn bảng là 10 trong khi `004` thêm đúng hai chính sách của chủ bảng trên `subscriptions` (đọc và thay đổi, đúng thiết kế), "
                "và phép thử «luật đã chuyển xuống cơ sở dữ liệu» ghi thẳng `active` sang `unpaid` để chứng minh sự từ chối sau khi chính nó tạo một lần thanh toán thất bại đưa thuê bao sang `past_due`, từ đó sang `unpaid` là một bước hợp lệ; "
                "sửa ở hai tệp phép thử (số 12 kèm danh sách năm chính sách của `subscriptions`; phép ghi `active` sang `unpaid` đọc lúc thuê bao còn `active`, kèm phép đối chứng `past_due` sang `ended` bị từ chối), mã và migration không đổi. ")
c.fact(old_policy_pin=10, new_policy_pin=12, policies_of_subscriptions=5, scratch_note=SCRATCH_NOTE)
RESUME_NOTE = (f"Giữa hai lượt có khóa vòng lặp dừng từ {STOP_AT} ngày {STOP_DAY} vì {N_ERR} lượt liên tiếp cùng lỗi môi trường (Docker Desktop hỏng: backend ngừng từ {DOWN_AT} ngày {STOP_DAY}, rồi «Reset to factory defaults» lúc {RESET_AT} cùng ngày xóa mọi image, container và volume của Docker trên máy, lab AMC kể cả; không do vòng lặp): "
               f"`CronPauseSelf` trả `paused:false` vì lịch đã tạm dừng từ trước (`enabled` {STOPF['enabled_before']}, {OLD_RUN_COUNT} lần chạy, lần cuối lúc {OLD_LAST_RUN}), nên {N_STOP} lượt đến từ {FIRST_STOP} đến {LAST_STOP} ngày {STOP_DAY} không lấy khóa, không sửa sổ, không phát triển và dòng «Trạng thái lịch» của sổ không đổi; "
               f"lịch được bật lại và Docker chạy lại (engine {DOCKER_VERSION}, {N_CONTAINERS} container) trước lượt này: `CronList` lúc đầu lượt báo `enabled` {EN}, trạng thái `{STATUS}`, {RUN_COUNT} lần chạy, lần gần nhất lúc {RESUME_AT} ngày {RESUME_DAY}; "
               f"vòng lặp đọc việc chủ dự án khắc phục Docker và bật lại lịch là lời tiếp tục, vì không có lời nhắn «tiếp tục» riêng — giả định ghi ở đây. "
               f"Lab dựng lại từ rỗng lúc {REBUILD_AT} ngày {REBUILD_DAY} trước mọi việc khác (ghi ở «Lab»); {SCRATCH_NOTE}"
               f"Bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại. ")
c.fact(resume_note=RESUME_NOTE)
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 14; review gần nhất ở đầu lượt 23:15 ngày 15/12/2026", review_note
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("14", "15", "123"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131", ra32 and ra32.groups()
NEXT_REVIEW_RUN, NEXT_R32 = int(sched.group(5)), int(ra32.group(4))  # a run without a lock consumes no run number: the targets of the review and of rà 32 stay (the closing library derives the review target from the counters; the first rehearsal of this patch moved them to 124 and 132 and the library refused)
c.fact(next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32)
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tb = {}
for r in items:
    key = r.rstrip().split("|")[-2].strip()
    tb[key] = tb.get(key, 0) + 1
DONE = tb["DONE"]
assert (len(items), DONE, tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"]) == (62, 25, 33, 1, 3), (len(items), tb)
c.items(len(items), DONE)
assert words(122) == "một trăm hai mươi hai" and words(120) == "một trăm hai mươi" and words(2) == "hai", (words(122), words(120), words(2))
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
# the schedule row stands in one of TWO shapes: the state stood at the previous run too (A), or the state changed there (B);
# both shapes are accepted, the way run 121 wrote them (ported into this run)
LICH_A = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo (?:hoạt động trở lại|tạm dừng)", lich)
LICH_B = re.search(r"Ứng dụng báo `enabled` (\d+), trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\); trước đó `enabled` (\d+), trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+), sau ([\w ]+?) lượt liên tiếp báo (?:hoạt động trở lại|tạm dừng)", lich)
assert (LICH_A is None) + (LICH_B is None) == 1, "the schedule row is in one of the two known shapes"
if LICH_A:
    assert (LICH_A.group(2), LICH_A.group(3)) == (str(values[0] - 1), str(values[0])), LICH_A.groups()
    PREV_STATUS, STATE_FIRST = LICH_A.group(1), int(LICH_A.group(2))
    ENOLD = re.search(r"Ứng dụng báo `enabled` (\d+), " + re.escape(LICH_A.group(0)), lich)  # the enabled flag stands right before the status sentence
    assert ENOLD, lich[:300]
    EN_BEFORE, EN_STATE = int(ENOLD.group(1)), int(ENOLD.group(1))
    EN_PREV = EN_STATE  # the enabled flag of the latest previous state, the one PREV_STATUS names
    PAIR_BEFORE = f"ở đầu lượt {LICH_A.group(2)} và lượt {LICH_A.group(3)}"
    ORD_BEFORE = words_to_number(LICH_A.group(7))
    SENT_OLD, SENT_PREFIX = LICH_A.group(0), f"Ứng dụng báo `enabled` {ENOLD.group(1)}, "
else:
    g = LICH_B
    assert (g.group(3), g.group(6), g.group(11)) == (str(values[0]), str(values[0] - 1), str(values[0] - 1)), g.groups()
    PREV_STATUS, STATE_FIRST = g.group(2), int(g.group(3))
    EN_BEFORE, EN_STATE, ST_BEFORE = int(g.group(8)), int(g.group(1)), g.group(9)
    EN_PREV = EN_STATE  # patch 5: in this shape EN_BEFORE is the flag of the state BEFORE the last one (it goes with ST_BEFORE); PREV_STATUS goes with EN_STATE
    OLDB = {"enabled": EN_BEFORE, "status": ST_BEFORE, "first": int(g.group(10)), "last": int(g.group(11)), "streak": words_to_number(g.group(12))}
    assert OLDB["streak"] is not None, g.group(12)  # the clause about the state BEFORE the last one, kept for the facts only
    PAIR_BEFORE = f"ở đầu lượt {STATE_FIRST}" if STATE_FIRST == values[0] else f"ở đầu lượt {STATE_FIRST} và lượt {values[0]}"
    ORD_BEFORE = values[0] - STATE_FIRST + 1  # the streak of the state that the row names (it ended with the previous run)
    SENT_PREFIX = f"Ứng dụng báo `enabled` {g.group(1)}, "
    SENT_OLD = g.group(0)[len(SENT_PREFIX):]
SAME = (PREV_STATUS == STATUS and EN_STATE == EN)  # the state itself must be the same, with its own enabled flag
STREAK_OF = {"active": "hoạt động trở lại", "paused": "tạm dừng"}  # what a streak of runs reports: active again, or paused
assert STATUS in STREAK_OF and PREV_STATUS in STREAK_OF, (STATUS, PREV_STATUS)
assert (EN, STATUS) == (STOPF["enabled_now"], RESUMEF["lifecycle_status"]) and (EN_PREV, PREV_STATUS) == (STOPF["enabled_before"], "paused") and not SAME, (EN, STATUS, EN_PREV, PREV_STATUS, SAME)  # patch 5: the schedule was enabled again between the two runs
if not SAME:  # patch 5b: the head of the row names the enabled flag of the NEW state (it used to keep the flag of the previous state)
    assert lich.count(SENT_PREFIX) == 1 and (" " + SENT_PREFIX) in lich, (lich.count(SENT_PREFIX), lich[:60])  # the sentence follows the sentence of the check
    c.swap("| Lịch |", SENT_PREFIX, f"Ứng dụng báo `enabled` {EN}, ")
c.fact(app_state_before_old=OLDB if LICH_B else None)
ORD_AFTER = (RUN - STATE_FIRST + 1) if SAME else 0
c.fact(app_enabled_before=EN_PREV, app_enabled_older=EN_BEFORE, app_status_before=PREV_STATUS, app_enabled=EN, app_status=STATUS, app_state_same=int(SAME), app_state_first=STATE_FIRST, ordinal_before=ORD_BEFORE, ordinal_after=ORD_AFTER, ordinal_after_streak=ORD_AFTER)
if SAME:
    assert words(ORD_AFTER) == "hai" and ORD_AFTER >= 2, (ORD_AFTER, PREV_STATUS, STATUS)
SENT_NEW = (f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {words(ORD_AFTER)} liên tiếp báo {STREAK_OF[STATUS]}" if SAME else
            f"trạng thái `{STATUS}` ở đầu lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}); "
            f"trước đó `enabled` {EN_PREV}, trạng thái `{PREV_STATUS}` {PAIR_BEFORE}, sau {words(ORD_BEFORE)} lượt liên tiếp báo {STREAK_OF[PREV_STATUS]}")
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED})"),
        (SENT_OLD, SENT_NEW),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
NEW_LICH = c.rows[c._line("| Lịch |")]
LICHHEAD = (f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" if SAME else
            f"Ứng dụng báo `enabled` {EN}, trạng thái `{STATUS}` ở đầu lượt {RUN} (lượt {RUN} mở lúc {LOCK}")
assert LICHHEAD in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
LICHSTREAK = (f"lượt thứ {words(ORD_AFTER)} liên tiếp" if SAME else f"trạng thái `{PREV_STATUS}` {PAIR_BEFORE}, sau {words(ORD_BEFORE)} lượt liên tiếp")
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and LICHSTREAK in NEW_LICH, NEW_LICH[:400]
if TALLY_DELTA:  # the runs without a lock since the last closing are counted here; they consume no run number, so the targets of the review and of rà 32 stay
    assert NEW_LICH.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
if PREV_DAY != DAY:  # the lock came on another day than the previous release: the row says the gap in a sentence of its own
    GAPNOTE = (f" Khoảng cách {GAP} phút từ lúc lượt {values[0]} nhả khóa ngày {PREV_DAY} đến lúc lượt {RUN} lấy khóa đi qua lần dừng của vòng lặp "
               f"(từ {STOP_AT} ngày {STOP_DAY} đến {RESUME_AT} ngày {RESUME_DAY}; ghi ở «Lượt trước»).")
    c.swap("| Lịch |", f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED}).", f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED}).{GAPNOTE}")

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
assert "Bổ sung ở lượt 122" in ROW8 and "AssumedGateway" in ROW8 and "POST /invoices" in ROW8, "the sheet amendment of this run stands in field 8"
assert "Bổ sung ở lượt 122" in ROW9 and "[1, 2, 3, 4]" in ROW9, "the sheet amendment of this run stands in field 9"
assert "Bổ sung ở lượt 122" in ROW11 and "test_billing_payments.py" in ROW11, "the sheet amendment of this run stands in field 11"
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "9", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
AMEND11 = BEFORE_LEN["11"] - RUN_BEFORE["11"]  # the whole-run growth of field 11 before the progress note (the amendment, its space included)
NOTE_BUDGET = c.fact(note_budget=500 - AMEND11 - 1)["note_budget"]
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit mã phần ba; cha là commit bổ sung phiếu `{SHEET}`, ông là `{PREV}` ghi sổ của lượt 121; "
        f"fingerprint runtime `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY}, {FPCOUNT} trong tệp khóa), lab chạy dòng thanh toán ở mức 4. "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo."))
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, mã phần ba ở `{CODE}`): cổng giả định trong tiến trình trả lời tất định theo `simulated_outcome`, không mạng, không bí mật; "
           f"thanh toán ghi `pending` rồi quyết trong cùng một giao dịch, cùng khóa cùng nội dung không ghi lần hai; hóa đơn `open` thành `paid` khi đủ số và mở lại khi một lần hoàn tiền ghi làm thiếu; "
           f"thất bại đưa thuê bao `past_due` ngay và mở lịch ba lần thử, hết lịch mà hóa đơn vẫn mở thì `unpaid` (không cấp việc, không mở kỳ, vẫn thanh toán và hủy được). "
           f"Chưa làm: trang phần ba, đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần ba.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run (the sheet touches field 10 never)
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
if not RUNNING:
    FIELD11_REC = (f"Lượt {RUN}: `tests/test_billing_payments.py` mới chạy kèm bốn tệp đã có: SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, lab {LV['passed']} đạt; "
                   f"sàn mới {FLOOR[0]} ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua) vì tệp mới +{DELTA}.")
else:
    FIELD11_REC = (f"Lượt {RUN}: `tests/test_billing_payments.py` mới chạy kèm bốn tệp đã có: SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, lab {LV['passed']} đạt; "
                   f"bộ mặc định khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ.")
assert len(FIELD11_REC) <= NOTE_BUDGET, (len(FIELD11_REC), NOTE_BUDGET)  # the progress note must fit what the amendment left of 500
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59h-*` (không kể tệp chứa token); công cụ `$W/tmp/r122.py`, `$W/tmp/r122_messages.py`, `$W/tmp/r122_sheet.py`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))  # the sheet of AD-59 only: two ledger rows carry this prefix
OLD15 = ("Lượt 122 mở phần ba theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `004_payments.sql` đưa dòng thanh toán lên `[1, 2, 3, 4]`, "
         "một fingerprint mới, nhánh lab, rồi trang phần ba.")
assert c.rows[F15].count(OLD15) == 1, c.rows[F15].count(OLD15)
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[F15]))
c.rows[F15] = c.rows[F15].replace(OLD15, f"Lượt {RUN} bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã, và viết mã phần ba ở `{CODE}` (cổng giả định, thanh toán, hoàn tiền, nhắc nợ; "
                                        f"migration `004_payments.sql` đưa dòng thanh toán lên `[1, 2, 3, 4]`, fingerprint số {FPCOUNT}).")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: mã phần ba ở `{CODE}` (cổng giả định không mạng, không bí mật, thanh toán có khóa yêu cầu, hoàn tiền không vượt số đã ghi là thành công, nhắc nợ `past_due` rồi `unpaid`, migration `004_payments.sql` `[1, 2, 3, 4]`, fingerprint `{FP}`). "
        f"Lượt {NEXT} vẽ trang phần ba với bước mới trong `tests/browser_billing.py` (bổ sung trường 8 cho trang TRƯỚC khi vẽ trang: các mục thanh toán giả định, hoàn tiền và nhắc nợ), "
        f"rồi ở một lượt sau đo đột biến nhánh `except` của các đường mới và chốt hành trình nghiệm thu cố định của phần ba.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL, GROWN)  # the caps of review 12 count the whole run (sheet amendment included)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN  # only the five fields of a closing grow here

# --- section 7: the row of AD-59 names the code of part three -----------------------------------------------------------------------------
OLD_TAIL = "còn phần ba | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"phần ba có mã ở `{CODE}` (lượt {AT} ngày {WDAY}: migration `004_payments.sql` nâng dòng thanh toán lên `[1, 2, 3, 4]`, cổng giả định `AssumedGateway` trong tiến trình, "
        f"thanh toán có khóa yêu cầu, hoàn tiền theo số đã ghi là thành công, nhắc nợ `past_due` và `unpaid`; cả nhóm tệp phép thử: SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, ruff đạt); "
        f"còn trang phần ba, đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần ba | IN_PROGRESS |")

# --- archive: the journal row, the TWO rows of part B (the erratum first, then the design decision on top), the fingerprint table, the measurements, one lesson ----
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Mã phần ba của AD-59 (`{CODE}`; phiếu bổ sung trường 8, trường 9, trường 11 trước mã ở `{SHEET}`): migration `004_payments.sql` của dòng thanh toán lên phiên bản 4 "
    f"(bốn bảng `billing_payments`, `billing_refunds`, `billing_dunning_attempts`, `billing_dunning_policies` không bao giờ xóa dòng, ghi qua hàm `SECURITY DEFINER` giữ khóa tư vấn của tenant, hợp đồng `[1, 2, 3, 4]`), cổng giả định `AssumedGateway` trong tiến trình trả lời tất định theo `simulated_outcome`, "
    f"thanh toán ghi `pending` rồi quyết trong cùng một giao dịch với khóa yêu cầu, hóa đơn `open` thành `paid` khi đủ số và mở lại khi một lần hoàn tiền ghi làm thiếu, nhắc nợ `past_due` rồi `unpaid` theo lịch ba lần thử của tenant. "
    f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi trước khi migrate lab ({FPCOUNT} trong tệp khóa); {MIGRATED}. "
    + LOCKLESS_NOTE + RESUME_NOTE
    + (f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — tệp mới `tests/test_billing_payments.py` thêm {DELTA} phép thử; lý do ghi ở trường 11 của phiếu AD-59."
        if not RUNNING else
        f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác.")
    + f" Không gọi mô hình. "
    f"| `{SHEET}` (bổ sung phiếu trước mã) và `{CODE}` ({len(FILES)} tệp: ba tệp mới (migration `004`, module cổng, tệp phép thử của phần ba), mã và hợp đồng của dòng thanh toán, bộ áp migration, bản ghi khóa runtime, hai tệp phép thử đã có) và commit sổ của lượt này | `$W/logs/AD-59h-*` (không kể tệp chứa token) | "
    f"Lượt {NEXT}: trang phần ba (trường 8 trước trang, hành trình Chromium), rồi đột biến nhánh `except` và hành trình nghiệm thu cố định của phần ba ở một lượt sau" + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
DESIGN = (W / "tmp" / "r122-design.md").read_text(encoding="utf-8")
ISEC = DESIGN[DESIGN.index("## I. Rows of archive part B"):]
DEC_BLOCK = ISEC[ISEC.index("Decision row"):ISEC.index("Erratum row")]
ERR_BLOCK = ISEC[ISEC.index("Erratum row"):ISEC.index("Findings of the full read")]


def part_b_cells(block):
    found = dict((m.group(1).strip(), m.group(2).strip()) for m in re.finditer(r"^- ([^:\n]+): « ?(.*?) ?»$", block, re.M))
    assert sorted(found) == ["Lý do", "Người quyết", "Phương án đã loại", "Rủi ro còn lại", "Việc quyết"], sorted(found)
    return found


def part_b_row(cells_of_block):
    row = f"| {DAY} | " + " | ".join(cells_of_block[k] for k in ("Việc quyết", "Lý do", "Phương án đã loại", "Rủi ro còn lại", "Người quyết")) + " |"
    row = row.replace("{SHEET}", SHEET).replace("{ITEM}", CODE)  # {ITEM} of the design is the item commit, read from Git
    assert "{" not in row and "}" not in row, row[:120]
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(row))  # the numbers of the design's own rows are read, not typed
    return row


ERRROW = part_b_row(part_b_cells(ERR_BLOCK))
c.decision(ERRROW)  # the erratum goes in first; the design decision of part three is written on top of it below
ANCHOR = "| 15/12/2026 | Mỗi phần của `AD-59` đóng bằng một hành trình nghiệm thu cố định"
bi2 = c._table("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", lambda s: s == "|---|---|---|---|---|---|")
janchor = next(i for i in range(bi2, len(c.arows)) if c.arows[i].startswith(ANCHOR))
NDEC = c.fact(ndec_after=janchor - (bi2 + 2) + 1)["ndec_after"]
assert NDEC == 12, NDEC  # the decisions of AD-59 in part B, measured from the first row down to the part-one journey row
assert c.rows[c._line("| Việc kế |")].count("9 quyết định ở lưu trữ phần B;") == 1  # the wrong count stands once, right before the swap in the rows section
DECROW = part_b_row(part_b_cells(DEC_BLOCK))
c.decision(DECROW)  # the design decision of part three stands on top of part B
di = c._table("| Lần | Commit | Interpreter | Fingerprint | Lý do |", lambda s: s == "|---|---|---|---|---|")
assert c.arows[di + 2].startswith(f"| {OLDFPCOUNT} | trước `39e913e`"), c.arows[di + 2][:60]
FPREASON = ("AD-59: mã phần ba (cổng giả định `AssumedGateway` trong tiến trình, thanh toán có khóa yêu cầu, hoàn tiền theo số đã ghi là thành công, nhắc nợ `past_due` và `unpaid`: "
            "`migrations/billing/004_payments.sql`, `migrations/billing_contract.py`, `migrations/apply.py`, `app/billing_payments.py`, `app/billing.py`, `app/billing_models.py`, `app/billing_invoicing.py`, `app/billing_balance.py`, `app/main.py`)")
c.arows[di + 2:di + 2] = [f"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | {PYVER} | `{FPFULL}` | {FPREASON} |"]
c.measure(f"| Mục tiêu AD-59 phần ba (`tests/test_billing_payments.py` mới, chạy kèm `tests/test_billing.py`, `tests/test_billing_invoicing.py`, `tests/test_billing_balance.py`, `tests/test_body_identifier_inventory.py`), SQLite rồi PostgreSQL lab, "
          f"cây chưa commit lúc chạy được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; "
          f"fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab; migrate kết thúc «Migrations and releases are current.»; {MIGRATED} |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): "
              f"thêm {G0} đạt và {G1} bỏ qua, đều do tệp mới `tests/test_billing_payments.py` của phần ba; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]} |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")

# --- the ledger: counters, schedule, floors (finished only), fingerprint, previous run, rows, checkpoint ----------------------------------
RISK_RESET = (f"| Docker Desktop bị «Reset to factory defaults» lúc {RESET_AT} ngày {STOP_DAY} (không do vòng lặp; backend của nó đã ngừng từ {DOWN_AT} cùng ngày): mọi image, container và volume của Docker trên máy bị xóa, lab AMC kể cả; "
              f"{N_ERR} lượt làm việc liên tiếp của lượt {RUN} kết thúc không có khóa vì cùng lỗi môi trường và vòng lặp dừng từ {STOP_AT} ngày {STOP_DAY} đến {RESUME_AT} ngày {RESUME_DAY} "
              f"| Lab mất dữ liệu hành trình (dựng lại từ rỗng được); các dự án khác trên máy mất container và volume của họ; vòng lặp mất hơn một ngày "
              f"| Chủ dự án (không dùng lại nút reset; sao lưu volume của các dự án khác) | Đã xử lý một phần: lab dựng lại lúc {REBUILD_AT} ngày {REBUILD_DAY}, các dòng ở đúng phiên bản cuối; bộ PostgreSQL đầy đủ chưa chạy lại trên lab mới |")
RISK_STOP = (f"| `CronPauseSelf` trả `paused:false` khi lịch đã tạm dừng từ trước mà lời gọi vẫn đến liên tục ({N_STOP} lượt không có khóa từ {FIRST_STOP} đến {LAST_STOP} ngày {STOP_DAY}, gần như mỗi phút): vòng lặp không tự dừng được các lượt và không ghi được dòng «YÊU CẦU DỪNG» vào sổ khi không có khóa, còn mỗi lần đến buộc phiên đọc lại toàn bộ lịch sử "
             f"| Chi phí phiên tăng theo số lần đến; trạng thái dừng chỉ nằm ở nhật ký đếm và các ghi chú cho lần chốt sau "
             f"| Chủ dự án (dừng phiên hoặc lịch trong ứng dụng) | Đã xử lý ở lượt {RUN}: các lượt được đếm ở `$W/logs/run-tally.log` và gộp vào bộ đếm «không có khóa»; lịch được bật lại lúc {RESUME_AT} ngày {RESUME_DAY} |")
assert cells(RISK_RESET) == cells(RISK_STOP) == 4, (cells(RISK_RESET), cells(RISK_STOP))
r0 = c._line("| Rủi ro | Ảnh hưởng | Chủ quyết định | Trạng thái |")
rb_ = c._line("Blocker: việc đang không tiến được.")
rlast = max(i for i in range(r0, rb_) if c.rows[i].startswith("| ") and not c.rows[i].startswith("|---"))
assert c.rows[rlast].startswith("| Lượt 96 (AD-60, ghi lúc 17:17 ngày 14/12/2026): route gán người phụ trách"), c.rows[rlast][:90]
c.rows[rlast + 1:rlast + 1] = [RISK_RESET, RISK_STOP]  # two risk rows at the end of the risk table of section 11
c.fact(risk_rows_added=2)
c.counters(*NEW_COUNTERS, review_note)
if not RUNNING:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (mã phần ba của AD-59: `app/billing_payments.py`, `app/billing.py`, `app/billing_models.py`, "
           f"`app/billing_invoicing.py`, `app/billing_balance.py`, `app/main.py`, `migrations/apply.py`, `migrations/billing/004_payments.sql`, `migrations/billing_contract.py`, `tests/test_billing_payments.py`, `tests/test_billing.py`, fingerprint runtime `{FP}`): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). "
           f"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {G0} đạt và {G1} bỏ qua, đều do tệp mới `tests/test_billing_payments.py` của phần ba; lý do ghi ở trường 11 của phiếu AD-59 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEAD = re.search(r"Mặc định (\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(lần đạt sàn gần nhất: lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, (sàn mới[^;]*); ", kt)
    assert KHEAD and (int(KHEAD.group(1)), int(KHEAD.group(2)), int(KHEAD.group(3)), int(KHEAD.group(4))) == tuple(OLDFLOOR) and KHEAD.group(7) == OLDHEAD7, KHEAD.groups() if KHEAD else None
    c.swap("| Kiểm thử |", KHEAD.group(0), f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, "
           f"sàn mới sau khi thêm tệp `tests/test_billing_payments.py` của phần ba AD-59; lượt {KHEAD.group(5)} ngày {KHEAD.group(6)}, cây `{KHEAD.group(7)}`, {KHEAD.group(8)}; ")
fp = c.rows[c._line("| Fingerprint runtime |")]
c.swap("| Fingerprint runtime |", FPOLDHEAD.group(0), f"fingerprint mới nhất `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} sau khi thêm mã phần ba của AD-59 (cổng giả định `AssumedGateway` trong tiến trình, thanh toán có khóa yêu cầu, hoàn tiền theo số đã ghi là thành công, "
       + f"nhắc nợ `past_due` và `unpaid`: `migrations/billing/004_payments.sql`, `migrations/billing_contract.py`, `migrations/apply.py`, `app/billing_payments.py`, `app/billing.py`, `app/billing_models.py`, `app/billing_invoicing.py`, `app/billing_balance.py`, `app/main.py`), {FPCOUNT} fingerprint trong tệp khóa; "
       + f"trước đó fingerprint `{FPOLDHEAD.group(1)}` ghi ở lượt {FPOLDHEAD.group(2)} ngày {FPOLDHEAD.group(3)} {FPOLDHEAD.group(4)}, {OLDFPCOUNT} fingerprint trong tệp khóa lúc đó; ")

# --- the agents of this run (their usage files appear in <W>/tmp the moment each one finishes; whichever exists is named) ----------------
FAILED, ERRKIND = {}, {}  # the agents of this run whose usage file reports another status than completed: named with status and error


def agent(name, key):
    path = W / "tmp" / name
    if not path.exists():
        return None
    meta = json.loads(path.read_text(encoding="utf-8"))
    if meta.get("status") != "completed" or meta.get("totalTokens") is None:
        assert meta.get("status") and meta.get("error"), (name, meta.get("status"))  # a failed agent is reported, never hidden
        kind = "hết hạn mức sử dụng của tài khoản mô hình" if "Usage limit reached" in meta["error"] else "lỗi khác"
        FAILED[key] = c.fact(**{key + "_status": meta["status"], key + "_error": kind})[key + "_status"]
        ERRKIND[key] = kind
        return None
    return c.fact(**{key + "_tokens": meta["totalTokens"], key + "_tools": meta["totalToolUseCount"]})


READER = agent("r122-agent-meta.json", "agent")
CODEFACTS = agent("r122-codefacts-agent-meta.json", "codefacts")
CODER = agent("r122-code-agent-meta.json", "code")
RECORDER = agent("r122-records-agent-meta.json", "records")
assert READER or CODER or RECORDER, "at least one agent usage file of this run must exist"
READ_LINES = len((W / "tmp" / "r122-ledger-w.txt").read_text(encoding="utf-8").splitlines()) if (W / "tmp" / "r122-ledger-w.txt").exists() else 0
c.fact(read_lines=READ_LINES)
AGENTS_TEXT = ""
if READER:
    WRAPPED = f"({READ_LINES} dòng bọc; " if READ_LINES else "("
    AGENTS_TEXT += f"Sổ đọc trọn bởi một tác tử chỉ đọc {WRAPPED}{READER['agent_tokens']} token và {READER['agent_tools']} lần dùng công cụ); "
else:
    AGENTS_TEXT += "Sổ đọc trọn của lượt này do một tác tử chỉ đọc làm, tệp sử dụng của nó chưa có lúc ghi sổ; "
if CODEFACTS:
    AGENTS_TEXT += f"bản đối chiếu mã của lượt do một tác tử chỉ đọc làm ({CODEFACTS['codefacts_tokens']} token và {CODEFACTS['codefacts_tools']} lần dùng công cụ); "
if CODER:
    AGENTS_TEXT += (f"mã phần ba do hai tác tử viết trên bản sao, không phải trong repo thật (một tác tử cho migration, một cho tầng Python và phép thử: {CODER['code_tokens']} token và {CODER['code_tools']} lần dùng công cụ cộng lại); "
                    "phiên chính đọc migration và mã từng dòng, sửa các lỗi ghi ở mục J của thiết kế và thêm bốn phép thử, rồi chạy phép thử trên SQLite và tập dượt nhánh lab trên bản sao trước khi lấy khóa; ")
elif "code" in FAILED:
    AGENTS_TEXT += (f"mã phần ba của lượt này do hai tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó ghi trạng thái `{FAILED['code']}` vì {ERRKIND['code']}, "
                    "không có số token vì bị dừng giữa chừng); phiên chính kiểm mã từng tệp và chạy phép thử trên SQLite và tập dượt nhánh lab trên bản sao trước khi lấy khóa; ")
else:
    AGENTS_TEXT += "mã phần ba của lượt này do hai tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó chưa có lúc ghi sổ); "
if RECORDER:
    AGENTS_TEXT += (f"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); "
                    "phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa, vá và tập dượt trên bản sao tạm với tệp hạng mục thật từ bản sao mã trước khi lấy khóa; ")
else:
    AGENTS_TEXT += ("script chốt của lượt do một tác tử viết trên bản sao (tệp sử dụng của nó chưa có lúc ghi sổ); "
                    "phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa rồi vá và tập dượt trên bản sao tạm trước khi lấy khóa; ")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Mã phần ba của AD-59 (`{CODE}`): phiếu bổ sung trường 8, trường 9, trường 11 trước mã ({SHEET_AT} ngày {SHEET_DAY}); "
    f"migration `004_payments.sql` nâng dòng thanh toán lên `[1, 2, 3, 4]` (bốn bảng `billing_payments`, `billing_refunds`, `billing_dunning_attempts`, `billing_dunning_policies` không bao giờ xóa dòng, ghi qua hàm `SECURITY DEFINER` giữ khóa tư vấn của tenant, `amc_runtime` không có quyền ghi nào); "
    f"cổng giả định `AssumedGateway` trong tiến trình trả lời tất định theo `simulated_outcome`, thanh toán ghi `pending` rồi quyết trong cùng một giao dịch với khóa yêu cầu, hóa đơn `open` thành `paid` khi đủ số và mở lại khi một lần hoàn tiền ghi làm thiếu, "
    f"nhắc nợ `past_due` rồi `unpaid` theo lịch ba lần thử của tenant; "
    f"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa) rồi lệnh migrate lab: {MIGRATED}. "
    + LOCKLESS_NOTE + RESUME_NOTE
    + READNOTE
    + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), sàn mới — tệp mới thêm {DELTA} phép thử. " if not RUNNING else
       f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
    + AGENTS_TEXT + f"ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
c.replace(HD, (
    f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS): phần một đủ (mã ở `b9b207c` từ lượt 00:30 ngày 16/12/2026, trang `#/billing` ở `802bb3b` từ lượt 01:42 ngày 16/12/2026, phép thử và đột biến ở `84c635d` từ lượt 03:13 ngày 16/12/2026), "
    f"phần hai đủ (mã ở `39e913e` từ lượt 05:05 ngày 16/12/2026, trang ở `0bef152` từ lượt 06:41 ngày 16/12/2026, phép thử và đột biến ở `9e40027` từ lượt 09:36 ngày 16/12/2026: 17 trong 17 đột biến bị bắt trên lab, 3 phép đối chứng xanh, hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B), "
    f"phần ba có mã ở `{CODE}` từ lượt {AT} ngày {WDAY} (migration `004_payments.sql` nâng dòng thanh toán lên `[1, 2, 3, 4]`, bốn bảng mới không bao giờ xóa dòng, ghi qua hàm `SECURITY DEFINER`, cổng giả định `AssumedGateway` trong tiến trình, thanh toán có khóa yêu cầu, "
    f"hoàn tiền theo số đã ghi là thành công, nhắc nợ `past_due` rồi `unpaid`; mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}`). "
    f"Phiếu bổ sung trước mã và trước trang: trường 8 ở lượt 00:13 ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`), trường 8, trường 11 ở lượt 01:30 ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`), "
    f"trường 8, trường 9, trường 11 ở lượt 04:55 ngày 16/12/2026 (phần hai; commit phiếu `4a01c99`), trường 8, trường 11 ở lượt 06:30 ngày 16/12/2026 (trang phần hai; commit phiếu `e6ab58f`) "
    f"và trường 8, trường 9, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (phần ba; commit phiếu `{SHEET}`). "
    f"Việc kế: lượt {NEXT} vẽ trang phần ba (bổ sung trường 8 cho trang trước khi vẽ trang: các mục thanh toán giả định, hoàn tiền và nhắc nợ; hành trình Chromium; rồi đột biến nhánh `except` và hành trình nghiệm thu cố định của phần ba ở một lượt sau). "
    f"`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng). "
    f"Hai việc chờ chủ dự án (bảng điều khiển `/operator/*`, nối cổng cấp việc vào đường điều phối thật); quyết định thiết kế ở lưu trữ phần B |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = ("bổ sung trang phần hai ở lượt 06:30 ngày 16/12/2026; hành trình nghiệm thu cố định của phần hai chốt ở lượt 09:36 ngày 16/12/2026), 9 quyết định ở lưu trữ phần B;")
assert vk.count(OPEN59) == 1, vk.count(OPEN59)  # counted again by command right before the swap: the amendment of the sheet and the measured count go in together
PLAN = re.search(r"Việc kế: lượt 122 lấy khóa bằng mã `AD-59` rồi mở phần ba theo phiếu \(bổ sung trường 8, trường 9, trường 11 trước mã: tên bảng, hàm, tệp phép thử; migration `004_payments\.sql` đưa dòng thanh toán lên `\[1, 2, 3, 4\]`, "
                 r"một fingerprint mới, nhánh lab, rồi trang phần ba; phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến ở `9e40027` từ lượt 09:36 ngày 16/12/2026, phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `84c635d`; "
                 r"mẫu `\$W/tmp/r119\.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới, "
                 r"`\$W/tmp/r121\.py` và `\$W/tmp/r118\.py` cho lượt phép thử và đột biến của một phần đã mở, "
                 r"`\$W/tmp/r120\.py` cho lượt vẽ trang của một phần đã mở; các mẫu khác của dòng này đứng ở danh sách mẫu chung, mỗi mẫu một câu\);", vk)
assert vk.count(OPEN59) == 1 and PLAN, (vk.count(OPEN59), bool(PLAN))
c.swap(VK, OPEN59, f"bổ sung trang phần hai ở lượt 06:30 ngày 16/12/2026, bổ sung phần ba ở lượt {SHEET_AT} ngày {SHEET_DAY}; hành trình nghiệm thu cố định của phần hai chốt ở lượt 09:36 ngày 16/12/2026), {NDEC} quyết định ở lưu trữ phần B;")
c.swap(VK, PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi vẽ trang phần ba theo phiếu (bổ sung trường 8 cho trang trước khi vẽ trang: các mục thanh toán giả định, hoàn tiền và nhắc nợ; "
                          f"phần ba có mã ở `{CODE}` từ lượt {AT} ngày {WDAY}: migration `004_payments.sql` `[1, 2, 3, 4]`, cổng giả định, thanh toán, hoàn tiền, nhắc nợ; phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến ở `9e40027`, "
                          f"phần một đủ: mã ở `b9b207c`, trang ở `802bb3b`, phép thử và đột biến ở `84c635d`; "
                          f"mẫu `$W/tmp/r120.py` cho lượt vẽ trang của một phần đã mở kèm bổ sung trường 8 cho trang trước khi vẽ trang, `$W/tmp/r119.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới, "
                          "`$W/tmp/r121.py` và `$W/tmp/r118.py` cho lượt phép thử và đột biến của một phần đã mở; "
                          "các mẫu khác của dòng này đứng ở danh sách mẫu chung, mỗi mẫu một câu);")
VKNEW = c.rows[c._line(VK)]
assert VKNEW.count("`$W/tmp/r120.py` cho lượt vẽ trang") == 1 and VKNEW.count("`$W/tmp/r119.py` cho lượt viết mã") == 1 and VKNEW.count("`$W/tmp/r121.py` và `$W/tmp/r118.py` cho lượt phép thử") == 1, "the three model sentences stand once each"
assert VKNEW.count(f"{NDEC} quyết định ở lưu trữ phần B") == 1 and VKNEW.count("9 quyết định ở lưu trữ phần B") == 0, "the measured count of the decisions of AD-59 replaced the typed one"
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): mã phần ba của AD-59 (`{CODE}`): migration `004_payments.sql` `[1, 2, 3, 4]`, cổng giả định trong tiến trình, thanh toán có khóa yêu cầu, hoàn tiền không vượt số đã ghi là thành công, nhắc nợ `past_due` rồi `unpaid` "
       f"(cả nhóm tệp phép thử: SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt), ruff đạt, fingerprint `{FP}`"
       + (f", bộ mặc định sàn mới {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua)" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 122 lấy khóa bằng mã `AD-59` \(đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến ở `9e40027` từ lượt 09:36 ngày 16/12/2026: "
                 r"17 trên 17 đột biến bị bắt trên lab, 3 đối chứng xanh, hành trình nghiệm thu của phần hai chốt ở lưu trữ phần B\) "
                 r"và mở phần ba theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã \(tên bảng, hàm, tệp phép thử\), migration `004_payments\.sql` đưa dòng thanh toán lên `\[1, 2, 3, 4\]`, một fingerprint mới, nhánh lab, rồi trang phần ba", cp)
RUN121ROW = ("Lượt 121 đo đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai ở `9e40027` (17 trên 17 bị bắt trên lab, 3 đối chứng xanh), chốt hành trình nghiệm thu cố định của phần hai ở lưu trữ phần B. ")
CP_B = re.search(r"Lịch: ứng dụng báo `enabled` (\d+), `(\w+)` ở đầu lượt (\d+), trước đó `(\w+)` (ở đầu lượt \d+(?: và lượt \d+)?) \(sau chuỗi", cp)
CP_A = None if CP_B else re.search(r"`(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi", cp)
if CP_B:
    assert (CP_B.group(2), CP_B.group(3)) == (PREV_STATUS, str(values[0])), CP_B.groups()
    LICHCP = CP_B.group(0)
else:
    assert CP_A and (CP_A.group(1), CP_A.group(2), CP_A.group(3)) == (PREV_STATUS, str(values[0] - 1), str(values[0])), CP_A.groups() if CP_A else None
    LICHCP = CP_A.group(0)
# patch 6: the parenthetical of the old sentence describes the OLDER state (`active` again after the series), so when the
# application's state changes twice in a row the new sentence keeps that clause inside the parenthetical.
LICHCP_TAIL = re.match(r" (\d+ lượt \d+\.\.\d+ báo tạm dừng\))", cp[CP_B.end():]) if CP_B else None
assert LICHCP_TAIL, cp[CP_B.end():CP_B.end() + 80]
LICHCP_NEW = (f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi" if SAME else
              (f"Lịch: ứng dụng báo `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN}, trước đó `{PREV_STATUS}` {PAIR_BEFORE} (sau chuỗi "
               f"{LICHCP_TAIL.group(1)[:-1]}, rồi `{CP_B.group(4)}` {CP_B.group(5)})" if CP_B else
               f"Lịch: ứng dụng báo `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN}, trước đó `{PREV_STATUS}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi"))
LICHCP_OLD = LICHCP + (LICHCP_TAIL.group(0) if (CP_B and not SAME) else "")  # patch 6: the replaced span ends with the parenthetical
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEGIN = re.search(r"Bắt đầu bằng: phiếu `AD-59` ở mục 8 \(bổ sung trường 8, trường 9, trường 11 cho phần ba trước mã: tên bảng, hàm và tệp phép thử\), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` \(mã\), `802bb3b` \(trang\), `84c635d` \(phép thử và đột biến\), phần hai đủ ở `39e913e` \(mã\), `0bef152` \(trang\), phép thử và đột biến của phần hai ở `9e40027`; phần ba chưa viết mã, khi viết sẽ thêm "
                  r"`migrations/billing/004_payments\.sql`, `tests/test_billing_payments\.py`, với các mẫu "
                  r"`\$W/tmp/r119\.py` \(lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới\), "
                  r"`\$W/tmp/r120\.py` \(lượt vẽ trang của một phần đã mở\), "
                  r"`\$W/tmp/r121\.py` và `\$W/tmp/r118\.py` \(lượt phép thử và đột biến của một phần đã mở\), "
                  r"`\$W/tmp/r116\.py` \(lượt viết mã của một phần đã mở kèm migration và phiên bản mới\)\.", cp)
assert PRIO and BEGIN and cp.count(RUN121ROW) == 1 and cp.count(LICHCP) == 1 and cp.count(AUTOCHECK) == 1, (bool(PRIO), bool(BEGIN), cp.count(RUN121ROW), cp.count(LICHCP), cp.count(AUTOCHECK))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
CP_LAB_RULE = (f"nếu máy khởi động lại nữa, hoặc Docker Desktop bị reset, cài lại hay mất lab (như ngày {STOP_DAY}), thì đầu lượt phải `up`, kiểm fingerprint APPROVED, rồi `migrate`, "
              f"và đọc phiên bản các dòng bằng lệnh trước khi dùng lab (lần này lab dựng lại từ rỗng lúc {REBUILD_AT} ngày {REBUILD_DAY}); bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại, "
              "chia một lượt đo sau khi phần ba xong.")
RUNNEW = (f"Lượt {RUN} bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã, và viết mã phần ba ở `{CODE}` (cổng giả định `AssumedGateway` trong tiến trình, thanh toán có khóa yêu cầu, hoàn tiền theo số đã ghi là thành công, nhắc nợ `past_due` rồi `unpaid`; "
          f"migration `004_payments.sql` `[1, 2, 3, 4]`; lab dựng lại từ rỗng lúc {REBUILD_AT} ngày {REBUILD_DAY} sau lần reset Docker Desktop ngày {STOP_DAY}, các dòng ở đúng phiên bản cuối, đọc bằng lệnh trước khi dùng). ")
PRIO_NEW = (f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến ở `9e40027`; "
            f"phần ba có mã ở `{CODE}` từ lượt {AT} ngày {WDAY}: migration `004_payments.sql` `[1, 2, 3, 4]`, cổng giả định, thanh toán, hoàn tiền, nhắc nợ) "
            f"và vẽ trang phần ba theo phiếu: bổ sung trường 8 cho trang trước khi vẽ trang (các mục thanh toán giả định, hoàn tiền và nhắc nợ; các tệp dưới `app/static` và phép thử nằm ngoài fingerprint), hành trình Chromium, "
            f"rồi đột biến nhánh `except` của các đường mới và hành trình nghiệm thu cố định của phần ba ở một lượt sau" + (RUNNING_NOTE if RUNNING else ""))
BEGIN_NEW = ("Bắt đầu bằng: phiếu `AD-59` ở mục 8 (bổ sung trường 8 cho trang phần ba trước khi vẽ trang: các mục thanh toán giả định, hoàn tiền và nhắc nợ), quyết định thiết kế ở lưu trữ phần B, phần một đủ ở `b9b207c` (mã), `802bb3b` (trang), `84c635d` (phép thử và đột biến), "
             f"phần hai đủ ở `39e913e` (mã), `0bef152` (trang), `9e40027` (phép thử và đột biến), phần ba có mã ở `{CODE}`: "
             "`app/static/` (trang phần ba), `tests/browser_billing.py`, `tests/test_billing_payments.py`, với các mẫu "
             "`$W/tmp/r120.py` (lượt vẽ trang của một phần đã mở), "
             "`$W/tmp/r119.py` (lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới), "
             "`$W/tmp/r121.py` và `$W/tmp/r118.py` (lượt phép thử và đột biến của một phần đã mở), "
             "`$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), PRIO_NEW),
        (RUN121ROW, RUNNEW + RUN121ROW),
        (LICHCP_OLD, LICHCP_NEW),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        ("của thanh toán ở mức 3", "của thanh toán ở mức 4"),  # the migrate of this run brings the billing line of the lab to version 4
        ("nếu máy khởi động lại nữa thì đầu lượt phải `up` rồi `migrate`.", CP_LAB_RULE),  # patch 5: the lab was rebuilt from empty in this run
        (BEGIN.group(0), BEGIN_NEW)):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the checkpoint"
assert CPNEW.count("`$W/tmp/r120.py`") == 1 and CPNEW.count("`$W/tmp/r117.py`") == 0, "the page-run model of the checkpoint is r120.py once and r117 stands nowhere"
assert RUNNEW in CPNEW and CPNEW.index(RUNNEW) < CPNEW.index(RUN121ROW), "the run-122 sentence stands before the run-121 sentence"
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt {NEXT_REVIEW_RUN}" in CPNEW and f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW
assert f"lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}" in CPNEW
c.lesson(f"Một luật chốt ở mức cơ sở dữ liệu phải đọc được từ hai trường của cùng một phiếu: trường 6 của phiếu AD-59 ghi «hết lịch thì thuê bao `past_due` rồi `unpaid`» trong khi trường 10 ghi một lần thất bại làm `past_due` ngay, và thiết kế của phần ba theo trường 10; "
         f"khoảng chênh này được nêu thẳng ở cột rủi ro của dòng quyết định và ở danh sách giới hạn của thiết kế, để đổi cách đọc phải chốt lại bằng một dòng quyết định mới chứ không phải sửa mã lặng lẽ; đọc đối chiếu hai trường của phiếu bằng lệnh trước khi viết hàm trạng thái. Bài học thứ hai của lượt, trả giá bằng hai lần đỏ của nhánh lab trên bản sao nháp: một phép thử chỉ chạy trên PostgreSQL, lần đầu chạy, có thể sai thứ tự ở chính phép thử — phép thử tạo một lần thanh toán thất bại làm thuê bao `past_due`, rồi ghi thẳng `active` sang `unpaid` để chứng minh sự từ chối, trong khi `past_due` sang `unpaid` là một bước hợp lệ — nên trước khi khẳng định một sự từ chối, đọc trạng thái thật bằng lệnh và đặt phép đối chứng dương cạnh nó; và một số ghim về chính sách dòng phải ghim kèm danh sách chính sách, vì migration thêm chính sách của chủ bảng là đúng thiết kế nhưng làm số đếm lệch. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": "code of part three (the assumed gateway in process, payments with a request key, refunds, dunning with past_due and unpaid; migration 004_payments.sql to versions [1, 2, 3, 4]; one fingerprint record before the migrate; the sheet amended before the code)",
         "mode": MODE, "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(FILES), "files_count": len(FILES),
         "sheet": {"at": SHEET_AT, "day": SHEET_DAY, "amend11": AMEND11, "note_budget": NOTE_BUDGET, "amend8": BEFORE_LEN["8"] - RUN_BEFORE["8"], "amend9": BEFORE_LEN["9"] - RUN_BEFORE["9"]},
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "app_before": {"enabled": EN_PREV, "enabled_older": EN_BEFORE, "status": PREV_STATUS, "status_older": (ST_BEFORE if LICH_B else None), "state_same": int(SAME), "state_first": STATE_FIRST},
         "counters_before": values, "counters_after": NEW_COUNTERS, "items": {"total": len(items), "done": DONE, "tally": tb},
         "code": {"versions": [1, 2, 3, 4], "tables_004": TABLES, "rls_004": RLS, "routes_payments": ROUTES_PAY, "classes": CLASSES, "funcs_payments": FUNCS_PAY},
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"]},
         "fingerprint": {"fp": FP, "full": FPFULL, "count": FPCOUNT, "old_count": OLDFPCOUNT, "python": PYVER, "appended": APPEND, "append_day": APPEND_DAY, "draft": False},
         "next_run": NEXT, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32, "tally_delta": TALLY_DELTA, "tally_lines": NEW_TALLY, "lockless_note": LOCKLESS_NOTE,
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10),
         "agents": {"reader": READER, "codefacts": CODEFACTS, "code": CODER, "records": RECORDER, "wrapped_lines": READ_LINES, "failed": {k: {"status": FAILED[k], "error": ERRKIND[k]} for k in FAILED}},
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"],
                      "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR, "old_head": OLDHEAD7,
                      "delta_collected": DELTA, "delta_passed": G0, "delta_skipped": G1} if not RUNNING else
                     {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 123 records the result before any other code"}),
         "fixes": FIXES,
         "fixes_numbers": {"ndec_before": NDEC_OLD, "ndec_after": NDEC, "hold_109": HOLD109, "hold_113": HOLD113, "n_77": N_77, "n_fix78": N_FIX78,
                           "p116": P116, "k116": K116, "p117": P117, "k117": K117, "funcs_116": F116, "funcs_117": F117,
                           "n_closes": [N_A07, N_A08, N_A09, N_A57, N_A58, N_A60, N_S1, N_S2, N_TPL, N_PG, N_MT, N_F6, N_BLOCK, N_COLS]},
         "lab": {"rehearsal_migrate_at": (REHDT.strftime("%H:%M") if REHDT else None), "rehearsal_migrate_day": (REHDT.strftime("%d/%m/%Y") if REHDT else None),
                 "version_after_migrate": LABVER, "rebuild_day": REBUILD_DAY, "rebuild_at": REBUILD_AT, "rebuild_port": RBPORT, "rebuild_tables": RBTABLES,
                 "rebuild_rows": int(RBCORE.group(2)), "rebuild_lines": RBLINES, "rebuild_read_at": RBREAD.group(1), "rebuild_fingerprint": RBFULL[:12],
                 "scratch_day": SCRATCH["scratch_day"], "scratch_at": SCRATCH["scratch_at"], "scratch_tables": SC_TABLES, "scratch_funcs": SCRATCH["scratch_funcs"], "scratch_arms": ARMS},
         "stop": {"at": STOP_AT, "day": STOP_DAY, "resume_at": RESUME_AT, "resume_day": RESUME_DAY, "reset_at": RESET_AT, "down_at": DOWN_AT, "runs": RUN_COUNT,
                  "old_runs": OLD_RUN_COUNT, "old_last_run_at": OLD_LAST_RUN, "docker": DOCKER_VERSION, "containers_before": N_CONTAINERS,
                  "error_arrivals": N_ERR, "stop_arrivals": N_STOP, "first_stop_at": FIRST_STOP, "last_stop_at": LAST_STOP, "cronlist": RESUMEF,
                  "assumption": "the schedule enabled again and Docker repaired are read as the owner's «continue»; no message said «tiếp tục»"},
         "risk_rows_added": 2}
print("FIXES:", *FIXES, sep="\n  ")
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
if not DRY and TALLY_DELTA:  # the tally lines counted above are folded: the next closing starts after them (ledger, the line under the counters)
    (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
    print("tally folded:", len(tally_lines))
