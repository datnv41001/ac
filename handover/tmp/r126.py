"""Run 126 (AD-59l, item AD-59): the closing script of a DOCUMENTATION RUN — the operations handbook
`docs/BILLING-OPERATIONS.md` (five sections of docs/PR16-ONBOARDING.md) and the SAA-05 lines of the two status documents
are committed by the main session's item commit BEFORE this script runs; the records record the document check, the
floor that does NOT move (no code change: the code tree still equals the tree of the floor `13eddc9`; no suite, no
fingerprint — `docs/` is outside its scope —, no migrate, no model call) and ONE counted repair of the «Sàn test» head
found by the full ledger read: the head names two files while `git show --name-only 13eddc9` names THREE (the third is
`migrations/registry-runtime.lock.json`). AD-59 stays IN_PROGRESS; run 127 is the page run that shows the note of the
refund decision, then the closing run of the item. Models of documentation runs: r108.py and r112.py (floor stated, not
moved; item commit documents only). Every number is read by command from Git, the files or the logs (prefix `AD-59l`).
Usage: r126.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, ITEM = "AD-59l", "44506d8", "AD-59"
RELEASE = "AD-59k-release.log"  # the release log of run 125, the run before this one (the gap is measured from its release)
ITEMFILES = [line.strip() for line in (W / "tmp" / "r126-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(ITEMFILES) == 3 and all(f.startswith("docs/") for f in ITEMFILES), ITEMFILES  # the three documents of the item
FPKEEP = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
c = Closing(repo, W, DRY, "r126")
AT = c.clock()["at"]
WDAY = c.fact(write_day=datetime.now().strftime("%d/%m/%Y"))["write_day"]  # the write may fall on the day after the lock
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
TEXTS = json.loads((W / "tmp" / "r126-texts.json").read_text(encoding="utf-8"))
assert TEXTS["luottruoc_repairs_intro"].startswith("Sửa trong lượt này"), TEXTS["luottruoc_repairs_intro"][:60]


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


# --- the full ledger read of this run: done by a reader agent before the lock; its coverage and usage are read from its report ---
READTXT = (W / "tmp" / "agent-126-read.txt").read_text(encoding="utf-8")
READL = re.search(r"LINES READ: (\d+) of (\d+) \(wrapped copy `\$W/tmp/r126-ledger-wrapped\.txt`, ledger lines L1–L(\d+), none skipped\)", READTXT)
assert READL and READL.group(1) == READL.group(2), READL and READL.groups()
assert "No owner request to stop, pause or not do something was found anywhere" in READTXT, "the reader does not state the stop-request state"
READMETA = json.loads((W / "tmp" / "r126m-usage-agents.json").read_text(encoding="utf-8"))["reader"]
READUSE = READMETA["per_request"]
READ_CHARS = int(re.search(r"content chars excluding the \d+ CR and \d+ LF = (\d+)", READTXT).group(1))
# the application's count of the reader's TOOL USES stands in the usage record next to the per-request sums; the number of
# model requests is a different number (the main session's review of the first rehearsal report: 59 tool uses in 42 requests)
assert isinstance(READMETA.get("tool_uses"), int) and READMETA["tool_uses"] >= READUSE["requests"], (READMETA.get("tool_uses"), READUSE["requests"])
READ = c.fact(read_lines=int(READL.group(3)), read_chars=READ_CHARS, reader_tokens=READUSE["tokens"], reader_requests=READUSE["requests"],
              reader_tools=READMETA["tool_uses"])
PREV_LED_NL = len(git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").rstrip("\n").split("\n"))
assert READ["read_lines"] == PREV_LED_NL, (READ["read_lines"], PREV_LED_NL)  # the reader read the ledger of PREV, every line
READ_CH = f"{READ['read_chars']:,}".replace(",", " ")
READ_TEXT = (f"đọc đủ {READ['read_lines']} dòng của sổ ở `{PREV}`, {READ_CH} ký tự; {READ['reader_tokens']} token, "
             f"{READ['reader_requests']} lần gọi mô hình, {READ['reader_tools']} lần dùng công cụ")

# --- facts: Git (ONE commit after the records of run 125: the item commit, documents only) --------------------------------------------
hist = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(hist) == 1, hist
CODEFULL = hist[0]
CODE = CODEFULL[:7]
assert git(repo, "log", "-1", "--format=%s", CODEFULL).startswith("AD-59 billing operations document:"), "this is the item commit"
assert sorted(git(repo, "show", "--name-only", "--format=", CODEFULL).split()) == sorted(ITEMFILES), "the item commit holds exactly the three documents"
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: sorted(ITEMFILES)})  # run_close keys the commits by their short hash
# the code tree still equals the tree of the floor `13eddc9` (a documentation run: no code change)
FLOORM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", c.rows[c._line("| Sàn test |")])
assert FLOORM and FLOORM.group(3) == "13eddc9", FLOORM and FLOORM.groups()
FLOOR_TREE, FLOOR = FLOORM.group(3), [int(x) for x in FLOORM.group(5, 6, 7, 8)]
assert FLOOR == [1319, 798, 521, 43], FLOOR  # the floor of run 125, unchanged (no suite ran in this run)
assert git(repo, "log", "-1", "--format=%s", FLOOR_TREE).startswith("AD-59 part three except tests:"), "the floor tree is the item commit of run 125"
SINCE_FLOOR = [f for f in git(repo, "diff", "--name-only", FLOOR_TREE, "HEAD").split() if f]
assert SINCE_FLOOR and all(f.startswith("docs/") for f in SINCE_FLOOR), SINCE_FLOOR  # the code tree equals the tree of the floor
c.fact(files_since_floor=len(SINCE_FLOOR))
c.fact(prev=PREV, prev_full=git(repo, "rev-parse", PREV).strip(), floor_tree=FLOOR_TREE, floor=FLOOR, floortxt=f"{FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)",
       files_count=len(ITEMFILES), files=ITEMFILES, itemfiles_docs="ba tệp tài liệu",
       pr9="PR9-TRACEABILITY.md", pr16="docs/PR16-ONBOARDING.md", saa="SAA-05", label=PREFIX,
       page_model="$W/tmp/r120.py", doccheck_tool="$W/tmp/r126m_doccheck.py", r113=113)

# --- the counted repair of the «Sàn test» head, verified by command before the swap ----------------------------------------------------
SAN = c.rows[c._line("| Sàn test |")]
trust_text(SAN)
REPAIR_FILES = sorted(git(repo, "show", "--name-only", "--format=", FLOOR_TREE).split())
assert REPAIR_FILES == ["app/billing_payments.py", "migrations/registry-runtime.lock.json", "tests/test_billing_payments.py"], REPAIR_FILES
FP12ROW = re.search(r"fingerprint mới nhất `([0-9a-f]{12})`", c.rows[c._line("| Fingerprint runtime |")])
assert FP12ROW, "the fingerprint row names its newest fingerprint"
FP12 = FP12ROW.group(1)
OLDSAN = f"`tests/test_billing_payments.py`, fingerprint runtime `{FP12}`"
NEWSAN = f"`tests/test_billing_payments.py`, `migrations/registry-runtime.lock.json`, fingerprint runtime `{FP12}`"
assert SAN.count(OLDSAN) == 1 and NEWSAN not in SAN, (SAN.count(OLDSAN), "the repair of the «Sàn test» head is not where the reader named it")

# --- the lock, the release of run 125, the gap, the model, the automation ----------------------------------------------------------------
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log(RELEASE)).group(1))["prev_release"]
assert PREV_RELEASE == "23:27:29", PREV_RELEASE  # the release of run 125 named by the brief, re-read by command here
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

# --- the fingerprint: NO append in this run; APPROVED at the head and on the committed tree, the record of run 125 stays newest ----
assert not list((W / "logs").glob(f"{PREFIX}-fp-append*.out")), "this run must NOT append a fingerprint (docs/ is outside the fingerprint scope)"
assert not (W / "logs" / f"{PREFIX}-default-1.log").exists() and not (W / "logs" / f"{PREFIX}-sqlite-1.log").exists() \
    and not (W / "logs" / f"{PREFIX}-lab-1.log").exists() and not (W / "logs" / f"{PREFIX}-ruff.log").exists() \
    and not (W / "logs" / f"{PREFIX}-lab-migrate.log").exists(), "a documentation run runs no suite and no migrate"
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
COMMITTED = c.log(f"{PREFIX}-fpcheck-committed.out")
for name, text in (("head", HEADCHK), ("committed", COMMITTED)):
    assert "RESULT: APPROVED" in text and "REFUSED" not in text and "APPROVABLE" not in text, (name, text[-200:])
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", HEADCHK).group(1)
assert FPFULL in COMMITTED, "the head and the committed checks name the same fingerprint"
assert FPFULL[:12] == FP12, (FPFULL[:12], FP12)  # the checks carry the newest record of the lock file
KEYS = list(FPKEEP)
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64, "the newest key of the lock file is the fingerprint checked (no append here)"
assert f"`{FP12}`" in TEXTS["field5"] and f"`{FP12}`" in TEXTS["luottruoc_head"], "the texts carry the fingerprint of the checks"
c.fact(fp=FP12, fpfull=FPFULL, fpcount=FPCOUNT)

# --- the document check: NAMES and STATEMENTS from the committed log; the working log gives the same numbers and lines ----
WORKCHK, COMMCHK = c.log(f"{PREFIX}-doccheck-working.out"), c.log(f"{PREFIX}-doccheck-committed.out")
assert WORKCHK.split("\n")[0].startswith(f"tree {PREV} uncommitted={len(ITEMFILES)} | document check of AD-59"), WORKCHK.split("\n")[0]
assert COMMCHK.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | document check of AD-59"), COMMCHK.split("\n")[0]
DCW, DCC = (re.search(r"RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed", t) for t in (WORKCHK, COMMCHK))
assert DCW and DCC and DCW.groups() == DCC.groups() and DCC.group(1) == DCC.group(2) and DCC.group(4) == "0", (DCW and DCW.group(0), DCC and DCC.group(0))
assert WORKCHK.split("\n")[1:] == COMMCHK.split("\n")[1:], "the two document checks are identical from line 2 on"
DN = c.fact(names_ok=int(DCC.group(1)), names_total=int(DCC.group(2)), statements_ok=int(DCC.group(3)), statements_failed=int(DCC.group(4)))

# --- counters, schedule, items ---------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [125, 123, 2, 45, 2, 26], values
RUN = values[0] + 1
assert RUN == 126, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 127, NEXT
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [126, 124, 2, 45 + TALLY_DELTA, 3, 27], NEW_COUNTERS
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
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE = words_to_number(ACTIVE.group(7))
assert ORD_BEFORE == 4, ORD_BEFORE  # the row of run 125 says «lượt thứ bốn liên tiếp» for the heads 124 and 125
ORD_AFTER = c.fact(ordinal_after=ORD_BEFORE + 1)["ordinal_after"]
assert words(ORD_AFTER) == "năm", words(ORD_AFTER)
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
assert words(126) == "một trăm hai mươi sáu" and words(124) == "một trăm hai mươi bốn" and words(45) == "bốn mươi lăm", (words(126), words(124))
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
DBE_125 = DBEFORE - 2
JR_VALUES = {"LOCKDAY": LOCKDAY, "LOCK": LOCK, "AT": AT, "CODE": CODE, "NAMES": DN["names_ok"], "STATEMENTS": DN["statements_ok"],
             "FLOORTXT": f"{FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)", "RUN": RUN, "READ": READ_TEXT,
             "NFILES": len(ITEMFILES), "NEXT": NEXT}
JROW = fill(TEXTS["journal"], JR_VALUES)
assert f"đo trên cây `{FLOOR_TREE}`" in JROW, "the journal names the floor tree the floor keeps"
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(JROW))
c.journal(JROW)  # the journal row of run 126, on top of the journal table
DBAFTER = DBEFORE  # no decision row is added by this run
c.fact(decisions_before=DBEFORE, decisions_after=DBAFTER)

# --- section 8: fields 5, 10, 13, 14 and 15 of the AD-59 sheet grow; no other field changes ---------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)], sorted(BEFORE_LEN, key=int)
trust_text(*(c.rows[i] for i in range(start, end)))
PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
pstart = next(i for i, r in enumerate(PREV_LED) if r.startswith(HEADING))
pend = next(i for i in range(pstart + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))
RUN_BEFORE = {re.match(r"^\| (\d+)\. ", PREV_LED[i]).group(1): len(PREV_LED[i]) for i in range(pstart, pend) if re.match(r"^\| \d+\. ", PREV_LED[i])}
assert all(BEFORE_LEN[n] == RUN_BEFORE[n] for n in BEFORE_LEN), {n: BEFORE_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN}
SH_VALUES = {"RUN": RUN, "AT": AT, "WDAY": WDAY, "CODE": CODE, "CODEFULL": CODEFULL, "PREV": PREV, "FPCOUNT": FPCOUNT, "NEXT": NEXT, "NEXT_R32": NEXT_R32,
             "NAMES": DN["names_ok"], "STATEMENTS": DN["statements_ok"],
             "FLOORTXT": f"{FLOOR[0]} thu thập ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest)"}
FIELD10 = fill(TEXTS["field10"], SH_VALUES)
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run
c.brief(HEADING, "5. Current baseline commit", fill(TEXTS["field5"], SH_VALUES))
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
c.brief(HEADING, "13. Documentation requirements", fill(TEXTS["field13"], SH_VALUES))
c.brief(HEADING, "14. Required evidence", fill(TEXTS["field14"], SH_VALUES))
c.brief(HEADING, "15. Stop, rollback, handoff", fill(TEXTS["field15"], SH_VALUES))
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
TOTAL = c.fact(total_growth={n: AFTER_LEN[n] - RUN_BEFORE[n] for n in BEFORE_LEN})["total_growth"]
assert TOTAL["10"] <= 700, (TOTAL,)  # the cap of review 12 counts the whole run
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("5", "10", "13", "14", "15")), GROWN  # only the five fields of a documentation run grow here

# --- section 7: the row of AD-59 names the documents; the old tail is read from the row of PREV by rindex ----------------------------------
prow = next(r for r in PREV_LED if r.startswith(f"| {ITEM} |"))
OLD_TAIL = prow[prow.rindex("còn tài liệu `docs/BILLING-OPERATIONS.md`, trang hiện ghi chú của quyết định"):]
assert c.rows[c._line(f"| {ITEM} |")].endswith(OLD_TAIL)
trust_text(prow)
c.swap(f"| {ITEM} |", OLD_TAIL, fill(TEXTS["row7_new"], SH_VALUES) + " | IN_PROGRESS |")

# --- the ledger: counters, the counted repair of «Sàn test»; the floor rows otherwise stay -------------------------------------------------
c.counters(*NEW_COUNTERS, review_note)
assert NEW_LICH == c.rows[c._line("| Lịch |")]
c.swap("| Sàn test |", OLDSAN, NEWSAN)
assert c.rows[c._line("| Sàn test |")].count(NEWSAN) == 1
fp_row = c.rows[c._line("| Fingerprint runtime |")]
assert fp_row in c.old, "the «Fingerprint runtime» row must stay as it is in this run"
kt_row = c.rows[c._line("| Kiểm thử |")]
assert kt_row in c.old and c.rows[c._line("| Lab |")] in c.old and c.rows[c._line("| Bộ đầy đủ có PostgreSQL |")] in c.old, \
    "«Kiểm thử», «Lab» and «Bộ đầy đủ có PostgreSQL» must stay as they are in this run"

# --- «Hạng mục đang làm», «Việc kế», «Kế tiếp», the checkpoint ----------------------------------------------------------------------------
HD = "| Hạng mục đang làm |"
hd = c.rows[c._line(HD)]
trust_text(hd)
HD_AFTER = "hành trình Chromium thứ tư đạt cùng ba hành trình cũ ở ba bề rộng, sáng và tối; ruff đạt; không fingerprint mới — fingerprint giữ `e7000ae9da77`). "
assert hd.count(HD_AFTER) == 1, "the anchor after which the document sentence is inserted moved"
c.swap(HD, HD_AFTER, HD_AFTER + fill(TEXTS["hd_insert"], SH_VALUES))
HD_PLAN = fill(TEXTS["hd_plan_old"], {"NEXT_R32": 131})
assert hd.count(HD_PLAN) == 1, "the plan sentence of «Hạng mục đang làm» moved"
assert "lượt 126" in HD_PLAN and "lượt 131" in HD_PLAN
c.swap(HD, HD_PLAN, fill(TEXTS["hd_plan_new"], SH_VALUES))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
VK_HEAD = fill(TEXTS["vk_plan_old_head"], {})
assert vk.count(VK_HEAD) == 1, "the plan head of «Việc kế» moved"
DEC12M = re.search(r"\), (\d+) quyết định ở lưu trữ phần B;", vk)
assert DEC12M and DEC12M.group(1) == "12", DEC12M and DEC12M.groups()  # the number the row carries (verified by name-count below)
c.fact(dec_row_carried=int(DEC12M.group(1)))
c.swap(VK, VK_HEAD, fill(TEXTS["vk_plan_new_head"], SH_VALUES))
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
KT_VALUES = dict(SH_VALUES, FLOOR0=FLOOR[0], FLOOR1=FLOOR[1], FLOOR2=FLOOR[2])
c.tail(KE, LASTSEG, LASTSEG + fill(TEXTS["ketiep_tail"], KT_VALUES))
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 126 viết `docs/BILLING-OPERATIONS\.md` .*?«từ chối phải có ghi chú» chờ chủ dự án\);", cp)
RUN125ROW = re.search(r"Lượt 125 bổ sung trường 8, trường 11 của phiếu trước khi đo, và thêm phép thử và đột biến của phần ba ở `13eddc9` \(hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo; fingerprint số 223, không migrate; hành trình của phần ba chốt ở lưu trữ phần B\)\. ", cp)
LICHCP = re.search(r"Lịch: ứng dụng báo `enabled` (\d), `active` ở đầu lượt 124 và lượt 125 \(lượt thứ bốn liên tiếp\), trước đó `paused` ở đầu lượt 121", cp)
AUTOCHECK = "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 126, không tự tạo lịch mới."
BEG1 = "(trường 8: các đường của phần ba; trường 10 và trường 15: việc của lượt 126)"
BEG2 = "phần ba có mã ở `c054c7b`, phép thử và đột biến ở `13eddc9` (hai bản sao của lớp bảo vệ của `write_run` bỏ trước khi đo), trang phần ba ở `c4b02db`: "
PRIO_TAIL = "bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chỉ mở khi chủ dự án quyết (các câu hỏi giữ nguyên ở dòng «Chờ chủ dự án»)."
assert PRIO and RUN125ROW and LICHCP and cp.count(AUTOCHECK) == 1 and cp.count(BEG1) == 1 and cp.count(BEG2) == 1, \
    (bool(PRIO), bool(RUN125ROW), bool(LICHCP), cp.count(AUTOCHECK), cp.count(BEG1), cp.count(BEG2))
i_prio = cp.index(PRIO.group(0)) + len(PRIO.group(0))
assert cp[i_prio:].lstrip().startswith(PRIO_TAIL), cp[i_prio:i_prio + 90]  # the standing tail of the «Việc ưu tiên» sentence stays
CP_RUN126 = fill(TEXTS["cp_run126"], SH_VALUES)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {WDAY}).** "),
        (PRIO.group(0), fill(TEXTS["cp_prio_new"], SH_VALUES)),
        (RUN125ROW.group(0), CP_RUN126 + RUN125ROW.group(0)),
        (LICHCP.group(0), fill(TEXTS["cp_lich_new_head"], dict(SH_VALUES, EN=EN, STATUS=STATUS, PREVRUN=values[0], ORDW=words(ORD_AFTER)))),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới."),
        (BEG1, f"(trường 8: ghi chú của quyết định trên trang; trường 10 và trường 15: việc của lượt {NEXT})"),
        (BEG2, fill(TEXTS["cp_beg2_new"], SH_VALUES))):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the whole checkpoint row"
assert CP_RUN126 in CPNEW and CPNEW.index(CP_RUN126) < CPNEW.index(RUN125ROW.group(0)), "the run-126 sentence stands before the run-125 sentence"
assert f"Lần review 8 kế (lần thứ 16) ở đầu lượt {NEXT_R32}" in CPNEW and f"lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}" in CPNEW
assert f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW and "của thanh toán ở mức 5" in CPNEW
assert fill(TEXTS["cp_beg1_old"], {}) not in CPNEW

# --- «Lượt trước»: the whole row replaced; the carried block carried with the decision item rewritten by command ---------------------------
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
# the carried block, from «Chỉ báo, chưa sửa (» to the end of the decision item, with ONE number rewritten by command
i0 = OLDLP.index("Chỉ báo, chưa sửa (")
ENDM = "— số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). "
i1 = OLDLP.index(ENDM, i0) + len(ENDM)
CARRIED = OLDLP[i0:i1]
DECITEM = re.search(r"số «(\d+) quyết định ở lưu trữ phần B» ở «Việc kế»: đếm bằng lệnh các dòng có tên AD-59 ở bảng quyết định của phần B cho ra (\d+) dòng trước hai dòng của lượt này", CARRIED)
assert DECITEM and DECITEM.group(1) == DEC12M.group(1) and DECITEM.group(2) == str(DBEFORE - 2), (DECITEM and DECITEM.groups(), DBEFORE)
assert "lượt này" in DECITEM.group(0)
NNOW = c.fact(dec_named_now=DBEFORE)["dec_named_now"]
NBEFORE = c.fact(dec_named_prev=DBEFORE - 2)["dec_named_prev"]
NEWITEM = (f"số «{DECITEM.group(1)} quyết định ở lưu trữ phần B» ở «Việc kế»: đếm bằng lệnh các dòng có tên AD-59 ở bảng quyết định của phần B "
           f"cho ra {NNOW} dòng ({NBEFORE} dòng trước hai dòng của lượt {values[0]})")
CARRIED_NEW = CARRIED.replace(DECITEM.group(0), NEWITEM)
assert CARRIED_NEW != CARRIED and CARRIED_NEW.count("lượt này") == 1 and "lượt này — số ở dòng" not in CARRIED_NEW \
    and f"cho ra {NNOW} dòng ({NBEFORE} dòng trước hai dòng của lượt {values[0]})" in CARRIED_NEW
# the still-open items of the read, re-verified by command before they are written again
GAPLICH = int(re.search(r"(\d+) phút từ lúc lượt 121 nhả khóa", NEW_LICH).group(1))
GAPROWS = [r for r in c.arows if "1756 phút" in r]
GAPVALS = {re.search(r"và (\d+) phút", r).group(1) for r in GAPROWS}
assert len(GAPROWS) == 2 and GAPVALS == {"1756"} and GAPLICH == 1755, (len(GAPROWS), GAPVALS, GAPLICH)
CCOLD = re.search(r"thông điệp commit `([0-9a-f]{7})` nói «archive \+(\d+)» mà `git show --numstat` cho (\d+) dòng thêm ở lưu trữ", OLDLP)
assert CCOLD, "the commit-message item is not in the row of run 125"
CCSAY, CCNUM = int(CCOLD.group(2)), int(CCOLD.group(3))
assert git(repo, "log", "-1", "--format=%s", CCOLD.group(1)).startswith("AD-59 run 123 records:"), CCOLD.group(1)
CCARC = int(re.search(r"^(\d+)\t\d+\tdocs/AMC-AUTO-DEV-ARCHIVE\.md$", git(repo, "show", "--numstat", "--format=", CCOLD.group(1)), re.M).group(1))
assert CCARC == CCNUM == 18 and CCSAY == 17, (CCARC, CCSAY)
c.fact(ccold=CCOLD.group(1), cc_say=CCSAY, cc_archive_numstat=CCNUM, gap_lich=GAPLICH, gap_archive=sorted(GAPVALS)[0])
assert f"khoảng giữa lượt 121 và lượt 122 là {GAPLICH} phút ở «Lịch» nhưng {sorted(GAPVALS)[0]} phút" in OLDLP
# the run-113 measurement carries three end labels (a wording item of this run's read), re-verified by command
L113 = [len(re.findall(r"13:58 đến 15:02", "\n".join(c.rows))), len(re.findall(r"13:58 đến 15:10", "\n".join(c.arows))), len(re.findall(r"2026-12-15, 13:58 đến 15:15", "\n".join(c.arows)))]
assert L113[0] >= 1 and L113[1] == 2 and L113[2] == 1, L113
c.fact(labels_113_ledger=L113[0], labels_113_partd=L113[1], labels_113_journal=L113[2])
STILL = (f"Bản đọc vẫn báo, chưa sửa: dòng nhật ký của lượt 123 nói «4 hành trình đạt dưới khóa (4 đạt, …)», cùng một số hai lần trong một cụm (dòng đã commit của lưu trữ); "
         f"khoảng giữa lượt 121 và lượt 122 là {GAPLICH} phút ở «Lịch» nhưng {sorted(GAPVALS)[0]} phút ở review 15 và dòng số đo của phần D; "
         f"thông điệp commit `{CCOLD.group(1)}` nói «archive +{CCSAY}» mà `git show --numstat` cho {CCNUM} dòng thêm ở lưu trữ"
         f"; phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc (15:02 ở sổ, 15:10 ở dòng số đo của phần D, 15:15 là giờ ghi của lượt ở dòng nhật ký) "
         f"— có thể là ba mốc khác nhau, chưa dòng nào nói rõ. ")
LP_VALUES = dict(SH_VALUES, LOCKDAY=LOCKDAY, LOCK=LOCK, READ=READ_TEXT, EN=EN, STATUS=STATUS, ORDW=words(ORD_AFTER))
c.replace("| Lượt trước |",
          "| Lượt trước | " + fill(TEXTS["luottruoc_head"], LP_VALUES) + TEXTS["luottruoc_repairs_intro"] + TEXTS["luottruoc_limits"] + CARRIED_NEW
          + TEXTS["luottruoc_history"] + STILL
          + f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại). |")
NEWLP = c.rows[c._line("| Lượt trước |")]
assert "Chỉ báo, chưa sửa" in NEWLP and "đều đứng trong «Việc kế» hai lần" in NEWLP and "chưa nói đến lần chạy lại ở lượt" in NEWLP
assert "Sửa trong lượt này nhờ bản đọc trọn sổ" in NEWLP and f"danh sách thêm tệp `migrations/registry-runtime.lock.json`" in NEWLP
assert f"cho ra {NNOW} dòng ({NBEFORE} dòng trước hai dòng của lượt {values[0]})" in NEWLP and "lượt này — số ở dòng" not in NEWLP and NEWLP.count("lượt này") == 2
assert "phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc" in NEWLP
assert NEWLP.rstrip().endswith(f"liên tiếp báo hoạt động trở lại). |")

FACTS = {"run": RUN, "label": PREFIX, "at": AT, "day": DAY, "write_day": WDAY, "item": ITEM,
         "kind": "documentation run: the operations handbook docs/BILLING-OPERATIONS.md and the SAA-05 lines of the two status documents (no code change, no fingerprint — docs/ is outside its scope; no migrate, no suite, no model call; the counted repair of the «Sàn test» head names the third file of 13eddc9)",
         "head": CODE, "head_full": CODEFULL, "prev": PREV, "floor_tree": FLOOR_TREE, "floor": FLOOR, "files": sorted(ITEMFILES), "files_count": len(ITEMFILES),
         "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": tb},
         "doccheck": {"names_ok": DN["names_ok"], "names_total": DN["names_total"], "statements_ok": DN["statements_ok"], "statements_failed": DN["statements_failed"]},
         "fingerprint": {"fp": FP12, "full": FPFULL, "count": FPCOUNT, "no_append": True}, "next_run": NEXT, "next_r32": NEXT_R32, "ordinal_after": ORD_AFTER,
         "reader": {"lines": READ["read_lines"], "chars": READ["read_chars"], "tokens": READ["reader_tokens"], "requests": READ["reader_requests"],
                    "tools": READ["reader_tools"]},
         "grown": GROWN, "total_growth": TOTAL, "field10_len": len(FIELD10),
         "repairs": {"san_test_head": f"{FLOOR_TREE} changed {len(REPAIR_FILES)} files; the head now names three"},
         "carried_reports": DUP, "blocker": BAD, "decisions": {"before": DBEFORE, "after": DBAFTER, "row_carried": int(DEC12M.group(1)), "prev": NBEFORE},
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
