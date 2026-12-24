"""Run 132 (AD-61c, item AD-61): the closing script of a tests-and-mutations run WITHOUT any review at the head. The review 8
no. 16 and the fourth ra 32 were written at the head of run 131; the next ones open at runs 139 and 163, and this script only
ASSERTS those clauses of the ledger (read from the rows, never moved). What this run writes: part two of AD-61 — the tests of
the audit trail between two tenants (two test functions in the file of the first module, `tests/test_support_desk.py`, because
the reader of the negative-test matrix accepts the four module files only), a tests-and-mutations run when the item commit
stands on cef150e: the item file byte for byte from the scratch clone, ruff, the two targeted tests on SQLite, the lab arm,
the driver q132_mutate.py (two mutants of the row policy on scratch copies of the lab database, one mutant of the route in
memory), a new floor because the new tests are collected, two matrix rows citing the item commit. WITHOUT the item commit: no
lab log, no mutation log, no new floor, no matrix rows — the floor rows stay as they are and every text says part two moves to
run 133. The shape is read from Git, never a flag.
Lock-phase order: `r132.py <repo> <W> --facts` FIRST (measures everything the texts may quote and writes
W/tmp/r132-closing-facts.json — the {c.PATH} namespace of the filler — plus W/tmp/r132-texts-for-fill.json, the texts of the
main session with the variant of THIS shape under the plain keys), then `r132_texts_fill.py <texts for fill> <closing facts>
<filled> <W>`, then `r132.py <repo> <W> [--dry]` for the documents. The writing time AT and the day are the stamp the FILLED
texts carry (the clock of the filler), so the texts and the rows name the same minute. Every number is read by command from
Git, the logs of the label, the mutation log, the default-suite log, the labels of the previous run and the ledger rows.
Usage: r132.py <repo> <W> [--dry | --facts]"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
FACTS_ONLY = "--facts" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREV, ITEM, LABEL, RUN = "cef150e", "AD-61", "AD-61c", 132
FP = "8102935b98cf"            # the fingerprint this run must KEEP (tests only: nothing under app/, migrations/, catalog/)
FPCOUNT = 223                  # the record this run must KEEP (no append, no migrate)
OLDFLOOR = [1325, 801, 524, 43]
OLDHEAD7 = "45abeb3"
NEXT_REVIEW_RUN, NEXT_R32 = 139, 163  # as the ledger says since run 131; asserted against the «Lịch» row below, never moved here
REVIEW_EVERY, RA_EVERY = 8, 32
PREV_RELEASE_LOG = "AD-61b-release.log"
FILES_ITEM = ["tests/test_support_desk.py"]
SUBJECT_ITEM = "AD-61 part two tests:"
REQUIREMENT = "8 (T-06, phần hai)"   # the requirement line of the matrix: the matrix maps the audit listing of AD-05 to line 8 too
TT = W / "tmp"
E61 = W / "evidence" / "AD-61"
c = Closing(repo, W, DRY, "r132")
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
c.fact(this_run=RUN, prev_run=RUN - 1, requirement_line=8, last_review_no=16, next_review_no=17, threat_codes=["T-06", "T-03"])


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


def register_shape_numbers(*lines):
    """The numbers the texts carry as IDENTIFIER shapes (SAA-05, G-9, «lần thứ 16») are constants of the ledger: register them
    so the lint accepts them (a shape match alone is not a fact for _check)."""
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
HAS_ITEM = len(hist) == 1 and git(repo, "log", "-1", "--format=%s", hist[0]).startswith(SUBJECT_ITEM)
assert HAS_ITEM or (len(hist) == 0 and git(repo, "rev-parse", "--short", "HEAD").strip() == PREV), hist
if HAS_ITEM:
    CODEFULL = hist[0]
    CODE = CODEFULL[:7]
    assert sorted(git(repo, "show", "--name-only", "--format=", CODEFULL).split()) == sorted(FILES_ITEM), \
        "the item commit must carry exactly the one test file of part two"
    assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == git(repo, "rev-parse", PREV).strip()
SHAPE = c.fact(shape="item" if HAS_ITEM else "no-item", has_item=HAS_ITEM)["shape"]
H = c.head()
assert H["backup"] == PREV, H  # the backup is the previous run's HEAD until this run releases
assert H["head"] == (CODE if HAS_ITEM else PREV), H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.fact(prev=PREV, prev_full=git(repo, "rev-parse", PREV).strip(), head_full=git(repo, "rev-parse", "HEAD").strip(),
       next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32, review_every=REVIEW_EVERY, ra_every=RA_EVERY,
       fp=FP, fpcount=FPCOUNT, old_floor=OLDFLOOR, old_head=OLDHEAD7, files_item=FILES_ITEM,
       words_run=words(RUN), words_next=words(NEXT_REVIEW_RUN))
assert NEXT_REVIEW_RUN == RUN - 1 + REVIEW_EVERY and NEXT_R32 == RUN - 1 + RA_EVERY, "139 and 163 are the run that wrote the clauses plus 8 and 32"
assert words(RUN) == "một trăm ba mươi hai" and words(NEXT_REVIEW_RUN) == "một trăm ba mươi chín"
TESTS_ITEM = []  # the two node ids the lock phase ran; read only in the item shape (a no-item workspace needs no item inputs)
if HAS_ITEM:
    TESTS_ITEM = [line.strip() for line in (TT / "r132-item-tests.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(TESTS_ITEM) == 2 and all(t.startswith(FILES_ITEM[0] + "::test_") for t in TESTS_ITEM), TESTS_ITEM

# --- the lock, the release of run 131, the gap, the model, the automation, the fingerprint ----------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{LABEL}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-61"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log(PREV_RELEASE_LOG)).group(1))["prev_release"]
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
SVSEC = LVSEC = A = FLOOR = G0 = G1 = DELTA = SUITE_AT = SUITE_DAY = MUTLOG = NEWFN = None
NPOL = NDROP = NOPEN = NROUTE = None
MATRIX_ROWS = []
if HAS_ITEM:
    SQL = c.log(f"{LABEL}-sqlite-1.log")
    assert SQL.split("\n")[0].startswith(f"tree {PREV}+items uncommitted={len(FILES_ITEM)} | AD-61 part two tests, targeted tests on SQLite, AMC_TEST_PG unset, started "), SQL.split("\n")[0]
    assert "pytest exit=0" in SQL
    SVLINE = next(p for p in reversed(SQL.split("\n")) if re.search(r"\d+ passed", p))
    SVSEC = re.search(r"in ([\d.]+)s", SVLINE).group(1)
    SVM = re.search(r"^(\d+) passed, (\d+) skipped", SVLINE, re.M)
    SV_P, SV_S = int(SVM.group(1)), int(SVM.group(2))
    assert SV_P == SV_S == len(TESTS_ITEM), (SV_P, SV_S, TESTS_ITEM)  # one SQLite item and one skipped lab item per new test function
    c.fact(sqlite=[SV_P, SV_S], sqlite_seconds=SVSEC.replace(".", ","))
    assert "All checks passed!" in c.log(f"{LABEL}-ruff.log"), "ruff"
    TREEEQ = (W / "logs" / f"{LABEL}-tree-equal.txt")
    assert TREEEQ.exists() and TREEEQ.read_text(encoding="utf-8").strip() == git(repo, "rev-parse", "HEAD^{tree}").strip(), \
        "the item commit must hold exactly the tree of the clone commit named by the freeze marker"
    LAB = c.log(f"{LABEL}-lab-1.log")
    assert LAB.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | AD-61 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "), LAB.split("\n")[0]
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
    assert MUTTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | mutations of part two of AD-61 (q132_mutate.py, scratch copies only), started "), MUTTXT.split("\n")[0]
    MUT_RESULT = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", MUTTXT)
    assert MUT_RESULT, MUTTXT[-300:]
    KILLED, TOTALM, GREEN, TOTALC = (int(MUT_RESULT.group(n)) for n in range(1, 5))
    assert (KILLED, TOTALM, GREEN, TOTALC) == (3, 3, 2, 2), MUT_RESULT.groups()
    MUTK = [ln for ln in MUTTXT.splitlines() if ln.startswith("mutation ") and re.search(r"\bKILLED\b", ln)]
    assert len(MUTK) == TOTALM, (len(MUTK), TOTALM, MUTK[:2])
    NOPEN = sum(1 for ln in MUTK if "accepts every row" in ln)
    NDROP = sum(1 for ln in MUTK if "is dropped" in ln)
    NROUTE = sum(1 for ln in MUTK if "listing route without its filter" in ln)
    assert (NOPEN, NDROP, NROUTE) == (1, 1, 1), (NOPEN, NDROP, NROUTE, MUTK)
    NPOL = NOPEN + NDROP
    CTLS = [ln for ln in MUTTXT.splitlines() if re.match(r"^control (sqlite|lab): GREEN", ln)]
    assert len(CTLS) == TOTALC == 2, CTLS
    assert re.search(r"^tree before the mutations: \[\] \| after: \[\]$", MUTTXT, re.M), "the mutations live in scratch copies: the tree stays clean"
    assert re.search(r"^exit=0$", MUTTXT, re.M), MUTTXT[-100:]
    LEFTM = re.search(r"scratch copies left under amc_test_r132%: (\d+)", MUTTXT)
    assert LEFTM and int(LEFTM.group(1)) == 0, LEFTM
    assert re.search(r"the SQLite branch RED, the lab branch green", MUTTXT), "the route mutant is killed on the SQLite arm only; the lab arm must say so"
    c.fact(killed=KILLED, total_mut=TOTALM, controls_green=GREEN, controls_total=TOTALC, driver="$W/tmp/q132_mutate.py",
           mut_policy_open=NOPEN, mut_policy_dropped=NDROP, mut_route=NROUTE, mut_policy=NPOL)
    DEFLOG = f"{LABEL}-default-1.log"
    DEFTXT = c.log(DEFLOG)
    assert DEFTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), DEFTXT.split("\n")[0]
    A = c.pytest_log(DEFLOG, tree=CODE)["pytest"]
    assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"] and "xfail" not in A["line"] and "xpass" not in A["line"], A  # «0 lỗi, 0 xfail» is typed below: measure it
    FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]], floor_failed=0)["floor"]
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
    NEWFN = c.fact(new_functions=len(re.findall(r"^\+\s*def test_", git(repo, "show", "--format=", "--unified=0", CODEFULL), re.M)))["new_functions"]
    assert NEWFN == G0 == G1 == len(TESTS_ITEM), (NEWFN, G0, G1, TESTS_ITEM)  # one new test function per newly passed SQLite item and per newly skipped lab item (the two-branch pattern of field 11)
    MROWS_FILE = TT / "r132-matrix-row.txt"
    assert MROWS_FILE.exists(), "the matrix rows of the main session are missing"
    MATRIX_ROWS = [ln for ln in MROWS_FILE.read_text(encoding="utf-8").splitlines() if ln.startswith("| ")]
    assert len(MATRIX_ROWS) == NEWFN and all("{COMMIT}" in ln and REQUIREMENT in ln for ln in MATRIX_ROWS), len(MATRIX_ROWS)
    CITED = sorted(re.fullmatch(r"`([^`]+)`", [x.strip() for x in ln.strip().strip("|").split("|")][3]).group(1) for ln in MATRIX_ROWS)
    assert CITED == sorted(TESTS_ITEM), (CITED, TESTS_ITEM)  # each row leads to one of the two new tests

# --- the full read of this run: coverage from the reader's report, usage from the roles JSON --------------------------------------------
READTXT = (TT / "agent-132-read.txt").read_text(encoding="utf-8")
READL = re.search(r"LINES READ: (\d+) of (\d+)", READTXT)
assert READL and READL.group(1) == READL.group(2), READL and READL.groups()
assert READTXT.startswith("LINES READ: ") and "OWNER REQUEST FOUND: no stop/pause request exists anywhere" in READTXT, "the reader does not state the stop-request state"
assert 'standing owner-imposed "not do" instructions' in READTXT, "the reader does not name the standing «not do» instructions of the owner (no push, protected documents, frozen sources, the read-only checkout)"
PREV_LED_TXT = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
PREV_LED = PREV_LED_TXT.split("\n")
PREV_LED_NL = len(PREV_LED_TXT.rstrip("\n").split("\n"))
assert int(READL.group(1)) == PREV_LED_NL, (READL.group(1), PREV_LED_NL)  # the reader read the ledger of PREV, every line
USAGE = json.loads((TT / "r132m-usage-agents.json").read_text(encoding="utf-8"))
AG = {}
for role in ("reader",):  # the only subagent of this run: the tests, the proofs and the records are the main session's own work
    m = USAGE[role]
    pr = m.get("per_request")
    tokens = pr["tokens"] if pr else m["meta_total_tokens"]
    uses = m.get("tool_uses")
    requests = pr["requests"] if pr else None
    AG[role] = c.fact(**{f"ag_{role}_tokens": tokens, f"ag_{role}_tools": uses, f"ag_{role}_requests": requests})
    assert tokens is not None, role
assert set(USAGE) == set(AG), sorted(USAGE)  # no tests, review or records agent ran in this run: the texts say so


def use_text(role):
    t = f"{AG[role]['ag_' + role + '_tokens']} token"
    if AG[role]["ag_" + role + "_tools"] is not None:
        t += f", {AG[role]['ag_' + role + '_tools']} lần dùng công cụ"
    if AG[role]["ag_" + role + "_requests"] is not None:
        t += f", {AG[role]['ag_' + role + '_requests']} lần gọi mô hình"
    return t


READ_LINES = int(READL.group(1))
READ_TEXT = (f"Sổ đọc trọn bởi một tác tử chỉ đọc trước khi lấy khóa ({READ_LINES} dòng; {use_text('reader')}); không có yêu cầu dừng hay tạm dừng nào của chủ dự án trong sổ; "
             "các yêu cầu «không làm» thường trực của chủ dự án (chưa đẩy lên GitHub, không sửa các mục được bảo vệ và nguồn đóng băng, không ghi vào checkout tham chiếu) được bản đọc nêu lại và lượt này giữ nguyên")

# --- counters, tally, items ---------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [131, 129, 2, 45, 0, 0], values
REVIEWNOTE = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].rstrip().split("|")[3].strip()
assert REVIEWNOTE == "Sau review quản trị lần thứ 16; review gần nhất ở đầu lượt 16:46 ngày 18/12/2026", REVIEWNOTE  # unchanged: no review in this run
assert RUN == values[0] + 1 and NEXT_REVIEW_RUN == RUN + REVIEW_EVERY - 1 and NEXT_R32 == RUN + RA_EVERY - 1  # 139 = 131 + 8 and 163 = 131 + 32: the counters restarted at run 131
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]  # no review at the head: both «since» counters count THIS run
assert NEW_COUNTERS[4] == NEW_COUNTERS[5] == 1, NEW_COUNTERS
c.fact(counters_after=NEW_COUNTERS)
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
# --- what the read of this run found: three stale sentences (repaired below in the documents part, each verified in the ledger itself) and one
# unexplained difference of two minutes in a committed review block (recorded in «Lượt trước», not repaired) — every number is READ from the ledger of PREV -----
AD59M = re.search(r"AD-59 \(đã đóng ở mức L3 trong lab ở lượt (\d+), \d\d:\d\d ngày \d\d/\d\d/\d{4}\)", PREV_LED_TXT)
PGALL = set(re.findall(r"bộ PostgreSQL đầy đủ chạy lại ở lượt (\d+) \((\d\d:\d\d) đến (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})`", PREV_LED_TXT))
HOLDM = re.search(r"giữ khóa (\d+) phút \([\d,]+ giờ\), trung bình \d+; riêng \d+ lượt có tiến triển giữ khóa (\d+) phút", PREV_LED_TXT)
IDLEM = re.search(r"Lượt (\d+) \(\d\d:\d\d\): có khóa, đọc sổ, không đổi mã, không ra kết quả kiểm chứng \(giữ khóa (\d+) phút", PREV_LED_TXT)
assert AD59M and len(PGALL) == 1 and HOLDM and IDLEM, (bool(AD59M), len(PGALL), bool(HOLDM), bool(IDLEM))
AD59_RUN = int(AD59M.group(1))
PG_RUN, PG_FROM, PG_TO, PG_DAY, PG_TREE = next(iter(PGALL))
assert f"bộ PostgreSQL đầy đủ chạy lại ở lượt {int(PG_RUN)} ({PG_FROM} đến {PG_TO} ngày {PG_DAY} trên cây `{PG_TREE}`" in next(r for r in PREV_LED if r.startswith("**Checkpoint cho lượt kế")), "the rerun of the full PostgreSQL suite is not named in the checkpoint of PREV"
assert next(r for r in PREV_LED if r.startswith("| AD-59 |")).rstrip().endswith("| DONE |"), "AD-59 is not DONE in section 7 of PREV"
assert "`AD-61` đang làm (IN_PROGRESS)" in next(r for r in PREV_LED if r.startswith("| Hạng mục đang làm |")), "AD-61 is not in progress in PREV"
READF = c.fact(ad59_closed_run=AD59_RUN, pg_rerun_run=int(PG_RUN), pg_rerun_from=PG_FROM, pg_rerun_to=PG_TO, pg_rerun_day=PG_DAY, pg_rerun_tree=PG_TREE,
              hold_total=int(HOLDM.group(1)), hold_progressive=int(HOLDM.group(2)), hold_idle_run=int(IDLEM.group(1)), hold_idle_minutes=int(IDLEM.group(2)))
READF["hold_gap"] = c.fact(hold_gap=READF["hold_total"] - READF["hold_progressive"] - READF["hold_idle_minutes"])["hold_gap"]  # c.fact returns the newly registered names only
assert (READF["hold_total"], READF["hold_progressive"], READF["hold_idle_run"], READF["hold_idle_minutes"], READF["hold_gap"]) == (1212, 1148, 71, 62, 2), READF  # what the reader reported
assert (AD59_RUN, int(PG_RUN)) == (129, 128), (AD59_RUN, PG_RUN)  # AD-59 closed at run 129; the full PostgreSQL suite re-run at run 128
CF = {"this_run": RUN, "next_run": NEXT, "prev_run": RUN - 1, "enabled": EN, "active_streak": words(ORD_AFTER), "gap_before": GAP,
      "prev_release": PREV_RELEASE, "clone_dirs_tmp": CLONE_DIRS, "lines_read": READ_LINES,
      "reader_tokens": AG["reader"]["ag_reader_tokens"], "reader_tool_uses": AG["reader"]["ag_reader_tools"],
      "fingerprint_no": FPCOUNT, "agents_count": len(USAGE), "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32,
      "old_floor": OLDFLOOR, "old_head": OLDHEAD7, **READF}
if HAS_ITEM:
    CF.update({"item_commit": CODE, "item_files": len(FILES_ITEM), "new_tests": DELTA, "new_functions": NEWFN, "matrix_rows": len(MATRIX_ROWS),
               "kills": KILLED, "mutants": TOTALM, "mutants_policy": NPOL, "mutants_route": NROUTE,
               "controls": GREEN, "sqlite_passed": SV_P, "sqlite_skipped": SV_S, "sqlite_seconds": SVSEC.replace(".", ","),
               "lab_passed": LV_P, "lab_seconds": LVSEC.replace(".", ","),
               "floor_collected": FLOOR[0], "floor_passed": FLOOR[1], "floor_skipped": FLOOR[2], "floor_failed": 0,
               "floor_subtests": FLOOR[3], "floor_delta": DELTA, "floor_delta_passed": G0, "floor_delta_skipped": G1})
(TT / "r132-closing-facts.json").write_text(json.dumps(CF, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
TEXTS_RAW = json.loads((TT / "r132-texts.json").read_text(encoding="utf-8"))
for key in ("journal", "checkpoint_notes", "story_tail"):
    assert key in TEXTS_RAW, f"the texts file has no key {key}"
if not HAS_ITEM:
    for plain, noitem in (("journal", "journal_noitem"), ("checkpoint_notes", "checkpoint_notes_noitem"), ("story_tail", "story_tail_noitem")):
        assert noitem in TEXTS_RAW, f"the texts file has no {noitem} for the no-item shape"
        TEXTS_RAW[plain] = TEXTS_RAW[noitem]
(TT / "r132-texts-for-fill.json").write_text(json.dumps(TEXTS_RAW, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"facts of run {RUN} measured ({'item' if HAS_ITEM else 'no-item'} shape): closing facts at {TT / 'r132-closing-facts.json'}, "
      f"selected texts at {TT / 'r132-texts-for-fill.json'} — now run r132_texts_fill.py, then r132.py again for the documents")
if FACTS_ONLY:
    sys.exit(0)

# =================================================================== THE DOCUMENTS (second invocation) =================================
if not (TT / "r132-texts-filled.json").exists():
    sys.exit("r132-texts-filled.json is missing: run `r132.py --facts` first, then r132_texts_fill.py, then r132.py again")
FILLED = json.loads((TT / "r132-texts-filled.json").read_text(encoding="utf-8"))
for name, value in FILLED["numbers"].items():
    c.fact(**{("num_" + re.sub(r"[^A-Za-z0-9_]", "_", name)): value})
for name, value in CF.items():
    c.fact(**{("cf_" + name): value})
AT = FILLED["numbers"]["at"]  # the stamp the texts carry (the clock of the filler): the rows and the texts name the same minute
DAY = c.fact(day=FILLED["numbers"]["day"])["day"]
assert re.fullmatch(r"\d\d:\d\d", AT) and re.fullmatch(r"\d\d/\d\d/\d{4}", DAY), (AT, DAY)
assert DAY == WDAY, (DAY, WDAY)
c.fact(at=AT)
register_shape_numbers(FILLED["journal"], FILLED["checkpoint_notes"], FILLED["story_tail"])

# --- the journal row of this run (six cells)
if HAS_ITEM:
    assert "phần hai" in FILLED["journal"], "the journal text of the texts file must name the shape it ran"
else:
    assert str(NEXT) in FILLED["journal"], "the no-item journal text must say part two moves to the next run"
COMMIT_CELL = (f"`{CODE}` ({words(len(FILES_ITEM))} tệp phép thử có thêm phép thử của phần hai) và commit sổ của lượt này" if HAS_ITEM else
               "commit sổ của lượt này (không commit hạng mục ở lượt này)")
NEXT_CELL = (f"Lượt {NEXT}: phần ba của `{ITEM}` (thân phản hồi lỗi của route bốn module) theo phiếu" if HAS_ITEM else
             f"Lượt {NEXT}: viết phần hai của `{ITEM}` (sự kiện audit của một tenant không lộ sang tenant khác) theo phiếu")
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | {FILLED['journal']} "
    f"| {COMMIT_CELL} | `$W/logs/{LABEL}-*` (không kể tệp chứa token); `$W/evidence/AD-61/` (closing-facts-{RUN}.json, labels-{RUN}.txt, hashes-{RUN}.txt, spotcheck-{RUN}.txt) | {NEXT_CELL} |")
# --- the measurement row of part D (the mutations and the floor; the item shape only) ---------------------------------------------------
if HAS_ITEM:
    c.measure(f"| Phép thử và đột biến của phần hai của `AD-61` ({NEWFN} hàm phép thử mới trong tệp `{FILES_ITEM[0]}`), cây chưa commit lúc chạy, được commit ở `{CODE}`; lượt {AT} ngày {WDAY} | "
              f"SQLite: {SV_P} đạt, {SV_S} bỏ qua ({SVSEC.replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV_P} đạt ({LVSEC.replace('.', ',')} s); ruff đạt. "
              f"Đột biến (chạy sau khi nhánh lab kết thúc) bằng `q132_mutate.py`: {words(NPOL)} đột biến của chính sách dòng `audit_read` áp trên bản sao `amc_test_r132_*` của lab (lab không bị đột biến; "
              f"đột biến bỏ chính sách chỉ phép đối chứng bắt được), {words(NROUTE)} đột biến của route liệt kê bỏ bộ lọc theo tenant đổi trong bộ nhớ (bị bắt ở nhánh SQLite; ở nhánh lab chính sách dòng vẫn giấu dòng, ghi để đối chiếu): "
              f"{TOTALM} đột biến, {KILLED} bị bắt, {GREEN} phép đối chứng không đổi gì thì xanh, kết quả «RESULT: {KILLED} of {TOTALM} mutations killed; controls that stayed green: {GREEN} of {TOTALC}» ở `$W/logs/{MUTLOG}`; cây giữ nguyên trước và sau. "
              f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s) — sàn mới, các phép thử mới của phần hai thêm {DELTA} phép thử |")

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-61 sheet grow -------------------------------------------------------------------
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
PREVFULL = git(repo, "rev-parse", PREV).strip()
if HAS_ITEM:
    c.brief(HEADING, "5. Current baseline commit",
            f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit phép thử của phần hai, thêm vào tệp có sẵn `{FILES_ITEM[0]}`; cha là `{PREVFULL}` ghi sổ của lượt {RUN - 1}; {FPKEEP}; "
            f"commit mang đúng cây của commit chuẩn ở bản sao mã, đối chiếu bằng lệnh). Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest).")
    FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phần hai ở `{CODE}`): sự kiện audit của một tenant không lộ sang tenant khác có phép thử ở route liệt kê và ở SELECT thô "
               f"(đỏ trên bản sao giảm nhẹ của lab, đạt trên SQLite và PostgreSQL lab); {KILLED} trên {TOTALM} đột biến bị bắt bằng `q132_mutate.py`, {GREEN} phép đối chứng xanh; "
               f"{words(len(MATRIX_ROWS))} dòng ma trận «{REQUIREMENT}» kèm lượt và commit; ruff đạt. "
               f"Chưa làm: phần ba (thân phản hồi lỗi), phần bốn (văn bản mang lệnh hoặc thẻ HTML), phần năm (quét dòng 3, chờ G-9).")
    FIELD11_REC = (f"Lượt {RUN}: {KILLED} trên {TOTALM} đột biến bị bắt ({words(NPOL)} của chính sách dòng `audit_read` trên lab, {words(NROUTE)} của route liệt kê ở nhánh SQLite), {GREEN} đối chứng xanh; "
                   f"SQLite {SV_P} đạt {SV_S} bỏ qua, lab {LV_P} đạt; sàn mới {FLOOR[0]} ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua); {words(len(MATRIX_ROWS))} dòng ma trận; phép thử đứng trong tệp của module đầu vì phép thử đọc ma trận chỉ nhận bốn tệp module; không fingerprint mới, không migrate.")
else:
    c.brief(HEADING, "5. Current baseline commit",
            f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` giữ `{PREVFULL}` ghi sổ của lượt {RUN - 1} (không commit hạng mục ở lượt này: phép thử của phần hai chưa sẵn sàng khi lấy khóa; "
            f"{FPKEEP}); sàn giữ {OLDFLOOR[0]} thu thập ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua, {OLDFLOOR[3]} subtest) trên cây `{OLDHEAD7}`.")
    FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}): phần hai CHƯA LÀM — tệp phép thử chưa sẵn sàng khi lấy khóa, không commit hạng mục, không chạy test (cây mã bằng cây của sàn `{OLDHEAD7}`). "
               f"Chưa làm: phần hai (sự kiện audit giữa hai tenant), phần ba (thân phản hồi lỗi), phần bốn (văn bản mang lệnh hoặc thẻ HTML), phần năm (quét dòng 3, chờ G-9).")
    FIELD11_REC = (f"Lượt {RUN}: phép thử của phần hai chưa sẵn sàng khi lấy khóa; không commit hạng mục, không đo, bộ mặc định không chạy lại (cây mã bằng cây của sàn); "
                   f"phần hai dời sang lượt {NEXT}.")
assert len(FIELD10) <= 700, len(FIELD10)
assert len(FIELD11_REC) <= 500, len(FIELD11_REC)
c.fact(field10_len=len(FIELD10), field11_len=len(FIELD11_REC))
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/{LABEL}-*` (không kể tệp chứa token); `$W/evidence/AD-61/` (closing-facts-{RUN}.json, labels-{RUN}.txt, hashes-{RUN}.txt, spotcheck-{RUN}.txt); "
        f"công cụ `$W/tmp/r132.py`, `$W/tmp/r132_messages.py`, `$W/tmp/r132_matrix.py`"
        + (f", `$W/tmp/r132_item_message.py`, `$W/tmp/r132_item.sh`, `$W/tmp/r132_lab.sh`, `$W/tmp/r132_mutate.sh`, `$W/tmp/r132_default.sh`, `$W/tmp/q132_mutate.py`" if HAS_ITEM else "") + ".")
if HAS_ITEM:
    HAND15 = (f"Lượt {RUN} viết phần hai: phép thử ở `{CODE}` ({KILLED} trên {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh; {words(len(MATRIX_ROWS))} dòng ma trận; sàn mới {FLOOR[0]}); "
              f"phép thử đứng trong tệp của module đầu, không mở tệp riêng, vì phép thử đọc ma trận của AD-19 chỉ nhận bốn tệp module. "
              f"Lượt {NEXT} viết phần ba (thân phản hồi lỗi của route bốn module; T-06, mức thấp) theo trường 6, 8, 10 và 11 của phiếu; phần năm chờ G-9.")
else:
    HAND15 = (f"Lượt {RUN} không viết được phần hai: tệp phép thử chưa sẵn sàng khi lấy khóa, không commit hạng mục, phần hai DỜI SANG LƯỢT {NEXT}. "
              f"Lượt {NEXT} viết phần hai (sự kiện audit của một tenant không lộ sang tenant khác; T-06, mức thấp) theo trường 6, 8, 10 và 11 của phiếu: phép thử cháy trước, đạt trên SQLite và PostgreSQL lab, dòng ma trận, ruff, bộ mặc định khi số phép thử đổi.")
c.brief(HEADING, "15. Stop, rollback, handoff", HAND15)
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL, GROWN)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN

# --- section 7: the row of AD-61 keeps IN_PROGRESS with a progress clause; the T-06 row gets the progress (the item shape) ---------------
prow = next(r for r in PREV_LED if r.startswith(f"| {ITEM} |"))
P1 = re.search(r"; phần một có phép thử ở `([0-9a-f]{7})` \(lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", prow)
assert P1 and P1.group(1) == OLDHEAD7, P1 and P1.groups()
P1CODE, P1AT, P1DAY = c.fact(part1_head=P1.group(1), part1_at=P1.group(2), part1_day=P1.group(3))["part1_head"], P1.group(2), P1.group(3)
TAIL7 = "; còn phần hai, phần ba, phần bốn và phần năm (chờ G-9) | IN_PROGRESS |"
assert prow.endswith(TAIL7) and c.rows[c._line(f"| {ITEM} |")].endswith(TAIL7), TAIL7
print("old span of the AD-61 row in section 7: " + TAIL7)
if HAS_ITEM:
    TAIL7NEW = (f"; phần hai có phép thử ở `{CODE}` (lượt {AT} ngày {WDAY}: sự kiện audit của một tenant không lộ sang tenant khác ở route liệt kê và ở SELECT thô với chính sách dòng `audit_read`; "
                f"SQLite {SV_P} đạt {SV_S} bỏ qua, PostgreSQL lab {LV_P} đạt, ruff đạt; {KILLED} trên {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh; {words(len(MATRIX_ROWS))} dòng ma trận; sàn mới {FLOOR[0]}); "
                f"còn phần ba, phần bốn và phần năm (chờ G-9) | IN_PROGRESS |")
else:
    TAIL7NEW = f"; phần hai chưa có phép thử ở lượt {RUN} (tệp phép thử chưa sẵn sàng khi lấy khóa), dời sang lượt {NEXT}; còn phần hai, phần ba, phần bốn và phần năm (chờ G-9) | IN_PROGRESS |"
c.swap(f"| {ITEM} |", TAIL7, TAIL7NEW)
if HAS_ITEM:
    T06OLD = "(ghi trong `docs/AMC-THREAT-MODEL-STAGE3.md`, mục 7)"
    assert c.rows[c._line("| T-06 ·")].count(T06OLD) == 1
    print("old span of the T-06 row in section 7: " + T06OLD)
    c.swap("| T-06 ·", T06OLD, T06OLD[:-1] + f"; sự kiện audit của một tenant không lộ sang tenant khác có phép thử từ lượt {AT} ngày {DAY} (route liệt kê và SELECT thô với chính sách dòng `audit_read`; {words(len(MATRIX_ROWS))} dòng ma trận «{REQUIREMENT}»)")

# --- the ledger: counters, floors, fingerprint row (the floor rows move only in the item shape) ------------------------------------------
c.counters(*NEW_COUNTERS, REVIEWNOTE)
k = c._line("| Sàn test |")
FLOOR_ROW_BEFORE = c.rows[k]
KT_BEFORE = c.rows[c._line("| Kiểm thử |")]
if HAS_ITEM:
    HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", FLOOR_ROW_BEFORE)
    assert HEADM and HEADM.group(3) == OLDHEAD7 and [int(x) for x in HEADM.group(5, 6, 7, 8)] == OLDFLOOR, HEADM and HEADM.groups()
    EARLIER = "Trước đó, lượt " + HEADM.group(0).split("chạy lại ở lượt ", 1)[1]
    print("old span of the head of «Sàn test»: " + HEADM.group(0)[:200])
    c.swap("| Sàn test |", HEADM.group(0), f"Mặc định (SQLite): chạy lại ở lượt {SUITE_AT} ngày {SUITE_DAY} trên cây sạch `{CODE}` (phép thử của phần hai AD-61 trong `{FILES_ITEM[0]}`; "
           f"không tệp nào dưới `app/`, `migrations/` hay `catalog/` đổi, fingerprint runtime giữ `{FP}`, không migrate): "
           f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s). "
           f"So với sàn trước đó ({OLDFLOOR[1]} đạt, {OLDFLOOR[2]} bỏ qua): thêm {G0} đạt và {G1} bỏ qua, đều do các phép thử mới của phần hai; lý do ghi ở trường 11 của phiếu AD-61 ở mục 8; sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}. " + EARLIER)
    assert c.rows[c._line("| Sàn test |")].count(EARLIER) == 1
    trust_text(KT_BEFORE)
    KHEAD = re.search(r"Mặc định (\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(lần đạt sàn gần nhất: lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), cây `([0-9a-f]{7})`, (sàn mới[^;]*); ", KT_BEFORE)
    assert KHEAD and (int(KHEAD.group(1)), int(KHEAD.group(2)), int(KHEAD.group(3)), int(KHEAD.group(4))) == tuple(OLDFLOOR) \
        and (KHEAD.group(5), KHEAD.group(6), KHEAD.group(7)) == ("16:44", "18/12/2026", OLDHEAD7), KHEAD.groups() if KHEAD else None  # «lần đạt sàn gần nhất» names the run the floor was last NEW: run 131 on 45abeb3 (not the last re-run)
    print("old span of the head of «Kiểm thử»: " + KHEAD.group(0))
    c.swap("| Kiểm thử |", KHEAD.group(0), f"Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {SUITE_AT} ngày {SUITE_DAY}, cây `{CODE}`, "
           f"sàn mới sau khi thêm các phép thử của phần hai AD-61; lượt {KHEAD.group(5)} ngày {KHEAD.group(6)}, cây `{KHEAD.group(7)}`, {KHEAD.group(8)}; ")
else:
    assert c.rows[c._line("| Sàn test |")] == FLOOR_ROW_BEFORE and c.rows[c._line("| Kiểm thử |")] == KT_BEFORE, "the floor rows must stay as they are without the item commit"
assert c.rows[c._line("| Fingerprint runtime |")] == FPROW_BEFORE, "the row «Fingerprint runtime» stays (no record in this run)"

# --- «Lịch»: the check stamp, the streak, the totals; the review and ra-32 clauses are ASSERTED and stay as run 131 wrote them ----------
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại; trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
assert words_to_number(ACTIVE.group(7)) == ORD_BEFORE
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
SCHED = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); "
                  r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\)", lich)
assert SCHED and (SCHED.group(3), SCHED.group(4), SCHED.group(5), SCHED.group(8), SCHED.group(9)) == ("16", "17", str(NEXT_REVIEW_RUN), "tư", str(NEXT_R32)), SCHED and SCHED.groups()
assert (SCHED.group(1), SCHED.group(2)) == (SCHED.group(6), SCHED.group(7)) == ("16:46", "18/12/2026"), SCHED.groups()  # both written at the head of run 131
GAPSTALE = re.search(r"đi qua lần dừng của vòng lặp \(bản thân lần dừng: từ 14:27 ngày 16/12/2026 đến 13:41 ngày 17/12/2026; ghi ở «Lượt trước»\)", lich)
assert GAPSTALE, "the 1755 parenthetical moved"
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED})"),
        (ACTIVE.group(0), f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
                          f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {ACTIVE.group(8)}, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    assert lich.count(old) == 1, old[:70]
    print("old span of «Lịch»: " + old[:170])
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
lich = c.rows[c._line("| Lịch |")]
assert lich.count(SCHED.group(0)) == 1 and lich.count(GAPSTALE.group(0)) == 1, "the review and ra-32 clauses of «Lịch» stay as run 131 wrote them"

# --- «Việc kế»: the list of closing-script models gains r132.py; the plan sentence moves to part three ----------------------
VK = "| Việc kế |"
CP = "**Checkpoint cho lượt kế"
vk = c.rows[c._line(VK)]
trust_text(vk)
REVCLAUSE = re.search(r"Review quản trị lần thứ 16 viết ở đầu lượt 131 \(.*?lần thứ 17 mở ở đầu lượt 139 \(.*?lần kế \(lần thứ năm\) ở đầu lượt 163 \(", vk)
assert REVCLAUSE, "the review clause of «Việc kế» moved"
MODEL131 = "`$W/tmp/r131.py` cho lượt có review 8 và lần rà 32 ở đầu lượt kèm phần một của AD-61 (bộ đếm đặt lại, khối rà 32 thứ tư ở mục 9 sau khối thứ ba, dòng ma trận bằng script giữ CRLF, sàn mới khi số phép thử đổi; không có commit hạng mục thì các dòng sàn giữ nguyên), "
MODEL132 = "`$W/tmp/r132.py` cho lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt (hai bộ đếm «từ review» và «từ lần rà» mỗi cái cộng một; sàn mới khi số phép thử đổi; không có commit hạng mục thì các dòng sàn giữ nguyên), "
for prefix in (VK, CP):
    row = c.rows[c._line(prefix)]
    assert row.count(MODEL131) == 1, (prefix, row.count(MODEL131))
    print(f"old span of the model list in {prefix}: " + MODEL131[:120] + "…")
    c.swap(prefix, MODEL131, MODEL132 + MODEL131)
VK_PLAN = re.search(r"Việc kế: lượt 132 viết phần hai của `AD-61` \(.*?chờ chủ dự án, không tự quyết;", vk)
assert VK_PLAN, "the plan sentence of «Việc kế» moved"
P1VK = re.search(r"phần một có phép thử ở `([0-9a-f]{7})` từ lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", VK_PLAN.group(0))
assert P1VK and (P1VK.group(1), P1VK.group(2), P1VK.group(3)) == (P1CODE, P1AT, P1DAY), P1VK and P1VK.groups()
print("old span of the «Việc kế» plan: " + VK_PLAN.group(0)[:170])
PLANNEW = (f"Việc kế: lượt {NEXT} viết phần ba của `{ITEM}` (thân phản hồi lỗi của route bốn module; T-06, mức thấp) theo các trường 8, 10 và 11 của phiếu ở mục 8 "
           f"(phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}, phần hai có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;" if HAS_ITEM else
           f"Việc kế: lượt {NEXT} viết phần hai của `{ITEM}` (sự kiện audit của một tenant không lộ sang tenant khác; T-06, mức thấp) theo các trường 8, 10 và 11 của phiếu ở mục 8 "
           f"(phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}; phần hai chưa sẵn sàng ở lượt {RUN}, không commit hạng mục); phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết;")
c.swap(VK, VK_PLAN.group(0), PLANNEW)

# --- three stale sentences the read of this run found: one at the end of «Việc kế», two in the risk table of section 11 (not a protected section).
# Each is verified in the ledger of PREV above (the facts block of the read); the old sentence is printed before the swap; nothing else of section 11 changes. -----
VKOLD4 = "đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi."
VKNEW4 = (f"đề xuất G-10 chờ chủ dự án; `AD-61` đang làm, phần nào phụ thuộc đề xuất đó thì ghi rõ là chờ chủ dự án "
          f"(sửa ở lượt {RUN} theo bản đọc trọn sổ: câu cũ «`AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi» hết đứng từ khi hạng mục bắt đầu làm).")
print("old sentence at the end of «Việc kế» (finding of the read): " + VKOLD4)
c.swap(VK, VKOLD4, VKNEW4)
RISK59, RISKPG = "| SAA-05 ở sandbox (AD-08, lượt 10:32):", "| Docker Desktop bị «Reset to factory defaults»"
RISKOLD5 = "AD-59 mở ở mục 7 cho phần ngoài tín hiệu nghiệm thu của module, còn mở (sửa ở lượt 99)"
RISKNEW5 = (f"AD-59 mở ở mục 7 cho phần ngoài tín hiệu nghiệm thu của module và đóng ở mức L3 trong lab ở lượt {AD59_RUN} "
            f"(sửa ở lượt {RUN} theo bản đọc trọn sổ: câu cũ còn nói «còn mở» dù cùng dòng đã ghi lần đóng)")
RISKOLD6 = "bộ PostgreSQL đầy đủ chưa chạy lại trên lab mới"
RISKNEW6 = (f"bộ PostgreSQL đầy đủ chạy lại trên lab dựng lại ở lượt {int(PG_RUN)} ({PG_FROM} đến {PG_TO} ngày {PG_DAY} trên cây `{PG_TREE}`; số đo ở dòng «Bộ đầy đủ có PostgreSQL» và ở checkpoint; "
            f"sửa ở lượt {RUN} theo bản đọc trọn sổ: câu cũ «chưa chạy lại trên lab mới» hết đứng)")
h11 = c._line("## 11. ")
OLD11 = list(c.rows[h11:next(i for i in range(h11 + 1, len(c.rows)) if c.rows[i].startswith("## "))])
print("old sentence of the SAA-05 risk row (finding of the read): " + RISKOLD5)
c.swap(RISK59, RISKOLD5, RISKNEW5)
print("old sentence of the Docker risk row (finding of the read): " + RISKOLD6)
c.swap(RISKPG, RISKOLD6, RISKNEW6)
h11 = c._line("## 11. ")
NEW11 = c.rows[h11:next(i for i in range(h11 + 1, len(c.rows)) if c.rows[i].startswith("## "))]
assert len(NEW11) == len(OLD11) and sum(a != b for a, b in zip(OLD11, NEW11)) == 2, [a[:60] for a, b in zip(OLD11, NEW11) if a != b]
assert c.rows[c._line(RISK59)].rstrip().endswith(RISKNEW5 + " |") and c.rows[c._line(RISKPG)].rstrip().endswith(RISKNEW6 + " |"), "a repaired risk row does not end with its new sentence"
assert c.rows[c._line(VK)].rstrip().endswith(VKNEW4 + " |"), "«Việc kế» does not end with its new sentence"

# --- «Kế tiếp»: the run-131 segment stays; the run-132 segment is appended ------------------------------------------------------------
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
K32 = "Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026, lần thứ hai ở lượt 08:27 ngày 13/12/2026, lần thứ ba ở lượt 22:04 ngày 14/12/2026 và lần thứ tư ở lượt 16:46 ngày 18/12/2026: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án."
assert knext.count(K32) == 1, "the ra-32 history of «Kế tiếp» moved"
knext = c.rows[c._line(KE)]
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and OLDHEAD7 in LASTSEG and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
SEG132 = (f"; Lượt {RUN} ({AT}): phần hai của AD-61 có phép thử ở `{CODE}` ({words(len(MATRIX_ROWS))} dòng ma trận «{REQUIREMENT}»; SQLite {SV_P} đạt {SV_S} bỏ qua, lab {LV_P} đạt; {KILLED} trên {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh; sàn mới {FLOOR[0]})" if HAS_ITEM else
          f"; Lượt {RUN} ({AT}): phép thử của phần hai chưa sẵn sàng, không commit hạng mục (phần hai dời sang lượt {NEXT})")
print("old tail of «Kế tiếp»: " + LASTSEG)
c.tail(KE, LASTSEG, LASTSEG + SEG132)

# --- the checkpoint ----------------------------------------------------------------------------------------------------------------------
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 132 viết phần hai của `AD-61` \(.*?các phần phụ thuộc G-9, G-10 ghi rõ chờ chủ dự án;", cp)
LICHCP = re.search(r"Lịch: ứng dụng báo `enabled` (\d), `active` ở đầu lượt (\d+) và lượt (\d+) \(lượt thứ ([\w ]+?) liên tiếp\), trước đó `paused` ở đầu lượt (\d+)", cp)
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEGINOLD = "Bắt đầu bằng: phiếu `AD-61` ở mục 8 (trường 8, 10 và 11 của phần hai), `$W/tmp/r131.py` (lượt có review 8 kèm lần rà 32 ở đầu lượt kèm phần một của hạng mục), "
FILESLIST = "`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, bốn tệp phép thử `tests/test_support_desk.py`, `tests/test_commercial.py`, `tests/test_billing.py`, `tests/test_influence.py`. Việc dang:"
NEXTSENT = "lần thứ 17 và lần rà 32 lần kế mở ở đầu lượt 139 và 163"
PGRUN = "bộ PostgreSQL đầy đủ chạy lại ở lượt 128 (04:56 đến 05:47 ngày 18/12/2026 trên cây `b17a914`: 1310 đạt, 3 lỗi đã biết của AD-44, 6 bỏ qua; ghi ở dòng «Bộ đầy đủ có PostgreSQL»)."
assert PRIO and LICHCP and cp.count(AUTOCHECK) == 1 and cp.count(BEGINOLD) == 1 and cp.count(NEXTSENT) == 1 and cp.count(PGRUN) == 1, \
    (bool(PRIO), bool(LICHCP), cp.count(AUTOCHECK), cp.count(BEGINOLD), cp.count(NEXTSENT), cp.count(PGRUN))
assert (LICHCP.group(2), LICHCP.group(3)) == (str(values[0] - 1), str(values[0])) and words_to_number(LICHCP.group(4)) == ORD_BEFORE, LICHCP.groups()
assert f"từ lượt {P1AT} ngày {P1DAY}" in PRIO.group(0), "the priority sentence names the stamp of the part-one tests"
PRIO_NEW = (f"Việc ưu tiên: lượt {NEXT} viết phần ba của `{ITEM}` (thân phản hồi lỗi của route bốn module; phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}, phần hai có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}: "
            f"sự kiện audit của một tenant không lộ sang tenant khác, {KILLED} trên {TOTALM} đột biến bị bắt, {GREEN} đối chứng xanh, {words(len(MATRIX_ROWS))} dòng ma trận, sàn mới {FLOOR[0]}; "
            f"phần ba và phần bốn theo các trường 8, 10 và 11 của phiếu; phần năm chờ G-9), các phần phụ thuộc G-9, G-10 ghi rõ chờ chủ dự án;" if HAS_ITEM else
            f"Việc ưu tiên: lượt {NEXT} viết phần hai của `{ITEM}` (chưa sẵn sàng ở lượt {RUN}: tệp phép thử lấy từ commit chuẩn của bản sao mã theo tệp đóng băng khi có; "
            f"phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}), theo các trường 8, 10 và 11 của phiếu: phép thử cháy trước (đỏ trên bản sao giảm nhẹ), đạt trên SQLite và PostgreSQL lab, "
            f"dòng ma trận mới kèm lượt và commit, ruff, bộ mặc định chỉ khi số phép thử đổi; phần phụ thuộc G-9, G-10 ghi rõ chờ chủ dự án;")
BEGINNEW = (FILLED["checkpoint_notes"] + " Bắt đầu bằng: phiếu `AD-61` ở mục 8 (trường 8, 10 và 11 của phần " + ("ba" if HAS_ITEM else "hai") + "), "
            f"`$W/tmp/r132.py` (lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt" + ("" if HAS_ITEM else " — không có commit hạng mục") + "), "
            "`$W/tmp/r131.py` (lượt có review 8 kèm lần rà 32 ở đầu lượt kèm phần một của hạng mục), ")
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (PRIO.group(0), PRIO_NEW),
        (LICHCP.group(0), f"Lịch: ứng dụng báo `enabled` {LICHCP.group(1)}, `active` ở đầu lượt {values[0]} và lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp), trước đó `paused` ở đầu lượt {LICHCP.group(5)}"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        (BEGINOLD, BEGINNEW)):
    assert cp.count(old) == 1, old[:70]
    print("old span of the checkpoint: " + old[:170])
    c.swap(CP, old, new)
if HAS_ITEM:  # the test files to read first gain the file part three extends; the same sentence of the checkpoint names both parts
    FILESLIST_NEW = "`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, năm tệp phép thử `tests/test_error_response_hygiene.py`, `tests/test_support_desk.py`, `tests/test_commercial.py`, `tests/test_billing.py`, `tests/test_influence.py`. Việc dang:"
    NCM2OLD = f"phép thử của phần một có từ lượt {P1AT} ngày {P1DAY}; quyết định thiết kế ở lưu trữ phần B."
    assert cp.count(FILESLIST) == 1 and cp.count(NCM2OLD) == 1, (cp.count(FILESLIST), cp.count(NCM2OLD))
    print("old span of the checkpoint (files; parts): " + FILESLIST[:120] + " … | " + NCM2OLD)
    c.swap(CP, FILESLIST, FILESLIST_NEW)
    c.swap(CP, NCM2OLD, f"phép thử của phần một có từ lượt {P1AT} ngày {P1DAY} và phép thử của phần hai có từ lượt {AT} ngày {WDAY}; quyết định thiết kế ở lưu trữ phần B.")
CPNEW = c.rows[c._line(CP)]
assert FILLED["checkpoint_notes"] in CPNEW and NEXTSENT in CPNEW and PGRUN in CPNEW
assert f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW and CPNEW.count(MODEL132) == 1
assert "chưa chạy lại trên lab dựng lại" not in CPNEW
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"

# --- «Hạng mục đang làm» ------------------------------------------------------------------------------------------------------------------
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
HDOLD = f"Review quản trị lần thứ 16 và lần rà 32 lần thứ tư viết ở đầu lượt {RUN - 1}; phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}. Việc kế: lượt {RUN} viết phần hai của `{ITEM}` (sự kiện audit giữa hai tenant) theo phiếu."
assert hd.count(HDOLD) == 1, "the plan sentence of «Hạng mục đang làm» moved"
print("old span of «Hạng mục đang làm»: " + HDOLD)
HDNEW = (f"Phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}; phần hai có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}. "
         f"Việc kế: lượt {NEXT} viết phần ba của `{ITEM}` (thân phản hồi lỗi của route bốn module) theo phiếu." if HAS_ITEM else
         f"Review quản trị lần thứ 16 và lần rà 32 lần thứ tư viết ở đầu lượt {RUN - 1}; phần một có phép thử ở `{P1CODE}` từ lượt {P1AT} ngày {P1DAY}; phần hai chưa sẵn sàng ở lượt {RUN}, dời sang lượt {NEXT}. "
         f"Việc kế: lượt {NEXT} viết phần hai của `{ITEM}` (sự kiện audit giữa hai tenant) theo phiếu.")
c.swap(HD, HDOLD, HDNEW)
if HAS_ITEM:  # «chưa có mã sản phẩm» stays true: the item adds tests and matrix rows only
    NCM1 = "quét dòng 3 — độ rộng chờ G-9; chưa có mã sản phẩm — hạng mục chỉ thêm phép thử và dòng ma trận)"
    assert c.rows[c._line(HD)].count(NCM1) == 1, c.rows[c._line(HD)].count(NCM1)

# --- «Lượt trước»: the story of this run, the carried lists with counts re-read AFTER the swaps, the findings of the read -------------
NEW_VK, NEW_HD, NEW_LICH = c.rows[c._line(VK)], c.rows[c._line(HD)], c.rows[c._line("| Lịch |")]
OLDLP = c.rows[c._line("| Lượt trước |")]
trust_text(OLDLP)
SEG = OLDLP[OLDLP.index("Chỉ báo, chưa sửa"):]
SEG = SEG[:SEG.index("Ứng dụng báo lịch `enabled`")].rstrip()
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
PGRUNM = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", OLDLP)
assert PGRUNM, "the carried report about the full PostgreSQL suite is not where it was"
M131 = OLDLP[OLDLP.index("Mới báo ở lượt này, chưa sửa: ") + len("Mới báo ở lượt này, chưa sửa: "):OLDLP.index("Chỉ báo, chưa sửa")].strip()
assert M131.startswith("hai quy ước đếm khác nhau của cửa sổ review") and M131.endswith("không được trộn khi viết review)."), M131[:90]  # the one new report of run 131
assert SEG.count("Bản đọc vẫn báo, chưa sửa: ") == 1
SEG = SEG.replace("Bản đọc vẫn báo, chưa sửa: ", f"Bản đọc vẫn báo, chưa sửa: {M131[:-1]}; ", 1)  # carried into the standing list: the story before «Chỉ báo» is rewritten every run
DUP = {"dup_ad070809": [NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("09:45 ngày 13/12/2026", "11:07 ngày 13/12/2026", "14:04 ngày 13/12/2026")],
       "dup_ad575860": [NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")],
       "dup_stage": NEW_VK.count("15:21 ngày 13/12/2026"), "sqlite_hd": NEW_HD.count("mục tiêu SQLite"),
       "pg_sentence": sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")), "pg_rerun_run": PGRUNM.group(1),
       "streak_sentence": NEW_LICH.count("sau một lượt liên tiếp báo tạm dừng")}
c.fact(**DUP)
assert all(n == 2 for n in DUP["dup_ad070809"] + DUP["dup_ad575860"]) and DUP["dup_stage"] == 2, DUP
assert DUP["sqlite_hd"] == 0 and DUP["pg_sentence"] == 1 and DUP["streak_sentence"] == 1, DUP
BI = next(i for i, r in enumerate(c.rows) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))
BCOLS = len(re.sub(r"`[^`]*`", "", c.rows[BI]).strip().strip("|").split("|"))
BODYN = []
for r in c.rows[BI + 2:]:
    if not r.startswith("|"):
        break
    BODYN.append(len(re.sub(r"`[^`]*`", "", r).strip().strip("|").split("|")))
BADN = c.fact(blocker_bad=BODYN.count(BCOLS - 1), blocker_cells=BCOLS - 1)["blocker_bad"]
assert BADN == 10, (BADN, BCOLS)
DEC12 = int(re.search(r"số «(\d+) quyết định ở lưu trữ phần B»", SEG).group(1))
diB = next(i for i, r in enumerate(c.arows) if r.startswith("| Ngày | Việc quyết |"))
DBEFORE = sum(1 for r in c.arows[diB + 2:] if r.startswith("| ") and "AD-59" in r.split("|")[2])
c.fact(decisions_ad59_before=DBEFORE, decisions_row_carried=DEC12)

STORY = (f"Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Không có review ở đầu lượt này: review quản trị lần thứ 16 và lần rà 32 lần thứ tư đã viết ở đầu lượt {RUN - 1}, "
         f"lần thứ 17 và lần rà 32 lần thứ năm mở ở đầu lượt {NEXT_REVIEW_RUN} và {NEXT_R32}. "
         + (f"Phần hai của `AD-61` có phép thử ở `{CODE}`: sự kiện audit của một tenant không lộ sang tenant khác ở route liệt kê và ở SELECT thô với chính sách dòng `audit_read` (đỏ trên bản sao giảm nhẹ của lab, SQLite {SV_P} đạt {SV_S} bỏ qua, PostgreSQL lab {LV_P} đạt, ruff đạt); "
            f"{KILLED} trên {TOTALM} đột biến bị bắt bằng `q132_mutate.py` ({words(NPOL)} đột biến của chính sách dòng áp trên bản sao `amc_test_r132_*` của lab — lab không bị đột biến, trong đó đột biến bỏ chính sách chỉ phép đối chứng bắt được; "
            f"{words(NROUTE)} đột biến của route liệt kê đổi trong bộ nhớ và bị bắt ở nhánh SQLite), {GREEN} phép đối chứng xanh; {words(len(MATRIX_ROWS))} dòng ma trận «{REQUIREMENT}» kèm lượt và commit; "
            f"phép thử đứng trong tệp của module đầu, không mở tệp riêng, vì phép thử đọc ma trận của AD-19 chỉ nhận bốn tệp module; "
            f"bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn mới — các phép thử mới của phần hai thêm {DELTA} phép thử; "
            f"không fingerprint mới (phép thử nằm ngoài phạm vi), không migrate. Phép thử, phép đo đột biến và công cụ chốt do phiên chính viết và chứng minh trên bản sao nháp trước khi lấy khóa (không có tác tử phép thử hay tác tử công cụ chốt nào trong lượt này). " if HAS_ITEM else
            f"Phép thử của phần hai của `AD-61` chưa sẵn sàng khi lấy khóa: không commit hạng mục, không chạy test (cây mã bằng cây của sàn `{OLDHEAD7}`), phần hai dời sang lượt {NEXT}; không fingerprint mới, không migrate. ")
         + f"{READ_TEXT}. "
         + FILLED["story_tail"].rstrip() + " ")
c.replace("| Lượt trước |", f"| Lượt trước | {STORY}{SEG} Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |")

# --- the guard line, the facts file, the tally fold, the write ----------------------------------------------------------------------------
if os.environ.get("R132_RED_GUARD") == "1":  # rehearsal of the red path «protected» only: the fault is written by THIS tool, so it reaches the guard
    h3 = c._line("## 3. ")
    end3 = next(i for i in range(h3 + 1, len(c.rows)) if c.rows[i].startswith("## "))
    k3 = next(i for i in range(h3 + 1, end3) if c.rows[i].strip())  # the first text line INSIDE the protected section (it holds no table row)
    assert not c.rows[k3].startswith("## "), c.rows[k3][:40]
    trust_text(c.rows[k3])
    c.rows[k3] = c.rows[k3].rstrip() + " (câu sửa bất hợp pháp của đường đỏ)"
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items), DONE)
FACTS = {"run": RUN, "label": LABEL, "item_code": ITEM, "at": AT, "day": DAY, "write_day": WDAY, "shape": SHAPE, "has_item": HAS_ITEM,
         "head": (CODE if HAS_ITEM else PREV), "prev": PREV, "files_item": FILES_ITEM, "tests_item": TESTS_ITEM, "requirement": REQUIREMENT,
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "lock_at": LOCK, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": tb},
         "schedule": {"next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32, "review_clause": "asserted, not moved", "lich_clause": SCHED.group(0)},
         "item": ({"sqlite": [SV_P, SV_S], "sqlite_passed": SV_P, "sqlite_skipped": SV_S, "sqlite_seconds": SVSEC, "lab": [LV_P], "lab_passed": LV_P, "lab_seconds": LVSEC.replace(".", ","),
                   "kills": KILLED, "total_mut": TOTALM, "controls_green": GREEN, "floor_collected": FLOOR[0], "floor_passed": FLOOR[1], "floor_skipped": FLOOR[2], "floor_failed": 0,
                   "floor_subtests": FLOOR[3], "floor_delta": DELTA, "default_seconds": A["seconds"].replace(".", ","),
                   "mutations": {"killed": KILLED, "total": TOTALM, "controls_green": GREEN, "controls_total": TOTALC,
                                 "classes": {"policy_open": NOPEN, "policy_dropped": NDROP, "route": NROUTE}, "log": MUTLOG},
                   "floor": {"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "delta": DELTA, "delta_passed": G0, "delta_skipped": G1, "old": OLDFLOOR, "old_head": OLDHEAD7},
                   "new_functions": NEWFN, "matrix_rows": len(MATRIX_ROWS)} if HAS_ITEM else None),
         "read": READF,
         "repairs": {"count": 3, "vk_tail": VKNEW4, "risk_saa05": RISKNEW5, "risk_docker": RISKNEW6, "carried_new_report": M131},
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
