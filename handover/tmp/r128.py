"""Run 128 (AD-59n, item AD-59): the MEASUREMENT run of the closing — no code change, no document change, no item commit;
HEAD stays b17a914 (the records of run 127) and the records commit of this run sits on top of it. The script records the two
arms measured under the lock: the full PostgreSQL suite on the lab (row «Bộ đầy đủ có PostgreSQL», «Kiểm thử», «Lab», the
«Sàn test» clause, the section-11 rows) and the browser journeys on the lab branch; the sheet fields 10, 11, 14, 15 grow, the
section-7 row stays IN_PROGRESS, «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp» and the checkpoint are updated; the
counters, the schedule row, one journal row (six cells) and one measurement row; NO decision row, NO fingerprint row, NO
erratum row, NO lesson (a lesson only if this run has a real one — this run: none). The floor KEEPS its numbers and its head
(no default-suite run). Every number is read by command (Git, the logs, the collect lists); every anchor is printed from the
real ledger at b17a914 before it is used. Models: tmp/r113.py (the measurement run of the closing of AD-60) and tmp/r127.py
(the current row shapes). Usage: r128.py <repo> <W> [--dry]"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402

PREFIX, PREV, FLOOR_TREE, ITEM = "AD-59n", "b17a914", "b850d68", "AD-59"
PGROW = "| Bộ đầy đủ có PostgreSQL |"  # the row that carries the latest full-suite measurement
EVIDENCE = W / "evidence" / "AD-59"
c = Closing(repo, W, DRY, "r128")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
SUMMARY_RX = r"^((?:\d+ (?:failed|passed|skipped|xfailed|xpassed|errors?|warnings|deselected|subtests passed)(?:, )?)+) in ([\d.]+)s(?: \([\d:]+\))?$"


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


def readlog(name):
    return (W / "logs" / name).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")


def dec(value):
    return f"{value:.2f}".replace(".", ",")


def stamp(path):
    info = os.stat(path)
    return datetime.fromtimestamp(getattr(info, "st_birthtime", info.st_ctime))


# --- facts: Git, the lock, the gap, the model, the automation, the fingerprint (check only, no append) --------------------------------
H = c.head()
assert H["backup"] == PREV and H["head"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
assert not git(repo, "rev-list", f"{PREV}..HEAD").strip(), "no commit since the records of run 127: this run changes no code and no document"
CODE = PREV
SINCE_FLOOR = [f for f in git(repo, "diff", "--name-only", FLOOR_TREE, "HEAD").split() if f]
assert SINCE_FLOOR and set(SINCE_FLOOR) <= {"docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"}, SINCE_FLOOR  # only the two record documents differ from the floor
c.fact(files_since_floor=sorted(SINCE_FLOOR))
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")["calls"]
assert CALLS["before"] == CALLS["after"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-59"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y"), DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-59m-release.log")).group(1))["prev_release"]  # the release of run 127
assert PREV_RELEASE == "03:01:20", PREV_RELEASE
GAP = c.fact(gap=(seconds(LOCKFULL.group(3)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 600, GAP
assert not list((W / "logs").glob(f"{PREFIX}-fp-append*.out")), "this run must NOT append a fingerprint"
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
assert "RESULT: APPROVED" in HEADCHK and "REFUSED" not in HEADCHK and "APPROVABLE" not in HEADCHK, HEADCHK[-200:]
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", HEADCHK).group(1)
FP12 = FPFULL[:12]
FPKEEP = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
KEYS = list(FPKEEP)
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64 and FPCOUNT == 223 and FP12 == "8102935b98cf", (FPCOUNT, FP12)  # the record of run 125, kept by 126 and 127, stays newest
c.fact(fp=FP12, fpfull=FPFULL, fpcount=FPCOUNT, fp_approved=True, fp_no_append=True)

# --- the read-only agents: the reader report and its character reconciliation; the usage record (the "reader" role only) --------------
READTXT = (W / "tmp" / "agent-128-read.txt").read_text(encoding="utf-8")
READL = re.search(r"LINES READ: (\d+) of (\d+) \(wrapped copy `\$W/tmp/r128-ledger-wrapped\.txt`, ledger lines L1–L(\d+), none skipped\)", READTXT)
assert READL and READL.group(1) == READL.group(2), READL and READL.groups()
assert "No owner request to stop, pause or not do something was found anywhere" in READTXT, "the reader does not state the stop-request state"
# this run's reconciliation sentence: «… `wc -l -c -m docs/AMC-AUTO-DEV-LEDGER.md` → `426 312005 386251`, `grep -c $'\r'` → `426` (CRLF),
# so characters without CR and LF = 312005 − 852 = 311153 …»
READWC = re.search(r"`wc -l -c -m docs/AMC-AUTO-DEV-LEDGER\.md` → `(\d+) (\d+) (\d+)`, `grep -c \$'\\r'` → `(\d+)` \(CRLF\), "
                   r"so characters without CR and LF = (\d+) − (\d+) = (\d+)", READTXT)
assert READWC, "the reader's wc/grep reconciliation sentence is not in the known form"
WC_LINES, WC_CHARS, WC_BYTES, GREP_CR, SO_TOTAL, SO_MINUS, SO_REST = READWC.groups()
assert (WC_LINES, WC_CHARS, GREP_CR, SO_TOTAL) == tuple(str(x) for x in (426, 312005, 426, 312005)), READWC.groups()
assert int(WC_BYTES) > int(WC_CHARS) and SO_MINUS == str(int(GREP_CR) * 2) and int(SO_TOTAL) - int(SO_MINUS) == int(SO_REST) == 311153, READWC.groups()
READ_CHARS = int(SO_REST)
# cross-check by command: the ledger at b17a914 has exactly that many characters without CR and LF, and 426 lines
PREV_RAW = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
assert PREV_RAW.count("\n") == 426 and len(PREV_RAW) - PREV_RAW.count("\r") - PREV_RAW.count("\n") == READ_CHARS, \
    (PREV_RAW.count("\n"), len(PREV_RAW) - PREV_RAW.count("\r") - PREV_RAW.count("\n"), READ_CHARS)
WRAPPED = (W / "tmp" / "r128-ledger-wrapped.txt")
assert WRAPPED.exists() and len(WRAPPED.read_text(encoding="utf-8").rstrip("\n").split("\n")) == int(READL.group(1)), "the wrapped copy of the reader is not in the workspace"
READMETA = json.loads((W / "tmp" / "r128m-usage-agents.json").read_text(encoding="utf-8"))["reader"]
READUSE = READMETA["per_request"]
assert isinstance(READMETA.get("tool_uses"), int) and READMETA["tool_uses"] >= READUSE["requests"], (READMETA.get("tool_uses"), READUSE["requests"])
READ = c.fact(read_lines=int(READL.group(3)), read_chars=READ_CHARS, reader_tokens=READUSE["tokens"], reader_requests=READUSE["requests"], reader_tools=READMETA["tool_uses"])
PREV_LED_NL = len(PREV_RAW.replace("\r\n", "\n").rstrip("\n").split("\n"))
assert READ["read_lines"] == PREV_LED_NL, (READ["read_lines"], PREV_LED_NL)  # the reader read the ledger of b17a914, every line
READ_CH = f"{READ['read_chars']:,}".replace(",", " ")
READ_TK = f"{READ['reader_tokens']:,}".replace(",", " ")
READ_TEXT = f"đọc đủ {READ['read_lines']} dòng của sổ ở `{PREV}`, {READ_CH} ký tự; {READ_TK} token, {READ['reader_requests']} lần gọi mô hình, {READ['reader_tools']} lần dùng công cụ"

# --- arm 1: the full PostgreSQL suite on the lab --------------------------------------------------------------------------------------
PGNAME = "AD-59n-pg-full-1.log"
PGLOG = readlog(PGNAME)
HDR_START = re.search(r", started (\d\d:\d\d:\d\d) on (\d{4}-\d\d-\d\d)", PGLOG)
PREV_PG = json.loads((W / "evidence" / "AD-19" / "full-run.json").read_text(encoding="utf-8"))
KNOWN = [t.replace("\\", "/") for t in PREV_PG["failed"]]
assert len(KNOWN) == len(set(KNOWN)) == 3 and PREV_PG["tree"] == "3f627c5" and PREV_PG["counts"] == {"failed": 3, "passed": 1123, "skipped": 4, "subtests": 43}, KNOWN
ids = [line.strip().replace("\\", "/") for line in (W / "tmp" / "r128-full-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n")
       if "::" in line and line.strip().startswith("tests/")]
assert len(ids) == 1319, len(ids)
summaries = [m for m in (re.match(SUMMARY_RX, line) for line in PGLOG.split("\n")) if m]
assert len(summaries) == 1, [m.group(0) for m in summaries]
counts = {k: int(n) for n, k in re.findall(r"(\d+) (failed|passed|skipped|xfailed|xpassed|errors|error|warnings|deselected)", summaries[0].group(1))}
sub = re.search(r"(\d+) subtests? passed", summaries[0].group(0))
exit_line = (W / "logs" / "AD-59n-pg-full-1.exit").read_text(encoding="utf-8").strip()
assert re.fullmatch(r"exit \d+", exit_line), exit_line
started_at, ended_at = stamp(W / "logs" / PGNAME), datetime.fromtimestamp(os.stat(W / "logs" / "AD-59n-pg-full-1.exit").st_mtime)
FAILED = [t.replace("\\", "/") for t in re.findall(r"^FAILED (\S+)", PGLOG, re.M)]
progress = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", PGLOG, re.M))
MAPPED = [ids[i] for i, ch in enumerate(progress) if ch in "FE" and i < len(ids)]
assert sorted(MAPPED) == sorted(FAILED), (MAPPED, FAILED)  # the characters mapped to the collected ids name the same tests as the summary
PG_SKIPPED = [ids[i] for i, ch in enumerate(progress) if ch == "s"]
assert len(PG_SKIPPED) == counts.get("skipped", 0) and len(progress) == len(ids), (len(PG_SKIPPED), len(progress), len(ids))
SKIPRS = {}
for _m in (re.match(r"^SKIPPED (\S+) - (.*)$", _l) for _l in PGLOG.split("\n")):
    if _m:
        _id = _m.group(1).replace("\\", "/")
        _rsn = _m.group(2)
        SKIPRS[_id] = _rsn[9:] if _rsn.startswith("Skipped: ") else _rsn  # pytest 9.2.0 --no-fold-skipped: one line per skipped id
assert sorted(SKIPRS) == sorted(PG_SKIPPED), (sorted(SKIPRS), sorted(PG_SKIPPED))  # the progress mapping stays the authority; a mismatch stops the run
SKIPRS_TEXT = "; ".join(f"`{t}` ({SKIPRS[t]})" for t in PG_SKIPPED)
NEW, GONE, STILL = [t for t in FAILED if t not in KNOWN], [t for t in KNOWN if t not in FAILED], [t for t in KNOWN if t in FAILED]
PG = dict(passed=counts.get("passed", 0), failed=counts.get("failed", 0) + counts.get("errors", 0) + counts.get("error", 0), skipped=counts.get("skipped", 0), xfail=counts.get("xfailed", 0),
          subtests=int(sub.group(1)) if sub else 0, seconds=float(summaries[0].group(2)), exit=int(exit_line.split()[1]),
          started=started_at.strftime("%H:%M:%S")[:5], ended=ended_at.strftime("%H:%M:%S")[:5], failed_names=FAILED, chars=len(progress), new=NEW, still=STILL, gone=GONE, skipped_ids=PG_SKIPPED)
TIMES = re.fullmatch(r"start (\d+) \| end (\d+) \| wall (\d+)", (W / "logs" / "AD-59n-pg-full-1.times").read_text(encoding="utf-8").strip())
assert TIMES, (W / "logs" / "AD-59n-pg-full-1.times").read_text(encoding="utf-8")[:120]
PG["wall"] = int(TIMES.group(3))
assert int(TIMES.group(2)) - int(TIMES.group(1)) == PG["wall"], PG["wall"]  # the .times file is the authority for the wall clock
assert HDR_START and abs(seconds(HDR_START.group(1)) - seconds(started_at.strftime("%H:%M:%S"))) <= 15, (HDR_START and HDR_START.groups(), started_at)  # the header the script wrote
assert abs(int(TIMES.group(1)) - int(started_at.timestamp())) <= 120 and abs(int(TIMES.group(2)) - int(ended_at.timestamp())) <= 120, (TIMES.groups(),)
assert PG["wall"] >= (ended_at - started_at).total_seconds() - 10 and PG["wall"] <= 6 * 3600, PG["wall"]  # sanity against the file stamps
assert PG["failed"] == len(PG["failed_names"]) == len(PG["still"]) + len(NEW), PG
assert PG["started"] >= LOCK and PG["ended"] <= AT, (PG["started"], PG["ended"], AT, LOCK)
c.fact(pg_new=len(NEW), pg_still=len(STILL), pg_gone=len(GONE), pg_chars=PG["chars"])
P = c.fact(pg_passed=PG["passed"], pg_failed=PG["failed"], pg_skipped=PG["skipped"], pg_subtests=PG["subtests"], pg_seconds=dec(PG["seconds"]), pg_wall=PG["wall"], pg_exit=PG["exit"],
           pg_started=PG["started"], pg_ended=PG["ended"], wall_minutes=round(PG["wall"] / 60), collected=len(ids))
# the previous measurement, parsed from the present head of the row (never typed into the new texts)
PREVM = re.search(r"chạy ở lượt (\d\d:\d\d) đến (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) đạt, (\d+) lỗi, (\d+) bỏ qua, (\d+) xfail, (\d+) subtest đạt \(([\d,]+) s theo pytest, (\d+) s theo đồng hồ", c.rows[c._line(PGROW)])
assert PREVM and PREVM.group(4) == "ec7f755", PREVM and PREVM.groups()
PREV_LABEL = f"lượt {PREVM.group(1)} đến {PREVM.group(2)} ngày {PREVM.group(3)}, cây `{PREVM.group(4)}`"
PP, PF, PS, PX, PT = (int(x) for x in PREVM.group(5, 6, 7, 8, 9))
PREV_SECONDS, PREV_WALL = PREVM.group(10), int(PREVM.group(11))
assert PX == 0, PREVM.groups()  # 0 xfail in the previous measurement
PV = c.fact(prev_pg=dict(zip(("label", "passed", "failed", "skipped", "xfail", "subtests", "seconds", "wall"), (PREV_LABEL, PP, PF, PS, PX, PT, PREV_SECONDS, PREV_WALL))))
DP, DF, DS = P["pg_passed"] - PP, P["pg_failed"] - PF, P["pg_skipped"] - PS
c.fact(delta_passed=DP, delta_failed=DF, delta_skipped=DS)
sign = lambda x: "+" if x > 0 else ("" if x == 0 else "−")  # noqa: E731
swap = c.swap  # every swap prints its anchor row through c.swap's own assertion
known_text = (f"{len(STILL)} phép thử đã biết của AD-44" if len(STILL) == 3 else f"{len(STILL)} phép thử đã biết của AD-44, còn {len(GONE)} trong ba phép thử đó giờ đạt") + \
             ", do mã của revision lịch sử không khởi động ở cổng lược đồ 27"
new_text = f"{len(NEW)} lỗi mới" + ("" if not NEW else ": " + "; ".join(f"`{t}`" for t in NEW))
KNOWN_PHRASE = " lỗi đã biết" if not NEW else f" lỗi, trong đó {len(NEW)} lỗi mới"
# the six known skips of the previous measurement, read from the present head of the ledger row (never typed)
PGROW = "| Bộ đầy đủ có PostgreSQL |"
_k = c.rows[c._line(PGROW)]
_skip_clause = re.search(r"Bỏ qua: 6 phép thử, gọi tên bằng cách ánh xạ ký tự tiến độ sang danh sách thu thập \(lý do bỏ qua không in vì chạy với `-q` không có `-rs` và không có junit XML\): (.*?); bốn phép như lần trước", _k)
assert _skip_clause, _k[:300]
KNOWN_SKIPS = sorted(t.replace("\\", "/") for t in re.findall(r"`(tests/[^`]+)`", _skip_clause.group(1)))
assert len(KNOWN_SKIPS) == 6, KNOWN_SKIPS
KNOWN_STILL = [t for t in KNOWN_SKIPS if t in PG_SKIPPED]
NEW_SKIPS = [t for t in PG_SKIPPED if t not in KNOWN_SKIPS]
PG_SKIP_TEXT = SKIPRS_TEXT + (", sáu phép như lần trước" if sorted(PG_SKIPPED) == KNOWN_SKIPS else "")
c.fact(pg_skips_named=len(PG_SKIPPED), known_skipped_still=KNOWN_STILL, new_skipped=NEW_SKIPS)
trust_text(known_text, new_text, KNOWN_PHRASE, PG_SKIP_TEXT, *KNOWN_SKIPS, *FAILED)

# --- arm 2: the browser journeys on the lab branch ------------------------------------------------------------------------------------
tests_dir = repo / "tests"
BROWSER = sorted(f for f in os.listdir(tests_dir) if f.startswith("browser_") and f.endswith(".py"))
EXCLUDED = sorted(line.strip() for line in (W / "tmp" / "r128-journey-excluded.txt").read_text(encoding="utf-8").split("\n") if line.strip())
assert len(EXCLUDED) == 8 and all(f in BROWSER for f in EXCLUDED), EXCLUDED
SERVER_OUT = (W / "tmp" / "r128-server-files-collect.txt").read_text(encoding="utf-8", errors="replace").replace("\\", "/")
SERVER_ERRORS = re.findall(r"^ERROR tests/(browser_\w+\.py) - KeyError: 'AMC_BROWSER_TEST_URL'", SERVER_OUT, re.M)
assert sorted(SERVER_ERRORS) == EXCLUDED and "no tests collected, 8 errors in" in SERVER_OUT.split("\n")[-3], (SERVER_ERRORS, SERVER_OUT[-120:])  # the list ends with «collect exit 2»
RUNNABLE = [f for f in BROWSER if f not in EXCLUDED]
JIDS = [line.strip().replace("\\", "/") for line in (W / "tmp" / "r128-journey-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n")
        if "::" in line and line.strip().startswith("tests/")]
assert len(JIDS) == 60, len(JIDS)
J = c.fact(browser_files=len(BROWSER), server_files=len(EXCLUDED), runnable_files=len(RUNNABLE), journey_collected=len(JIDS))
assert (J["browser_files"], J["server_files"], J["runnable_files"], J["journey_collected"]) == (45, 8, 37, 60), J
JLNAME = "AD-59n-journeys-lab-1.log"
JLLOG = readlog(JLNAME)
head = re.search(r"^tree ([0-9a-f]{7}) uncommitted=0 \| browser journeys, lab branch \(env sourced, AMC_TEST_PG=1\), started (\d\d:\d\d:\d\d) on (\S+), after the PostgreSQL suite exit file: exit (\d+)$", JLLOG, re.M)
FILES_LINE = re.search(r"^files:(\d+)$", JLLOG, re.M)
jm = [x for x in (re.match(SUMMARY_RX, line) for line in JLLOG.split("\n")) if x]
assert head and FILES_LINE and len(jm) == 1 and re.search(r"^pytest exit=(\d+)$", JLLOG, re.M) and re.search(r"^journeys end (\d\d:\d\d:\d\d)$", JLLOG, re.M), JLLOG[:300]
assert head.group(1) == CODE, head.group(1)
jn = {k: int(v) for v, k in re.findall(r"(\d+) (failed|passed|skipped|xfailed|xpassed|errors|error)", jm[0].group(1))}
JPROGRESS = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", JLLOG, re.M))
assert len(JPROGRESS) == len(JIDS) == J["journey_collected"], (len(JPROGRESS), len(JIDS))  # the progress characters pair with the journey collect list in order
JFAILED = [JIDS[i] for i, ch in enumerate(JPROGRESS) if ch in "FE"]
JLSKIP = [JIDS[i] for i, ch in enumerate(JPROGRESS) if ch == "s"]
JLSKIPRS = {}
for _m in (re.match(r"^SKIPPED (\S+) - (.*)$", _l) for _l in JLLOG.split("\n")):
    if _m:
        JLSKIPRS[_m.group(1).replace("\\", "/")] = _m.group(2)[9:] if _m.group(2).startswith("Skipped: ") else _m.group(2)
assert sorted(JLSKIPRS) == sorted(JLSKIP), (sorted(JLSKIPRS), sorted(JLSKIP))
assert int(head.group(4)) == PG["exit"], (head.group(4), PG["exit"])  # the header names the exit file arm 2 waited for
JLEXIT = int(re.search(r"^pytest exit=(\d+)$", JLLOG, re.M).group(1))
JL = dict(files=int(FILES_LINE.group(1)), passed=jn.get("passed", 0), failed=jn.get("failed", 0) + jn.get("errors", 0) + jn.get("error", 0), skipped=jn.get("skipped", 0),
          started=head.group(2)[:5], end=re.search(r"^journeys end (\d\d:\d\d:\d\d)$", JLLOG, re.M).group(1)[:5], exit=JLEXIT, seconds=float(jm[0].group(2)),
          failed_names=JFAILED, skipped_ids=JLSKIP, collected=len(JPROGRESS))
assert JL["files"] == len(RUNNABLE) and JL["failed"] == len(JL["failed_names"]) and JL["passed"] + JL["failed"] + JL["skipped"] == JL["collected"], JL
JL["audit_red"] = len(re.findall(r"^E\s+AssertionError: (\[\{'label'|\{'surface')", JLLOG, re.M))  # contrast audits of the shared accessibility helper
assert JL["started"] >= P["pg_ended"] and JL["end"] <= AT, (JL["started"], P["pg_ended"], JL["end"], AT)
AUDIT_ALL = JL.get("audit_red", 0) == JL["failed"] and JL["failed"] > 0
JL_SHORT_NAMES = "; ".join(f"`{t.split('::')[0].replace('tests/', '')}::{t.split('::')[1].split('[')[0]}`" for t in JL["failed_names"])
SAN_NAMED = set(re.findall(r"`([\w/.]+\.py::\w+)`", c.rows[c._line("| Sàn test |")]))  # the journeys named in «Sàn test» (the run-113 sentence)
short_of = lambda t: t.split("::")[0].replace("tests/", "") + "::" + t.split("::")[1].split("[")[0]  # noqa: E731
jl_new_reds = [t for t in JL["failed_names"] if short_of(t) not in SAN_NAMED]  # a red journey this run that «Sàn test» does not name
c.fact(jl_new_reds=[short_of(t) for t in jl_new_reds])
if AUDIT_ALL and not jl_new_reds:
    jl_failed_text = f"{JL['failed']} lỗi (cả {JL['failed']} là kiểm độ tương phản trong audit tiếp cận; tên ở dòng «Sàn test» và ở mục 11)"
else:
    jl_failed_text = f"{JL['failed']} lỗi" + (f" ({JL_SHORT_NAMES})" if JL["failed_names"] else "")
L = c.fact(jl_files=JL["files"], jl_passed=JL["passed"], jl_failed=JL["failed"], jl_skipped=JL["skipped"], jl_started=JL["started"], jl_ended=JL["end"], jl_seconds=dec(JL["seconds"]),
           jl_subtests=JL.get("subtests", 0), jl_exit=JL["exit"], jl_audit_red=JL["audit_red"])
c.fact(journeys_failed_ids=JL["failed_names"], journeys_skipped_ids=JL["skipped_ids"])
trust_text(jl_failed_text)
MOVED = sorted(p.name for p in (W / "logs" / "AD-59n-knowledge-browser-evidence-lab").iterdir())
assert MOVED, "the journeys left no evidence folder in the repository root"
MV = c.fact(moved_folders=len(MOVED), moved_names=MOVED, evidence_moved=True)
VERSIONS = re.search(r"billing versions: (\[.*?\])", c.log(f"{PREFIX}-lab-versions.log"))
LEVELS = re.findall(r"\((\d+),\)", VERSIONS.group(1)) if VERSIONS else []
assert LEVELS == [str(n) for n in range(1, 6)], VERSIONS and VERSIONS.group(0)
LV = c.fact(billing_versions=len(LEVELS))

# --- counters, schedule, items --------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [127, 125, 2, 45, 4, 28], values
RUN = values[0] + 1
assert RUN == 128, RUN
NEXT = c.fact(next_run=RUN + 1, prev_run=values[0])["next_run"]
assert NEXT == 129, NEXT
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [128, 126, 2, 45 + TALLY_DELTA, 5, 29], NEW_COUNTERS
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026", review_note
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("15", "16", "131"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131", ra32 and ra32.groups()
NEXT_R32 = c.fact(next_r32=int(ra32.group(4)), next_review_run=int(sched.group(5)))["next_r32"]
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển và (hai) lượt có khóa mà không ra kết quả kiểm chứng \(lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) và lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})\); ([\w ]+?) lượt không có khóa;", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]) and TOTALS.group(3) == words(values[2]) and TOTALS.group(8) == words(values[3]), TOTALS and TOTALS.groups()
assert words(128) == "một trăm hai mươi tám" and words(126) == "một trăm hai mươi sáu" and words(45) == "bốn mươi lăm" and words(29) == "hai mươi chín", (words(128), words(126))
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại; trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (APPF["app"]["status"], str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE = words_to_number(ACTIVE.group(7))
assert ORD_BEFORE == 6, ORD_BEFORE  # the row of run 127 says «lượt thứ sáu liên tiếp» for the heads 126 and 127
ORD_AFTER = c.fact(ordinal_after=ORD_BEFORE + 1)["ordinal_after"]
assert words(ORD_AFTER) == "bảy", words(ORD_AFTER)
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
NEW_ACTIVE = (f"trạng thái `{APPF['app']['status']}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
              f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {ACTIVE.group(8)}, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng")
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), NEW_ACTIVE),
        (TOTALS.group(0), TOTALS.group(0).replace(TOTALS.group(1), words(RUN).capitalize(), 1).replace(TOTALS.group(2), words(values[1] + 1), 1))):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
assert f"trạng thái `{APPF['app']['status']}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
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
c.counters(*NEW_COUNTERS, review_note)  # the six rows of section 0 are rewritten here
assert c.rows[c._line("| Lượt đã lấy khóa, tính dồn |")] == "| Lượt đã lấy khóa, tính dồn | 128 | Không |", c.rows[c._line("| Lượt đã lấy khóa, tính dồn |")]
c.fact(counters=NEW_COUNTERS, counters_before=values, app=APPF["app"])

# --- section 8: fields 10, 11, 14 and 15 of the AD-59 sheet grow; no other field changes ----------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)], sorted(BEFORE_LEN, key=int)
trust_text(*(c.rows[i] for i in range(start, end)))
PG_SHORT = f"bộ PostgreSQL đầy đủ trên lab: {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({len(STILL)} đã biết của AD-44, {len(NEW)} mới), {P['pg_skipped']} bỏ qua"
JL_SHORT = f"hành trình trên nhánh lab: {J['runnable_files']} tệp, {J['journey_collected']} phép thử, {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}"
T10 = f"Lượt {RUN} ({AT} ngày {DAY}): {PG_SHORT}, {P['pg_subtests']} subtest đạt; {JL_SHORT}. Chưa làm: đóng L3 (lượt {NEXT})."
T11 = (f"Lượt {RUN}: bộ PostgreSQL đầy đủ (`AMC_TEST_PG=1`, nạp env lab, `--tb=short -rfs --no-fold-skipped`; `$W/logs/{PGNAME}`) và {J['runnable_files']} tệp hành trình trên nhánh lab "
       f"(`$W/logs/{JLNAME}`, một tiến trình tuần tự); bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`).")
T14 = (f"Thêm lượt {RUN}: `$W/logs/{PGNAME}`, `AD-59n-journeys-lab-1.log`, `AD-59n-lab-versions.log`, `$W/logs/AD-59n-knowledge-browser-evidence-lab/` (thư mục do hành trình ghi vào gốc repo, đã chuyển ra); "
       f"`$W/tmp/r128.py`, `r128_a.sh`, `r128_c.sh` (lượt đo hai nhánh của một lần đóng, không đổi mã); kết quả ở `$W/evidence/AD-59/closing-facts-128.json`.")
T15 = (f"Bàn giao từ lượt {RUN}: hai số đo đã ghi ở dòng «Bộ đầy đủ có PostgreSQL», ở dòng «Kiểm thử» và trong nhật ký; AD-59 vẫn IN_PROGRESS. "
       f"Lượt {NEXT} lấy khóa bằng mã `{ITEM}` và đóng `{ITEM}` ở mức L3 trong lab (mẫu `$W/tmp/r114.py`, `r91.py`, `r104.py`; cây mã không đổi thì không chạy lại hai bộ; đối chiếu trường 10 bằng lệnh; "
       f"sửa câu «đang làm, chưa đóng» của `docs/BILLING-OPERATIONS.md` và dòng SAA-05 của hai tệp trạng thái trong cùng lượt đóng; ghi «Thách thức dành cho người phản biện» rồi chuyển phiếu sang lưu trữ phần E). "
       "«từ chối phải có ghi chú» vẫn là câu hỏi mở của chủ dự án.")
trust_text(T10, T11, T14, T15)
CHUALAM = "Chưa làm: lượt đóng hạng mục. |"
f10 = [i for i in range(start, end) if c.rows[i].startswith("| 10. Acceptance criteria |")]
assert len(f10) == 1, (len(f10),)
row10 = c.rows[f10[0]]
assert row10.rstrip().endswith(CHUALAM), "field 10 must end with the «Chưa làm» sentence run 127 left"
c.rows[f10[0]] = row10.rstrip()[:-len(CHUALAM)] + T10 + " |"  # the trailing «Chưa làm» of run 127 becomes the new progress note
c.brief(HEADING, "11. Test requirements", T11)
c.brief(HEADING, "14. Required evidence", T14)
c.brief(HEADING, "15. Stop, rollback, handoff", T15)
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("10", "11", "14", "15")), GROWN

# --- section 7: the row of AD-59 stays IN_PROGRESS; the measurement is appended before its closing pipe --------------------------------
ITEM_OLD = "còn lượt đóng hạng mục | IN_PROGRESS |"
_row59 = c.rows[c._line(f"| {ITEM} |")]
assert _row59.endswith(ITEM_OLD), _row59[-200:]
trust_text(_row59)
ROW59_NEW = f"còn lượt đóng hạng mục; lượt {AT} ngày {DAY}: bộ PostgreSQL đầy đủ trên lab {P['pg_passed']} đạt, {P['pg_failed']}{KNOWN_PHRASE}, {P['pg_skipped']} bỏ qua; " \
             f"hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}; còn đóng L3 | IN_PROGRESS |"
c.swap(f"| {ITEM} |", ITEM_OLD, ROW59_NEW)

# --- «Lượt trước»: the whole row replaced; the carried block and the still-open reports carried VERBATIM, counts re-verified ----------
NEW_VK, NEW_HD = c.rows[c._line("| Việc kế |")], c.rows[c._line("| Hạng mục đang làm |")]
OLDLP = c.rows[c._line("| Lượt trước |")]
trust_text(OLDLP)  # the numbers of the row being replaced stand again in the new one (carried block, still-open items)
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
PGRUNM = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", OLDLP)
assert PGRUNM, "the carried report about the full PostgreSQL suite is not where it was"
DUP = c.fact(dup_ad070809=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("09:45 ngày 13/12/2026", "11:07 ngày 13/12/2026", "14:04 ngày 13/12/2026")],
             dup_ad575860=[NEW_VK.count("đóng ở mức L3 trong lab ở lượt " + t) for t in ("10:37 ngày 14/12/2026", "04:25", "114")],
             dup_stage=NEW_VK.count("15:21 ngày 13/12/2026"), dup_sqlite=NEW_HD.count("mục tiêu SQLite"),
             pg_sentence=sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")), pg_rerun_run=PGRUNM.group(1),
             f6_pages=next(r for r in c.rows[start:end] if r.startswith("| 6. ")).count("Trang `#/billing` thêm mục"))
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
DIH = next(i for i, r in enumerate(c.arows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
DBEFORE = 0
for r in c.arows[DIH + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DBEFORE += 1
DEC12M = re.search(r"\), (\d+) quyết định ở lưu trữ phần B;", NEW_VK)
assert DECITEM and DEC12M and DEC12M.group(1) == DECITEM.group(1) and DECITEM.group(2) == str(DBEFORE) and DECITEM.group(3) == str(DBEFORE - 2), \
    (DECITEM and DECITEM.groups(), DEC12M and DEC12M.group(1), DBEFORE)  # the row carries the same number it always did; 13 = 11 + the two of run 125 — re-read by command, carried verbatim
assert "lượt 125" in DECITEM.group(0) and DBEFORE == 13, DBEFORE
c.fact(decisions_before=DBEFORE)
# the still-open items of the read, re-verified by command before they are written again
GAPLICH = int(re.search(r"(\d+) phút từ lúc lượt 121 nhả khóa", NEW_LICH).group(1))
GAPROWS = [r for r in c.arows if "1756 phút" in r]
GAPVALS = {re.search(r"và (\d+) phút", r).group(1) for r in GAPROWS}
assert len(GAPROWS) == 2 and GAPVALS == {"1756"} and GAPLICH == 1755, (len(GAPROWS), GAPVALS, GAPLICH)
CCOLD = re.search(r"thông điệp commit `([0-9a-f]{7})` nói «archive \+(\d+)» mà `git show --numstat` cho (\d+) dòng thêm ở lưu trữ", OLDLP)
assert CCOLD, "the commit-message item is not in the row of run 127"
CCSAY, CCNUM = int(CCOLD.group(2)), int(CCOLD.group(3))
assert git(repo, "log", "-1", "--format=%s", CCOLD.group(1)).startswith("AD-59 run 123 records:"), CCOLD.group(1)
CCARC = int(re.search(r"^(\d+)\t\d+\tdocs/AMC-AUTO-DEV-ARCHIVE\.md$", git(repo, "show", "--numstat", "--format=", CCOLD.group(1)), re.M).group(1))
assert CCARC == CCNUM == 18 and CCSAY == 17, (CCARC, CCNUM)
c.fact(ccold=CCOLD.group(1), cc_say=CCSAY, cc_archive_numstat=CCNUM, gap_lich=GAPLICH, gap_archive=sorted(GAPVALS)[0])
assert f"khoảng giữa lượt 121 và lượt 122 là {GAPLICH} phút ở «Lịch» nhưng {sorted(GAPVALS)[0]} phút" in OLDLP
L113 = [len(re.findall(r"13:58 đến 15:02", "\n".join(c.rows))), len(re.findall(r"13:58 đến 15:10", "\n".join(c.arows))), len(re.findall(r"2026-12-15, 13:58 đến 15:15", "\n".join(c.arows)))]
assert L113[0] >= 1 and L113[1] == 2 and L113[2] == 1, L113
c.fact(labels_113_ledger=L113[0], labels_113_partd=L113[1], labels_113_journal=L113[2])
HISTORY = OLDLP[OLDLP.index("Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử):"):OLDLP.index("Bản đọc vẫn báo, chưa sửa: ")]
STILLRX = re.search(r"Bản đọc vẫn báo, chưa sửa: .*?chưa dòng nào nói rõ\. ", OLDLP)
assert STILLRX, "the carried reader report of run 127 is not where it was"
PREV_READ = f"Bản đọc trọn sổ của lượt {RUN} do một tác tử đọc làm trước khi lấy khóa ({READ_TEXT}); không có yêu cầu dừng nào của chủ dự án trong sổ. " \
             f"Bản đọc trọn sổ của lượt này không tìm ra chỗ đếm sai mới; mọi mục của khối «Chỉ báo, chưa sửa» đo lại bằng lệnh ở lượt này vẫn đúng. "
LP_HEAD = (f"Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Lượt đo hai nhánh của lần đóng trên cây sạch `{CODE}`, không đổi mã, không đổi tài liệu: "
           f"bộ PostgreSQL đầy đủ trên lab ({P['collected']} phép thử thu thập) {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt "
           f"({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ, từ tệp .times), so với lần trước ({PREV_LABEL}: {PP} đạt, {PF} lỗi, {PS} bỏ qua): "
           f"đạt {sign(DP)}{DP}, lỗi {sign(DF)}{DF}, bỏ qua {sign(DS)}{DS}; hành trình Chromium trên nhánh lab ({J['browser_files']} tệp, {J['journey_collected']} phép thử): {L['jl_passed']} đạt, "
           f"{L['jl_skipped']} bỏ qua, {jl_failed_text}; {J['server_files']} tệp cần máy chủ đang chạy nên chưa đo; bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`).")
LP_TAIL = (f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại).")
c.replace("| Lượt trước |", "| Lượt trước | " + " ".join(x for x in (LP_HEAD, PREV_READ.strip(), CARRIED.strip(), HISTORY.strip(), STILLRX.group(0).strip(), LP_TAIL) if x) + " |")
NEWLP = c.rows[c._line("| Lượt trước |")]
assert "Chỉ báo, chưa sửa" in NEWLP and "đều đứng trong «Việc kế» hai lần" in NEWLP and "chưa nói đến lần chạy lại ở lượt" in NEWLP
assert "Bản đọc trọn sổ của lượt này không tìm ra chỗ đếm sai mới" in NEWLP and "Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử)" in NEWLP
assert f"cho ra {DBEFORE} dòng ({DBEFORE - 2} dòng trước hai dòng của lượt 125)" in NEWLP
assert "phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc" in NEWLP
assert NEWLP.rstrip().endswith(f"liên tiếp báo hoạt động trở lại). |")

# --- «Hạng mục đang làm» and «Việc kế»: the plan sentences now name run 129 as the WRITING run ----------------------------------------
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
hd = c.rows[c._line(HD)]
vk = c.rows[c._line(VK)]
trust_text(hd, vk)
HD_PLAN_OLD = "Việc kế: lượt 128 là lượt đóng hạng mục (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ trên nhánh lab, đối chiếu trường 10 bằng lệnh, phiếu sang lưu trữ phần E);"
print("the present plan sentence of «Hạng mục đang làm», printed before the swap:")
print(HD_PLAN_OLD)
assert hd.count(HD_PLAN_OLD) == 1, "the plan sentence of «Hạng mục đang làm» moved"
c.swap(HD, HD_PLAN_OLD, f"Việc kế: lượt {NEXT} là lượt ghi đóng hạng mục (hai nhánh đã đo ở lượt {RUN} trên cây `{CODE}`; cây mã không đổi thì không chạy lại hai bộ; đối chiếu trường 10 bằng lệnh, phiếu sang lưu trữ phần E);")
VK_PLAN_OLD = "Việc kế: lượt 128 là lượt đóng hạng mục AD-59 (chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab, đối chiếu trường 10 bằng lệnh, phiếu sang lưu trữ phần E)"
print("the present plan sentence of «Việc kế», printed before the swap:")
print(VK_PLAN_OLD)
assert vk.count(VK_PLAN_OLD) == 1, "the plan head of «Việc kế» moved"
c.swap(VK, VK_PLAN_OLD, f"Việc kế: lượt {NEXT} là lượt ghi đóng hạng mục AD-59 (hai nhánh đã đo ở lượt {RUN} trên cây `{CODE}`: bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']} lỗi, "
                        f"{P['pg_skipped']} bỏ qua; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}; cây mã không đổi thì không chạy lại hai bộ; đối chiếu trường 10 bằng lệnh, phiếu sang lưu trữ phần E)")

# --- the rows that carry the latest measurement of the full suite, and the lab --------------------------------------------------------
PGROWI = c._line(PGROW)
_pgrow = c.rows[PGROWI]
assert "1229 đạt, 3 lỗi, 6 bỏ qua" in _pgrow and "3857 s" in _pgrow, "the numbers of the previous measurement are not in the row they are compared against"
_pgstart = _pgrow.index("Mặc định có nhánh PostgreSQL đầy đủ")
_pgend = _pgrow.index("log `$W/logs/AD-60t-pg-full-1.log`. ") + len("log `$W/logs/AD-60t-pg-full-1.log`. ")
OLDHEAD = _pgrow[_pgstart:_pgend]
assert _pgrow.count(OLDHEAD) == 1, OLDHEAD[:120]
DEMOTED = OLDHEAD[len("Mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`), lược đồ 27, cơ sở dữ liệu lab; chạy ở lượt "):]
assert DEMOTED.startswith("13:58 đến 15:02 ngày 15/12/2026 trên cây sạch `ec7f755` (lượt đo của lần đóng `AD-60`"), DEMOTED[:80]
print("the demoted head of «Bộ đầy đủ có PostgreSQL» keeps the words «trên cây sạch `ec7f755`»:", DEMOTED[:60])
trust_text(OLDHEAD)
NEW_PGHEAD = (f"Mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`), lược đồ 27, cơ sở dữ liệu lab; chạy ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây sạch `{CODE}` "
              f"(lượt đo của lần đóng `AD-59`, dòng thanh toán ở mức {LV['billing_versions']} theo `$W/logs/AD-59n-lab-versions.log`, lab dựng lại từ rỗng ngày 17/12/2026): "
              f"{P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua, 0 xfail, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ, từ tệp .times; mã thoát {P['pg_exit']}). "
              f"Lỗi: {known_text}; {new_text}. Bỏ qua: {P['pg_skipped']} phép thử, gọi tên bằng cách ánh xạ ký tự tiến độ sang danh sách thu thập và đọc lý do ở khối `-rfs --no-fold-skipped`: {PG_SKIP_TEXT}. "
              f"So với lần trước ({PREV_LABEL}: {PP} đạt, {PF} lỗi, {PS} bỏ qua): đạt {sign(DP)}{DP}, lỗi {sign(DF)}{DF}, bỏ qua {sign(DS)}{DS}. "
              "Chạy trên cơ sở dữ liệu lab có sẵn dữ liệu hành trình, không phải cơ sở dữ liệu trống như CI. "
              "Bằng chứng $W/evidence/AD-59/ (nhãn lượt 128), log $W/logs/AD-59n-pg-full-1.log (không chép vào evidence: log đỏ của lab có thể giữ dòng thông tin xác thực của fixture). Trước đó, chạy ở lượt ")
swap(PGROW, OLDHEAD, NEW_PGHEAD + DEMOTED)
# «Sàn test»: the floor head does NOT move (no default-suite run); the two PG clauses and the AD-38 sentence move
k = c._line("| Sàn test |")
san_row = c.rows[k]
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", san_row)
assert HEADM and HEADM.group(3) == FLOOR_TREE, HEADM and HEADM.groups()  # the floor head stays on the floor tree
FLOOR = c.fact(floor=[int(x) for x in HEADM.group(5, 6, 7, 8)])["floor"]
assert FLOOR == [1319, 798, 521, 43], FLOOR
trust_text(san_row[:1400])
SAN2_OLD = "Bộ PostgreSQL đầy đủ chạy lần gần nhất ở lượt 13:58 đến 15:02 ngày 15/12/2026 trên cây sạch `ec7f755` (1229 đạt, 3 lỗi, 6 bỏ qua; dòng «Bộ đầy đủ có PostgreSQL»). Trước đó, ở lượt 14:29"
SAN2_TAIL = SAN2_OLD.split(". ", 1)[1]  # «Trước đó, ở lượt 14:29» — kept verbatim
SAN2_NEW = (f"Bộ PostgreSQL đầy đủ chạy lần gần nhất ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây sạch `{CODE}` ({P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; dòng «Bộ đầy đủ có PostgreSQL»). "
            f"Trước đó, ở lượt {PREVM.group(1)} đến {PREVM.group(2)} ngày {PREVM.group(3)} trên cây `{PREVM.group(4)}` ({PP} đạt, {PF} lỗi, {PS} bỏ qua). {SAN2_TAIL}")
KT = "| Kiểm thử |"
JMEAS = (f"{J['runnable_files']} tệp thu thập được {J['journey_collected']} phép thử ({L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}) "
        f"và {J['server_files']} tệp cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL` lúc import)")
trust_text(JMEAS)
for old, new in (
        ("(chạy lại ở lượt 13:58 ngày 15/12/2026; trước đó ở lượt 14:29 ngày 13/12/2026)",
         f"(chạy lại ở lượt {LOCK} ngày {DAY}; trước đó ở lượt 13:58 ngày 15/12/2026)"),
        (SAN2_OLD, SAN2_NEW),
        ("8 tệp khác cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL`) nên chưa chạy.",
         f"8 tệp khác cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL`) nên chưa chạy. Đo lại ở lượt {RUN} trên nhánh lab: {J['browser_files']} tệp `tests/browser_*.py`, trong đó {JMEAS}.")):
    assert c.rows[c._line("| Sàn test |")].count(old) == 1, old[:70]
    swap("| Sàn test |", old, new)
KT = "| Kiểm thử |"
OLD_KT = ("lần gần nhất ở lượt 13:58 đến 15:02 ngày 15/12/2026 trên cây sạch `ec7f755` (1229 đạt, 3 lỗi (3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới), 6 bỏ qua); "
          "lần trước: lượt 14:29 đến 15:20 ngày 13/12/2026, cây `3f627c5` (1123 đạt, 3 lỗi thuộc AD-44, 4 bỏ qua); trước đó: lượt 01:08 ngày 13/12/2026, cây `d70af2d` (1090 đạt, 3 lỗi thuộc AD-44, 4 bỏ qua).")
assert c.rows[c._line(KT)].count(OLD_KT) == 1, c.rows[c._line(KT)][-700:]
trust_text(OLD_KT)
_after = OLD_KT.split("; lần trước: ", 1)[1]
swap(KT, OLD_KT,
     f"lần gần nhất ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây sạch `{CODE}` ({P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), {P['pg_skipped']} bỏ qua); "
     f"lần trước: {PREV_LABEL} ({PP} đạt, {PF} lỗi thuộc AD-44, {PS} bỏ qua); trước đó: {_after}")  # the whole older chain, verbatim, with its final period
LAB_OLD = "bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại"
LABROW = c.rows[c._line("| Lab |")]
assert LABROW.count(LAB_OLD) == 1, LABROW[:300]
trust_text(LABROW[:900])
swap("| Lab |", LAB_OLD, f"bộ PostgreSQL đầy đủ chạy lại ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên lab dựng lại ({P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; dòng «Bộ đầy đủ có PostgreSQL»)")
# section 11: the rows that carry the latest measurement
RS = "| Từ lược đồ 27, cổng khởi động"
RS_A_OLD = ("Bộ test đầy đủ trên PostgreSQL (khoảng 64 phút theo đồng hồ ở lần gần nhất) đã chạy lại với lược đồ 27, lần gần nhất ở lượt 13:58 đến 15:02 ngày 15/12/2026 (dòng «Bộ đầy đủ có PostgreSQL»)")
assert c.rows[c._line(RS)].count(RS_A_OLD) == 1, RS_A_OLD[:80]
swap(RS, RS_A_OLD, f"Bộ test đầy đủ trên PostgreSQL (khoảng {P['wall_minutes']} phút theo đồng hồ ở lần gần nhất) đã chạy lại với lược đồ 27, lần gần nhất ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} (dòng «Bộ đầy đủ có PostgreSQL»)")
RS_B_OLD = ("Bộ PostgreSQL đầy đủ chạy lại ở lượt 13:58 đến 15:02 ngày 15/12/2026 trên cây `ec7f755`: 1229 đạt, 3 lỗi, 6 bỏ qua, 43 subtest đạt (3843,49 s); "
            "lỗi: 3 phép thử đã biết của AD-44, do mã của revision lịch sử không khởi động ở cổng lược đồ 27; 0 lỗi mới. Trước đó, ở lượt 14:29")
assert c.rows[c._line(RS)].count(RS_B_OLD) == 1, RS_B_OLD[:80]
trust_text(RS_B_OLD)
RS_B_HEAD = RS_B_OLD.split(". Trước đó, ở lượt", 1)[0]  # the whole run-113 sentence, demoted verbatim
RS_B_TAIL = RS_B_OLD.split(". ", 1)[1]  # «Trước đó, ở lượt 14:29»
RS_B_DEMOTED = "Trước đó, ở lượt " + RS_B_HEAD[len("Bộ PostgreSQL đầy đủ chạy lại ở lượt "):]
swap(RS, RS_B_OLD, f"Bộ PostgreSQL đầy đủ chạy lại ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây `{CODE}`: {P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s); "
                   f"lỗi: {known_text}; {new_text}. {RS_B_DEMOTED}. {RS_B_TAIL}")
R3 = "| Ba phép thử chạy mã của revision lịch sử"
THREE = "Vẫn đỏ ở lần chạy gần nhất, lượt 13:58 đến 15:02 ngày 15/12/2026 (3 phép thử), và ở lần trước, lượt 14:29 ngày 13/12/2026 khi kết thúc giai đoạn bốn module (3 phép thử)."
if len(STILL) == 3:
    assert c.rows[c._line(R3)].count(THREE) == 1, c.rows[c._line(R3)][-420:]
    swap(R3, THREE, f"Vẫn đỏ ở lần chạy gần nhất, lượt {LOCK} đến {P['pg_ended']} ngày {DAY} (3 phép thử), và ở lần trước, lượt 13:58 ngày 15/12/2026 (3 phép thử).")
else:
    truth = (f"{len(STILL)} của ba phép thử còn đỏ ở lần chạy gần nhất, lượt {LOCK} đến {P['pg_ended']} ngày {DAY}; " +
             (f"{len(GONE)} giờ đạt ({'; '.join(f'`{t}`' for t in GONE)}). " if GONE else "")) if STILL or GONE else \
            (f"Cả ba giờ đạt ở lần chạy gần nhất, lượt {LOCK} đến {P['pg_ended']} ngày {DAY} ({'; '.join(f'`{t}`' for t in GONE)}). ")
    assert c.rows[c._line(R3)].count(THREE) == 1, c.rows[c._line(R3)][-420:]
    swap(R3, THREE, truth)
AD38 = "| Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`."
AD38_OLD = "`browser_strategy_provenance.py` và `browser_strategy_model_return.py` chưa có trong `ci.yml`."
assert c.rows[c._line(AD38)].count(AD38_OLD) == 1, c.rows[c._line(AD38)][:500]
swap(AD38, AD38_OLD, AD38_OLD + f" Đo lại ở lượt {RUN}: {J['browser_files']} tệp `tests/browser_*.py`, trong đó {JMEAS}.")
# the duration row and the billing and contrast rows
DURROW = "| Bộ test đầy đủ trên PostgreSQL mất khoảng"  # the number in the head is swapped below; the prefix stays
DUR_OLD = "Bộ test đầy đủ trên PostgreSQL mất khoảng 64 phút theo đồng hồ (3857 s ở lần gần nhất, lượt 113 ngày 15/12/2026; 3042 s ở lần trước đó), chỉ chạy lúc kết thúc giai đoạn"
assert c.rows[c._line(DURROW)].count(DUR_OLD) == 1, DUR_OLD[:80]
swap(DURROW, DUR_OLD, f"Bộ test đầy đủ trên PostgreSQL mất khoảng {P['wall_minutes']} phút theo đồng hồ ({P['pg_wall']} s ở lần gần nhất, lượt {RUN} ngày {DAY} cho lần đóng `AD-59`; 3857 s ở lần trước đó), chỉ chạy lúc kết thúc giai đoạn")
DUR_TAIL_OLD = "; chạy lại ở lượt 113 ngày 15/12/2026 cho lần đóng `AD-60` (cây `ec7f755`: 1229 đạt, 3 lỗi đã biết của AD-44, 0 lỗi mới); một lần đóng có bộ test dài thì chia hai lượt"
assert c.rows[c._line(DURROW)].count(DUR_TAIL_OLD) == 1, DUR_TAIL_OLD[:80]
swap(DURROW, DUR_TAIL_OLD, f"; chạy lại ở lượt 113 ngày 15/12/2026 cho lần đóng `AD-60` (cây `ec7f755`: 1229 đạt, 3 lỗi đã biết của AD-44, 0 lỗi mới); chạy lại ở lượt {RUN} ngày {DAY} cho lần đóng `AD-59` "
     f"(cây `{CODE}`: {P['pg_passed']} đạt, {len(STILL)} lỗi đã biết của AD-44, {len(NEW)} lỗi mới); một lần đóng có bộ test dài thì chia hai lượt")
BILLROW = "| Hành trình `tests/browser_billing.py` bước 4:"
BILLING_RED = c.fact(billing_lab_red=len([t for t in JL["failed_names"] if t.startswith("tests/browser_billing.py::")]))["billing_lab_red"]
BILLING_SHORT = "; ".join(f"`{short_of(t)}`" for t in JL["failed_names"] if t.startswith("tests/browser_billing.py::"))
BILLING_STATE = (f"{BILLING_RED} phép thử của tệp này đỏ ({BILLING_SHORT})" if BILLING_RED else "phép thử của tệp này đạt")
BILL_TAIL_OLD = "; chưa sửa gốc |"
assert c.rows[c._line(BILLROW)].rstrip().endswith(BILL_TAIL_OLD), c.rows[c._line(BILLROW)][-160:]
swap(BILLROW, "; chưa sửa gốc |", f"; chưa sửa gốc; lượt {RUN} trên nhánh lab (một tiến trình tuần tự, sau bộ PostgreSQL): {BILLING_STATE} |")
if AUDIT_ALL:
    CON_OLD = "đỏ ở lần chạy tuần tự trên nhánh lab của lượt 113; chưa phân loại được lỗi giao diện hay thời điểm đo |"
    assert c.rows[c._line("| Ba hành trình đỏ")].count(CON_OLD) == 1
    if jl_new_reds:
        swap("| Ba hành trình đỏ", CON_OLD, f"đỏ ở lần chạy tuần tự trên nhánh lab của lượt 113 và ở lần chạy tuần tự trên nhánh lab của lượt {RUN} "
             f"(lần này còn đỏ: {'; '.join('`' + short_of(t) + '`' for t in JL['failed_names'] if short_of(t) in SAN_NAMED)}; "
             f"đỏ mới lần này: {'; '.join('`' + short_of(t) + '`' for t in jl_new_reds)}); chưa phân loại được lỗi giao diện hay thời điểm đo |")
    else:
        swap("| Ba hành trình đỏ", CON_OLD, f"đỏ ở lần chạy tuần tự trên nhánh lab của lượt 113 và ở lần chạy tuần tự trên nhánh lab của lượt {RUN}; chưa phân loại được lỗi giao diện hay thời điểm đo |")

# --- «Kế tiếp»: the tail segment of this run appended to the last segment --------------------------------------------------------------
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): lượt đo hai nhánh của lần đóng `AD-59` (bộ PostgreSQL đầy đủ trên lab {P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; "
                             f"hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}), không đổi mã, không đổi tài liệu")

# --- the checkpoint --------------------------------------------------------------------------------------------------------------------
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 128 là lượt đóng hạng mục AD-59 \(đang IN_PROGRESS sau khi trang hiện ghi chú của quyết định hoàn tiền ở `b850d68` từ lượt 03:01 ngày 18/12/2026; .*?chờ chủ dự án\);", cp)
RUN127ROW = re.search(r"Lượt 127 vẽ ghi chú của quyết định hoàn tiền trên trang ở `b850d68` \(hành trình Chromium thứ năm đỏ trên trang cũ rồi xanh, 5 đạt, 76,85 s; ba tài liệu sửa trong cùng lượt; không đổi tệp Python, không fingerprint mới; sàn 1319 thu thập \(798 đạt, 521 bỏ qua, 43 subtest\)\)\. ", cp)
CPLICH = re.search(r"`(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt thứ ([\w ]+?) liên tiếp\), trước đó `paused` ở đầu lượt 121 theo báo cáo", cp)
AUTOCHECK = "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 128,"
BEG1 = "(trường 10 và trường 15: việc của lượt 128)"
TPL = ", `$W/tmp/r113.py` cho lượt đo hai nhánh của một lần đóng"
assert PRIO and RUN127ROW and CPLICH and cp.count(AUTOCHECK) == 1 and cp.count(BEG1) == 1 and cp.count(TPL) == 1, \
    (bool(PRIO), bool(RUN127ROW), bool(CPLICH), cp.count(AUTOCHECK), cp.count(BEG1), cp.count(TPL))
assert (CPLICH.group(2), CPLICH.group(3)) == (str(values[0] - 1), str(values[0])) and CPLICH.group(4) == words(ORD_BEFORE)
print("the present «Việc ưu tiên:» span of the checkpoint, printed before the replacement:")
print(PRIO.group(0))
CP_RUN128 = (f"Lượt {RUN} đo hai nhánh của lần đóng `AD-59` trên cây `{CODE}` (bộ PostgreSQL đầy đủ trên lab {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({len(STILL)} đã biết của AD-44, {len(NEW)} mới), "
             f"{P['pg_skipped']} bỏ qua; hành trình trên nhánh lab {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}; không đổi mã, không fingerprint mới). ")
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        ("Việc ưu tiên: lượt 128 là lượt đóng hạng mục AD-59 (đang IN_PROGRESS", f"Việc ưu tiên: lượt {NEXT} là lượt ghi đóng hạng mục AD-59 (đang IN_PROGRESS"),
        (") — chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab, đối chiếu trường 10 bằng lệnh, chuyển phiếu sang lưu trữ phần E («từ chối phải có ghi chú» chờ chủ dự án);",
         f") — hai nhánh đã đo ở lượt {RUN} trên cây `{CODE}` (bộ PostgreSQL đầy đủ {P['pg_passed']} đạt, {P['pg_failed']} lỗi, {P['pg_skipped']} bỏ qua; hành trình trên nhánh lab {L['jl_passed']} đạt, "
         f"{L['jl_skipped']} bỏ qua, {jl_failed_text}); cây mã không đổi thì lượt {NEXT} không chạy lại hai bộ; đối chiếu trường 10 bằng lệnh; sửa câu «đang làm, chưa đóng» của `docs/BILLING-OPERATIONS.md` "
         "và dòng SAA-05 của hai tệp trạng thái trong cùng lượt; chuyển phiếu sang lưu trữ phần E («từ chối phải có ghi chú» chờ chủ dự án);"),
        (RUN127ROW.group(0), CP_RUN128 + RUN127ROW.group(0)),
        (CPLICH.group(0), CPLICH.group(0).replace(f"ở đầu lượt {CPLICH.group(2)} và lượt {CPLICH.group(3)} (lượt thứ {CPLICH.group(4)}",
                                                  f"ở đầu lượt {values[0]} và lượt {RUN} (lượt thứ {words(ORD_AFTER)}", 1)),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT},"),
        (BEG1, f"(trường 10 và trường 15: việc của lượt {NEXT})"),
        (TPL, f", `$W/tmp/r128.py` cho lượt đo hai nhánh của lần đóng `AD-59` (lượt {RUN}), `$W/tmp/r113.py` cho lượt đo hai nhánh của một lần đóng")):
    assert cp.count(old) == 1, old[:70]
    swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r128.py") == 1, "r128.py stands once in the whole checkpoint row"
assert CP_RUN128 in CPNEW and CPNEW.index(CP_RUN128) < CPNEW.index(RUN127ROW.group(0)), "the run-128 sentence stands before the run-127 sentence"
assert f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW and "(trường 10 và trường 15: việc của lượt 128)" not in CPNEW
assert f"Lần review 8 kế (lần thứ 16) ở đầu lượt {NEXT_R32}" in CPNEW and "của thanh toán ở mức 5" in CPNEW
# the ordinal rule: after the write no «lượt thứ sáu liên tiếp» remains and three «lượt thứ bảy liên tiếp» stand
assert sum(r.count("lượt thứ sáu liên tiếp") for r in c.rows) == 0, "an old ordinal of the sixth consecutive active run remains"
ORD3 = [r.startswith("| Lượt trước |") or r.startswith("| Lịch |") or r.startswith("**Checkpoint cho lượt kế") for r in c.rows if r.count("lượt thứ bảy liên tiếp")]
assert sum(r.count("lượt thứ bảy liên tiếp") for r in c.rows) == 3 and all(ORD3), sum(r.count("lượt thứ bảy liên tiếp") for r in c.rows)

# --- archive part A: ONE journal row with SIX cells; part D: ONE measurement row; no decision, no fingerprint, no erratum, no lesson ---
JR = (f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Lượt đo hai nhánh của lần đóng, không đổi mã, không đổi tài liệu, không gọi mô hình. Bộ PostgreSQL đầy đủ (`AMC_TEST_PG=1`, nạp env lab, `--tb=short -rfs --no-fold-skipped`): "
      f"chạy ở lượt {LOCK} đến {P['pg_ended']} ngày {DAY} trên cây sạch `{CODE}` ({P['collected']} phép thử thu thập): {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), "
      f"{P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ, từ tệp .times; mã thoát {P['pg_exit']}); "
      f"vị trí phép đỏ và phép bỏ qua đối chiếu bằng cách ánh xạ ký tự tiến độ sang danh sách thu thập (`$W/tmp/r113_progress.py`). "
      f"So với lần trước ({PREV_LABEL}: {PP} đạt, {PF} lỗi, {PS} bỏ qua): đạt {sign(DP)}{DP}, lỗi {sign(DF)}{DF}, bỏ qua {sign(DS)}{DS}. "
      f"Hành trình Chromium `tests/browser_*.py` (ngoài bộ mặc định, AD-38): {J['browser_files']} tệp; {J['server_files']} tệp đọc `AMC_BROWSER_TEST_URL` lúc import nên chỉ chạy được với máy chủ đang chạy (CI), chưa đo ở đây; "
      f"{J['runnable_files']} tệp còn lại thu thập {J['journey_collected']} phép thử. Trên nhánh lab (nạp env lab, `AMC_TEST_PG=1`, một tiến trình tuần tự, chạy sau khi bộ PostgreSQL xong): "
      f"{L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text} ({L['jl_seconds']} s). Hành trình ghi thư mục `knowledge-browser-evidence/` vào gốc repo (chưa được bỏ qua): "
      f"đã chuyển ra `$W/logs/AD-59n-knowledge-browser-evidence-lab/`. Bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`). Bản đọc trọn sổ của lượt {RUN} chạy trước khi lấy khóa ({READ_TEXT}). "
      f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; lấy khóa lúc {LOCK} "
      f"({GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}). | không có commit của hạng mục | `$W/logs/{PGNAME}`, `AD-59n-journeys-lab-1.log`, `AD-59n-lab-versions.log` (không kể tệp chứa token) "
      f"| Lượt {NEXT}: đóng `{ITEM}` ở mức L3 trong lab bằng hai số đo của lượt này |")
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(JR))
c.journal(JR)  # asserts six cells itself (run 113 lost a cell here)
MEAS = (f"| Bộ PostgreSQL đầy đủ (`$W/logs/{PGNAME}`) và hành trình trên nhánh lab (`$W/logs/AD-59n-journeys-lab-1.log`), cây `{CODE}`, lượt {LOCK} đến {L['jl_ended']} ngày {DAY} | "
        f"PostgreSQL: {P['collected']} thu thập, {P['pg_passed']} đạt, {P['pg_failed']} lỗi ({known_text}; {new_text}), {P['pg_skipped']} bỏ qua, {P['pg_subtests']} subtest đạt ({P['pg_seconds']} s theo pytest, {P['pg_wall']} s theo đồng hồ); "
        f"hành trình: {J['runnable_files']} tệp, {J['journey_collected']} thu thập, {L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text} ({L['jl_seconds']} s) |")
c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(MEAS))
c.measure(MEAS)
c.fact(decisions_added=0, fingerprint_rows=0, erratum_rows=0, lesson="không bài học", default_suite_run=False)

FACTS = {"run": RUN, "label": PREFIX, "item": ITEM, "at": AT, "day": DAY, "kind": "measurement run of the closing (no code, no document, no test file changed): full PostgreSQL suite on the lab and the browser journeys on the lab branch",
         "head": H["head"], "prev": PREV, "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "gap": GAP, "prev_release": PREV_RELEASE, "calls": CALLS, "app": APPF["app"],
         "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "items": {"total": len(items), "done": DONE, "tally": tb},
         "pg": {"collected": P["collected"], "passed": P["pg_passed"], "failed": P["pg_failed"], "skipped": P["pg_skipped"], "subtests": P["pg_subtests"], "seconds": P["pg_seconds"], "wall": P["pg_wall"],
                "exit": P["pg_exit"], "started": P["pg_started"], "ended": P["pg_ended"], "failed_ids": FAILED, "known_failed": STILL, "new_failed": NEW, "gone_failed": GONE,
                "skipped_ids": PG_SKIPPED, "known_skipped_still": KNOWN_STILL, "new_skipped": NEW_SKIPS},
         "journeys": {"files": JL["files"], "browser_files": J["browser_files"], "server_files": J["server_files"], "collected": JL["collected"], "passed": JL["passed"], "failed": JL["failed"], "skipped": JL["skipped"], "subtests": JL.get("subtests", 0),
                      "seconds": dec(JL["seconds"]), "exit": JL["exit"], "started": JL["started"], "ended": JL["end"], "failed_ids": JL["failed_names"], "skipped_ids": JL["skipped_ids"],
                      "evidence_moved": MV["evidence_moved"], "audit_red": JL["audit_red"]},
         "lab": {"billing_versions": LV["billing_versions"], "log": f"$W/logs/AD-59n-lab-versions.log"},
         "fingerprint": {"fp": FP12, "full": FPFULL, "count": FPCOUNT, "approved": True, "no_append": True},
         "default_suite_run": False, "floor_tree": FLOOR_TREE, "floor": FLOOR,
         "reader": {"lines": READ["read_lines"], "chars": READ["read_chars"], "tokens": READ["reader_tokens"], "requests": READ["reader_requests"], "tools": READ["reader_tools"]},
         "grown": GROWN, "next_run": NEXT, "next_r32": NEXT_R32, "carried_reports": DUP, "blocker": BAD, "decisions": {"before": DBEFORE, "added": 0},
         "billing_lab_red": BILLING_RED, "lesson": "không bài học", "files_since_floor": sorted(SINCE_FLOOR)}
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items), DONE)
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())
