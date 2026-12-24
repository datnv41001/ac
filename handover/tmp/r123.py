"""Run 123 (AD-59i, item AD-59): the closing script of a PAGE RUN with MANAGEMENT REVIEW 15 at the head of the run and an
ERRATUM row for the journal row of run 122. Three things happen in this run: (A) review 8 No. 15 (its text is NOT written
here: $W/tmp/r123_review_text.py <repo> <W> <AT> regenerates tmp/r123-review.txt (12 lines), r123-review-window-row.txt and
r123-review-numbers.json right before the dry run; r123_c.sh runs it; every value of the numbers JSON is registered with
c.fact), inserted at the TOP of archive part A above review 14, and the window row directly above review 14's window row of
part D; the counter «từ review 8» resets to 0, «Lịch» opens review 16 at run 131, the checkpoint keeps «lần rà 32 kế (lần thứ
tư) ở đầu lượt 131»; (B) the PAGE of part three of `#/billing` (sections «Thanh toán giả định», «Hoàn tiền», «Nhắc nợ») with
the FOURTH Chromium journey: the sheet amendment (fields 8 and 11) and the item commit (exactly four files) exist before this
script; NO fingerprint is recorded anywhere (three checks APPROVED, no append log, the record keeps 221 with
`e7000ae9da77…` the newest); NO migrate; the floor KEEPS its numbers (1310/794/516/43 at `c054c7b`), the head of «Sàn test»
is NOT moved and one archive measurement row says «sàn không đổi số»; counters, schedule, «Lượt trước», «Hạng mục đang làm»,
«Việc kế», «Kế tiếp», the checkpoint, the sheet (fields 5, 10, 11, 14, 15), the section 7 row, the journal row of part A, two
measurement rows and one lesson are updated; (C) an ERRATUM row (six cells, like run 116's) for the journal row of run 122:
its «Commit» cell says «hai tệp phép thử đã có» while `git show --name-status c054c7b` shows ONE existing test file modified
(tests/test_billing.py) and one added (tests/test_billing_payments.py), 12 files in all; the counts are taken from Git by
this script; the committed row is not edited (the archive only gains lines).
(D) THE REPAIRS OF THE FULL READ of the ledger (a read-only reader; every finding checked by command by the main session before
the swap): the stale measurement label of «Lab»; the file list of `c054c7b` in «Sàn test» (it omitted
`migrations/registry-runtime.lock.json`); two sentences of the checkpoint (the blocker table has ten malformed rows, not one;
one English word) and the plan clause of «Hạng mục đang làm» (names review 16 and the fourth 32-run review). «Lượt trước»
carries the open reports of run 122 forward with the counts taken again by command, and names the three subagents of the run
with the usage read from the copies of their metadata files. Nothing under sections 1, 3, 4, 5, 6 and 10 changes.
Every number is read by command from Git, the files, the clone or the logs of the run (prefix `AD-59i`). Usage:
r123.py <repo> <W> [--dry] [--suite-running]"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
RUNNING = "--suite-running" in sys.argv[3:] or os.environ.get("MODE") == "running"
REHEARSAL = os.environ.get("REHEARSAL") == "1"  # the rehearsal commits the placeholder page: the real-run page asserts are gated
PLACEHOLDER = os.environ.get("PLACEHOLDER") == "1"  # the rehearsal's placeholder page files and observations
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM = "AD-59i", "5e78f8f", "AD-59"
RELEASE = "AD-59h-release.log"  # the release log of run 122, the run before this one (the gap is measured from its release)
FILES = ["app/static/billing-desk.js", "app/static/billing-desk.css", "app/static/index.html", "tests/browser_billing.py"]
E7000 = "e7000ae9da77b0bbb9b1b9d0fe8515797105782ac5a8d20bc7857c11efd9cdff"  # asserted from the lock record (the kept fingerprint)
FLOOROLD = [1310, 794, 516, 43]  # the floor of run 122: the default suite of this run must equal it (asserted from the log and the ledger)
ITEM122 = "c054c7b"  # checked against the run-122 journal row before the erratum quotes it
LESSON_TEXT = ("Đếm về tệp lấy bằng lệnh (`git show --name-status`), không bằng trí nhớ: dòng nhật ký của lượt 122 ghi «hai tệp phép thử đã có» "
               "trong khi commit thật sửa MỘT tệp phép thử đã có và thêm tệp phép thử mới của phần ba — sai một từ, thấy được chỉ khi đối chiếu commit; "
               "lượt 123 ghi dòng đính chính theo mẫu của lượt 116 và dòng đã commit không sửa (lưu trữ chỉ thêm dòng). Lượt 123.")
c = Closing(repo, W, DRY, "r123")
AT_ENV = os.environ.get("AT")  # r123_c.sh passes the same AT it gave r123_review_text.py
c.fact(at_env=AT_ENV or "")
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


def find_observations():
    """The observations JSON of the FOURTH journey (the page of part three): under $W/evidence/AD-59/screens-123/ first (the
    under-lock journey run), then under $W/tmp/r123-w (the page agent). The other three journeys write their own files into
    the same folder, and sorted() would put journey 1's «browser-observations.json» LAST («.» sorts after «-»), so the
    name is given here; never the last of a sorted list."""
    for base in (W / "evidence" / "AD-59" / "screens-123", W / "tmp" / "r123-w"):
        hits = sorted(base.rglob("browser-observations-payments*.json")) if base.exists() else []
        if hits:
            return hits[-1]
    raise AssertionError("no browser-observations-payments JSON found under evidence/AD-59/screens-123 or tmp/r123-w")


# --- the review of the head of the run: the texts of the main session, the numbers registered one by one --------------------------------
TT = W / "tmp"
REVIEW = (TT / "r123-review.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")
assert len(REVIEW) == 12, len(REVIEW)  # header, «Phạm vi», ten numbered paragraphs
assert REVIEW[0].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 15)") and "lượt 123" in REVIEW[0] and "17/12/2026" in REVIEW[0], REVIEW[0][:120]
assert REVIEW[1].startswith("Phạm vi:"), REVIEW[1][:60]
NUMBERS = json.loads((TT / "r123-review-numbers.json").read_text(encoding="utf-8"))
c.fact(**{f"rv_{k}" if k[0].isdigit() else k: v for k, v in NUMBERS.items()})
LOCKLESS, ERR3, FLOOD = NUMBERS["lockless"], NUMBERS["error_arrivals"], NUMBERS["flood_arrivals"]  # the lockless runs between 121 and 122
assert int(ERR3) + int(FLOOD) == int(LOCKLESS), (ERR3, FLOOD, LOCKLESS)  # three arrivals with the same environment error, then the stop state
for n, para in enumerate(REVIEW[2:], start=1):
    assert para.startswith(f"{n}. **"), para[:40]  # «1. **Giá trị đã tạo.** …» to «10. **Đổi cách làm từ lượt này.** …»
trust_text(*REVIEW)
MAT = re.search(r"\(lần thứ (\d+)\) · viết lúc (\d\d:\d\d) ngày (\d\d)/(\d\d)/(\d{4}) ở đầu lượt (\d+)", REVIEW[0])
assert MAT and MAT.group(1) == "15" and MAT.group(3, 4, 5) == ("17", "12", "2026") and MAT.group(6) == "123", MAT and MAT.groups()
AT = MAT.group(2)  # the «viết lúc» stamp the review text itself carries (r123_review_text.py wrote it with the closing's AT)
c.fact(at=AT)
if AT_ENV and AT_ENV != AT:
    print(f"WARNING: the standing review text was written at {AT}, not at this run's AT {AT_ENV} (r123_review_text.py did not run or failed); "
          f"the closing uses the text's own stamp {AT} everywhere")
assert re.fullmatch(r"\d\d:\d\d", AT), AT
RVNO = c.fact(review_no=15, review_run=123, prev_review_run=115, next_review_no=16, next_review_run=131)["next_review_run"]
c.review(REVIEW)  # the top of archive part A, above review 14, blank line after
BLOCKOK = bool(MAT)  # the header is in the library's «viết lúc HH:MM ngày DD/MM/YYYY» shape (asserted above)
print("review header form: library-shape (viết lúc " + AT + " ngày 17/12/2026 ở đầu lượt 123) — the library's schedule check reads it")

# --- the window row of the review, directly above review 14's window row of part D ------------------------------------------------------
WR = (TT / "r123-review-window-row.txt").read_text(encoding="utf-8").strip()
assert WR.startswith("| Cửa sổ tám lượt của review quản trị lần thứ 15") and WR.endswith("|") and WR.count(" | ") == 1, WR[:80]
trust_text(WR)
one14 = [i for i, r in enumerate(c.arows) if r.startswith("| Cửa sổ tám lượt của review quản trị lần thứ 14")]
assert len(one14) == 1, one14
c.arows[one14[0]:one14[0]] = [WR]

# --- the three subagents of this run: usage read from the copies of their metadata files (r123m_agentmeta.py); all finished BEFORE the lock
def agent_meta(short):
    """totalTokens and totalToolUseCount of one finished subagent, from the copy of its metadata.json; an agent dead on the usage
    limit reports totalTokens null, so the assert refuses it instead of letting a null into the ledger."""
    path = TT / f"r123-{short}-agent-meta.json"
    assert path.exists(), f"the usage file of the {short} agent is missing: {path.name}"
    meta = json.loads(path.read_text(encoding="utf-8"))
    tokens, uses = meta.get("totalTokens"), meta.get("totalToolUseCount")
    assert meta.get("status") == "completed" and isinstance(tokens, int) and isinstance(uses, int), (short, meta.get("status"), tokens, uses)
    return c.fact(**{f"ag_{short}_tokens": tokens, f"ag_{short}_tools": uses})


AG = {short: agent_meta(short) for short in ("reader", "page", "records")}
AGTOTAL = c.fact(ag_tokens=sum(a[f"ag_{s}_tokens"] for s, a in AG.items()), ag_tools=sum(a[f"ag_{s}_tools"] for s, a in AG.items()))

# --- repairs of the full read (D in the docstring): rows outside the protected sections, each anchor counted before the swap --------------------
# (D1) «Sàn test»: the file list of the floor entry of c054c7b gains the file it omitted; the counts come from the list and from Git
SANTRE = re.compile(r"trên cây sạch `" + ITEM122 + r"` \((.*?)\): (\d+) phép thử thu thập")
PATHRE = re.compile(r"`([\w./-]+\.[a-z]+)`")


def sant_files(row):
    found = SANTRE.search(row)
    assert found and "fingerprint runtime `" + E7000[:12] + "`" in found.group(1), found and found.group(1)[-90:]
    return len(PATHRE.findall(found.group(1)))


SANT_BEFORE = c.fact(sant_files_before=sant_files(c.rows[c._line("| Sàn test |")]))["sant_files_before"]
NS122 = [line.split("\t") for line in git(repo, "show", "--name-status", "--format=", ITEM122).split("\n") if line.strip()]
assert ["M", "migrations/registry-runtime.lock.json"] in NS122, NS122  # Git names the file the list omits
S4OLD = "`tests/test_billing.py`, fingerprint runtime `" + E7000[:12] + "`"
assert c.rows[c._line("| Sàn test |")].count(S4OLD) == 1, "the end of the file list of c054c7b in «Sàn test» moved"
c.swap("| Sàn test |", S4OLD, "`tests/test_billing.py`, `migrations/registry-runtime.lock.json`, fingerprint runtime `" + E7000[:12] + "`")
SANT_AFTER = c.fact(sant_files_after=sant_files(c.rows[c._line("| Sàn test |")]))["sant_files_after"]
assert SANT_AFTER == len(NS122) == SANT_BEFORE + 1, (SANT_AFTER, len(NS122), SANT_BEFORE)  # the list now names every file of the commit
# (D2) «Lab»: the measurement label of 15/12 stood in front of a billing line that carries events of 17/12; it moves to the items it measured
LABROW_BEFORE = c.rows[c._line("| Lab |")]
LAB1OLD = "Đo ở lượt 13:58 ngày 15/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; hai dòng migration"
LAB2OLD = "dòng báo giá và hợp đồng ở mức 4, đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60t-lab-versions.log`), `amc-auto-model` không chạy"
assert LABROW_BEFORE.startswith("| Lab | Lab dựng lại từ rỗng lúc 13:47 ngày 17/12/2026") and LABROW_BEFORE.count(LAB1OLD) == 1 and LABROW_BEFORE.count(LAB2OLD) == 1, "the anchors of «Lab» moved"
c.swap("| Lab |", LAB1OLD, "`amc-auto-pg` đang chạy trên loopback (lược đồ 27; hai dòng migration")
c.swap("| Lab |", LAB2OLD, "dòng báo giá và hợp đồng ở mức 4; bản đo đầy đủ này lấy lúc 13:58 ngày 15/12/2026 bằng lệnh từ các bảng phiên bản của lab (`$W/logs/AD-60t-lab-versions.log`), "
                          "trước lần lab dựng lại từ rỗng ghi ở đầu dòng này), `amc-auto-model` không chạy")
LAB_FIXED = c.rows[c._line("| Lab |")] != LABROW_BEFORE and "Đo ở lượt 13:58" not in c.rows[c._line("| Lab |")]
# (D3) the blocker table of section 11: its malformed rows counted by command (pipes outside code spans), the header gives the column count
BI = next(i for i, r in enumerate(c.rows) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))


def cells(row):
    return len(re.sub(r"`[^`]*`", "", row).strip().strip("|").split("|"))


BCOLS = c.fact(blocker_cols=cells(c.rows[BI]))["blocker_cols"]
BODY = []
for r in c.rows[BI + 2:]:  # the separator row sits under the header
    if not r.startswith("|"):
        break
    BODY.append(cells(r))
assert BODY and set(BODY) <= {BCOLS - 1, BCOLS}, (BODY, BCOLS)  # every body row has all columns or exactly one cell fewer
BAD = c.fact(blocker_bad=BODY.count(BCOLS - 1), blocker_good=BODY.count(BCOLS), blocker_head_pos=BODY.index(BCOLS - 1) + 1, blocker_cells=BCOLS - 1)
assert BAD["blocker_bad"] >= 2 and BAD["blocker_head_pos"] == 2 and BAD["blocker_good"] == 1, BAD  # ten malformed rows from the second one on

# --- facts: Git (the item commit on top of the sheet commit on top of the records of run 122) ------------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 123 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 part three page:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> 5e78f8f"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(FILES)})
DIFFJ = git(repo, "diff", f"{PREV}..{CODEFULL}", "--numstat", "--", "tests/browser_billing.py").strip()
ADDS_J, DELES_J = (int(x) for x in DIFFJ.split("\t")[:2]) if DIFFJ else (0, 0)
assert DELES_J == 0, (ADDS_J, DELES_J)  # the journey file only ever grows
REMOVED_J = [line[1:].rstrip("\r") for line in git(repo, "diff", "-U0", f"{PREV}..{CODEFULL}", "--", "tests/browser_billing.py").split("\n")
             if line.startswith("-") and not line.startswith("---")]
assert not REMOVED_J, REMOVED_J
OLD_J = git(repo, "show", f"{PREV}:tests/browser_billing.py").replace("\r\n", "\n")
NEW_J = (repo / "tests/browser_billing.py").read_text(encoding="utf-8").replace("\r\n", "\n")
MARK_J = '@pytest.mark.parametrize("api", ["sqlite"], indirect=True)'  # the three committed journeys stay byte-identical from here on
assert MARK_J in OLD_J and NEW_J[NEW_J.index(MARK_J):].startswith(OLD_J[OLD_J.index(MARK_J):]), "the three existing journeys stay byte-identical"
JOURNEYS = len(re.findall(r"^def (test_\w+)", NEW_J, re.M))
if PLACEHOLDER:
    assert JOURNEYS == 3, JOURNEYS  # no fourth journey yet
else:
    assert JOURNEYS == 4, JOURNEYS  # the real page: exactly one journey appended
    DESK = (repo / "app/static/billing-desk.js").read_text(encoding="utf-8")
    INDEX = (repo / "app/static/index.html").read_text(encoding="utf-8")
    for key in ("billing-payments", "billing-refunds", "billing-dunning"):  # the three containers of part three
        assert key in DESK or key in INDEX, key
assert ADDS_J >= 1, ADDS_J
c.fact(files_count=len(FILES), journeys=JOURNEYS, journey_append=ADDS_J, journey_deletions=DELES_J, billing_versions=[1, 2, 3, 4], review15=15, px=[1440, 820, 390])
# the sheet was amended and committed BEFORE the page: its rows name the time of that commit, not the time of this write
SHEET_STAMP = git(repo, "show", "-s", "--format=%ci", SHEET_COMMIT).strip()
SHEET_AT = c.fact(sheet_at=SHEET_STAMP[11:16])["sheet_at"]
SHEET_DAY = datetime.strptime(SHEET_STAMP[8:10] + "/" + SHEET_STAMP[5:7] + "/" + SHEET_STAMP[0:4], "%d/%m/%Y").strftime("%d/%m/%Y")
assert git(repo, "show", "-s", "--format=%ct", SHEET_COMMIT) < git(repo, "show", "-s", "--format=%ct", CODEFULL), "the sheet commit must be older than the item commit"

# --- the lock, the release of run 122, the gap, the model, the automation ----------------------------------------------------------------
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

# --- the fingerprint: UNCHANGED (no record in this run): three checks APPROVED, no append log, the record keeps 221 ------------------
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
assert "RESULT: APPROVED" in HEADCHK and "APPROVABLE" not in HEADCHK and "REFUSED" not in HEADCHK, HEADCHK[-200:]
CHECKLOG = c.log(f"{PREFIX}-fp-check.out")
assert "RESULT: APPROVED" in CHECKLOG and "APPROVABLE" not in CHECKLOG and "REFUSED" not in CHECKLOG, CHECKLOG[-200:]
COMMITTED = c.log(f"{PREFIX}-fp-check-committed.out")
assert "RESULT: APPROVED" in COMMITTED and "APPROVABLE" not in COMMITTED and "REFUSED" not in COMMITTED, COMMITTED[-200:]
assert not list((W / "logs").glob(f"{PREFIX}-fp-append*.out")), "this run records NO fingerprint: no append log may exist"
assert not (W / "logs" / f"{PREFIX}-lab-migrate.log").exists() and not list((W / "logs").glob(f"{PREFIX}-labver*.out")), "NO migrate and no lab read in this run"
PYVER = c.fact(python=re.search(r"python                     : (\S+)", CHECKLOG).group(1))["python"]
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPCOUNT = len(KEYS)
FPFULL = KEYS[-1]
assert FPCOUNT == 221 and FPFULL == E7000 and len(FPFULL) == 64, (FPCOUNT, FPFULL)  # the record of run 122 stands untouched
FP = FPFULL[:12]
assert FPFULL in CHECKLOG and FPFULL in COMMITTED, "the checks name the fingerprint the record keeps"
fp_row = c.rows[c._line("| Fingerprint runtime |")]
FPROW_BEFORE = fp_row
FPHEAD = re.search(r"fingerprint mới nhất `([0-9a-f]{12})` ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) .*?, (\d+) fingerprint trong tệp khóa", fp_row)
assert FPHEAD and FPHEAD.group(1) == FP and FPHEAD.group(4) == str(FPCOUNT), FPHEAD and FPHEAD.groups()
c.fact(fp=FP, fpfull=FPFULL, fpcount=FPCOUNT, fingerprint_recorded=False)

# --- the page of part three: the fourth journey red on the old page, green with the timings of the observation file -------------------
REDPATH = W / "logs" / f"{PREFIX}-journey-red.log"
if not REDPATH.exists():
    wlogs = sorted((W / "tmp" / "r123-w").rglob("*journey*red*.log")) if (W / "tmp" / "r123-w").exists() else []
    assert wlogs, "the red-on-the-old-page journey log is missing (logs/AD-59i-journey-red.log or tmp/r123-w)"
    REDPATH = wlogs[-1]
if not REHEARSAL:
    # the red proof stands for the file that ran: the red log is the page agent's red run copied byte for byte before the lock
    # (logs/AD-59i-journey-red.log), the journey file of the clone was not modified after that run, and the three page files
    # were modified after it (the old page at the red run)
    RED_SRC = W / "tmp" / "r123-w" / "logs" / "AD-59i-page-red-journey4.log"
    assert REDPATH.name == f"{PREFIX}-journey-red.log" and RED_SRC.exists() and REDPATH.read_bytes() == RED_SRC.read_bytes(), "the red log must be the page agent's red run, byte for byte"
    CLONEDIR = W / "tmp" / "r123-clone"
    assert (CLONEDIR / "tests/browser_billing.py").stat().st_mtime <= RED_SRC.stat().st_mtime, "the journey file changed after the red run"
    assert all((CLONEDIR / f).stat().st_mtime > RED_SRC.stat().st_mtime for f in FILES[:3]), "the page files must be younger than the red run"
    c.fact(red_proof_journey_file_unchanged=True, red_proof_old_page=True)


def verdict_of(path):
    """The verdict of one pytest log given by path (not by its logs/ name): the fourth journey red on the old page."""
    text = path.read_text(encoding="utf-8", errors="replace")
    line = next(part for part in reversed(text.split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    return c.fact(journey_red=(take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s")))["journey_red"]


RED = verdict_of(REDPATH)
assert int(RED[0]) >= 1, RED  # the fourth journey is red on the old page
J = c.pytest_log(f"{PREFIX}-journey-1.log", tree=None)["pytest"]
assert J["exit"] == 0 and int(J["passed"]) == JOURNEYS and "failed" not in J["line"] and "error" not in J["line"], J
JWORD = {3: "three", 4: "four"}[JOURNEYS]  # the log line names the journey count in English
assert c.log(f"{PREFIX}-journey-1.log").split("\n")[0].startswith(f"tree {SHEET}+page uncommitted=4 | browser journey tests/browser_billing.py ({JWORD} journeys), AMC_TEST_PG unset, started "), c.log(f"{PREFIX}-journey-1.log").split("\n")[0]
RED_S = c.fact(red_seconds=RED[4].replace(".", ","))["red_seconds"]
J_S = c.fact(journey_seconds=J["seconds"].replace(".", ","))["journey_seconds"]
OBS = json.loads(find_observations().read_text(encoding="utf-8"))
STEPS = {k: int(v) for k, v in (OBS.get("steps") or {}).items()}
assert len(STEPS) >= 3, STEPS  # the steps of the three new sections
TIM = c.fact(steps=STEPS, steps_min=min(STEPS.values()), steps_max=max(STEPS.values())) if STEPS else None
RD = OBS.get("readings", [])
if isinstance(RD, dict):
    READS, READN, WIDS, THEMES = sorted(RD), sum(RD.values()) if all(isinstance(v, int) for v in RD.values()) else len(RD), [], []
else:
    READS, READN = sorted({str(row.get("stage")) for row in RD}), len(RD)
    WIDS = sorted({int(row["viewport"][0]) for row in RD})
    THEMES = sorted({row["theme"] for row in RD})
assert len(READS) >= 1 and READN == len(READS) * 3 * 2, (READS, READN)  # stages x 3 widths x 2 themes
assert (not WIDS and not THEMES) or (WIDS == [390, 820, 1440] and THEMES == ["dark", "light"]), (WIDS, THEMES)
BROWSER = c.fact(browser=OBS.get("browser") or "")["browser"]
SCREENS = W / "evidence" / "AD-59" / "screens-123"
if PLACEHOLDER and not SCREENS.exists():
    PICS_ALL = PICS_PART = c.fact(pictures_all=0, pictures_part=0)["pictures_all"]
else:
    PICS_ALL = len(list(SCREENS.glob("*.png")))
    PICS_PART = len(list(SCREENS.glob("payments-*.png"))) or len(list(SCREENS.glob("part3-*.png")))  # part three alone: the other journeys write their own prefixes into the same folder
    assert PICS_PART >= len(READS) * 3 * 2, (PICS_PART, READS)
    assert PICS_ALL >= PICS_PART, (PICS_ALL, PICS_PART)
c.fact(pictures_all=PICS_ALL, pictures_part=PICS_PART, readn=READN)

# --- the default suite: finished (the floor keeps its numbers) or still running ----------------------------------------------------------
DEFLOG = f"{PREFIX}-default-1.log"
k = c._line("| Sàn test |")
FLOOR_ROW_BEFORE = c.rows[k]
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
assert HEADM and HEADM.group(3) == ITEM122 and c.rows[k].count(HEADM.group(0)[:60]) == 1, HEADM and HEADM.groups()
OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
OLDHEAD7 = HEADM.group(3)
assert OLDFLOOR == FLOOROLD, (OLDFLOOR, FLOOROLD)  # the floor the ledger names is the one this run must keep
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
    assert FLOOR == OLDFLOOR, (FLOOR, OLDFLOOR)  # the floor keeps its numbers: sàn không đổi số (the page adds no test to the suite)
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
assert values == [122, 120, 2, 45, 7, 23], values
RUN = values[0] + 1
assert RUN == 123, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 124, NEXT
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before)["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, 0, values[5] + 1]
assert NEW_COUNTERS == [123, 121, 2, 45 + TALLY_DELTA, 0, 24], NEW_COUNTERS  # «từ review 8» resets: the review of the head of this run
NEW_NOTE = f"Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt {AT} ngày {DAY}"
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tb = {}
for r in items:
    key = r.rstrip().split("|")[-2].strip()
    tb[key] = tb.get(key, 0) + 1
DONE = tb["DONE"]
assert (len(items), DONE, tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"]) == (62, 25, 33, 1, 3), (len(items), tb)
c.items(len(items), DONE)
assert words(123) == "một trăm hai mươi ba" and words(121) == "một trăm hai mươi mốt" and words(45) == "bốn mươi lăm", (words(123), words(121))
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)
STATECHANGED = not ACTIVE  # run 122 changed the state (paused -> active): the streak phrase is absent and restarts here
if STATECHANGED:
    OLDACT = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) \(lượt \2 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \d+ nhả khóa lúc (\d\d:\d\d:\d\d)\); trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
    assert OLDACT and (OLDACT.group(1), OLDACT.group(2)) == (STATUS, str(values[0])), OLDACT and OLDACT.groups()
    ORD_AFTER = 2  # runs values[0] and RUN both active: the streak of the resumed schedule counts from the run that changed the state
else:
    ORD_BEFORE = words_to_number(ACTIVE.group(7))
    assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
    ORD_AFTER = ORD_BEFORE + 1
ORD_AFTER = c.fact(ordinal_after=ORD_AFTER)["ordinal_after"]
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("14", "15", "123"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131", ra32 and ra32.groups()
NEXT_R32 = c.fact(next_r32=int(ra32.group(4)))["next_r32"]
if STATECHANGED:
    NEWACT = (f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
              f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {OLDACT.group(6)}, trạng thái `{OLDACT.group(7)}` ở đầu lượt {OLDACT.group(8)}, sau một lượt liên tiếp báo tạm dừng")
    OLD_ACT_TEXT = OLDACT.group(0)
else:
    NEWACT = (f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
              f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại")
    OLD_ACT_TEXT = ACTIVE.group(0)
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED})"),
        (OLD_ACT_TEXT, NEWACT),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (sched.group(0), f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ 15), lần thứ 16 mở ở đầu lượt {NEXT_R32} ")):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
assert f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and f"lần thứ 16 mở ở đầu lượt {NEXT_R32} " in NEW_LICH, NEW_LICH[:400]

# --- the erratum of the journal row of run 122 (the counts from Git, never typed) ---------------------------------------------------------
ji = next(i for i, r in enumerate(c.arows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
ROW122 = c.arows[ji + 2]
assert ROW122.startswith(f"| {PREVROW.group(1)}, {PREV_RELEASE[:5]} đến {PREV_RELEASE[:5]}") or ROW122.startswith("| 2026-12-17, 14:52 đến 15:25"), ROW122[:60]
WRONG = "hai tệp phép thử đã có"
assert ROW122.count(WRONG) == 1, ROW122.count(WRONG)
CODE122M = re.search(r"`([0-9a-f]{7})`", ROW122)
CODE122 = CODE122M.group(1)
assert CODE122 == ITEM122, (CODE122, ITEM122)  # the commit the erratum inspects is read from the row itself
NS = [line for line in git(repo, "show", "--name-status", "--format=%h", CODE122).split("\n") if line.strip()]
assert NS[0] == CODE122, NS[0]
STATUS_LINES = NS[1:]
NTOTAL = len(STATUS_LINES)
ADDED = [line.split("\t")[1] for line in STATUS_LINES if line.startswith("A\t")]
MODIFIED = [line.split("\t")[1] for line in STATUS_LINES if line.startswith("M\t")]
MOD_TESTS = [p for p in MODIFIED if p.startswith("tests/") and p.endswith(".py")]
assert NTOTAL == 12 and len(ADDED) == 3 and len(MOD_TESTS) == 1 and MOD_TESTS == ["tests/test_billing.py"] and "tests/test_billing_payments.py" in ADDED, (NTOTAL, ADDED, MODIFIED, MOD_TESTS)
c.fact(erratum_total=NTOTAL, erratum_added=len(ADDED), erratum_modified=len(MODIFIED), erratum_mod_tests=len(MOD_TESTS), code122=CODE122)
ERRATUM = (f"| {LOCKDAY}, {AT} (dòng đính chính ghi kèm sổ của lượt {RUN}) | AD-59 (đính chính ô «Commit» của dòng nhật ký của lượt {values[0]} ở bảng này) | "
           f"Dòng ấy nói «{WRONG}»; `git show --name-status --format=%h {CODE122}` cho thấy commit có {NTOTAL} tệp, trong đó {len(ADDED)} tệp thêm mới "
           f"(migration `migrations/billing/004_payments.sql`, module `app/billing_payments.py` và tệp phép thử mới `tests/test_billing_payments.py`) và {len(MODIFIED)} tệp đã có được sửa, "
           f"gồm đúng {len(MOD_TESTS)} tệp phép thử đã có (`tests/test_billing.py`) chứ không phải hai; không tệp nào bị xóa. Phát hiện sau commit sổ của lượt {values[0]}, "
           f"xác nhận bằng bản đọc trọn sổ của lượt {RUN} (kiểm bằng lệnh `git show --name-status`); dòng đã commit không được sửa — lưu trữ chỉ thêm dòng. | — | — | — |")
assert ERRATUM.count(" | ") == 5 and "{" not in ERRATUM, ERRATUM[:80]
c.journal(ERRATUM)  # first the erratum, then the journal row lands ABOVE it (both at the top of the table)

# --- archive: the journal row and the measurements of this run ----------------------------------------------------------------------------
SECTIONS = c.fact(page_sections=["Thanh toán giả định", "Hoàn tiền", "Nhắc nợ"])["page_sections"]  # the three named sections of part three
IDS = c.fact(page_ids=["billing-dunning", "billing-payments", "billing-refunds"])["page_ids"]
SECLIST = ", ".join(f"«{s}»" for s in SECTIONS)
STEPS_MIN, STEPS_MAX = (TIM or c.fact(steps_min=0, steps_max=0))["steps_min"], (TIM or c.fact(steps_min=0, steps_max=0))["steps_max"]
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Review quản trị lần thứ 15 viết ở đầu lượt (sau tám lượt có khóa kể từ review lần thứ 14; không lượt nào thất bại ở giữa, "
    f"giữa lượt 121 và lượt 122 có {LOCKLESS} lượt không có khóa ({ERR3} lượt cùng một lỗi môi trường, rồi {FLOOD} lượt trong trạng thái dừng của vòng lặp), gộp ở dòng «Lượt trước»); bộ đếm «từ review 8» đặt lại; lần thứ 16 mở ở đầu lượt {NEXT_R32}. "
    f"Rồi trang phần ba `#/billing` của AD-59 ({SECLIST}; `{CODE}`; phiếu bổ sung trường 8 và trường 11 trước trang ở `{SHEET}`): các mục thanh toán giả định, hoàn tiền và nhắc nợ của phần ba, đúng người nhận; "
    f"hành trình Chromium thứ tư ở `tests/browser_billing.py`: đỏ trên trang cũ ({RED[0]} lỗi), {JOURNEYS} hành trình đạt dưới khóa ({J['passed']} đạt, {J_S} s); bước nhanh nhất {STEPS_MIN} ms, chậm nhất {STEPS_MAX} ms; "
    f"{READN} lần đọc ({', '.join(READS)}); {PICS_PART} ảnh của ba mục phần ba ở `$W/evidence/AD-59/screens-123/`" + (f" (tổng {PICS_ALL} ảnh của {JOURNEYS} hành trình ở lần chạy dưới khóa)" if PICS_ALL > PICS_PART else "") + (f". Chromium {BROWSER}." if BROWSER else "") + " "
    f"Ruff đạt; không fingerprint mới — các tệp dưới `app/static` và phép thử nằm ngoài fingerprint, fingerprint runtime giữ `{FP}` ({FPCOUNT} trong tệp khóa); không migrate. "
    + (f"Bộ mặc định trên cây sạch `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, {FLOOR[3]} subtest), sàn không đổi số." if not RUNNING else
       f"Bộ mặc định trên cây sạch `{CODE}` khởi động lúc {STARTED} ngày {STARTED_DAY} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác.")
    + f" Dòng đính chính của dòng nhật ký của lượt {values[0]} ghi kèm ngay dưới nó. Không gọi mô hình. "
    f"| `{SHEET}` (bổ sung phiếu trước trang) và `{CODE}` (bốn tệp: ba tệp giao diện tĩnh và tệp hành trình) và commit sổ của lượt này | `$W/logs/AD-59i-*` (không kể tệp chứa token) | "
    f"Lượt {NEXT}: đột biến nhánh `except` của các đường của phần ba và hành trình nghiệm thu cố định của phần ba vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS.md`" + ("; ghi số đo bộ mặc định trước khi viết mã khác" if RUNNING else "") + " |")
if not RUNNING:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của bốn tệp hạng mục), xong lúc {SUITE_AT} ngày {SUITE_DAY} | "
              f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt ({A['seconds'].replace('.', ',')} s); sàn không đổi số (trang và hành trình không thêm phép thử nào vào bộ mặc định); "
              f"head của dòng «Sàn test» giữ cây `{OLDHEAD7}` ({OLDFLOOR[0]}, {OLDFLOOR[1]}, {OLDFLOOR[2]}, {OLDFLOOR[3]}) |")
else:
    c.measure(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}` (commit của bốn tệp hạng mục), khởi động lúc {STARTED} ngày {STARTED_DAY}, chưa xong lúc ghi sổ | "
              f"đang chạy ở tiến trình nền, chưa có số đo; lượt {NEXT} ghi kết quả của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác |")
c.measure(f"| Hành trình Chromium của trang phần ba (`tests/browser_billing.py`, {JOURNEYS} hành trình; mã trang ở `{CODE}`, đỏ lúc còn trên trang cũ) | đỏ trên trang cũ ({RED[0]} lỗi, {RED_S} s); "
          f"{JOURNEYS} hành trình đạt dưới khóa ({J_S} s); bước nhanh nhất {STEPS_MIN} ms, chậm nhất {STEPS_MAX} ms; {READN} lần đọc ({', '.join(READS)}) ở ba bề rộng, sáng và tối" + (f"; Chromium {BROWSER}" if BROWSER else "") +
          f"; {PICS_PART} ảnh của ba mục phần ba ở `$W/evidence/AD-59/screens-123/`" + (f" (tổng {PICS_ALL} ảnh của {JOURNEYS} hành trình)" if PICS_ALL > PICS_PART else "") + " |")

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow; the caps of review 12 count the whole run (sheet included) ---------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
ROW8 = next(r for r in c.rows[start:end] if r.startswith("| 8. "))
ROW11 = next(r for r in c.rows[start:end] if r.startswith("| 11. "))
assert "Bổ sung ở lượt 123" in ROW11, "the sheet amendment of this run stands in field 11"
for pid in IDS:
    assert f"`#{pid}`" in ROW8 or pid in ROW8, pid  # the amendment of field 8 names the three containers
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
AMEND11 = BEFORE_LEN["11"] - RUN_BEFORE["11"]  # the whole-run growth of field 11 before the progress note (the amendment, its space included)
NOTE_BUDGET = c.fact(note_budget=500 - AMEND11 - 1)["note_budget"]
c.brief(HEADING, "5. Current baseline commit",
        f"Cập nhật ở lượt {RUN} ({AT} ngày {WDAY}): `main` tại `{CODEFULL}` (commit trang phần ba; cha là commit bổ sung phiếu `{SHEET}`, ông là `{PREV}` ghi sổ của lượt 122; "
        f"không fingerprint mới — các tệp dưới `app/static` và phép thử nằm ngoài fingerprint, fingerprint runtime giữ `{FP}`, {FPCOUNT} trong tệp khóa; không migrate, lab vẫn chạy dòng thanh toán ở mức 4). "
        + (f"Bộ mặc định mới nhất đo trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest); head của «Sàn test» giữ cây `{OLDHEAD7}`." if not RUNNING else
           f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo; head của «Sàn test» giữ cây `{OLDHEAD7}`."))
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, trang phần ba ở `{CODE}`): trang thêm ba mục của phần ba {SECLIST} đúng người nhận; "
           f"hành trình Chromium thứ tư đạt cùng ba hành trình cũ ở ba bề rộng, sáng và tối, bằng bàn phím; bước nhanh nhất {STEPS_MIN} ms, chậm nhất {STEPS_MAX} ms. "
           f"Chưa làm: đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md`.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
if not RUNNING:
    FIELD11_REC = (f"Lượt {RUN}: {JOURNEYS} hành trình Chromium đạt ({J_S} s), ba bề rộng, sáng và tối, bằng bàn phím; "
                   f"bộ mặc định sàn không đổi số; ảnh ở `$W/evidence/AD-59/screens-123/`.")
else:
    FIELD11_REC = (f"Lượt {RUN}: {JOURNEYS} hành trình Chromium đạt ({J_S} s), ba bề rộng, sáng và tối, bằng bàn phím; "
                   f"bộ mặc định khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ.")
assert len(FIELD11_REC) <= NOTE_BUDGET, (len(FIELD11_REC), NOTE_BUDGET)
c.brief(HEADING, "11. Test requirements", FIELD11_REC)
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/logs/AD-59i-*` (không kể tệp chứa token); ảnh và số đo ở `$W/evidence/AD-59/screens-123/`; công cụ `$W/tmp/r123.py`, `$W/tmp/r123_sheet.py`, `$W/tmp/r123_messages.py`; "
        f"số của review 15 ở `$W/evidence/AD-59/review15-facts.json`; kết quả ở `$W/evidence/AD-59/closing-facts-{RUN}.json`.")
F15 = next(i for i in range(start, end) if c.rows[i].startswith("| 15. Stop, rollback, handoff |"))
OLD15 = ("Lượt 123 vẽ trang phần ba với bước mới trong `tests/browser_billing.py` (bổ sung trường 8 cho trang TRƯỚC khi vẽ trang: các mục thanh toán giả định, hoàn tiền và nhắc nợ), "
         "rồi ở một lượt sau đo đột biến nhánh `except` của các đường mới và chốt hành trình nghiệm thu cố định của phần ba.")
assert c.rows[F15].count(OLD15) == 1, c.rows[F15].count(OLD15)
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(c.rows[F15]))
c.rows[F15] = c.rows[F15].replace(OLD15, f"Lượt {RUN} bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang, và vẽ trang phần ba ở `{CODE}` (các mục {SECLIST}; không fingerprint mới).")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: trang phần ba ở `{CODE}` ({SECLIST}, hành trình Chromium thứ tư; không fingerprint mới — fingerprint giữ `{FP}`). "
        f"Lượt {NEXT} đo đột biến nhánh `except` của các đường của phần ba rồi chốt hành trình nghiệm thu cố định của phần ba vào trường 10 và lưu trữ phần B, "
        f"cùng hành trình nghiệm thu cố định còn thiếu của phần hai, rồi tài liệu `docs/BILLING-OPERATIONS.md` (đọc trường 6 và trường 13 của phiếu cho câu chữ). "
        f"Phát hiện của lượt {RUN} chưa sửa, quyết trước khi viết mã và ghi vào trường 8: ghi chú của quyết định hoàn tiền (`note` của `POST /refunds/<refund_id>/decide`, ô «Ghi chú duyệt» của trang) "
        f"được nhận và kiểm độ dài rồi không lưu ở đâu (bảng `billing_refunds` không có cột, sự kiện audit `billing.refund_decided` không mang, câu trả lời không trả); "
        f"lưu bằng một migration (fingerprint mới) hay bỏ trường đó.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL, GROWN)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "14", "15")), GROWN

# --- section 7: the row of AD-59 names the page of part three -----------------------------------------------------------------------------
OLD_TAIL = "còn trang phần ba, đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần ba | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
c.swap(f"| {ITEM} |", OLD_TAIL, f"trang phần ba ở `{CODE}` (lượt {AT} ngày {WDAY}: {SECLIST}, {JOURNEYS} hành trình Chromium đạt ở ba bề rộng, sáng và tối, bằng bàn phím; "
        f"ruff đạt; không fingerprint mới — fingerprint runtime giữ `{FP}`); "
        f"còn đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md` | IN_PROGRESS |")

# --- the ledger: counters (the floor row and the row «Fingerprint runtime» stay as run 122 wrote them) -------------------------------------
c.counters(*NEW_COUNTERS, NEW_NOTE)
assert c.rows[c._line("| Sàn test |")] == FLOOR_ROW_BEFORE, "the head of «Sàn test» stays (sàn không đổi số)"
assert c.rows[c._line("| Fingerprint runtime |")] == FPROW_BEFORE, "the row «Fingerprint runtime» stays (no record in this run)"

# --- the ledger: «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp», the checkpoint -------------------------------------------------
# «Lượt trước» is written after the checkpoint (below): it counts the rows the blocks here leave
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
AMENDLIST = re.search(r"trường 8, trường 9, trường 11 ở lượt 14:52 ngày 17/12/2026 \(phần ba; commit phiếu `c23662c`\)\. ", hd)
assert AMENDLIST, "the amendment list of «Hạng mục đang làm» moved"
PLANHD = re.search(r"Việc kế: lượt 123 vẽ trang phần ba \(bổ sung trường 8 cho trang trước khi vẽ trang: các mục thanh toán giả định, hoàn tiền và nhắc nợ; hành trình Chromium; rồi đột biến nhánh `except` và hành trình nghiệm thu cố định của phần ba ở một lượt sau\)\. ", hd)
assert PLANHD, "the plan sentence of «Hạng mục đang làm» moved"
c.swap(HD, AMENDLIST.group(0), f"trường 8, trường 9, trường 11 ở lượt 14:52 ngày 17/12/2026 (phần ba; commit phiếu `c23662c`), trường 8, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (trang phần ba; commit phiếu `{SHEET}`). ")
c.swap(HD, PLANHD.group(0), f"Trang phần ba ở `{CODE}` từ lượt {AT} ngày {WDAY} ({SECLIST}; hành trình Chromium thứ tư đạt cùng ba hành trình cũ ở ba bề rộng, sáng và tối; ruff đạt; không fingerprint mới — fingerprint giữ `{FP}`). "
                           f"Việc kế: lượt {NEXT} đo đột biến nhánh `except` của các đường của phần ba rồi chốt hành trình nghiệm thu cố định của phần ba (và hành trình còn thiếu của phần hai) vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS.md`; "
                           f"review quản trị lần thứ 16 và lần rà 32 lần thứ tư mở ở đầu lượt {NEXT_R32}. ")  # (D) the clause read alone must still open run 131 with the review
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = ("`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:13 ngày 16/12/2026, "
          "bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026, bổ sung phần hai ở lượt 04:55 ngày 16/12/2026, bổ sung trang phần hai ở lượt 06:30 ngày 16/12/2026, bổ sung phần ba ở lượt 14:52 ngày 17/12/2026; "
          "hành trình nghiệm thu cố định của phần hai chốt ở lượt 09:36 ngày 16/12/2026), 12 quyết định ở lưu trữ phần B;")
assert vk.count(OPEN59) == 1, vk.count(OPEN59)
REVOLD = re.search(r"Review quản trị lần thứ 14 viết ở đầu lượt 115 \(sau tám lượt có khóa kể từ review lần thứ 13, không lượt nào thất bại hay không có khóa ở giữa\), lần thứ 15 mở ở đầu lượt 123 "
                   r"\(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 lần thứ ba ở đầu lượt 99, lần kế ở đầu lượt 131 \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt 115\)\.", vk)
assert REVOLD, "the review clause of «Việc kế» moved"
PLAN = re.search(r"Việc kế: lượt 123 lấy khóa bằng mã `AD-59` rồi vẽ trang phần ba theo phiếu \(bổ sung trường 8 cho trang trước khi vẽ trang: các mục thanh toán giả định, hoàn tiền và nhắc nợ; ", vk)
assert PLAN, "the plan sentence of «Việc kế» moved"
c.swap(VK, "bổ sung phần ba ở lượt 14:52 ngày 17/12/2026; hành trình nghiệm thu cố định của phần hai chốt",  # inside the bracket of the amendments (the agent's version hung it on «12 quyết định»)
       f"bổ sung phần ba ở lượt 14:52 ngày 17/12/2026, bổ sung trang phần ba ở lượt {SHEET_AT} ngày {SHEET_DAY}; hành trình nghiệm thu cố định của phần hai chốt")
c.swap(VK, REVOLD.group(0), f"Review quản trị lần thứ 15 viết ở đầu lượt {RUN} (sau tám lượt có khóa kể từ review lần thứ 14; không lượt nào thất bại ở giữa, giữa lượt 121 và lượt 122 có {LOCKLESS} lượt không có khóa), "
                           f"lần thứ 16 mở ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
                           f"lần rà 32 lần thứ ba ở đầu lượt 99, lần kế ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt 115).")
c.swap(VK, PLAN.group(0), f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần ba và chốt hành trình nghiệm thu cố định của phần ba vào trường 10 và lưu trữ phần B, rồi tài liệu `docs/BILLING-OPERATIONS.md` "
                          f"(trang phần ba ở `{CODE}` từ lượt {AT} ngày {WDAY}: {SECLIST}, hành trình thứ tư; ")
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): review quản trị lần thứ 15 (bộ đếm «từ review 8» đặt lại), trang phần ba của AD-59 (`{CODE}`): {SECLIST}, hành trình Chromium thứ tư đạt cùng ba hành trình cũ "
       f"({J_S} s), ruff đạt, không fingerprint mới (giữ `{FP}`)"
       + (f", bộ mặc định sàn không đổi số" if not RUNNING else f", bộ mặc định vẫn đang chạy lúc ghi sổ (lượt {NEXT} ghi số đo)"))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 123 lấy khóa bằng mã `AD-59` \(đang IN_PROGRESS; .*?rồi đột biến nhánh `except` của các đường mới và hành trình nghiệm thu cố định của phần ba ở một lượt sau;", cp)
RUN122ROW = re.search(r"Lượt 122 bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã, và viết mã phần ba ở `c054c7b` \(cổng giả định `AssumedGateway` trong tiến trình, thanh toán có khóa yêu cầu, hoàn tiền theo số đã ghi là thành công, nhắc nợ `past_due` rồi `unpaid`; migration `004_payments\.sql` `\[1, 2, 3, 4\]`; [^)]*\)\. ", cp)
LICHCP = re.search(r"Lịch: ứng dụng báo `enabled` (\d), `active` ở đầu lượt 122, trước đó `paused` ở đầu lượt 121 \(sau chuỗi", cp)
AUTOCHECK = f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}, không tự tạo lịch mới."
BEGINHEAD = "Bắt đầu bằng: phiếu `AD-59` ở mục 8 (bổ sung trường 8 cho trang phần ba trước khi vẽ trang: các mục thanh toán giả định, hoàn tiền và nhắc nợ), quyết định thiết kế ở lưu trữ phần B, "
# (D) sentences of the full read: the blocker note (ten malformed rows, not one), the English word, the doubled lab clause of the run-122 sentence
BLOCKOLD = "dòng thứ hai của bảng blocker ở mục 11 có 4 ô cho 5 cột (không rõ ô nào thiếu; bản đọc trọn sổ của lượt 108)"
ENGOLD = "chờ bằng vòng lặp foreground"
LABCLAUSE = "; lab dựng lại từ rỗng lúc 13:47 ngày 17/12/2026 sau lần reset Docker Desktop ngày 16/12/2026, các dòng ở đúng phiên bản cuối, đọc bằng lệnh trước khi dùng"
TPLOLD = "phần ba có mã ở `c054c7b`: `app/static/` (trang phần ba)"
assert PRIO and RUN122ROW and LICHCP and cp.count(AUTOCHECK) == 1 and cp.count(BEGINHEAD) == 1, (bool(PRIO), bool(RUN122ROW), bool(LICHCP), cp.count(AUTOCHECK), cp.count(BEGINHEAD))
assert cp.count(BLOCKOLD) == 1 and cp.count(ENGOLD) == 1 and RUN122ROW.group(0).count(LABCLAUSE) == 1 and cp.count(TPLOLD) == 1, "an anchor of the checkpoint repairs moved"
assert cp.count("13:47 ngày 17/12/2026") == 2, cp.count("13:47 ngày 17/12/2026")  # the reader's doubled pair: the run-122 sentence and the lab instruction
RUNNING_NOTE = f"; bộ mặc định của lượt {RUN} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó vào «Sàn test» và trường 11 của phiếu trước khi viết mã khác"
RUN122NEW = (f"Lượt {RUN} bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang, và vẽ trang phần ba ở `{CODE}` ({SECLIST}; hành trình Chromium thứ tư; không fingerprint mới). "
             + RUN122ROW.group(0).replace(LABCLAUSE, ""))  # the lab rebuild is said once, by the lab instruction (the other half of the doubled pair)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; phần một đủ: mã ở `b9b207c`, trang `802bb3b`, phép thử và đột biến ở `84c635d`; phần hai đủ: mã ở `39e913e`, trang ở `0bef152`, phép thử và đột biến ở `9e40027`; "
                        f"phần ba có mã ở `c054c7b` và trang phần ba ở `{CODE}` từ lượt {AT} ngày {WDAY}: {SECLIST}, hành trình Chromium thứ tư; không fingerprint mới vì tệp tĩnh và phép thử nằm ngoài fingerprint) "
                        f"và đo đột biến nhánh `except` của các đường của phần ba rồi chốt hành trình nghiệm thu cố định của phần ba vào trường 10 và lưu trữ phần B (cùng hành trình còn thiếu của phần hai), "
                        f"quyết định về ghi chú duyệt hoàn tiền (xem trường 15), rồi tài liệu `docs/BILLING-OPERATIONS.md` (đọc trường 6 và trường 13 của phiếu cho câu chữ)"
                        + (RUNNING_NOTE if RUNNING else "") + ";"),
        (RUN122ROW.group(0), RUN122NEW),
        (LICHCP.group(0), f"Lịch: ứng dụng báo `enabled` {LICHCP.group(1)}, `active` ở đầu lượt {values[0]} và lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp), trước đó `paused` ở đầu lượt 121 theo báo cáo của ứng dụng trong lúc lời gọi vẫn đến (sau chuỗi"),
        (f"Lần review 8 kế (lần thứ 15) ở đầu lượt {RUN}, lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}",
         f"Lần review 8 kế (lần thứ 16) ở đầu lượt {NEXT_R32}, lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}"),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        # the plan stands once, in «Việc ưu tiên» above; the start-with clause names the first step and the fields that carry it
        (BEGINHEAD, f"Bắt đầu bằng: phiếu `AD-59` ở mục 8 (trường 8: các đường của phần ba; trường 10 và trường 15: việc của lượt {NEXT}), quyết định thiết kế ở lưu trữ phần B, "),
        (BLOCKOLD, f"{words(BAD['blocker_bad'])} dòng của bảng blocker ở mục 11, kể từ dòng thứ {words(BAD['blocker_head_pos'])}, có {BAD['blocker_cells']} ô cho {BCOLS} cột (không rõ ô nào thiếu; bản đọc trọn sổ của lượt 108, đếm lại bằng lệnh ở lượt {RUN})"),
        (ENGOLD, "chờ bằng vòng lặp chạy phía trước"),
        (TPLOLD, f"phần ba có mã ở `c054c7b`, trang phần ba ở `{CODE}`: `app/static/` (trang phần ba)")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"
assert f"Lượt {RUN} bổ sung trường 8 và trường 11" in CPNEW and f"Lần review 8 kế (lần thứ 16) ở đầu lượt {NEXT_R32}" in CPNEW
assert CPNEW.count("13:47 ngày 17/12/2026") == 1 and "foreground" not in CPNEW, (CPNEW.count("13:47 ngày 17/12/2026"), "foreground" in CPNEW)
# --- the ledger: «Lượt trước» (after the rows whose open reports it counts) ----------------------------------------------------------------------
NEW_VK, NEW_HD, NEW_CP = c.rows[c._line(VK)], c.rows[c._line(HD)], CPNEW
OLDLP = c.rows[c._line("| Lượt trước |")]
trust_text(OLDLP)  # the numbers of the row being replaced (the report it carries is quoted below)
TOCRUNS = c.fact(tocmp_runs=[int(Path(name).stem[1:]) for name in ("r116.py", "r109.py") if (TT / name).exists()])["tocmp_runs"]
assert len(TOCRUNS) == 2, TOCRUNS  # the two tool files the report of run 122 named; the comparison itself ran before the lock (r123m-tocmp.out)
PGRUNM = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", OLDLP)
assert PGRUNM, "the report of run 122 about the full PostgreSQL suite is not where it was"
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
ROW6 = next(r for r in c.rows[start:end] if r.startswith("| 6. "))
REPAIRED = {"lab": LAB_FIXED, "sant": SANT_AFTER == SANT_BEFORE + 1,
            "blocker": BLOCKOLD not in NEW_CP and words(BAD["blocker_bad"]) + " dòng của bảng blocker" in NEW_CP, "english": ENGOLD not in NEW_CP,
            "plan": "review quản trị lần thứ 16 và lần rà 32 lần thứ tư mở ở đầu lượt" in NEW_HD and "review quản trị lần thứ 16" not in hd}
assert all(REPAIRED.values()), REPAIRED  # every place the read found is repaired before «Lượt trước» says so
FIXEDN = c.fact(repair_places=len(REPAIRED))["repair_places"]
DUP = c.fact(dup_ad070809=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("09:45 ngày 13/12/2026", "11:07 ngày 13/12/2026", "14:04 ngày 13/12/2026")],
             dup_ad575860=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")],
             dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), dup_sqlite=NEW_HD.count("mục tiêu SQLite"),
             pg_sentence=sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")), pg_rerun_run=PGRUNM.group(1),
             f6_pages=ROW6.count("Trang `#/billing`"), cp_code_mentions=NEW_CP.count(ITEM122), ledger_lines_prev=len(PREV_LED) - (1 if PREV_LED[-1] == "" else 0),  # the lines of the ledger at PREV (wc -l)
             reader_lines=int(re.search(r"Lines read in full: (\d+) of (\d+)", (TT / "agent-123-read.txt").read_text(encoding="utf-8")).group(2)))  # the reader's own count, from its report
assert all(n == 2 for n in DUP["dup_ad070809"] + DUP["dup_ad575860"]) and DUP["dup_stage"] == 2, DUP  # the wording «hai lần» holds only while every count is 2
assert DUP["dup_sqlite"] == 1 and DUP["pg_sentence"] == 1 and DUP["f6_pages"] == 2, DUP
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ 15 viết ở đầu lượt (sau tám lượt có khóa kể từ review lần thứ 14; "
          f"không lượt nào thất bại ở giữa, giữa lượt 121 và lượt 122 có {LOCKLESS} lượt không có khóa: {ERR3} lượt cùng một lỗi môi trường, rồi {FLOOD} lượt trong trạng thái dừng của vòng lặp): "
          f"bộ đếm «từ review 8» đặt lại, lần thứ 16 mở ở đầu lượt {NEXT_R32}. "
          f"Trang phần ba `#/billing` của AD-59 (`{CODE}`): phiếu được bổ sung ở trường 8 và trường 11 trước khi vẽ trang ({SHEET_AT} ngày {SHEET_DAY}; trường 8 có ba mục của phần ba, trường 11 có hành trình thứ tư); "
          f"{SECLIST} đúng người nhận; hành trình Chromium thứ tư ở `tests/browser_billing.py`: đỏ trên trang cũ ({RED[0]} lỗi, chạy trên bản sao của tác tử trang với đúng tệp hành trình được commit) rồi xanh ({JOURNEYS} hành trình đạt dưới khóa), số đo bước ở lưu trữ; "
          f"ruff đạt; không fingerprint mới — các tệp dưới `app/static` và phép thử nằm ngoài fingerprint, fingerprint runtime giữ `{FP}` ({FPCOUNT} trong tệp khóa); không có migrate. "
          + (f"Bộ mặc định trên cây `{CODE}`: {FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi), sàn không đổi số, head của «Sàn test» giữ cây `{OLDHEAD7}`. " if not RUNNING else
             f"Bộ mặc định trên cây `{CODE}` khởi động lúc {STARTED} vẫn đang chạy lúc ghi sổ: lượt {NEXT} ghi số đo của nó trước khi viết mã khác. ")
          + f"Ba tác tử con của cùng một phiên làm việc (không phải người phản biện độc lập), đều chạy xong trước khi lấy khóa: sổ đọc trọn bởi một tác tử chỉ đọc (tác tử báo {DUP['reader_lines']} dòng; sổ ở `{PREV}` có {DUP['ledger_lines_prev']} dòng theo `wc -l`; {AG['reader']['ag_reader_tokens']} token và {AG['reader']['ag_reader_tools']} lần dùng công cụ); "
          f"trang phần ba và script chốt của lượt mỗi thứ do một tác tử viết trên bản sao, không phải trong repo thật (trang: {AG['page']['ag_page_tokens']} token và {AG['page']['ag_page_tools']} lần dùng công cụ; "
          f"công cụ chốt: {AG['records']['ag_records_tokens']} token và {AG['records']['ag_records_tools']} lần dùng công cụ); "
          f"phiên chính đọc lại diff và hành trình, đọc script chốt từng dòng theo đúng thứ tự pha khóa, vá và tập dượt trên bản sao tạm với tệp hạng mục thật trước khi lấy khóa. "
          f"Bản đọc trọn sổ của lượt này tìm ra {words(FIXEDN)} chỗ lệch, đã sửa ở lượt này sau khi kiểm bằng lệnh: nhãn giờ đo của dòng «Lab» (giờ đo 13:58 ngày 15/12/2026 đứng trước các dòng có việc của ngày 17/12/2026); "
          f"danh sách tệp của `{ITEM122}` ở dòng «Sàn test» thiếu `migrations/registry-runtime.lock.json` (danh sách có {SANT_BEFORE} tệp, commit có {SANT_AFTER}); "
          f"câu về bảng blocker ở mục 11 của checkpoint (thực ra {words(BAD['blocker_bad'])} dòng có {BAD['blocker_cells']} ô cho {BCOLS} cột, không chỉ dòng thứ hai) và một từ tiếng Anh ở câu chờ bộ mặc định của checkpoint; "
          f"câu «Việc kế» của dòng «Hạng mục đang làm» không nhắc review 8 lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt {NEXT_R32}. "
          f"Ba ý của bản đọc không đứng: «paused» ở đầu lượt 121 là điều ứng dụng báo trong lúc lời gọi vẫn đến; «sửa ở hai tệp phép thử» của dòng này ở lượt {values[0]} nói hai sửa ở hai tệp khác nhau (một tệp đã có, một tệp mới của phần ba) nên đúng với Git, "
          f"còn dòng nhật ký của lượt đó ở lưu trữ ghi «hai tệp phép thử đã có» là chỗ sai số (đã đính chính); {ERR3} lượt cùng lỗi môi trường ngày 16/12/2026 là những lượt không có khóa gộp vào bộ đếm ở lượt {values[0]}, không phải lượt của {values[0]}. "
          "Phát hiện chưa sửa, chuyển cho lượt sau: ghi chú của quyết định hoàn tiền (`note` của `POST /refunds/<refund_id>/decide`, ô «Ghi chú duyệt» của trang) được nhận và kiểm độ dài rồi không lưu ở đâu (bảng `billing_refunds` không có cột, sự kiện audit `billing.refund_decided` không mang, câu trả lời không trả), cả hai nhánh như nhau; ghi ở trường 8 và trường 15 của phiếu. "
          "Giới hạn bằng chứng: một bản ghi đỏ trung gian của hành trình thứ tư (lỗi của trang lúc mới dựng: máy chủ từ chối vì một trường thừa trong thân yêu cầu) bị lần chạy xanh ghi đè dưới cùng một tên tệp ở thư mục của tác tử trang; bản đỏ trên trang cũ và hai bản xanh của cả bốn hành trình còn. "
          f"Chỉ báo, chưa sửa (số đếm lại bằng lệnh ở lượt này): câu đóng của AD-07, AD-08 và AD-09 ({', '.join(str(n) for n in DUP['dup_ad070809'])} chỗ), của AD-57, AD-58 và AD-60 ({', '.join(str(n) for n in DUP['dup_ad575860'])} chỗ) và việc kết thúc giai đoạn bốn module ({DUP['dup_stage']} chỗ) đều đứng trong «Việc kế» hai lần; "
          f"câu «{PGTEXT}» ({DUP['pg_sentence']} chỗ) chưa nói đến lần chạy lại ở lượt {DUP['pg_rerun_run']} khi đóng AD-60; trường 6 của phiếu AD-59 có câu trang cho phần một và phần ba ({DUP['f6_pages']} chỗ) nhưng chưa có cho phần hai; "
          f"{words(BAD['blocker_bad'])} dòng của bảng blocker ở mục 11 có {BAD['blocker_cells']} ô cho {BCOLS} cột; cụm «mục tiêu SQLite» ở dòng «Hạng mục đang làm» ({DUP['dup_sqlite']} chỗ, câu chữ). "
          f"Một báo cáo của lượt {values[0]} bỏ khỏi danh sách vì không tái lập được bằng lệnh ở lượt này (`$W/tmp/r123m_tocmp.py`): hai tệp công cụ `r116.py` và `r109.py` «mang cùng một câu mô tả» — các dòng giống nhau của hai tệp đều là câu lệnh. "
          f"Mới báo ở lượt này, chưa sửa: trong khối checkpoint mà lượt này viết lại, hai cặp câu trùng của bản đọc mất (câu vẽ trang, câu lab dựng lại) nhưng `{ITEM122}` vẫn được nêu {DUP['cp_code_mentions']} lần (câu của lượt {values[0]}, câu «Việc ưu tiên», danh sách tệp mẫu). "
          f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |")
MS = c.rows[c._line("| Milestone |")]
trust_text(MS)
MSOLD = re.search(r"Review quản trị sau tám lượt có tiến triển: lần thứ 14 viết ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), (.+?) \(lưu trữ phần A\)\.", MS)
assert MSOLD and MSOLD.group(1) == "23:15" and MSOLD.group(3).count(", lần thứ ") == 2, MSOLD and MSOLD.groups()
c.swap("| Milestone |", MSOLD.group(0), f"Review quản trị sau tám lượt có tiến triển: lần thứ 15 viết ở lượt {AT} ngày {DAY}, lần thứ 14 ở lượt {MSOLD.group(1)} ngày {MSOLD.group(2)}, {MSOLD.group(3).rsplit(', lần thứ ', 1)[0]} (lưu trữ phần A).")
c.lesson(LESSON_TEXT)
FACTS = {"run": RUN, "label": PREFIX, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": "management review 15 at the head of the run + page of part three (three sections, fourth Chromium journey; NO fingerprint record; the sheet amended before the page) + erratum row for the journal row of run 122",
         "mode": MODE, "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(FILES), "files_count": len(FILES),
         "sheet": {"at": SHEET_AT, "day": SHEET_DAY, "amend11": AMEND11, "note_budget": NOTE_BUDGET, "amend8": BEFORE_LEN["8"] - RUN_BEFORE["8"]},
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": tb},
         "review": {"no": 15, "run": RUN, "prev_no": 14, "prev_run": 115, "next_no": 16, "next_run": NEXT_R32, "header_library_shape": BLOCKOK,
                    "lines": len(REVIEW), "chars": [len(x) for x in REVIEW], "numbers": len(NUMBERS), "evidence": "review15-facts.json", "at": AT, "day": DAY},
         "erratum": {"of_run": values[0], "commit": CODE122, "total": NTOTAL, "added": len(ADDED), "modified": len(MODIFIED), "mod_tests": MOD_TESTS},
         "tests": {"journey_red": list(RED), "journey_green": [J["passed"], J["seconds"]], "steps": STEPS,
                   "readings": READS, "read_n": READN, "pictures_part": PICS_PART, "pictures_all": PICS_ALL, "browser": BROWSER},
         "fingerprint": {"recorded": False, "fp": FP, "full": FPFULL, "count": FPCOUNT, "python": PYVER, "checks": ["head", "copied", "committed"], "append": False},
         "next_run": NEXT, "next_review_run": NEXT_R32, "next_r32": NEXT_R32, "ordinal_after": ORD_AFTER,
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10),
         "default": ({"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"],
                      "suite_at": SUITE_AT, "suite_day": SUITE_DAY, "old_floor": OLDFLOOR, "old_head": OLDHEAD7, "floor_unchanged": True} if not RUNNING else
                     {"started": STARTED, "started_day": STARTED_DAY, "state": "still running at write time; run 124 records the result before any other code"}),
         "lesson": LESSON_TEXT,
         "agents": {short: {"tokens": AG[short][f"ag_{short}_tokens"], "tool_uses": AG[short][f"ag_{short}_tools"]} for short in AG}, "agent_totals": AGTOTAL,
         "repairs": {"places": FIXEDN, "repaired": REPAIRED, "sant_files": [SANT_BEFORE, SANT_AFTER], "blocker": BAD},
         "carried_reports": DUP, "tool_compare_runs": TOCRUNS,
         "findings_not_fixed": ["refund decision note accepted then dropped (no column, not in the audit event, not in the view) — field 15",
                                "one intermediate red log of the fourth journey overwritten by the passing re-run (page agent workspace)"]}
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items), DONE)
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
