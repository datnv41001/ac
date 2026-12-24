"""Run 125 (AD-59k, item AD-59): the closing script of a TESTS-AND-MUTATIONS RUN WITH A SHEET COMMIT — the refusals and
`except` branches of PART THREE of AD-59 are measured (the six writing routes add_payment, add_refund, decide_refund,
record_refund, run_schedule, set_policy; the shared helper conflict_of; the SQLite arm write_payment, write_refund,
write_decision, write_record, the policy arm and the guard of write_run), and the FIXED ACCEPTANCE JOURNEY of part three
is chốt (one decision row in archive part B + one sentence in field 10), as run 121 did for part two. BEFORE the
measurement the run removes the TWO COPIES of the guard block `if attempt.state != "scheduled": ... continue` that stood
THREE times in a row in write_run since c054c7b (behaviour unchanged; a mutation of that guard is masked by its copies:
on a clone of the unfixed tree the driver run `--masked` reported SURVIVED on both arms and the plain spec 36 was BROKEN,
«occurs 3 times» — REHEARSAL facts on a clone, read from the main session's prep logs): a decision row of archive part B
records the de-duplication. `app/` is inside the fingerprint scope, so the run records a NEW fingerprint (record no. 223)
with NO migrate — nothing of the database changes and the lab keeps the billing line [1, 2, 3, 4, 5]; the floor MOVES
(new floor 1319/798/521/43 expected, head = the item commit). AD-59 stays IN_PROGRESS (run 125 closes no item).
Conventions of run 124: «Lượt trước» CARRIES the open «Chỉ báo, chưa sửa» list with every count re-read by command, as ONE
text block a patch can replace; no English status phrase; numbers of a clone run never read as measured under the lock;
agents are reported by their real metadata (a dead agent with totalTokens null, never «completed»). COUNTED REPAIRS of
this run's full ledger read (each an asserted swap/replace with the old text read from the real row): the death time of
run 124's two failed agents is 19:11 in the ledger but 11:11 UTC = 18:11 local in the application record (an erratum row
of archive part A; the new «Lượt trước» row carries 18:11); the checkpoint says the run-113 journal row stands in archive
part F — it stands in part A; the demoted floor head of «Sàn test» names seven files but the commit changed eight (the
runtime lock record); the «Chưa làm» lists of runs 123 and 124 named the fixed acceptance journey of part two as not done
— it was fixed in run 121 (old sheet rows stay as they are). Every number is read by command from Git, the files or the
logs of the run (prefix `AD-59k`).
Usage: r125.py <repo> <W> [--dry] [--suite-running]"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
RUNNING = "--suite-running" in sys.argv[3:] or os.environ.get("MODE") == "running"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM = "AD-59k", "3ac49c4", "AD-59"
RELEASE = "AD-59j-release.log"  # the release log of run 124, the run before this one (the gap is measured from its release)
ITEMFILES = [line.strip() for line in (W / "tmp" / "r125-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(ITEMFILES) == 2, ITEMFILES  # the two paths of the item (app/billing_payments.py, tests/test_billing_payments.py)
LOCKREC = "migrations/registry-runtime.lock.json"  # produced by the append itself, never copied
FILES = sorted(ITEMFILES + [LOCKREC])
UNCOMMITTED = len(FILES)  # the tree part FP tested on: the 2 item files plus the lock record the append wrote
c = Closing(repo, W, DRY, "r125")
AT = c.clock()["at"]
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]  # the write may fall on the day after the lock
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
PREP = W / "tmp" / "r125-w0" / "logs"  # the preparation logs of the main session (REHEARSAL facts, never lock-phase numbers)
TEXTS = json.loads((W / "tmp" / "r125-page" / "texts.json").read_text(encoding="utf-8"))
GUARDTEXT = 'if attempt.state != "scheduled":'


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


def prep(name):
    return (PREP / name).read_text(encoding="utf-8", errors="replace")


# --- the preparation facts (REHEARSAL facts only: the main session's clone rehearsals before the lock) ------------------
SQLR = re.search(r"^(\d+) passed, (\d+) skipped in ([\d.]+)s", prep("AD-59k-sqlite-rehearsal-1.log"), re.M)
assert SQLR and (SQLR.group(1), SQLR.group(2)) == ("42", "48"), SQLR and SQLR.groups()  # was 39 / 45 at run 124
LABR = re.search(r"^(\d+) passed in ([\d.]+)s", prep("AD-59k-lab-rehearsal-1.log"), re.M)
assert LABR and LABR.group(1) == "90", LABR and LABR.groups()  # was 84 at run 124; 90 = 42 + 48
U36 = prep("AD-59k-mut-unfixed-36.log")
assert "BROKEN spec 36" in U36 and "occurs 3 times in app.billing_payments.write_run" in U36, U36[-200:]
MASKTXT = prep("AD-59k-mut-unfixed-masked.log")
assert "RESULT (masked demonstration on the tree before run 125)" in MASKTXT and "SURVIVED" in MASKTXT, MASKTXT[-200:]
CHKF = prep("AD-59k-mut-check-fixed.log")
assert CHKF.strip() and "app.billing_payments" in CHKF, "the --check log of the fixed clone moved"
REH1 = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", prep("AD-59k-mut-reh1.log"))
assert REH1 and REH1.group(1) == "35" and REH1.group(2) == "36", REH1 and REH1.groups()  # mutation 25 survived the first rehearsal
REH25 = prep("AD-59k-mut-reh25.log")
assert "mutation 25 (write_refund" in REH25 and "): KILLED |" in REH25 and "RESULT: 1 of 1 mutations killed" in REH25, REH25[-200:]
REH2T = prep("AD-59k-mut-reh2.log")
REH2 = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", REH2T)
assert REH2 and (REH2.group(1), REH2.group(2), REH2.group(3), REH2.group(4)) == ("36", "36", "3", "3"), REH2 and REH2.groups()
OPT = {}
SQLR2 = LABR2 = None
for name, key in (("AD-59k-reh-default-1.log", "reh_default"), ("AD-59k-sqlite-rehearsal-2.log", "sqlite_reh2"), ("AD-59k-lab-rehearsal-2.log", "lab_reh2")):
    if (PREP / name).exists():
        OPT[key] = prep(name).rstrip().split("\n")[-1]
if (PREP / "AD-59k-sqlite-rehearsal-2.log").exists():
    SQLR2 = re.search(r"^(\d+) passed, (\d+) skipped in ([\d.]+)s", prep("AD-59k-sqlite-rehearsal-2.log"), re.M)
    assert SQLR2 and (SQLR2.group(1), SQLR2.group(2)) == ("42", "48"), SQLR2 and SQLR2.groups()  # the arms after the word repair
if (PREP / "AD-59k-lab-rehearsal-2.log").exists():
    LABR2 = re.search(r"^(\d+) passed in ([\d.]+)s", prep("AD-59k-lab-rehearsal-2.log"), re.M)
    assert LABR2 and LABR2.group(1) == "90", LABR2 and LABR2.groups()
if SQLR2:
    c.fact(sql_reh2=[int(SQLR2.group(1)), int(SQLR2.group(2))], sql_reh2_seconds=SQLR2.group(3).replace(".", ","))
if LABR2:
    c.fact(lab_reh2=[int(LABR2.group(1))], lab_reh2_seconds=LABR2.group(2).replace(".", ","))
c.fact(sql_reh=[int(SQLR.group(1)), int(SQLR.group(2))], sql_reh_seconds=SQLR.group(3).replace(".", ","),
       lab_reh=[int(LABR.group(1))], lab_reh_seconds=LABR.group(2).replace(".", ","),
       reh1=[int(REH1.group(n)) for n in range(1, 5)], reh2=[int(REH2.group(n)) for n in range(1, 5)],
       unfixed36="BROKEN spec 36, the guard occurs 3 times in app.billing_payments.write_run",
       masked="the masked demonstration on the unfixed clone: the first copy removed only, SURVIVED on both arms",
       check_fixed="the `old` of each of the 36 specs occurs exactly once on the fixed clone (log of the main session)",
       mut25="mutation 25 (write_refund): KILLED after the word repair («thành công» -> «chỉ hoàn tiền cho»)",
       opt_tails=OPT)
# --- the full ledger read of this run: done by a reader agent before the lock; its coverage and usage are read from its report ---
READTXT = (W / "tmp" / "agent-125-read.txt").read_text(encoding="utf-8")
READL, READC = re.search(r"Read completely: all (\d+) lines", READTXT), re.search(r"Total content characters read: ([\d,]+)", READTXT)
assert READL and READC and "None found: no «YÊU CẦU DỪNG» state stands" in READTXT, "the reader's report does not state its coverage or the stop-request state"
PREV_LED_NL = len(git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").rstrip("\n").split("\n"))
READ = c.fact(read_lines=int(READL.group(1)), read_chars=int(READC.group(1).replace(",", "")))
assert READ["read_lines"] == PREV_LED_NL, (READ["read_lines"], PREV_LED_NL)  # the reader read the ledger of PREV, every line
READ_META = json.loads((W / "tmp" / "r125-reader1-agent-meta.json").read_text(encoding="utf-8"))
READUSE = c.fact(reader_tokens=READ_META["totalTokens"], reader_tools=READ_META["totalToolUseCount"], reader_seconds=(READ_META["totalDurationMs"] or 0) // 1000)
READ_CH = f"{READ['read_chars']:,}".replace(",", " ")
READ_TEXT = f"đọc đủ {READ['read_lines']} dòng của sổ ở `{PREV}`, {READ_CH} ký tự; {READUSE['reader_tokens']} token, {READUSE['reader_tools']} lần dùng công cụ"
# --- the corrected death time of run 124's two failed agents: read from the application record, converted to local by code ---
META124 = json.loads((W / "evidence" / "AD-59" / "agent-124-metadata.json").read_text(encoding="utf-8"))
DEAD_RAW = sorted(datetime.strptime(META124[k]["completedAt"], "%Y-%m-%dT%H:%M:%S.%fZ") for k in ("reader-first", "code-first"))
DEAD_AT = [d.replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=7))) for d in DEAD_RAW]
assert all(META124[k]["status"] == "failed" and META124[k]["totalTokens"] is None for k in ("reader-first", "code-first"))
DEAD_HHMM = c.fact(dead_correct=DEAD_AT[0].strftime("%H:%M"))["dead_correct"]  # the converted local hour (+07:00)
assert DEAD_HHMM == DEAD_AT[1].strftime("%H:%M"), (DEAD_HHMM, DEAD_AT[1].strftime("%H:%M"))
DEAD_UTC = c.fact(dead_utc=f"{DEAD_RAW[0]:%H:%M:%S} và {DEAD_RAW[1]:%H:%M:%S} UTC")["dead_utc"]  # the RAW completedAt clock times

# --- facts: Git (the item commit on top of the sheet commit on top of the records of run 124) -----------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 125 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part three except tests:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> 3ac49c4"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})  # run_close keys the commits by their short hash
c.fact(prev=PREV, prev_full=git(repo, "rev-parse", PREV).strip(), files_count=len(FILES), files=FILES,
       billing_versions=[1, 2, 3, 4, 5], no_migrate="không migrate trong lượt này — không gì của cơ sở dữ liệu đổi; lab giữ dòng thanh toán `[1, 2, 3, 4, 5]`",
       order_change="hai bản sao của lớp bảo vệ của `write_run` bỏ TRƯỚC khi đo đột biến (một quyết định kỹ thuật đảo ngược được)")
NUMSTAT = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1]))
           for line in git(repo, "diff", "--numstat", f"{PREV}..{CODEFULL}").strip().split("\n")}
assert NUMSTAT["app/billing_payments.py"] == (0, 6) and NUMSTAT["tests/test_billing_payments.py"] == (171, 1), NUMSTAT
c.fact(app_removed=NUMSTAT["app/billing_payments.py"][1], tests_added=NUMSTAT["tests/test_billing_payments.py"][0], tests_removed=NUMSTAT["tests/test_billing_payments.py"][1])
OLDHEADFULL = git(repo, "rev-parse", f"{PREV}^").strip()  # the item commit of run 124: the head «Sàn test» demotes
OLDHEAD7 = OLDHEADFULL[:7]
OLDHEADFILES = len(git(repo, "show", "--name-only", "--format=", OLDHEADFULL).split())
assert OLDHEADFILES == 8, OLDHEADFILES  # the demoted floor entry must say eight files (the runtime lock record included)
c.fact(old_head=OLDHEAD7, old_head_files=OLDHEADFILES)
SHEET_STAMP = git(repo, "show", "-s", "--format=%ci", SHEET_COMMIT).strip()
SHEET_AT = c.fact(sheet_at=SHEET_STAMP[11:16])["sheet_at"]
SHEET_DAY = datetime.strptime(SHEET_STAMP[8:10] + "/" + SHEET_STAMP[5:7] + "/" + SHEET_STAMP[0:4], "%d/%m/%Y").strftime("%d/%m/%Y")
assert git(repo, "show", "-s", "--format=%ct", SHEET_COMMIT) < git(repo, "show", "-s", "--format=%ct", CODEFULL), "the sheet commit must be older than the item commit"

# --- the lock, the release of run 124, the gap, the model, the automation ----------------------------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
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

# --- the fingerprint: check APPROVED at the head, check APPROVABLE on the item files, ONE append, APPROVED again, APPROVED committed ----
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
assert "RESULT: APPROVED" in HEADCHK and "REFUSED" not in HEADCHK and "APPROVABLE" not in HEADCHK, HEADCHK[-200:]
CHECKLOG = c.log(f"{PREFIX}-fp-check.out")
assert "RESULT: APPROVABLE" in CHECKLOG and "RESULT: APPROVED" not in CHECKLOG and "REFUSED" not in CHECKLOG, CHECKLOG[-200:]
APPENDLOG, CHECK2 = c.log(f"{PREFIX}-fp-append.out"), c.log(f"{PREFIX}-fp-check-2.out")
COMMITTED = c.log(f"{PREFIX}-fp-check-committed.out")
assert "RESULT: APPROVED" in CHECK2 and "RESULT: APPROVED" in COMMITTED, (CHECK2[-200:], COMMITTED[-200:])
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", APPENDLOG).group(1)
assert FPFULL in CHECKLOG and FPFULL in COMMITTED, "the check and the append name the same fingerprint"
CLONEFP = list(json.loads((W / "tmp" / "r125-clone" / LOCKREC).read_text(encoding="utf-8"))["fingerprints"])[-1]
assert CLONEFP == FPFULL, "the real fingerprint must equal the one the main session's code clone recorded for the same item files"
assert re.search(r"^recorded [0-9a-f]{64} for", APPENDLOG, re.M), "the append recorded the fingerprint"
assert "REFUSED" not in APPENDLOG, APPENDLOG[-200:]
PYVER = c.fact(python=re.search(r"python                     : (\S+)", CHECKLOG).group(1))["python"]
FP = FPFULL[:12]
APPDT = datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime)
APPEND = c.fact(appended=APPDT.strftime("%H:%M"))["appended"]
APPEND_DAY = c.fact(append_day=APPDT.strftime("%d/%m/%Y"))["append_day"]
assert not (W / "logs" / f"{PREFIX}-fp-append-1.out").exists(), "this run records the fingerprint exactly once (no draft)"
assert not (W / "logs" / f"{PREFIX}-lab-migrate.log").exists(), "this run must NOT migrate (nothing of the database changes)"
assert (W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime < (W / "logs" / f"{PREFIX}-sqlite-1.log").stat().st_mtime, "the fingerprint is recorded before the targeted tests"
LOCKDOC = json.loads((repo / LOCKREC).read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64, "the appended fingerprint is the newest key of the lock file"
fp_row = c.rows[c._line("| Fingerprint runtime |")]
OLDFPCOUNT = int(re.search(r"(\d+) fingerprint trong tệp khóa", fp_row).group(1))
assert FPCOUNT == OLDFPCOUNT + 1 == 223, (FPCOUNT, OLDFPCOUNT)
c.trusted.update(m.group(0) for m in re.finditer(r"\d+", FPFULL))
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, old_fpcount=OLDFPCOUNT)
FPOLDHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) (sau khi .*?), (\d+) fingerprint trong tệp khóa; ", fp_row)
assert FPOLDHEAD and FPOLDHEAD.group(1) != FP and FPOLDHEAD.group(1) == "2d202fae656d" and FPOLDHEAD.group(5) == str(OLDFPCOUNT), FPOLDHEAD and FPOLDHEAD.groups()

# --- the code of part three: the de-duplicated guard, the new tests (read from Git, never typed) ---------------------------------------
PAY = (repo / "app/billing_payments.py").read_text(encoding="utf-8")
GUARDS = len(re.findall(re.escape(GUARDTEXT), PAY))
assert GUARDS == 1, GUARDS  # after the fix exactly one guard block stands in write_run (three before, six lines removed)
TESTF = (repo / "tests/test_billing_payments.py").read_text(encoding="utf-8")
FUNCS_PAY = len(re.findall(r"^def (test_\w+)", TESTF, re.M))
NEWIDS = ["test_a_payment_above_what_the_invoice_still_owes_is_refused_and_writes_nothing[sqlite]",
          "test_a_payment_above_what_the_invoice_still_owes_is_refused_and_writes_nothing[postgres]",
          "test_a_draft_invoice_is_not_paid_until_it_is_issued[sqlite]",
          "test_a_draft_invoice_is_not_paid_until_it_is_issued[postgres]",
          "test_two_arrivals_with_one_request_key_collide_in_the_write_of_a_payment_and_of_a_refund"]
for nid in NEWIDS:
    assert f"def {nid.split('[')[0]}" in TESTF, nid
assert "def test_a_database_failure_of_another_kind_is_not_a_refusal_on_the_other_writes" in TESTF, "the lab-only test"
assert "«chỉ hoàn tiền cho»" in TESTF or "chỉ hoàn tiền cho" in TESTF, "the repaired refusal word stands in the test file"
c.fact(guards_left=GUARDS, funcs_payments=FUNCS_PAY, new_test_ids=[f"tests/test_billing_payments.py::{x}" for x in NEWIDS],
       lab_only_test="test_a_database_failure_of_another_kind_is_not_a_refusal_on_the_other_writes (lab only)")

# --- the targeted suites on both branches (the item commit is not made yet when they run: tree SHEET+code, uncommitted=3) ------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
assert FIRST_SQL.startswith(f"tree {SHEET}+code uncommitted={UNCOMMITTED} | AD-59 part three except tests, targeted tests on SQLite, AMC_TEST_PG unset, started "), FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
assert (SV["passed"], SV["skipped"]) == (42, 48), (SV["passed"], SV["skipped"])  # was 39 / 45 at run 124
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith(f"tree {SHEET}+code uncommitted={UNCOMMITTED} | AD-59 part three except tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log")["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert (LV["passed"], int(LV["passed"]))[0] == 90 and int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (LV, SV)  # 42 + 48; was 84 at run 124
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))

# --- the mutations of part three, measured on the lab by the in-memory driver of the tests agent ----------------------------------------
MUTLOGS = sorted((W / "logs").glob(f"{PREFIX}-mut-lab-*.log"), key=lambda p: p.stat().st_mtime)
assert MUTLOGS, "the lab mutation log of this run is missing"
MUTLOG = MUTLOGS[-1].name
MUTTXT = c.log(MUTLOG)
c.fact(mut_log=MUTLOG, mut_log_path=f"$W/logs/{MUTLOG}")
assert MUTTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | mutations of part three on the lab (probe_mutate.py, in memory), started "), MUTTXT.split("\n")[0]
MUTS = re.findall(r"^mutation (\d+) \((\w+), (.*?)\): (KILLED|SURVIVED|BROKEN|SKIPPED) \| (.*)$", MUTTXT, re.M)
CTLS = re.findall(r"^control (\S+) \((.+)\): (SURVIVED|KILLED|BROKEN|SKIPPED) \| (.*)$", MUTTXT, re.M)
MUTSUM = c.fact(mutations=MUTS, controls=CTLS)["mutations"]
assert len(MUTS) == 36 and len(CTLS) == 3, (len(MUTS), len(CTLS))
assert all(v == "KILLED" for _n, _f, _m, v, _t in MUTS) and all(v == "SURVIVED" for _t, _s, v, _e in CTLS), (MUTS, CTLS)
FUNCS_OF = c.fact(mut_funcs=sorted({f for _n, f, _m, _v, _t in MUTS}))["mut_funcs"]
assert FUNCS_OF and all(re.search(rf"^def {f}\(", PAY, re.M) for f in FUNCS_OF), (FUNCS_OF, "the mutated functions are functions of part three (app/billing_payments.py)")
MUT_RESULT = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", MUTTXT)
assert MUT_RESULT, MUTTXT[-300:]
KILLED, TOTALM, GREEN, TOTALC = (int(MUT_RESULT.group(n)) for n in range(1, 5))
assert (KILLED, TOTALM, GREEN, TOTALC) == (36, 36, 3, 3), MUT_RESULT.groups()
c.fact(killed=KILLED, total_mut=TOTALM, controls_green=GREEN, controls_total=TOTALC, mut_ids=[n for n, *_ in MUTS], driver="$W/tmp/q125_mutate.py")
MUTTREE = re.search(r"tree before the mutations: \[(.*)\] \| after: \[(.*)\]", MUTTXT)
assert MUTTREE and MUTTREE.group(1).strip() == MUTTREE.group(2).strip() == "", (MUTTREE and MUTTREE.groups(), "the mutations are applied in memory: the tree stays clean")
assert re.search(r"^exit=0$", MUTTXT, re.M), MUTTXT[-100:]

# --- the default suite: the floor MOVES (the new tests of part three) ---------------------------------------------------------------------
DEFLOG = f"{PREFIX}-default-1.log"
if not RUNNING:
    DEFTXT = c.log(DEFLOG)
    assert DEFTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), DEFTXT.split("\n")[0]
    A = c.pytest_log(DEFLOG, tree=CODE)["pytest"]
    assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"], A
    FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
    assert FLOOR[0] == FLOOR[1] + FLOOR[2], (FLOOR, A["line"])
    DEFSTAT = (W / "logs" / DEFLOG).stat()
    SUITE_AT = c.fact(suite_at=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%H:%M"))["suite_at"]
    SUITE_DAY = c.fact(suite_day=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%d/%m/%Y"))["suite_day"]
    LOCKDT = stamp_of(LOCKDAY, LOCKFULL.group(3))
    assert DEFSTAT.st_mtime >= LOCKDT.timestamp(), "the default suite ended after the lock was taken"
    c.fact(default_seconds=A["seconds"].replace(".", ","))
    k = c._line("| Sàn test |")
    HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
    assert HEADM and HEADM.group(3) == OLDHEAD7 and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
    OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
    assert OLDFLOOR == [1313, 795, 518, 43], OLDFLOOR
    assert FLOOR[3] == OLDFLOOR[3], (FLOOR, OLDFLOOR)  # subtests stay
    G0, G1 = FLOOR[1] - OLDFLOOR[1], FLOOR[2] - OLDFLOOR[2]
    DELTA = c.fact(delta_collected=FLOOR[0] - OLDFLOOR[0], delta_passed=G0, delta_skipped=G1)["delta_collected"]
    assert DELTA == G0 + G1 == 6 and G0 == 3 and G1 == 3, (DELTA, G0, G1)  # six new collected ids: three pass on SQLite, three skip there (two postgres arms + the lab-only test)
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
assert values == [124, 122, 2, 45, 1, 25], values
RUN = values[0] + 1
assert RUN == 125, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 126, NEXT
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [125, 123, 2, 45 + TALLY_DELTA, 2, 26], NEW_COUNTERS
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026", review_note
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("15", "16", "131"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131", ra32 and ra32.groups()
NEXT_R32 = c.fact(next_r32=int(ra32.group(4)))["next_r32"]
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại; trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups() if ACTIVE else None
ORD_BEFORE = words_to_number(ACTIVE.group(7))
assert ORD_BEFORE == 3, ORD_BEFORE  # the row of run 124 says «lượt thứ ba liên tiếp» for the heads 123 and 124
ORD_AFTER = c.fact(ordinal_after=ORD_BEFORE + 1)["ordinal_after"]
assert words(ORD_AFTER) == "bốn", words(ORD_AFTER)
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED})"),
        (ACTIVE.group(0), f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
                          f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {ACTIVE.group(8)}, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
assert f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and f"lượt thứ {words(ORD_AFTER)} liên tiếp" in NEW_LICH, NEW_LICH[:400]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tb = {}
for r in items:
    key = r.rstrip().split("|")[-2].strip()
    tb[key] = tb.get(key, 0) + 1
DONE = tb["DONE"]
assert (len(items), DONE, tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"]) == (62, 25, 33, 1, 3), (len(items), tb)
c.items(len(items), DONE)
assert words(125) == "một trăm hai mươi lăm" and words(123) == "một trăm hai mươi ba" and words(45) == "bốn mươi lăm", (words(125), words(123))

# --- archive: the journal row, TWO decision rows of part B, the erratum of part A, the fingerprint table, the measurements, one lesson ----
DIH = next(i for i, r in enumerate(c.arows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
DBEFORE = 0
for r in c.arows[DIH + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DBEFORE += 1
c.fact(decisions_before=DBEFORE)  # the AD-59 decision rows of part B before this run's two rows
DEC = TEXTS["decision"]
DECROW = (f"| {DAY} | " + " | ".join(DEC[k] for k in ("thing", "why", "dropped", "risk", "who")) + " |")
assert DEC["who"] == "Vòng tự động (quyết định kỹ thuật, đảo ngược được)", DEC["who"]
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(DECROW))
c.decision(DECROW)  # the de-duplication decision
JR = TEXTS["journey"]
JROW = (f"| {DAY} | " + " | ".join(JR[k] for k in ("thing", "why", "dropped", "risk", "who")) + " |")
JROW = JROW.replace("{ITEM}", CODE)
parts = JROW.split("{KILLED}")
assert len(parts) == 3, "the journey row carries {KILLED} twice (killed, total)"
JROW = parts[0] + str(KILLED) + parts[1] + str(TOTALM) + parts[2].replace("{CONTROLS}", str(GREEN))
assert "{" not in JROW and "}" not in JROW, "the journey row still carries a placeholder"
assert str(KILLED) in JROW and str(TOTALM) in JROW and str(GREEN) in JROW, "the mutation counts stand in the journey row"
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(JROW))
c.decision(JROW)  # the fixed acceptance journey of part three, newest first (it depends on the measurement)
DBAFTER = 0
for r in c.arows[DIH + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DBAFTER += 1
DECADDED = sum(1 for r in (DECROW, JROW) if "AD-59" in r.split("|")[2])  # how many of this run's two rows name AD-59 in the item cell
assert DBAFTER == DBEFORE + DECADDED, (DBEFORE, DBAFTER, DECADDED)
c.fact(decisions_after=DBAFTER, decisions_added_named=DECADDED)  # the count written into «Việc kế» by command, never +2 typed
# --- the counted repairs of this run's full read, verified here by command ---------------------------------------------------------------
P2J = [r for r in c.arows if r.startswith("| 16/12/2026 | Hành trình nghiệm thu cố định của phần hai AD-59")]
assert len(P2J) == 1, len(P2J)  # the journey of part two WAS fixed in run 121: the decision row of archive part B stands
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(P2J[0]))
DEADROW = next(r for r in c.arows if "dừng vì hết hạn mức sử dụng của mô hình lúc" in r)
DEADM = re.search(r"lúc (\d\d:\d\d) \(đặt lại (\d\d:\d\d:\d\d)\)", DEADROW)
assert DEADM and DEADM.group(1) == "19:11", DEADM and DEADM.groups()  # the wrong time the committed row of run 124 carries
DEAD_WRONG, RESET_AT = c.fact(dead_wrong=DEADM.group(1), reset_at=DEADM.group(2))["dead_wrong"], c.fact(reset_at=DEADM.group(2))["reset_at"]
CCOLD = git(repo, "rev-parse", "--short", f"{PREV}~3").strip()
assert git(repo, "log", "-1", "--format=%s", CCOLD).startswith("AD-59 run 123 records:"), CCOLD
CCMSG = git(repo, "log", "-1", "--format=%B", CCOLD)
assert "archive +17" in CCMSG, CCMSG[:200]
CCNUM = int(re.search(r"^(\d+)\t\d+\tdocs/AMC-AUTO-DEV-ARCHIVE\.md$", git(repo, "show", "--numstat", "--format=", CCOLD), re.M).group(1))
assert CCNUM == 18, CCNUM  # the commit message says «archive +17», numstat gives 18
GAPLICH = int(re.search(r"(\d+) phút từ lúc lượt 121 nhả khóa", NEW_LICH).group(1))
GAPROWS = [r for r in c.arows if "1756 phút" in r]
GAPVALS = {re.search(r"và (\d+) phút", r).group(1) for r in GAPROWS}  # the last number of the gap list («… 144 và 1756 phút»)
assert len(GAPROWS) == 2 and GAPVALS == {"1756"} and GAPLICH == 1755, (len(GAPROWS), GAPVALS, GAPLICH)  # review 15 and the part D row say 1756 where «Lịch» says 1755
c.fact(ccold=CCOLD, cc_archive_numstat=CCNUM, gap_lich=GAPLICH, gap_archive=sorted(GAPVALS)[0])
MUTREH = c.fact(mut_reh=f"{REH1.group(1)} trên {REH1.group(2)} trước khi sửa lời từ chối (đột biến 25 sống); diễn dịch «--masked» trên bản sao chưa sửa (`tmp/r125-clone0`): bỏ bản sao đầu thì đột biến sống ở cả hai nhánh và phép đo cả khối bị từ chối («occurs 3 times»); sau sửa: {REH2.group(1)} trên {REH2.group(2)}, {REH2.group(3)} đối chứng xanh")["mut_reh"]
BI = next(i for i, r in enumerate(c.rows) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))


def cells(row):
    return len(re.sub(r"`[^`]*`", "", row).strip().strip("|").split("|"))


BCOLS = c.fact(blocker_cols=cells(c.rows[BI]))["blocker_cols"]
BODY = []
for r in c.rows[BI + 2:]:
    if not r.startswith("|"):
        break
    BODY.append(cells(r))
HEADPOS = BODY.index(BCOLS - 1) + 1 if BCOLS - 1 in BODY else 0
BAD = c.fact(blocker_bad=BODY.count(BCOLS - 1), blocker_cells=BCOLS - 1, blocker_head_pos=HEADPOS)
assert BAD["blocker_bad"] == 10 and BAD["blocker_head_pos"] == 2, BAD  # the reader counts ten rows with one cell missing
JRED = sum("4 hành trình đạt dưới khóa (4 đạt" in a for a in c.arows)  # the doubled number in the committed journal row of run 123
assert JRED >= 1
c.trusted.add("4")  # the digit stands in the quoted archive row

# --- the journal row of run 125, then the erratum row of part A above the journal row of run 124 -------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Phép thử và đột biến của phần ba của AD-59 (`{CODE}`; phiếu bổ sung trường 8, trường 11 trước khi đo ở `{SHEET}`): hai bản sao của lớp bảo vệ của `write_run` trong `app/billing_payments.py` bỏ TRƯỚC khi đo "
    f"(-{NUMSTAT['app/billing_payments.py'][1]} dòng, hành vi không đổi; cùng một khối `if … continue` đứng ba lần kể từ `c054c7b`, đột biến của lớp bảo vệ bị các bản sao che; dòng quyết định ở lưu trữ phần B), bốn hàm phép thử mới và hai khẳng định thêm trong `tests/test_billing_payments.py` "
    f"(+{NUMSTAT['tests/test_billing_payments.py'][0]}/-{NUMSTAT['tests/test_billing_payments.py'][1]}). "
    f"{TOTALM} đột biến nhánh `except` và nhánh từ chối của phần ba (các hàm: {', '.join(FUNCS_OF)}) đo trên lab bằng `q125_mutate.py` đổi trong bộ nhớ: {KILLED} bị bắt, {GREEN} phép đối chứng không đổi gì thì xanh; cây giữ nguyên trước và sau. "
    f"Hành trình nghiệm thu cố định của phần ba chốt ở lưu trữ phần B (dòng quyết định) và một câu ở trường 10. "
    f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` số {FPCOUNT} ghi trước các lệnh lab; "
    f"không migrate trong lượt này, lab giữ dòng thanh toán `[1, 2, 3, 4, 5]`. "
    + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — các phép thử mới của phần ba thêm {DELTA} phép thử. " if not RUNNING else
       f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
    + f"Bản đọc trọn sổ của lượt {RUN} do một tác tử đọc làm trước khi lấy khóa ({READ_TEXT}); không gọi mô hình. "
    f"Số của bản sao và của tập dượt ({(SQLR2 or SQLR).group(1)}/{(SQLR2 or SQLR).group(2)}, {(LABR2 or LABR).group(1)}, các đột biến trên bản sao trước khi sửa lời từ chối) là số tập dượt, không phải số đo dưới khóa. "
    f"| `{SHEET}` (bổ sung phiếu trước khi đo) và `{CODE}` ({len(FILES)} tệp: hai tệp hạng mục và bản ghi khóa runtime) và commit sổ của lượt này | `$W/logs/AD-59k-*` (không kể tệp chứa token) | "
    f"Lượt {NEXT}: viết `docs/BILLING-OPERATIONS.md` (đọc trường 6 và trường 13 của phiếu cho câu chữ), rồi một lượt trang cho trang hiện ghi chú của quyết định; «từ chối phải có ghi chú» vẫn mở"
    + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
di = c._table("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |", lambda s: s == "|---|---|---|---|---|---|")
ERRROW = (f"| {LOCKDAY}, {AT} (dòng đính chính ghi kèm sổ của lượt {RUN}) | {ITEM} (đính chính giờ dừng của dòng nhật ký của lượt 124 ở bảng này) | "
          f"Dòng ấy nói hai tác tử «dừng vì hết hạn mức sử dụng của mô hình lúc {DEAD_WRONG}»; bản ghi ứng dụng `agent-124-metadata.json` cho `completedAt` {DEAD_UTC} = {DEAD_HHMM} giờ địa phương (+07:00) — giờ {DEAD_WRONG} sai một giờ; "
          f"giờ đặt lại {RESET_AT} đứng; các bản chép bằng chứng của lượt 124 (`closing-facts-124.json`, `summary-lines-124.txt`) mang nhãn sai và giữ nguyên. Phát hiện bằng bản đọc trọn sổ của lượt {RUN}; dòng đã commit không được sửa — lưu trữ chỉ thêm dòng. | — | — | — |")
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(ERRROW))
c.arows.insert(di + 3, ERRROW)  # directly above the journal row of run 124 (the model: the erratum of run 123 above run 122's row)
# --- the fingerprint table row (part D) and the measurement rows -----------------------------------------------------------------------
FPREASON = ("AD-59: bỏ hai bản sao của lớp bảo vệ của `write_run` trong `app/billing_payments.py` (hành vi không đổi) và thêm phép thử của phần ba trong `tests/test_billing_payments.py` "
            "(phép thử nằm ngoài phạm vi fingerprint): `app/billing_payments.py`, `tests/test_billing_payments.py`")
fi = c._table("| Lần | Commit | Interpreter | Fingerprint | Lý do |", lambda s: s == "|---|---|---|---|---|")
assert c.arows[fi + 2].startswith("| 222 | trước `2fb45c4`"), c.arows[fi + 2][:60]  # the record of run 124 sits under the new row
c.arows[fi + 2:fi + 2] = [f"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | {PYVER} | `{FPFULL}` | {FPREASON} |"]
c.measure(f"| Mục tiêu AD-59 phần ba ({', '.join(NEWIDS[:2])} và ba id nữa của `tests/test_billing_payments.py`, chạy kèm `tests/test_billing.py`, `tests/test_billing_invoicing.py`, `tests/test_billing_balance.py`, `tests/test_body_identifier_inventory.py`), SQLite rồi PostgreSQL lab, "
          f"cây chưa commit lúc chạy được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; "
          f"fingerprint runtime `{FP}` số {FPCOUNT} ghi trước các lệnh lab; không migrate trong lượt này — không gì của cơ sở dữ liệu đổi, lab giữ dòng thanh toán `[1, 2, 3, 4, 5]` |")
c.measure(f"| Đột biến nhánh `except` và nhánh từ chối của phần ba AD-59 (`app/billing_payments.py`: {', '.join(FUNCS_OF)}), đo trên lab bằng `q125_mutate.py` đổi trong bộ nhớ "
          f"(`probe_mutate.py`), cây không đổi, lượt {AT} ngày {WDAY} | "
          f"{TOTALM} đột biến, {KILLED} bị bắt; {GREEN} phép đối chứng không đổi gì thì xanh; "
          f"kết quả «RESULT: {KILLED} of {TOTALM} mutations killed; controls that stayed green: {GREEN} of {TOTALC}» ở `$W/logs/{MUTLOG}`; "
          f"các tập dượt trên bản sao mã (không phải số đo dưới khóa): {MUTREH} |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): "
              f"thêm {G0} đạt và {G1} bỏ qua, đều do các phép thử mới của phần ba trong `tests/test_billing_payments.py`; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]} |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")
DEFTAIL = ""
DEFM = re.search(r"(\d+) passed, (\d+) skipped, (\d+) subtests passed in ([\d.]+)s", OPT.get("reh_default", "")) if OPT.get("reh_default") else None
if DEFM:
    DEFTAIL += f"; bộ mặc định trên bản sao: {DEFM.group(1)} đạt, {DEFM.group(2)} bỏ qua, {DEFM.group(3)} subtest ({DEFM.group(4).replace('.', ',')} s)"
if SQLR2 and LABR2:
    DEFTAIL += (f"; sau khi sửa lời từ chối: SQLite {SQLR2.group(1)} đạt {SQLR2.group(2)} bỏ qua ({SQLR2.group(3).replace('.', ',')} s), "
                f"lab {LABR2.group(1)} đạt ({LABR2.group(2).replace('.', ',')} s)")
c.fact(reh_tail=DEFTAIL)
c.measure(f"| Tập dượt trước khóa trên bản sao mã của phiên chính (`tmp/r125-clone`, cây chưa sửa chỉ ở `tmp/r125-clone0` cho hai log đột biến; không phải lab thật, không phải số đo dưới khóa) | "
          f"trên cây đã bỏ hai bản sao, trước khi sửa lời từ chối: SQLite {SQLR.group(1)} đạt {SQLR.group(2)} bỏ qua ({c.fact(sql_reh_s=SQLR.group(3).replace('.', ','))['sql_reh_s']} s), lab {LABR.group(1)} đạt ({c.fact(lab_reh_s=LABR.group(2).replace('.', ','))['lab_reh_s']} s); "
          f"trên bản sao chưa sửa (`tmp/r125-clone0`): phép đo cả khối bị từ chối («occurs 3 times») và diễn dịch «--masked» bỏ bản sao đầu thì đột biến sống ở cả hai nhánh; "
          f"trên cây đã sửa: `--check` cho `old` của mỗi đột biến đứng đúng một lần; {REH1.group(1)} trên {REH1.group(2)} bị bắt (đột biến 25 sống vì hai lời từ chối dùng chung «thành công»), sửa lời («chỉ hoàn tiền cho») rồi {REH2.group(1)} trên {REH2.group(2)} và {REH2.group(3)} đối chứng xanh"
          + DEFTAIL + " |")

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow; the caps of review 12 count the whole run (sheet included) ---------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "Bổ sung ở lượt 125" in ROW8 and "write_run" in ROW8, "the sheet amendment of this run stands in field 8"
assert "Bổ sung ở lượt 125" in ROW11 and "36 đột biến" in ROW11, "the sheet amendment of this run stands in field 11"
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
AMEND11 = BEFORE_LEN["11"] - RUN_BEFORE["11"]  # the whole-run growth of field 11 before the progress note (the amendment, its space included)
NOTE_BUDGET = c.fact(note_budget=500 - AMEND11 - 1)["note_budget"]
ROW6 = next(r for r in c.rows[start:end] if r.startswith("| 6. "))
F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit phép thử và đột biến của phần ba; cha là commit bổ sung phiếu `{SHEET}`, ông là `{PREV}` ghi sổ của lượt 124; "
        f"fingerprint runtime `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY}, {FPCOUNT} trong tệp khóa — không migrate trong lượt này, lab giữ dòng thanh toán `[1, 2, 3, 4, 5]`). "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo."))
JOURNEY10 = TEXTS["journey_field10"]
assert JOURNEY10 and "{" not in JOURNEY10 and "|" not in JOURNEY10, JOURNEY10[:80]
c.fact(journey10=JOURNEY10)
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phép thử ở `{CODE}`): {KILLED} trên {TOTALM} đột biến nhánh `except` và nhánh từ chối của phần ba bị bắt trên lab, {GREEN} phép đối chứng xanh; "
           f"hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo, hành vi không đổi. "
           + JOURNEY10 + " Chưa làm: `docs/BILLING-OPERATIONS.md`, một lượt trang hiện ghi chú của quyết định.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run (the sheet amendment left field 10 untouched)
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
if not RUNNING:
    FIELD11_REC = (f"Lượt {RUN}: {KILLED} trên {TOTALM} đột biến nhánh `except` của phần ba bị bắt trên lab, {GREEN} đối chứng xanh; "
                   f"SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, lab {LV['passed']} đạt; fingerprint số {FPCOUNT}, không migrate; sàn mới {FLOOR[0]}.")
else:
    FIELD11_REC = (f"Lượt {RUN}: {KILLED} trên {TOTALM} đột biến nhánh `except` của phần ba bị bắt trên lab, {GREEN} đối chứng xanh; "
                   f"SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, lab {LV['passed']} đạt; fingerprint số {FPCOUNT}, không migrate; bộ mặc định vẫn đang chạy lúc ghi sổ.")
c.fact(field11_len=len(FIELD11_REC))
assert len(FIELD11_REC) <= NOTE_BUDGET, (len(FIELD11_REC), NOTE_BUDGET)  # the progress note must fit what the amendment left of 500
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59k-*` (không kể tệp chứa token); công cụ `$W/tmp/r125.py`, `$W/tmp/r125_messages.py`, `$W/tmp/r125_sheet.sh`, `$W/tmp/q125_mutate.py`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Lượt {RUN} sửa trước khi đo: cùng một khối bảo vệ `{GUARDTEXT} … continue` đứng ba lần trong `write_run` kể từ `c054c7b` — bỏ hai bản sao trước khi đo đột biến, vì bản sao che đột biến của chính nó "
        f"(trên bản sao của cây chưa sửa, phép đo cả khối bị từ chối vì khối đứng ba lần và diễn dịch bỏ bản sao đầu để đột biến sống ở cả hai nhánh; dòng quyết định ở lưu trữ phần B). "
        f"Bàn giao từ lượt {RUN}: phần ba có phép thử và đột biến ở `{CODE}` ({KILLED} trên {TOTALM} đột biến nhánh `except` và nhánh từ chối bị bắt trên lab, {GREEN} phép đối chứng xanh; fingerprint `{FP}` số {FPCOUNT}, không migrate; "
        f"hành trình nghiệm thu của phần ba chốt ở lưu trữ phần B, một câu ở trường 10; trang hiện ba mục nhưng chưa hiện ghi chú của quyết định). "
        f"Lượt {NEXT} viết `docs/BILLING-OPERATIONS.md` (đọc trường 6 và trường 13 của phiếu cho câu chữ), rồi một lượt trang cho trang hiện ghi chú của quyết định; «từ chối phải có ghi chú» vẫn là câu hỏi mở của chủ dự án.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL, GROWN)  # the caps of review 12 count the whole run (sheet amendment included)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN  # only the five fields of a closing grow here

# --- section 7: the row of AD-59 names the tests, the mutations and the fixed journey of part three --------------------------------------
prow = next(r for r in PREV_LED if r.startswith(f"| {ITEM} |"))
OLD_TAIL = prow[prow.rindex("còn đột biến nhánh"):]
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"phần ba có phép thử và đột biến ở `{CODE}` (lượt {AT} ngày {WDAY}: hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo; "
        f"{KILLED} trên {TOTALM} đột biến nhánh `except` và nhánh từ chối bị bắt trên lab, {GREEN} phép đối chứng xanh; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, ruff đạt; "
        f"fingerprint `{FP}` số {FPCOUNT}, không migrate; hành trình nghiệm thu cố định của phần ba chốt ở lưu trữ phần B); còn tài liệu `docs/BILLING-OPERATIONS.md`, trang hiện ghi chú của quyết định | IN_PROGRESS |")

# --- the ledger: counters, floors, fingerprint (the lab row stays: no migrate in this run) ------------------------------------------------
c.counters(*NEW_COUNTERS, review_note)
if not RUNNING:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    OLDLIST8 = "`tests/test_billing.py`, fingerprint runtime `2d202fae656d`)"
    assert EARLIER.count(OLDLIST8) == 1 and "migrations/registry-runtime.lock.json`, fingerprint runtime" not in EARLIER, "the demoted floor entry does not name the seven files as expected"
    EARLIER = EARLIER.replace(OLDLIST8, "`tests/test_billing.py`, `migrations/registry-runtime.lock.json`, fingerprint runtime `2d202fae656d`)")  # the commit changed 8 files (asserted above)
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (phép thử và đột biến của phần ba của AD-59: `app/billing_payments.py`, "
           f"`tests/test_billing_payments.py`, fingerprint runtime `{FP}`, không migrate): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). "
           f"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {G0} đạt và {G1} bỏ qua, đều do các phép thử mới của phần ba trong `tests/test_billing_payments.py`; lý do ghi ở trường 11 của phiếu AD-59 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEAD = re.search(r"Mặc định (\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(lần đạt sàn gần nhất: lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, (sàn mới[^;]*); ", kt)
    assert KHEAD and (int(KHEAD.group(1)), int(KHEAD.group(2)), int(KHEAD.group(3)), int(KHEAD.group(4))) == tuple(OLDFLOOR) and KHEAD.group(7) == OLDHEAD7, KHEAD.groups() if KHEAD else None
    c.swap("| Kiểm thử |", KHEAD.group(0), f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, "
           f"sàn mới sau khi thêm các phép thử của phần ba AD-59; lượt {KHEAD.group(5)} ngày {KHEAD.group(6)}, cây `{KHEAD.group(7)}`, {KHEAD.group(8)}; ")
fp = c.rows[c._line("| Fingerprint runtime |")]
c.swap("| Fingerprint runtime |", FPOLDHEAD.group(0), f"fingerprint mới nhất `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} sau khi bỏ hai bản sao của lớp bảo vệ của `write_run` và thêm phép thử của phần ba của AD-59 "
       + f"(`app/billing_payments.py` -6 dòng, hành vi không đổi; `tests/test_billing_payments.py` nằm ngoài phạm vi fingerprint), {FPCOUNT} fingerprint trong tệp khóa; không migrate trong lượt này, lab giữ dòng thanh toán `[1, 2, 3, 4, 5]`; "
       + f"trước đó fingerprint `{FPOLDHEAD.group(1)}` ghi ở lượt {FPOLDHEAD.group(2)} ngày {FPOLDHEAD.group(3)} {FPOLDHEAD.group(4)}, {OLDFPCOUNT} fingerprint trong tệp khóa lúc đó; ")

# --- «Hạng mục đang làm», «Việc kế», «Kế tiếp», the checkpoint ----------------------------------------------------------------------------
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
HD124 = re.search(r"Ghi chú của quyết định hoàn tiền ở `2fb45c4` từ lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} \(migration `005_refund_note\.sql`[^)]*`2d202fae656d`\)\. ", hd)
assert HD124, "the run-124 code sentence of «Hạng mục đang làm» moved"
c.swap(HD, HD124.group(0), HD124.group(0) + f"Phần ba có phép thử và đột biến ở `{CODE}` từ lượt {AT} ngày {WDAY} (hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` số {FPCOUNT}, không migrate). ")
AMEND_TAIL = re.search(r"trường 8, trường 9, trường 11 ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(ghi chú quyết định hoàn tiền; commit phiếu `[0-9a-f]{7}`\)\. ", hd)
assert AMEND_TAIL, "the run-124 sheet sentence of «Hạng mục đang làm» moved"
c.swap(HD, AMEND_TAIL.group(0), AMEND_TAIL.group(0)[:-2] + f", trường 8, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (phép thử và đột biến của phần ba; commit phiếu `{SHEET}`). ")
HD_PLAN = re.search(r"Việc kế: lượt 125 đo đột biến nhánh `except` của các đường của phần ba — nay đo trên đường `decide_refund` đã đổi — rồi chốt hành trình nghiệm thu cố định của phần ba \(và hành trình còn thiếu của phần hai\) vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS\.md`; review quản trị lần thứ 16 và lần rà 32 lần thứ tư mở ở đầu lượt 131\. ", hd)
assert HD_PLAN, "the plan sentence of «Hạng mục đang làm» moved"
c.swap(HD, HD_PLAN.group(0), f"Việc kế: lượt {NEXT} viết `docs/BILLING-OPERATIONS.md` (đọc trường 6 và trường 13 của phiếu cho câu chữ), rồi một lượt trang cho trang hiện ghi chú của quyết định; «từ chối phải có ghi chú» vẫn mở; review quản trị lần thứ 16 và lần rà 32 lần thứ tư mở ở đầu lượt {NEXT_R32}. ")
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
VK_ANCHOR = re.search(r"hành trình nghiệm thu cố định của phần hai chốt ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})\), (\d+) quyết định ở lưu trữ phần B", vk)
assert VK_ANCHOR and vk.count(VK_ANCHOR.group(0)) == 1, "the «Việc kế» parenthetical anchor moved"
DEC12 = int(VK_ANCHOR.group(3))  # the decision count the row carries
DECMISS = DEC12 != DBEFORE  # a name-based count of the AD-59 rows of part B; the table holds decisions of all items, membership by name is ambiguous
c.fact(decisions_row_carried=DEC12, decisions_count_mismatch=DECMISS)
DECNUMTXT = str(DBAFTER) if not DECMISS else VK_ANCHOR.group(3)  # only a verified count is rewritten; otherwise the row's number stands
VKINS = (f"; bổ sung phép thử và đột biến của phần ba ở lượt {SHEET_AT} ngày {SHEET_DAY}; "
         f"phép thử và đột biến ở `{CODE}` từ lượt {AT} ngày {WDAY}: {KILLED} trên {TOTALM} đột biến bị bắt trên lab, {GREEN} phép đối chứng xanh; "
         f"hành trình nghiệm thu cố định của phần ba chốt ở lượt {AT} ngày {WDAY}")
c.swap(VK, VK_ANCHOR.group(0), f"hành trình nghiệm thu cố định của phần hai chốt ở lượt {VK_ANCHOR.group(1)} ngày {VK_ANCHOR.group(2)}{VKINS}), {DECNUMTXT} quyết định ở lưu trữ phần B")
VK_PLAN = re.search(r"Việc kế: lượt 125 lấy khóa bằng mã `AD-59` .*?trang phần ba ở `c4b02db` từ lượt 17:46 ngày 17/12/2026: ", vk)
assert VK_PLAN, "the plan sentence of «Việc kế» moved"
c.swap(VK, VK_PLAN.group(0), f"Việc kế: lượt {NEXT} viết `docs/BILLING-OPERATIONS.md` (phần ba đủ: mã ở `c054c7b`, phép thử và đột biến ở `{CODE}` từ lượt {AT} ngày {WDAY}: hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo, "
                            f"{KILLED} trên {TOTALM} đột biến nhánh `except` và nhánh từ chối bị bắt trên lab, {GREEN} đối chứng xanh, fingerprint số {FPCOUNT} không migrate; hành trình của phần ba chốt ở lưu trữ phần B; trang phần ba ở `c4b02db` từ lượt 17:46 ngày 17/12/2026: ")
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): phép thử và đột biến của phần ba của AD-59 (`{CODE}`): hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo, {KILLED} trên {TOTALM} đột biến nhánh `except` và nhánh từ chối bị bắt trên lab, {GREEN} phép đối chứng xanh "
       f"(mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt), ruff đạt, fingerprint `{FP}` số {FPCOUNT} (không migrate)"
       + (f", sàn mới {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua)" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 125 lấy khóa bằng mã `AD-59` \(đang IN_PROGRESS; .*?chờ chủ dự án\);", cp)
RUN124ROW = re.search(r"Lượt 124 bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã, và viết ghi chú của quyết định hoàn tiền ở `2fb45c4` \([^)]*\)\. ", cp)
LICHCP = re.search(r"Lịch: ứng dụng báo `enabled` (\d), `active` ở đầu lượt 123 và lượt 124 \(lượt thứ ba liên tiếp\), trước đó `paused` ở đầu lượt 121", cp)
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEG1 = "(trường 8: các đường của phần ba và ghi chú của quyết định hoàn tiền; trường 10 và trường 15: việc của lượt 125)"
BEG2 = "phần ba có mã ở `c054c7b`, trang phần ba ở `c4b02db`: `app/static/` (trang phần ba), `tests/browser_billing.py`, `tests/test_billing_payments.py`, ghi chú của quyết định hoàn tiền ở `2fb45c4`: `migrations/billing/005_refund_note.sql`"
CPF = "dòng nhật ký của lượt 113 ở lưu trữ phần F có 5 ô cho 6 cột"
assert PRIO and RUN124ROW and LICHCP and cp.count(AUTOCHECK) == 1 and cp.count(BEG1) == 1 and cp.count(BEG2) == 1 and cp.count(CPF) == 1, (bool(PRIO), bool(RUN124ROW), bool(LICHCP), cp.count(AUTOCHECK), cp.count(BEG1), cp.count(BEG2), cp.count(CPF))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
PRIO_NEW = (f"Việc ưu tiên: lượt {NEXT} viết `docs/BILLING-OPERATIONS.md` (đang IN_PROGRESS sau khi phần ba có phép thử và đột biến ở `{CODE}` từ lượt {AT} ngày {WDAY}; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; "
            f"phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến ở `9e40027`; phần ba đủ: mã ở `c054c7b`, trang ở `c4b02db`, phép thử và đột biến ở `{CODE}`, hành trình nghiệm thu cố định của phần ba chốt ở lưu trữ phần B; "
            f"ghi chú của quyết định hoàn tiền ở `2fb45c4` nhưng trang chưa hiện ghi chú) "
            f"và đọc trường 6 và trường 13 của phiếu cho câu chữ của tài liệu; một lượt trang kế cho trang hiện ghi chú của quyết định («từ chối phải có ghi chú» chờ chủ dự án)"
            + (RUNNING_NOTE if RUNNING else "") + ";")
RUN125NEW = (f"Lượt {RUN} bổ sung trường 8, trường 11 của phiếu trước khi đo, và thêm phép thử và đột biến của phần ba ở `{CODE}` (hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo; fingerprint số {FPCOUNT}, không migrate; hành trình của phần ba chốt ở lưu trữ phần B). ")
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), PRIO_NEW),
        (RUN124ROW.group(0), RUN125NEW + RUN124ROW.group(0)),
        (LICHCP.group(0), f"Lịch: ứng dụng báo `enabled` {LICHCP.group(1)}, `active` ở đầu lượt {values[0]} và lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp), trước đó `paused` ở đầu lượt 121"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        (CPF, CPF.replace("lưu trữ phần F", "lưu trữ phần A")),  # the counted repair: the run-113 journal row stands in archive part A
        (BEG1, f"(trường 8: các đường của phần ba; trường 10 và trường 15: việc của lượt {NEXT})"),
        (BEG2, f"phần ba có mã ở `c054c7b`, phép thử và đột biến ở `{CODE}` (hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo), trang phần ba ở `c4b02db`: `app/static/` (trang phần ba), `tests/browser_billing.py`, `tests/test_billing_payments.py`, ghi chú của quyết định hoàn tiền ở `2fb45c4`: `migrations/billing/005_refund_note.sql`")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"
assert RUN125NEW in CPNEW and CPNEW.index(RUN125NEW) < CPNEW.index(RUN124ROW.group(0)), "the run-125 sentence stands before the run-124 sentence"
assert f"Lần review 8 kế (lần thứ 16) ở đầu lượt {NEXT_R32}" in CPNEW and f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW
assert f"lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}" in CPNEW
assert "lưu trữ phần F có 5 ô" not in CPNEW and "lưu trữ phần A có 5 ô" in CPNEW, "the checkpoint repair of part F -> part A"

# --- «Lượt trước» (carries the open «Chỉ báo, chưa sửa» list of run 124 with counts re-read by command, as ONE text block a patch can replace) ---
NEW_VK, NEW_HD = c.rows[c._line(VK)], c.rows[c._line(HD)]
OLDLP = c.rows[c._line("| Lượt trước |")]
trust_text(OLDLP)  # the numbers of the row being replaced
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
PGRUNM = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", OLDLP)
assert PGRUNM, "the carried report about the full PostgreSQL suite is not where it was"
DUP = c.fact(dup_ad070809=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("09:45 ngày 13/12/2026", "11:07 ngày 13/12/2026", "14:04 ngày 13/12/2026")],
             dup_ad575860=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")],
             dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), dup_sqlite=NEW_HD.count("mục tiêu SQLite"),
             pg_sentence=sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")), pg_rerun_run=PGRUNM.group(1),
             f6_pages=ROW6.count("Trang `#/billing`"))
assert all(n == 2 for n in DUP["dup_ad070809"] + DUP["dup_ad575860"]) and DUP["dup_stage"] == 2, DUP
assert DUP["dup_sqlite"] == 1 and DUP["pg_sentence"] == 1 and DUP["f6_pages"] == 2, DUP
WSTREAK = c.fact(wording_streak=NEW_LICH.count("sau một lượt liên tiếp báo tạm dừng"))["wording_streak"]
assert WSTREAK == 1, WSTREAK  # the sentence stands once in «Lịch»; the «Lịch» row itself stays unchanged
WITEM = c.fact(wording_item=f"câu «sau một lượt liên tiếp báo tạm dừng» ở «Lịch» đếm chuỗi chứa lượt 121 còn checkpoint đếm chuỗi 74 đến 88 trước đó ({WSTREAK} chỗ, câu chữ)")["wording_item"]
# the carried «Chỉ báo, chưa sửa» list, ONE text block (a patch of the texts may replace it before the lock)
CARRIED_LIST = (f"Chỉ báo, chưa sửa (số đếm lại bằng lệnh ở lượt này): câu đóng của AD-07, AD-08 và AD-09 ({', '.join(str(n) for n in DUP['dup_ad070809'])} chỗ), của AD-57, AD-58 và AD-60 ({', '.join(str(n) for n in DUP['dup_ad575860'])} chỗ) "
                f"và việc kết thúc giai đoạn bốn module ({DUP['dup_stage']} chỗ) đều đứng trong «Việc kế» hai lần; "
                f"câu «{PGTEXT}» ({DUP['pg_sentence']} chỗ) chưa nói đến lần chạy lại ở lượt {DUP['pg_rerun_run']} khi đóng AD-60; trường 6 của phiếu AD-59 có câu trang cho phần một và phần ba ({DUP['f6_pages']} chỗ) nhưng chưa có cho phần hai; "
                f"{words(BAD['blocker_bad'])} dòng của bảng blocker ở mục 11 có {BAD['blocker_cells']} ô cho {BCOLS} cột; cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» ({DUP['dup_sqlite']} chỗ, câu chữ); {WITEM}; "
                f"số «{DEC12} quyết định ở lưu trữ phần B» ở «Việc kế»: đếm bằng lệnh các dòng có tên AD-59 ở bảng quyết định của phần B cho ra {DBEFORE} dòng trước hai dòng của lượt này — số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). ")
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(CARRIED_LIST))
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Phép thử và đột biến của phần ba của AD-59 (`{CODE}`): phiếu bổ sung trường 8, trường 11 trước khi đo ({SHEET_AT} ngày {SHEET_DAY}); "
          f"hai bản sao của lớp bảo vệ của `write_run` trong `app/billing_payments.py` bỏ TRƯỚC khi đo ({KILLED} trên {TOTALM} đột biến nhánh `except` và nhánh từ chối bị bắt trên lab, {GREEN} phép đối chứng không đổi gì thì xanh; cây giữ nguyên trước và sau; dòng quyết định ở lưu trữ phần B), "
          f"bốn hàm phép thử mới và hai khẳng định thêm trong `tests/test_billing_payments.py`; lời từ chối của một phép thử có sẵn được làm chính xác («thành công» -> «chỉ hoàn tiền cho») vì hai lời từ chối dùng chung một từ. "
          f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa); không migrate trong lượt này, lab giữ dòng thanh toán `[1, 2, 3, 4, 5]`. "
          + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — các phép thử mới của phần ba thêm {DELTA} phép thử. " if not RUNNING else
             f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
          + f"Bản đọc trọn sổ của lượt {RUN} do một tác tử đọc làm trước khi lấy khóa ({READ_TEXT}); không có yêu cầu dừng nào của chủ dự án trong sổ. "
          f"Sửa trước khi đo (đếm bằng lệnh trên cây chưa sửa của bản sao): cùng một khối `if … continue` đứng ba lần trong `write_run` từ `c054c7b` — phép đo cả khối bị từ chối («occurs 3 times») và diễn dịch «--masked» bỏ bản sao đầu để đột biến sống ở cả hai nhánh — số của bản sao, không phải số đo dưới khóa. "
          f"Sửa trong lượt này nhờ bản đọc trọn sổ (mỗi chỗ một lệnh): giờ dừng của hai tác tử của lượt 124 trong dòng nhật ký và «Lượt trước» là {DEAD_WRONG}, bản ghi ứng dụng cho {DEAD_UTC} = {DEAD_HHMM} giờ địa phương (dòng đính chính ở lưu trữ phần A; các bản chép bằng chứng của lượt 124 giữ nguyên nhãn); "
          f"câu checkpoint gọi dòng nhật ký của lượt 113 ở «lưu trữ phần F» — dòng ấy ở lưu trữ phần A; đầu cũ của «Sàn test» bị hạ xuống «Trước đó» liệt kê bảy tệp — commit `{OLDHEAD7}` đổi tám tệp, danh sách thêm tệp `migrations/registry-runtime.lock.json`; "
          f"hai danh sách «Chưa làm» của lượt 123 và lượt 124 (trường 10) và các bàn giao gọi «hành trình nghiệm thu cố định của phần hai» là chưa làm — nhầm: hành trình của phần hai đã chốt ở lượt 121 (dòng quyết định 16/12/2026 ở lưu trữ phần B, ghi tiến độ của lượt 121 ở trường 10); các dòng cũ của lưu trữ và phiếu giữ nguyên (lưu trữ chỉ thêm dòng). "
          f"Giới hạn bằng chứng: trang chưa hiện ghi chú của quyết định; bộ PostgreSQL đầy đủ chưa chạy lại trên lab; hành trình của phần ba chốt từ mã và phép thử — trang hiện ba mục nhưng chưa hiện ghi chú của quyết định; các số của bản sao và của tập dượt là số tập dượt, không phải số đo dưới khóa; «từ chối phải có ghi chú» vẫn mở. "
          + CARRIED_LIST
          + f"Sửa trong lượt 124 nhờ bản đọc trọn sổ (lịch sử): dòng rủi ro ở mục 11 gọi ba lượt không có khóa là «của lượt 122» (thực tế là ba lượt trước lượt 122) và dấu ngoặc đóng thừa của «Kiểm thử» đã sửa. "
          f"Bản đọc vẫn báo, chưa sửa: dòng nhật ký của lượt 123 nói «4 hành trình đạt dưới khóa (4 đạt, …)», cùng một số hai lần trong một cụm (dòng đã commit của lưu trữ); khoảng giữa lượt 121 và lượt 122 là {GAPLICH} phút ở «Lịch» nhưng {sorted(GAPVALS)[0]} phút ở review 15 và dòng số đo của phần D; "
          f"thông điệp commit `{CCOLD}` nói «archive +17» mà `git show --numstat` cho {CCNUM} dòng thêm ở lưu trữ. "
          f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại). |")
LESSON_TEXT = ("Một khối lệnh đứng ba lần không đổi hành vi nhưng che đột biến của chính nó: trước khi đo đột biến, đếm bằng lệnh các khối lặp trong hàm được đo (lượt 125: `write_run`); "
               "và hai lời từ chối dùng chung một từ («thành công») thì phép thử tìm từ ấy không phân biệt được hai nhánh — tìm những từ chỉ một lời có, nếu không đột biến sống. Lượt 125.")
c.lesson(LESSON_TEXT)
FACTS = {"run": RUN, "label": PREFIX, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": "the refusals and `except` branches of part three measured (the two copies of the guard of write_run removed FIRST, app/billing_payments.py -6 lines, behaviour unchanged; fingerprint no. 223 with NO migrate; the floor moves to the item commit; the fixed acceptance journey of part three in part B and field 10)",
         "mode": MODE, "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(FILES), "files_count": len(FILES),
         "sheet": {"at": SHEET_AT, "day": SHEET_DAY, "amend11": AMEND11, "note_budget": NOTE_BUDGET, "amend8": BEFORE_LEN["8"] - RUN_BEFORE["8"]},
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": tb},
         "code": {"versions": [1, 2, 3, 4, 5], "app_removed": NUMSTAT["app/billing_payments.py"][1], "tests_added": NUMSTAT["tests/test_billing_payments.py"][0], "guards_left": GUARDS, "funcs_payments": FUNCS_PAY},
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"]},
         "mutations": {"killed": KILLED, "total": TOTALM, "controls_green": GREEN, "controls_total": TOTALC, "log": MUTLOG, "funcs": FUNCS_OF,
                       "rehearsals": {"before_word_repair": [int(REH1.group(1)), int(REH1.group(2))], "after": [int(REH2.group(1)), int(REH2.group(2))],
                                      "masked": "SURVIVED on both arms on the unfixed clone", "unfixed36": "BROKEN, occurs 3 times", "mut25": "KILLED after the word repair"}},
         "fingerprint": {"fp": FP, "full": FPFULL, "count": FPCOUNT, "old_count": OLDFPCOUNT, "old_fp": FPOLDHEAD.group(1), "python": PYVER, "appended": APPEND, "append_day": APPEND_DAY, "draft": False, "no_migrate": True, "clone_fp": CLONEFP},
         "next_run": NEXT, "next_r32": NEXT_R32, "ordinal_after": ORD_AFTER,
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10), "field11_len": len(FIELD11_REC),
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"],
                      "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR, "old_head": OLDHEAD7, "old_head_files": OLDHEADFILES,
                      "delta_collected": DELTA, "delta_passed": G0, "delta_skipped": G1} if not RUNNING else
                     {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 126 records the result before any other code"}),
         "reader": {"lines": READ["read_lines"], "chars": READ["read_chars"], "tokens": READUSE["reader_tokens"], "tools": READUSE["reader_tools"], "seconds": READUSE["reader_seconds"]},
         "dead_agents_of_124": {"wrong": DEAD_WRONG, "correct": DEAD_HHMM, "utc": DEAD_UTC, "reset_at": RESET_AT, "totalTokens": None, "erratum": "archive part A, above the run-124 journal row"},
         "repairs": {"part_two_journey": "named not done by runs 123 and 124 wrongly; fixed in run 121 (part B row 16/12/2026)",
                     "checkpoint_part_F": "the run-113 journal row stands in part A",
                     "floor_head_files": f"{OLDHEAD7} changed {OLDHEADFILES} files; the demoted entry now names eight",
                     "cc_message": f"{CCOLD} says archive +17, numstat gives {CCNUM}"},
         "carried_reports": DUP, "blocker": BAD, "decisions": {"before": DBEFORE, "after": DBAFTER, "row_carried": DEC12, "mismatch": DECMISS},
         "prep": {"sql_reh": [int(SQLR.group(1)), int(SQLR.group(2))], "sql_reh_seconds": SQLR.group(3), "lab_reh": int(LABR.group(1)), "lab_reh_seconds": LABR.group(2),
                  "reh1": [int(REH1.group(n)) for n in range(1, 5)], "reh2": [int(REH2.group(n)) for n in range(1, 5)], "opt_tails": OPT},
         "lesson": LESSON_TEXT}
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items), DONE)
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
