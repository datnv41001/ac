"""Run 112 (AD-60s, item AD-60): the MKT-14 line of the two status documents is updated at its true level and committed on its own
before this script runs. The script records it in the sheet (fields 10, 11, 14, 15), the item row of section 7, «Hạng mục đang làm»,
«Việc kế», «Kế tiếp», «Lượt trước» and the checkpoint; two places that read the result line of the mutation run of run 95 as if all six
mutants belonged to one part are made exact; the counters, the schedule row and its totals are updated; the archive gains the journal row
and one measurement row; one lesson is added. No code and no test changed: the code tree equals the tree of the floor, so no suite runs.
Usage: r112.py <repo> <W> [--dry] --agent-meta <metadata.json>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, FLOOR_TREE, ITEM, RUN = "AD-60s", "9e87ea2", "4161326", "AD-60", 112
IMPL, PR9 = "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"
DOCS = [IMPL, PR9]
DOC = "docs/INFLUENCE-OPERATIONS.md"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r112")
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


# --- facts: Git, the lock, the model, the automation --------------------------------------------------------------------------------------------------
H = c.head()
assert H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
SINCE = git(repo, "rev-list", "--reverse", f"{PREV}..HEAD").split()
assert len(SINCE) == 1 and H["head"] == SINCE[0][:7], (SINCE, H)
CODE = SINCE[0][:7]
assert git(repo, "log", "-1", "--format=%s", CODE).startswith("AD-60 status line:"), git(repo, "log", "-1", "--format=%s", CODE)
c.commits(PREV, {CODE: DOCS})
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
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60r-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 300, GAP  # the scheduled prompt of this run came at 12:58; the lock was taken after the post-release work of run 111
PROMPT_AT = c.fact(prompt_at="12:58")["prompt_at"]  # the time of the `date` printed when the scheduled prompt was received

# --- the two documents: the patch, the check before and after the commit, the shape ---------------------------------------------------
PATCH = (W / "tmp" / "r112-patch-write.out").read_text(encoding="utf-8")
assert PATCH.rstrip().endswith("RESULT: 6 edits written") and PATCH.count("ok   ") == 6 and PATCH.count("     written ") == 2, PATCH[-160:]
SPANS = (W / "tmp" / "r112-doc-spans.out").read_text(encoding="utf-8")
NL = chr(10)
HUNKS, SPANC = SPANS.count("=== hunk "), SPANS.count(NL + "  before: ")
assert (HUNKS, SPANC) == (3, 29), (HUNKS, SPANC)  # measured on the rehearsal copy: two hunks and 20 spans, then one hunk and 9 spans
PT = c.fact(patch_edits=6, diff_hunks=HUNKS, diff_spans=SPANC)
DC = re.search(r"RESULT: names (\d+) of (\d+) names found; statement checks (\d+) ok, (\d+) failed", c.log(f"{PREFIX}-doccheck.out"))
assert DC and DC.group(4) == "0" and DC.group(1) == DC.group(2), DC and DC.group(0)
DN = c.fact(names_ok=int(DC.group(1)), names_total=int(DC.group(2)), statements_ok=int(DC.group(3)), statements_failed=int(DC.group(4)))
DCK = c.log(f"{PREFIX}-doccheck.out")
for line in (f"NAMES: RESULT: names {DN['names_ok']} of {DN['names_total']} names found", "ok   | 7 routes of the brief and 30 of the execution phase", "ok   | 14 tables with ROW LEVEL SECURITY, 35 policies, 23 triggers",
             "ok   | 24 API test functions of the execution phase and 5 journeys", "ok   | lab counts per part 18, 26, 34, 42, 50, 54", "ok   | last mutation run of each part kills all",
             "ok   | journeys: one loop over three sizes", "ok   | no test reads the content of the two documents", "ok   | the module document says the same"):
    assert line in DCK, line
assert (EVIDENCE / "doccheck-112.txt").read_text(encoding="utf-8").replace("\r\n", "\n") == DCK.replace("\r\n", "\n"), "the doccheck outputs differ"
SHAPE = [line for line in c.log(f"{PREFIX}-docshape-doc.out").strip().split("\n") if "HEAD {'rows'" in line]  # the tool also prints one note line per placeholder it finds
SH = [(re.search(r"HEAD \{'rows': (\d+), 'unterminated': (\d+).*?\} now \{'rows': (\d+), 'unterminated': (\d+)", line), name) for line, name in zip(SHAPE, (IMPL, PR9))]
assert len(SHAPE) == 2 and all(s and s.group(1, 2, 3, 4) == (a, "0", a, "0") for (s, _), a in zip(SH, ("77", "124"))), SHAPE
K = c.fact(shape_impl=77, shape_pr9=124, shape_open=0, names=DN["names_total"], statements=DN["statements_ok"])


def passed(name):
    hits = re.findall(r"(\d+) passed in [\d.]+s", (W / "logs" / name).read_bytes().decode("utf-8", errors="replace"))
    assert hits, name
    return int(hits[-1])


LAB = [passed(n) for n in ("AD-60b-lab-4.log", "AD-60c-lab-final.log", "AD-60d-lab-final.log", "AD-60e-lab-final.log", "AD-60f-lab-final.log", "AD-60p-lab-2.log")]
assert LAB == [18, 26, 34, 42, 50, 54], LAB
c.fact(lab=LAB)
# the numbers the new line cites, read again from the repository
ROUTE = r"@router\.(?:get|post|put|delete)\("
CODETEXT = "\n".join((repo / "migrations" / "influence" / n).read_text(encoding="utf-8") for n in ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql", "007_withdrawal.sql"))
COUNTS = (len(re.findall(ROUTE, (repo / "app/influence.py").read_text(encoding="utf-8"))), len(re.findall(ROUTE, (repo / "app/influence_execution.py").read_text(encoding="utf-8"))),
          len(re.findall(r"ENABLE ROW LEVEL SECURITY", CODETEXT)), len(re.findall(r"CREATE POLICY (\w+)", CODETEXT)), len(re.findall(r"CREATE TRIGGER (\w+)", CODETEXT)),
          len(re.findall(r"^def (test_\w+)", (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8"), re.M)), len(re.findall(r"^def (test_\w+)", (repo / "tests/browser_influence_execution.py").read_text(encoding="utf-8"), re.M)))
assert COUNTS == (7, 30, 14, 35, 23, 24, 5), COUNTS
c.fact(counts=list(COUNTS))

# --- the read-only agent: the wrapped file it read is the ledger at the previous records commit ------------------------------------------
WRAPPED = (W / "tmp" / "r112-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
prev_ledger = W / "tmp" / "r112-ledger-prev.txt"
prev_ledger.write_text(git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"), encoding="utf-8", newline="\n")
subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r42_wrap_generic.py"), str(prev_ledger), str(W / "tmp" / "r112-ledger-prev-w.txt"), "1500"], check=True, capture_output=True)
assert (W / "tmp" / "r112-ledger-prev-w.txt").read_text(encoding="utf-8") == "\n".join(WRAPPED) + "\n", "the wrapped file the reader read is not the ledger at the previous records commit"
lock_dt = datetime(*map(int, LOCKFULL.group(1).split("-")), *map(int, LOCKFULL.group(2).split(":")))
REPORT = (W / "tmp" / "r112-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:60], len(WRAPPED))
META = json.loads(Path(sys.argv[sys.argv.index("--agent-meta") + 1]).read_text(encoding="utf-8"))
AG = c.fact(agent_tokens=META["totalTokens"], agent_tool_uses=META["totalToolUseCount"], agent_seconds=META["totalDurationMs"] // 1000)
ANSWERED = datetime.fromisoformat(META["completedAt"].replace("Z", "+00:00"))
AGENT_BEFORE = c.fact(agent_before=int((lock_dt.timestamp() - ANSWERED.timestamp()) // 60))["agent_before"]  # the reader answered before the lock was taken
assert 0 <= AGENT_BEFORE <= 240, AGENT_BEFORE
REMARKS = json.loads((W / "tmp" / "r112-remarks.json").read_text(encoding="utf-8"))
assert REMARKS["total"] == REMARKS["true"] + REMARKS["not_errors"] + REMARKS["known"] == 10, REMARKS
c.fact(remarks_total=REMARKS["total"], remarks_true=REMARKS["true"], remarks_not=REMARKS["not_errors"], remarks_known=REMARKS["known"])


def muts(name):
    rows = []
    for line in (W / "logs" / name).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n").split("\n"):
        m = re.match(r"mutation \d+ \(def (\w+)\(.*\| (KILLED|SURVIVED OR NOT REVERTED)$", line)
        if m:
            rows.append((m.group(1), m.group(2) == "KILLED"))
    return rows


killed = lambda rows: sum(1 for _, k in rows if k)  # noqa: E731
RUN93, RUN94, RUN95 = muts("AD-60b-mutate.log"), muts("AD-60c-mutate.log"), muts("AD-60d-mutate.log")
AGREEMENT = {"add_agreement", "approve_agreement", "record_contract", "revise_agreement"}
DRAFT = {"add_draft", "check_draft", "mark_draft", "revise_draft"}
assert {f for f, _ in RUN93} == {"add_prospect", "decide", "edit_prospect", "record_outcome", "set_status"} and (killed(RUN93), len(RUN93)) == (5, 5)
assert {f for f, _ in RUN94} == DRAFT and (killed(RUN94), len(RUN94)) == (4, 6) and [f for f, k in RUN94 if not k] == ["revise_draft", "check_draft"]
assert {f for f, _ in RUN95} == AGREEMENT | {"check_draft", "revise_draft"} and (killed(RUN95), len(RUN95)) == (6, 6)
MUT95 = c.fact(run95_agreement=(killed([x for x in RUN95 if x[0] in AGREEMENT]), len([x for x in RUN95 if x[0] in AGREEMENT])), run95_draft_again=len([x for x in RUN95 if x[0] in DRAFT]))
assert MUT95 == {"run95_agreement": (4, 4), "run95_draft_again": 2}, MUT95  # the remark of the reader, checked on the log: four of part three, two of part two run again
r32_note = c.rows[c._line("| Lượt có tiến triển từ lần rà 32 gần nhất |")].split("|")[3].strip()
assert r32_note == "Chỉ sau một lần rà 32; review 8 không đổi số này", r32_note  # the remark on the counter 12 is answered by the note of its own row
# the remark on the mean of the third 32-run review: its three numbers are read back from the ledger text itself; the mean over 32 is computed here
RA32 = re.search(r"(\d+) lượt có tiến triển \(lượt 66 đến 97\) giữ khóa (\d+) phút \(([\d,]+) giờ\), trung bình (\d+)", "\n".join(c.rows))
assert RA32 and RA32.group(1, 2, 3, 4) == ("31", "1212", "20,2", "38"), RA32 and RA32.group(0)
MEAN32 = c.fact(ra32_runs=int(RA32.group(1)), ra32_minutes=int(RA32.group(2)), ra32_mean_as_written=int(RA32.group(4)), mean_over_32=f"{int(RA32.group(2)) / 32:.1f}".replace(".", ","))
assert MEAN32["mean_over_32"] == "37,9" and "1212 chia 32 bằng 37,9" in REMARKS["text"] and "trung bình 38 phút" in REMARKS["text"]
trust_text(REMARKS["text"], REMARKS["short"])


def records_run(run):
    return git(repo, "log", "--format=%h", "-1", f"--grep=^AD-60 run {run} records").strip()


REVIEW12 = git(repo, "log", "-1", "--format=%h %s", "--grep=^Record run 99: review 8 no. 12").strip()  # review 12 was written at the head of run 99 (with ra 32 no. 3)
REVIEW13 = records_run(107)
WINDOW = c.fact(review12_run=99, review13_run=107, review12_commit=REVIEW12.split(" ")[0], review13_commit=REVIEW13, window_first=99, window_last=106)
assert REVIEW12.endswith("run 99: review 8 no. 12") is False and "Record run 99: review 8 no. 12" in REVIEW12 and REVIEW13 and 107 - 99 == 8, WINDOW  # the eight locked runs from review 12 to review 13 are 99 to 106

# --- counters, schedule, items --------------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [111, 109, 2, 27, 4, 12], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("13", "14", "115"), sched and sched.groups()
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
assert values[0] + 1 == RUN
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
assert (ORDINAL, PREV_ORDINAL, words(RUN), words(values[1] + 1), words(values[3] + TALLY_DELTA)) == ("hai mươi bốn", "hai mươi ba", "một trăm mười hai", "một trăm mười", "hai mươi bảy"), (ORDINAL, PREV_ORDINAL, words(RUN), words(values[1] + 1), words(values[3] + TALLY_DELTA))
READ_TEXT = f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc; tác tử trả lời {AGENT_BEFORE} phút trước khi lấy khóa, {AG['agent_tokens']} token)."
PREV_READ = f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời trước khi lấy khóa {AGENT_BEFORE} phút;"
FLOOR_HEAD = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", c.rows[c._line("| Sàn test |")])
assert FLOOR_HEAD and FLOOR_HEAD.group(3) == FLOOR_TREE, FLOOR_HEAD and FLOOR_HEAD.groups()
FL = c.fact(floor=[int(x) for x in FLOOR_HEAD.group(4, 5, 6, 7)], floor_run=values[0] - 1)  # measured by run 110; run 111 did not rerun the suite
FLOOR, FLOOR_RUN = FL["floor"], FL["floor_run"]
assert FLOOR == [1238, 761, 477, 43] and FLOOR_RUN == 110, FL

# --- section 8: fields 10, 11, 14 and 15 of the AD-60 sheet grow ------------------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
T10 = (f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): dòng MKT-14 ở `{IMPL}` và `{PR9}` ghi đúng mức (pha thực thi đã có mã của năm phần và lối rút lại, chưa đóng ở mức L3; phép thử API đạt trên lab ở từng phần: 18, 26, 34, 42, 50 rồi 54; "
       f"đột biến lần cuối của từng phần: 5/5, 6/6, 4/4, 5/5, 4/4 và 8/8 của lối rút lại; 24 hàm phép thử API, 5 hành trình Chromium). Kiểm bằng lệnh trước và sau khi commit: {DN['names_ok']}/{DN['names_total']} tên có trong mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi; `doc_shape_check.py` đạt. Chưa làm: đóng L3.")
T11 = (f"Lượt {RUN}: không chạy test (không đổi mã, không đổi phép thử; không phép thử nào đọc nội dung hai tệp trạng thái, cây mã bằng cây của sàn `{FLOOR_TREE}`). "
       f"Kiểm tài liệu bằng script (`$W/tmp/r112_doccheck.py`): {DN['names_ok']}/{DN['names_total']} tên đối chiếu với mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi; `doc_shape_check.py` đạt trên hai tệp đã sửa.")
T14 = (f"Thêm lượt {RUN}: hai tệp trạng thái `{IMPL}` và `{PR9}` (`{CODE}`); `$W/evidence/AD-60/doccheck-112.txt` (tên và khẳng định đối chiếu với mã trên cây đã commit); `$W/logs/AD-60s-*` (không kể tệp chứa token); "
       f"công cụ `$W/tmp/r112.py`, `r112_patch_status.py` ({PT['patch_edits']} điểm sửa, mỗi mỏ neo khớp đúng một lần), `r112_doccheck.py`.")
T15 = (f"Bàn giao từ lượt {RUN}: dòng MKT-14 của hai tệp trạng thái đã ghi ở `{CODE}`. Lượt {NEXT} lấy khóa bằng mã `{ITEM}` và đóng `{ITEM}` ở mức L3 trong lab (mẫu `$W/tmp/r79.py`, `r86.py`: chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab; "
       f"khi đóng sửa cả câu «chưa đóng» của `docs/INFLUENCE-OPERATIONS.md` và dòng MKT-14 của hai tệp trạng thái; ghi «Thách thức dành cho người phản biện» rồi chuyển phiếu sang lưu trữ phần E). "
       f"Giới hạn mang theo không đổi: chưa có API liệt kê nhân viên của tenant cho editor.")
trust_text(T10, T11, T14, T15)
c.brief(HEADING, "10. Acceptance criteria", T10)
c.brief(HEADING, "11. Test requirements", T11)
c.brief(HEADING, "14. Required evidence", T14)
c.brief(HEADING, "15. Stop, rollback, handoff", T15)
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("10", "11", "14", "15")), GROWN

# --- archive: the journal row and one measurement -----------------------------------------------------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Dòng MKT-14 của hai tệp trạng thái cập nhật ở `{CODE}` theo mã đã có, ở mức đúng: đoạn mở đầu, danh sách liên kết và dòng bảng của `{IMPL}`, ô liên kết và ô mô tả của `{PR9}` (ba dòng đổi). "
    f"Nội dung: brief truyền thông vẫn đóng ở mức L3 trong lab (`AD-09`); pha thực thi của brief đã bàn giao đã có mã của năm phần và lối rút lại, đang làm, chưa đóng ở mức L3: {COUNTS[1]} thao tác API bên cạnh {COUNTS[0]} của brief, cả dòng {COUNTS[2]} bảng bật RLS, {COUNTS[3]} chính sách dòng, {COUNTS[4]} trigger; {COUNTS[5]} hàm phép thử API và {COUNTS[6]} hành trình Chromium; "
    f"phép thử đạt trên lab theo từng phần {', '.join(str(n) for n in LAB[:-1])} rồi {LAB[-1]}; đột biến lần cuối của từng phần bị bắt hết; chưa chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ cho lần đóng; phần chưa làm là nối lượt bàn giao và vai điều phối vẫn là đặc tả. "
    f"Cách làm: mọi số lấy bằng lệnh từ mã và từ log của lượt đã đo (bảng đột biến theo hàm bị đột biến: `$W/tmp/r112_muttably.py`); bản vá {PT['patch_edits']} điểm sửa, mỗi mỏ neo khớp đúng một lần; mọi khác biệt đọc theo từng từ ({PT['diff_hunks']} khối, {PT['diff_spans']} đoạn) trên bản sao tạm trước, rồi trên cây thật trước khi commit. "
    f"Kiểm bằng lệnh trước và sau khi commit (`$W/tmp/r112_doccheck.py`, kết quả hai lần giống nhau): {DN['names_ok']}/{DN['names_total']} tên có trong mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi; `doc_shape_check.py`: {K['shape_impl']} và {K['shape_pr9']} dòng bảng, {K['shape_open']} dòng hở. "
    f"Không phép thử nào đọc nội dung hai tệp này (`scripts/work_order_context.py` chỉ liệt kê `{IMPL}` là nguồn, phép thử của nó không chép tệp). Không đổi mã, không chạy test, không gọi mô hình; bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`). "
    f"{READ_TEXT} {REMARKS['text']} "
    f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp; lời gọi định kỳ đến lúc {PROMPT_AT}, lấy khóa lúc {LOCK} sau khi dọn phần sau-nhả-khóa của lượt {values[0]} và chuẩn bị công cụ của lượt này ({GAP} phút sau khi lượt {values[0]} nhả khóa). "
    f"| `{CODE}` (hai tệp trạng thái) và commit sổ của lượt này | không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest, đo ở lượt {FLOOR_RUN}); `$W/evidence/AD-60/doccheck-112.txt`; `$W/logs/AD-60s-*` (không kể tệp chứa token) "
    f"| Lượt {NEXT}: đóng `AD-60` ở mức L3 trong lab |")
c.measure(
    f"| Dòng MKT-14 của `{IMPL}` và `{PR9}`, cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm bằng `$W/tmp/r112_doccheck.py` | {DN['names_ok']}/{DN['names_total']} tên trong các dòng đổi có trong mã (tệp, liên kết, mã hạng mục, trạng thái); {DN['statements_ok']} khẳng định kiểm bằng lệnh đạt, {DN['statements_failed']} lỗi: "
    f"{COUNTS[0]} route của brief, {COUNTS[1]} route của pha thực thi, {COUNTS[2]} bảng bật RLS, {COUNTS[3]} chính sách dòng, {COUNTS[4]} trigger, {COUNTS[5]} hàm phép thử API và {COUNTS[6]} hành trình của pha thực thi; lab theo từng phần {', '.join(str(n) for n in LAB)}; `doc_shape_check.py`: {K['shape_impl']} và {K['shape_pr9']} dòng bảng, {K['shape_open']} dòng hở |")

# --- the ledger: counters, schedule, item row, previous run, current work, next work, checkpoint ---------------------------------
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
# the item row: the status line is recorded; the mutation counts of parts two and three are made exact (remark of the reader, checked on the logs)
ITEM_ROW_PREFIX = f"| {ITEM} |"
ITEM_OLD = "26 khẳng định đạt); còn cập nhật dòng MKT-14 và đóng L3 | IN_PROGRESS |"
assert c.rows[c._line(ITEM_ROW_PREFIX)].endswith(ITEM_OLD), c.rows[c._line(ITEM_ROW_PREFIX)][-200:]
c.swap(ITEM_ROW_PREFIX, ITEM_OLD,
       f"26 khẳng định đạt); dòng MKT-14 ở `{IMPL}` và `{PR9}` ở `{CODE}` (lượt {AT} ngày {DAY}: {DN['names_ok']}/{DN['names_total']} tên đối chiếu với mã bằng script, {DN['statements_ok']} khẳng định đạt); còn đóng L3 | IN_PROGRESS |")
for old, new in (
        ("migration v3, 4 hàm phép thử, 4/6 đột biến, `08940d2`", "migration v3, 4 hàm phép thử, 4/6 đột biến ở lượt 94 rồi 6/6 ở lượt 95, `08940d2`"),
        ("migration v4, 4 hàm phép thử, 6/6 đột biến, `2d4fb97`", "migration v4, 4 hàm phép thử, 4/4 đột biến riêng của phần ba (lần chạy của lượt 95 gồm sáu: bốn của phần ba, hai của phần hai chạy lại), `2d4fb97`")):
    assert c.rows[c._line(ITEM_ROW_PREFIX)].count(old) == 1, old[:60]
    c.swap(ITEM_ROW_PREFIX, old, new)
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Dòng MKT-14 của `{IMPL}` và `{PR9}` cập nhật ở `{CODE}` theo mã đã có: brief truyền thông đóng ở mức L3 trong lab; pha thực thi đã có mã của năm phần và lối rút lại, đang làm, chưa đóng ở mức L3 (số liệu lấy bằng lệnh từ mã và từ log: {COUNTS[1]} thao tác API, {COUNTS[5]} hàm phép thử API, {COUNTS[6]} hành trình, lab {', '.join(str(n) for n in LAB[:-1])} rồi {LAB[-1]}). "
    f"Kiểm bằng lệnh trước và sau khi commit: {DN['names_ok']}/{DN['names_total']} tên có trong mã, {DN['statements_ok']} khẳng định đạt, {DN['statements_failed']} lỗi; `doc_shape_check.py` đạt. Không đổi mã, không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`). "
    f"{PREV_READ} {REMARKS['short']} Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
trust_text(c.rows[c._line(HD)], c.rows[c._line(VK)])
for old, new in (
        ("mã phần hai (bản thảo, kiểm bằng quy tắc, dấu «đã kiểm», migration v3, 4 hàm phép thử, 6/6 đột biến; phép thử chèn đối thủ assert câu chữ từ lượt 95) ở `08940d2` từ lượt 15:16 ngày 14/12/2026;",
         "mã phần hai (bản thảo, kiểm bằng quy tắc, dấu «đã kiểm», migration v3, 4 hàm phép thử, 4/6 đột biến ở lượt 94 rồi 6/6 ở lượt 95 nhờ phép thử chèn đối thủ assert câu chữ) ở `08940d2` từ lượt 15:16 ngày 14/12/2026;"),
        ("mã phần ba (hồ sơ thỏa thuận, lần duyệt của khách, hợp đồng, migration v4, 4 hàm phép thử, 6/6 đột biến) ở `2d4fb97`",
         "mã phần ba (hồ sơ thỏa thuận, lần duyệt của khách, hợp đồng, migration v4, 4 hàm phép thử, 4/4 đột biến riêng của phần ba; lần chạy của lượt 95 gồm sáu, trong đó hai của phần hai chạy lại) ở `2d4fb97`"),
        (f"tài liệu module `{DOC}` cho lối rút lại ở `2932153` từ lượt 11:43 ngày 15/12/2026; còn cập nhật dòng MKT-14 và đóng ở mức L3 trong lab.",
         f"tài liệu module `{DOC}` cho lối rút lại ở `2932153` từ lượt 11:43 ngày 15/12/2026; dòng MKT-14 ở `{IMPL}` và `{PR9}` ở `{CODE}` từ lượt {AT} ngày {DAY}; còn đóng ở mức L3 trong lab."),
        (f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở hai tệp trạng thái;",
         f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab, chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ;"),
        ("lượt kế nữa: đóng AD-60 ở mức L3 trong lab, chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ (quyết định của lượt 100; thứ tự của review 8 lần thứ 12).",
         "lượt kế nữa: AD-59 theo review 8 lần thứ 12 (lần thứ 14 mở ở đầu lượt 115).")):
    assert c.rows[c._line(HD)].count(old) == 1, old[:60]
    c.swap(HD, old, new)
vk = c.rows[c._line(VK)]
for old, new in (
        (f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và cập nhật dòng MKT-14 ở hai tệp trạng thái (tài liệu module ở `2932153`, đã nói lối rút lại;",
         f"Việc kế: lượt {NEXT} lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ; tài liệu module ở `2932153`, đã nói lối rút lại; dòng MKT-14 ở hai tệp trạng thái ở `{CODE}`;"),
        ("sau đó đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ), rồi AD-59 theo review 8 lần thứ 12;",
         "sau đó AD-59 theo review 8 lần thứ 12;"),
        ("`$W/tmp/r111.py` cho lượt cập nhật tài liệu module của một phần đã viết mã (không chạy test: cây mã bằng cây của sàn),",
         f"`$W/tmp/r111.py` cho lượt cập nhật tài liệu module của một phần đã viết mã (không chạy test: cây mã bằng cây của sàn), `$W/tmp/r112.py` cho lượt cập nhật dòng trạng thái của một hạng mục đang làm (chỉ tài liệu, không chạy test),")):
    assert vk.count(old) == 1, old[:60]
    c.swap(VK, old, new)
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): dòng MKT-14 của `{IMPL}` và `{PR9}` (`{CODE}`; {DN['names_ok']}/{DN['names_total']} tên đối chiếu với mã bằng script, {DN['statements_ok']} khẳng định đạt), không đổi mã, không chạy test")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (f"Việc ưu tiên: lượt {RUN} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `{DOC}` ở `2932153` (đã nói lối rút lại, từ lượt 111);",
         f"Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `{DOC}` ở `2932153` (đã nói lối rút lại, từ lượt 111); dòng MKT-14 ở hai tệp trạng thái ở `{CODE}` (từ lượt {RUN});"),
        (f") và cập nhật dòng MKT-14 ở `{IMPL}` và `{PR9}` theo mã đã có (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; mã lối rút lại viết ở lượt 109, nút «Rút lại» ở lượt 110, tài liệu module cho lối rút lại ở lượt 111: mẫu `$W/tmp/r111.py` cho lượt cập nhật tài liệu module của một phần đã viết mã (không chạy test: cây mã bằng cây của sàn),",
         f") và đóng `AD-60` ở mức L3 trong lab, chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; tài liệu module cho lối rút lại ở lượt 111, dòng MKT-14 ở lượt {RUN}: mẫu `$W/tmp/r112.py` cho lượt cập nhật dòng trạng thái của một hạng mục đang làm (chỉ tài liệu, không chạy test), `$W/tmp/r111.py` cho lượt cập nhật tài liệu module của một phần đã viết mã (không chạy test: cây mã bằng cây của sàn),"),
        (f"(3) sau tài liệu module cho lối rút lại ở `2932153` từ lượt 111 (mã lối rút lại ở `aa8953a` từ lượt 109, nút «Rút lại» ở `4161326` từ lượt 110; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): cập nhật dòng MKT-14 và đóng",
         f"(3) sau dòng MKT-14 ở `{CODE}` từ lượt {RUN} (mã lối rút lại ở `aa8953a` từ lượt 109, nút «Rút lại» ở `4161326` từ lượt 110; yêu cầu ở trường 8, kết quả ở trường 11 của phiếu): đóng"),
        (f"Bắt đầu bằng: dòng MKT-14 ở `{IMPL}` và `{PR9}` (đối chiếu với mã đã có: năm phần, lối rút lại, giao diện của `AD-60`; ba chỗ: đoạn mở đầu và dòng `| MKT-14 |` của tệp thứ nhất, dòng `| MKT-14 | PR & Influence |` của tệp thứ hai; hai tệp không nằm trong mục 6 của sổ, đã kiểm ở lượt 111), phiếu `AD-60` ở mục 8 (trường 10 và 11: kết quả đã ghi), quyết định thiết kế ở lưu trữ phần B, `{DOC}` (tài liệu module, bản `2932153`), `$W/tmp/r111_doccheck.py` (mẫu kiểm tên và khẳng định của một tài liệu bằng lệnh),",
         f"Bắt đầu bằng: lượt đóng `AD-60` ở mức L3 trong lab (mẫu `$W/tmp/r79.py`, `r86.py`: `auto_lab.py up` rồi `migrate` nếu lab chưa chạy, chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab; đối chiếu trường 10 với tệp phép thử bằng lệnh trước khi ghi mức đã đạt; sửa câu «`AD-60` chưa đóng» của `{DOC}` và dòng MKT-14 của hai tệp trạng thái trong cùng lượt đóng; ghi «Thách thức dành cho người phản biện» rồi chuyển phiếu sang lưu trữ phần E), dòng MKT-14 đã ghi ở `{CODE}` (từ lượt {RUN}), phiếu `AD-60` ở mục 8 (trường 10 và 11: kết quả đã ghi), quyết định thiết kế ở lưu trữ phần B, `{DOC}` (tài liệu module, bản `2932153`), `$W/tmp/r112_doccheck.py` (mẫu kiểm tên và khẳng định của một tài liệu bằng lệnh),"),
        (f"`active` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN},", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT},")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 14) ở đầu lượt {NEXT_REVIEW_RUN}" in c.rows[c._line(CP)]
c.lesson(f"Khi ghi dòng trạng thái của một hạng mục đang làm: ghi đúng mức đã có (phần nào có mã, kiểm gì, còn thiếu lần đóng nào), không ghi «đóng» khi lượt đóng chưa chạy; mọi số lấy từ mã và từ log bằng lệnh; khi đọc kết quả đột biến phải đọc theo hàm bị đột biến, vì một lần chạy có thể gộp đột biến của hai phần (lượt 95 chạy sáu: bốn của phần ba, hai của phần hai chạy lại); "
         f"trước khi nói «không phép thử nào đọc tệp» phải tìm cả script ngoài `tests/` có đọc tệp ấy. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "status line of two status documents at its true level (no code, no test)", "code": CODE, "head": H, "calls": CALLS, "app": APPF,
         "lock": LOCKFULL.group(0), "gap": GAP, "prompt_at": PROMPT_AT, "prev_release": PREV_RELEASE, "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA,
         "agent_before": AGENT_BEFORE, "agent": AG, "lines": len(WRAPPED), "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "grown": GROWN, "facts": N,
         "doc": DN | {"code": CODE}, "counts": K | {"code_counts": list(COUNTS)}, "lab": LAB, "patch": PT, "floor": FLOOR, "floor_tree": FLOOR_TREE, "next_run": NEXT, "next_review_run": NEXT_REVIEW_RUN,
         "next_r32": NEXT_R32, "files_since_floor": SINCE_FLOOR, "remarks": REMARKS, "agent_meta": str(Path(sys.argv[sys.argv.index("--agent-meta") + 1])), "agent_answered": 1}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())
