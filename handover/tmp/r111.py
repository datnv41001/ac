"""Run 111 (AD-60r, item AD-60): the module document docs/INFLUENCE-OPERATIONS.md is updated for the withdrawal path of the influence
line and committed on its own (2932153) before this script runs. The script records the document in the sheet (fields 10, 11, 14, 15),
the item row of section 7, «Hạng mục đang làm», «Việc kế», «Kế tiếp», «Lượt trước» and the checkpoint; the counters, the schedule row and
its totals are updated; the archive gains the journal row and one measurement row; one lesson is added. No code and no test changed:
the code tree equals the tree of the floor, so the default suite is not rerun and the floor row keeps its head.
Usage: r111.py <repo> <W> [--dry]"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
PROV = "--provisional" in sys.argv[3:]  # inputs marked provisional while the reader still runs; never for the real write
assert not PROV or DRY, "provisional inputs are for dry runs only"
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, CODE, FLOOR_TREE, ITEM = "AD-60r", "e3856c0", "2932153", "4161326", "AD-60"
DOC = "docs/INFLUENCE-OPERATIONS.md"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r111")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def under100(value):
    if value < 10:
        return UNITS[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + ("lăm" if value % 10 == 5 else UNITS[value % 10]))
    tens = UNITS[value // 10] + " mươi"
    if value % 10 == 0:
        return tens
    return tens + (" mốt" if value % 10 == 1 else " lăm" if value % 10 == 5 else " " + UNITS[value % 10])


def words(value):
    if value < 100:
        return under100(value)
    assert value < 200, value
    rest = value - 100
    return "một trăm" if rest == 0 else ("một trăm lăm" if rest == 5 else "một trăm " + under100(rest))


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


# --- facts: Git, the lock, the model, the automation, the document ---------------------------------------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {CODE: [DOC]})
assert not [f for f in git(repo, "show", "--name-only", "--format=", CODE).split() if not f.startswith("docs/")], "the item commit holds documents only"
SINCE_FLOOR = [f for f in git(repo, "diff", "--name-only", FLOOR_TREE, "HEAD").split() if f]
assert SINCE_FLOOR and all(f.startswith("docs/") for f in SINCE_FLOOR), SINCE_FLOOR  # the code tree equals the tree of the floor
c.fact(files_since_floor=len(SINCE_FLOOR))
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y"), DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60q-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 90, GAP
document = git(repo, "show", f"{CODE}:{DOC}")
DOC_LINES = c.fact(doc_lines=len(document.split("\n")) - 1)["doc_lines"]
HEADINGS = [line[3:] for line in document.split("\n") if line.startswith("## ")]
assert HEADINGS == ["Hành trình và trạng thái", "Lưu trữ và nâng cấp", "API, giao diện và ma trận quyền", "Mô hình đe dọa và ranh giới vận hành", "Nghiệm thu và bằng chứng"], HEADINGS
DC = re.search(r"RESULT: names (\d+)/(\d+); statement checks (\d+) ok, (\d+) failed", c.log(f"{PREFIX}-doccheck.out"))
assert DC and DC.group(4) == "0" and DC.group(1) == DC.group(2), DC and DC.group(0)
DN = c.fact(names_ok=int(DC.group(1)), names_total=int(DC.group(2)), statements_ok=int(DC.group(3)), statements_failed=int(DC.group(4)))
DCK = c.log(f"{PREFIX}-doccheck.out")
for line in (f"NAMES: RESULT: {DN['names_ok']} of {DN['names_total']} names found", "ok   | 14 business tables", "ok   | 35 policies, 23 triggers", "ok   | no DELETE grant", "ok   | 7 + 30 routes", "ok   | 28 API test functions", "ok   | every node id", "ok   | the contract admits versions 1 to 7", "ok   | migration 7 adds three columns", "ok   | the page computes a digest", "ok   | no doubled word"):
    assert line in DCK, line
# the numbers the document cites, recomputed here from the same sources the check used
SQL7 = [(repo / "migrations" / "influence" / name).read_text(encoding="utf-8") for name in ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql", "007_withdrawal.sql")]
SQL = "\n".join(SQL7)
POLICIES, TRIGGERS, RLS = len(re.findall(r"CREATE POLICY (\w+)", SQL)), len(re.findall(r"CREATE TRIGGER (\w+)", SQL)), len(re.findall(r"ENABLE ROW LEVEL SECURITY", SQL))
REPLACED = re.findall(r"CREATE (?:OR REPLACE )FUNCTION [\w.]*?(\w+)\(", SQL7[-1])
ROUTES = [len(re.findall(r"@router\.(?:get|post|put|delete)\(", (repo / name).read_text(encoding="utf-8"))) for name in ("app/influence.py", "app/influence_execution.py")]
TESTS = [len(re.findall(r"^def (test_\w+)", (repo / name).read_text(encoding="utf-8"), re.M)) for name in ("tests/test_influence.py", "tests/test_influence_execution.py")]
JOURNEYS = sum(len(re.findall(r"^def (test_\w+)", (repo / name).read_text(encoding="utf-8"), re.M)) for name in ("tests/browser_influence.py", "tests/browser_influence_execution.py"))
SHAPE = c.log(f"{PREFIX}-docshape-doc.out")
SH = re.search(r"HEAD \{'rows': (\d+), 'unterminated': (\d+).*?\} now \{'rows': (\d+), 'unterminated': (\d+)", SHAPE)
assert SH and SH.group(1, 2, 3, 4) == ("39", "0", "39", "0"), SHAPE[:200]
K = c.fact(routes_brief=ROUTES[0], routes_execution=ROUTES[1], policies=POLICIES, triggers=TRIGGERS, rls=RLS, tests_brief=TESTS[0], tests_execution=TESTS[1], tests=sum(TESTS), journeys=JOURNEYS, replaced=REPLACED, shape_rows=int(SH.group(3)), shape_open=int(SH.group(4)))
assert (K["routes_brief"], K["routes_execution"], K["policies"], K["triggers"], K["rls"], K["tests_brief"], K["tests_execution"], K["journeys"], K["replaced"]) == (7, 30, 35, 23, 14, 4, 24, 6, ["influence_outcome_fixed", "influence_outcome_reconcile"]), K
# the patch: every anchor hit exactly once; the differences of the document were read span by span
PATCH = (W / "tmp" / "r111-patch-write.out").read_text(encoding="utf-8")
PM = re.search(r"doc lines: (\d+) \| eol \w+ \| edits (\d+) \+ 1", PATCH)
SPANS = (W / "tmp" / "r111-doc-spans.out").read_text(encoding="utf-8")
NL = chr(10)
HUNKS, SPANC = SPANS.count("=== hunk "), SPANS.count(NL + "  before: ")  # the file opens with the first hunk header
assert PM and HUNKS and SPANC and int(PM.group(1)) == DOC_LINES, (PM and PM.group(0), HUNKS, SPANC)
PT = c.fact(patch_edits=int(PM.group(2)), diff_hunks=HUNKS, diff_spans=SPANC)
assert PT == {"patch_edits": 25, "diff_hunks": 17, "diff_spans": 39}, PT
# the check ran on the working tree before the commit and on the committed tree after it: the two outputs are the same
assert (EVIDENCE / "doccheck-111.txt").read_text(encoding="utf-8").replace("\r\n", "\n") == DCK.replace("\r\n", "\n"), "the doccheck outputs differ"
# the numbers of run 109 the document cites, read from the logs of that run
LAB = re.search(r"(\d+) passed", c.log("AD-60p-lab-2.log").rstrip().split("\n")[-3])
MUT = re.search(r"RESULT: (\d+) of (\d+) mutations killed", c.log("AD-60p-mutations.log"))
assert LAB and MUT and (LAB.group(1), MUT.group(1), MUT.group(2)) == ("54", "8", "8"), (LAB and LAB.group(0), MUT and MUT.group(0))
c.fact(lab=LAB.group(1), mut=MUT.group(1), mut_of=MUT.group(2))
# the fingerprint the document names is the one the runtime check reported, a key of the registry lock (216 entries after run 109)
reported = re.search(r"fingerprint\s*: ([0-9a-f]{64})", (W / "tmp" / "r111-fpcheck.out").read_text(encoding="utf-8")).group(1)
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPN = c.fact(fingerprints=[reported[:12]], fingerprint_count=len(KEYS))
assert reported in KEYS and len(KEYS) == 216 and f"Fingerprint runtime hiện là `{reported[:12]}`" in document and "RESULT: APPROVED" in (W / "tmp" / "r111-fpcheck.out").read_text(encoding="utf-8"), FPN
# --- the read-only agent -------------------------------------------------------------------------------------------------------------------
WRAPPED = (W / "tmp" / "r111-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
lock_dt = datetime(*map(int, LOCKFULL.group(1).split("-")), *map(int, LOCKFULL.group(2).split(":")))
NOREADER = "--no-reader" in sys.argv[3:]
if NOREADER:  # the read-only agent has not answered: the record says so and the next run reads the ledger in full again
    assert not PROV
    AG = c.fact(agent_tokens=0, agent_tool_uses=0, agent_seconds=0, agent_answered=0)
    AGENT_AGE = c.fact(agent_age=int((datetime.now().timestamp() - lock_dt.timestamp()) // 60))["agent_age"]  # minutes since the lock was taken
    assert AGENT_AGE >= 30, AGENT_AGE
else:
    REPORT = (W / "tmp" / ("r111-ledger-read-provisional.txt" if PROV else "r111-ledger-read.txt")).read_text(encoding="utf-8")
    assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:60], len(WRAPPED))
    META = json.loads(Path(sys.argv[sys.argv.index("--agent-meta") + 1]).read_text(encoding="utf-8"))
    AG = c.fact(agent_tokens=META["totalTokens"], agent_tool_uses=META["totalToolUseCount"], agent_seconds=META["totalDurationMs"] // 1000, agent_answered=1)
    AGENT_AGE = c.fact(agent_age=int((datetime.fromisoformat(META["completedAt"].replace("Z", "+00:00")).timestamp() - lock_dt.timestamp()) // 60))["agent_age"]
    assert 0 < AGENT_AGE <= 40, AGENT_AGE
REMARKS = json.loads((W / "tmp" / ("r111-remarks-provisional.json" if PROV else "r111-remarks.json")).read_text(encoding="utf-8"))
assert REMARKS["total"] == REMARKS["true"] + REMARKS["not_errors"] + REMARKS["known"], REMARKS
c.fact(remarks_total=REMARKS["total"], remarks_true=REMARKS["true"], remarks_not=REMARKS["not_errors"], remarks_known=REMARKS["known"])
# numbers the remark texts cite, each read from its source: the section of the risk row, the counter since ra 32 after runs 106 and 107,
# the wrapped lines the previous run measured, and the holdout file
risk_at = c._line("| MKT-14 ở sandbox (AD-09, lượt 12:04): ")
RS = c.fact(risk_section=[int(m.group(1)) for r in c.rows[:risk_at] for m in [re.match(r"## (\d+)\.", r)] if m][-1])["risk_section"]
assert RS == 11, RS


def r32_after(run):
    commit = git(repo, "log", "--format=%H", "-1", f"--grep=^AD-60 run {run} records").strip()
    text = git(repo, "show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
    return int(next(line for line in text.split("\n") if line.startswith("| Lượt có tiến triển từ lần rà 32 gần nhất |")).split("|")[2])


R32 = c.fact(r32_after_106=r32_after(106), r32_after_107=r32_after(107))
assert R32 == {"r32_after_106": 7, "r32_after_107": 8} and R32["r32_after_107"] == R32["r32_after_106"] + 1, R32  # the review run counts in this counter
prev_row = next(l for l in git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n") if l.startswith("| Lượt trước |"))
PREV_LINES = c.fact(prev_lines=int(re.search(r"\((\d+) dòng bọc\)", prev_row).group(1)))["prev_lines"]  # what run 110 measured when it wrote
holdout = json.loads((repo / "tests" / "evaluation" / "c3" / "holdout-v1.json").read_text(encoding="utf-8"))["cases"]
HO = c.fact(holdout_briefs=len(holdout), holdout_wf03=sum(1 for x in holdout if "WF-03" in json.dumps(x, ensure_ascii=False)))
assert HO["holdout_briefs"] == 50 and HO["holdout_wf03"] == 25, HO

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [110, 108, 2, 27, 3, 11], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("13", "14", "115"), sched and sched.groups()
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
NEXT = RUN + 1
NEXT_REVIEW_RUN, NEXT_R32 = int(sched.group(5)), int(re.search(r"lần rà 32 gần nhất ở đầu lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} \(lần thứ \w+\), lần kế ở đầu lượt (\d+) ", lich).group(1))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-60$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
ORDINAL, PREV_ORDINAL = words(RUN - 88), words(values[0] - 88)  # the chain of active runs began at run 89, after the 15 paused runs 74..88
N = c.fact(run=RUN, prev=values[0], next_run=NEXT, next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32, counters=values, lines=len(WRAPPED), ordinal=ORDINAL)
assert (ORDINAL, PREV_ORDINAL, words(RUN), words(values[1] + 1), words(values[3] + TALLY_DELTA)) == ("hai mươi ba", "hai mươi hai", "một trăm mười một", "một trăm chín", "hai mươi bảy"), (ORDINAL, PREV_ORDINAL, words(RUN), words(values[1] + 1), words(values[3] + TALLY_DELTA))
if NOREADER:
    READ_TEXT = f"Sổ CHƯA được đọc trọn bởi tác tử chỉ đọc: tác tử chạy nền chưa trả lời sau {AGENT_AGE} phút (giới hạn của lượt này); phiên chính đối chiếu bằng khác biệt với commit ghi sổ của lượt {values[0]} (do chính phiên này viết) và đọc từng dòng mình sửa."
    PREV_READ = f"Sổ chưa được đọc trọn bởi tác tử chỉ đọc (chưa trả lời sau {AGENT_AGE} phút; giới hạn của lượt này);"
else:
    READ_TEXT = f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc; tác tử trả lời khi khóa mới {AGENT_AGE} phút, {AG['agent_tokens']} token)."
    PREV_READ = f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời khi khóa mới {AGENT_AGE} phút;"
FLOOR_HEAD = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", c.rows[c._line("| Sàn test |")])
assert FLOOR_HEAD and FLOOR_HEAD.group(3) == FLOOR_TREE, FLOOR_HEAD and FLOOR_HEAD.groups()
FL = c.fact(floor=[int(x) for x in FLOOR_HEAD.group(4, 5, 6, 7)], floor_run=values[0])
FLOOR, FLOOR_RUN = FL["floor"], FL["floor_run"]  # the suite of the floor was measured by the previous run

# --- section 8: fields 10, 11, 14 and 15 of the AD-60 sheet grow --------------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): tài liệu module `{DOC}` cập nhật cho lối rút lại (migration mức 7, hợp đồng bảy mức, route `PUT …/outcomes/<id>/withdraw`, trạng thái `withdrawn`, nút «Rút lại» của trang, hai phép thử và node id của phép thử khởi động ở mức 7, fingerprint mới, sàn và số đo của lượt {values[0]}; {K['routes_execution']} route của pha thực thi). "
        f"Kiểm bằng lệnh trước khi commit: {DN['names_ok']}/{DN['names_total']} tên có trong mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi; `doc_shape_check.py` đạt. Chưa làm: dòng MKT-14 ở hai tệp trạng thái và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: không chạy test (không đổi mã, không đổi phép thử; cây mã bằng cây của sàn `{FLOOR_TREE}`). Kiểm tài liệu bằng script (`$W/tmp/r111_doccheck.py`): {DN['names_ok']}/{DN['names_total']} tên trong tài liệu có trong mã, {DN['statements_ok']} khẳng định kiểm bằng lệnh đạt, {DN['statements_failed']} lỗi (bản vá đạt ngay lần đầu); `doc_shape_check.py` đạt trên tệp đã sửa.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `{DOC}` (`{CODE}`); `$W/evidence/AD-60/doccheck-111.txt` (tên và khẳng định đối chiếu với mã trên cây đã commit); `$W/logs/AD-60r-*` (không kể tệp chứa token); công cụ `$W/tmp/r111.py`, `r111_patch_doc.py` ({PT['patch_edits']} điểm sửa, mỗi mỏ neo khớp đúng một lần), `r111_doccheck.py`.")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: tài liệu module đã nói lối rút lại ở `{CODE}`. Lượt {NEXT} lấy khóa bằng mã `{ITEM}` và cập nhật dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` theo mã đã có (năm phần, lối rút lại, giao diện), commit riêng trước guard; lượt kế nữa đóng `{ITEM}` ở mức L3 trong lab (mẫu `$W/tmp/r79.py`, `r86.py`: chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab). "
        f"Giới hạn mang theo không đổi: chưa có API liệt kê nhân viên của tenant cho editor.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("10", "11", "14", "15")), GROWN

# --- archive: the journal row and one measurement -----------------------------------------------------------------------------------------
trust_text("migration 007_withdrawal.sql; câu trả lời 200, 409, 422, 404")  # the migration number and the status codes the tests of run 109 assert
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Tài liệu module `{DOC}` cập nhật cho lối rút lại của dòng influence (`{CODE}`, {DOC_LINES} dòng): mức của dòng lên 7 và migration `007_withdrawal.sql` (ba cột của kết quả đo, hai ràng buộc đặt lại, một ràng buộc mới, quyền cột, hai hàm trigger thay bản), hợp đồng `[1, 2, 3, 4, 5, 6, 7]`, route `PUT …/outcomes/<id>/withdraw` với các câu trả lời 200, 409, 422 và 404 trong ma trận quyền ({K['routes_execution']} route của pha thực thi), trạng thái `withdrawn` ở phần hành trình và bảng trạng thái, nút «Rút lại kết quả đo» của trang và sự kiện audit của nó, hai hàm phép thử của lối rút lại và node id của phép thử khởi động ở mức 7, lab {LAB.group(1)}/{LAB.group(1)} và {MUT.group(1)}/{MUT.group(2)} đột biến của lượt 109, {FPN['fingerprint_count']} fingerprint trong tệp khóa, sàn và số đo hành trình của lượt {values[0]}; bỏ ranh giới còn mở «kết quả đã khai chưa rút lại được», giữ ranh giới về kết quả đã đối soát. "
    f"Cách làm: mỏ neo in từ sổ và từ tệp thật bằng script; bản vá có {PT['patch_edits']} điểm sửa, mỗi mỏ neo khớp đúng một lần; mọi khác biệt đọc theo từng từ ({PT['diff_hunks']} khối, {PT['diff_spans']} đoạn) trước khi commit. Kiểm bằng lệnh trước và sau khi commit (`$W/tmp/r111_doccheck.py`, kết quả hai lần giống nhau): {DN['names_ok']}/{DN['names_total']} tên trong tài liệu có trong mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi; `doc_shape_check.py`: {K['shape_rows']} dòng bảng, {K['shape_open']} dòng hở. Không phép thử nào đọc tệp tài liệu này. "
    f"Không đổi mã, không chạy test, không gọi mô hình; bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`). "
    f"{READ_TEXT} {REMARKS['text']} "
    f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp, mở {GAP} phút sau khi lượt {values[0]} nhả khóa. "
    f"| `{CODE}` (tài liệu) và commit sổ của lượt này | không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest, đo ở lượt {FLOOR_RUN}); `$W/evidence/AD-60/doccheck-111.txt`; `$W/logs/AD-60r-*` (không kể tệp chứa token) "
    f"| Lượt {NEXT}: cập nhật dòng MKT-14 ở hai tệp trạng thái, rồi đóng L3 |")
c.measure(
    f"| Tài liệu module `{DOC}`, cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm bằng `$W/tmp/r111_doccheck.py` | {DOC_LINES} dòng, {len(HEADINGS)} mục; {DN['names_ok']}/{DN['names_total']} tên trong tài liệu có trong mã (đường dẫn, route, node id, thông điệp); "
    f"{DN['statements_ok']} khẳng định kiểm bằng lệnh đạt, {DN['statements_failed']} lỗi: {K['routes_brief']} route của brief, {K['routes_execution']} route của pha thực thi, {K['rls']} bảng bật RLS, {K['policies']} chính sách dòng, {K['triggers']} trigger (migration 7 không thêm bảng, chính sách hay trigger; thay {len(K['replaced'])} hàm), {K['tests']} hàm phép thử API, {K['journeys']} hành trình Chromium; `doc_shape_check.py`: {K['shape_rows']} dòng bảng, {K['shape_open']} dòng hở |")

# --- the ledger: counters, schedule, item row, previous run, current work, next work, checkpoint ------------------
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt (\d+) và lượt (\d+) \(lượt (\d+) mở lúc \d\d:\d\d, \d+ phút sau khi lượt (\d+) nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ (\w+(?: \w+)*) liên tiếp", lich)
assert ACTIVE and ACTIVE.group(1, 2, 3, 4, 5) == (str(values[0] - 1), str(values[0]), str(values[0]), str(values[0] - 1), PREV_ORDINAL), ACTIVE and ACTIVE.groups()
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(1) == words(values[0]).capitalize() and TOTALS.group(2) == words(values[1]), (TOTALS and TOTALS.groups(), words(values[0]), words(values[1]))
NEW_ACTIVE = f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp"
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), NEW_ACTIVE),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
assert NEW_ACTIVE in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH and f"{words(RUN).capitalize()} lượt định kỳ có khóa" in NEW_LICH, NEW_LICH[-520:]
ITEM_OLD = "năm hành trình đạt); còn cập nhật tài liệu module, dòng MKT-14 và đóng L3 | IN_PROGRESS |"
assert c.rows[c._line(f"| {ITEM} |")].endswith(ITEM_OLD), c.rows[c._line(f"| {ITEM} |")][-200:]
c.swap(f"| {ITEM} |", ITEM_OLD,
       f"năm hành trình đạt); tài liệu module `{DOC}` cho lối rút lại ở `{CODE}` (lượt {AT} ngày {DAY}: {DN['names_ok']}/{DN['names_total']} tên đối chiếu với mã bằng script, {DN['statements_ok']} khẳng định đạt); còn cập nhật dòng MKT-14 và đóng L3 | IN_PROGRESS |")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Tài liệu module `{DOC}` cập nhật cho lối rút lại ở `{CODE}` ({DOC_LINES} dòng): migration mức 7, hợp đồng bảy mức, route `PUT …/outcomes/<id>/withdraw`, trạng thái `withdrawn`, nút «Rút lại» của trang, hai phép thử và node id ở mức 7, fingerprint mới, sàn và số đo của lượt {values[0]}. "
    f"Kiểm bằng lệnh trước và sau khi commit: {DN['names_ok']}/{DN['names_total']} tên có trong mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi; `doc_shape_check.py` đạt. Không đổi mã, không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`). "
    f"{PREV_READ} {REMARKS['short']} Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
for old, new in (
        ("nút «Rút lại» của trang ở `4161326` từ lượt 10:31 ngày 15/12/2026; còn cập nhật tài liệu module, dòng MKT-14 và đóng ở mức L3 trong lab.",
         f"nút «Rút lại» của trang ở `4161326` từ lượt 10:31 ngày 15/12/2026; tài liệu module `{DOC}` cho lối rút lại ở `{CODE}` từ lượt {AT} ngày {DAY}; còn cập nhật dòng MKT-14 và đóng ở mức L3 trong lab."),
        (f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và cập nhật tài liệu module cho lối rút lại, rồi dòng MKT-14 ở hai tệp trạng thái và đóng L3;",
         f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở hai tệp trạng thái;"),
        ("lượt kế nữa: cập nhật dòng MKT-14 ở hai tệp trạng thái rồi đóng AD-60 ở mức L3 trong lab (quyết định của lượt 100; thứ tự của review 8 lần thứ 12).",
         "lượt kế nữa: đóng AD-60 ở mức L3 trong lab, chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ (quyết định của lượt 100; thứ tự của review 8 lần thứ 12).")):
    assert c.rows[c._line(HD)].count(old) == 1, old[:60]
    c.swap(HD, old, new)
vk = c.rows[c._line(VK)]
trust_text(vk)
for old, new in (
        (f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và cập nhật tài liệu module cho lối rút lại (tài liệu module ở `6af8fca`, chưa nói lối rút lại; mã của năm phần:",
         f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở hai tệp trạng thái (tài liệu module ở `{CODE}`, đã nói lối rút lại; mã của năm phần:"),
        ("sau đó cập nhật dòng MKT-14 và đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ), rồi AD-59 theo review 8 lần thứ 12;",
         "sau đó đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ), rồi AD-59 theo review 8 lần thứ 12;"),
        ("`$W/tmp/r108.py` cho lượt viết tài liệu module của một hạng mục đã mở kèm sửa một dòng sổ, ",
         f"`$W/tmp/r108.py` cho lượt viết tài liệu module của một hạng mục đã mở kèm sửa một dòng sổ, `$W/tmp/r111.py` cho lượt cập nhật tài liệu module của một phần đã viết mã (không chạy test: cây mã bằng cây của sàn), ")):
    assert vk.count(old) == 1, old[:60]
    c.swap(VK, old, new)
# the section-11 risk row of MKT-14 still described the page of part five only (found by the full read): it now names the withdrawal path
RISK = "| MKT-14 ở sandbox (AD-09, lượt 12:04): "
risk_row = c.rows[c._line(RISK)]
trust_text(risk_row)
RISK_OLD = "`e7c2ee0` và `0a26104` (trang đọc cả năm phần đã có mã)"
assert risk_row.count(RISK_OLD) == 1, risk_row.count(RISK_OLD)
c.swap(RISK, RISK_OLD, f"`e7c2ee0` và `0a26104` (trang đọc cả năm phần đã có mã và lối rút lại: mã lối rút lại ở `aa8953a`, nút «Rút lại» ở `4161326`, tài liệu module ở `{CODE}`)")
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): tài liệu module `{DOC}` cho lối rút lại (`{CODE}`; {DN['names_ok']}/{DN['names_total']} tên đối chiếu với mã bằng script, {DN['statements_ok']} khẳng định đạt), không đổi mã, không chạy test")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (f"Việc ưu tiên: lượt {RUN} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `{DOC}` ở `6af8fca` (bản của lượt 108, chưa nói lối rút lại: lượt 110 cập nhật);",
         f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `{DOC}` ở `{CODE}` (đã nói lối rút lại, từ lượt {RUN});"),
        (f") và cập nhật tài liệu module cho lối rút lại (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; mã lối rút lại viết ở lượt 109, nút «Rút lại» ở lượt 110: mẫu `$W/tmp/r110.py` cho lượt thêm một nút",
         f") và cập nhật dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` theo mã đã có (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; mã lối rút lại viết ở lượt 109, nút «Rút lại» ở lượt 110, tài liệu module cho lối rút lại ở lượt {RUN}: mẫu `$W/tmp/r111.py` cho lượt cập nhật tài liệu module của một phần đã viết mã (không chạy test: cây mã bằng cây của sàn), `$W/tmp/r110.py` cho lượt thêm một nút"),
        ("(3) sau bản cập nhật của tài liệu module cho lối rút lại (mã lối rút lại ở `aa8953a` từ lượt 109, nút «Rút lại» ở `4161326` từ lượt 110; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): cập nhật dòng MKT-14 và đóng",
         f"(3) sau tài liệu module cho lối rút lại ở `{CODE}` từ lượt {RUN} (mã lối rút lại ở `aa8953a` từ lượt 109, nút «Rút lại» ở `4161326` từ lượt 110; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): cập nhật dòng MKT-14 và đóng"),
        (f"Bắt đầu bằng: phiếu `AD-60` ở mục 8 (trường 8: yêu cầu của lối rút lại; trường 11: kết quả của mã lối rút lại), quyết định thiết kế ở lưu trữ phần B, `{DOC}` (cần cập nhật cho lối rút lại: 29 route thành 30, sáu migration thành bảy, trạng thái `withdrawn`, bảng node id), `$W/tmp/r108_doccheck.py` (mẫu kiểm tên và khẳng định của tài liệu bằng lệnh), route `withdraw_outcome` ở `app/influence_execution.py`,",
         f"Bắt đầu bằng: dòng MKT-14 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` (đối chiếu với mã đã có: năm phần, lối rút lại, giao diện của `AD-60`; ba chỗ: đoạn mở đầu và dòng `| MKT-14 |` của tệp thứ nhất, dòng `| MKT-14 | PR & Influence |` của tệp thứ hai; hai tệp không nằm trong mục 6 của sổ, đã kiểm ở lượt {RUN}), phiếu `AD-60` ở mục 8 (trường 10 và 11: kết quả đã ghi), quyết định thiết kế ở lưu trữ phần B, `{DOC}` (tài liệu module, bản `{CODE}`), `$W/tmp/r111_doccheck.py` (mẫu kiểm tên và khẳng định của một tài liệu bằng lệnh),"),
        (f"`active` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 14) ở đầu lượt {NEXT_REVIEW_RUN}" in c.rows[c._line(CP)]
c.lesson(f"Khi cập nhật tài liệu module cho một phần mới: in mọi mỏ neo từ sổ và từ tệp thật bằng script và bắt mỗi mỏ neo khớp đúng một lần; lấy số đo từ thư mục bằng chứng và từ sổ, không gõ; đọc mọi khác biệt theo từng từ trước khi commit; kiểm lại bằng lệnh trên cây đã commit và so với bản kiểm trước khi commit (giống nhau thì mới ghi nhận). "
         f"Chú ý khi đọc diff: word-diff của git cắt giữa các byte chữ Việt nên chỗ ghép hai từ có thể hiện garble; đó là lỗi hiển thị của công cụ, kiểm lại bằng cách đếm chuỗi trong tệp. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "module document updated for the withdrawal path (no code, no test)", "code": CODE, "head": H, "calls": CALLS, "app": APPF,
         "lock": LOCKFULL.group(0), "gap": GAP, "prev_release": PREV_RELEASE, "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "agent_age": AGENT_AGE,
         "agent": AG, "lines": len(WRAPPED), "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "grown": GROWN, "facts": N, "doc": DN | {"lines": DOC_LINES, "headings": HEADINGS, "code": CODE},
         "counts": K, "fingerprint": FPN, "patch": PT, "floor": FLOOR, "floor_tree": FLOOR_TREE, "next_run": NEXT, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32, "files_since_floor": SINCE_FLOOR, "remarks": REMARKS,
         "agent_meta": None if NOREADER else str(Path(sys.argv[sys.argv.index("--agent-meta") + 1])), "agent_answered": 0 if NOREADER else 1}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())
