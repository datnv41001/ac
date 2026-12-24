"""Run 108 (AD-60o, item AD-60): the module document docs/INFLUENCE-OPERATIONS.md for the influence line (AD-09 and AD-60) is
committed on its own (6af8fca) before this script runs. The script repairs the open record error of run 107 in «Lịch» (the row named
run 105 where 106 is meant) and records the document in the sheet (fields 10, 11, 14, 15), the item row of section 7, «Hạng mục đang
làm», «Việc kế», «Kế tiếp», «Lượt trước» and the checkpoint; the counters, the schedule row and its totals are updated; the archive
gains the journal row and one measurement row; one lesson is added. No code and no test changed: the code tree equals the tree of
the floor, so the default suite is not rerun and the floor row keeps its head.
Usage: r108.py <repo> <W> [--dry] --agent-out <output file of the reader agent>"""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, CODE, FLOOR_TREE, ITEM = "AD-60o", "76d8a81", "6af8fca", "0a26104", "AD-60"
DOC, TEMPLATE = "docs/INFLUENCE-OPERATIONS.md", "docs/PR16-ONBOARDING.md"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r108")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value == 105:
        return "một trăm lăm"
    if 100 <= value < 110:
        return "một trăm" + ("" if value == 100 else " " + units[value - 100])
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


# --- facts: Git, the lock, the model, the automation, the document ---------------------------------------------------------------------------
H = c.head()
assert H["head"] == CODE and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
DOC_FILE = "docs/INFLUENCE-OPERATIONS.md"
c.commits(PREV, {CODE: [DOC_FILE]})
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
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60n-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 90, GAP
LOCKDOC = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
KEYS = list(LOCKDOC["fingerprints"])
FPN = c.fact(fingerprints=[KEYS[-1][:12]], fingerprint_count=len(KEYS))
assert FPN["fingerprint_count"] == 214 and FPN["fingerprints"] == ["259476d9cfb0"], FPN  # no code changed: the fingerprint of the floor
document = (repo / DOC).read_text(encoding="utf-8")
DOC_LINES = c.fact(doc_lines=len(document.splitlines()))["doc_lines"]
HEADINGS = [line[3:] for line in document.splitlines() if line.startswith("## ")]
assert HEADINGS == ["Hành trình và trạng thái", "Lưu trữ và nâng cấp", "API, giao diện và ma trận quyền", "Mô hình đe dọa và ranh giới vận hành", "Nghiệm thu và bằng chứng"], HEADINGS
DC = re.search(r"RESULT: names (\d+)/(\d+); statement checks (\d+) ok, (\d+) failed", c.log(f"{PREFIX}-doccheck.out"))
assert DC and DC.group(4) == "0" and DC.group(1) == DC.group(2), DC and DC.group(0)
DN = c.fact(names_ok=int(DC.group(1)), names_total=int(DC.group(2)), statements_ok=int(DC.group(3)), statements_failed=int(DC.group(4)))
SHAPE = c.log(f"{PREFIX}-docshape-doc.out")
assert "docs/INFLUENCE-OPERATIONS.md HEAD" in SHAPE, SHAPE[:200]
DRAFT = [re.search(r"RESULT: names (\d+)/(\d+); statement checks (\d+) ok, (\d+) failed", c.log(f"{PREFIX}-doccheck-{n}.out")) for n in (1, 2)]
assert all(DRAFT) and DRAFT[0].group(4) == "1" and int(DRAFT[0].group(1)) < int(DRAFT[0].group(2)) and int(DRAFT[1].group(1)) < int(DRAFT[1].group(2)), [d and d.group(0) for d in DRAFT]
D1 = c.fact(draft1=[int(DRAFT[0].group(1)), int(DRAFT[0].group(2)), int(DRAFT[0].group(4))], draft2=[int(DRAFT[1].group(1)), int(DRAFT[1].group(2)), int(DRAFT[1].group(4))])
# the numbers the document cites, recomputed here from the same sources the check used
DCK = c.log(f"{PREFIX}-doccheck.out")
SQL = "\n".join((repo / "migrations" / "influence" / name).read_text(encoding="utf-8") for name in ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql"))
POLICIES, TRIGGERS, RLS = len(re.findall(r"CREATE POLICY (\w+)", SQL)), len(re.findall(r"CREATE TRIGGER (\w+)", SQL)), len(re.findall(r"ENABLE ROW LEVEL SECURITY", SQL))
ROUTES = [len(re.findall(r"@router\.(?:get|post|put|delete)\(", (repo / name).read_text(encoding="utf-8"))) for name in ("app/influence.py", "app/influence_execution.py")]
TESTS = sum(len(re.findall(r"^def (test_\w+)", (repo / name).read_text(encoding="utf-8"), re.M)) for name in ("tests/test_influence.py", "tests/test_influence_execution.py"))
JOURNEYS = sum(len(re.findall(r"^def (test_\w+)", (repo / name).read_text(encoding="utf-8"), re.M)) for name in ("tests/browser_influence.py", "tests/browser_influence_execution.py"))
assert "ok   | 35 policies, 23 triggers in the six migrations | policies 35 triggers 23" in DCK and f"routes {sum(ROUTES)}" in DCK, DCK[-1500:]
K = c.fact(routes_brief=ROUTES[0], routes_execution=ROUTES[1], policies=POLICIES, triggers=TRIGGERS, rls=RLS, tests=TESTS, journeys=JOURNEYS)
assert (K["routes_brief"], K["routes_execution"], K["policies"], K["triggers"], K["rls"], K["tests"], K["journeys"]) == (7, 29, 35, 23, 14, 26, 6), K
# --- the read-only agent -------------------------------------------------------------------------------------------------------------------
WRAPPED = (W / "tmp" / "r108-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
REPORT = (W / "tmp" / "r108-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:60], len(WRAPPED))
AGENT_OUT = Path(sys.argv[sys.argv.index("--agent-out") + 1])
assert AGENT_OUT.exists(), "the path of the reader agent's output file is required (--agent-out)"
lock_dt = datetime(*map(int, LOCKFULL.group(1).split("-")), *map(int, LOCKFULL.group(2).split(":")))
AGENT_AGE = c.fact(agent_age=int((AGENT_OUT.stat().st_mtime - lock_dt.timestamp()) // 60))["agent_age"]
assert 0 < AGENT_AGE <= 30, AGENT_AGE

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [107, 105, 2, 27, 0, 8], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("13", "14", "115"), sched and sched.groups()
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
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
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32, counters=values, lines=len(WRAPPED), ordinal="hai mươi",
           lich_wrong=105, lich_right=106, blocker_cells=4, blocker_cols=5, blocker_section=11, floor_run=106, template_sections=5)
assert words(RUN) == "một trăm tám" and words(values[1] + 1) == "một trăm sáu" and words(values[3] + TALLY_DELTA) == "hai mươi bảy"

# --- the open record error of run 107, and the facts behind the reader's findings ------------------------------------------
LICH_WRONG = "`active` ở đầu lượt 105 và lượt 107 (lượt 107 mở lúc "
assert lich.count(LICH_WRONG) == 1, "the open error of run 107 must be in «Lịch» exactly once"
# the wrong number is the run before the previous one, the right one the previous run (the run that wrote the clause for itself)
assert (re.search(r"ở đầu lượt (\d+) và lượt (\d+) \(lượt (\d+) mở lúc ", LICH_WRONG).groups() == (str(N["lich_wrong"]), str(N["prev"]), str(N["prev"]))
        and N["lich_right"] == N["prev"] - 1), LICH_WRONG
BLK = [r for r in c.rows if r.startswith("| Một dòng của ma trận còn phần chưa có phép thử")]
assert len(BLK) == 1 and BLK[0].count(" | ") == N["blocker_cells"] - 1, (len(BLK), BLK and BLK[0].count(" | "))
BLOCK_HEAD = c.rows[c._line("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |")]
assert BLOCK_HEAD.count(" | ") == N["blocker_cols"] - 1
# the section of that table is read from the headings above it; the short row is its second data row
assert [int(re.match(r"## (\d+)\.", r).group(1)) for r in c.rows[:c.rows.index(BLOCK_HEAD)] if re.match(r"## \d+\.", r)][-1] == N["blocker_section"], N["blocker_section"]
assert c.rows[c.rows.index(BLOCK_HEAD) + 3] == BLK[0], c.rows[c.rows.index(BLOCK_HEAD) + 3][:80]
FLOOR_HEAD = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", c.rows[c._line("| Sàn test |")])
assert FLOOR_HEAD and FLOOR_HEAD.group(3) == FLOOR_TREE, FLOOR_HEAD and FLOOR_HEAD.groups()
FLOOR = c.fact(floor=[int(x) for x in FLOOR_HEAD.group(4, 5, 6, 7)])["floor"]
# the reader doubted the minute in the «Fingerprint runtime» row: the registry file carries the time it was written, and the journal
# row of the run that appended the fingerprint (found by the fingerprint in «Kế tiếp») shows that minute inside that run
REG_STAMP = datetime.fromtimestamp((repo / "migrations" / "registry-runtime.lock.json").stat().st_mtime)
FP_RUN = re.search(r"Lượt (\d+) \((\d\d:\d\d)\): sửa gốc thứ tự lịch sử duyệt của AD-54 \(`[0-9a-f]{7}`\): .*?fingerprint `([0-9a-f]{12})`", c.rows[c._line("| Kế tiếp |")])
assert FP_RUN and FP_RUN.group(3) == FPN["fingerprints"][0], FP_RUN and FP_RUN.groups()
FP_J = [r for r in (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
        if r.startswith(f"| {REG_STAMP:%Y-%m-%d}, ") and f" đến {FP_RUN.group(2)} | AD-54 |" in r[:60]]
assert len(FP_J) == 1, len(FP_J)
RG = c.fact(registry_written=REG_STAMP.strftime("%H:%M:%S"), fp_run=int(FP_RUN.group(1)), fp_run_start=re.match(r"\| \d{4}-\d\d-\d\d, (\d\d:\d\d) đến ", FP_J[0]).group(1),
            fp_run_end=FP_RUN.group(2), fp_day=f"{REG_STAMP:%d/%m/%Y}")
assert RG["fp_run_start"] < RG["registry_written"][:5] < RG["fp_run_end"] and RG["fp_day"] == DAY, RG
# the reader read «ghi ở lượt 03:10» as the label of another run: «ghi ở lượt» with a time is the wording of many rows of the ledger
# (it names the time of writing inside a run); this run does not change it and says so in the checkpoint
FP_TEXT = f"fingerprint mới nhất `{FPN['fingerprints'][0]}` ghi ở lượt {RG['registry_written'][:5]} ngày {RG['fp_day']}"
assert c.rows[c._line("| Fingerprint runtime |")].count(FP_TEXT) == 1, c.rows[c._line("| Fingerprint runtime |")].count(FP_TEXT)
FP_CONV = c.fact(rows_with_convention=len([r for r in c.rows if "ghi ở lượt" in r]), uses_in_ledger=sum(r.count("ghi ở lượt") for r in c.rows),
                 uses_timed=sum(len(re.findall(r"ghi ở lượt \d\d:\d\d", r)) for r in c.rows))
assert FP_CONV["rows_with_convention"] == 8 and FP_CONV["uses_in_ledger"] == 25 and FP_CONV["uses_timed"] == 24, FP_CONV  # one use names a run number

# --- section 8: fields 10, 11, 14 and 15 of the AD-60 sheet grow --------------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {AT} ngày {DAY} (`{CODE}`): tài liệu module `{DOC}` cho `AD-09` và `{ITEM}` theo {N['template_sections']} mục của `{TEMPLATE}` (hành trình và trạng thái; lưu trữ và nâng cấp; API, giao diện và ma trận quyền; mô hình đe dọa và ranh giới vận hành; nghiệm thu và bằng chứng), nêu đúng mức: `AD-09` đóng ở mức L3 trong lab, `{ITEM}` chưa đóng. "
        f"Chưa làm: mã của lối rút lại một kết quả đã khai và nút «Rút lại» của trang, dòng MKT-14 ở hai tệp trạng thái và đóng L3.")
c.brief(HEADING, "11. Test requirements",
        f"Lượt {RUN}: không chạy test (không đổi mã, không đổi phép thử; cây mã bằng cây của sàn `{FLOOR_TREE}`). Kiểm tài liệu bằng script (`$W/tmp/r108_doccheck.py`): {DN['names_ok']}/{DN['names_total']} tên trong tài liệu có trong mã, {DN['statements_ok']} khẳng định kiểm bằng lệnh đạt, {DN['statements_failed']} lỗi; "
        f"hai bản kiểm trước đó bắt lỗi của bản nháp ({D1['draft1'][0]}/{D1['draft1'][1]} tên, {D1['draft1'][2]} khẳng định sai; rồi {D1['draft2'][0]}/{D1['draft2'][1]} tên); `doc_shape_check.py` đạt trên tệp mới.")
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `{DOC}` (`{CODE}`); `$W/evidence/AD-60/doccheck-108.txt` (tên và khẳng định đối chiếu với mã), `inventory-108.txt`, `routes-108.txt`, `facts-108.txt`, `roles-108.txt` (số liệu lấy từ mã, sổ và bằng chứng); bản đọc trọn sổ ở `$W/evidence/AD-60/agent-108-read.txt`; `$W/logs/AD-60o-*` (không kể tệp chứa token).")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: tài liệu module ở `{CODE}`; lỗi ghi sổ của lượt {N['prev']} ở dòng «Lịch» đã sửa ({N['lich_wrong']} thành {N['lich_right']}). Lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và viết mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8) rồi nút «Rút lại» của trang, thêm bước vào hành trình đo lường; sau đó cập nhật dòng MKT-14 và đóng ở mức L3 trong lab. "
        f"Giới hạn mang theo không đổi: trang chưa rút lại được kết quả đã khai; chưa có API liệt kê nhân viên của tenant cho editor.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= 700 and GROWN["11"] <= 500 and max(GROWN.values()) <= 900, GROWN
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("10", "11", "14", "15")), GROWN

# --- archive: the journal row and one measurement -----------------------------------------------------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Tài liệu module `{DOC}` cho `AD-09` và `{ITEM}` (`{CODE}`, {DOC_LINES} dòng, {N['template_sections']} mục của `{TEMPLATE}`): hành trình và trạng thái của brief, ứng viên, bản thảo, dòng thỏa thuận, việc của sự kiện và kết quả đo; dòng migration, quyền của vai ứng dụng, {K['policies']} chính sách dòng và {K['triggers']} trigger; {K['routes_brief']} route của brief và {K['routes_execution']} route của pha thực thi với ma trận quyền; mô hình đe dọa, ranh giới còn mở và câu hỏi chờ chủ dự án; bằng chứng ({K['tests']} hàm phép thử API, {K['journeys']} hành trình Chromium). "
    f"Mức ghi đúng: `AD-09` đóng ở mức L3 trong lab, `{ITEM}` chưa đóng (lượt đóng chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ). Mọi tên lấy từ mã bằng script rồi đối chiếu lại trước khi commit: {DN['names_ok']}/{DN['names_total']} tên, {DN['statements_ok']} khẳng định kiểm bằng lệnh đạt; hai lỗi của bản nháp bị bắt (đường dẫn phần thực thi được khai báo tương đối với tiền tố và mở bằng đoạn tham số của brief; khoảng thời gian các bước phải lấy của đúng lần chạy được trích). "
    f"Sửa lỗi ghi sổ của lượt {N['prev']} ở dòng «Lịch» ({N['lich_wrong']} thành {N['lich_right']}: spot check của lượt đó đã báo). Không đổi mã, không chạy test, không gọi mô hình; bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`). "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời khi khóa mới {AGENT_AGE} phút; phiên đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']} và đọc từng dòng mình sửa; ba nhận xét của bản đọc kiểm bằng lệnh: một đúng (dòng «Lịch»), một không giữ (bản đọc cho rằng phút ghi fingerprint sai: giờ sửa của tệp registry của khóa runtime là {RG['registry_written']}, trong lượt {RG['fp_run']} giữ khóa {RG['fp_run_start']} đến {RG['fp_run_end']}; «ghi ở lượt» kèm giờ ở dòng «Fingerprint runtime» và {FP_CONV['rows_with_convention'] - 1} dòng sổ khác ({FP_CONV['uses_timed']} chỗ) nghĩa là giờ ghi trong lượt, không phải nhãn lượt: cách ghi chưa đổi, ghi ở checkpoint để chủ dự án hoặc lần rà 32 quyết), một ghi lại chưa sửa (dòng thứ hai của bảng blocker ở mục {N['blocker_section']} có {N['blocker_cells']} ô cho {N['blocker_cols']} cột: không rõ ô nào thiếu, để chủ dự án hoặc lần rà 32 quyết). "
    f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp, mở {GAP} phút sau khi lượt {N['prev']} nhả khóa. "
    f"| `{CODE}` (tài liệu) và commit sổ của lượt này | không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`: {FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} subtest, đo ở lượt {N['floor_run']}); `$W/evidence/AD-60/doccheck-108.txt`; `$W/logs/AD-60o-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: mã của lối rút lại (migration v7) và nút «Rút lại» |")
c.measure(
    f"| Tài liệu module `{DOC}`, cây `{CODE}`, lượt {AT} ngày {DAY}; kiểm bằng `$W/tmp/r108_doccheck.py` | {DOC_LINES} dòng, {N['template_sections']} mục; {DN['names_ok']}/{DN['names_total']} tên trong tài liệu có trong mã (đường dẫn đọc từ decorator, bảng, chính sách, trigger từ migration, hàm phép thử từ tệp); "
    f"{DN['statements_ok']} khẳng định kiểm bằng lệnh đạt, {DN['statements_failed']} lỗi: {K['routes_brief']} route của brief, {K['routes_execution']} route của pha thực thi, {K['rls']} bảng bật RLS, {K['policies']} chính sách dòng, {K['triggers']} trigger, {K['tests']} hàm phép thử API, {K['journeys']} hành trình Chromium; `doc_shape_check.py` đạt trên tệp mới |")

# --- the ledger: counters, schedule (with the repair), item row, previous run, current work, next work, checkpoint ------------------
c.counters(*NEW_COUNTERS, review_note)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt 105 và lượt 107 \(lượt 107 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 106 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười chín liên tiếp", lich)
assert ACTIVE, lich[-900:]
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), (TOTALS and TOTALS.groups(), words(values[1]))
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        # the previous run is values[0]: the same clause of run 107 took values[0] - 1 and wrote 105 for 106 (repaired by this run)
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
NEW_LICH = c.rows[c._line("| Lịch |")]
# the whole clause is compared after the swap, not only the replaced token
assert (f"`active` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp" in NEW_LICH
        and "ở đầu lượt 105 và lượt 107" not in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH and f"{words(RUN).capitalize()} lượt định kỳ có khóa" in NEW_LICH), NEW_LICH[-520:]
TAIL60 = "; còn mã lối rút lại và nút «Rút lại», tài liệu và đóng L3 | IN_PROGRESS |"
row60 = c.rows[c._line(f"| {ITEM} |")]
assert row60.endswith("năm hành trình Chromium 5 đạt)" + TAIL60), row60[-200:]
c.swap(f"| {ITEM} |", "năm hành trình Chromium 5 đạt)" + TAIL60,
       f"năm hành trình Chromium 5 đạt); tài liệu module `{DOC}` ở `{CODE}` (lượt {AT} ngày {DAY}: {DN['names_ok']}/{DN['names_total']} tên đối chiếu với mã bằng script, ghi cho cả `AD-09` và `AD-60`); còn mã lối rút lại và nút «Rút lại», dòng MKT-14 và đóng L3 | IN_PROGRESS |")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Tài liệu module `{DOC}` cho `AD-09` và `{ITEM}` ở `{CODE}` ({DOC_LINES} dòng, {N['template_sections']} mục của `{TEMPLATE}`): mức ghi đúng (`AD-09` đóng ở mức L3 trong lab, `{ITEM}` chưa đóng), ranh giới còn mở và câu hỏi chờ chủ dự án. "
    f"Mọi tên đối chiếu với mã bằng script trước khi commit ({DN['names_ok']}/{DN['names_total']} tên, {DN['statements_ok']} khẳng định đạt); hai lỗi của bản nháp bị bắt. Sửa lỗi ghi sổ của lượt {N['prev']} ở dòng «Lịch» ({N['lich_wrong']} thành {N['lich_right']}). "
    f"Không đổi mã, không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`). Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời khi khóa mới {AGENT_AGE} phút; ba nhận xét của bản đọc kiểm bằng lệnh: một đúng («Lịch»: đã sửa), một không giữ (giờ ghi fingerprint đúng là giờ sửa của tệp registry, trong lượt {RG['fp_run']}; cách ghi «ghi ở lượt» dễ đọc lẫn, ghi ở checkpoint), một ghi lại chưa sửa (một dòng của bảng blocker ở mục {N['blocker_section']} thiếu một ô). Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
c.swap(HD, f"còn mã của lối rút lại, nút «Rút lại» của trang, tài liệu `{DOC}` và đóng ở mức L3 trong lab. Quyết định thiết kế",
       f"tài liệu module `{DOC}` ở `{CODE}` từ lượt {AT} ngày {DAY}; còn mã của lối rút lại, nút «Rút lại» của trang và đóng ở mức L3 trong lab. Quyết định thiết kế")
c.swap(HD, f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và viết tài liệu module `{DOC}` cho năm phần đã có (review 8 lần thứ 13 đã viết ở lượt {N['prev']}); câu hỏi số khai sai",
       f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-60` và viết mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8 của phiếu) rồi nút «Rút lại» của trang, thêm bước vào hành trình đo lường; câu hỏi số khai sai")
c.swap(HD, "lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence) cùng nút «Rút lại» của trang `#/influence` (quyết định của lượt 100; thứ tự của review 8 lần thứ 12); rồi đóng AD-60 ở mức L3 trong lab. `AD-35`",
       "lượt kế nữa: cập nhật dòng MKT-14 ở hai tệp trạng thái rồi đóng AD-60 ở mức L3 trong lab (quyết định của lượt 100; thứ tự của review 8 lần thứ 12). `AD-35`")
vk = c.rows[c._line(VK)]
trust_text(vk)
c.swap(VK, f"Việc kế: lượt {RUN} lấy khóa bằng mã `AD-60` và viết tài liệu module `{DOC}` cho năm phần đã có (review 8 lần thứ 13 đã viết ở lượt {N['prev']}; mã của năm phần:",
       f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-60` và viết mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8 của phiếu) cùng nút «Rút lại» của trang (tài liệu module ở `{CODE}`; mã của năm phần:")
c.swap(VK, "lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence) cùng nút «Rút lại» của trang; sau đó đóng `AD-60` ở mức L3 trong lab",
       "sau đó cập nhật dòng MKT-14 và đóng `AD-60` ở mức L3 trong lab")
MODEL_OLD = "`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 ("
assert vk.count(MODEL_OLD) == 1, vk.count(MODEL_OLD)
c.swap(VK, MODEL_OLD, f"`$W/tmp/r108.py` cho lượt viết tài liệu module của một hạng mục đã mở kèm sửa một dòng sổ, " + MODEL_OLD)
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): tài liệu module `{DOC}` của `AD-09` và `AD-60` (`{CODE}`; {DN['names_ok']}/{DN['names_total']} tên đối chiếu với mã bằng script), sửa «Lịch» của lượt {N['prev']} ({N['lich_wrong']} thành {N['lich_right']}), không đổi mã, không chạy test")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (f"Việc ưu tiên: lượt {RUN} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;",
         f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `{DOC}` ở `{CODE}`;"),
        (f") và viết tài liệu module `{DOC}` theo `{TEMPLATE}` cho năm phần đã có (review 8 lần thứ 13 đã viết ở lượt {N['prev']}; mẫu: `$W/tmp/r91.py` cho lượt chỉ có tài liệu, `$W/tmp/r107.py` cho lượt chỉ có review 8, `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục); lượt sau nữa: mã của lối rút lại một kết quả đã khai (migration v7 của dòng influence) và nút «Rút lại» của trang `#/influence` (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; mẫu: `$W/tmp/r97.py`",
         f") và viết mã của lối rút lại một kết quả đã khai (migration v7 của dòng influence) rồi nút «Rút lại» của trang `#/influence` và bước mới trong hành trình đo lường (quyết định của lượt 100 và của lượt 106 ở lưu trữ phần B; tài liệu module viết ở lượt {RUN}: mẫu `$W/tmp/r91.py` cho lượt chỉ có tài liệu, `$W/tmp/r107.py` cho lượt chỉ có review 8, `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục; mẫu: `$W/tmp/r97.py`"),
        # the committed clause misspells the status («withdrawned», written by run 106); the anchor follows the file and the new text spells it as the code does
        ("(3) sau tài liệu: mã của lối rút lại một kết quả đã khai (migration v7 của dòng influence: `withdrawned` trong hai CHECK, một chuyển trạng thái declared → withdrawn của nhân viên có lý do, route `PUT …/outcomes/<id>/withdraw`, phép thử SQLite và lab, đột biến trên lab, fingerprint mới) rồi nút «Rút lại» của trang và bước mới trong hành trình đo lường; sau đó cập nhật dòng MKT-14 và đóng",
         "(3) sau mã của lối rút lại (chi tiết ở trường 8 của phiếu: `withdrawn` trong hai CHECK, một chuyển trạng thái declared → withdrawn của nhân viên có lý do, route `PUT …/outcomes/<id>/withdraw`, phép thử SQLite và lab, đột biến trên lab, fingerprint mới): cập nhật dòng MKT-14 và đóng"),
        ("Bắt đầu bằng: phiếu `AD-60` ở mục 8, `docs/PR16-ONBOARDING.md` (cấu trúc tài liệu module), `$W/tmp/r91.py` (lượt chỉ có tài liệu), quyết định thiết kế ở lưu trữ phần B, ",
         f"Bắt đầu bằng: phiếu `AD-60` ở mục 8 (trường 8: yêu cầu của lối rút lại), quyết định thiết kế ở lưu trữ phần B, `{DOC}`, "),
        (f"`active` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}"),
        # two findings of the full read of run 108 that this run leaves open go to the list the owner or the next 32-run review decides
        ("trong khi chưa đẩy lên GitHub cho tới khi chủ dự án yêu cầu. Sau `AD-60`:",
         f"trong khi chưa đẩy lên GitHub cho tới khi chủ dự án yêu cầu; dòng thứ hai của bảng blocker ở mục {N['blocker_section']} có {N['blocker_cells']} ô cho {N['blocker_cols']} cột (không rõ ô nào thiếu; bản đọc trọn sổ của lượt {RUN}); cách ghi «ghi ở lượt» kèm giờ nghĩa là giờ ghi trong lượt, không phải nhãn của một lượt (bản đọc trọn sổ của lượt {RUN} đọc lẫn ở dòng «Fingerprint runtime»), chưa đổi cách ghi. Sau `AD-60`:")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 14) ở đầu lượt {NEXT_REVIEW_RUN}" in c.rows[c._line(CP)]
c.lesson(f"Khi viết tài liệu module, lấy mọi tên từ mã bằng script rồi đối chiếu lại từng tên và từng con số trước khi commit: lượt {RUN} bắt hai lỗi của bản nháp (đường dẫn phần thực thi được khai báo tương đối với tiền tố và mở bằng đoạn tham số của brief, không phải đường dẫn tuyệt đối; khoảng thời gian các bước phải lấy của đúng lần chạy được trích). "
         f"Một nhận xét của bản đọc sổ cũng là một khẳng định cần kiểm bằng lệnh: bản đọc cho rằng phút ghi fingerprint của dòng «Fingerprint runtime» sai; giờ sửa của tệp registry của khóa runtime là {RG['registry_written']}, nằm trong lượt {RG['fp_run']} (giữ khóa {RG['fp_run_start']} đến {RG['fp_run_end']} trên dòng lượt của lưu trữ), nên số giữ nguyên. «Ghi ở lượt» kèm giờ nghĩa là giờ ghi trong lượt ({FP_CONV['uses_timed']} chỗ ở {FP_CONV['rows_with_convention']} dòng sổ; một chỗ khác ghi số lượt), dễ đọc lẫn thành nhãn của một lượt khác: ghi lại ở checkpoint, chưa đổi cách ghi. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "module document only (no code, no test)", "head": H, "calls": CALLS, "app": APPF, "lock": LOCKFULL.group(0), "gap": GAP,
         "prev_release": PREV_RELEASE, "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA, "agent_age": AGENT_AGE, "lines": len(WRAPPED),
         "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "grown": GROWN, "facts": N, "doc": DN | {"lines": DOC_LINES, "headings": HEADINGS, "code": CODE}, "counts": K, "fingerprint": FPN,
         "draft_checks": D1, "next_run": RUN + 1, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32, "registry": RG, "files_since_floor": SINCE_FLOOR, "wording": FP_CONV}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())
