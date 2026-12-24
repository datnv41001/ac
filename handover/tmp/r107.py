"""Run 107 (AD-60n, item AD-60): management review 13 at the head of the run, written from numbers computed by script in this run
(r107_review_facts.py -> review13-facts.json) for the eight lock-holding runs 99..106; the counter «từ review 8» is reset. No code and
no document of the product changes: the tree equals the tree of the floor, so the default suite is not rerun (as run 99 did) and the
floor row keeps its head. The module document moves to run 108. Fields 14 and 15 of the AD-60 sheet, the counters, the schedule,
the «Milestone» row, «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp» and the checkpoint are updated; the archive gains the
review, the journal row and one measurement row; one lesson is added.
Usage: r107.py <repo> <W> [--dry] --agent-out <output file of the reader agent>"""
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git  # noqa: E402

PREFIX, PREV, FLOOR_TREE, ITEM = "AD-60n", "df777db", "0a26104", "AD-60"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r107")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
ROWSTART = r"\| (2026-12-1[45]), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \|"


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


def row_of(day, start, needle=""):
    """The one journal row of archive part A that opens with the given day and start time (and holds the needle, when given)."""
    found = [r for r in c.arows if re.match(rf"^\| {re.escape(day)}, {re.escape(start)} đến \d\d:\d\d$", r.split(" | ")[0]) and needle in r]
    assert len(found) == 1, (day, start, needle, len(found))
    return found[0]


# --- facts: Git, the lock, the model, the automation ------------------------------------------------------------------------------------------
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y"), DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60m-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 90, GAP
# --- the read-only agent -------------------------------------------------------------------------------------------------------------------
WRAPPED = (W / "tmp" / "r107-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
REPORT = (W / "tmp" / "r107-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "## H. NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:60], len(WRAPPED))
AGENT_OUT = Path(sys.argv[sys.argv.index("--agent-out") + 1])
assert AGENT_OUT.exists(), "the path of the reader agent's output file is required (--agent-out)"
lock_dt = datetime(*map(int, LOCKFULL.group(1).split("-")), *map(int, LOCKFULL.group(2).split(":")))
AGENT_AGE = c.fact(agent_age=int((AGENT_OUT.stat().st_mtime - lock_dt.timestamp()) // 60))["agent_age"]
assert 0 < AGENT_AGE <= 30, AGENT_AGE

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [106, 104, 2, 27, 7, 7], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("12", "13", "107"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and (ra32.group(1), ra32.group(2), ra32.group(3), ra32.group(4)) == (sched.group(1), sched.group(2), "ba", "131"), ra32 and ra32.groups()
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
assert RUN == int(sched.group(5)), (RUN, sched.group(5))
FIRST, LAST = RUN - 8, RUN - 1  # the window opens with the run that wrote the previous review
REVIEW_NO, NEXT_REVIEW_NO, NEXT_REVIEW_RUN, NEXT_R32 = int(sched.group(4)), int(sched.group(4)) + 1, RUN + 8, int(ra32.group(4))
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before and all(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d BUSY AD-60$", line) for line in tally_lines[folded_before:]), (len(tally_lines), folded_before)
# The review run itself is not counted as progress since the review it writes (as runs 82, 90 and 99).
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, 0, values[5] + 1]
NEW_NOTE = f"Sau review quản trị lần thứ {REVIEW_NO}; review gần nhất ở đầu lượt {AT} ngày {DAY}"
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))

# --- the facts of the review, measured by script in this run -------------------------------------------------------------------------------
RV = json.loads((EVIDENCE / "review13-facts.json").read_text(encoding="utf-8"))
ROWS = RV["rows"]
assert len(ROWS) == RV["productive_runs"] == 8 and RV["failed_runs"] == 0 and RV["review_number"] == REVIEW_NO, (len(ROWS), RV["productive_runs"], RV["review_number"])
assert ROWS[0]["review"] and not any(r["review"] for r in ROWS[1:]) and all((r["day"], r["start"]) < (ROWS[i + 1]["day"], ROWS[i + 1]["start"]) for i, r in enumerate(ROWS[:-1]))
COUNT = Counter(r["item"] for r in ROWS)
assert sorted(COUNT) == ["AD-54", "AD-60"] and sum(r["minutes"] for r in ROWS) == RV["minutes_total"], COUNT
long_i, short_i = ROWS.index(max(ROWS, key=lambda r: r["minutes"])), ROWS.index(min(ROWS, key=lambda r: r["minutes"]))
assert RV["commits_since"] == sum(RV["commit_kinds"].values()) and RV["rec99"] == "dea3af6" and RV["base"] == "774c4d2", (RV["commits_since"], RV["rec99"], RV["base"])
F0, F1 = RV["floor"]
assert F0 == [1232, 758, 474, 43] and F1 == [1234, 759, 475, 43], (F0, F1)
assert RV["items"][1][0] == 62 and RV["items"][1][1]["DONE"] == DONE and RV["items"][0][1]["DONE"] == DONE - 1, RV["items"]
assert RV["lessons"][1] - RV["lessons"][0] == 8 and RV["model_after_zero"] == RV["model_labels"] == 8, (RV["lessons"], RV["model_after_zero"], RV["model_labels"])
PW = RV["previous_window"]
assert PW["runs"] == 8 and PW["over20"] == 8, PW
run_of = {i: FIRST + i for i in range(len(ROWS))}
PAGE = [(line.split()[0], line) for line in RV["commit_log"] if re.search(r"AD-60 page, part (one|two|three|four|five)", line)]
assert len(PAGE) == 5, [line[:60] for line in RV["commit_log"]]


def page_run(commit):
    return next(run_of[i] for i, r in enumerate(ROWS) if r["commit_cell"].startswith(f"`{commit}`"))


PAGE_RUNS = [page_run(commit) for commit, line in PAGE]
assert len(set(PAGE_RUNS)) == 5 and PAGE_RUNS == sorted(PAGE_RUNS), PAGE_RUNS
FIX_RUN = page_run("6dac3ab")
CLOSE54 = next(run_of[i] for i, r in enumerate(ROWS) if r["result_head"].startswith("Đóng AD-54"))
DECIDE = next(run_of[i] for i, r in enumerate(ROWS) if "Quyết câu hỏi thiết kế" in row_of(r["day"], r["start"]))
assert (FIX_RUN, CLOSE54, DECIDE) == (103, 104, 106), (FIX_RUN, CLOSE54, DECIDE)
row102 = row_of(ROWS[long_i]["day"], ROWS[long_i]["start"], "AD-60")
STALL = re.search(r"bị treo từ (\d\d:\d\d) tới (\d\d:\d\d)", row102)
ROWMIN = re.search(r"giữ khóa (\d+) phút: bị treo", row102)
assert STALL and ROWMIN, row102[:400]
row12 = row_of(ROWS[0]["day"], ROWS[0]["start"], "Review quản trị lần thứ 12")
h12 = next(i for i, r in enumerate(c.arows) if r.startswith(f"**Review quản trị sau tám lượt có tiến triển (lần thứ {int(sched.group(3))}) · viết lúc"))
p2line = next(r for r in c.arows[h12:h12 + 16] if r.startswith("2. **Thời gian"))
P2 = re.search(r"lượt trước lượt này giữ khóa (\d+) phút", p2line)
assert P2 and p2line.startswith(f"2. **Thời gian.** {words(PW['runs'] - 1).capitalize()} lượt trước lượt này giữ khóa"), p2line[:90]
PREV_TEXT = int(P2.group(1))
assert PREV_TEXT == PW["minutes"] - PW["per_run"][0], (PREV_TEXT, PW["minutes"], PW["per_run"][0])
HEAD11 = next(r for r in c.arows if r.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 11) · viết lúc"))
M11 = re.search(r"viết lúc (\d\d):(\d\d) ngày (\d\d)/(\d\d)/(\d{4}) ở đầu lượt (\d+)", HEAD11)
assert M11, HEAD11[:140]
PREV_FIRST = int(M11.group(6))
# the first run of the previous window is the run that wrote review 11: its lock began one row-length before the time of that review
first_clock = datetime(int(M11.group(5)), int(M11.group(4)), int(M11.group(3)), int(PW["first_start"].split()[1][:2]), int(PW["first_start"].split()[1][3:]))
assert PW["first_start"].split()[0] == f"{M11.group(3)}/{M11.group(4)}" and first_clock + timedelta(minutes=PW["per_run"][0]) == datetime(int(M11.group(5)), int(M11.group(4)), int(M11.group(3)), int(M11.group(1)), int(M11.group(2))), (PW["first_start"], M11.groups())
PREV_LAST = PREV_FIRST + PW["runs"] - 1
assert PREV_FIRST == FIRST - PW["runs"] - PW["failed_inside"] and PREV_LAST == FIRST - 2, (PREV_FIRST, PREV_LAST)
PREV_DAY = c.fact(prev_day=f"{ROWS[0]['day'][8:]}/{ROWS[0]['day'][5:7]}/{ROWS[0]['day'][:4]}")["prev_day"]
assert PREV_DAY == f"{M11.group(3)}/{M11.group(4)}/{M11.group(5)}", PREV_DAY
LW = RV["log_word_totals"]
OTHER_JOURNEYS = sum(v.get("journey", 0) for k, v in RV["log_words"].items() if not k.startswith("AD-60"))
assert OTHER_JOURNEYS == 0 and LW["journey"] == sum(v.get("journey", 0) for v in RV["log_words"].values()), (OTHER_JOURNEYS, LW["journey"])
SHARED = [f for f in git(repo, "diff", "--name-only", f"{RV['base']}..HEAD", "--", "app/static").split("\n") if f and "influence" not in f]
CAPS = RV["caps"]
assert all(x["field10"] <= 700 and x["field11"] <= 500 for x in CAPS), CAPS
SH = RV["sheet_AD60"]
# the two mutation figures of part two are dated in the ledger itself: read the run numbers next to them (checked by command)
M94 = re.search(r"lượt (\d+): mã phần hai \([^()]*?4/6 đột biến, `08940d2`", c.rows[c._line(f"| {ITEM} |")])
M95 = re.search(r"6/6 đột biến; phép thử chèn đối thủ assert câu chữ từ lượt (\d+)", c.rows[c._line("| Hạng mục đang làm |")])
assert M94 and M95, (bool(M94), bool(M95))
assert "tác tử chỉ đọc đọc sổ ở nền" in c.rows[c._line("| Quy tắc hai giờ của khóa")] and sum("Xong thì chuyển sang AD-36" in r for r in c.rows if r.startswith("| 15. Stop, rollback, handoff |")) == 1
assert c.rows[c._line("| AD-36 |")].rstrip().endswith("| DONE |")
N = c.fact(run=RUN, prev=values[0], next_run=RUN + 1, review_no=REVIEW_NO, prev_review_no=int(sched.group(3)), next_review_no=NEXT_REVIEW_NO,
           next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32, since8=values[4], counters=values, lines=len(WRAPPED), ordinal="mười chín", ra32_run=FIRST,
           field10=700, field11=500, prev_first=PREV_FIRST, prev_last=PREV_LAST)
assert words(RUN) == "một trăm bảy" and words(values[1] + 1) == "một trăm lăm"
V = c.fact(
    total=RV["minutes_total"], hours=f"{RV['minutes_total'] / 60:.1f}".replace(".", ","), mean=RV["mean"], mean_wo=RV["mean_without_longest"],
    longest=RV["minutes_longest"], longest_run=run_of[long_i], shortest=RV["minutes_shortest"], shortest_run=run_of[short_i],
    over20=RV["over20"], over30=RV["over30"], over60=RV["over60"], t20=20, t30=30, t60=60, zero=0, first=FIRST, last=LAST, base_run=FIRST - 1,
    n60=COUNT["AD-60"], n54=COUNT["AD-54"], page_runs_n=len(PAGE_RUNS), fix54=FIX_RUN, close54=CLOSE54, decide=DECIDE,
    commits=RV["commits_since"], kinds=RV["commit_kinds"], added=RV["lines_by_area"], ledger=RV["ledger_chars"], archive=RV["archive_chars"],
    ledger_grown=RV["ledger_chars"][1] - RV["ledger_chars"][0], archive_grown=RV["archive_chars"][1] - RV["archive_chars"][0],
    lessons=RV["lessons"], floor=RV["floor"], grow=[F1[1] - F0[1], F1[2] - F0[2]], items=RV["items"],
    caps_max=[max(x["field10"] for x in CAPS), max(x["field11"] for x in CAPS)], caps_n=len(CAPS), logs=RV["log_files"], journeys=LW["journey"], dry=LW["dry"],
    scripts=RV["new_scripts"], scripts_min=min(RV["scripts_per_run"].values()), scripts_max=max(RV["scripts_per_run"].values()), scripts_mean=round(RV["new_scripts"] / 8),
    previous=PW["minutes"], prev_mean=PW["mean"], prev_over60=PW["over60"], gap_min=min(RV["gaps_minutes"]), gap_max=max(RV["gaps_minutes"]),
    stall_from=STALL.group(1), stall_to=STALL.group(2), stall_row=int(ROWMIN.group(1)), model_zero=RV["model_after_zero"], charter=[49, 24], line_cap=60, pg_run=73,
    skip_pct=round(F1[2] * 100 / F1[0]), sheet_sum=sum(SH["head"].values()), field10=SH["head"]["10"], field11=SH["head"]["11"], mut_all=6, mut_part=4, mut94=int(M94.group(1)), mut_run=int(M95.group(1)),
    shared=len(SHARED), shared_names=SHARED,
)
assert (V["previous"], N["prev_first"], V["longest_run"], V["shortest_run"], V["journeys"], V["scripts"]) == (513, 90, 102, 104, 35, 176), (
    V["previous"], N["prev_first"], V["longest_run"], V["shortest_run"], V["journeys"], V["scripts"])
PARTS = {"one": "một", "two": "hai", "three": "ba", "four": "bốn", "five": "năm"}
PARTS_TEXT = [f"phần {PARTS[re.search(r'part (\w+)', line).group(1)]} ở `{commit}` (lượt {page_run(commit)})" for commit, line in PAGE]
PART_TEXT = ", ".join(PARTS_TEXT[:-1]) + " và " + PARTS_TEXT[-1]
JT = [f"{RV['log_words'][label]['journey']} ở lượt {run}" for run, label in zip(PAGE_RUNS, ("AD-60i", "AD-60j", "AD-60k", "AD-60l", "AD-60m"))]
assert [RV["log_words"][label]["journey"] for label in ("AD-60i", "AD-60j", "AD-60k", "AD-60l", "AD-60m")] == [11, 7, 6, 5, 6], JT
HEAD_SAN = c.rows[c._line("| Sàn test |")]
trust_text(HEAD_SAN)
FLOOR_HEAD = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", HEAD_SAN)
assert FLOOR_HEAD and [int(x) for x in FLOOR_HEAD.group(4, 5, 6, 7)] == F1 and FLOOR_HEAD.group(3) == FLOOR_TREE, FLOOR_HEAD and FLOOR_HEAD.groups()
SHARED_TEXT = (f"còn {V['shared']} tệp `app/static` chung đã đổi ({', '.join(f'`{name}`' for name in V['shared_names'])})" if SHARED
               else "không tệp `app/static` chung nào đổi trong cửa sổ")

# --- the review (archive part A, above review 12) ------------------------------------------------------------------------------------------
K, A, F0V, F1V = V["kinds"], V["added"], V["floor"][0], V["floor"][1]
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {REVIEW_NO}) · viết lúc {AT} ngày {DAY} ở đầu lượt {RUN} · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    f"Phạm vi: tám lượt định kỳ có khóa, từ lượt {V['first']} (lượt viết review lần thứ {N['prev_review_no']} và lần rà 32 lần thứ ba, mở lúc {ROWS[0]['start']} ngày {PREV_DAY}) đến lượt {V['last']} (mở lúc {ROWS[-1]['start']} ngày {DAY}); "
    f"không lượt nào thất bại hay không có khóa ở giữa; hạng mục của tám dòng: AD-60: {V['n60']}; AD-54: {V['n54']}. "
    f"Quy tắc là tám lượt có tiến triển sau một lần review, tính theo phép tính của dòng «Lịch» (lượt viết review cộng tám); lần này đúng hẹn. "
    f"Số lấy bằng script từ bảng lượt của phần A, từ Git (từ `{RV['base']}`, commit ghi sổ của lượt {V['base_run']}, đến HEAD trước lượt này) và từ tệp của sổ tại hai commit: `$W/tmp/r107_review_facts.py`, kết quả ở `$W/evidence/AD-60/review13-facts.json`. "
    f"Số của cửa sổ trước (review lần thứ {N['prev_review_no']}) tính lại bằng cùng script: khớp với con số review đó đã ghi. "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({N['lines']} dòng bọc); phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']} và đọc từng dòng mình sửa; tác tử trả lời khi khóa mới {AGENT_AGE} phút.",
    f"1. **Giá trị đã tạo.** (a) AD-54 đóng ở mức L3 trong lab sau {V['n54']} lượt của cửa sổ: sửa gốc thứ tự lịch sử duyệt khi đồng hồ thô (`6dac3ab`, lượt {V['fix54']}) rồi đóng bằng kiểm chứng ở lượt {V['close54']}. "
    f"(b) AD-60 có trang `#/influence` của đủ năm phần, mỗi phần một lượt và một hành trình Chromium ({PART_TEXT}), và một quyết định thiết kế ở lượt {V['decide']}: một kết quả đã khai mà số bị sai thì rút lại rồi khai lại. "
    f"(c) Bộ mặc định từ {F0V[0]} phép thử thu thập ({F0V[1]} đạt, {F0V[2]} bỏ qua, {F0V[3]} subtest) ở commit ghi sổ của lượt {V['base_run']} lên {F1V[0]} ({F1V[1]} đạt, {F1V[2]} bỏ qua, {F1V[3]} subtest) ở sàn của lượt {N['prev']}: thêm {V['grow'][0]} đạt và {V['grow'][1]} bỏ qua, không phép thử nào khác đổi trạng thái. "
    f"(d) Hạng mục giữ {V['items'][1][0]}, đã đóng từ {V['items'][0][1]['DONE']} lên {V['items'][1][1]['DONE']}; bài học từ {V['lessons'][0]} lên {V['lessons'][1]}. (e) Chưa có người dùng thật nào được hỏi hay hưởng lợi; giá trị tới nay là khả năng kiểm trong lab.",
    f"2. **Thời gian.** Tám lượt giữ khóa {V['total']} phút ({V['hours']} giờ): trung bình {V['mean']}, dài nhất {V['longest']} (lượt {V['longest_run']}, giao diện phần ba của AD-60: phiên bị treo từ {V['stall_from']} tới {V['stall_to']} rồi chốt ngắn; dòng của lượt ghi {V['stall_row']} phút), "
    f"ngắn nhất {V['shortest']} (lượt {V['shortest_run']}, đóng AD-54); {V['over20']} lượt trên {V['t20']} phút, {V['over30']} trên {V['t30']}, {V['over60']} quá {V['t60']}. Bỏ lượt treo, bảy lượt còn lại trung bình {V['mean_wo']} phút. "
    f"Cửa sổ trước dùng {V['previous']} phút cho tám lượt (lượt {N['prev_first']} đến {N['prev_last']}): trung bình {V['prev_mean']}, {V['prev_over60']} lượt quá {V['t60']}. Khoảng trống giữa các lượt từ {V['gap_min']} tới {V['gap_max']} phút. "
    f"Tám lượt không gọi mô hình (tệp đo của cả {V['model_zero']} lượt ghi {V['zero']}).",
    f"3. **Vấn đề lặp lại.** (a) Lượt giữ khóa bị treo lại một lần nữa sau lượt {V['base_run']}: lượt {V['longest_run']} giữ {V['longest']} phút, cây sạch suốt và không thao tác ghi dở. "
    f"(b) Hành trình Chromium của mỗi phần trang cần nhiều lần chạy trước commit: {V['journeys']} tệp lượt chạy hành trình trong cửa sổ ({', '.join(JT)}), nhiều nhất ở phần một và ít hơn ở các phần sau. "
    f"(c) Dòng cũ của sổ dồn lại giữa hai lần review; bản đọc trọn của lượt này chỉ ra, và lượt này kiểm lại bằng lệnh: số đột biến của phần hai AD-60 là {V['mut_part']}/{V['mut_all']} ở lượt {V['mut94']} (mục 7 và trường 11) và {V['mut_all']}/{V['mut_all']} từ lượt {V['mut_run']} (trường 10: hai nhánh `IntegrityError` đã assert câu chữ), còn dòng «Hạng mục đang làm» ghi {V['mut_all']}/{V['mut_all']} ngay cạnh commit của lượt {V['mut94']} nên dễ đọc thành số của lượt đó; "
    f"câu hỏi «chưa có đường sửa một số khai đã ghi» còn nằm trong các dòng «Bàn giao» cũ của trường 15 dù đã quyết ở lượt {V['decide']}; phiếu AD-35 còn ghi bàn giao sang AD-36 (đã đóng). "
    f"Chỗ «đọc đọc» ở dòng rủi ro «Quy tắc hai giờ của khóa» không phải lỗi lặp chữ: là «tác tử chỉ đọc» và «đọc sổ» đứng cạnh nhau. Các câu còn lại ghi ở review lần thứ {N['prev_review_no']} (AD-52, AD-29, ô lỗi thời ở mục 10) không đổi và vẫn chờ chủ dự án. "
    f"(d) Tự gây trong lượt này, bắt được trước khi dùng số: script lấy số liệu chọn commit ghi sổ của lượt {V['first']} bằng một chuỗi số lượt nên bắt nhầm commit của lượt {V['base_run']} (chủ đề của nó nhắc lượt sau); sửa trong lượt, rồi mới lấy số.",
    f"4. **Quá phức tạp.** Có, ở ghi chép và ở số công cụ trợ giúp. Sổ từ {V['ledger'][0]} lên {V['ledger'][1]} ký tự (thêm {V['ledger_grown']}), lưu trữ từ {V['archive'][0]} lên {V['archive'][1]} (thêm {V['archive_grown']}) trong tám lượt; "
    f"phiếu của AD-60 khi đang làm dài {V['sheet_sum']} ký tự (trường tiêu chí {V['field10']}, trường phép thử {V['field11']}). "
    f"Thước của review lần thứ {N['prev_review_no']} ({N['field10']} ký tự ở trường 10, {N['field11']} ở trường 11 mỗi lượt) đo lại bằng script trên {V['caps_n']} commit ghi sổ có đổi phiếu AD-60: trường 10 lớn nhất {V['caps_max'][0]} ký tự, trường 11 lớn nhất {V['caps_max'][1]} (trong giới hạn). "
    f"Mã sản phẩm trong {V['commits']} commit: thêm {A['app/+']} dòng dưới `app/`, {A['migrations/+']} dưới `migrations/`, {A['tests/+']} dưới `tests/`, {A['docs/+']} dưới `docs/`; {K['code']} commit chạm `app/` hoặc `migrations/`, {K['docs']} chỉ tài liệu ghi chép. "
    f"{V['scripts']} script trợ giúp mới trong tám lượt (từ {V['scripts_min']} đến {V['scripts_max']} mỗi lượt, trung bình {V['scripts_mean']}): phần lớn là script chốt và script vá của từng lượt, dùng một lần; {V['dry']} lần chạy thử của các script chốt.",
    f"5. **Đào sâu một trường hợp.** Có, một phần. AD-60 đi từ «năm phần có mã, chưa có trang» ở review lần thứ {N['prev_review_no']} tới trang của đủ năm phần trong {V['page_runs_n']} lượt của cửa sổ; mỗi phần có một hành trình Chromium đỏ trên trang cũ rồi xanh trên trang mới. "
    f"Lỗi thật lộ ra ở bước sau của cùng hạng mục lần nữa: thứ tự lịch sử duyệt khi đồng hồ thô của AD-54 lộ ra ở bộ mặc định của lượt {V['fix54'] - 1} (mã của hạng mục khác), sửa gốc ở lượt {V['fix54']} rồi đóng ở lượt {V['close54']}. Lượt này không đào sâu thêm: chỉ viết review.",
    f"6. **Chức năng quan trọng đang bị bỏ.** Không đổi so với review lần thứ {N['prev_review_no']}: (a) năng lực AI: {V['zero']} lượt gọi mô hình; đề xuất G-10 chờ chủ dự án; (b) vòng khách duyệt bản bàn giao (AD-42) và vòng đời run sau khi chia sẻ (AD-39); "
    f"(c) ma trận {V['charter'][0]} module × tín hiệu nghiệm thu và {V['charter'][1]} workflow × phép kiểm (AD-10 đến AD-13); (d) nhu cầu thị trường: chưa có bằng chứng nào (AD-20 chưa có phiếu; đề xuất G-8 chờ); (e) hai lỗi thật đang mở: AD-53 (cần Linux) và AD-44 (ba phép thử của bản lịch sử). "
    f"(f) Còn nợ của AD-60: tài liệu module `docs/INFLUENCE-OPERATIONS.md`, mã của lối rút lại một kết quả đã khai và nút «Rút lại», đóng ở mức L3 trong lab. "
    f"(g) Nợ kiểm: bộ PostgreSQL đầy đủ chưa chạy lại từ lượt {V['pg_run']}; trong cửa sổ chỉ hành trình của AD-60 được chạy lại ({V['journeys']} tệp lượt chạy hành trình, tất cả của AD-60; {SHARED_TEXT}): xếp cả hai ở lượt đóng `AD-60`.",
    f"7. **Test chỉ chứng minh fixture.** Mọi bằng chứng dùng tài khoản và dữ liệu tổng hợp trong lab. Đường dương của trang `#/influence` chỉ được cho thấy bởi hành trình Chromium ({V['journeys']} lần chạy trong cửa sổ), không thuộc bộ mặc định và không có CI. "
    f"Trên SQLite {V['skip_pct']} phần trăm phép thử của bộ mặc định bị bỏ qua ({F1V[2]} trên {F1V[0]}). Cửa sổ này không có phép đo đột biến mới nào cho AD-60. "
    f"Lượt này không đổi mã, không chạy test: cây mã đúng bằng cây của sàn (`{FLOOR_TREE}`).",
    f"8. **Đơn giản hóa.** (a) Giữ: mô tả một lần mỗi lượt ở bảng lượt; mỗi module đi theo phiếu → mã → trang → tài liệu và đóng; quy định thước của review lần thứ {N['prev_review_no']}. "
    f"(b) Một lượt giữ khóa tới {V['line_cap']} phút mà còn việc thì dừng ở trạng thái nhất quán và để phần còn lại sang lượt sau (lượt {V['longest_run']} giữ {V['longest']} phút); lượt này áp dụng: chỉ viết review, tài liệu module sang lượt {N['next_run']}. "
    f"(c) Từ lượt {N['next_run']}: công cụ mới của một lượt chỉ chứa phần riêng của lượt đó; các bước lặp (bản sao khóa đã che, số của mô hình, đối chiếu hai bản xem trước, liệt kê bằng chứng) lấy từ `run_close.py` và `run_docs_lib.py`, không chép lại. "
    f"(d) Số liệu của một lần review lấy bằng script trong chính lượt viết review, như lượt {V['first']} và lượt này; một con số gõ tay vào câu review phải là số đã ghi nhận.",
    f"9. **Chuyển trọng tâm.** Không đổi: tài liệu `docs/INFLUENCE-OPERATIONS.md` (lượt {N['next_run']}), mã của lối rút lại và nút «Rút lại» của trang, rồi đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ ở lượt đóng), rồi AD-59; AD-61 sau nhóm đó. Khoảng trống lớn nhất vẫn là năng lực AI; đề xuất G-10 chờ chủ dự án.",
    f"10. **Đổi cách làm từ lượt này.** (1) Lượt này chỉ viết review: khóa được giữ ngắn, không đổi mã, không chạy test; tài liệu module `docs/INFLUENCE-OPERATIONS.md` là việc đầu của lượt {N['next_run']}. "
    f"(2) Bộ đếm «từ review 8» đặt lại bằng review này. Ở đầu lượt này bộ đếm đọc {N['since8']} vì lượt {V['first']} (lượt viết review lần thứ {N['prev_review_no']}) không tự tính, còn dòng «Lịch» hẹn lượt {RUN} theo phép tính «lượt viết review cộng tám»: review này viết theo hẹn đã ghi; "
    f"lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} theo cùng phép tính (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); lần rà 32 lần thứ tư ở đầu lượt {NEXT_R32}. "
    f"(3) Bài học của lượt: chọn commit ghi sổ của một lượt bằng đầu chủ đề của nó, không bằng một chuỗi số lượt xuất hiện ở đâu cũng được; cửa sổ của một lần review mở ở dòng lượt viết lần review trước trong lưu trữ, không ở nhãn giờ của dòng «Lịch». "
    f"(4) Lượt {N['next_run']} viết tài liệu module theo `docs/PR16-ONBOARDING.md`, tên route, bảng và hàm lấy bằng script từ mã.",
]
assert len(REVIEW) == 12
c.review(REVIEW)

# --- section 8: fields 14 and 15 of the AD-60 sheet grow -----------------------------------------------------------------------------------
HEADING = f"### {ITEM} · "
start = c._line(HEADING)
end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
BEFORE_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
assert sorted(BEFORE_LEN, key=int) == [str(n) for n in range(1, 16)]
trust_text(*(c.rows[i] for i in range(start, end)))
c.brief(HEADING, "14. Required evidence",
        f"Thêm lượt {RUN}: `$W/evidence/AD-60/review13-facts.json` (số của cửa sổ tám lượt, lấy bằng `$W/tmp/r107_review_facts.py`), bản đọc trọn sổ của lượt này ở `$W/evidence/AD-60/agent-107-read.txt`; `$W/logs/AD-60n-*` (không kể tệp chứa token).")
c.brief(HEADING, "15. Stop, rollback, handoff",
        f"Bàn giao từ lượt {RUN}: lượt này chỉ viết review 8 lần thứ {REVIEW_NO} (không đổi mã, không chạy test); lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md` cho năm phần đã có; "
        f"lượt kế nữa: mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8) rồi nút «Rút lại» của trang, thêm bước vào hành trình đo lường; sau đó đóng ở mức L3 trong lab. "
        f"Giới hạn mang theo không đổi: trang chưa rút lại được kết quả đã khai; chưa có API liệt kê nhân viên của tenant cho editor.")
AFTER_LEN = {re.match(r"^\| (\d+)\. ", c.rows[i]).group(1): len(c.rows[i]) for i in range(start, end) if re.match(r"^\| \d+\. ", c.rows[i])}
GROWN = c.fact(grown={n: AFTER_LEN[n] - BEFORE_LEN[n] for n in BEFORE_LEN})["grown"]
assert GROWN["10"] <= N["field10"] and GROWN["11"] <= N["field11"] and max(GROWN.values()) <= 900, GROWN
assert all(GROWN[n] == 0 for n in BEFORE_LEN if n not in ("14", "15")), GROWN

# --- archive: the journal row and one measurement -----------------------------------------------------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt (sau tám lượt có khóa kể từ review lần thứ {N['prev_review_no']}, không lượt nào thất bại hay không có khóa ở giữa; tám lượt {V['first']} đến {V['last']} giữ khóa {V['total']} phút, số lấy bằng script trong chính lượt). "
    f"Nhận xét chính: một lượt treo lần nữa (lượt {V['longest_run']}, {V['longest']} phút); {V['journeys']} lần chạy hành trình Chromium cho năm phần trang; năng lực AI đứng yên; lộ trình giữ thứ tự. "
    f"Không đổi mã, không chạy test, không gọi mô hình; tài liệu module chưa viết, sang lượt {N['next_run']}. "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời khi khóa mới {AGENT_AGE} phút; phiên đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']} và đọc từng dòng mình sửa. "
    f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp, mở {GAP} phút sau khi lượt {N['prev']} nhả khóa. "
    f"| commit sổ và lưu trữ của lượt này (không đổi mã) | không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`: {F1V[0]} thu thập, {F1V[1]} đạt, {F1V[2]} bỏ qua, {F1V[3]} subtest, đo ở lượt {N['prev']}); `$W/evidence/AD-60/review13-facts.json`; `$W/logs/AD-60n-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: tài liệu module `docs/INFLUENCE-OPERATIONS.md` của năm phần đã có |")
c.measure(
    f"| Cửa sổ tám lượt của review quản trị lần thứ {REVIEW_NO} (lượt {V['first']} đến {V['last']}), đo bằng script từ bảng lượt của lưu trữ phần A, từ Git và từ tệp của sổ tại hai commit; lượt {AT} ngày {DAY} | "
    f"tám lượt giữ khóa {V['total']} phút ({V['hours']} giờ): trung bình {V['mean']}, dài nhất {V['longest']} (lượt {V['longest_run']}, bị treo từ {V['stall_from']} tới {V['stall_to']}), ngắn nhất {V['shortest']} (lượt {V['shortest_run']}); "
    f"{V['over20']} lượt trên {V['t20']} phút, {V['over30']} trên {V['t30']}, {V['over60']} quá {V['t60']}; cửa sổ trước (lượt {N['prev_first']} đến {N['prev_last']}) {V['previous']} phút, trung bình {V['prev_mean']}, {V['prev_over60']} lượt quá {V['t60']}; "
    f"{V['commits']} commit ({K['code']} mã, {K['docs']} ghi sổ): thêm {A['app/+']} dòng dưới `app/`, {A['tests/+']} dưới `tests/`, {A['migrations/+']} dưới `migrations/`; "
    f"bộ mặc định {F0V[0]} lên {F1V[0]} thu thập ({F0V[1]} lên {F1V[1]} đạt, {F0V[2]} lên {F1V[2]} bỏ qua); {V['journeys']} lần chạy hành trình, {V['dry']} lần chạy thử script chốt; {V['scripts']} script trợ giúp mới; "
    f"tệp đo của {V['model_zero']} lượt ghi {V['zero']} lần gọi mô hình; số ở `$W/evidence/AD-60/review13-facts.json` |")

# --- the ledger: counters, schedule, milestone, previous run, current work, next work, checkpoint --------------------------------
c.counters(*NEW_COUNTERS, NEW_NOTE)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt (\d+) và lượt (\d+) \(lượt \2 mở lúc \d\d:\d\d, \d+ phút sau khi lượt \1 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ [\w ]+ liên tiếp", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2)) == (str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), (TOTALS and TOTALS.groups(), words(values[1]))
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0] - 1} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {N['ordinal']} liên tiếp"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (sched.group(0), f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ {REVIEW_NO}), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} ")):
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
ms = c.rows[c._line("| Milestone |")]
MS = re.search(r"Review quản trị sau tám lượt có tiến triển: lần thứ (\d+) viết ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), (.+?) \(lưu trữ phần A\)\.", ms)
assert MS and MS.group(1) == str(N["prev_review_no"]) and MS.group(4).count(" và ") == 1, (MS and MS.groups())
c.swap("| Milestone |", MS.group(0), f"Review quản trị sau tám lượt có tiến triển: lần thứ {REVIEW_NO} viết ở lượt {AT} ngày {DAY}, lần thứ {MS.group(1)} ở lượt {MS.group(2)} ngày {MS.group(3)}, {MS.group(4).rsplit(' và ', 1)[0]} (lưu trữ phần A).")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt (sau tám lượt có khóa kể từ review lần thứ {N['prev_review_no']}, không lượt nào thất bại hay không có khóa ở giữa): "
    f"tám lượt {V['first']} đến {V['last']} giữ khóa {V['total']} phút, trung bình {V['mean']}, dài nhất {V['longest']} (lượt {V['longest_run']}, bị treo); AD-60 có trang của đủ năm phần; AD-54 đóng ở mức L3 trong lab; một quyết định thiết kế; lộ trình giữ thứ tự; bộ đếm «từ review 8» đặt lại. "
    f"Không đổi mã, không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`); tài liệu module sang lượt {N['next_run']}. Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời khi khóa mới {AGENT_AGE} phút. "
    f"Ứng dụng báo lịch `enabled` {APPF['app']['enabled']}, `{APPF['app']['status']}` ở đầu lượt, lượt thứ {N['ordinal']} liên tiếp |"))
HD, VK = "| Hạng mục đang làm |", "| Việc kế |"
c.swap(HD, f"Việc kế: lượt {RUN} mở bằng review 8 lần thứ {REVIEW_NO} rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có; câu hỏi số khai sai",
       f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có (review 8 lần thứ {REVIEW_NO} đã viết ở lượt {RUN}); câu hỏi số khai sai")
vk = c.rows[c._line(VK)]
trust_text(vk)
REVOLD = re.search(r"Review quản trị lần thứ (\d+) viết ở đầu lượt (\d+) \(sau tám lượt có tiến triển kể từ review lần thứ (\d+), một lượt thất bại là lượt (\d+) ở giữa\), lần thứ (\d+) mở ở đầu lượt (\d+) "
                  r"\(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 lần thứ ba ở đầu lượt (\d+), lần kế ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt (\d+)\)\.", vk)
assert REVOLD and [int(REVOLD.group(n)) for n in range(1, 10)] == [N["prev_review_no"], FIRST, N["prev_review_no"] - 1, FIRST - 1, REVIEW_NO, RUN, FIRST, NEXT_R32, FIRST], REVOLD and REVOLD.groups()
c.swap(VK, REVOLD.group(0),
       f"Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt {RUN} (sau tám lượt có khóa kể từ review lần thứ {N['prev_review_no']}, không lượt nào thất bại hay không có khóa ở giữa), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
       f"lần rà 32 lần thứ ba ở đầu lượt {N['ra32_run']}, lần kế ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt {RUN}).")
MODEL_OLD = "`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 ("
assert vk.count(MODEL_OLD) == 1, vk.count(MODEL_OLD)
c.swap(VK, MODEL_OLD, "`$W/tmp/r107.py` cho lượt chỉ có review 8 (số lấy bằng script trong chính lượt, không đổi mã, không chạy lại bộ mặc định), " + MODEL_OLD)
c.swap(VK, f"Việc kế: lượt {RUN} mở bằng review 8 lần thứ {REVIEW_NO} rồi lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có (mã của năm phần:",
       f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-60` và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho năm phần đã có (review 8 lần thứ {REVIEW_NO} đã viết ở lượt {RUN}; mã của năm phần:")
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2  # the segment of the previous run opens here; it holds «; » inside its parentheses
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): review quản trị lần thứ {REVIEW_NO} (tám lượt {V['first']} đến {V['last']} giữ khóa {V['total']} phút), không đổi mã, không chạy test")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (f"Việc ưu tiên: lượt {RUN} mở bằng review 8 lần thứ {REVIEW_NO} (viết theo số của script; mô hình `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục, `$W/tmp/r91.py` cho lượt chỉ có tài liệu) rồi lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;",
         f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS;"),
        (") và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md` cho năm phần đã có; lượt sau nữa:",
         f") và viết tài liệu module `docs/INFLUENCE-OPERATIONS.md` theo `docs/PR16-ONBOARDING.md` cho năm phần đã có (review 8 lần thứ {REVIEW_NO} đã viết ở lượt {RUN}; mẫu: `$W/tmp/r91.py` cho lượt chỉ có tài liệu, `$W/tmp/r107.py` cho lượt chỉ có review 8, `$W/tmp/r90.py` cho review kèm giao diện của hạng mục, `$W/tmp/r82.py` cho review kèm việc của hạng mục); lượt sau nữa:"),
        (f"Lần review 8 kế (lần thứ {REVIEW_NO}) ở đầu lượt {RUN}, lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}",
         f"Lần review 8 kế (lần thứ {NEXT_REVIEW_NO}) ở đầu lượt {NEXT_REVIEW_RUN}, lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}"),
        ("Bắt đầu bằng: phiếu `AD-60` ở mục 8, quyết định thiết kế ở lưu trữ phần B, ",
         "Bắt đầu bằng: phiếu `AD-60` ở mục 8, `docs/PR16-ONBOARDING.md` (cấu trúc tài liệu module), `$W/tmp/r91.py` (lượt chỉ có tài liệu), quyết định thiết kế ở lưu trữ phần B, "),
        (f"`active` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"`active` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ {NEXT_REVIEW_NO}) ở đầu lượt {NEXT_REVIEW_RUN}" in c.rows[c._line(CP)]
c.lesson(f"Chọn commit ghi sổ của một lượt bằng đầu chủ đề của nó («Record run N:»), không bằng một chuỗi số lượt xuất hiện ở đâu cũng được: ở lượt {RUN} script lấy số liệu của review bắt nhầm commit của lượt trước vì chủ đề của nó nhắc lượt này; "
         f"và cửa sổ của một lần review lấy từ dòng lượt viết lần review trước trong lưu trữ, không từ nhãn giờ ở dòng «Lịch» (nhãn là giờ ghi sổ, không phải giờ mở khóa). Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "review8 only (no code, no test)", "head": H, "calls": CALLS, "app": APPF, "lock": LOCKFULL.group(0), "gap": GAP,
         "prev_release": PREV_RELEASE, "counters_before": values, "counters_after": NEW_COUNTERS, "new_note": NEW_NOTE, "tally_delta": TALLY_DELTA, "agent_age": AGENT_AGE, "lines": len(WRAPPED),
         "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "grown": GROWN, "review": N, "facts": V, "review_chars": [len(x) for x in REVIEW], "shared_static": SHARED,
         "next_run": RUN + 1, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())
