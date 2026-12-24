"""Run 124 (AD-59j, item AD-59): the closing script of a CODE RUN WITH A SHEET COMMIT — the note of a refund decision
(`note` of `POST /refunds/<refund_id>/decide`, the page's «Ghi chú duyệt») was accepted, length-checked and then dropped
(the functional defect named in field 15 of the AD-59 sheet by the full ledger read of run 123): migration
`005_refund_note.sql` keeps it on the refund row (column `decision_note` varchar(160) NOT NULL DEFAULT ''; CREATE OR
REPLACE of `amc_acl.billing_refund_step` — the note is fixed once the refund left 'requested' — and of
`amc_acl.refund_decide` — the UPDATE writes decision_note=p_note; billing line [1, 2, 3, 4, 5]), `refund_view` returns
it as `decision_note`, the audit event `billing.refund_decided` carries it as `note`, the SQLite mirror in
`app/billing_models.py` GUARDS keeps the same rule; the page is NOT changed in this run; «a rejection needs a note»
stays an open question. The sheet amendment (fields 8, 9, 11) was committed BEFORE the code; the fingerprint is
recorded BEFORE the lab migrate (the migrate of this run APPLIES 005 on the real lab, which still stands at
[1, 2, 3, 4]); the floor MOVES (the new tests of `tests/test_billing_payments.py`). ORDER CHANGE against the handoff of
run 123: run 124 fixes the note FIRST and the `except` mutations of part three move to a later run — a decision row of
archive part B records this (texts from tmp/r124-page/texts.json). Conventions of run 123: «Lượt trước» CARRIES the
open «Chỉ báo, chưa sửa» list with every count re-read by command; no English status phrase; a rewritten row that
carries a list must carry the list; numbers of a clone run never read as measured under the lock; the two agents of the
first preparation died on the usage limit and are named with totalTokens null. Every number is read by command from
Git, the files or the logs of the run (prefix `AD-59j`).
Usage: r124.py <repo> <W> [--dry] [--suite-running]"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
RUNNING = "--suite-running" in sys.argv[3:] or os.environ.get("MODE") == "running"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM = "AD-59j", "cc8bc9c", "AD-59"
RELEASE = "AD-59i-release.log"  # the release log of run 123, the run before this one (the gap is measured from its release)
ITEMFILES = [line.strip() for line in (W / "tmp" / "r124-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(ITEMFILES) == 7, ITEMFILES  # the seven paths of the item (the note of a refund decision)
LOCKREC = "migrations/registry-runtime.lock.json"  # produced by the append itself, never copied
FILES = sorted(ITEMFILES + [LOCKREC])
UNCOMMITTED = len(FILES)  # the tree part FP tested on: the 7 item files plus the lock record the append wrote
c = Closing(repo, W, DRY, "r124")
AT = c.clock()["at"]
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]  # the write may fall on the day after the lock
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
PREP = W / "tmp" / "r124-w" / "logs"  # the preparation logs of the main session (REHEARSAL facts, never lock-phase numbers)
TEXTS = json.loads((W / "tmp" / "r124-page" / "texts.json").read_text(encoding="utf-8"))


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


# --- the preparation facts (REHEARSAL facts only: tests-first reds, the scratch copies, the clone fingerprint) ----------
REDV = re.search(r"^(\d+) failed, (\d+) skipped, (\d+) deselected in ([\d.]+)s", prep("AD-59j-code-red-1.log"), re.M)
assert REDV and "KeyError: 'decision_note'" in prep("AD-59j-code-red-1.log"), "the tests-first red on the old code moved"
MIRV = re.search(r"^(\d+) failed, (\d+) skipped, (\d+) deselected in ([\d.]+)s", prep("AD-59j-mirror-red-1.log"), re.M)
assert MIRV and "assert not blocked" in prep("AD-59j-mirror-red-1.log"), "the mirror red on the old GUARDS moved"
PUB1 = prep("AD-59j-scratch-publish-1.log")
assert "function result type must be specified" in PUB1 and "publish exit=1" in PUB1, "the refusal of the first draft moved"
PUB2 = prep("AD-59j-scratch-publish-2.log")
assert "publish exit=0" in PUB2, "the repaired publish moved"
SCV4 = re.search(r"^(\d+) deselected, (\d+) errors in ([\d.]+)s", prep("AD-59j-scratch-v4-3-lab-1.log"), re.M)
assert SCV4 and SCV4.group(2) == "3", "the version-4 gate errors moved"
SCARM = re.search(r"^(\d+) passed in ([\d.]+)s", prep("AD-59j-scratch-item-2-lab-1.log"), re.M)
assert SCARM and "tree 20f72eb+item uncommitted=0" in prep("AD-59j-scratch-item-2-lab-1.log"), "the scratch lab arm on the final tree moved"
CTRL1 = re.search(r"^(\d+) failed in ([\d.]+)s", prep("AD-59j-ctrl-trigger-1-lab-1.log"), re.M)
assert CTRL1 and "assert 1 == '55000'" in prep("AD-59j-ctrl-trigger-1-lab-1.log"), "the red control of the trigger moved"
CTRL2 = re.search(r"^(\d+) failed, (\d+) passed, (\d+) deselected in ([\d.]+)s", prep("AD-59j-ctrl-new-1-lab-1.log"), re.M)
assert CTRL2, "the control of the three new ids moved"
COLL_B = re.search(r"^(\d+) tests collected", prep("AD-59j-code-collect-before-1.log"), re.M)
COLL_A = re.search(r"^(\d+) tests collected", prep("AD-59j-code-collect-after-1.log"), re.M)
assert COLL_B and COLL_A, "the collect counts moved"
REH1 = re.search(r"^(\d+) failed, (\d+) passed, (\d+) skipped, (\d+) subtests passed in ([\d.]+)s", prep("AD-59j-reh-default-1.log"), re.M)
assert REH1 and REH1.group(1) == "29", "the first clone suite rehearsal moved (the 29 are the adapter gate of an unrecorded fingerprint)"
REH2 = re.search(r"^(\d+) passed, (\d+) skipped, (\d+) subtests passed in ([\d.]+)s", prep("AD-59j-reh2-default-1.log"), re.M)
assert REH2, "the second clone suite rehearsal moved"
REHFP1 = prep("AD-59j-rehfp-1-fp-check-1.out")
REHFP2 = prep("AD-59j-rehfp-1-fp-append.out")
REHFP3 = prep("AD-59j-rehfp-1-fp-check-2.out")
assert "RESULT: APPROVABLE" in REHFP1 and "RESULT: APPROVED" in REHFP3, "the clone fingerprint rehearsal moved"
CLONEFP = re.search(r"^recorded ([0-9a-f]{64}) for", REHFP2, re.M).group(1)
STATE = (W / "tmp" / "r124m-state.txt").read_text(encoding="utf-8")
DIED = re.search(r"USAGE LIMIT at (\d\d:\d\d) \(reset (\d\d:\d\d:\d\d)\)", STATE)
assert DIED, "the death of the two first-preparation agents is not in the state note"
c.fact(red=[int(REDV.group(1)), int(REDV.group(2))], mirror_red=[int(MIRV.group(1))], v4_errors=int(SCV4.group(2)),
       scratch_arm=[int(SCARM.group(1)), SCARM.group(2)], ctrl_trigger=[int(CTRL1.group(1))], ctrl_new=[int(CTRL2.group(1)), int(CTRL2.group(2))],
       ctrl_sqlstate="assert 1 == '55000' (the SQL state 55000 the trigger answers)",
       collect_before=int(COLL_B.group(1)), collect_after=int(COLL_A.group(1)),
       reh1=[int(REH1.group(1)), int(REH1.group(2)), int(REH1.group(3)), int(REH1.group(4))],
       reh2=[int(REH2.group(1)), int(REH2.group(2)), int(REH2.group(3))],
       clone_fp=CLONEFP, died_at=DIED.group(1), reset_at=DIED.group(2))
AFTXT, BETXT = prep("AD-59j-code-collect-after-1.log"), prep("AD-59j-code-collect-before-1.log")
NEWIDS_PREP = ["test_the_note_of_a_refund_decision_is_kept_with_the_refund[sqlite]", "test_the_note_of_a_refund_decision_is_kept_with_the_refund[postgres]",
               "test_the_note_of_a_refund_decision_is_kept_by_the_database"]
NEWN = sum(AFTXT.count(x) for x in NEWIDS_PREP)
assert int(COLL_A.group(1)) == int(COLL_B.group(1)) + 4, (COLL_B.group(1), COLL_A.group(1))  # +2 arms +1 lab-only of payments, +1 line of the inventory file in the five-file list
assert NEWN == 3 and not any(x in BETXT for x in NEWIDS_PREP), NEWN  # the three new ids stand in the after list only

# --- facts: Git (the item commit on top of the sheet commit on top of the records of run 123) -----------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 124 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 decision note code:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> cc8bc9c"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})  # run_close keys the commits by their short hash
c.fact(prev=PREV, prev_full=git(repo, "rev-parse", PREV).strip(), files_count=len(FILES), files=FILES,
       billing_versions=[1, 2, 3, 4, 5], migrations=["migrations/billing/005_refund_note.sql"],
       order_change="the note is fixed BEFORE the except mutations of part three (a reversible technical decision)")
NUMSTAT = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1]))
           for line in git(repo, "diff", "--numstat", f"{PREV}..{CODEFULL}").strip().split("\n")}
SQLNEW = NUMSTAT["migrations/billing/005_refund_note.sql"]
assert SQLNEW[1] == 0 and SQLNEW[0] > 0, SQLNEW  # the migration is a wholly new file
c.fact(sql_new_lines=SQLNEW[0])
SHEET_STAMP = git(repo, "show", "-s", "--format=%ci", SHEET_COMMIT).strip()
SHEET_AT = c.fact(sheet_at=SHEET_STAMP[11:16])["sheet_at"]
SHEET_DAY = datetime.strptime(SHEET_STAMP[8:10] + "/" + SHEET_STAMP[5:7] + "/" + SHEET_STAMP[0:4], "%d/%m/%Y").strftime("%d/%m/%Y")
assert git(repo, "show", "-s", "--format=%ct", SHEET_COMMIT) < git(repo, "show", "-s", "--format=%ct", CODEFULL), "the sheet commit must be older than the item commit"

# --- the lock, the release of run 123, the gap, the model, the automation ----------------------------------------------------------------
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
assert re.search(r"^recorded [0-9a-f]{64} for", APPENDLOG, re.M), "the append recorded the fingerprint"
assert "REFUSED" not in APPENDLOG, APPENDLOG[-200:]
assert CLONEFP == FPFULL, "the real fingerprint must equal the one the clone rehearsal recorded for the same item files"
PYVER = c.fact(python=re.search(r"python                     : (\S+)", CHECKLOG).group(1))["python"]
FP = FPFULL[:12]
APPDT = datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime)
APPEND = c.fact(appended=APPDT.strftime("%H:%M"))["appended"]
APPEND_DAY = c.fact(append_day=APPDT.strftime("%d/%m/%Y"))["append_day"]
assert not (W / "logs" / f"{PREFIX}-fp-append-1.out").exists(), "this run records the fingerprint exactly once (no draft)"
LOCKDOC = json.loads((repo / LOCKREC).read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64, "the appended fingerprint is the newest key of the lock file"
fp_row = c.rows[c._line("| Fingerprint runtime |")]
OLDFPCOUNT = int(re.search(r"(\d+) fingerprint trong tệp khóa", fp_row).group(1))
assert FPCOUNT == OLDFPCOUNT + 1 == 222, (FPCOUNT, OLDFPCOUNT)
c.trusted.update(m.group(0) for m in re.finditer(r"\d+", FPFULL))
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, old_fpcount=OLDFPCOUNT)
FPOLDHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) (sau khi .*?), (\d+) fingerprint trong tệp khóa; ", fp_row)
assert FPOLDHEAD and FPOLDHEAD.group(1) != FP and FPOLDHEAD.group(1) == "e7000ae9da77" and FPOLDHEAD.group(5) == str(OLDFPCOUNT), FPOLDHEAD and FPOLDHEAD.groups()
assert (W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime < (W / "logs" / f"{PREFIX}-lab-migrate.log").stat().st_mtime, "the fingerprint is recorded before the migrate"

# --- the code of the note: the contract, the migration, the mirrors, the audit (read from Git, never typed) ---------------------------
CONTRACT = (repo / "migrations/billing_contract.py").read_text(encoding="utf-8")
assert "[1, 2, 3, 4, 5]" in CONTRACT and re.search(r"==\s*\[1,\s*2,\s*3,\s*4,\s*5\]", CONTRACT), "the startup gate demands [1, 2, 3, 4, 5]"
SQL = (repo / "migrations/billing/005_refund_note.sql").read_text(encoding="utf-8")
assert "decision_note varchar(160) NOT NULL DEFAULT ''" in SQL, "the column of the note"
assert "CREATE OR REPLACE FUNCTION amc_acl.billing_refund_step" in SQL and "RETURNS trigger" in SQL, "the step trigger replaced in place, header kept"
assert "CREATE OR REPLACE FUNCTION amc_acl.refund_decide" in SQL, "refund_decide replaced in place"
assert "decision_note = p_note" in SQL.replace("decision_note=p_note", "decision_note = p_note"), "the UPDATE writes the note"
assert "SECURITY DEFINER" in SQL, "refund_decide stays SECURITY DEFINER"
assert SQL.rstrip().endswith("INSERT INTO amc_acl.billing_versions VALUES (5);"), "the migration ends with the version row"
APPLY = (repo / "migrations/apply.py").read_text(encoding="utf-8")
assert "005_refund_note.sql" in APPLY and "(5,)" in APPLY, "the publisher registers 005"
MODELS = (repo / "app/billing_models.py").read_text(encoding="utf-8")
assert "decision_note" in MODELS and "AND NEW.decision_note IS OLD.decision_note" in MODELS, "the column and its SQLite mirror in GUARDS"
PAY = (repo / "app/billing_payments.py").read_text(encoding="utf-8")
assert "decision_note" in PAY and "note=refund.decision_note" in PAY.replace("note=refund.decision_note", "note=refund.decision_note"), "the view returns the note and the audit event carries it"
GATEDIFF = git(repo, "diff", f"{SHEET_COMMIT}..{CODEFULL}", "--", "tests/test_billing.py")
assert "SET version = 5 WHERE version = 1" in GATEDIFF and "VALUES (6)" in GATEDIFF, "the gate test speaks version 5 where version = 1 and VALUES (6)"
assert "[1, 2, 3, 4, 5]" in GATEDIFF, "the untouched line reads [1, 2, 3, 4, 5]"
NEWIDS = [line for line in git(repo, "show", "--name-only", "--format=", CODEFULL).split() if line.endswith(".py")]
FUNCS_PAY = len(re.findall(r"^def (test_\w+)", (repo / "tests/test_billing_payments.py").read_text(encoding="utf-8"), re.M))
c.fact(funcs_payments=FUNCS_PAY, py_files=len(NEWIDS), new_test_ids=["tests/test_billing_payments.py::test_the_note_of_a_refund_decision_is_kept_with_the_refund[sqlite]",
       "tests/test_billing_payments.py::test_the_note_of_a_refund_decision_is_kept_with_the_refund[postgres]",
       "tests/test_billing_payments.py::test_the_note_of_a_refund_decision_is_kept_by_the_database"])

# --- the targeted suites on both branches (the item commit is not made yet when they run: tree SHEET+note, uncommitted=8) ------------
FIRST_SQL = c.log(f"{PREFIX}-sqlite-1.log").split("\n")[0]
assert FIRST_SQL.startswith(f"tree {SHEET}+note uncommitted={UNCOMMITTED} | AD-59 refund decision note, targeted tests on SQLite, AMC_TEST_PG unset, started "), FIRST_SQL
SV = c.pytest_log(f"{PREFIX}-sqlite-1.log")["pytest"]
assert SV["exit"] == 0 and SV["passed"] is not None and "failed" not in SV["line"] and "error" not in SV["line"], SV
FIRST_LAB = c.log(f"{PREFIX}-lab-1.log").split("\n")[0]
assert FIRST_LAB.startswith(f"tree {SHEET}+note uncommitted={UNCOMMITTED} | AD-59 refund decision note, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), FIRST_LAB
LV = c.pytest_log(f"{PREFIX}-lab-1.log")["pytest"]
assert LV["exit"] == 0 and LV["passed"] is not None and "failed" not in LV["line"] and "error" not in LV["line"], LV
assert int(LV["passed"]) == int(SV["passed"]) + int(SV["skipped"]), (SV, LV)  # the lab arm runs what SQLite skips
assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log"), "the lab is migrated after the fingerprint"
VERLOG = f"{PREFIX}-labver-after-migrate.out"
LABVER = c.log(VERLOG).strip().splitlines()[-1]
assert LABVER.endswith("[1, 2, 3, 4, 5]"), LABVER  # the migrate of this run APPLIES 005 on the real lab (the lab stood at [1, 2, 3, 4])
LABVERLINE = c.fact(labver=LABVER)["labver"]
MIGRATED = (f"migration `005_refund_note.sql` áp lên lab bằng lệnh migrate dưới khóa (lab còn ở `[1, 2, 3, 4]` nên lần này migrate áp đúng bản nháp đã ghi fingerprint; "
            f"hai bản sao nháp của lab đã chạy nó trong tập dượt trước khóa), lab trả `{LABVERLINE}`")
c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","), migrated=MIGRATED)
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log"), "ruff"

# --- the default suite: the floor MOVES (the new tests of the note) ---------------------------------------------------------------------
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
    assert HEADM and HEADM.group(3) == "c054c7b" and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
    OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
    OLDHEAD7 = HEADM.group(3)
    assert OLDFLOOR == [1310, 794, 516, 43], OLDFLOOR
    assert FLOOR[3] == OLDFLOOR[3], (FLOOR, OLDFLOOR)  # subtests stay
    G0, G1 = FLOOR[1] - OLDFLOOR[1], FLOOR[2] - OLDFLOOR[2]
    DELTA = c.fact(delta_collected=FLOOR[0] - OLDFLOOR[0], delta_passed=G0, delta_skipped=G1)["delta_collected"]
    assert DELTA == G0 + G1 == 3 and G0 == 1 and G1 == 2, (DELTA, G0, G1)  # the two arms + the lab-only test of the note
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
assert values == [123, 121, 2, 45, 0, 24], values
RUN = values[0] + 1
assert RUN == 124, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 125, NEXT
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [124, 122, 2, 45 + TALLY_DELTA, 1, 25], NEW_COUNTERS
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
assert ORD_BEFORE == 2, ORD_BEFORE
ORD_AFTER = c.fact(ordinal_after=ORD_BEFORE + 1)["ordinal_after"]
assert words(ORD_AFTER) == "ba", words(ORD_AFTER)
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
assert words(124) == "một trăm hai mươi bốn" and words(122) == "một trăm hai mươi hai" and words(45) == "bốn mươi lăm", (words(124), words(122))

# --- archive: the journal row, the decision row of part B, the fingerprint table, the measurements, one lesson ---------------------------
DEC = TEXTS["decision"]
DECROW = (f"| {DAY} | " + " | ".join(DEC[k] for k in ("thing", "why", "dropped", "risk", "who")) + " |")
assert DEC["who"] == "Vòng tự động (quyết định kỹ thuật, đảo ngược được)", DEC["who"]
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(DECROW))
c.decision(DECROW)  # the decision of the order change stands on top of part B
# --- the full ledger read of this run: done by a second reader after the usage reset, before the lock; its coverage is read from its report ---
READTXT = (W / "tmp" / "agent-124-read.txt").read_text(encoding="utf-8")
READC, READL = re.search(r"Total characters read: ([\d,]+)", READTXT), re.search(r"every line 1-(\d+) read from character 0 to its end", READTXT)
assert READC and READL, "the ledger reader's report does not state its coverage"
READ = c.fact(read_lines=int(READL.group(1)), read_chars=int(READC.group(1).replace(",", "")))
PREV_ROWS = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
assert READ["read_lines"] == len(PREV_ROWS) and PREV_ROWS[-1] == "", (READ["read_lines"], len(PREV_ROWS))  # the reader read the ledger of PREV: every split element, the empty tail included
assert "No active stop request" in READTXT, "the reader's report does not say that no stop request stands"
c.trusted.update({str(READ["read_lines"]), str(READ["read_chars"])})
READ_CH = f"{READ['read_chars']:,}".replace(",", " ")
READ_TEXT = f"đọc đủ {READ['read_lines']} phần tử dòng của sổ ở `{PREV}`, {READ_CH} ký tự"
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Ghi chú của quyết định hoàn tiền của AD-59 (`{CODE}`; phiếu bổ sung trường 8, trường 9, trường 11 trước mã ở `{SHEET}`): migration `005_refund_note.sql` của dòng thanh toán lên phiên bản 5 "
    f"(cột `decision_note` varchar(160) NOT NULL DEFAULT '' trên `billing_refunds`; `CREATE OR REPLACE` của `billing_refund_step` — ghi chú cố định khi yêu cầu không còn «đã yêu cầu» — và của `refund_decide` — lệnh cập nhật ghi `decision_note=p_note`; dòng `[1, 2, 3, 4, 5]`), "
    f"`refund_view` trả `decision_note`, sự kiện audit `billing.refund_decided` mang `note`, ảnh SQLite trong `GUARDS` của `app/billing_models.py`; ghi chú không bắt buộc như trước (không gõ thì rỗng); trang chưa đổi. "
    f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi trước khi migrate lab ({FPCOUNT} trong tệp khóa); {MIGRATED}. "
    f"Lượt này đổi thứ tự so với bàn giao của lượt 123: sửa ghi chú trước khi đo đột biến, vì bản sửa đổi chính hàm `decide_refund` mà đột biến sẽ đo (dòng quyết định ở lưu trữ phần B); đột biến, hành trình nghiệm thu cố định của phần hai và phần ba và `docs/BILLING-OPERATIONS.md` chuyển sang lượt sau. "
    f"Hai tác tử của lần chuẩn bị đầu (đọc sổ trọn, viết mã) dừng vì hết hạn mức sử dụng của mô hình lúc {DIED.group(1)} (đặt lại {DIED.group(2)}), không có tổng token để ghi; mã do phiên chính viết trên bản sao với phép thử trước (đỏ trên mã cũ: {REDV.group(1)} lỗi `KeyError: 'decision_note'`; phép thử ảnh SQLite đỏ trên ảnh cũ: «assert not blocked»); "
    f"bản nháp đầu của migration bị đường phát hành từ chối trên bản sao nháp của lab («function result type must be specified» — mất `RETURNS trigger`), sửa trước khóa; phép đối chứng đỏ trên bản sao (cột mới và hàm `refund_decide` mới, hàm kích hoạt của 004) cho thấy phép thử chỉ trên lab bắt đúng dòng thiếu của hàm kích hoạt PostgreSQL ({CTRL2.group(1)} lỗi, {CTRL2.group(2)} đạt). "
    f"Bản đọc trọn sổ của lượt {RUN} do một tác tử đọc khác làm sau khi đặt lại hạn mức, trước khi lấy khóa ({READ_TEXT}). Không gọi mô hình. "
    f"| `{SHEET}` (bổ sung phiếu trước mã) và `{CODE}` ({len(FILES)} tệp: migration `005` mới, mã và hợp đồng của dòng thanh toán, bộ áp migration, hai tệp phép thử đã có, bản ghi khóa runtime) và commit sổ của lượt này | `$W/logs/AD-59j-*` (không kể tệp chứa token) | "
    f"Lượt {NEXT}: đo đột biến nhánh `except` của các đường của phần ba — nay đo trên đường `decide_refund` đã đổi — rồi chốt hành trình nghiệm thu cố định của phần ba (và hành trình còn thiếu của phần hai) vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS.md`; một lượt trang kế cho trang hiện ghi chú của quyết định |")
di = c._table("| Lần | Commit | Interpreter | Fingerprint | Lý do |", lambda s: s == "|---|---|---|---|---|")
assert c.arows[di + 2].startswith(f"| {OLDFPCOUNT} | trước `c054c7b`"), c.arows[di + 2][:60]
FPREASON = ("AD-59: ghi chú của quyết định hoàn tiền (cột `decision_note` trên `billing_refunds`, `billing_refund_step` và `refund_decide` thay tại chỗ bằng `CREATE OR REPLACE`, "
            "`refund_view` trả `decision_note`, sự kiện audit mang `note`: `migrations/billing/005_refund_note.sql`, `migrations/billing_contract.py`, `migrations/apply.py`, `app/billing_models.py`, `app/billing_payments.py`, `tests/test_billing.py`)")
c.arows[di + 2:di + 2] = [f"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | {PYVER} | `{FPFULL}` | {FPREASON} |"]
c.measure(f"| Mục tiêu AD-59 ghi chú quyết định hoàn tiền (`tests/test_billing_payments.py` hai phép thử mới của ghi chú và một phép thử chỉ lab, chạy kèm `tests/test_billing.py`, `tests/test_billing_invoicing.py`, `tests/test_billing_balance.py`, `tests/test_body_identifier_inventory.py`), SQLite rồi PostgreSQL lab, "
          f"cây chưa commit lúc chạy được commit ở `{CODE}`, lượt {AT} ngày {WDAY} | "
          f"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; "
          f"fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab, migrate kết thúc «Migrations and releases are current.»; {MIGRATED} |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): "
              f"thêm {G0} đạt và {G1} bỏ qua, đều do các phép thử mới của ghi chú quyết định trong `tests/test_billing_payments.py`; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]} |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")
c.measure(f"| Tập dượt trước khóa trên hai bản sao nháp của cơ sở dữ liệu lab (không phải lab thật; bản sao mã `tmp/r124-clone` mang fingerprint `{CLONEFP[:12]}` của cây hạng mục trong bản ghi khóa của chính nó) | "
          f"bản sao nháp ở `[1, 2, 3, 4]` từ chối mã phiên bản 5 ({SCV4.group(2)} lỗi «Run the migration publisher to install the billing module»); bản nháp đầu của `005` bị chính đường phát hành từ chối («function result type must be specified» — mất `RETURNS trigger`), sửa trước khóa; "
          f"sau sửa: phiên bản `[1, 2, 3, 4, 5]`, `refund_decide` giữ `SECURITY DEFINER`, quyền chạy của vai runtime đúng; nhánh lab năm tệp trên cây cuối của bản sao mã `{SCARM.group(1)} đạt` ({c.fact(scratch_seconds=SCARM.group(2).replace('.', ','))['scratch_seconds']} s); "
          f"phép đối chứng đỏ (cột mới và `refund_decide` mới nhưng hàm kích hoạt của 004): phép thử chỉ trên lab đỏ đúng ở «record step + a change of the note» (`assert 1 == '55000'`, {CTRL1.group(1)} lỗi) và ba id mới cho {CTRL2.group(1)} lỗi {CTRL2.group(2)} đạt — số của bản sao nháp, không phải số đo dưới khóa |")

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
assert "Bổ sung ở lượt 124" in ROW8 and "decision_note" in ROW8, "the sheet amendment of this run stands in field 8"
assert "Bổ sung ở lượt 124" in ROW9 and "[1, 2, 3, 4, 5]" in ROW9, "the sheet amendment of this run stands in field 9"
assert "Bổ sung ở lượt 124" in ROW11 and "test_billing_payments.py" in ROW11, "the sheet amendment of this run stands in field 11"
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "9", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
AMEND11 = BEFORE_LEN["11"] - RUN_BEFORE["11"]  # the whole-run growth of field 11 before the progress note (the amendment, its space included)
NOTE_BUDGET = c.fact(note_budget=500 - AMEND11 - 1)["note_budget"]
ROW6 = next(r for r in c.rows[start:end] if r.startswith("| 6. "))
F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))
OLD15PLAN = re.search(r"Lượt 124 đo đột biến nhánh `except` của các đường của phần ba rồi chốt hành trình nghiệm thu cố định của phần ba vào trường 10 và lưu trữ phần B, cùng hành trình nghiệm thu cố định còn thiếu của phần hai, rồi tài liệu `docs/BILLING-OPERATIONS\.md` \(đọc trường 6 và trường 13 của phiếu cho câu chữ\)\.", c.rows[F15])
assert OLD15PLAN, "the plan sentence of field 15 (history now) moved"
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit ghi chú quyết định hoàn tiền; cha là commit bổ sung phiếu `{SHEET}`, ông là `{PREV}` ghi sổ của lượt 123; "
        f"fingerprint runtime `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY}, {FPCOUNT} trong tệp khóa), lab chạy dòng thanh toán ở mức 5. "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo."))
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, mã ở `{CODE}`): ghi chú của quyết định hoàn tiền được giữ — cột `decision_note` của `billing_refunds` qua migration `005_refund_note.sql` (dòng thanh toán `[1, 2, 3, 4, 5]`), "
           f"trả trong `refund_view` với khoá `decision_note`, đi cùng sự kiện audit `billing.refund_decided` với khoá `note`, ảnh SQLite trong `GUARDS`; không bắt buộc như trước (không gõ thì rỗng). "
           f"Chưa làm: đột biến nhánh `except` của phần ba (đo trên đường `decide_refund` đã đổi), hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md`, trang hiện ghi chú của quyết định.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run (the sheet touches field 10 never)
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
if not RUNNING:
    FIELD11_REC = (f"Lượt {RUN}: hai hàm phép thử mới của ghi chú quyết định hoàn tiền (ba phép thử thu thập): SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; "
                   f"sàn mới {FLOOR[0]} ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua) vì +{DELTA} phép thử.")
else:
    FIELD11_REC = (f"Lượt {RUN}: hai hàm phép thử mới của ghi chú quyết định hoàn tiền (ba phép thử thu thập): SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; "
                   f"bộ mặc định khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ.")
assert len(FIELD11_REC) <= NOTE_BUDGET, (len(FIELD11_REC), NOTE_BUDGET)  # the progress note must fit what the amendment left of 500
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59j-*` (không kể tệp chứa token); công cụ `$W/tmp/r124.py`, `$W/tmp/r124_messages.py`, `$W/tmp/r124_sheet.py`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Lượt {RUN} đổi thứ tự so với bàn giao của lượt 123: sửa ghi chú của quyết định hoàn tiền trước khi đo đột biến, vì bản sửa đổi chính hàm `decide_refund` mà đột biến sẽ đo, nên đo trước khi sửa là phải đo lại "
        f"(quyết định kỹ thuật đảo ngược được, dòng quyết định của lượt {RUN} ở lưu trữ phần B). "
        f"Bàn giao từ lượt {RUN}: ghi chú của quyết định hoàn tiền ở `{CODE}` (cột `decision_note` của `billing_refunds`, migration `005_refund_note.sql` `[1, 2, 3, 4, 5]`, fingerprint `{FP}` số {FPCOUNT}, `refund_view` trả `decision_note`, sự kiện audit mang `note`; trang chưa hiện ghi chú). "
        f"Lượt {NEXT} đo đột biến nhánh `except` của các đường của phần ba — nay đo trên đường `decide_refund` đã đổi — rồi chốt hành trình nghiệm thu cố định của phần ba (và hành trình còn thiếu của phần hai) vào trường 10 và lưu trữ phần B, "
        f"rồi tài liệu `docs/BILLING-OPERATIONS.md`; một lượt trang kế cho trang hiện ghi chú của quyết định; «từ chối phải có ghi chú» vẫn là câu hỏi mở của chủ dự án.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL, GROWN)  # the caps of review 12 count the whole run (sheet amendment included)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN  # only the five fields of a closing grow here

# --- section 7: the row of AD-59 names the code of the note -----------------------------------------------------------------------------
OLD_TAIL = "còn đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md` | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"ghi chú của quyết định hoàn tiền ở `{CODE}` (lượt {AT} ngày {WDAY}: migration `005_refund_note.sql` `[1, 2, 3, 4, 5]`, cột `decision_note`, `refund_view` trả `decision_note`, sự kiện audit mang `note`, "
        f"ảnh SQLite trong `GUARDS`; mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt, ruff đạt); "
        f"còn đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md`, trang hiện ghi chú | IN_PROGRESS |")

# --- the ledger: counters, floors, fingerprint, lab ---------------------------------------------------------------------------------------
c.counters(*NEW_COUNTERS, review_note)
if not RUNNING:
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (ghi chú quyết định hoàn tiền của AD-59: `app/billing_models.py`, `app/billing_payments.py`, `migrations/apply.py`, "
           f"`migrations/billing/005_refund_note.sql`, `migrations/billing_contract.py`, `tests/test_billing_payments.py`, `tests/test_billing.py`, fingerprint runtime `{FP}`): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). "
           f"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {G0} đạt và {G1} bỏ qua, đều do các phép thử mới của ghi chú quyết định trong `tests/test_billing_payments.py`; lý do ghi ở trường 11 của phiếu AD-59 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = c.rows[c._line("| Kiểm thử |")]
    trust_text(kt)
    KHEAD = re.search(r"Mặc định (\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(lần đạt sàn gần nhất: lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, (sàn mới[^;]*); ", kt)
    assert KHEAD and (int(KHEAD.group(1)), int(KHEAD.group(2)), int(KHEAD.group(3)), int(KHEAD.group(4))) == tuple(OLDFLOOR) and KHEAD.group(7) == OLDHEAD7, KHEAD.groups() if KHEAD else None
    c.swap("| Kiểm thử |", KHEAD.group(0), f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, "
           f"sàn mới sau khi thêm các phép thử của ghi chú quyết định hoàn tiền của phần ba AD-59; lượt {KHEAD.group(5)} ngày {KHEAD.group(6)}, cây `{KHEAD.group(7)}`, {KHEAD.group(8)}; ")
fp = c.rows[c._line("| Fingerprint runtime |")]
c.swap("| Fingerprint runtime |", FPOLDHEAD.group(0), f"fingerprint mới nhất `{FP}` ghi ở lượt {APPEND} ngày {APPEND_DAY} sau khi thêm ghi chú của quyết định hoàn tiền của AD-59 (cột `decision_note` của `billing_refunds`, `CREATE OR REPLACE` của `billing_refund_step` và `refund_decide`, "
       + f"`refund_view` trả `decision_note`, sự kiện audit mang `note`: `migrations/billing/005_refund_note.sql`, `migrations/billing_contract.py`, `migrations/apply.py`, `app/billing_models.py`, `app/billing_payments.py`, `tests/test_billing.py`), {FPCOUNT} fingerprint trong tệp khóa; "
       + f"trước đó fingerprint `{FPOLDHEAD.group(1)}` ghi ở lượt {FPOLDHEAD.group(2)} ngày {FPOLDHEAD.group(3)} {FPOLDHEAD.group(4)}, {OLDFPCOUNT} fingerprint trong tệp khóa lúc đó; ")
lab_row = c.rows[c._line("| Lab |")]
LABOLD = ("dòng thanh toán ở mức 4 (migration `004_payments.sql` chạy lần đầu lúc 13:50 ngày 17/12/2026 trên bản sao nháp của lab (`amc_test_r122_scratch`), "
          "rồi áp lên lab ở lượt tập dượt trước khóa (14:10 ngày 17/12/2026, trên bản sao có bản ghi khóa riêng), nên lệnh migrate dưới khóa thấy hiện hành và không áp gì thêm; lab trả `billing_versions [1, 2, 3, 4]`)")
assert lab_row.count(LABOLD) == 1, lab_row.count(LABOLD)
c.swap("| Lab |", LABOLD, "dòng thanh toán ở mức 5 (migration `004_payments.sql` chạy lần đầu lúc 13:50 ngày 17/12/2026 trên bản sao nháp của lab (`amc_test_r122_scratch`), "
       "rồi áp lên lab ở lượt tập dượt trước khóa (14:10 ngày 17/12/2026, trên bản sao có bản ghi khóa riêng), nên lệnh migrate dưới khóa của lượt "
       f"{c.fact(run_of_004=values[0] - 1)['run_of_004']} thấy hiện hành và không áp gì thêm; {MIGRATED})")
# --- two repairs the full ledger read of this run asked for (both verified by command on the ledger of PREV before the lock) --------------
RISKROW = "| Docker Desktop bị «Reset to factory defaults»"
assert sum(r.startswith(RISKROW) for r in c.rows) == 1
c.swap(RISKROW, "3 lượt làm việc liên tiếp của lượt 122 kết thúc không có khóa vì cùng lỗi môi trường", "3 lượt làm việc liên tiếp trước lượt 122 kết thúc không có khóa vì cùng lỗi môi trường")
KTROW = "| Kiểm thử |"
assert c.rows[c._line(KTROW)].count("nay ở lưu trữ phần E).") == 1
c.swap(KTROW, "nay ở lưu trữ phần E).", "nay ở lưu trữ phần E.")
REPAIRS = c.fact(reader_repairs=["the risk row of section 11: the three lockless arrivals came before run 122, not of it", "«Kiểm thử»: one closing parenthesis too many"])

# --- «Hạng mục đang làm», «Việc kế», «Kế tiếp», the checkpoint ----------------------------------------------------------------------------
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
HD_CODE_TAIL = "nhắc nợ `past_due` rồi `unpaid`; mục tiêu SQLite 38 đạt 43 bỏ qua, PostgreSQL lab 81 đạt; ruff đạt; fingerprint runtime `e7000ae9da77`). "
assert hd.count(HD_CODE_TAIL) == 1, hd.count(HD_CODE_TAIL)
c.swap(HD, HD_CODE_TAIL, HD_CODE_TAIL + f"Ghi chú của quyết định hoàn tiền ở `{CODE}` từ lượt {AT} ngày {WDAY} (migration `005_refund_note.sql` nâng dòng thanh toán lên `[1, 2, 3, 4, 5]`, cột `decision_note` giữ ghi chú của bước quyết định; SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}`). ")
AMEND_TAIL = "trường 8, trường 11 ở lượt 17:31 ngày 17/12/2026 (trang phần ba; commit phiếu `bcc207a`). "
assert hd.count(AMEND_TAIL) == 1, hd.count(AMEND_TAIL)
c.swap(HD, AMEND_TAIL, "trường 8, trường 11 ở lượt 17:31 ngày 17/12/2026 (trang phần ba; commit phiếu `bcc207a`), "
       f"trường 8, trường 9, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (ghi chú quyết định hoàn tiền; commit phiếu `{SHEET}`). ")
HD_PLAN = re.search(r"Việc kế: lượt 124 đo đột biến nhánh `except` của các đường của phần ba rồi chốt hành trình nghiệm thu cố định của phần ba \(và hành trình còn thiếu của phần hai\) vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS\.md`; review quản trị lần thứ 16 và lần rà 32 lần thứ tư mở ở đầu lượt 131\. ", hd)
assert HD_PLAN, "the plan sentence of «Hạng mục đang làm» moved"
c.swap(HD, HD_PLAN.group(0), f"Việc kế: lượt {NEXT} đo đột biến nhánh `except` của các đường của phần ba — nay đo trên đường `decide_refund` đã đổi — rồi chốt hành trình nghiệm thu cố định của phần ba (và hành trình còn thiếu của phần hai) vào trường 10 và lưu trữ phần B, "
                            f"rồi tài liệu `docs/BILLING-OPERATIONS.md`; review quản trị lần thứ 16 và lần rà 32 lần thứ tư mở ở đầu lượt {NEXT_R32}. ")
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
VK_AMEND = "bổ sung trang phần ba ở lượt 17:31 ngày 17/12/2026; hành trình nghiệm thu cố định của phần hai chốt"
assert vk.count(VK_AMEND) == 1, vk.count(VK_AMEND)
c.swap(VK, VK_AMEND, f"bổ sung trang phần ba ở lượt 17:31 ngày 17/12/2026, bổ sung ghi chú quyết định hoàn tiền ở lượt {SHEET_AT} ngày {SHEET_DAY}; hành trình nghiệm thu cố định của phần hai chốt")
VK_PLAN = re.search(r"Việc kế: lượt 124 lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần ba và chốt hành trình nghiệm thu cố định của phần ba vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS\.md` \(trang phần ba ở `c4b02db` từ lượt 17:46 ngày 17/12/2026: ", vk)
assert VK_PLAN, "the plan sentence of «Việc kế» moved"
c.swap(VK, VK_PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần ba — nay đo trên đường `decide_refund` đã đổi — rồi chốt hành trình nghiệm thu cố định của phần ba (cùng hành trình còn thiếu của phần hai) vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS.md` "
                            f"(ghi chú của quyết định hoàn tiền ở `{CODE}` từ lượt {AT} ngày {WDAY}: migration `005_refund_note.sql` `[1, 2, 3, 4, 5]`; trang phần ba ở `c4b02db` từ lượt 17:46 ngày 17/12/2026: ")
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): ghi chú của quyết định hoàn tiền của AD-59 (`{CODE}`): migration `005_refund_note.sql` `[1, 2, 3, 4, 5]`, cột `decision_note`, `refund_view` trả `decision_note`, sự kiện audit mang `note` "
       f"(mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt), ruff đạt, fingerprint `{FP}`"
       + (f", sàn mới {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua)" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 124 lấy khóa bằng mã `AD-59` \(đang IN_PROGRESS; .*?rồi tài liệu `docs/BILLING-OPERATIONS\.md` \(đọc trường 6 và trường 13 của phiếu cho câu chữ\);", cp)
RUN123ROW = re.search(r"Lượt 123 bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang, và vẽ trang phần ba ở `c4b02db` \([^)]*\)\. ", cp)
LICHCP = re.search(r"Lịch: ứng dụng báo `enabled` (\d), `active` ở đầu lượt 122 và lượt 123 \(lượt thứ hai liên tiếp\), trước đó `paused` ở đầu lượt 121", cp)
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEG1 = "(trường 8: các đường của phần ba; trường 10 và trường 15: việc của lượt 124)"
BEG2 = "phần ba có mã ở `c054c7b`, trang phần ba ở `c4b02db`: `app/static/` (trang phần ba), `tests/browser_billing.py`, `tests/test_billing_payments.py`"
assert PRIO and RUN123ROW and LICHCP and cp.count(AUTOCHECK) == 1 and cp.count(BEG1) == 1 and cp.count(BEG2) == 1, (bool(PRIO), bool(RUN123ROW), bool(LICHCP), cp.count(AUTOCHECK), cp.count(BEG1), cp.count(BEG2))
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
PRIO_NEW = (f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến ở `9e40027`; "
            f"phần ba có mã ở `c054c7b`, trang phần ba ở `c4b02db` từ lượt 17:46 ngày 17/12/2026 («Thanh toán giả định», «Hoàn tiền», «Nhắc nợ», hành trình Chromium thứ tư; không fingerprint mới vì tệp tĩnh và phép thử nằm ngoài fingerprint); "
            f"ghi chú của quyết định hoàn tiền ở `{CODE}` từ lượt {AT} ngày {WDAY} (migration `005_refund_note.sql` `[1, 2, 3, 4, 5]`, fingerprint số {FPCOUNT})) "
            f"và đo đột biến nhánh `except` của các đường của phần ba — nay đo trên đường `decide_refund` đã đổi — rồi chốt hành trình nghiệm thu cố định của phần ba vào trường 10 và lưu trữ phần B (cùng hành trình còn thiếu của phần hai), "
            f"rồi tài liệu `docs/BILLING-OPERATIONS.md` (đọc trường 6 và trường 13 của phiếu cho câu chữ); một lượt trang kế cho trang hiện ghi chú của quyết định («từ chối phải có ghi chú» chờ chủ dự án)"
            + (RUNNING_NOTE if RUNNING else "") + ";")
RUN124NEW = (f"Lượt {RUN} bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã, và viết ghi chú của quyết định hoàn tiền ở `{CODE}` (cột `decision_note` của `billing_refunds`, migration `005_refund_note.sql` `[1, 2, 3, 4, 5]`, "
             f"fingerprint số {FPCOUNT}; migrate áp `005` lên lab). ")
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), PRIO_NEW),
        (RUN123ROW.group(0), RUN124NEW + RUN123ROW.group(0)),
        (LICHCP.group(0), f"Lịch: ứng dụng báo `enabled` {LICHCP.group(1)}, `active` ở đầu lượt {values[0]} và lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp), trước đó `paused` ở đầu lượt 121"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        ("của thanh toán ở mức 4", "của thanh toán ở mức 5"),  # the migrate of this run brings the billing line of the lab to version 5
        (BEG1, f"(trường 8: các đường của phần ba và ghi chú của quyết định hoàn tiền; trường 10 và trường 15: việc của lượt {NEXT})"),
        (BEG2, f"phần ba có mã ở `c054c7b`, trang phần ba ở `c4b02db`: `app/static/` (trang phần ba), `tests/browser_billing.py`, `tests/test_billing_payments.py`, ghi chú của quyết định hoàn tiền ở `{CODE}`: `migrations/billing/005_refund_note.sql`")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"
assert RUN124NEW in CPNEW and CPNEW.index(RUN124NEW) < CPNEW.index(RUN123ROW.group(0)), "the run-124 sentence stands before the run-123 sentence"
assert f"Lần review 8 kế (lần thứ 16) ở đầu lượt {NEXT_R32}" in CPNEW and f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW
assert f"lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}" in CPNEW

# --- «Lượt trước» (carries the open «Chỉ báo, chưa sửa» list of run 123 with counts re-read by command) -------------------------------------
NEW_VK, NEW_HD = c.rows[c._line(VK)], c.rows[c._line(HD)]
OLDLP = c.rows[c._line("| Lượt trước |")]
JRED = sum("4 hành trình đạt dưới khóa (4 đạt" in a for a in c.arows)  # the redundancy of the journal row of run 123, reported by the reader (a committed archive row)
assert JRED >= 1
c.trusted.add("4")  # the digit stands in the quoted archive row: the count the journal row of run 123 gives twice
trust_text(OLDLP)  # the numbers of the row being replaced
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
PGRUNM = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", OLDLP)
assert PGRUNM, "the carried report about the full PostgreSQL suite is not where it was"
DUP = c.fact(dup_ad070809=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("09:45 ngày 13/12/2026", "11:07 ngày 13/12/2026", "14:04 ngày 13/12/2026")],
             dup_ad575860=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")],
             dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), dup_sqlite=NEW_HD.count("mục tiêu SQLite"),
             pg_sentence=sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")), pg_rerun_run=PGRUNM.group(1),
             f6_pages=ROW6.count("Trang `#/billing`"))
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
assert BAD["blocker_bad"] >= 2 and BAD["blocker_head_pos"] == 2, BAD
assert all(n == 2 for n in DUP["dup_ad070809"] + DUP["dup_ad575860"]) and DUP["dup_stage"] == 2, DUP
assert DUP["dup_sqlite"] == 1 and DUP["pg_sentence"] == 1 and DUP["f6_pages"] == 2, DUP
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Ghi chú của quyết định hoàn tiền của AD-59 (`{CODE}`): phiếu bổ sung trường 8, trường 9, trường 11 trước khi viết mã ({SHEET_AT} ngày {SHEET_DAY}); "
          f"migration `005_refund_note.sql` (cột `decision_note` varchar(160) NOT NULL DEFAULT ''; `CREATE OR REPLACE` của `billing_refund_step` — ghi chú cố định khi yêu cầu không còn «đã yêu cầu» — và của `refund_decide` — ghi `decision_note=p_note`; dòng thanh toán `[1, 2, 3, 4, 5]`), "
          f"`refund_view` trả `decision_note`, sự kiện audit `billing.refund_decided` mang `note`, ảnh SQLite trong `GUARDS`; không bắt buộc như trước; trang chưa đổi. "
          f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa) rồi lệnh migrate: {MIGRATED}. "
          f"Lượt này đổi thứ tự so với bàn giao của lượt 123 (sửa ghi chú trước khi đo đột biến; dòng quyết định ở lưu trữ phần B). "
          f"Hai tác tử của lần chuẩn bị đầu (đọc sổ trọn, viết mã) dừng vì hết hạn mức sử dụng của mô hình lúc {DIED.group(1)} (đặt lại {DIED.group(2)}), không có tổng token để ghi; bản đọc trọn sổ của lượt {RUN} do một tác tử đọc khác làm sau khi đặt lại hạn mức, trước khi lấy khóa ({READ_TEXT}); không có yêu cầu dừng nào của chủ dự án trong sổ. "
          f"Mã do phiên chính viết trên bản sao với phép thử trước: đỏ trên mã cũ ({REDV.group(1)} lỗi `KeyError: 'decision_note'`), phép thử ảnh SQLite đỏ trên ảnh cũ («assert not blocked») rồi xanh; "
          f"trên hai bản sao nháp của cơ sở dữ liệu lab: mã phiên bản 5 bị từ chối trên lab còn ở `[1, 2, 3, 4]` ({SCV4.group(2)} lỗi cổng khởi động), bản nháp đầu của `005` bị đường phát hành từ chối («function result type must be specified» — mất `RETURNS trigger`, giao dịch cuộn lại), sửa trước khóa; "
          f"phép đối chứng đỏ (hàm kích hoạt của 004 còn lại) cho {CTRL2.group(1)} lỗi {CTRL2.group(2)} đạt, đúng ở «record step + a change of the note» — số của bản sao nháp, không phải số đo dưới khóa. "
          + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — các phép thử mới của ghi chú thêm {DELTA} phép thử. " if not RUNNING else
             f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
          + "Giới hạn bằng chứng: trang chưa hiện ghi chú của quyết định; bộ PostgreSQL đầy đủ chưa chạy lại trên lab; các số của bản sao nháp và của tập dượt trên bản sao mã là số tập dượt, không phải số đo dưới khóa; «từ chối phải có ghi chú» vẫn mở. "
          f"Chỉ báo, chưa sửa (số đếm lại bằng lệnh ở lượt này): câu đóng của AD-07, AD-08 và AD-09 ({', '.join(str(n) for n in DUP['dup_ad070809'])} chỗ), của AD-57, AD-58 và AD-60 ({', '.join(str(n) for n in DUP['dup_ad575860'])} chỗ) và việc kết thúc giai đoạn bốn module ({DUP['dup_stage']} chỗ) đều đứng trong «Việc kế» hai lần; "
          f"câu «{PGTEXT}» ({DUP['pg_sentence']} chỗ) chưa nói đến lần chạy lại ở lượt {DUP['pg_rerun_run']} khi đóng AD-60; trường 6 của phiếu AD-59 có câu trang cho phần một và phần ba ({DUP['f6_pages']} chỗ) nhưng chưa có cho phần hai; "
          f"{words(BAD['blocker_bad'])} dòng của bảng blocker ở mục 11 có {BAD['blocker_cells']} ô cho {BCOLS} cột; cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» ({DUP['dup_sqlite']} chỗ, câu chữ). "
          f"Sửa trong lượt này nhờ bản đọc trọn sổ: dòng rủi ro ở mục 11 gọi ba lượt không có khóa là «của lượt 122» (thực tế là ba lượt trước lượt 122), dòng «Kiểm thử» có một dấu ngoặc đóng thừa. "
          + (f"Bản đọc vẫn báo, chưa sửa: dòng nhật ký của lượt 123 nói «4 hành trình đạt dưới khóa (4 đạt, …)», cùng một số hai lần trong một cụm (dòng đã commit của lưu trữ). " if JRED else "")
          + f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại). |")
LESSON_TEXT = ("Một migration ghép từ văn bản của migration trước phải giữ nguyên phần đầu của hàm (kiểu trả về) — bản nháp đầu của lượt 124 làm rơi `RETURNS trigger` và chỉ bị bắt khi chạy chính đường phát hành migration trên một bản sao nháp của lab; "
               "và mỗi dòng mới của một trigger PostgreSQL cần ảnh SQLite trong `GUARDS` như trường 9 của phiếu yêu cầu. Lượt 124.")
c.lesson(LESSON_TEXT)
FACTS = {"run": RUN, "label": PREFIX, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": "the note of a refund decision (migration 005_refund_note.sql to versions [1, 2, 3, 4, 5]; one fingerprint record BEFORE the migrate, which APPLIES 005 on the real lab; the sheet amended before the code; the order changed against the run-123 handoff, a decision row in part B)",
         "mode": MODE, "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(FILES), "files_count": len(FILES),
         "sheet": {"at": SHEET_AT, "day": SHEET_DAY, "amend11": AMEND11, "note_budget": NOTE_BUDGET, "amend8": BEFORE_LEN["8"] - RUN_BEFORE["8"], "amend9": BEFORE_LEN["9"] - RUN_BEFORE["9"]},
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": tb},
         "code": {"versions": [1, 2, 3, 4, 5], "sql_new_lines": SQLNEW[0], "funcs_payments": FUNCS_PAY},
         "tests": {"sqlite": [SV["passed"], SV["skipped"]], "lab": [LV["passed"]], "sqlite_seconds": SV["seconds"], "lab_seconds": LV["seconds"]},
         "fingerprint": {"fp": FP, "full": FPFULL, "count": FPCOUNT, "old_count": OLDFPCOUNT, "python": PYVER, "appended": APPEND, "append_day": APPEND_DAY, "draft": False, "clone_fp": CLONEFP},
         "next_run": NEXT, "next_r32": NEXT_R32, "ordinal_after": ORD_AFTER,
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10),
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"],
                      "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR, "old_head": OLDHEAD7,
                      "delta_collected": DELTA, "delta_passed": G0, "delta_skipped": G1} if not RUNNING else
                     {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 125 records the result before any other code"}),
         "lab": {"version_after_migrate": LABVERLINE, "migrated": MIGRATED},
         "prep": {"red": [int(REDV.group(1)), int(REDV.group(2))], "mirror_red": int(MIRV.group(1)), "v4_errors": int(SCV4.group(2)),
                  "scratch_arm": [int(SCARM.group(1)), SCARM.group(2)], "ctrl_trigger": int(CTRL1.group(1)), "ctrl_new": [int(CTRL2.group(1)), int(CTRL2.group(2))],
                  "collect_before": int(COLL_B.group(1)), "collect_after": int(COLL_A.group(1)),
                  "reh1": [int(REH1.group(1)), int(REH1.group(2)), int(REH1.group(3)), int(REH1.group(4))],
                  "reh2": [int(REH2.group(1)), int(REH2.group(2)), int(REH2.group(3))], "clone_fp": CLONEFP,
                  "died_at": DIED.group(1), "reset_at": DIED.group(2), "agents_died": 2, "totalTokens": None},
         "lesson": LESSON_TEXT, "carried_reports": DUP, "blocker": BAD, "reader": READ, "reader_repairs": REPAIRS}
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items), DONE)
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
