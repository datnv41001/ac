"""Run 127 (AD-59m, item AD-59): the closing script of a PAGE RUN — the page `app/static/billing-desk.js` shows the note of a
refund decision (the FIFTH Chromium journey in tests/browser_billing.py), three documents repaired in the same item commit.
The sheet amendment (fields 8 and 11) and the item commit (exactly five files) exist before this script; the journeys ran and
the default suite finished. NO fingerprint is recorded anywhere (app/static and tests/ are outside its scope: three checks
APPROVED, no append log, the record keeps 223 with `8102935b98cf…` the newest); NO migrate; NO model call; NO decision row
in archive part B, NO measurement row, NO fingerprint row, NO erratum row, NO lesson — ONE journal row on top of part A.
The floor KEEPS its numbers (the page and the journey add no test to the default suite; pytest never collects
tests/browser_*.py), the head of «Sàn test» is replaced by the new measurement of this run and the present head is demoted
behind it («Trước đó, lượt …»); counters, schedule, «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp», the checkpoint,
the sheet (fields 5, 10, 11, 13, 14, 15), the section 7 row and the journal row of part A are updated. The texts come from
tmp/r127-texts.json; every number is read by command from Git, the files or the logs (prefix `AD-59m`).
Models: r126.py (the previous run, the «Lượt trước» carry) and r123.py (the page run of part three).
Usage: r127.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM = "AD-59m", "38ab5ce", "AD-59"
RELEASE = "AD-59l-release.log"  # the release log of run 126, the run before this one (the gap is measured from its release)
ITEMFILES = [line.strip() for line in (W / "tmp" / "r127-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(ITEMFILES) == 5 and "app/static/billing-desk.js" in ITEMFILES and "tests/browser_billing.py" in ITEMFILES \
    and sum(1 for f in ITEMFILES if f.startswith("docs/")) == 3, ITEMFILES  # the five files of the page run
FPKEEP = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
c = Closing(repo, W, DRY, "r127")
AT = c.clock()["at"]
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]  # the write may fall on the day after the lock
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
TEXTS = json.loads((W / "tmp" / "r127-texts.json").read_text(encoding="utf-8"))
NOTESEG = c.fact(noteseg="ghi chú của quyết định: …")["noteseg"]  # the lead of the note as the page writes it (asserted from the red log below)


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


def fill(text, values):
    out = text
    for key, value in values.items():
        out = out.replace("{" + key + "}", str(value))
    assert "{" not in out and "}" not in out, out[:200]  # every placeholder is filled
    return out


def verdict_of(path):
    """(failed, passed, skipped, errors, seconds) read from the last verdict line of one pytest log given by path."""
    text = path.read_text(encoding="utf-8", errors="replace")
    line = next(part for part in reversed(text.split("\n")) if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part))

    def take(pattern):
        found = re.search(pattern, line)
        return found.group(1) if found else None

    # main session, after reading the script in full: an explicit key — the first version indexed the fact by the loop variable
    # `name` left behind by the loop over the three runtime checks below (it worked only because that loop ends on "committed")
    return c.fact(verdict=[take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s")])["verdict"]


# --- the full ledger read of this run: done by a reader agent before the lock; its coverage and usage are read from its report ---
READTXT = (W / "tmp" / "agent-127-read.txt").read_text(encoding="utf-8")
READL = re.search(r"LINES READ: (\d+) of (\d+) \(wrapped copy `\$W/tmp/r127-ledger-wrapped\.txt`, ledger lines L1–L(\d+), none skipped\)", READTXT)
assert READL and READL.group(1) == READL.group(2), READL and READL.groups()
assert "No owner request to stop, pause or not do something was found anywhere" in READTXT, "the reader does not state the stop-request state"
# the character reconciliation of this run's reader — a DIFFERENT sentence from run 126's (r126.py's regex does not match it):
# «`wc -l -c -m docs/AMC-AUTO-DEV-LEDGER.md` → `426 380180 307118`; `grep -c $'\r'` → `426` (CRLF), so 307118 − 852 (426 CR + 426 LF) = 306266 …»
READWC = re.search(r"`wc -l -c -m docs/AMC-AUTO-DEV-LEDGER\.md` → `(\d+) (\d+) (\d+)`; `grep -c \$'\\r'` → `(\d+)` \(CRLF\), "
                   r"so (\d+) − (\d+) \((\d+) CR \+ (\d+) LF\) = (\d+) — reconciles exactly with the brief's «(\d[\d ]*) ký tự»", READTXT)
assert READWC, "the reader's wc/grep reconciliation sentence is not in the known form"
WC_LINES, WC_BYTES, WC_CHARS, GREP_CR, SO_TOTAL, SO_MINUS, SO_CR, SO_LF, SO_REST, SO_BRIEF = READWC.groups()
assert (WC_LINES, WC_CHARS, GREP_CR, SO_TOTAL, SO_CR, SO_LF, SO_REST) == tuple([str(x) for x in (426, 307118, 426, 307118, 426, 426, 306266)]), READWC.groups()
assert SO_MINUS == str(int(SO_CR) + int(SO_LF)) and int(SO_TOTAL) - int(SO_MINUS) == int(SO_REST), READWC.groups()
READ_CHARS = int(SO_REST)
assert SO_BRIEF.replace(" ", "") == SO_REST, (SO_BRIEF, SO_REST)  # «306 266» with the space of the brief reads the same number
# cross-check by command: the ledger at 38ab5ce has exactly that many characters without CR and LF, and 426 lines
PREV_RAW = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
assert PREV_RAW.count("\n") == 426 and len(PREV_RAW) - PREV_RAW.count("\r") - PREV_RAW.count("\n") == READ_CHARS, \
    (PREV_RAW.count("\n"), len(PREV_RAW) - PREV_RAW.count("\r") - PREV_RAW.count("\n"), READ_CHARS)
READMETA = json.loads((W / "tmp" / "r127m-usage-agents.json").read_text(encoding="utf-8"))["reader"]
READUSE = READMETA["per_request"]
# the application's count of the reader's TOOL USES stands in the usage record next to the per-request sums; the number of
# model requests is a different number
assert isinstance(READMETA.get("tool_uses"), int) and READMETA["tool_uses"] >= READUSE["requests"], (READMETA.get("tool_uses"), READUSE["requests"])
READ = c.fact(read_lines=int(READL.group(3)), read_chars=READ_CHARS, reader_tokens=READUSE["tokens"], reader_requests=READUSE["requests"],
              reader_tools=READMETA["tool_uses"])
PREV_LED_NL = len(PREV_RAW.replace("\r\n", "\n").rstrip("\n").split("\n"))
assert READ["read_lines"] == PREV_LED_NL, (READ["read_lines"], PREV_LED_NL)  # the reader read the ledger of PREV, every line
READ_CH = f"{READ['read_chars']:,}".replace(",", " ")
READ_TEXT = (f"đọc đủ {READ['read_lines']} dòng của sổ ở `{PREV}`, {READ_CH} ký tự; {READ['reader_tokens']} token, "
             f"{READ['reader_requests']} lần gọi mô hình, {READ['reader_tools']} lần dùng công cụ")

# --- facts: Git (the sheet commit, then the item commit, on top of the records of run 126) --------------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 2, hist
SHEET_COMMIT, CODEFULL = hist[0], hist[1]
SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", SHEET_COMMIT).startswith("AD-59 run 127 sheet:"), "the sheet amendment goes first"
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 page of the decision note:"), "this is the item commit"
assert git(repo, "rev-parse", f"{CODEFULL}^").strip() == SHEET_COMMIT and git(repo, "rev-parse", f"{CODEFULL}^^").strip().startswith(PREV), "item -> sheet -> 38ab5ce"
assert sorted(git(repo, "show", "--name-only", "--format=", SHEET_COMMIT).split()) == ["docs/AMC-AUTO-DEV-LEDGER.md"], "the sheet commit holds the ledger only"
assert sorted(git(repo, "show", "--name-only", "--format=", CODEFULL).split()) == sorted(ITEMFILES), "the item commit holds exactly the five files"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {SHEET: ["docs/AMC-AUTO-DEV-LEDGER.md"], CODE: sorted(ITEMFILES)})
# the page run: the journey file only grows (+236/−0), the four older journeys stay byte for byte, one helper with two uses
DIFFJ = git(repo, "diff", f"{PREV}..{CODEFULL}", "--numstat", "--", "tests/browser_billing.py").strip()
ADDS_J, DELES_J = (int(x) for x in DIFFJ.split("\t")[:2]) if DIFFJ else (0, 0)
assert DELES_J == 0, (ADDS_J, DELES_J)  # the journey file only ever grows
OLD_J = git(repo, "show", f"{PREV}:tests/browser_billing.py").replace("\r\n", "\n")
NEW_J = (repo / "tests/browser_billing.py").read_text(encoding="utf-8").replace("\r\n", "\n")
MARK_J = '@pytest.mark.parametrize("api", ["sqlite"], indirect=True)'  # the four committed journeys stay byte-identical from here on
assert MARK_J in OLD_J and NEW_J[NEW_J.index(MARK_J):].startswith(OLD_J[OLD_J.index(MARK_J):]), "the four existing journeys stay byte-identical"
J5 = "def test_owner_reads_the_note_of_a_refund_decision_through_the_page"
assert J5 in NEW_J and J5 not in OLD_J, "the fifth journey is new in this run"
J_OLD = len(re.findall(r"^def (test_\w+)", OLD_J, re.M))
JOURNEYS = len(re.findall(r"^def (test_\w+)", NEW_J, re.M))
assert (J_OLD, JOURNEYS) == (4, 5), (J_OLD, JOURNEYS)  # four journeys before, five after (one appended)
DESK = (repo / "app/static/billing-desk.js").read_text(encoding="utf-8")
assert DESK.count("const decisionNote=") == 1 and DESK.count("decisionNote(r)") == 2, (DESK.count("const decisionNote="), DESK.count("decisionNote(r)"))  # one helper, two uses
assert "' · ghi chú của quyết định: '" in DESK and "textContent" in DESK, "the note lead is written as text"
REDFULL = (W / "logs" / f"{PREFIX}-journey-red.log").read_text(encoding="utf-8", errors="replace")
assert NOTESEG[:20] in REDFULL, "the note lead of the page stands in the red log of the old page"
c.fact(files_count=len(ITEMFILES), journeys=JOURNEYS, journey_append=ADDS_J, journey_deletions=DELES_J, sheet_commit=SHEET)

# --- the lock, the release of run 126, the gap, the model, the automation ----------------------------------------------------------------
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

# --- the fingerprint: NO append in this run; APPROVED at the head, on the copied tree and on the committed tree ------------------------
assert not list((W / "logs").glob(f"{PREFIX}-fp-append*.out")), "this run must NOT append a fingerprint (app/static and tests/ are outside the fingerprint scope)"
assert not (W / "logs" / f"{PREFIX}-lab-1.log").exists() and not (W / "logs" / f"{PREFIX}-sqlite-1.log").exists() \
    and not (W / "logs" / f"{PREFIX}-lab-migrate.log").exists(), "a page run runs no lab suite and no migrate"
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
COPIED = c.log(f"{PREFIX}-fp-check.out")
COMMITTED = c.log(f"{PREFIX}-fp-check-committed.out")
for name, text in (("head", HEADCHK), ("copied", COPIED), ("committed", COMMITTED)):
    assert "RESULT: APPROVED" in text and "REFUSED" not in text and "APPROVABLE" not in text, (name, text[-200:])
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", HEADCHK).group(1)
assert FPFULL in COPIED and FPFULL in COMMITTED, "the three checks name the same fingerprint"
FP12 = FPFULL[:12]
KEYS = list(FPKEEP)
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64, "the newest key of the lock file is the fingerprint checked (no append here)"
assert FPCOUNT == 223 and FP12 == "8102935b98cf", (FPCOUNT, FP12)  # the record of run 125, kept by run 126, stays newest
assert f"`{FP12}`" in TEXTS["field5"] and f"`{FP12}`" in TEXTS["luottruoc_head"], "the texts carry the fingerprint of the checks"
c.fact(fp=FP12, fpfull=FPFULL, fpcount=FPCOUNT)

# --- the document check: NAMES and STATEMENTS from the committed log; the working log gives the same numbers and lines ----
WORKCHK, COMMCHK = c.log(f"{PREFIX}-doccheck-working.out"), c.log(f"{PREFIX}-doccheck-committed.out")
assert WORKCHK.split("\n")[0].startswith(f"tree {SHEET} uncommitted={len(ITEMFILES)} | document check of AD-59"), WORKCHK.split("\n")[0]  # the working-tree check runs on the sheet commit, the five files uncommitted
assert COMMCHK.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | document check of AD-59"), COMMCHK.split("\n")[0]
DCW, DCC = (re.search(r"RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed", t) for t in (WORKCHK, COMMCHK))
assert DCW and DCC and DCW.groups() == DCC.groups() and DCC.group(1) == DCC.group(2) and DCC.group(4) == "0", (DCW and DCW.group(0), DCC and DCC.group(0))
assert WORKCHK.split("\n")[1:] == COMMCHK.split("\n")[1:], "the two document checks are identical from line 2 on"
DN = c.fact(names_ok=int(DCC.group(1)), names_total=int(DCC.group(2)), statements_ok=int(DCC.group(3)), statements_failed=int(DCC.group(4)))

# --- the journeys: the fifth red on the old page, then five green under the lock ---------------------------------------------------------
RED = verdict_of(W / "logs" / f"{PREFIX}-journey-red.log")
assert int(RED[0]) >= 1 and int(RED[1] or 0) == 0, RED  # the fifth journey is red on the old page
J = c.pytest_log(f"{PREFIX}-journey-1.log")["pytest"]
assert J["exit"] == 0 and int(J["passed"]) == JOURNEYS and "failed" not in J["line"] and "error" not in J["line"], J
assert c.log(f"{PREFIX}-journey-1.log").split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | browser journey tests/browser_billing.py (five journeys), AMC_TEST_PG unset, started "), c.log(f"{PREFIX}-journey-1.log").split("\n")[0]
JRED = c.fact(jred=f"{RED[0]} lỗi, {RED[4].replace('.', ',')} s")["jred"]
JGREEN = c.fact(jgreen=f"{J['passed']} đạt, {J['seconds'].replace('.', ',')} s")["jgreen"]
SCREENS = W / "evidence" / "AD-59" / "screens-127"
PICS = len(list(SCREENS.glob("note-*.png"))) if SCREENS.exists() else 0
assert PICS >= 1, PICS
OBS_PATH = SCREENS / "browser-observations-refund-note.json"
assert OBS_PATH.exists(), "the observation file browser-observations-refund-note.json is missing"
OBS = json.loads(OBS_PATH.read_text(encoding="utf-8"))
BROWSER = c.fact(browser=OBS.get("browser") or "")["browser"]
c.fact(journeys_facts={"red": list(RED), "green": [J["passed"], J["seconds"]], "screens": PICS, "browser": BROWSER})

# --- the default suite: finished, and the floor KEEPS its numbers -------------------------------------------------------------------------
DEFLOG = f"{PREFIX}-default-1.log"
DEFTXT = c.log(DEFLOG)
assert DEFTXT.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started "), DEFTXT.split("\n")[0]
A = c.pytest_log(DEFLOG, tree=CODE)["pytest"]
assert A["exit"] == 0 and "failed" not in A["line"] and "error" not in A["line"], A
SUITEAT = c.fact(suite_at=re.search(r"started (\d\d:\d\d):", DEFTXT.split("\n")[0]).group(1))["suite_at"]
FLOOR = c.fact(floor=[A["passed"] + A["skipped"], A["passed"], A["skipped"], A["subtests"]])["floor"]
assert FLOOR[0] == FLOOR[1] + FLOOR[2], (FLOOR, A["line"])
DEFSTAT = (W / "logs" / DEFLOG).stat()
LOCKDT = stamp_of(LOCKDAY, LOCKFULL.group(3))
assert DEFSTAT.st_mtime >= LOCKDT.timestamp(), "the default suite ended after the lock was taken"
DEFAULT = c.fact(default_seconds=A["seconds"].replace(".", ","))["default_seconds"]
k = c._line("| Sàn test |")
FLOOR_ROW_BEFORE = c.rows[k]
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[k])
assert HEADM and HEADM.group(1) == "23:26" and HEADM.group(3) == "13eddc9", HEADM and HEADM.groups()  # the present head of run 125
OLDFLOOR = c.fact(old_floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["old_floor"]
OLDHEAD7 = HEADM.group(3)
assert FLOOR == OLDFLOOR, (FLOOR, OLDFLOOR)  # the floor keeps its numbers: nothing but the page and the journey changed
FLOOR0, FLOOR1, FLOOR2, FLOOR3 = FLOOR
FLOORTXT = c.fact(floortxt=f"{FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)")["floortxt"]

# --- counters, schedule, items ---------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [126, 124, 2, 45, 3, 27], values
RUN = values[0] + 1
assert RUN == 127, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 128, NEXT
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [127, 125, 2, 45 + TALLY_DELTA, 4, 28], NEW_COUNTERS
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026", review_note
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("15", "16", "131"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131", ra32 and ra32.groups()
NEXT_R32 = c.fact(next_r32=int(ra32.group(4)))["next_r32"]
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển và (hai) lượt có khóa mà không ra kết quả kiểm chứng \(lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) và lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})\); ([\w ]+?) lượt không có khóa;", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]) and TOTALS.group(3) == words(values[2]) and TOTALS.group(8) == words(values[3]), TOTALS and TOTALS.groups()
assert words(127) == "một trăm hai mươi bảy" and words(125) == "một trăm hai mươi lăm" and words(45) == "bốn mươi lăm", (words(127), words(125))
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại; trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE = words_to_number(ACTIVE.group(7))
assert ORD_BEFORE == 5, ORD_BEFORE  # the row of run 126 says «lượt thứ năm liên tiếp» for the heads 125 and 126
ORD_AFTER = c.fact(ordinal_after=ORD_BEFORE + 1)["ordinal_after"]
assert words(ORD_AFTER) == "sáu", words(ORD_AFTER)
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {CHECKED_DAY} lúc {CHECKED})"),
        (ACTIVE.group(0), f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
                          f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {ACTIVE.group(8)}, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng"),
        (TOTALS.group(0), TOTALS.group(0).replace(TOTALS.group(1), words(RUN).capitalize(), 1).replace(TOTALS.group(2), words(values[1] + 1), 1))):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
assert f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and f"lượt thứ {words(ORD_AFTER)} liên tiếp" in NEW_LICH, NEW_LICH[:400]
assert "và hai lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026 và lượt 21:27 ngày 14/12/2026)" in NEW_LICH, "the failed-runs clause of «Lịch» stays"
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tb = {}
for r in items:
    key = r.rstrip().split("|")[-2].strip()
    tb[key] = tb.get(key, 0) + 1
DONE = tb["DONE"]
assert (len(items), DONE, tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"]) == (62, 25, 33, 1, 3), (len(items), tb)
c.items(len(items), DONE)
c.fact(counters=NEW_COUNTERS, counters_before=values, app=APPF["app"])

# --- archive part A: ONE journal row (6 cells); no decision row, no measurement row, no fingerprint row, no erratum row -----------------
DIH = next(i for i, r in enumerate(c.arows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
DBEFORE = 0
for r in c.arows[DIH + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DBEFORE += 1
assert DBEFORE == 13, DBEFORE  # the 11 rows before run 125 plus its two (the count the carried item names)
JR_VALUES = {"LOCKDAY": LOCKDAY, "LOCK": LOCK, "AT": AT, "CODE": CODE, "NAMES": DN["names_ok"], "STATEMENTS": DN["statements_ok"],
             "FLOORTXT": FLOORTXT, "RUN": RUN, "READ": READ_TEXT, "NEXT": NEXT, "SHEET": SHEET, "NOTESEG": NOTESEG,
             "JRED": JRED, "JGREEN": JGREEN}
JROW = fill(TEXTS["journal"], JR_VALUES)
assert f"(commit `{SHEET}`)" in JROW and f"(`{CODE}`)" in JROW and f"`{SHEET}` (phiếu), `{CODE}` (5 tệp" in JROW, "the journal names the sheet commit and the item commit"
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(JROW))
c.journal(JROW)  # the journal row of run 127, on top of the journal table
DBAFTER = DBEFORE  # no decision row is added by this run
c.fact(decisions_before=DBEFORE, decisions_after=DBAFTER)

# --- section 8: fields 5, 10, 11, 13, 14 and 15 of the AD-59 sheet grow; no other field changes -------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)], sorted(BEFORE_LEN, key=int)
trust_text(*(c.rows[i] for i in range(start, end)))
PREV_LED = PREV_RAW.replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert [n for n in BEFORE_LEN if BEFORE_LEN[n] != RUN_BEFORE[n]] == ["8", "11"], {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}  # the sheet amendment of this run stands before the records (the item commit holds no sheet document)
SH_VALUES = {"RUN": RUN, "AT": AT, "WDAY": WDAY, "CODE": CODE, "CODEFULL": CODEFULL, "SHEET": SHEET, "PREV": PREV, "FPCOUNT": FPCOUNT, "NEXT": NEXT, "NEXT_R32": NEXT_R32,
             "NAMES": DN["names_ok"], "STATEMENTS": DN["statements_ok"], "FLOORTXT": FLOORTXT, "JGREEN": JGREEN, "JRED": JRED}
FIELD10 = fill(TEXTS["field10"], SH_VALUES)
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run
c.brief(HEADING, "5. Current baseline commit", fill(TEXTS["field5"], SH_VALUES))
CHUALAM = "Chưa làm: một lượt trang hiện ghi chú của quyết định, lượt đóng hạng mục. |"
f10 = [i for i in range(start, end) if c.rows[i].startswith("| 10. Acceptance criteria |")]
assert len(f10) == 1, (len(f10),)
row10 = c.rows[f10[0]]
assert row10.rstrip().endswith(CHUALAM), "field 10 must end with the «Chưa làm» sentence run 126 wrote"
c.rows[f10[0]] = row10.rstrip()[:-len(CHUALAM)] + FIELD10 + " |"  # the trailing «Chưa làm» of run 126 becomes the new progress note
c.brief(HEADING, "11. Test requirements", fill(TEXTS["field11_note"], SH_VALUES))
c.brief(HEADING, "13. Documentation requirements", fill(TEXTS["field13"], SH_VALUES))
c.brief(HEADING, "14. Required evidence", fill(TEXTS["field14"], SH_VALUES))
c.brief(HEADING, "15. Stop, rollback, handoff", fill(TEXTS["field15"], SH_VALUES))
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700 and TOTAL["11"] <= 500, (TOTAL,)  # the caps of review 12 count the whole run (sheet included)
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "11", "13", "14", "15")), GROWN  # only the six fields of a page run grow here
assert BEFORE_LEN["11"] > RUN_BEFORE["11"], "the sheet amendment of field 11 stands before the note is appended"

# --- section 7: the row of AD-59 names the page; the old tail is read from the row of PREV by rindex ----------------------------------------
prow = next(r for r in PREV_LED if r.startswith(f"| {ITEM} |"))
OLD_TAIL = prow[prow.rindex("còn trang hiện ghi chú của quyết định, lượt đóng hạng mục"):]
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
trust_text(prow)
c.swap(f"| {ITEM} |", OLD_TAIL, fill(TEXTS["row7_new"], SH_VALUES) + " | IN_PROGRESS |")

# --- the ledger: counters; the new «Sàn test» head and the demoted present head; the other floor rows stay ---------------------------------
c.counters(*NEW_COUNTERS, review_note)
assert NEW_LICH == c.rows[c._line("| Lịch |")]
SAN_OLD_PREFIX = HEADM.group(0)  # «Mặc định (SQLite): chạy lại ở lượt 23:26 … 43 subtest đạt»
san_row = c.rows[k]
assert san_row.count(SAN_OLD_PREFIX) == 1, "the head of «Sàn test» moved"
DEMOTED = SAN_OLD_PREFIX[len("Mặc định (SQLite): chạy lại ở lượt "):]  # «23:26 ngày 17/12/2026 trên cây sạch `13eddc9` …» — the new head ends with «Trước đó, lượt »
SAN_NEW_HEAD = fill(TEXTS["san_head_new"], dict(SH_VALUES, FLOOR0=FLOOR0, FLOOR1=FLOOR1, FLOOR2=FLOOR2, FLOOR3=FLOOR3, SUITEAT=SUITEAT))
assert SAN_NEW_HEAD.endswith("Trước đó, lượt "), SAN_NEW_HEAD[-80:]
assert f"{FLOOR0} phép thử thu thập, {FLOOR1} đạt, {FLOOR2} bỏ qua, 0 lỗi, 0 xfail, {FLOOR3} subtest đạt" in SAN_NEW_HEAD
c.swap("| Sàn test |", SAN_OLD_PREFIX, SAN_NEW_HEAD + DEMOTED)  # the new head (its tail «Trước đó, lượt ») leads into the demoted present head
NEWSAN = c.rows[k]
assert NEWSAN.count(f"trên cây sạch `{CODE}`") == 1 and NEWSAN.count(f"trên cây sạch `{OLDHEAD7}`") >= 1, "the new head names the tree of this run, the demoted one keeps 13eddc9"
assert "sàn giữ số" in SAN_NEW_HEAD, SAN_NEW_HEAD[-200:]
fp_row = c.rows[c._line("| Fingerprint runtime |")]
assert fp_row in c.old, "the «Fingerprint runtime» row must stay as it is in this run"
kt_row = c.rows[c._line("| Kiểm thử |")]
assert kt_row in c.old and c.rows[c._line("| Lab |")] in c.old and c.rows[c._line("| Bộ đầy đủ có PostgreSQL |")] in c.old, \
    "«Kiểm thử», «Lab» and «Bộ đầy đủ có PostgreSQL» must stay as they are in this run"

# --- «Hạng mục đang làm», «Việc kế», «Kế tiếp», the checkpoint ----------------------------------------------------------------------------
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
HD_AFTER = TEXTS["hd_insert_after"]
assert hd.count(HD_AFTER) == 1, "the anchor after which the page sentence is inserted moved"
c.swap(HD, HD_AFTER, HD_AFTER + fill(TEXTS["hd_insert"], SH_VALUES))
HD_PLAN = TEXTS["hd_plan_old"]
assert hd.count(HD_PLAN) == 1, "the plan sentence of «Hạng mục đang làm» moved"
assert "lượt 127" in HD_PLAN and "lượt đóng hạng mục" in HD_PLAN
c.swap(HD, HD_PLAN, fill(TEXTS["hd_plan_new"], SH_VALUES))
assert hd.count("mục tiêu SQLite") == 1, "the carried wording item of «Hạng mục đang làm» stands once"
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
VK_HEAD = TEXTS["vk_plan_old_head"]
assert vk.count(VK_HEAD) == 1, "the plan head of «Việc kế» moved"
DEC12M = re.search(r"\), (\d+) quyết định ở lưu trữ phần B;", vk)
assert DEC12M and DEC12M.group(1) == "12", DEC12M and DEC12M.groups()  # the number the row carries (verified by name-count below)
c.fact(dec_row_carried=int(DEC12M.group(1)))
c.swap(VK, VK_HEAD, fill(TEXTS["vk_plan_new_head"], SH_VALUES))
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2  # the last segment is the one of the run before (126), written by its own closing
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
KT_VALUES = dict(SH_VALUES, FLOOR0=FLOOR0, FLOOR1=FLOOR1, FLOOR2=FLOOR2)
c.tail(KE, LASTSEG, LASTSEG + fill(TEXTS["ketiep_tail"], KT_VALUES))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
print("the present «Việc ưu tiên:» span of the checkpoint, printed before the replacement:")
PRIO = re.search(r"Việc ưu tiên: lượt 127 là một lượt trang cho trang hiện ghi chú của quyết định hoàn tiền \(đang IN_PROGRESS sau khi tài liệu vận hành ở `2d778ea` từ lượt 01:04 ngày 18/12/2026; .*?chờ chủ dự án\);", cp)
assert PRIO, "the «Việc ưu tiên» sentence of run 126 moved"
print(PRIO.group(0))
RUN126ROW = re.search(r"Lượt 126 viết tài liệu vận hành `docs/BILLING-OPERATIONS\.md` và dòng SAA-05 của hai tài liệu trạng thái ở `2d778ea` \(theo `docs/PR16-ONBOARDING\.md`; 310 tên khác nhau đối chiếu bằng lệnh với mã; không đổi mã, không fingerprint mới, không chạy lại bộ mặc định\)\. ", cp)
LICHCP = re.search(re.escape(TEXTS["cp_lich_old_head"]), cp)
AUTOCHECK = TEXTS["cp_auto_old"]
BEG1 = TEXTS["cp_beg1_old"]
BEG2 = TEXTS["cp_beg2_old"]
assert PRIO and RUN126ROW and LICHCP and cp.count(AUTOCHECK) == 1 and cp.count(BEG1) == 1 and cp.count(BEG2) == 1, \
    (bool(PRIO), bool(RUN126ROW), bool(LICHCP), cp.count(AUTOCHECK), cp.count(BEG1), cp.count(BEG2))
CP_RUN127 = fill(TEXTS["cp_run127"], SH_VALUES)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), fill(TEXTS["cp_prio_new"], SH_VALUES)),
        (RUN126ROW.group(0), CP_RUN127 + RUN126ROW.group(0)),
        (TEXTS["cp_lich_old_head"], fill(TEXTS["cp_lich_new_head"], dict(SH_VALUES, EN=EN, STATUS=STATUS, PREVRUN=values[0], ORDW=words(ORD_AFTER)))),
        (AUTOCHECK, fill(TEXTS["cp_auto_new"], SH_VALUES)),
        (BEG1, fill(TEXTS["cp_beg1_new"], SH_VALUES)),
        (BEG2, fill(TEXTS["cp_beg2_new"], SH_VALUES))):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"
assert CP_RUN127 in CPNEW and CPNEW.index(CP_RUN127) < CPNEW.index(RUN126ROW.group(0)), "the run-127 sentence stands before the run-126 sentence"
assert f"Lần review 8 kế (lần thứ 16) ở đầu lượt {NEXT_R32}" in CPNEW and f"lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}" in CPNEW
assert f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW and "của thanh toán ở mức 5" in CPNEW
assert TEXTS["cp_beg1_old"] not in CPNEW and TEXTS["cp_beg2_old"] not in CPNEW

# --- «Lượt trước»: the whole row replaced; the carried block carried VERBATIM with its counts re-verified by command ------------------------
NEW_VK, NEW_HD = c.rows[c._line(VK)], c.rows[c._line(HD)]
OLDLP = c.rows[c._line("| Lượt trước |")]
trust_text(OLDLP)  # the numbers of the row being replaced stand again in the new one (carried block, still-open items)
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
PGRUNM = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", OLDLP)
assert PGRUNM, "the carried report about the full PostgreSQL suite is not where it was"
DUP = c.fact(dup_ad070809=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("09:45 ngày 13/12/2026", "11:07 ngày 13/12/2026", "14:04 ngày 13/12/2026")],
             dup_ad575860=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")],
             dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), dup_sqlite=NEW_HD.count("mục tiêu SQLite"),
             pg_sentence=sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")), pg_rerun_run=PGRUNM.group(1),
             f6_pages=next(r for r in c.rows[start:end] if r.startswith("| 6. ")).count("Trang `#/billing`"))
assert all(n == 2 for n in DUP["dup_ad070809"] + DUP["dup_ad575860"]) and DUP["dup_stage"] == 2, DUP
assert DUP["dup_sqlite"] == 1 and DUP["pg_sentence"] == 1 and DUP["f6_pages"] == 2, DUP
WSTREAK = c.fact(wording_streak=NEW_LICH.count("sau một lượt liên tiếp báo tạm dừng"))["wording_streak"]
assert WSTREAK == 1, WSTREAK  # the sentence stands once in «Lịch»; the wording item stays open
BI = next(i for i, r in enumerate(c.rows) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))


def bcells(row):
    return len(re.sub(r"`[^`]*`", "", row).strip().strip("|").split("|"))


BCOLS = bcells(c.rows[BI])
BBODY = []
for r in c.rows[BI + 2:]:
    if not r.startswith("|"):
        break
    BBODY.append(bcells(r))
BAD = c.fact(blocker_bad=BBODY.count(BCOLS - 1), blocker_cells=BCOLS - 1, blocker_cols=BCOLS, blocker_head_pos=(BBODY.index(BCOLS - 1) + 1 if BCOLS - 1 in BBODY else 0))
assert BAD["blocker_bad"] == 10 and BAD["blocker_head_pos"] == 2, BAD  # the carried count of the blocker rows is still true
# the carried block, from «Chỉ báo, chưa sửa (» to «(câu chữ, số đếm). », carried VERBATIM (its decision count re-read)
i0 = OLDLP.index("Chỉ báo, chưa sửa (")
ENDM = "— số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). "
i1 = OLDLP.index(ENDM, i0) + len(ENDM)
CARRIED = OLDLP[i0:i1]
DECITEM = re.search(r"số «(\d+) quyết định ở lưu trữ phần B» ở «Việc kế»: đếm bằng lệnh các dòng có tên AD-59 ở bảng quyết định của phần B cho ra (\d+) dòng \((\d+) dòng trước hai dòng của lượt 125\)", CARRIED)
assert DECITEM and DECITEM.group(1) == DEC12M.group(1) and DECITEM.group(2) == str(DBEFORE) and DECITEM.group(3) == str(DBEFORE - 2), \
    (DECITEM and DECITEM.groups(), DBEFORE)  # 13 = 11 + the two of run 125, while the row carries 12 — still true, carried verbatim
assert "lượt 125" in DECITEM.group(0)
# the still-open items of the read, re-verified by command before they are written again
GAPLICH = int(re.search(r"(\d+) phút từ lúc lượt 121 nhả khóa", NEW_LICH).group(1))
GAPROWS = [r for r in c.arows if "1756 phút" in r]
GAPVALS = {re.search(r"và (\d+) phút", r).group(1) for r in GAPROWS}
assert len(GAPROWS) == 2 and GAPVALS == {"1756"} and GAPLICH == 1755, (len(GAPROWS), GAPVALS, GAPLICH)
CCOLD = re.search(r"thông điệp commit `([0-9a-f]{7})` nói «archive \+(\d+)» mà `git show --numstat` cho (\d+) dòng thêm ở lưu trữ", OLDLP)
assert CCOLD, "the commit-message item is not in the row of run 126"
CCSAY, CCNUM = int(CCOLD.group(2)), int(CCOLD.group(3))
assert git(repo, "log", "-1", "--format=%s", CCOLD.group(1)).startswith("AD-59 run 123 records:"), CCOLD.group(1)
CCARC = int(re.search(r"^(\d+)\t\d+\tdocs/AMC-AUTO-DEV-ARCHIVE\.md$", git(repo, "show", "--numstat", "--format=", CCOLD.group(1)), re.M).group(1))
assert CCARC == CCNUM == 18 and CCSAY == 17, (CCARC, CCNUM)
c.fact(ccold=CCOLD.group(1), cc_say=CCSAY, cc_archive_numstat=CCNUM, gap_lich=GAPLICH, gap_archive=sorted(GAPVALS)[0])
assert f"khoảng giữa lượt 121 và lượt 122 là {GAPLICH} phút ở «Lịch» nhưng {sorted(GAPVALS)[0]} phút" in OLDLP
# the run-113 measurement carries three end labels (a wording item of this run's read), re-verified by command
L113 = [len(re.findall(r"13:58 đến 15:02", "\n".join(c.rows))), len(re.findall(r"13:58 đến 15:10", "\n".join(c.arows))), len(re.findall(r"2026-12-15, 13:58 đến 15:15", "\n".join(c.arows)))]
assert L113[0] >= 1 and L113[1] == 2 and L113[2] == 1, L113
c.fact(labels_113_ledger=L113[0], labels_113_partd=L113[1], labels_113_journal=L113[2])
# the run-123 journal double count, re-verified in the archive
J123 = [r for r in c.arows if "4 hành trình đạt dưới khóa (4 đạt" in r]
assert len(J123) == 1, len(J123)
STILL = re.search(r"Bản đọc vẫn báo, chưa sửa: .*?chưa dòng nào nói rõ\. ", OLDLP)
assert STILL, "the carried reader report of run 126 is not where it was"
LP_VALUES = dict(SH_VALUES, LOCKDAY=LOCKDAY, LOCK=LOCK, READ=READ_TEXT, EN=EN, STATUS=STATUS, NOTESEG=NOTESEG, JRED=JRED, JGREEN=JGREEN)
c.replace("| Lượt trước |",
          "| Lượt trước | " + fill(TEXTS["luottruoc_head"], LP_VALUES) + TEXTS["luottruoc_repairs_intro"] + TEXTS["luottruoc_limits"] + CARRIED
          + TEXTS["luottruoc_history"] + STILL.group(0)
          + f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại). |")
NEWLP = c.rows[c._line("| Lượt trước |")]
assert "Chỉ báo, chưa sửa" in NEWLP and "đều đứng trong «Việc kế» hai lần" in NEWLP and "chưa nói đến lần chạy lại ở lượt" in NEWLP
assert "Bản đọc trọn sổ của lượt này không tìm ra chỗ đếm sai mới" in NEWLP and "Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử)" in NEWLP
assert f"cho ra {DBEFORE} dòng ({DBEFORE - 2} dòng trước hai dòng của lượt 125)" in NEWLP
assert "phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc" in NEWLP
assert NEWLP.rstrip().endswith(f"liên tiếp báo hoạt động trở lại). |")

# the ordinal rule of the brief: after the write no «lượt thứ năm liên tiếp» remains and three «lượt thứ sáu liên tiếp» stand
assert sum(r.count("lượt thứ năm liên tiếp") for r in c.rows) == 0, "an old ordinal of the fifth consecutive active run remains"
ORD3 = [r.startswith("| Lượt trước |") or r.startswith("| Lịch |") or r.startswith("**Checkpoint cho lượt kế") for r in c.rows if r.count("lượt thứ sáu liên tiếp")]
assert sum(r.count("lượt thứ sáu liên tiếp") for r in c.rows) == 3 and all(ORD3), sum(r.count("lượt thứ sáu liên tiếp") for r in c.rows)

FACTS = {"run": RUN, "label": PREFIX, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": "page run: the page app/static/billing-desk.js shows the note of a refund decision (decisionNote, two uses, textContent) and the FIFTH Chromium journey, three documents repaired in the same item commit; NO fingerprint (app/static and tests/ are outside its scope), no migrate, no model call, no decision row, no lesson",
         "head": CODE, "head_full": CODEFULL, "sheet_commit": SHEET, "prev": PREV, "files": sorted(ITEMFILES), "files_count": len(ITEMFILES),
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": tb},
         "doccheck": {"names_ok": DN["names_ok"], "names_total": DN["names_total"], "statements_ok": DN["statements_ok"], "statements_failed": DN["statements_failed"]},
         "journeys": {"red": list(RED), "green": [J["passed"], J["seconds"]], "screens": PICS, "browser": BROWSER},
         "default": {"collected": FLOOR[0], "passed": FLOOR[1], "skipped": FLOOR[2], "subtests": FLOOR[3], "seconds": A["seconds"], "exit": A["exit"],
                     "old_floor": OLDFLOOR, "floor_unchanged": True, "suite_at": SUITEAT},
         "fingerprint": {"fp": FP12, "full": FPFULL, "count": FPCOUNT, "no_append": True},
         "next_run": NEXT, "next_r32": NEXT_R32, "ordinal_after": ORD_AFTER,
         "reader": {"lines": READ["read_lines"], "chars": READ["read_chars"], "tokens": READ["reader_tokens"], "requests": READ["reader_requests"],
                    "tools": READ["reader_tools"]},
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10),
         "repairs": {"documents": sorted(f for f in ITEMFILES if f.startswith("docs/")), "san_test_head": f"new head on {CODE} keeps the floor numbers of {OLDHEAD7}; the run-125 head demoted behind it"},
         "carried_reports": DUP, "blocker": BAD, "decisions": {"before": DBEFORE, "after": DBAFTER, "row_carried": int(DEC12M.group(1)), "prev": DBEFORE - 2},
         "still_open": {"gap_lich": GAPLICH, "gap_archive": sorted(GAPVALS)[0], "cc": CCOLD.group(1), "cc_say": CCSAY, "cc_num": CCNUM, "labels_113": L113}}
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items), DONE)
print(FACTS)
if not DRY:
    (W / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
    (W / "evidence" / "AD-59" / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
    print("closing-facts written")
print(c.write())
