"""Run 115 (AD-59a, item AD-59): management review 14 at the head of the run, written from numbers computed by script in this run
(r115_review_facts.py -> evidence/AD-60/review14-facts.json) and verified by a second script that shares no code with it
(r115_verify.py -> evidence/AD-59/verify-115.json), for the eight lock-holding runs 107..114; the counter «từ review 8» is reset. Then
item AD-59 opens with its 15-field sheet in ledger section 8 BEFORE any code (texts in r115_sheet.py), 7 design decisions in archive
part B and 3 verified sources in part C; the item row becomes IN_PROGRESS. One sentence of the ra-32 block of section 9 (a total
written with the wrong set) is repaired by a checked swap. No file under app/, migrations/ or tests/ changes: the tree equals the
tree of the floor, so no test is rerun. Counters, schedule, «Milestone», «Lượt trước», «Hạng mục đang làm», «Việc kế», «Kế tiếp»,
«Chờ chủ dự án» and the checkpoint are updated; the archive gains the review, the journal row and one measurement row; one lesson.
Usage: r115.py <repo> <W> [--dry]"""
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
import r115_sheet as S  # noqa: E402
from run_close import Closing, NUMBER  # noqa: E402


def git(repo_, *args, check=True):
    return subprocess.run(["git", "-C", str(repo_), *args], capture_output=True, encoding="utf-8", check=check).stdout.replace("\r\n", "\n")

PREFIX, PREV, ITEM, CODE = "AD-59a", "33e1031", "AD-59", "AD-59"
FLOOR_TREE, PREV_LABEL, PREV_RUN = "4161326", "AD-60u", 114
EVIDENCE, RVDIR = W / "evidence" / "AD-59", W / "evidence" / "AD-60"
TT = W / "tmp"
c = Closing(repo, W, DRY, "r115")
AT = c.clock()["at"]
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


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


# --- facts: Git, the lock, the model, the automation ------------------------------------------------------------------------------------------
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
assert words(115) == "một trăm mười lăm" and words(27) == "hai mươi bảy" and words(26) == "hai mươi sáu", (words(115), words(27))
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")["calls"]
assert CALLS["after"] == CALLS["before"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation.log")
STATUS, EN = APPF["app"]["status"], APPF["app"]["enabled"]
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LF = c.fact(lock_day=LOCKFULL.group(1), lock_at=LOCKFULL.group(2)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y"), DAY
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log(f"{PREV_LABEL}-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL.group(2)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 600, GAP
HEADFULL = c.fact(head_full=git(repo, "rev-parse", "HEAD").strip())["head_full"]
assert len(HEADFULL) == 40 and HEADFULL.startswith(PREV)

# --- the read-only agents -------------------------------------------------------------------------------------------------------------------
WRAPPED = (TT / "r115-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while WRAPPED and WRAPPED[-1] == "":
    WRAPPED.pop()
REPORT = (TT / "r115-ledger-read.txt").read_text(encoding="utf-8")
assert REPORT.startswith(f"LINES READ: {len(WRAPPED)}") and "NOTES FOR THE NEXT WRITER" in REPORT, (REPORT[:60], len(WRAPPED))
META = json.loads((TT / "r115-agent-meta.json").read_text(encoding="utf-8"))
INV_META = json.loads((TT / "r115-inv-agent-meta.json").read_text(encoding="utf-8"))
FCT_META = json.loads((TT / "r115-facts-agent-meta.json").read_text(encoding="utf-8"))
assert META["status"] == INV_META["status"] == FCT_META["status"] == "completed"
lock_dt = datetime(*map(int, LOCKFULL.group(1).split("-")), *map(int, LOCKFULL.group(2).split(":")))
READ_AT = datetime.fromtimestamp((TT / "r115-ledger-read.txt").stat().st_mtime)
AGENT_AGE = c.fact(agent_age=int((lock_dt - READ_AT).total_seconds() // 60))["agent_age"]
assert 0 < AGENT_AGE <= 150, AGENT_AGE
RM = json.loads((TT / "r115-remarks.json").read_text(encoding="utf-8"))
R1, R2, R3 = RM["R1"], RM["R2"], RM["R3"]
assert R1["explained_in_review9"] is True and R2["stall_facts"]["minutes"] == 366, (R1["explained_in_review9"], R2["stall_facts"]["minutes"])
assert (R3["rows_between_66_and_97"], R3["sum_minutes"], R3["minutes_without_71"], R3["failed_run_71_minutes"], R3["mean_over_all_rows"], R3["mean_over_rows_without_71"]) == (32, 1212, 1148, [64], 37.9, 37.0), R3
RA = c.fact(ra32_rows=R3["rows_between_66_and_97"], ra32_total=R3["sum_minutes"], ra32_progress_minutes=R3["minutes_without_71"], ra32_failed=R3["failed_run_71_minutes"],
            ra32_mean_all=round(R3["sum_minutes"] / R3["rows_between_66_and_97"]), ra32_mean_progress=round(R3["minutes_without_71"] / (R3["rows_between_66_and_97"] - len(R3["failed_run_71_minutes"]))),
            ra32_runs=[66, 97, 71])
assert (RA["ra32_mean_all"], RA["ra32_mean_progress"]) == (38, 37), RA

# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [114, 112, 2, 27, 7, 15], values
lich = c.rows[c._line("| Lịch |")]
DIG = {"không": 0, "một": 1, "hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mốt": 1, "lăm": 5}
ORDW = re.search(r"lượt thứ (\w+) mươi( (\w+))? liên tiếp báo hoạt động trở lại", lich)  # the count of consecutive active runs, written in words
assert ORDW, lich[:300]
ORDINAL = DIG[ORDW.group(1)] * 10 + (DIG[ORDW.group(3)] if ORDW.group(3) else 0) + 1
assert words(ORDINAL - 1) == ORDW.group(1) + " mươi" + ((" " + ORDW.group(3)) if ORDW.group(3) else ""), (ORDW.group(0), words(ORDINAL - 1))
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("13", "14", "115"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131" and ra32.group(3) == "ba", ra32 and ra32.groups()
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
assert RUN == int(sched.group(5)) == 115, (RUN, sched.group(5))
FIRST, LAST = RUN - 8, RUN - 1  # the window opens with the run that wrote the previous review
REVIEW_NO, NEXT_REVIEW_NO, NEXT_REVIEW_RUN, NEXT_R32, NEXT = int(sched.group(4)), int(sched.group(4)) + 1, RUN + 8, int(ra32.group(4)), RUN + 1
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA >= 0 and values[3] == folded_before, (len(tally_lines), folded_before)
# The review run itself is not counted as progress since the review it writes (as runs 82, 90, 99 and 107).
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, 0, values[5] + 1]
NEW_NOTE = f"Sau review quản trị lần thứ {REVIEW_NO}; review gần nhất ở đầu lượt {AT} ngày {DAY}"
items_before = [r for r in c.rows if re.match(ITEM_ROW, r)]
tb = Counter(r.rstrip().split("|")[-2].strip() for r in items_before)
blocked = sorted(r.split("|")[1].strip() for r in items_before if r.rstrip().endswith("| BLOCKED-OWNER |"))
assert (len(items_before), tb["DONE"], tb["OPEN"], tb["IN_PROGRESS"], tb["BLOCKED-OWNER"], blocked) == (62, 25, 34, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items_before), tb)

# --- the facts of the review: the script's file and the independent verification --------------------------------------------------------
RV = json.loads((RVDIR / "review14-facts.json").read_text(encoding="utf-8"))
VV = json.loads((TT / "r115-verify.json").read_text(encoding="utf-8"))
ROWS = RV["rows"]
assert len(ROWS) == RV["productive_runs"] == 8 and RV["failed_runs"] == 0 and RV["review_number"] == REVIEW_NO and RV["malformed_rows"] == [113], (len(ROWS), RV["productive_runs"], RV["review_number"])
assert [r["run"] for r in ROWS] == list(range(FIRST, LAST + 1)) and [r["item"] for r in ROWS] == ["AD-60"] * 8, [r["item"] for r in ROWS]
assert VV["minutes"] == [r["minutes"] for r in ROWS] and VV["total"] == RV["minutes_total"] and VV["base"] == RV["base"], (VV["minutes"], VV["total"], RV["minutes_total"])
V = c.fact(
    minutes=VV["minutes"], total=VV["total"], mean=VV["mean"], longest=VV["longest"], shortest=VV["shortest"], over20=VV["over20"], over30=VV["over30"], over60=VV["over60"],
    longest_run=VV["longest_run"], shortest_run=VV["shortest_run"], mean_wo=RV["mean_without_longest"], mean_wo2=round((VV["total"] - 78 - 77) / 6),
    holds=VV["holds"], hold_sum=VV["hold_sum"], hold_seconds=VV["hold_seconds"], gaps=VV["gaps"], gap_min=min(VV["gaps"]), gap_max=max(VV["gaps"]),
    window_hours=VV["window_hours"], window_clock=VV["window_clock"], hours=VV["total"] / 60,
    commits=VV["commits"], code_commits=VV["code"], doc_commits=VV["docs"], churn=VV["churn"], net=VV["net"], item_commits=VV["item_commits"],
    ledger_bytes=VV["ledger_bytes"], archive_bytes=VV["archive_bytes"], ledger_chars=VV["ledger_chars"], archive_chars=VV["archive_chars"],
    archive_grown_chars=VV["archive_chars"][1] - VV["archive_chars"][0], ledger_gone_bytes=VV["ledger_bytes"][0] - VV["ledger_bytes"][1],
    lessons=VV["lessons"], floor=VV["floor"], grow=[VV["floor"][1][1] - VV["floor"][0][1], VV["floor"][1][2] - VV["floor"][0][2]], skip_pct=round(VV["floor"][1][2] * 100 / VV["floor"][1][0], 1),
    pg=VV["pg113"], journeys=VV["journeys113"], stall=VV["stall114"]["minutes"], stall_from=VV["stall114"]["last_write_before"], stall_to=VV["stall114"]["first_command_after"],
    scripts=VV["scripts"], scripts_per_run=sorted(VV["scripts_per_run"].values()), scripts_prev=176, log_words=RV["log_word_totals"], model_files=16,
    previous=[RV["previous_window"][k] for k in ("minutes", "mean", "longest", "shortest", "over20", "over30", "over60", "mean_without_longest")],
    first=FIRST, last=LAST, next=NEXT, next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32, review_no=REVIEW_NO, next_review_no=NEXT_REVIEW_NO, base_run=106, since8=values[4],
    ordinal=ORDINAL, ordinal_before=ORDINAL - 1, caps_max=VV["caps_max"], caps_n=len(RV["caps"]), thresholds=[20, 30, 60], cap_line=60, prev_scripts_run=[98, 102], decide_run=106,
    agents=dict(reader=META["usage"]["totalTokens"], reader_tools=META["totalToolUseCount"], inventory=INV_META["usage"]["totalTokens"], inventory_tools=INV_META["totalToolUseCount"],
                facts=FCT_META["usage"]["totalTokens"], facts_tools=FCT_META["totalToolUseCount"]),
    lines=len(WRAPPED), agents_n=3, reports=3, repaired=2, sheet_lines=dict(spec=[85, 177, 219, 227, 253, 264, 309, 313, 359], wb=[34, 46], mi=[126, 128, 195, 233], charter=[49, 37, 24], fields=15,
                                                                        widths=[1440, 820, 390], plan=[30, 20, 100, 500], caps=[700, 500], versions=[1, 2, 3, 4], limits=60,
                                                                        files=["001_subscription.sql", "002_invoicing.sql", "003_balance.sql", "004_payments.sql", "007_withdrawal.sql", "AMC_TEST_PG"]),
    ndec=len(S.DECISIONS), nsrc=len(S.SOURCES), ra=RA, code_tree=FLOOR_TREE, pg_run=113, wrong=[105, 106], ra32_progress=R3["rows_between_66_and_97"] - len(R3["failed_run_71_minutes"]),
    ra32_hours=round(R3["sum_minutes"] / 60, 1), wrong_runs=[107, 98, 113], mean_long2=77,
)
assert (V["total"], V["mean"], V["longest"], V["shortest"], V["over20"], V["over30"], V["over60"], V["mean_wo"], V["mean_wo2"]) == (299, 37, 78, 1, 6, 4, 2, 32, 24), {k: V[k] for k in ("total", "mean", "longest", "shortest", "over20", "over30", "over60", "mean_wo", "mean_wo2")}
assert (V["hold_sum"], V["gap_min"], V["gap_max"], V["stall"], V["commits"], V["code_commits"], V["doc_commits"], V["scripts"], V["previous"][0], V["previous"][1]) == (302, 16, 423, 366, 15, 2, 13, 217, 352, 44), "review facts"
assert V["lessons"][1] - V["lessons"][0] == 8 and V["floor"][0] == [1234, 759, 475, 43] and V["floor"][1] == [1238, 761, 477, 43] and V["pg"]["new"] == 0 and V["model_files"] == 16, (V["lessons"], V["floor"])
assert V["journeys"]["server_files"] == 8 and V["journeys"]["browser_files"] == 45 and V["window_hours"] == 16.3 and V["hold_seconds"][-1] == 58 and V["caps_max"] == [693, 365], (V["journeys"], V["window_hours"])


def commit_of(prefix_subject):
    h = git(repo, "log", "--format=%h", "-1", f"--grep=^{prefix_subject}").strip()
    assert len(h) == 7, (prefix_subject, h)
    return h


DOC1, CODE1, SHEET110, BTN = (commit_of(s) for s in ("AD-60 module documentation: docs/INFLUENCE-OPERATIONS.md for MKT-14", "AD-60 withdrawal path: influence line version 7", "AD-60 run 110 sheet:", "AD-60 page part: the button"))
DOC2, STATUSC, CLOSEC = (commit_of(s) for s in ("AD-60 module document: the withdrawal path", "AD-60 status line: MKT-14 line", "AD-60 closed at L3 in lab"))
assert sorted([DOC1, CODE1, SHEET110, BTN, DOC2, STATUSC, CLOSEC]) == sorted(set(VV["item_commits"]) | {SHEET110}), "the item commits of the window differ from the verification"
REC108 = commit_of("AD-60 run 108 records")
REC109 = commit_of("AD-60 run 109 records")
SUBJ = {h: git(repo, "log", "-1", "--format=%s", h).strip() for h in (DOC1, CODE1, SHEET110, BTN, DOC2, STATUSC, CLOSEC, REC108, REC109)}
COMMIT = c.fact(commits={h: SUBJ[h][:90] for h in SUBJ})
assert SUBJ[DOC1].startswith("AD-60 module documentation: docs/INFLUENCE-OPERATIONS.md") and SUBJ[CODE1].startswith("AD-60 withdrawal path") and SUBJ[SHEET110].startswith("AD-60 run 110 sheet")
assert SUBJ[BTN].startswith("AD-60 page part") and SUBJ[DOC2].startswith("AD-60 module document: the withdrawal path") and SUBJ[STATUSC].startswith("AD-60 status line") and SUBJ[CLOSEC].startswith("AD-60 closed at L3 in lab")
REPAIRS = c.fact(repairs=[SUBJ[REC108].count("schedule row of run 107 repaired"), SUBJ[REC109].count("label of run 98 repair")])
assert REPAIRS["repairs"] == [1, 1], (REPAIRS, SUBJ[REC108][:120], SUBJ[REC109][:120])
row109 = next(r for r in c.arows if re.match(rf"^\| 2026-12-15, {re.escape(ROWS[2]['start'])} đến \d\d:\d\d \| ", r) and "đính chính" not in r[:140])
MUT = re.search(r"(\d+)/\d+ đột biến trên lab bị bắt", row109)
assert MUT and MUT.group(1) == "8", row109[:300]
row110 = next(r for r in c.arows if re.match(rf"^\| 2026-12-15, {re.escape(ROWS[3]['start'])} đến \d\d:\d\d \| ", r))
assert "đột biến" not in row110, "run 110's row mentions mutations: adjust the text"
N = c.fact(run=RUN, prev=values[0], next_run=NEXT, review_no=REVIEW_NO, prev_review_no=int(sched.group(3)), next_review_no=NEXT_REVIEW_NO, next_review_run=NEXT_REVIEW_RUN, next_r32=NEXT_R32,
           since8=values[4], counters=values, lines=len(WRAPPED), ra32_run=99, mutation=8, holds_u=V["hold_seconds"][-1])
K, A, AN, F0V, F1V = dict(code=V["code_commits"], docs=V["doc_commits"]), V["churn"], V["net"], V["floor"][0], V["floor"][1]
HOURS = f"{V['hours']:.1f}".replace(".", ",")
WHOURS = f"{V['window_hours']:.1f}".replace(".", ",")  # Vietnamese decimal comma, as in the ledger
SKIPCT = f"{V['skip_pct']:.1f}".replace(".", ",")
assert (HOURS, WHOURS, SKIPCT, V['previous'][6]) == ("5,0", "16,3", "38,5", 1), (HOURS, WHOURS, SKIPCT, V['previous'])
run_of = {i: FIRST + i for i in range(len(ROWS))}

# --- the review (archive part A, above review 13) ------------------------------------------------------------------------------------------
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {REVIEW_NO}) · viết lúc {AT} ngày {DAY} ở đầu lượt {RUN} · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    f"Phạm vi: tám lượt định kỳ có khóa, từ lượt {V['first']} (lượt viết review lần thứ {N['prev_review_no']}, mở lúc {ROWS[0]['start']} ngày {DAY}) đến lượt {V['last']} (mở lúc {ROWS[-1]['start']} ngày {DAY}); "
    f"không lượt nào thất bại hay không có khóa ở giữa; cả tám dòng thuộc một hạng mục: AD-60. Quy tắc là tám lượt có tiến triển sau một lần review, tính theo phép tính của dòng «Lịch» (lượt viết review cộng tám); lần này đúng hẹn. "
    f"Số lấy bằng script từ bảng lượt của phần A, từ Git (từ `{VV['base']}`, commit ghi sổ của lượt {V['base_run']}, đến HEAD trước lượt này) và từ tệp của sổ tại hai commit: `$W/tmp/r115_review_facts.py`, kết quả ở `$W/evidence/AD-60/review14-facts.json`; "
    f"mọi số dùng dưới đây kiểm lại bằng một script riêng không chung mã (`$W/tmp/r115_verify.py`, kết quả ở `$W/evidence/AD-59/verify-115.json`). Số của cửa sổ trước (review lần thứ {N['prev_review_no']}) tính lại bằng cùng script: khớp với tám con số review đó đã ghi. "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({N['lines']} dòng bọc; {V['agents']['reader']} token, {V['agents']['reader_tools']} lần dùng công cụ); phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']} và đọc từng dòng mình sửa; "
    f"ba nhận xét của tác tử kiểm bằng lệnh: một câu ghi sai tập đã cộng (sửa ở lượt này, điểm 3), hai nhận xét còn lại không phải lỗi.",
    f"1. **Giá trị đã tạo.** (a) AD-60 (phần ngoài tín hiệu nghiệm thu của MKT-14) đóng ở mức L3 trong lab sau tám lượt của hạng mục: tài liệu module `docs/INFLUENCE-OPERATIONS.md` (lượt 108, `{DOC1}`), lối rút lại một kết quả đã khai (lượt 109, `{CODE1}`: migration `007_withdrawal.sql`, phiên bản 7 của dòng influence, {MUT.group(0)}), "
    f"nút «Rút lại» trên trang `#/influence` (lượt 110, `{BTN}`, sau khi phiếu ghi yêu cầu ở `{SHEET110}`), tài liệu cập nhật (lượt 111, `{DOC2}`), dòng trạng thái MKT-14 của hai tài liệu (lượt 112, `{STATUSC}`), hai số đo của lần đóng (lượt 113) và ba tài liệu của lần đóng (lượt 114, `{CLOSEC}`). "
    f"(b) Nợ kiểm của review lần thứ {N['prev_review_no']} đã trả: bộ PostgreSQL đầy đủ chạy lại ở lượt 113 trên cây `{V['pg']['tree']}` ({V['pg']['pg_passed']} đạt, {V['pg']['pg_failed']} lỗi đã biết của AD-44, {V['pg']['new']} lỗi mới, {V['pg']['pg_skipped']} bỏ qua) và toàn bộ hành trình trên nhánh lab ({V['journeys']['runnable_files']} tệp chạy được: {V['journeys']['jl_passed']} đạt, {V['journeys']['jl_failed']} lỗi, {V['journeys']['jl_skipped']} bỏ qua). "
    f"(c) Bộ mặc định từ {F0V[0]} phép thử thu thập ({F0V[1]} đạt, {F0V[2]} bỏ qua) lên {F1V[0]} ({F1V[1]} đạt, {F1V[2]} bỏ qua, {F1V[3]} subtest). (d) Hạng mục giữ {RV['items'][1][0]}, đã đóng từ {RV['items'][0][1]['DONE']} lên {RV['items'][1][1]['DONE']}; không còn hạng mục đang làm lúc đầu lượt này; bài học từ {V['lessons'][0]} lên {V['lessons'][1]}. "
    f"(e) Chưa có người dùng thật nào được hỏi hay hưởng lợi; giá trị tới nay là khả năng kiểm trong lab.",
    f"2. **Thời gian.** Tám lượt giữ khóa {V['total']} phút ({HOURS} giờ) theo dòng nhật ký; tính từ lúc lấy khóa tới lúc nhả là {V['hold_sum']} phút: trung bình {V['mean']}, dài nhất {V['longest']} (lượt {V['longest_run']}, mã của lối rút lại; lượt 113 cũng 77 phút, là lượt đo hai nhánh dài theo thiết kế), "
    f"ngắn nhất {V['shortest']} (lượt {V['shortest_run']}); {V['over20']} lượt trên {V['thresholds'][0]} phút, {V['over30']} trên {V['thresholds'][1]}, {V['over60']} quá {V['thresholds'][2]}. Bỏ hai lượt dài, sáu lượt còn lại trung bình {V['mean_wo2']} phút. "
    f"Nhưng đồng hồ của cửa sổ chạy từ {V['window_clock'][0]} tới {V['window_clock'][1]} ({WHOURS} giờ): phiên của lượt {V['last']} đứng {V['stall']} phút trước khi lấy khóa (hai lời gọi định kỳ dồn vào phiên đang chạy; không giữ khóa trong lúc đó), và khoảng trống giữa hai lượt liên tiếp đi từ {V['gap_min']} tới {V['gap_max']} phút. "
    f"Cửa sổ trước dùng {V['previous'][0]} phút cho tám lượt: trung bình {V['previous'][1]}, {V['previous'][6]} lượt quá {V['thresholds'][2]}. Tám lượt không gọi mô hình ({V['model_files']} tệp đo của 8 lượt ghi 0).",
    f"3. **Vấn đề lặp lại.** (a) Phiên bị đứng lại một lần nữa, đổi chỗ: lượt {V['last']} đứng {V['stall']} phút TRƯỚC khi lấy khóa (lần trước, theo review lần thứ {N['prev_review_no']}: lượt 102 đứng KHI đang giữ khóa); lần này không hại gì ngoài thời gian, vì phần ghi đã diễn tập xong trên bản sao trước đó. Nguyên nhân chung vẫn là lời gọi định kỳ tới trong lúc phiên đang chạy. "
    f"(b) Ghi sổ sai ba lần trong tám lượt, mỗi lần lượt sau bắt và sửa: dòng «Lịch» của lượt 107 ghi 105 thay vì 106 (sửa ở lượt 108), nhãn giờ của lượt 98 ở dòng «Lịch» (sửa ở lượt 109), dòng nhật ký của lượt 113 có 5 ô cho 6 cột (lượt 114 ghi dòng đính chính; sửa dòng cũ chờ chủ dự án). Lớp `Closing` không tự đếm ô của dòng chèn vào lưu trữ và không kiểm số học của dòng «Lịch». "
    f"(c) Bản đọc trọn của lượt này chỉ ra một câu ở khối rà 32 lần thứ ba (mục 9): «{R3['sentence_context'][R3['sentence_context'].index('Việc đã có trong cửa sổ'):R3['sentence_context'].index('trung bình 38') + len('trung bình 38')]}»; kiểm bằng lệnh: 1212 phút là tổng của {RA['ra32_rows']} lượt có khóa (gồm lượt 71 không ra kết quả, {RA['ra32_failed'][0]} phút), {RA['ra32_rows'] - len(RA['ra32_failed'])} lượt có tiến triển là {RA['ra32_progress_minutes']} phút, trung bình {RA['ra32_mean_progress']}. Lượt này sửa câu đó bằng phép thay có đối chiếu. "
    f"(d) Một số đo bị gọi sai đơn vị qua các review tới lần thứ {N['prev_review_no']}: các số «ký tự» của sổ và lưu trữ ở các review trước là byte UTF-8 (script mã hóa rồi mới đếm; một ký tự có dấu là hai hoặc ba byte). Lượt này ghi cả hai. "
    f"(e) Các câu cũ đã ghi ở review lần thứ {N['prev_review_no']} (AD-52, AD-29, dòng 4 ô, cách ghi «ghi ở lượt») không đổi và vẫn chờ chủ dự án hoặc lần rà 32 kế.",
    f"4. **Quá phức tạp.** Có, và tăng lên. Sổ từ {V['ledger_bytes'][0]} xuống {V['ledger_bytes'][1]} byte ({V['ledger_chars'][0]} xuống {V['ledger_chars'][1]} ký tự: phiếu của AD-60 sang lưu trữ), lưu trữ từ {V['archive_bytes'][0]} lên {V['archive_bytes'][1]} byte ({V['archive_chars'][0]} lên {V['archive_chars'][1]} ký tự, thêm {V['archive_grown_chars']} ký tự) trong tám lượt. "
    f"{V['scripts']} script trợ giúp mới trong tám lượt (từ {V['scripts_per_run'][0]} đến {V['scripts_per_run'][-1]} mỗi lượt), nhiều hơn cửa sổ trước ({V['scripts_prev']}), phần lớn dùng một lần; {V['log_words']['dry']} lần chạy thử của các script chốt. "
    f"Mã sản phẩm trong {K['code']} commit chạm `app/` hoặc `migrations/` (một migration mới và nút trên trang): cộng theo từng commit thêm {A['migrations/+']} dòng dưới `migrations/`, {A['tests/+']} dưới `tests/`, {A['app/+']} dưới `app/`; {K['docs']} commit chỉ tài liệu ghi chép ({A['docs/+']} dòng dưới `docs/` tính theo từng commit, {AN['docs/+']} tính từ commit gốc của cửa sổ). "
    f"Vậy hai lượt viết mã thì có sáu lượt ghi chép, tài liệu và đo.",
    f"5. **Đào sâu một trường hợp.** Có, về thời gian chứ không về phạm vi: tám lượt cho một hạng mục, trong đó ba lượt (109, 110, 111) cho một lối rút lại một kết quả đã khai, một quyết định thiết kế của lượt {V['decide_run']} ngoài tín hiệu nghiệm thu. Mỗi lượt để lại một phần kiểm được; nhưng thứ tự đó nghĩa là AD-59 (thanh toán, hóa đơn, thuế của agency) và AD-61 (phép thử âm còn thiếu) chờ thêm tám lượt. Lượt này không đào sâu thêm: viết review và mở hạng mục mới bằng phiếu.",
    f"6. **Chức năng quan trọng đang bị bỏ.** Không đổi so với review lần thứ {N['prev_review_no']}: (a) năng lực AI: 0 lượt gọi mô hình trong cửa sổ; đề xuất G-10 chờ chủ dự án; (b) vòng khách duyệt bản bàn giao (AD-42) và vòng đời run sau khi chia sẻ (AD-39); "
    f"(c) ma trận {V['sheet_lines']['charter'][0]} module × tín hiệu nghiệm thu và {V['sheet_lines']['charter'][2]} workflow × phép kiểm (AD-10 đến AD-13); (d) nhu cầu thị trường: chưa có bằng chứng nào (AD-20 chưa có phiếu; đề xuất G-8 chờ); (e) hai lỗi thật đang mở: AD-53 (cần Linux) và AD-44 (ba phép thử của bản lịch sử: đúng là {V['pg']['pg_failed']} lỗi của bộ PostgreSQL đầy đủ ở lượt 113). "
    f"(f) Mở trong cửa sổ này: hành trình `tests/browser_billing.py` đỏ không ổn định dưới tải (gốc chưa rõ, mục 11); {V['journeys']['jl_failed']} kiểm độ tương phản của hành trình các hạng mục khác đỏ trên nhánh lab; {V['journeys']['server_files']} trong {V['journeys']['browser_files']} tệp hành trình cần máy chủ riêng, chưa chạy ở lượt 113. (g) Sau AD-59 và AD-61: AD-39 đến AD-45.",
    f"7. **Test chỉ chứng minh fixture.** Mọi bằng chứng dùng tài khoản và dữ liệu tổng hợp trong lab. Đường dương của trang chỉ được cho thấy bởi hành trình Chromium ({V['log_words']['journey']} tệp lượt chạy hành trình trong cửa sổ), không thuộc bộ mặc định và không có CI; trên SQLite {SKIPCT} phần trăm phép thử của bộ mặc định bị bỏ qua ({F1V[2]} trên {F1V[0]}); "
    f"bộ PostgreSQL đầy đủ có {V['pg']['pg_failed']} lỗi đã biết nên «0 lỗi mới» chỉ có nghĩa khi đối chiếu với danh sách lỗi đã biết. Đo đột biến mới của cửa sổ: lối rút lại ({MUT.group(0)} ở lượt 109); dòng của lượt 110 không ghi đo đột biến cho nút «Rút lại». "
    f"Lượt này không đổi mã, không chạy test: cây mã đúng bằng cây của sàn (`{FLOOR_TREE}`). Số liệu của các lần review trước tự kiểm bằng một script duy nhất; lần này có script kiểm riêng và nó bắt được hai khác biệt về cách đo (byte so với ký tự; cộng theo từng commit so với từ commit gốc) và một câu sai số ở mục 9.",
    f"8. **Đơn giản hóa.** (a) Giữ: mô tả một lần mỗi lượt ở bảng lượt; mỗi phần đi theo phiếu → mã → trang → tài liệu và đóng; thước của review lần thứ 12 (trường 10 lớn nhất {V['caps_max'][0]} ký tự, trường 11 lớn nhất {V['caps_max'][1]} trong {V['caps_n']} commit của cửa sổ có đổi tệp chứa phiếu AD-60: trong giới hạn). "
    f"(b) Việc có hiệu quả trong cửa sổ: diễn tập phần ghi trên một bản sao trước khi lấy khóa. Lượt {V['last']} giữ khóa {N['holds_u']} giây cho một lượt ghi; lượt này làm y như vậy. "
    f"(c) Từ lượt {N['next_run']}: `Closing` tự đếm ô của dòng chèn vào bảng lưu trữ và tự kiểm phép tính của dòng «Lịch» (lượt viết review cộng tám), sửa trong thư viện chứ không chép vào script của từng lượt; script lấy số liệu ghi rõ đơn vị trong tên khóa (byte hay ký tự). "
    f"(d) Một lượt giữ khóa tới {V['cap_line']} phút mà còn việc thì dừng ở trạng thái nhất quán và để phần còn lại sang lượt sau. (e) Số liệu của một lần review lấy bằng script trong chính lượt viết review và kiểm bằng một script riêng, như lượt này.",
    f"9. **Chuyển trọng tâm.** Một phần. Giai đoạn của AD-60 đã xong; lượt này mở AD-59 bằng phiếu chia ba phần làm được trong sandbox (giá giả định và hóa đơn; xem trước tính tiền theo tỷ lệ với dùng thử và tín dụng; cổng thanh toán giả định với hoàn tiền và nhắc nợ) và hai phần chờ chủ dự án (bảng điều khiển `/operator/*`; nối cổng cấp việc vào đường điều phối thật). "
    f"Khoảng trống lớn nhất vẫn là năng lực AI và bằng chứng nhu cầu: cả hai chờ quyết định của chủ dự án (G-10, G-8, XD-01, XD-02); vòng tự động không tự mở. Không đề xuất đổi lộ trình.",
    f"10. **Đổi cách làm từ lượt này.** (1) Lượt này viết review 8 và mở AD-59 bằng phiếu trước khi viết mã; không đổi mã, không chạy test; mọi việc diễn tập trên bản sao trước khi lấy khóa. "
    f"(2) Bộ đếm «từ review 8» đặt lại bằng review này. Ở đầu lượt này bộ đếm đọc {N['since8']} vì lượt {V['first']} (lượt viết review lần thứ {N['prev_review_no']}) không tự tính, còn dòng «Lịch» hẹn lượt {RUN} theo phép tính «lượt viết review cộng tám»: review này viết theo hẹn đã ghi; lần thứ {N['next_review_no']} mở ở đầu lượt {N['next_review_run']} theo cùng phép tính; lần rà 32 lần thứ tư ở đầu lượt {N['next_r32']}. "
    f"(3) Lượt {N['next_run']} viết mã phần một của AD-59 theo phiếu ở mục 8 (migration `002_invoicing.sql`, phép thử cháy trước, fingerprint runtime, ruff, bộ mặc định). (4) Bài học của lượt: ghi đúng tập đã cộng và đúng đơn vị của phép đo.",
]
assert len(REVIEW) == 12
c.review(REVIEW)

# --- section 9: the sentence of the ra-32 block, repaired by a checked swap ----------------------------------------------------------------
i9 = next(i for i, r in enumerate(c.rows) if "lượt 66 đến 97" in r and "1212" in r)
trust_text(c.rows[i9])
OLD9 = "Việc đã có trong cửa sổ: 31 lượt có tiến triển (lượt 66 đến 97) giữ khóa 1212 phút (20,2 giờ), trung bình 38;"
NEW9 = (f"Việc đã có trong cửa sổ: {RA['ra32_rows']} lượt có khóa từ lượt 66 đến 97 ({RA['ra32_rows'] - len(RA['ra32_failed'])} lượt có tiến triển và lượt 71 không ra kết quả) giữ khóa {RA['ra32_total']} phút (20,2 giờ), trung bình {RA['ra32_mean_all']}; "
        f"riêng {RA['ra32_rows'] - len(RA['ra32_failed'])} lượt có tiến triển giữ khóa {RA['ra32_progress_minutes']} phút, trung bình {RA['ra32_mean_progress']};")
assert c.rows[i9].count(OLD9) == 1, c.rows[i9][:200]
c.rows[i9] = c.rows[i9].replace(OLD9, NEW9)

# --- section 8: the 15-field sheet of AD-59, before any code -------------------------------------------------------------------------------
def rows_of(path):
    return (repo / path).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


spec, wb, mi = rows_of("docs/PRODUCT_SPEC_V1.md"), rows_of("docs/AMC-WORK-BREAKDOWN.md"), rows_of("docs/AMC-MASTER-INSTRUCTIONS.md")
SL = V["sheet_lines"]
assert spec[84].startswith("| SAA-05 |") and spec[176].startswith("| WF-24 ") and spec[218].startswith("| Finance/payments") and "payments, invoices, refunds" in spec[226]
assert "/operator/plans" in spec[252] and "`GET /v1/billing/invoices`" in spec[263] and "SaaS revenue ledger" in spec[308] and "Plan/entitlement" in spec[312] and "Acceptance sample H" in spec[358], "the charter moved"
assert wb[33].startswith("| WF-24 Subscription Lifecycle") and "Replay callback không thu hai lần" in wb[33] and wb[45].startswith("| SAA-05 |") and "Đối chiếu entitlement theo kỳ trước khi cấp việc" in wb[45], "the work breakdown moved"
assert "SAA-05" in mi[125] and "chi tiền thật" in mi[127] and "thanh toán thuộc chủ dự án" in mi[194] and "Chưa có khách thật" in mi[232], "the Master Instructions moved"
billing_py, models_py, tests_py, browser_py = (repo / "app/billing.py").read_text(encoding="utf-8"), (repo / "app/billing_models.py").read_text(encoding="utf-8"), (repo / "tests/test_billing.py").read_text(encoding="utf-8"), (repo / "tests/browser_billing.py").read_text(encoding="utf-8")
sql = rows_of("migrations/billing/001_subscription.sql")
INVENTORY = c.fact(inventory=dict(
    routes=len(re.findall(r"^@router\.(get|post|put|patch|delete)\(", billing_py, re.M)), classes=len(re.findall(r"^class ", models_py, re.M)), tables=sum(1 for l in sql if l.startswith("CREATE TABLE")),
    policies=sum(1 for l in sql if l.startswith("CREATE POLICY")), triggers_pg=sum(1 for l in sql if l.startswith("CREATE TRIGGER")), triggers_sqlite=models_py.count("CREATE TRIGGER IF NOT EXISTS"),
    tests=len(re.findall(r"^def test_\w+\(", tests_py, re.M)), journeys=len(re.findall(r"^def test_\w+\(", browser_py, re.M))))["inventory"]
assert (INVENTORY["routes"], INVENTORY["classes"], INVENTORY["tables"], INVENTORY["policies"], INVENTORY["triggers_pg"], INVENTORY["triggers_sqlite"], INVENTORY["tests"], INVENTORY["journeys"]) == (6, 4, 5, 9, 5, 10, 5, 1), INVENTORY
assert 'PLANS = {"sandbox-starter": ("Starter (sandbox)", 30, 20), "sandbox-team": ("Team (sandbox)", 30, 100), "sandbox-scale": ("Scale (sandbox)", 30, 500)}' in models_py, "the sandbox plans moved"
CONTRACT = "\n".join(rows_of("migrations/billing_contract.py"))
assert "def billing_installed(conn)" in CONTRACT and ") == [1]" in CONTRACT and "[1, 2]" not in CONTRACT, "the billing contract moved"
ABSENT = c.fact(absent=dict(
    operator=git(repo, "grep", "-c", "/operator", "--", "app", check=False).strip() or "0", proration_dunning=git(repo, "grep", "-i", "-c", "-E", "proration|dunning", "--", "app", "migrations", check=False).strip() or "0",
    invoice_tables=sum(1 for p in (repo / "migrations").rglob("*.sql") if re.search(r'CREATE TABLE [a-z_."]*(invoice|payment|refund|credit|tax)', p.read_text(encoding="utf-8"), re.I)),
    gate_callers=git(repo, "grep", "-l", "-E", "work_grants|WorkGrant|grant_work", "--", "app", check=False).strip().split("\n")))["absent"]
assert ABSENT["operator"] == "0" and ABSENT["proration_dunning"] == "0" and ABSENT["invoice_tables"] == 0 and sorted(ABSENT["gate_callers"]) == ["app/billing.py", "app/billing_models.py"], ABSENT
led_row = c.rows[c._line("| AD-59 |")]
assert led_row.endswith("| OPEN |"), led_row[-40:]
assert any(r.startswith("| Thanh toán: PSP, hóa đơn, thuế |") for r in c.rows) and any(r.startswith("| SAA-05 ở sandbox (AD-08") for r in c.rows), "owner row or risk row moved"
assert not any(line.startswith(f"### {CODE} · ") for line in c.rows), "AD-59 already has a sheet"
assert any(line.startswith("### AD-35 ") for line in c.rows), "the sheet of AD-35 must still be in section 8"
assert (TT / "r115-ad59-inventory.txt").exists()
SHEET = S.sheet(AT, DAY, RUN, PREFIX, PREV, HEADFULL, LOCK, NEXT, V["ndec"], V["nsrc"], INVENTORY)
assert len(SHEET) == 23 and SHEET[6] == "| Trường | Nội dung |" and SHEET[22].startswith("| 15. Stop, rollback, handoff |"), (len(SHEET), SHEET[6], SHEET[22][:40])
assert [line[2:line.index(".")].strip() for line in SHEET[8:]] == [str(n) for n in range(1, 16)]
assert all("{" not in line and "}" not in line for line in SHEET)
FIELD_WIDTHS = [len(S.field_body(SHEET, n)) for n in (10, 11)]  # a new sheet counts as wholly added in this run: fields 10 and 11 must fit the review caps by themselves
assert FIELD_WIDTHS[0] <= SL["caps"][0] and FIELD_WIDTHS[1] <= SL["caps"][1], FIELD_WIDTHS
SHEET_CHARS = c.fact(field10=FIELD_WIDTHS[0], field11=FIELD_WIDTHS[1], sheet_chars=sum(len(x) for x in SHEET))
c.add_brief(SHEET + [""])
h = c._line(f"### {CODE} · ")
assert c.rows[h - 1] == "" and c.rows[h + 23] == "" and c.rows[h + 24].startswith("## 9. Milestone hiện tại và tiêu chí") and c.rows[h - 2].startswith("| 15. Stop, rollback, handoff |"), (c.rows[h - 2][:40], c.rows[h + 24][:40])

# --- archive: the journal row, 7 design decisions (part B), 3 sources (part C), one measurement -------------------------------------
JOURNAL = (
    f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt (sau tám lượt có khóa kể từ review lần thứ {N['prev_review_no']}, không lượt nào thất bại hay không có khóa ở giữa; tám lượt {V['first']} đến {V['last']} giữ khóa {V['total']} phút, số lấy bằng script trong chính lượt và kiểm lại bằng script riêng). "
    f"Nhận xét chính: AD-60 đóng ở mức L3 trong lab sau tám lượt của một hạng mục; phiên lượt {V['last']} đứng {V['stall']} phút trước khi lấy khóa; {V['scripts']} script trợ giúp mới trong tám lượt; ba lỗi ghi sổ trong cửa sổ (dòng «Lịch» của lượt 107, nhãn giờ của lượt 98, dòng nhật ký 5 ô của lượt 113); năng lực AI đứng yên; các số «ký tự» của các review trước là byte. "
    f"Rồi mở `{ITEM}` bằng phiếu 15 trường ở mục 8 trước khi viết mã (ba phần sandbox, hai phần chờ chủ dự án), {V['ndec']} quyết định ở lưu trữ phần B, {V['nsrc']} nguồn ở phần C; sửa câu số ở khối rà 32 lần thứ ba của mục 9 bằng phép thay có đối chiếu. Không đổi mã, không chạy test, không gọi mô hình. "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), tác tử trả lời khi khóa mới {AGENT_AGE} phút; ba nhận xét của nó kiểm bằng lệnh: một câu sai số (đã sửa), hai không phải lỗi. Tự gây trong lượt này: công cụ đo mô hình của lượt 114 (tên tệp cố định `AD-60u`) được gọi ở đầu lượt nên ghi đè hai tệp đo của lượt 114 bằng phép đo của lượt này (cùng 0 lần gọi, mốc giờ mới); thay bằng `$W/tmp/r115_model.py` ngay trong lượt. Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt, lượt thứ {words(V['ordinal'])} liên tiếp, mở {GAP} phút sau khi lượt {N['prev']} nhả khóa. "
    f"| commit sổ và lưu trữ của lượt này (không đổi mã) | không chạy test (cây mã bằng cây của sàn `{FLOOR_TREE}`: {F1V[0]} thu thập, {F1V[1]} đạt, {F1V[2]} bỏ qua, {F1V[3]} subtest, đo ở lượt 110; bộ đầy đủ có PostgreSQL đo ở lượt 113: {V['pg']['pg_passed']} đạt, {V['pg']['pg_failed']} lỗi đã biết của AD-44, {V['pg']['pg_skipped']} bỏ qua); `$W/evidence/AD-60/review14-facts.json`; `$W/evidence/AD-59/`; `$W/logs/{PREFIX}-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: mã phần một của `{ITEM}` (giá giả định và hóa đơn, thuế là dữ liệu) theo phiếu |")
MEASURE = (
    f"| Cửa sổ tám lượt của review quản trị lần thứ {REVIEW_NO} (lượt {V['first']} đến {V['last']}), đo bằng script từ bảng lượt của lưu trữ phần A, từ Git và từ tệp của sổ tại hai commit, kiểm lại bằng script riêng; lượt {AT} ngày {DAY} | "
    f"tám lượt giữ khóa {V['total']} phút ({HOURS} giờ) theo dòng nhật ký, {V['hold_sum']} phút tính từ lúc lấy khóa tới lúc nhả: trung bình {V['mean']}, dài nhất {V['longest']} (lượt {V['longest_run']}), ngắn nhất {V['shortest']} (lượt {V['shortest_run']}); {V['over20']} lượt trên {V['thresholds'][0]} phút, {V['over30']} trên {V['thresholds'][1]}, {V['over60']} quá {V['thresholds'][2]}; "
    f"cửa sổ trước (lượt 99 đến 106) {V['previous'][0]} phút, trung bình {V['previous'][1]}, {V['previous'][6]} lượt quá {V['thresholds'][2]}; khoảng trống giữa các lượt từ {V['gap_min']} tới {V['gap_max']} phút; phiên lượt {V['last']} đứng {V['stall']} phút trước khi lấy khóa; đồng hồ của cửa sổ {V['window_clock'][0]} tới {V['window_clock'][1]} ({WHOURS} giờ); "
    f"{V['commits']} commit ({K['code']} chạm `app/` hoặc `migrations/`, {K['docs']} chỉ tài liệu ghi chép): cộng theo từng commit thêm {A['docs/+']} dòng dưới `docs/`, {A['tests/+']} dưới `tests/`, {A['migrations/+']} dưới `migrations/`, {A['app/+']} dưới `app/`; "
    f"bộ mặc định {F0V[0]} lên {F1V[0]} thu thập ({F0V[1]} lên {F1V[1]} đạt, {F0V[2]} lên {F1V[2]} bỏ qua); bộ đầy đủ có PostgreSQL ở lượt 113: {V['pg']['pg_passed']} đạt, {V['pg']['pg_failed']} lỗi đã biết, {V['pg']['new']} lỗi mới, {V['pg']['pg_skipped']} bỏ qua; hành trình trên nhánh lab {V['journeys']['runnable_files']} tệp, {V['journeys']['jl_passed']} đạt, {V['journeys']['jl_failed']} lỗi, {V['journeys']['jl_skipped']} bỏ qua; "
    f"{V['log_words']['journey']} tệp lượt chạy hành trình, {V['log_words']['dry']} lần chạy thử script chốt; {V['scripts']} script trợ giúp mới; {V['model_files']} tệp đo của 8 lượt ghi 0 lần gọi mô hình; "
    f"sổ {V['ledger_bytes'][0]} xuống {V['ledger_bytes'][1]} byte ({V['ledger_chars'][0]} xuống {V['ledger_chars'][1]} ký tự), lưu trữ {V['archive_bytes'][0]} lên {V['archive_bytes'][1]} byte ({V['archive_chars'][0]} lên {V['archive_chars'][1]} ký tự); số ở `$W/evidence/AD-60/review14-facts.json` và `$W/evidence/AD-59/verify-115.json` |")
for row in (JOURNAL, MEASURE):
    assert row.count(" | ") == (5 if row is JOURNAL else 1) and "{" not in row, row[:60]
c.journal(JOURNAL)
for row in reversed(S.decision_rows(DAY)):
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.decision(row)
for row in reversed(S.source_rows(DAY)):
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.source(row)
c.measure(MEASURE)

# --- the ledger: item row, item summary, owner row, counters, schedule, milestone, previous run, current work, next work, checkpoint -------------
i = c._line(f"| {CODE} |")
row59 = c.rows[i]
trust_text(row59)
c.rows[i] = row59[:-len("| OPEN |")].rstrip() + (
    f". Mở bằng phiếu 15 trường ở mục 8 ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã; ba phần sandbox: giá giả định và hóa đơn; xem trước tính tiền theo tỷ lệ, dùng thử và tín dụng; cổng thanh toán giả định với hoàn tiền và nhắc nợ; "
    f"hai phần chờ chủ dự án: bảng điều khiển `/operator/*` và nối cổng cấp việc vào đường điều phối thật; quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |")
items_after = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items_after)
DONE = tally["DONE"]
assert (len(items_after), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 25, 33, 1, 3), (len(items_after), tally)
c.items(len(items_after), DONE)
c.fact(tally_after=dict(tally))
c.replace("| Hạng mục của vòng tự động |", f"| Hạng mục của vòng tự động | {len(items_after)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
c.pipe("| Chờ chủ dự án |",
       f"Thêm từ lượt {AT} ngày {DAY} (`AD-59`, phần ngoài tín hiệu nghiệm thu của SAA-05): khi có nhà cung cấp thanh toán thì một lần đổi gói giữa kỳ tính tiền theo tỷ lệ kiểu gì (tính ngay, ghi vào hóa đơn kế tiếp hay không tính) và chính sách hoàn tiền của các gói thật; "
       f"ba phần sandbox (giá giả định và hóa đơn; xem trước tính tiền theo tỷ lệ với dùng thử và tín dụng; cổng thanh toán giả định) không chờ các quyết định này; bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chỉ mở khi có quyết định")
c.counters(*NEW_COUNTERS, NEW_NOTE)
trust_text(lich)
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại", lich)
assert ACTIVE and (ACTIVE.group(2), ACTIVE.group(3), ACTIVE.group(7), ACTIVE.group(1)) == (str(values[0] - 1), str(values[0]), words(V["ordinal_before"]), STATUS), ACTIVE and ACTIVE.groups()
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(2) == words(values[1]), (TOTALS and TOTALS.groups(), words(values[1]))
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
for old, new in (
        (CHECKED.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {words(V['ordinal'])} liên tiếp báo hoạt động trở lại"),
        (TOTALS.group(0), f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (sched.group(0), f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ {REVIEW_NO}), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} ")):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
if TALLY_DELTA:
    assert lich.count(f"{words(values[3])} lượt không có khóa") == 1, words(values[3])
    c.swap("| Lịch |", f"{words(values[3])} lượt không có khóa", f"{words(values[3] + TALLY_DELTA)} lượt không có khóa")
ms = c.rows[c._line("| Milestone |")]
MS = re.search(r"Review quản trị sau tám lượt có tiến triển: lần thứ (\d+) viết ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}), (.+?) \(lưu trữ phần A\)\.", ms)
assert MS and MS.group(1) == str(N["prev_review_no"]) and MS.group(4).count(", lần thứ ") == 2, (MS and MS.groups())  # three earlier reviews listed: the oldest one drops out
c.swap("| Milestone |", MS.group(0), f"Review quản trị sau tám lượt có tiến triển: lần thứ {REVIEW_NO} viết ở lượt {AT} ngày {DAY}, lần thứ {MS.group(1)} ở lượt {MS.group(2)} ngày {MS.group(3)}, {MS.group(4).rsplit(', lần thứ ', 1)[0]} (lưu trữ phần A).")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{CODE}` (mở, IN_PROGRESS), không gọi mô hình. Lượt có đồng thời review 8 và việc mở hạng mục, không chạy lại test (cây mã bằng cây của sàn `{FLOOR_TREE}`; chỉ sổ và lưu trữ đổi). "
    f"Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt (sau tám lượt có khóa kể từ review lần thứ {N['prev_review_no']}, không lượt nào thất bại hay không có khóa ở giữa): tám lượt {V['first']} đến {V['last']} giữ khóa {V['total']} phút, trung bình {V['mean']}, dài nhất {V['longest']} (lượt {V['longest_run']}), ngắn nhất {V['shortest']} (lượt {V['shortest_run']}); "
    f"AD-60 đóng ở mức L3 trong lab; phiên lượt {V['last']} đứng {V['stall']} phút trước khi lấy khóa; {V['scripts']} script trợ giúp mới; ba lỗi ghi sổ trong cửa sổ; bộ đếm «từ review 8» đặt lại; số liệu kiểm lại bằng script riêng (hai khác biệt về cách đo: byte so với ký tự, cộng theo từng commit so với từ commit gốc). "
    f"Rồi mở `{CODE}` bằng phiếu 15 trường ở mục 8 trước khi viết mã (trường 10 {SHEET_CHARS['field10']} ký tự, trường 11 {SHEET_CHARS['field11']} ký tự, trong thước 700 và 500), {V['ndec']} quyết định thiết kế ở lưu trữ phần B, {V['nsrc']} nguồn ở phần C; kiểm kê bằng lệnh: {INVENTORY['routes']} thao tác API, {INVENTORY['classes']} lớp mô hình, {INVENTORY['tables']} bảng, {INVENTORY['policies']} chính sách dòng, {INVENTORY['triggers_pg']} trigger PostgreSQL, {INVENTORY['tests']} hàm phép thử, {INVENTORY['journeys']} hành trình Chromium. "
    f"Sửa câu số ở khối rà 32 lần thứ ba của mục 9 bằng phép thay có đối chiếu ({RA['ra32_rows']} lượt có khóa {RA['ra32_total']} phút, {RA['ra32_rows'] - len(RA['ra32_failed'])} lượt có tiến triển {RA['ra32_progress_minutes']} phút). "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc; {V['agents']['reader']} token và {V['agents']['reader_tools']} lần dùng công cụ); hai tác tử nữa làm việc nghiên cứu: kiểm kê module thanh toán ({V['agents']['inventory']} token, {V['agents']['inventory_tools']} lần dùng công cụ) và dựng script lấy số liệu ({V['agents']['facts']} token, {V['agents']['facts_tools']} lần dùng công cụ); mọi việc diễn tập trên bản sao trước khi lấy khóa. Tự gây trong lượt: công cụ đo mô hình của lượt 114 ghi đè hai tệp đo của lượt 114 (cùng 0 lần gọi, mốc giờ mới); thay bằng `$W/tmp/r115_model.py`. "
    f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt, lượt thứ {words(V['ordinal'])} liên tiếp |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{CODE}` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY}: phiếu 15 trường ở mục 8 lập trước khi viết mã (ba phần sandbox: giá giả định và hóa đơn; xem trước tính tiền theo tỷ lệ, dùng thử và tín dụng; cổng thanh toán giả định với hoàn tiền và nhắc nợ; hai phần chờ chủ dự án: bảng điều khiển `/operator/*`, nối cổng cấp việc vào đường điều phối thật; chưa viết mã). "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã phần một (giá giả định và hóa đơn, thuế là dữ liệu) theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
OPEN59 = re.search(r"`AD-59` \(phần ngoài tín hiệu nghiệm thu của SAA-05\) còn mở; `AD-60` đóng ở mức L3 trong lab ở lượt 114 \((\d\d:\d\d) ngày (\d\d/\d\d/\d{4})\);", vk)
REVOLD = re.search(r"Review quản trị lần thứ (\d+) viết ở đầu lượt (\d+) \(sau tám lượt có khóa kể từ review lần thứ (\d+), không lượt nào thất bại hay không có khóa ở giữa\), lần thứ (\d+) mở ở đầu lượt (\d+) "
                   r"\(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 lần thứ ba ở đầu lượt (\d+), lần kế ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt (\d+)\)\.", vk)
assert OPEN59 and REVOLD and [int(REVOLD.group(n)) for n in range(1, 9)] == [N["prev_review_no"], FIRST, N["prev_review_no"] - 1, REVIEW_NO, RUN, 99, NEXT_R32, FIRST], (OPEN59 is not None, REVOLD and REVOLD.groups())
PLAN = re.search(r"Việc kế: lượt 115 mở bằng review quản trị lần thứ 14 \(.*?\), rồi mở `AD-59` \(phần ngoài tín hiệu nghiệm thu của SAA-05 trong sandbox\) bằng phiếu 15 trường ở mục 8 trước khi viết mã, cùng quyết định thiết kế ở lưu trữ phần B \(mẫu `\$W/tmp/r76\.py`\);", vk)
assert PLAN, "the «Việc kế» head moved"
for old, new in (
        (OPEN59.group(0), f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt {AT} ngày {DAY}, {V['ndec']} quyết định ở lưu trữ phần B; `AD-60` đóng ở mức L3 trong lab ở lượt 114 ({OPEN59.group(1)} ngày {OPEN59.group(2)});"),
        (REVOLD.group(0), f"Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt {RUN} (sau tám lượt có khóa kể từ review lần thứ {N['prev_review_no']}, không lượt nào thất bại hay không có khóa ở giữa), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
                          f"lần rà 32 lần thứ ba ở đầu lượt 99, lần kế ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt {RUN})."),
        (PLAN.group(0), f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `AD-59` và viết mã phần một (giá giả định và hóa đơn, thuế là dữ liệu) theo phiếu ở mục 8 (review 8 lần thứ {REVIEW_NO} viết ở đầu lượt {RUN}; `AD-59` mở bằng phiếu ở lượt {AT} ngày {DAY}; mẫu `$W/tmp/r115.py` cho lượt có review 8 kèm mở hạng mục, `$W/tmp/r76.py` cho lượt chỉ mở hạng mục, `$W/tmp/r77.py` cho lượt viết mã của một hạng mục đã mở);")):
    c.swap(VK, old, new)
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2  # the segment of the previous run opens here; it holds «; » inside its parentheses
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): review quản trị lần thứ {REVIEW_NO} (tám lượt {V['first']} đến {V['last']} giữ khóa {V['total']} phút, kiểm bằng script riêng), mở `AD-59` bằng phiếu 15 trường ở mục 8 trước khi viết mã ({V['ndec']} quyết định ở lưu trữ phần B, {V['nsrc']} nguồn ở phần C), sửa câu số ở khối rà 32 lần thứ ba của mục 9, không đổi mã, không chạy test")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 115 mở bằng review quản trị lần thứ 14 .*?thách thức phản biện ở lưu trữ phần E\)\.", cp)
BEGIN = re.search(r"Bắt đầu bằng: review quản trị lần thứ 14 ở đầu lượt 115 .*?\$W/tmp/r114\.py` \(lượt ghi của một lần đóng\)\.", cp)
LISTEND = "sửa dòng cũ cần chủ dự án cho phép sửa một dòng đã commit của lưu trữ)."
assert PRIO and BEGIN and cp.count(LISTEND) == 1, (bool(PRIO), bool(BEGIN), cp.count(LISTEND))
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (PRIO.group(0), f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `AD-59` (đang IN_PROGRESS; mở bằng phiếu 15 trường ở mục 8 ở lượt {AT} ngày {DAY}, trước khi viết mã; review 8 lần thứ {REVIEW_NO} đã viết ở đầu lượt {RUN}) và viết mã phần một (giá giả định và hóa đơn, thuế là dữ liệu; migration `migrations/billing/002_invoicing.sql`, `migrations/billing_contract.py` nhận `[1, 2]`, phép thử `tests/test_billing_invoicing.py`) theo phiếu, mẫu `$W/tmp/r77.py` cho lượt viết mã của một hạng mục đã mở; "
                        f"rồi giao diện của phần một, rồi phần hai và phần ba theo phiếu; bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chỉ mở khi chủ dự án quyết (các câu hỏi giữ nguyên ở dòng «Chờ chủ dự án»). `AD-60` đóng ở mức L3 trong lab ở lượt 114 (22:21 ngày 15/12/2026; phiếu, kết quả và thách thức phản biện ở lưu trữ phần E)."),
        (LISTEND, LISTEND + f" Lượt {RUN} sửa một câu số ở khối rà 32 lần thứ ba của mục 9 bằng phép thay có đối chiếu ({RA['ra32_rows']} lượt có khóa {RA['ra32_total']} phút, {RA['ra32_rows'] - len(RA['ra32_failed'])} lượt có tiến triển {RA['ra32_progress_minutes']} phút; xem review 8 lần thứ {REVIEW_NO} ở lưu trữ phần A)."),
        (f"Lần review 8 kế (lần thứ {REVIEW_NO}) ở đầu lượt {RUN}, lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}", f"Lần review 8 kế (lần thứ {NEXT_REVIEW_NO}) ở đầu lượt {NEXT_REVIEW_RUN}, lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32}"),
        (BEGIN.group(0), f"Bắt đầu bằng: phiếu `AD-59` ở mục 8 (trường 8 và trường 10 của phần một), quyết định thiết kế ở lưu trữ phần B, `$W/tmp/r115-ad59-inventory.txt` (bản kiểm kê), `app/billing.py`, `app/billing_models.py`, `migrations/billing/001_subscription.sql`, `migrations/billing_contract.py`, `tests/test_billing.py`, "
                         f"`$W/tmp/r77.py` (lượt viết mã của một hạng mục đã mở), `$W/tmp/r92.py` (mã phần một của AD-60: phép thử cháy trước, migration, fingerprint)."),
        (f"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi", f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi"),
        (f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {RUN}", f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ {NEXT_REVIEW_NO}) ở đầu lượt {NEXT_REVIEW_RUN}" in c.rows[c._line(CP)]
c.lesson(f"Khi ghi một tổng kèm số phần tử và số trung bình, lấy cả ba bằng cùng một phép tính và ghi rõ tập nào đã cộng: lần rà 32 thứ ba ghi «31 lượt có tiến triển giữ khóa 1212 phút, trung bình 38» trong khi tổng và trung bình là của {RA['ra32_rows']} lượt có khóa (bản đọc trọn sổ của lượt {RUN} chỉ ra; sửa ở lượt {RUN}). "
         f"Và một phép đo phải ghi đúng đơn vị: các số «ký tự» của sổ và lưu trữ ở các review tới lần thứ {N['prev_review_no']} là byte UTF-8; từ lượt {RUN} ghi cả byte và ký tự, và số liệu của một lần review lấy bằng một script rồi kiểm bằng một script khác không chung mã. Lượt {RUN}.")
FACTS = {"run": RUN, "at": AT, "day": DAY, "item": CODE, "kind": "review 8 + item opened by sheet (no code, no test)", "head": H, "calls": CALLS, "app": APPF, "lock": LOCKFULL.group(0), "gap": GAP, "prev_release": PREV_RELEASE,
         "counters_before": values, "counters_after": NEW_COUNTERS, "new_note": NEW_NOTE, "tally_delta": TALLY_DELTA, "agent_age": AGENT_AGE, "lines": len(WRAPPED), "agents": V["agents"],
         "items": {"total": len(items_after), "done": DONE, "tally": dict(tally)}, "inventory": INVENTORY, "absent": ABSENT, "sheet": SHEET_CHARS, "decisions": V["ndec"], "sources": V["nsrc"],
         "review": N, "facts": V,
         "review_chars": [len(x) for x in REVIEW], "remarks": {"R1": "explained by review 9 itself", "R2": "366 minutes is right by the two clock readings with seconds", "R3": "repaired in section 9"}, "ra32": RA,
         "next_run": NEXT, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32}
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"closing-facts-{RUN}.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    (EVIDENCE / "verify-115.json").write_text(json.dumps(VV, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if TALLY_DELTA:
        (W / "logs" / "run-tally.folded").write_text(str(len(tally_lines)) + "\n", encoding="utf-8")
print(c.write())
