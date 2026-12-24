"""Run 131 (AD-61b, item AD-61): the closing script. THREE blocks in ONE run, in this order: (1) management review 8
no. 16 at the head of the run — its text comes from the texts file of the main session (W/tmp/r131-texts.json) filled by
r131_review_text.py into W/tmp/r131-review-filled.json (every number of that text registered as a fact here), inserted
at the top of archive part A above review 15; (2) the fourth ra 32 — ONE paragraph in ledger section 9 right after the
third ra-32 block (the precedent of run 99, no standalone archive block), both section-0 counters reset, the «Lịch»
review/ra-32 clauses move to 139 / 163 (derived 131+8 and 131+32 by script), the «Milestone» review list drops its
oldest entry and gains 16, the «Việc kế» review clause and the two checkpoint sentences move to the next ones; (3) part
one of AD-61 — a tests-and-mutations run when the item commit stands on 88b5a33 (the three test files of the freeze
marker, ruff, targeted tests on SQLite, the lab arm, the driver q131_mutate.py, a new floor because the new tests are
collected, three matrix rows citing the item commit): the head of «Sàn test» and «Kiểm thử» moves to the item commit and
one measurement row of part D records the mutations and the floor. WITHOUT the item commit: no lab log, no mutation
log, no new floor, no matrix rows — the floor rows stay as they are and every text says part one moves to run 132.
The shape is read from Git, never a flag. Counted repairs of this run's full read (each an asserted swap with the old
span printed): the «Lịch» parenthetical of the 1755-minute gap names the loop stop explicitly; the checkpoint's
«bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại» sentence is corrected to the run-128 rerun. The two end labels of
the run-128 measurement (archive part D 05:59 for both branches, ledger 05:47 for the PostgreSQL branch alone) were checked
by command and are both right: no erratum row (the reader's suspicion a was retracted at 13:09).
Lock-phase order: `r131.py <repo> <W> --facts` FIRST (measures everything the texts may quote and writes
W/tmp/r131-closing-facts.json — the {c.PATH} namespace of the filler — plus W/tmp/r131-texts-for-fill.json, the texts of
the main session with the variant of THIS shape under the plain keys), then `r131_review_text.py <texts> <r facts>
<a facts> <out> <W> <closing facts>`, then `r131.py <repo> <W> [--dry]` for the documents. Every number is read by
command from Git, the logs of the label, the two review JSONs, the mutation log, the default-suite log, the labels of
the previous run and the ledger rows. Usage: r131.py <repo> <W> [--dry | --facts]"""
import json
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
FACTS_ONLY = "--facts" in sys.argv[3:]
REHEARSAL = os.environ.get("REHEARSAL") == "1"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREV, ITEM, LABEL, RUN = "88b5a33", "AD-61", "AD-61b", 131
FP = "8102935b98cf"            # the fingerprint this run must KEEP (tests only: nothing under app/, migrations/, catalog/)
FPCOUNT = 223                  # the record this run must KEEP (no append, no migrate)
OLDFLOOR = [1319, 798, 521, 43]
OLDHEAD7 = "b850d68"
NEXT_REVIEW_RUN, NEXT_R32 = RUN + 8, RUN + 32  # 139 and 163, derived by script (the brief's arithmetic, never typed)
REVIEW_EVERY, RA_EVERY = 8, 32
FILES3 = ["tests/test_commercial.py", "tests/test_influence.py", "tests/test_support_desk.py"]
TT = W / "tmp"
E61 = W / "evidence" / "AD-61"
c = Closing(repo, W, DRY, "r131")
AT0 = c.clock()["at"]
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]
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


def cells(row):
    """The cells of a table row, code spans first removed (a cell of these documents never holds a pipe itself)."""
    return len(re.sub(r"`[^`]*`", "", row).strip().strip("|").split("|"))


def stamp_of(day, hhmmss):
    y, m, d = map(int, day.split("-"))
    return datetime(y, m, d, *map(int, hhmmss.split(":")))


def register_shape_numbers(*lines):
    """The numbers the texts carry as IDENTIFIER shapes (SAA-05, G-9, «lần thứ 12») are constants of the ledger:
    register them so the lint accepts them (a shape match alone is not a fact for _check)."""
    extra = {}
    for line in lines:
        for m in NUMBER.finditer(line):
            value = m.group(0).replace(" ", "")
            around = line[max(0, m.start() - 24):m.end() + 12]
            if re.search(r"(?:SAA|AGY|MKT|WF|XD|SOW)-\d+|G-\d+|lần thứ \d+", around):
                extra[f"shape_{value}_{len(extra)}"] = value
    c.fact(**extra)


# =================================================================== MEASUREMENT (both invocations) ===================================
# --- the shape: read from Git, never a flag --------------------------------------------------------------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
HAS_ITEM = len(hist) == 1 and git(repo, "log", "-1", "--format=%s", hist[0]).startswith("AD-61 part one tests:")
assert HAS_ITEM or (len(hist) == 0 and git(repo, "rev-parse", "--short", "HEAD").strip() == PREV), hist
if HAS_ITEM:
    CODEFULL = hist[0]
    CODE = CODEFULL[:7]
    assert sorted(git(repo, "show", "--name-only", "--format=", CODEFULL).split()) == sorted(FILES3), \
        "the item commit must carry exactly the three test files"
    assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == git(repo, "rev-parse", PREV).strip()
SHAPE = c.fact(shape="item" if HAS_ITEM else "no-item", has_item=HAS_ITEM)["shape"]
H = c.head()
assert H["backup"] == PREV, H  # the backup is the previous run's HEAD until this run releases
assert H["head"] == (CODE if HAS_ITEM else PREV), H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.fact(prev=PREV, prev_full=git(repo, "rev-parse", PREV).strip(), head_full=git(repo, "rev-parse", "HEAD").strip(),
       next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32, review_every=REVIEW_EVERY, ra_every=RA_EVERY,
       fp=FP, fpcount=FPCOUNT, old_floor=OLDFLOOR, old_head=OLDHEAD7, files_item=FILES3,
       words_run=words(RUN), words_129=words(129), words_next=words(NEXT_REVIEW_RUN))
assert words(RUN) == "một trăm ba mươi mốt" and words(129) == "một trăm hai mươi chín" and words(NEXT_REVIEW_RUN) == "một trăm ba mươi chín"

# --- the lock, the release of run 130, the gap, the model, the automation, the fingerprint ----------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{LABEL}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-61"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-61a-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=int((stamp_of(LOCKFULL.group(2), LOCKFULL.group(3)) - stamp_of(LOCKDAY, PREV_RELEASE)).total_seconds() // 60))["gap"]
assert 0 <= GAP <= 600, GAP
CALLS = c.model_calls(f"{LABEL}-model-before.txt", f"{LABEL}-model-after.txt")["calls"]
assert CALLS["before"] == CALLS["after"] == 0, CALLS
APPF = c.automation(f"{LABEL}-automation.log")
EN, STATUS = APPF["app"]["enabled"], APPF["app"]["status"]
AUTOSTAT = (W / "logs" / f"{LABEL}-automation.log").stat()
CHECKED = APPF["app"]["checked"]
CHECKED_DAY = c.fact(checked_day=datetime.fromtimestamp(AUTOSTAT.st_mtime).strftime("%d/%m/%Y"))["checked_day"]
HEADCHK = c.log(f"{LABEL}-fpcheck-head.out")
assert "RESULT: APPROVED" in HEADCHK and "REFUSED" not in HEADCHK and "APPROVABLE" not in HEADCHK, HEADCHK[-200:]
assert FP in HEADCHK, HEADCHK[-200:]
assert not list((W / "logs").glob(f"{LABEL}-fp-append*")), "this run records NO fingerprint: no append log may exist"
assert not (W / "logs" / f"{LABEL}-lab-migrate.log").exists(), "NO migrate in this run"
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
assert len(KEYS) == FPCOUNT and KEYS[-1].startswith(FP), (len(KEYS), KEYS[-1][:12])
FPROW_BEFORE = c.rows[c._line("| Fingerprint runtime |")]
if HAS_ITEM:
    COMMITTED = c.log(f"{LABEL}-fp-committed.out")
    assert "RESULT: APPROVED" in COMMITTED and FP in COMMITTED and "REFUSED" not in COMMITTED, COMMITTED[-300:]

# --- the item phases: targeted tests, the lab arm, the driver, the default suite (all read from the logs of the label) ------------------
SV_P = SV_S = LV_P = KILLED = TOTALM = GREEN = TOTALC = None
SVSEC = LVSEC = A = FLOOR = G0 = G1 = DELTA = SUITE_AT = SUITE_DAY = MUTLOG = None
if HAS_ITEM:
    SQL = c.log(f"{LABEL}-sqlite-1.log")
    assert SQL.split("\n")[0].startswith(f"tree {PREV}+items uncommitted=3 | AD-61 part one tests, targeted tests on SQLite, AMC_TEST_PG unset, started "), SQL.split("\n")[0]
    assert "pytest exit=0" in SQL
    SVLINE = next(p for p in reversed(SQL.split("\n")) if re.search(r"\d+ passed", p))
    SVSEC = re.search(r"in ([\d.]+)s", SVLINE).group(1)
    SVM = re.search(r"^(\d+) passed, (\d+) skipped", SVLINE, re.M)
    SV_P, SV_S = int(SVM.group(1)), int(SVM.group(2))
    c.fact(sqlite=[SV_P, SV_S], sqlite_seconds=SVSEC.replace(".", ","))
    assert "All checks passed!" in c.log(f"{LABEL}-ruff.log"), "ruff"
    TREEEQ = (W / "logs" / f"{LABEL}-tree-equal.txt")
    assert TREEEQ.exists() and TREEEQ.read_text(encoding="utf-8").strip() == git(repo, "rev-parse", "HEAD^{tree}").strip(), \
        "the item commit must hold exactly the tree of the clone commit named by the freeze marker"
    LAB = c.log(f"{LABEL}-lab-1.log")
    assert LAB.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | AD-61 part one tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), LAB.split("\n")[0]
    assert "pytest exit=0" in LAB
    LVLINE = next(p for p in reversed(LAB.split("\n")) if re.search(r"\d+ passed", p))
    LV_P = int(re.search(r"^(\d+) passed", LVLINE, re.M).group(1))
    LVSEC = re.search(r"in ([\d.]+)s", LVLINE).group(1)
    assert LV_P == SV_P + SV_S, (LV_P, SV_P, SV_S)  # the lab arm runs what SQLite skips
    c.fact(lab=[LV_P], lab_seconds=LVSEC.replace(".", ","))
    MUTLOGS = sorted((W / "logs").glob(f"{LABEL}-mut-lab-*.log"), key=lambda p: p.stat().st_mtime)
    assert MUTLOGS, "the lab mutation log of this run is missing"
    MUTLOG = MUTLOGS[-1].name
    MUTTXT = c.log(MUTLOG)
    c.fact(mut_log=MUTLOG, mut_log_path=f"$W/logs/{MUTLOG}")
    assert MUTTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | mutations of part one of AD-61 on the lab (q131_mutate.py, scratch copies only), started "), MUTTXT.split("\n")[0]
    MUT_RESULT = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", MUTTXT)
    assert MUT_RESULT, MUTTXT[-300:]
    KILLED, TOTALM, GREEN, TOTALC = (int(MUT_RESULT.group(n)) for n in range(1, 5))
    assert (KILLED, TOTALM, GREEN, TOTALC) == (6, 6, 3, 3), MUT_RESULT.groups()
    MUTK = [ln for ln in MUTTXT.splitlines() if ln.startswith("mutation ") and re.search(r"\bKILLED\b", ln)]
    assert len(MUTK) == TOTALM, (len(MUTK), TOTALM, MUTK[:2])
    NAUTH = sum(1 for ln in MUTK if "author clause" in ln)
    NCLOCK = sum(1 for ln in MUTK if "overwrite" in ln)
    NGUARD = sum(1 for ln in MUTK if re.search(r"\bguard\b", ln))
    assert (NAUTH, NCLOCK, NGUARD) == (2, 2, 2), (NAUTH, NCLOCK, NGUARD, MUTK)
    assert re.search(r"^tree before the mutations: \[\] \| after: \[\]$", MUTTXT, re.M), "the mutations live in scratch copies: the tree stays clean"
    assert re.search(r"^exit=0$", MUTTXT, re.M), MUTTXT[-100:]
    LEFTM = re.search(r"(?:databases? left|left under amc_test_r131%?): (\d+)", MUTTXT)
    if LEFTM:
        assert int(LEFTM.group(1)) == 0, LEFTM.group(0)
    c.fact(killed=KILLED, total_mut=TOTALM, controls_green=GREEN, controls_total=TOTALC, driver="$W/tmp/q131_mutate.py",
           mut_author=NAUTH, mut_clock=NCLOCK, mut_guard=NGUARD,
           mut_forms="đột biến 1 và 2 bỏ mệnh đề tác giả của hai trigger con trỏ; 3 và 4 bỏ một lần ghi đè giờ của trigger sự cố mỗi đột biến; 5 và 6 tắt CẢ ĐIỀU KIỆN của bước con trỏ (dạng duy nhất cho nhảy tới bản không tồn tại)")
    DEFLOG = f"{LABEL}-default-1.log"
    DEFTXT = c.log(DEFLOG)
    assert DEFTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), DEFTXT.split("\n")[0]
    A = c.pytest_log(DEFLOG, tree=CODE)["pytest"]
    assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"] and "xfail" not in A["line"] and "xpass" not in A["line"], A  # «0 xfail» is typed below: measure it
    FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
    assert FLOOR[0] == FLOOR[1] + FLOOR[2], (FLOOR, A["line"])
    DEFSTAT = (W / "logs" / DEFLOG).stat()
    SUITE_AT = c.fact(suite_at=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%H:%M"))["suite_at"]
    SUITE_DAY = c.fact(suite_day=datetime.fromtimestamp(DEFSTAT.st_mtime).strftime("%d/%m/%Y"))["suite_day"]
    assert DEFSTAT.st_mtime >= stamp_of(LOCKDAY, LOCKFULL.group(3)).timestamp(), "the default suite ended after the lock was taken"
    c.fact(default_seconds=A["seconds"].replace(".", ","))
    assert FLOOR != OLDFLOOR and FLOOR[3] == OLDFLOOR[3], (FLOOR, OLDFLOOR)  # the floor MOVES (new tests), subtests stay
    G0, G1 = FLOOR[1] - OLDFLOOR[1], FLOOR[2] - OLDFLOOR[2]
    DELTA = c.fact(delta_collected=FLOOR[0] - OLDFLOOR[0], delta_passed=G0, delta_skipped=G1)["delta_collected"]
    assert DELTA == G0 + G1 and DELTA >= 1, (DELTA, G0, G1)
    NEWFN = c.fact(new_functions=len(re.findall(r"^\+\s*(?:async )?def test_", git(repo, "show", "--format=", "--unified=0", CODEFULL), re.M)))["new_functions"]
    assert NEWFN == G0 == G1, (NEWFN, G0, G1)  # one new test function per newly passed SQLite item and per newly skipped lab item (the two-branch pattern of field 11)
    MROWS_FILE = TT / "r131-matrix-row.txt"
    assert MROWS_FILE.exists(), "the matrix rows of the tests agent are missing"
    MATRIX_ROWS = [ln for ln in MROWS_FILE.read_text(encoding="utf-8").splitlines() if ln.startswith("| ")]
    assert len(MATRIX_ROWS) == 3 and all("{COMMIT}" in ln for ln in MATRIX_ROWS), len(MATRIX_ROWS)

# --- the full read of this run: coverage from the reader's report, usage from the roles JSON --------------------------------------------
READTXT = (TT / "agent-131-read.txt").read_text(encoding="utf-8")
READL = re.search(r"LINES READ: (\d+) of (\d+)", READTXT)
assert READL and READL.group(1) == READL.group(2), READL and READL.groups()
assert "No owner request to stop, pause or not do something was found anywhere" in READTXT, "the reader does not state the stop-request state"
PREV_LED_TXT = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
PREV_LED = PREV_LED_TXT.split("\n")
PREV_LED_NL = len(PREV_LED_TXT.rstrip("\n").split("\n"))
assert int(READL.group(1)) == PREV_LED_NL, (READL.group(1), PREV_LED_NL)  # the reader read the ledger of PREV, every line
USAGE = json.loads((TT / "r131m-usage-agents.json").read_text(encoding="utf-8"))
AG = {}
for role in ("reader", "tests", "review", "records"):
    m = USAGE[role]
    pr = m.get("per_request")
    tokens = pr["tokens"] if pr else m["meta_total_tokens"]
    uses = m.get("tool_uses")
    requests = pr["requests"] if pr else None
    AG[role] = c.fact(**{f"ag_{role}_tokens": tokens, f"ag_{role}_tools": uses, f"ag_{role}_requests": requests})
    assert tokens is not None, role


def use_text(role):
    t = f"{AG[role]['ag_' + role + '_tokens']} token"
    if AG[role]["ag_" + role + "_tools"] is not None:
        t += f", {AG[role]['ag_' + role + '_tools']} lần dùng công cụ"
    if AG[role]["ag_" + role + "_requests"] is not None:
        t += f", {AG[role]['ag_' + role + '_requests']} lần gọi mô hình"
    return t


READ_LINES = int(READL.group(1))
READ_TEXT = f"Sổ đọc trọn bởi một tác tử chỉ đọc ({READ_LINES} dòng; {use_text('reader')}); không có yêu cầu dừng nào của chủ dự án trong sổ"

# --- counters, tally, items, the schedule ordinal ---------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [130, 128, 2, 45, 7, 31], values
assert RUN == values[0] + 1 and NEXT_REVIEW_RUN == RUN + REVIEW_EVERY and NEXT_R32 == RUN + RA_EVERY
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, 0, 0]
NEW_NOTE = None  # written in the document part, from the stamp the review text itself carries
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tb = {}
for r in items:
    tb[r.rstrip().split("|")[-2].strip()] = tb.get(r.rstrip().split("|")[-2].strip(), 0) + 1
DONE = tb["DONE"]
assert (len(items), DONE, tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"]) == (62, 26, 32, 1, 3), (len(items), tb)
c.items(len(items), DONE)
NEXT = c.fact(next_run=RUN + 1)["next_run"]
lich0 = c.rows[c._line("| Lịch |")]
ACTIVE0 = re.search(r"lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich0)
ORD_BEFORE = words_to_number(ACTIVE0.group(1))
ORD_AFTER = c.fact(ordinal_after=ORD_BEFORE + 1)["ordinal_after"]
CLONE_DIRS = c.fact(clone_dirs_tmp=len([p for p in TT.iterdir() if p.is_dir() and "clone" in p.name.lower()]))["clone_dirs_tmp"]

# --- the closing facts for the {c.PATH} namespace of the filler, and the texts of THIS shape under the plain keys ------------------------
CF = {"this_run": RUN, "next_run": NEXT, "enabled": EN, "active_streak": words(ORD_AFTER), "gap_before": GAP,
      "prev_release": PREV_RELEASE, "clone_dirs_tmp": CLONE_DIRS, "lines_read": READ_LINES,
      "reader_tokens": AG["reader"]["ag_reader_tokens"], "reader_tool_uses": AG["reader"]["ag_reader_tools"],
      "fingerprint_no": FPCOUNT, "agents_count": len(USAGE)}
if HAS_ITEM:
    CF.update({"item_commit": CODE, "item_files": len(FILES3), "new_tests": DELTA, "new_functions": NEWFN, "matrix_rows": len(MATRIX_ROWS),
               "kills": KILLED, "mutants": TOTALM, "mutants_author": NAUTH, "mutants_clock": NCLOCK, "mutants_guard": NGUARD,
               "controls": GREEN, "sqlite_passed": SV_P, "sqlite_skipped": SV_S, "sqlite_seconds": SVSEC.replace(".", ","),
               "lab_passed": LV_P, "lab_seconds": LVSEC.replace(".", ","),
               "floor_collected": FLOOR[0], "floor_passed": FLOOR[1], "floor_skipped": FLOOR[2], "floor_failed": 0,
               "floor_subtests": FLOOR[3], "floor_delta": DELTA, "floor_delta_passed": G0, "floor_delta_skipped": G1})
(TT / "r131-closing-facts.json").write_text(json.dumps(CF, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
TEXTS_RAW = json.loads((TT / "r131-texts.json").read_text(encoding="utf-8"))
if not HAS_ITEM:
    for plain, noitem in (("journal", "journal_noitem"), ("checkpoint_notes", "checkpoint_notes_noitem")):
        assert noitem in TEXTS_RAW, f"the texts file has no {noitem} for the no-item shape"
        TEXTS_RAW[plain] = TEXTS_RAW[noitem]
(TT / "r131-texts-for-fill.json").write_text(json.dumps(TEXTS_RAW, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"facts of run {RUN} measured ({'item' if HAS_ITEM else 'no-item'} shape): closing facts at {TT / 'r131-closing-facts.json'}, "
      f"selected texts at {TT / 'r131-texts-for-fill.json'} — now run r131_review_text.py, then r131.py again for the documents")
if FACTS_ONLY:
    sys.exit(0)

# =================================================================== THE DOCUMENTS (second invocation) =================================
if not (TT / "r131-review-filled.json").exists():
    sys.exit("r131-review-filled.json is missing: run `r131.py --facts` first, then r131_review_text.py, then r131.py again")
FILLED = json.loads((TT / "r131-review-filled.json").read_text(encoding="utf-8"))
for name, value in FILLED["numbers"].items():
    c.fact(**{("num_" + name.replace(".", "_").replace("[", "_").replace("]", "_").replace("-", "_")): value})
for facts_name in ("review16-facts.json", "ra32-4-facts.json"):
    facts = json.loads((E61 / facts_name).read_text(encoding="utf-8"))
    flat = {}

    def walk(d, p=""):
        for k, v in d.items():
            key = f"{p}.{k}" if p else k
            if isinstance(v, dict):
                walk(v, key)
            else:
                flat[f"facts_{key}"] = v
    walk(facts)
    c.fact(**{("f_" + re.sub(r"[^A-Za-z0-9_]", "_", k)): v for k, v in flat.items()})
for name, value in CF.items():
    c.fact(**{("cf_" + name): value})

# --- the review of the head of the run (12 lines) ---------------------------------------------------------------------------------------
REVIEW = FILLED["review_lines"]
assert len(REVIEW) == 12, len(REVIEW)  # heading, «Phạm vi», ten numbered paragraphs
assert REVIEW[0].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 16)"), REVIEW[0][:120]
assert REVIEW[1].startswith("Phạm vi:") and "Chiến lược đã ghi ở lần rà 32 lần thứ tư (cùng lượt này, ở mục 9)." in REVIEW[1]
MAT = re.search(r"\(lần thứ (\d+)\) · viết lúc (\d\d:\d\d) ngày (\d\d)/(\d\d)/(\d{4}) ở đầu lượt (\d+)", REVIEW[0])
assert MAT and MAT.group(1) == "16" and MAT.group(6) == str(RUN), MAT and MAT.groups()
AT = MAT.group(2)  # the «viết lúc» stamp the review text itself carries; the closing uses it everywhere
DAY = c.fact(day=f"{MAT.group(3)}/{MAT.group(4)}/{MAT.group(5)}")["day"]
c.fact(at=AT)
assert DAY == WDAY, (DAY, WDAY)
register_shape_numbers(*REVIEW, FILLED["ra32_4"], FILLED["journal"], FILLED["checkpoint_notes"])
c.review(REVIEW)  # the top of archive part A, above review 15, blank line after
assert next(line for line in c.arows if line.startswith("**Review quản trị")).startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 16)")

# --- the fourth ra 32: ONE paragraph in section 9, right after the third ra-32 block (the precedent of run 99) --------------------------
BLOCK = FILLED["ra32_4"]
assert sum(1 for r in c.rows if r.startswith("**Rà 32 (lần thứ ba")) == 1, "the third ra-32 block moved"
c.after("**Rà 32 (lần thứ ba", ["", BLOCK])
order = [r[:30] for r in c.rows if r.startswith("**Rà 32")]
assert len(order) == 4 and order[0].startswith("**Rà 32 (ghi ở lượt ") and order[1].startswith("**Rà 32 (lần thứ hai") \
    and order[2].startswith("**Rà 32 (lần thứ ba") and order[3].startswith("**Rà 32 (lần thứ tư"), order  # chronological: the new block right after the third (the precedent of run 99)
_i3r = next(i for i, r in enumerate(c.rows) if r.startswith("**Rà 32 (lần thứ ba"))
assert c.rows[_i3r + 1] == "" and c.rows[_i3r + 2] == BLOCK and c.rows[_i3r + 3] == "" and c.rows[_i3r + 4].startswith("- AD-04"), "the fourth block must stand between the third block and the list after it"

# --- the journal row of this run (six cells)
if HAS_ITEM:
    assert "phần một" in FILLED["journal"], "the journal text of the texts file must name the shape it ran"
else:
    assert str(NEXT) in FILLED["journal"], "the no-item journal text must say part one moves to the next run"
COMMIT_CELL = (f"`{CODE}` (ba tệp phép thử của phần một) và commit sổ của lượt này" if HAS_ITEM else
               f"commit sổ của lượt này (không commit hạng mục ở lượt này)")
NEXT_CELL = (f"Lượt {NEXT}: phần hai của `{ITEM}` (sự kiện audit của một tenant không lộ sang tenant khác) theo phiếu" if HAS_ITEM else
             f"Lượt {NEXT}: viết phần một của `{ITEM}` theo phiếu (các trường 8, 10 và 11)")
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | {FILLED['journal']} "
    f"| {COMMIT_CELL} | `$W/logs/{LABEL}-*` (không kể tệp chứa token); `$W/evidence/AD-61/` (review16-facts.json, ra32-4-facts.json, review16-verify.log, closing-facts-{RUN}.json) | {NEXT_CELL} |")
# --- the measurement row of part D (the mutations and the floor; the item shape only) ---------------------------------------------------
if HAS_ITEM:
    c.measure(f"| Phép thử và đột biến của phần một của `AD-61` ({NEWFN} hàm phép thử mới trong ba tệp: `{FILES3[0]}`, `{FILES3[1]}`, `{FILES3[2]}`), cây chưa commit lúc chạy, được commit ở `{CODE}`; lượt {AT} ngày {WDAY} | "
              f"SQLite: {SV_P} đạt, {SV_S} bỏ qua ({SVSEC.replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV_P} đạt ({LVSEC.replace('.', ',')} s); ruff đạt. "
              f"Đột biến trên lab (chạy sau khi nhánh lab kết thúc) bằng `q131_mutate.py` đổi trong bộ nhớ trên các bản sao `amc_test_r131_*` (lab không bị đột biến): {TOTALM} đột biến, {KILLED} bị bắt, {GREEN} phép đối chứng không đổi gì thì xanh, "
              f"kết quả «RESULT: {KILLED} of {TOTALM} mutations killed; controls that stayed green: {GREEN} of {TOTALC}» ở `$W/logs/{MUTLOG}`; cây giữ nguyên trước và sau. "
              f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s) — sàn mới, các phép thử mới của phần một thêm {DELTA} phép thử |")

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-61 sheet grow; the caps of review 12 count the whole run ---------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == [], "the sheet of AD-61 was amended before the closing: the caps count that growth too"
FPKEEP = f"không fingerprint mới — phép thử nằm ngoài phạm vi fingerprint, fingerprint runtime giữ `{FP}`, {FPCOUNT} trong tệp khóa; không migrate"
if HAS_ITEM:
    c.brief(HEADING, "5. Current baseline commit",
            f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit phép thử của phần một; cha là `{git(repo, "rev-parse", PREV).strip()}` ghi sổ của lượt 130; {FPKEEP}; "
            f"commit mang đúng cây của commit chuẩn ở bản sao mã, đối chiếu bằng lệnh). Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest).")
    FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phần một ở `{CODE}`): mệnh đề tác giả của hai trigger con trỏ và giờ ghi đè của trigger sự cố có phép thử "
               f"(đỏ trên bản sao giảm nhẹ của lab, đạt trên SQLite và PostgreSQL lab); {KILLED} trên {TOTALM} đột biến bị bắt trên lab bằng `q131_mutate.py`, {GREEN} phép đối chứng xanh; "
               f"ba dòng ma trận «3 (T-03, phần một)» kèm lượt và commit; ruff đạt. "
               f"Chưa làm: phần hai (sự kiện audit giữa hai tenant), phần ba (thân phản hồi lỗi), phần bốn (văn bản mang lệnh hoặc thẻ HTML), phần năm (quét dòng 3, chờ G-9).")
    FIELD11_REC = (f"Lượt {RUN}: {KILLED} trên {TOTALM} đột biến nhánh tác giả/giờ ghi đè bị bắt trên lab, {GREEN} đối chứng xanh; "
                   f"SQLite {SV_P} đạt {SV_S} bỏ qua, lab {LV_P} đạt; sàn mới {FLOOR[0]} ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua); ba dòng ma trận; không fingerprint mới, không migrate.")
else:
    c.brief(HEADING, "5. Current baseline commit",
            f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` giữ `{git(repo, "rev-parse", PREV).strip()}` ghi sổ của lượt 130 (không commit hạng mục ở lượt này: các phép thử của phần một chưa sẵn sàng khi lấy khóa; "
            f"{FPKEEP}); sàn giữ {OLDFLOOR[0]} thu thập ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua, {OLDFLOOR[3]} subtest) trên cây `{OLDHEAD7}`.")
    FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}): hai lần review ở đầu lượt; phần một CHƯA LÀM — các tệp phép thử chưa sẵn sàng khi lấy khóa, không commit hạng mục, không chạy test (cây mã bằng cây của sàn `{OLDHEAD7}`). "
               f"Chưa làm: phần một (SQL thô cho con trỏ bản và giờ do cơ sở dữ liệu đặt), phần hai (sự kiện audit giữa hai tenant), phần ba (thân phản hồi lỗi), phần bốn (văn bản mang lệnh hoặc thẻ HTML), phần năm (quét dòng 3, chờ G-9).")
    FIELD11_REC = (f"Lượt {RUN}: các phép thử của phần một chưa sẵn sàng khi lấy khóa; không commit hạng mục, không đo, bộ mặc định không chạy lại (cây mã bằng cây của sàn); "
                   f"phần một dời sang lượt {NEXT}.")
assert len(FIELD10) <= 700, len(FIELD10)
assert len(FIELD11_REC) <= 500, len(FIELD11_REC)
c.fact(field10_len=len(FIELD10), field11_len=len(FIELD11_REC))
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/{LABEL}-*` (không kể tệp chứa token); `$W/evidence/AD-61/` (review16-facts.json, ra32-4-facts.json, review16-verify.log, closing-facts-{RUN}.json); "
        f"công cụ `$W/tmp/r131.py`, `$W/tmp/r131_review_text.py`, `$W/tmp/r131_messages.py`, `$W/tmp/r131_matrix.py`"
        + (f", `$W/tmp/r131_item_message.py`, `$W/tmp/r131_item.sh`, `$W/tmp/r131_lab.sh`, `$W/tmp/r131_mutate.sh`, `$W/tmp/r131_default.sh`" if HAS_ITEM else "") + ".")
if HAS_ITEM:
    HAND15 = (f"Lượt {RUN} viết phần một sau hai lần review ở đầu lượt: phép thử ở `{CODE}` ({KILLED} trên {TOTALM} đột biến bị bắt trên lab, {GREEN} đối chứng xanh; ba dòng ma trận; sàn mới {FLOOR[0]}). "
              f"Lượt {NEXT} viết phần hai (sự kiện audit của một tenant không lộ sang tenant khác; T-06, mức thấp) theo trường 6, 8, 10 và 11 của phiếu; phần năm chờ G-9.")
else:
    HAND15 = (f"Lượt {RUN} chỉ có hai lần review ở đầu lượt: các phép thử của phần một chưa sẵn sàng, không commit hạng mục, phần một DỜI SANG LƯỢT {NEXT}. "
              f"Lượt {NEXT} viết phần một (SQL thô cho con trỏ bản và giờ do cơ sở dữ liệu đặt; T-03, mức trung bình) theo trường 6, 8, 10 và 11 của phiếu: phép thử cháy trước, đạt trên SQLite và PostgreSQL lab, dòng ma trận, ruff, bộ mặc định khi số phép thử đổi.")
c.brief(HEADING, "15. Stop, rollback, handoff", HAND15)
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL, GROWN)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN

# --- section 7: the row of AD-61 keeps IN_PROGRESS with a progress clause; the T-03 row gets the progress (the item shape) ---------------
prow = next(r for r in PREV_LED if r.startswith(f"| {ITEM} |"))
OLD_TAIL = prow[prow.rindex("mở bằng phiếu"):]
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL), OLD_TAIL[:120]
PROG7 = (f"phần một có phép thử ở `{CODE}` (lượt {AT} ngày {WDAY}: mệnh đề tác giả của hai trigger con trỏ và giờ ghi đè của trigger sự cố; SQLite {SV_P} đạt {SV_S} bỏ qua, PostgreSQL lab {LV_P} đạt, ruff đạt; "
         f"{KILLED} trên {TOTALM} đột biến bị bắt trên lab, {GREEN} đối chứng xanh; ba dòng ma trận; sàn mới {FLOOR[0]}); còn phần hai, phần ba, phần bốn và phần năm (chờ G-9)" if HAS_ITEM else
         f"phần một chưa làm ở lượt này (các tệp phép thử chưa sẵn sàng khi lấy khóa), dời sang lượt {NEXT}; còn phần một, phần hai, phần ba, phần bốn và phần năm (chờ G-9)")
c.swap(f"| {ITEM} |", OLD_TAIL, PROG7 + " | IN_PROGRESS |")
if HAS_ITEM:
    T03OLD = "cho mọi route của bốn module (ghi trong `docs/AMC-THREAT-MODEL-STAGE3.md`, mục 7)"
    assert c.rows[c._line("| T-03 ·")].count(T03OLD) == 1
    c.swap("| T-03 ·", T03OLD, T03OLD[:-1] + f"; phần một có phép thử từ lượt {AT} ngày {DAY} (mệnh đề tác giả của hai trigger con trỏ và giờ ghi đè của trigger sự cố; ba dòng ma trận «3 (T-03, phần một)»), quét dòng 3 vẫn chưa có, chờ G-9)")

# --- the ledger: counters, floors, fingerprint row (the floor rows move only in the item shape) ------------------------------------------
NEW_NOTE = f"Sau review quản trị lần thứ 16; review gần nhất ở đầu lượt {AT} ngày {DAY}"
c.counters(*NEW_COUNTERS, NEW_NOTE)
k = c._line("| Sàn test |")
FLOOR_ROW_BEFORE = c.rows[k]
KT_BEFORE = c.rows[c._line("| Kiểm thử |")]
if HAS_ITEM:
    HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", FLOOR_ROW_BEFORE)
    assert HEADM and HEADM.group(3) == OLDHEAD7 and [int(x) for x in HEADM.group(5, 6, 7, 8)] == OLDFLOOR, HEADM and HEADM.groups()
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (phép thử của phần một AD-61: `{FILES3[0]}`, `{FILES3[1]}`, `{FILES3[2]}`; "
           f"không tệp nào dưới `app/`, `migrations/` hay `catalog/` đổi, fingerprint runtime giữ `{FP}`, không migrate): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). "
           f"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {G0} đạt và {G1} bỏ qua, đều do các phép thử mới của phần một; lý do ghi ở trường 11 của phiếu AD-61 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    kt = KT_BEFORE
    trust_text(kt)
    KHEAD = re.search(r"Mặc định (\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(lần đạt sàn gần nhất: lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, (sàn mới[^;]*); ", kt)
    assert KHEAD and (int(KHEAD.group(1)), int(KHEAD.group(2)), int(KHEAD.group(3)), int(KHEAD.group(4))) == tuple(OLDFLOOR) and (KHEAD.group(5), KHEAD.group(6), KHEAD.group(7)) == ("23:26", "17/12/2026", "13eddc9"), KHEAD.groups() if KHEAD else None  # «lần đạt sàn gần nhất» names the run the floor was last NEW: run 125 on 13eddc9 (not the last re-run, which «Sàn test» names)
    c.swap("| Kiểm thử |", KHEAD.group(0), f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, "
           f"sàn mới sau khi thêm các phép thử của phần một AD-61; lượt {KHEAD.group(5)} ngày {KHEAD.group(6)}, cây `{KHEAD.group(7)}`, {KHEAD.group(8)}; ")
else:
    assert c.rows[c._line("| Sàn test |")] == FLOOR_ROW_BEFORE and c.rows[c._line("| Kiểm thử |")] == KT_BEFORE, "the floor rows must stay as they are without the item commit"
assert c.rows[c._line("| Fingerprint runtime |")] == FPROW_BEFORE, "the row «Fingerprint runtime» stays (no record in this run)"

# --- «Lịch» -----------------------------------------------------------------------------------------------------------------------------
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại; trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
assert words_to_number(ACTIVE.group(7)) == ORD_BEFORE
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); "
                  r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8), sched.group(9)) == ("15", "16", "131", "ba", "131")  # nine groups: the ra-32 «lần kế ở đầu lượt N» is the ninth, sched and sched.groups()
GAPSTALE = re.search(r"đi qua lần dừng của vòng lặp \(từ 14:27 ngày 16/12/2026 đến 13:41 ngày 17/12/2026; ghi ở «Lượt trước»\)", lich)
assert GAPSTALE, "the 1755 parenthetical moved (counted repair D2)"
print("old span of the «Lịch» parenthetical: " + GAPSTALE.group(0))
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED})"),
        (ACTIVE.group(0), f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
                          f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {ACTIVE.group(8)}, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (sched.group(0), f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ 16), lần thứ 17 mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
                         f"lần rà 32 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ tư), lần kế ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)"),
        (GAPSTALE.group(0), "đi qua lần dừng của vòng lặp (bản thân lần dừng: từ 14:27 ngày 16/12/2026 đến 13:41 ngày 17/12/2026; ghi ở «Lượt trước»)")):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")

# --- «Milestone»: the review list drops its oldest entry and gains 16 ---------------------------------------------------------------------
MS = c.rows[c._line("| Milestone |")]
trust_text(MS)
MSOLD = re.search(r"Review quản trị sau tám lượt có tiến triển: lần thứ (\d+) viết ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), lần thứ (\d+) ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), "
                  r"lần thứ (\d+) ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), lần thứ (\d+) ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lưu trữ phần A\)\.", MS)
assert MSOLD and [MSOLD.group(n) for n in (1, 4, 7, 10)] == ["15", "14", "13", "12"], MSOLD and MSOLD.groups()
print("old span of the «Milestone» review list: " + MSOLD.group(0))
c.swap("| Milestone |", MSOLD.group(0), f"Review quản trị sau tám lượt có tiến triển: lần thứ 16 viết ở lượt {AT} ngày {DAY}, lần thứ 15 ở lượt {MSOLD.group(2)} ngày {MSOLD.group(3)}, "
                                       f"lần thứ 14 ở lượt {MSOLD.group(5)} ngày {MSOLD.group(6)}, lần thứ 13 ở lượt {MSOLD.group(8)} ngày {MSOLD.group(9)} (lưu trữ phần A).")

# --- «Việc kế»: the review clause, the ra-32 history, the model list, the plan of AD-61 ---------------------------------------------------
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
REVOLD = re.search(r"Review quản trị lần thứ 15 viết ở đầu lượt 123 \(sau tám lượt có khóa kể từ review lần thứ 14; không lượt nào thất bại ở giữa, giữa lượt 121 và lượt 122 có 18 lượt không có khóa\), "
                   r"lần thứ 16 mở ở đầu lượt 131 \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 lần thứ ba ở đầu lượt 99, lần kế ở đầu lượt 131 \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt 115\)\.", vk)
assert REVOLD, "the review clause of «Việc kế» moved"
print("old span of the «Việc kế» review clause: " + REVOLD.group(0))
c.swap(VK, REVOLD.group(0), f"Review quản trị lần thứ 16 viết ở đầu lượt {RUN} (sau tám lượt có khóa kể từ review lần thứ 15, không lượt nào thất bại và không lượt không có khóa ở giữa), "
                            f"lần thứ 17 mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
                            f"lần rà 32 lần thứ tư ở đầu lượt {RUN}, lần kế (lần thứ năm) ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt).")
R32HIST = "lần rà 32 lần thứ hai ở đầu lượt 65: lộ trình giữ thứ tự; lần thứ ba ở đầu lượt 99: lộ trình giữ thứ tự."
assert vk.count(R32HIST) == 1
c.swap(VK, R32HIST, R32HIST[:-1] + f"; lần thứ tư ở đầu lượt {RUN}: lộ trình giữ thứ tự.")  # the third block ends with a full stop: it becomes a semicolon
MODEL_OLD = ("`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 (review viết theo số liệu gom bằng script ở lượt trước, khối rà 32 ở mục 9, hai bộ đếm đặt lại, "
             "các dòng lỗi thời sửa lại bằng phép thay có đối chiếu sau khi in nguyên văn),")
MODEL_NEW = ("`$W/tmp/r131.py` cho lượt có review 8 và lần rà 32 ở đầu lượt kèm phần một của AD-61 (bộ đếm đặt lại, khối rà 32 thứ tư ở mục 9 sau khối thứ ba, dòng ma trận bằng script giữ CRLF, "
             "sàn mới khi số phép thử đổi; không có commit hạng mục thì các dòng sàn giữ nguyên), " + MODEL_OLD)
for prefix in (VK, "**Checkpoint cho lượt kế"):
    row = c.rows[c._line(prefix)]
    assert row.count(MODEL_OLD) == 1, (prefix, row.count(MODEL_OLD))
    c.swap(prefix, MODEL_OLD, MODEL_NEW)
VK_PLAN = re.search(r"Việc kế: lượt 131 mở bằng review quản trị lần thứ 16 và lần rà 32 lần thứ tư, rồi viết phần một của `AD-61` đang làm \(SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt; T-03, mức trung bình\) "
                    r"theo các trường 8, 10 và 11 của phiếu ở mục 8; phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;", vk)  # the span ends here: the carried clause «`AD-60` đóng … trừ khi chủ dự án đổi.» stays (counted twice below)
assert VK_PLAN, "the plan sentence of «Việc kế» moved"
print("old span of the «Việc kế» plan: " + VK_PLAN.group(0)[:120] + "…")
PLANNEW = (f"Việc kế: lượt {NEXT} viết phần hai của `{ITEM}` (sự kiện audit của một tenant không lộ sang tenant khác; T-06, mức thấp) theo các trường 8, 10 và 11 của phiếu ở mục 8 "
           f"(phần một có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;" if HAS_ITEM else
           f"Việc kế: lượt {NEXT} viết phần một của `{ITEM}` (SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt; T-03, mức trung bình) theo các trường 8, 10 và 11 của phiếu ở mục 8 "
           f"(hai lần review đã viết ở đầu lượt {RUN}; phần một chưa sẵn sàng ở lượt này, không commit hạng mục); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;")
c.swap(VK, VK_PLAN.group(0), PLANNEW)

# --- «Kế tiếp»: the ra-32 history and the run-131 segment --------------------------------------------------------------------------------
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
K32 = "Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026, lần thứ hai ở lượt 08:27 ngày 13/12/2026 và lần thứ ba ở lượt 22:04 ngày 14/12/2026: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án."
assert knext.count(K32) == 1
c.swap(KE, K32, f"Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026, lần thứ hai ở lượt 08:27 ngày 13/12/2026, lần thứ ba ở lượt 22:04 ngày 14/12/2026 và lần thứ tư ở lượt {AT} ngày {DAY}: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án.")
knext = c.rows[c._line(KE)]
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
SEG131 = (f"; Lượt {RUN} ({AT}): review quản trị lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt (hai bộ đếm đặt lại)" +
          (f", phần một của AD-61 có phép thử ở `{CODE}` (ba dòng ma trận; SQLite {SV_P} đạt {SV_S} bỏ qua, lab {LV_P} đạt; sàn mới {FLOOR[0]})" if HAS_ITEM else
           f", các phép thử của phần một chưa sẵn sàng, không commit hạng mục (phần một dời sang lượt {NEXT})"))
c.tail(KE, LASTSEG, LASTSEG + SEG131)

# --- the checkpoint ----------------------------------------------------------------------------------------------------------------------
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 131 mở bằng review quản trị lần thứ 16 và lần rà 32 lần thứ tư \(mẫu `\$W/tmp/r99\.py` và `\$W/tmp/r107\.py`: số lấy bằng script trong chính lượt\), "
                 r"rồi viết phần một của `AD-61` đang làm \(SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt; T-03, mức trung bình\) theo các trường 8, 10 và 11 của phiếu ở mục 8: "
                 r"phép thử cháy trước \(đỏ trên bản sao giảm nhẹ\), đạt trên SQLite và PostgreSQL lab, dòng ma trận mới kèm lượt và commit, ruff, bộ mặc định chỉ khi số phép thử đổi; phần phụ thuộc G-9, G-10 ghi rõ chờ chủ dự án\.", cp)
assert PRIO, "the priority sentence of the checkpoint moved"
LICHCP = re.search(r"Lịch: ứng dụng báo `enabled` (\d), `active` ở đầu lượt 129 và lượt 130 \(lượt thứ chín liên tiếp\), trước đó `paused` ở đầu lượt 121", cp)
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
FSTALE = "bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại, chia một lượt đo sau khi phần ba xong."
PGROW = c.rows[c._line("| Bộ đầy đủ có PostgreSQL |")]
PGM = re.search(r"chạy ở lượt (\d\d:\d\d) đến (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` (?:\((?:[^()]|\([^()]*\))*\)): (\d+) đạt, (\d+) lỗi, (\d+) bỏ qua", PGROW)
assert PGM and PGM.group(4) == "b17a914" and (PGM.group(1), PGM.group(2), PGM.group(3)) == ("04:56", "05:47", "18/12/2026"), PGM and PGM.groups()
BEGINHEAD = ("Bắt đầu bằng: phiếu `AD-61` ở mục 8 (các trường 8, 10 và 11 của phần một), quyết định thiết kế ở lưu trữ phần B, `$W/tmp/r99.py` (lượt có đồng thời review 8 và lần rà 32; mẫu cho các bộ đếm), "
             "`$W/tmp/r107.py` (lượt chỉ có review 8), ")
NEXTSENT = re.search(r"Lần review 8 kế \(lần thứ 16\) ở đầu lượt 131, lần rà 32 kế \(lần thứ tư\) ở đầu lượt 131 \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\)\.", cp)
assert PRIO and LICHCP and cp.count(AUTOCHECK) == 1 and cp.count(FSTALE) == 1 and cp.count(BEGINHEAD) == 1 and NEXTSENT, \
    (bool(PRIO), bool(LICHCP), cp.count(AUTOCHECK), cp.count(FSTALE), cp.count(BEGINHEAD), bool(NEXTSENT))
print("old span of the stale PostgreSQL sentence of the checkpoint: " + FSTALE)
PRIO_NEW = (f"Việc ưu tiên: lượt {NEXT} viết phần hai của `{ITEM}` (phần một có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}: mệnh đề tác giả của hai trigger con trỏ và giờ ghi đè của trigger sự cố, "
            f"{KILLED} trên {TOTALM} đột biến bị bắt trên lab, {GREEN} đối chứng xanh, ba dòng ma trận, sàn mới {FLOOR[0]}; phần hai đến phần bốn theo các trường 8, 10 và 11 của phiếu; phần năm chờ G-9), "
            f"các phần phụ thuộc G-9, G-10 ghi rõ chờ chủ dự án;" if HAS_ITEM else
            f"Việc ưu tiên: lượt {NEXT} viết phần một của `{ITEM}` (chưa sẵn sàng ở lượt {RUN}: các tệp phép thử lấy từ commit chuẩn của bản sao mã theo tệp đóng băng khi có; "
            f"hai lần review đã viết ở đầu lượt {RUN}, hai bộ đếm đặt lại), theo các trường 8, 10 và 11 của phiếu: phép thử cháy trước (đỏ trên bản sao giảm nhẹ), đạt trên SQLite và PostgreSQL lab, "
            f"dòng ma trận mới kèm lượt và commit, ruff, bộ mặc định chỉ khi số phép thử đổi; phần phụ thuộc G-9, G-10 ghi rõ chờ chủ dự án;")
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), PRIO_NEW),
        (LICHCP.group(0), f"Lịch: ứng dụng báo `enabled` {LICHCP.group(1)}, `active` ở đầu lượt {values[0]} và lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp), trước đó `paused` ở đầu lượt 121"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        (FSTALE, f"bộ PostgreSQL đầy đủ chạy lại ở lượt {RUN - 3} ({PGM.group(1)} đến {PGM.group(2)} ngày {PGM.group(3)} trên cây `{PGM.group(4)}`: {PGM.group(5)} đạt, {PGM.group(6)} lỗi đã biết của AD-44, {PGM.group(7)} bỏ qua; ghi ở dòng «Bộ đầy đủ có PostgreSQL»)."),
        (NEXTSENT.group(0), FILLED["checkpoint_notes"]),
        (BEGINHEAD, f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8 ({'trường 8, 10 và 11 của phần hai' if HAS_ITEM else 'các trường 8, 10 và 11 của phần một'}), `$W/tmp/r131.py` (lượt có review 8 kèm lần rà 32 ở đầu lượt"
                    + (" kèm phần một của hạng mục), " if HAS_ITEM else " — không có commit hạng mục), "))):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
if HAS_ITEM:  # the same sentence of the checkpoint
    NCM2 = "trước khi viết mã; chưa viết mã; quyết định thiết kế ở lưu trữ phần B."
    assert cp.count(NCM2) == 1, cp.count(NCM2)
    c.swap(CP, NCM2, f"trước khi viết mã; chưa có mã sản phẩm — hạng mục chỉ thêm phép thử và dòng ma trận —, phép thử của phần một có từ lượt {AT} ngày {WDAY}; quyết định thiết kế ở lưu trữ phần B.")
CPNEW = c.rows[c._line(CP)]
assert FILLED["checkpoint_notes"] in CPNEW and "Lần review 8 kế (lần thứ 16)" not in CPNEW
assert "ở đầu lượt 139 và 163" in CPNEW and f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW
assert "chưa chạy lại trên lab dựng lại" not in CPNEW and f"chạy lại ở lượt {RUN - 3} (" in CPNEW
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"

# --- «Hạng mục đang làm» ------------------------------------------------------------------------------------------------------------------
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
HD_PLAN = re.search(r"Việc kế: lượt 131 mở bằng review quản trị lần thứ 16 và lần rà 32 lần thứ tư, rồi viết phần một theo các trường 8, 10 và 11 của phiếu\.", hd)
assert HD_PLAN, "the plan sentence of «Hạng mục đang làm» moved"
HDNEW = (f"Review quản trị lần thứ 16 và lần rà 32 lần thứ tư viết ở đầu lượt {RUN}; phần một có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}. "
         f"Việc kế: lượt {NEXT} viết phần hai của `{ITEM}` (sự kiện audit giữa hai tenant) theo phiếu." if HAS_ITEM else
         f"Review quản trị lần thứ 16 và lần rà 32 lần thứ tư viết ở đầu lượt {RUN}; phần một chưa sẵn sàng ở lượt này, dời sang lượt {NEXT}. "
         f"Việc kế: lượt {NEXT} viết phần một theo phiếu.")
c.swap(HD, HD_PLAN.group(0), HDNEW)
if HAS_ITEM:  # «chưa viết mã» would read false once the tests of part one are committed
    NCM1 = "quét dòng 3 — độ rộng chờ G-9; chưa viết mã)"
    assert c.rows[c._line(HD)].count(NCM1) == 1, c.rows[c._line(HD)].count(NCM1)
    c.swap(HD, NCM1, "quét dòng 3 — độ rộng chờ G-9; chưa có mã sản phẩm — hạng mục chỉ thêm phép thử và dòng ma trận)")

# --- «Lượt trước»: the story of this run, the carried lists with counts re-read AFTER the swaps, the new findings of the read -------------
NEW_VK, NEW_HD, NEW_LICH = c.rows[c._line(VK)], c.rows[c._line(HD)], c.rows[c._line("| Lịch |")]
OLDLP = c.rows[c._line("| Lượt trước |")]
trust_text(OLDLP)
SEG = OLDLP[OLDLP.index("Chỉ báo, chưa sửa"):]
SEG = SEG[:SEG.index("Ứng dụng báo lịch `enabled`")].rstrip()
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
PGRUNM = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", OLDLP)
assert PGRUNM, "the carried report about the full PostgreSQL suite is not where it was"
DUP = c.fact(dup_ad070809=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("09:45 ngày 13/12/2026", "11:07 ngày 13/12/2026", "14:04 ngày 13/12/2026")],
             dup_ad575860=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")],
             dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), sqlite_hd=NEW_HD.count("mục tiêu SQLite"),  # 0 since run 129 replaced that row (the reader's report, counted by command)
             pg_sentence=sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")), pg_rerun_run=PGRUNM.group(1),
             streak_sentence=NEW_LICH.count("sau một lượt liên tiếp báo tạm dừng"))
assert all(n == 2 for n in DUP["dup_ad070809"] + DUP["dup_ad575860"]) and DUP["dup_stage"] == 2, DUP
assert DUP["sqlite_hd"] == 0 and DUP["pg_sentence"] == 1 and DUP["streak_sentence"] == 1, DUP
BI = next(i for i, r in enumerate(c.rows) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))
BCOLS = cells(c.rows[BI])
BODYN = []
for r in c.rows[BI + 2:]:
    if not r.startswith("|"):
        break
    BODYN.append(cells(r))
BADN = c.fact(blocker_bad=BODYN.count(BCOLS - 1), blocker_cells=BCOLS - 1)["blocker_bad"]
assert BADN == 10, (BADN, BCOLS)
DEC12 = int(re.search(r"số «(\d+) quyết định ở lưu trữ phần B»", SEG).group(1))
diB = next(i for i, r in enumerate(c.arows) if r.startswith("| Ngày | Việc quyết |"))
DBEFORE = sum(1 for r in c.arows[diB + 2:] if r.startswith("| ") and "AD-59" in r.split("|")[2])
c.fact(decisions_ad59_before=DBEFORE, decisions_row_carried=DEC12)

STORY = (f"Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ 16 và lần rà 32 lần thứ tư viết ở đầu lượt (sau tám lượt có khóa kể từ review lần thứ 15; "
         f"không lượt nào thất bại và không lượt không có khóa ở giữa): hai bộ đếm «từ review 8» và «từ lần rà 32» đặt lại, lần thứ 17 mở ở đầu lượt {NEXT_REVIEW_RUN} và lần rà 32 kế (lần thứ năm) ở đầu lượt {NEXT_R32}. "
         + (f"Phần một của `AD-61` có phép thử ở `{CODE}`: mệnh đề tác giả của hai trigger con trỏ và giờ ghi đè của trigger sự cố (đỏ trên bản sao giảm nhẹ của lab, SQLite {SV_P} đạt {SV_S} bỏ qua, PostgreSQL lab {LV_P} đạt, ruff đạt); "
            f"{KILLED} trên {TOTALM} đột biến bị bắt trên lab bằng `q131_mutate.py` đổi trong bộ nhớ trên các bản sao `amc_test_r131_*` (lab không bị đột biến), {GREEN} phép đối chứng xanh; ba dòng ma trận «3 (T-03, phần một)» kèm lượt và commit; "
            f"bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — các phép thử mới của phần một thêm {DELTA} phép thử; "
            f"không fingerprint mới (phép thử nằm ngoài phạm vi), không migrate. " if HAS_ITEM else
            f"Các phép thử của phần một của `AD-61` chưa sẵn sàng khi lấy khóa: không commit hạng mục, không chạy test (cây mã bằng cây của sàn `{OLDHEAD7}`), phần một dời sang lượt {NEXT}; không fingerprint mới, không migrate. ")
         + f"{READ_TEXT}. "
         + "Sửa trong lượt này nhờ bản đọc trọn sổ (mỗi chỗ một lệnh, dòng cũ in trước khi thay): hai nhãn giờ của lần đo hai nhánh của lượt 128 đối chiếu bằng lệnh và CẢ HAI đúng (phần D nói cả hai nhánh 04:56 đến 05:59, dòng nhật ký và 8 chỗ khác của sổ nói riêng nhánh PostgreSQL 04:56 đến 05:47); "
           "câu khoảng cách 1755 phút ở «Lịch» giờ nói rõ rằng ngoặc đơn nêu bản thân lần dừng, không phải hai đầu mút của khoảng; "
           f"câu «bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại» của checkpoint sửa theo lần chạy lại ở lượt {RUN - 3}. "
         + "Mới báo ở lượt này, chưa sửa: hai quy ước đếm khác nhau của cửa sổ review (bộ đếm «từ review 8» không kể lượt viết review, «Phạm vi» của khối review kể lượt đó — cùng một mốc mở, không được trộn khi viết review). ")
c.replace("| Lượt trước |", f"| Lượt trước | {STORY}{SEG} Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |")

# --- the guard line, the facts file, the tally fold, the write ----------------------------------------------------------------------------
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items), DONE)
FACTS = {"run": RUN, "label": LABEL, "item_code": ITEM, "at": AT, "day": DAY, "write_day": WDAY, "shape": SHAPE, "has_item": HAS_ITEM,
         "head": (CODE if HAS_ITEM else PREV), "prev": PREV, "files_item": FILES3,
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "lock_at": LOCK, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": tb},
         "review": {"no": 16, "run": RUN, "prev_no": 15, "prev_run": 123, "next_no": 17, "next_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32,
                    "lines": len(REVIEW), "chars": [len(x) for x in REVIEW], "numbers": len(FILLED["numbers"]), "evidence": "review16-facts.json", "verify": "review16-verify.log"},
         "ra32": {"no": 4, "after": "**Rà 32 (lần thứ ba", "chars": len(BLOCK), "evidence": "ra32-4-facts.json"},
         "item": ({"sqlite": [SV_P, SV_S], "sqlite_passed": SV_P, "sqlite_skipped": SV_S, "sqlite_seconds": SVSEC, "lab": [LV_P], "lab_passed": LV_P, "lab_seconds": LVSEC.replace(".", ","),
                   "kills": KILLED, "total_mut": TOTALM, "controls_green": GREEN, "floor_collected": FLOOR[0], "floor_passed": FLOOR[1], "floor_skipped": FLOOR[2], "floor_failed": 0,
                   "floor_subtests": FLOOR[3], "floor_delta": DELTA, "default_seconds": A["seconds"].replace(".", ","),
                   "mutations": {"killed": KILLED, "total": TOTALM, "controls_green": GREEN, "controls_total": TOTALC,
                   "classes": {"author": 2, "clock": 2, "guard": 2}, "log": MUTLOG}, "floor": {"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3],
                   "delta": DELTA, "delta_passed": G0, "delta_skipped": G1, "old": OLDFLOOR, "old_head": OLDHEAD7},
                   "new_functions": NEWFN, "matrix_rows": len(MATRIX_ROWS)} if HAS_ITEM else None),
         "reader": {"lines": READ_LINES, "tokens": AG["reader"]["ag_reader_tokens"], "tools": AG["reader"]["ag_reader_tools"]},
         "agents": {role: {"tokens": AG[role]["ag_" + role + "_tokens"], "tool_uses": AG[role]["ag_" + role + "_tools"], "requests": AG[role]["ag_" + role + "_requests"]} for role in AG},
         "carried_reports": DUP, "blocker": {"bad": BADN, "cells": BCOLS - 1}, "decisions_ad59_before": DBEFORE,
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10), "field11_len": len(FIELD11_REC),
         "next_run": NEXT, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32, "ordinal_after": ORD_AFTER, "ordinal_after_words": words(ORD_AFTER), "clone_dirs_tmp": CLONE_DIRS,
         "lesson": "không có dòng bài học mới ở lượt này"}
print(FACTS)
if not DRY:
    E61.mkdir(parents=True, exist_ok=True)
    (E61 / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
