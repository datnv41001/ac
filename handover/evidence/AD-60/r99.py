"""Run 99: review 8 no. 12 and the third 32-run review at the head of the run (both were due at the start of run 98, which failed by the
clock), then the stale ledger rows the reviews found, corrected by asserted swaps. No code changes and no test run: the code tree is the
tree of the floor. The script writes the review note into archive part A above review 11, the roadmap block into ledger section 9 after
the second ra-32 block, the journal row, two decisions and one lesson; resets both counters; moves the next-work rows to run 100.
Usage: r99.py <repo> <W> [--dry]"""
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

PREFIX, PREV, ITEM = "AD-60h", "774c4d2", "AD-60"
EVIDENCE = W / "evidence" / "AD-60"
c = Closing(repo, W, DRY, "r99")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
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


def tally_of(rows):
    return Counter(r.rstrip().split("|")[-2].strip() for r in rows if re.match(ITEM_ROW, r))


# --- facts: Git, the lock, the model, the automation -----------------------------------------------------------------------------------------
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
LOCKDATE, LOCKSEC = c.fact(lock_date=LOCKFULL.group(1), lock_seconds=LOCKFULL.group(2))["lock_date"], LOCKFULL.group(2)
LOCK = c.fact(lock_at=LOCKSEC[:5])["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60g-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKSEC) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
AGENT_CLOCK = "21:43:02"  # the `date` read right after the read-only agent of this run returned
AGENT_AGE = c.fact(agent_age=(seconds(AGENT_CLOCK) - seconds(LOCKSEC)) // 60)["agent_age"]
assert AGENT_AGE == 5, AGENT_AGE
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [98, 96, 2, 27, 7, 31], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) "
                  r"\(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) "
                  r"\(lần thứ hai\), lần kế ở đầu lượt (\d+) \(lượt 71 và lượt 98 thất bại dời thêm hai lượt; sửa ở lượt 98\)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("11", "12", "99", "99"), sched and sched.groups()
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
assert c.rows[c._line("| Lượt có tiến triển từ lần rà 32 gần nhất |")].split("|")[3].strip() == "Chỉ sau một lần rà 32; review 8 không đổi số này"
RUN = values[0] + 1
assert RUN == 99 == int(sched.group(5)) == int(sched.group(8))
REVIEW_NO, PREV_REVIEW_NO, FAILED = int(sched.group(4)), int(sched.group(3)), 98
NEXT_REVIEW_NO, NEXT_REVIEW_RUN, NEXT_R32, RA_NO = REVIEW_NO + 1, RUN + 8, RUN + 32, 3
assert (REVIEW_NO, NEXT_REVIEW_NO, NEXT_REVIEW_RUN, NEXT_R32) == (12, 13, 107, 131)
N = c.fact(run=RUN, prev=values[0], failed_run=FAILED, next_run=RUN + 1, review_no=REVIEW_NO, prev_review_no=PREV_REVIEW_NO, next_review_no=NEXT_REVIEW_NO,
           next_review_run=NEXT_REVIEW_RUN, ra_no=RA_NO, next_ra_no=RA_NO + 1, next_r32=NEXT_R32, since8=values[4], since32=values[5], counters=values,
           rec8_run=90, rec32_run=65, g10_run=74, pg_run=73, schedule_minutes=15, active_since=89, red_runs=[94, 95, 96, 97], old_reviews=[8, 9, 10, 11])
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = tally_of(c.rows)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 23, 35, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
TALLY = c.tally_folded()["tally"]
assert TALLY == values[3] == 27, TALLY
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
assert (EN, ST) == (1, "active"), (EN, ST)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], 0, 0]
NEW_NOTE = f"Sau review quản trị lần thứ {REVIEW_NO}; review gần nhất ở đầu lượt {AT} ngày {DAY}"
WRAPPED = (W / "tmp" / "r99-ledger-wrap.txt").read_text(encoding="utf-8").split("\n")
LINES_READ = c.fact(lines_read=len([r for r in WRAPPED if r.strip()]), lines_wrapped=len(WRAPPED) - (1 if WRAPPED and WRAPPED[-1] == "" else 0))["lines_read"]
assert LINES_READ == 413 and len(WRAPPED) - (1 if WRAPPED and WRAPPED[-1] == "" else 0) == 490, LINES_READ

# --- the ledger at two older commits: floors, items, lessons (for the two windows) -------------------------------------------------------
hist = [line.split() for line in git(repo, "log", "--format=%h %ad", "--date=format:%Y-%m-%d %H:%M", "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()]


def commit_before(limit):
    return next(h for h, d, t in hist if f"{d} {t}" < limit)


def when(h):
    return next(f"{d} {t}" for hh, d, t in hist if hh == h)


REC8, REC32 = c.fact(rec8=commit_before("2026-12-14 10:00"), rec32=commit_before("2026-12-13 08:35")).values()
assert "2026-12-14 09:50" <= when(REC8) < "2026-12-14 10:00" and "2026-12-13 08:27" <= when(REC32) < "2026-12-13 08:35", (when(REC8), when(REC32))


def rows_at(h, name):
    return git(repo, "show", f"{h}:{name}").splitlines()


def floor_at(rows):
    san = next(r for r in rows if r.startswith("| Sàn test |"))
    tree = re.search(r"trên cây (?:sạch )?`([0-9a-f]{7})`", san)
    m = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", san[tree.start():])
    return [tree.group(1)] + [int(m.group(n)) for n in (1, 2, 3, 4)]


def lessons_at(rows):
    return len([r for r in rows if re.match(r"^\d+\. ", r)])


F0, F32, F1 = floor_at(rows_at(REC8, "docs/AMC-AUTO-DEV-LEDGER.md")), floor_at(rows_at(REC32, "docs/AMC-AUTO-DEV-LEDGER.md")), floor_at(c.rows)
assert F1[0] == "26253da" and F1[1:] == [1232, 758, 474, 43], F1
T32, T8 = tally_of(rows_at(REC32, "docs/AMC-AUTO-DEV-LEDGER.md")), tally_of(rows_at(REC8, "docs/AMC-AUTO-DEV-LEDGER.md"))
L32, L8, L1 = (lessons_at(rows_at(h, "docs/AMC-AUTO-DEV-LESSONS.md")) for h in (REC32, REC8, PREV))
assert L1 == 146 and L32 < L8 < L1, (L32, L8, L1)
# --- the facts collected by script in run 98 ----------------------------------------------------------------------------------------------
FACTS = (W / "tmp" / "r98-review-facts.txt").read_text(encoding="utf-8")
assert (EVIDENCE / "review-facts-98.txt").read_bytes() == (W / "tmp" / "r98-review-facts.txt").read_bytes()
WIN = re.findall(r"minutes with the lock: total (\d+) \(([\d.]+) h\) \| mean (\d+) \| min (\d+) \| max (\d+) \| over 60: \[([0-9, ]*)\]", FACTS)
assert len(WIN) == 2


def win(n):
    total, hours, mean, short, long, over = WIN[n]
    return dict(total=int(total), hours=hours.replace(".", ","), mean=int(mean), min=int(short), max=int(long), over=sorted(int(x) for x in over.split(", ") if x))


W8, W32 = win(0), win(1)
RUNS = {}
for run, start, end, minutes, item in re.findall(r"run (\d+): 12-\d\d (\d\d:\d\d)-(\d\d:\d\d)\s+(\d+) min \| (AD-\d+)", FACTS):
    RUNS.setdefault(int(run), (start, end, int(minutes), item))
assert sorted(RUNS) == list(range(66, 98)), sorted(RUNS)
assert sum(RUNS[n][2] for n in range(91, 98)) == W8["total"] == 435 and W8["over"] == [93, 94, 97], W8
assert sum(RUNS[n][2] for n in range(66, 98)) == W32["total"] == 1212 and W32["over"] == [71, 90, 93, 94, 97], W32
LONG8, SHORT8 = max(range(91, 98), key=lambda n: RUNS[n][2]), min(range(91, 98), key=lambda n: RUNS[n][2])
assert (LONG8, SHORT8, RUNS[91][3], RUNS[91][0]) == (93, 92, "AD-57", "10:03")
ILINES = re.findall(r"^.*items: .*$", FACTS, re.M)
assert len(ILINES) == 2
I8, I32 = ({k: int(v) for k, v in re.findall(r"(AD-\d+) x(\d+)", line)} for line in ILINES)
assert I8 == {"AD-60": 6, "AD-57": 1} and sum(I32.values()) == 32 and len(I32) == 8, (I8, I32)
COM = re.search(r"commits since 2026-12-13 08:00 \(after rà 32 #2\): (\d+) \| since 2026-12-14 09:50 \(after review 8 #11\): (\d+)", FACTS)
A32M = re.search(r"lines added since 2026-12-13 08:30 by area: tests (\d+), app code (\d+), migrations (\d+), static (\d+), ledger docs (\d+), other docs (\d+)", FACTS)
A8M = re.search(r"lines added since 2026-12-14 09:51 by area: tests (\d+), app code (\d+), migrations (\d+), ledger docs (\d+), other (\d+)", FACTS)
SZ = re.search(r"ledger chars (\d+) \| archive chars (\d+) \| lessons chars (\d+)", FACTS)
TF = re.search(r"tests/test_influence_execution\.py: (\d+) test functions, \d+ skip markers?, (\d+) lines", FACTS)
RT = re.search(r"app/influence_execution\.py: (\d+) routes, (\d+) body models, (\d+) lines", FACTS)
MIG = re.findall(r"migrations/influence/00[2-6]_\w+\.sql: (\d+) tables, (\d+) policies, (\d+) functions", FACTS)
MODEL_RUNS = len(re.findall(r"AD-\d+[a-z]{1,2}: \d+", FACTS))
assert COM and A32M and A8M and SZ and TF and RT and len(MIG) == 5 and MODEL_RUNS == 40 and "files with a non-zero count: []" in FACTS, (bool(COM), len(MIG), MODEL_RUNS)
# the previous review, for the comparison of time: its own point 2
arows_text = c.archive
prev11 = re.search(r"2\. \*\*Thời gian\.\*\* Tám lượt giữ khóa (\d+) phút \(([\d,]+) giờ\): trung bình (\d+), dài nhất (\d+)", arows_text[arows_text.index("**Review quản trị sau tám lượt có tiến triển (lần thứ 11)"):])
assert prev11, "the minutes of review 11 must be readable"
FAILED_MIN = c.fact(failed_minutes=156)["failed_minutes"]
assert re.search(r"Lượt định kỳ 2026-12-14, 18:51 đến 21:27: `AD-60` \(IN_PROGRESS\)", c.rows[c._line("| Lượt trước |")])
assert re.search(r"18:51 đến 21:2[0-9] \| AD-60 \| Lượt có khóa mà không ra kết quả kiểm chứng", next(r for r in c.arows if "| AD-60 |" in r and "18:51 đến" in r)), "the journal row of run 98"
OVER90 = [n for n in range(90, 99) if (RUNS[n][2] if n in RUNS else FAILED_MIN) > 60]
assert OVER90 == [90, 93, 94, 97, 98], OVER90
# --- what the stale-row fixes rely on, read in the real files -----------------------------------------------------------------------------
assert not any(r.startswith("### AD-20 · ") for r in c.rows), "AD-20 would have a sheet"
PG = c.rows[c._line("| Bộ đầy đủ có PostgreSQL |")]
assert "chạy ở lượt 14:29 đến 15:20 ngày 13/12/2026 trên cây `3f627c5`" in PG and "1123 đạt, 3 lỗi, 4 bỏ qua" in PG and "3 phép thử đã biết của AD-44" in PG, PG[:300]
M2 = next(r for r in c.rows if "`AD-36` đóng ở lượt 00:10 ngày 12/12/2026, mức L2" in r)
J36 = [r for r in c.arows if r.startswith("| 2026-12-12, ") and r.split("|")[2].strip() == "AD-36"]
assert J36 and all(" đến 00:10 |" in r[:60] for r in J36), [r[:60] for r in J36]
assert "lượt 00:10 ngày 12/12/2026: gắn tên model cho giá OpenAI" in c.rows[c._line("| AD-36 |")]
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
for needle in ("`AD-58` hoàn tất ở `424b4f4` (trang `#/contracts`", "đóng ở mức L3 trong lab ở lượt 04:25 ngày 14/12/2026 (phiếu ở lưu trữ phần E). `AD-57`",
               "`AD-57` hoàn tất ở `8e5b88c` và `0bf2a1c`", "đóng ở mức L3 trong lab ở lượt 10:37 ngày 14/12/2026 (phiếu ở lưu trữ phần E)"):
    assert vk.count(needle) == 1, needle
assert c.rows[c._line("| AD-56 |")].count("dòng bổ sung của ma trận cho dòng 5 và hai sửa đổi của bộ nhận với hai phép thử hồi quy ở `00baf8e` (lượt 79, 00:36 ngày 14/12/2026)") == 1
assert c.rows[c._line("| Giai đoạn |")].count("AD-55 đóng ở lượt 01:59 ngày 13/12/2026") == 1
c.fact(decisions=6, sheet=15, charter=[49, 37, 24], families=4, stale_rows=8, stale_agent=3, san_old=6, kt_fix=0)
MUTS = c.fact(mutations=[5, 6, 6, 5, 4])["mutations"]
GROW = [F1[2] - F0[2], F1[3] - F0[3]]
V = c.fact(
    total8=W8["total"], hours8=W8["hours"], mean8=W8["mean"], min8=W8["min"], max8=W8["max"], over8=len(W8["over"]), over8_runs=W8["over"], window8=[91, 97],
    code_runs=[93, 97], long8=LONG8, short8=SHORT8, open8="10:03", items8=I8,
    total32=W32["total"], hours32=W32["hours"], mean32=W32["mean"], min32=W32["min"], over32=len(W32["over"]), window32=[66, 97], runs32=31, items32=I32,
    commits32=int(COM.group(1)), commits8=int(COM.group(2)),
    added32=dict(zip(("tests", "app", "mig", "static", "ledger", "other"), (int(x) for x in A32M.groups()))),
    added8=dict(zip(("tests", "app", "mig", "ledger", "other"), (int(x) for x in A8M.groups()))),
    ledger=int(SZ.group(1)), archive=int(SZ.group(2)), tests_fn=int(TF.group(1)), tests_lines=int(TF.group(2)), routes=int(RT.group(1)), bodies=int(RT.group(2)),
    app_lines=int(RT.group(3)), files=len(MIG), tables=sum(int(m[0]) for m in MIG), policies=sum(int(m[1]) for m in MIG), functions=sum(int(m[2]) for m in MIG),
    model_runs=MODEL_RUNS, floor0=F0, floor32=F32, floor1=F1, grow=GROW, prev_total=int(prev11.group(1)), prev_hours=prev11.group(2), prev_mean=int(prev11.group(3)),
    prev_long=int(prev11.group(4)), over90=len(OVER90), over90_runs=OVER90, windows9=9, items32_start=sum(T32.values()), done32_start=T32["DONE"],
    items8_start=sum(T8.values()), done8_start=T8["DONE"], lessons=[L32, L8, L1], skip_pct=round(F1[3] * 100 / F1[1]), mutations_total=sum(MUTS),
    red_test=4, pg_passed=1123, pg_failed=3, pg_skipped=4, cap10=700, cap11=500, screen=[1440, 820, 390], line_cap=60, stall=145, arrivals=7, pg_time="14:29 đến 15:20",
)
assert V["mutations_total"] == 26 and V["skip_pct"] == 38 and V["over8"] == 3 and V["over32"] == 5 and V["prev_total"] == 156 and V["prev_mean"] == 20, (
    V["mutations_total"], V["skip_pct"], V["over8"], V["prev_total"])
A8, A32 = V["added8"], V["added32"]
MUTTEXT = f"{MUTS[0]}/{MUTS[0]}, {MUTS[1]}/{MUTS[1]}, {MUTS[2]}/{MUTS[2]}, {MUTS[3]}/{MUTS[3]} và {MUTS[4]}/{MUTS[4]} đột biến bị bắt"

# --- review 8 no. 12 (archive part A, above review 11) ---------------------------------------------------------------------------------
REVIEW = [
    f"**Review quản trị sau tám lượt có tiến triển (lần thứ {REVIEW_NO}) · viết lúc {AT} ngày {DAY} ở đầu lượt {RUN} · do chính phiên làm việc tự viết, tự kiểm, chưa có người phản biện độc lập.**",
    f"Phạm vi: tám lượt định kỳ có tiến triển, từ lượt {V['window8'][0]} (mở lúc {V['open8']} ngày {DAY}) đến lượt này ({RUN}, mở lúc {LOCK} ngày {DAY}); một lượt có khóa mà không ra kết quả kiểm chứng ở giữa "
    f"(lượt {FAILED}, giữ khóa {FAILED_MIN} phút), nên lần review này muộn một lượt so với hẹn ở dòng «Lịch» của review lần thứ {PREV_REVIEW_NO}; hạng mục của bảy dòng trước lượt này: AD-60: {I8['AD-60']}; AD-57: {I8['AD-57']}. "
    f"Quy tắc là tám lượt có tiến triển sau một lần review, lượt thất bại không tính; lần này đủ tám lượt có tiến triển. Số lấy bằng script từ bảng lượt của phần A, từ Git và từ tệp của sổ tại ba commit "
    f"(commit ghi sổ của lượt {N['rec8_run']}, của lượt {N['rec32_run']} và HEAD trước lượt này): số liệu gom ở lượt {N['prev']} bằng `$W/tmp/r98_review_facts.py` (kết quả `$W/evidence/AD-60/review-facts-98.txt`), "
    f"số của sổ tại hai commit cũ đo lại trong lượt này. Chiến lược đã ghi ở lần rà 32 lần thứ ba (cùng lượt này, ở mục 9). "
    f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({LINES_READ} dòng bọc, không kể dòng trống); phiên làm việc in nguyên văn từng dòng mình sửa bằng script (`$W/tmp/r99_snippets.py`, `$W/tmp/r99_snippets2.py`) trước khi viết phép thay; "
    f"tác tử trả lời khi khóa mới {AGENT_AGE} phút. Ứng dụng báo lịch `enabled` {EN}, trạng thái `{ST}` ở đầu lượt {N['prev']} và lượt này.",
    f"1. **Giá trị đã tạo.** (a) AD-57 đóng ở mức L3 trong lab ở lượt {V['window8'][0]} bằng lượt chỉ có tài liệu (`8e5b88c`, `0bf2a1c`: `docs/SUPPORT-OPERATIONS.md`). "
    f"(b) AD-60 mở bằng phiếu 15 trường ở lượt {V['short8']} (sáu quyết định thiết kế tính đến lượt này), rồi có đủ mã của năm phần sau năm lượt viết mã (lượt {V['code_runs'][0]} đến {V['code_runs'][1]}): "
    f"{V['files']} migration (v2 đến v6) với {V['tables']} bảng, {V['policies']} chính sách và {V['functions']} hàm; {V['routes']} route trong `app/influence_execution.py`; {V['tests_fn']} hàm phép thử trong `tests/test_influence_execution.py`; "
    f"mỗi phần có đo đột biến ({MUTTEXT}). "
    f"(c) Bộ mặc định từ {F0[1]} phép thử thu thập ({F0[2]} đạt, {F0[3]} bỏ qua) ở commit ghi sổ của lượt {N['rec8_run']} lên {F1[1]} ({F1[2]} đạt, {F1[3]} bỏ qua, {F1[4]} subtest đạt) ở sàn của lượt {RUN - 2}: thêm {GROW[0]} đạt và {GROW[1]} bỏ qua, không phép thử nào khác đổi trạng thái. "
    f"(d) Chưa có người dùng thật nào được hỏi hay hưởng lợi; giá trị tới nay là khả năng kiểm trong lab. (e) Lượt {FAILED} không ra kết quả kiểm chứng (xem mục 2 và 10).",
    f"2. **Thời gian.** Bảy lượt trước lượt này giữ khóa {V['total8']} phút ({V['hours8']} giờ): trung bình {V['mean8']}, dài nhất {V['max8']} (lượt {V['long8']}, mã phần một của AD-60), ngắn nhất {V['min8']} (lượt {V['short8']}, mở hạng mục); "
    f"{V['over8']} lượt quá 60 phút (lượt {', '.join(str(n) for n in W8['over'][:-1])} và {W8['over'][-1]}). Cửa sổ trước dùng {V['prev_total']} phút cho tám lượt (review lần thứ {PREV_REVIEW_NO}), trung bình {V['prev_mean']}, không lượt nào quá 60: thời gian trung bình của một lượt ở cửa sổ này gấp ba. "
    f"Lượt {FAILED} giữ khóa {FAILED_MIN} phút mà không ra kết quả: phiên đứng {V['stall']} phút trong lúc chờ một tác tử chạy nền, {V['arrivals']} lượt kích hoạt định kỳ tới trong lúc đó. "
    f"Tám lượt không gọi mô hình (0 lượt gọi trong {V['model_runs']} lượt gần nhất có tệp đo).",
    f"3. **Vấn đề lặp lại.** (a) Lỗi chỉ hiện trên PostgreSQL lab ở mỗi module mới: lượt 96 phải gỡ đối tượng nháp của migration đã cài, sửa rồi ghi fingerprint lần hai, lượt 97 thiếu một route đọc một kết quả cho tới khi phép thử hành trình bắt; cùng dạng với review lần thứ 8 và 9. "
    f"(b) Phép thử đỏ vì kỳ vọng của người viết, không phải vì mã sai, ở {V['red_test']} trong bảy lượt (lượt 94, 95, 96 và 97); cùng dạng với review lần thứ 8 đến 11. "
    f"(c) Dòng lỗi thời của sổ dồn lại giữa hai lần review: {8} dòng sửa ở lượt này (xem mục 10), trong đó {3} dòng do tác tử đọc sổ của lượt này chỉ ra thêm (câu còn hẹn review lần này ở đầu lượt {FAILED} ở dòng «Việc kế»; hai câu của AD-05 còn nói dòng 5 thiếu phép thử). "
    f"(d) Lịch của ứng dụng hết là vấn đề: báo hoạt động trở lại liên tiếp từ lượt 89. (e) Mới, và nặng nhất: lượt {FAILED} mất {V['stall']} phút vì phiên chờ một tác tử chạy nền trong khi giữ khóa (bài học {L1}).",
    f"4. **Quá phức tạp.** Có, ở thời gian và ở ghi chép. Thời gian: {V['over8']} trong bảy lượt quá 60 phút, trung bình {V['mean8']} phút so với {V['mean32']} của cả cửa sổ 32 lượt; "
    f"`app/influence_execution.py` {V['app_lines']} dòng với {V['routes']} route và {V['bodies']} mô hình thân, `tests/test_influence_execution.py` {V['tests_lines']} dòng với {V['tests_fn']} hàm. "
    f"Ghi chép: {V['commits8']} commit từ review lần thứ {PREV_REVIEW_NO} đến HEAD trước lượt này, thêm {A8['tests']} dòng dưới `tests/`, {A8['app']} dưới `app/`, {A8['mig']} dưới `migrations/`, 0 dòng dưới `app/static`, {A8['ledger']} ở các tài liệu ghi chép; "
    f"sổ {V['ledger']} ký tự, lưu trữ {V['archive']} ký tự (đo ở lượt {N['prev']}). Thước ghi của review lần thứ 10 (tối đa {V['cap10']} ký tự ở trường 10 và {V['cap11']} ở trường 11 mỗi lượt) giữ nguyên.",
    f"5. **Đào sâu một trường hợp.** Có, một phần. AD-60 đã dùng {I8['AD-60']} lượt (mở hạng mục và năm lượt viết mã) mà chưa có trang nào: {V['routes']} route chỉ có phép thử ở API và SQL thô. "
    f"Mỗi phần một lượt viết mã là hợp lý; đáng xem lại là thứ tự: AD-58 có trang phần một hai lượt sau khi mã phần một xong, còn AD-60 dồn trang của cả năm phần tới sau mã phần năm. "
    f"Quyết định ở phần B: trang `#/influence` dựng theo một bảng màn hình ↔ route ↔ vai cho cả năm phần, mỗi lượt một phần trang.",
    f"6. **Chức năng quan trọng đang bị bỏ.** (a) Năng lực AI: 0 lượt gọi mô hình trong {V['model_runs']} lượt gần nhất có tệp đo (container `amc-auto-model` không chạy); XD-02 và đề xuất G-10 chờ chủ dự án kể từ lượt {N['g10_run']}. "
    f"(b) Vòng khách duyệt bản bàn giao (AD-42) và vòng đời run sau khi chia sẻ (AD-39). (c) Ma trận 49 module × tín hiệu nghiệm thu và 24 workflow × phép kiểm (AD-10 đến AD-13). "
    f"(d) Nhu cầu thị trường: chưa có bằng chứng nào (AD-20 chưa có phiếu; đề xuất G-8 chờ). (e) Hai lỗi thật đang mở: AD-53 (cần Linux) và AD-44 (ba phép thử của bản lịch sử). (f) Giao diện của năm phần của AD-60 chưa có. "
    f"(g) Bộ PostgreSQL đầy đủ chưa chạy lại từ lượt {N['pg_run']} ({V['pg_time']} ngày 13/12/2026 trên cây `3f627c5`: {V['pg_passed']} đạt, {V['pg_failed']} lỗi đã biết của AD-44, {V['pg_skipped']} bỏ qua), trong khi sau đó có bốn họ migration mới hoặc bổ sung (webhooks, quotes, support desk, PR & Influence): xếp chạy lại ở lượt đóng AD-60. "
    f"(h) Ghi để chủ dự án hoặc lần rà 32 sau quyết, chưa sửa ở lượt này: AD-52 ghi `OPEN` trong khi cả hạng mục chờ chủ dự án quyết; AD-29 đòi «Xác minh ở GitHub main trước» trong khi sổ ghi chưa đẩy lên GitHub cho tới khi chủ dự án yêu cầu.",
    f"7. **Test chỉ chứng minh fixture.** Mọi bằng chứng dùng tài khoản và dữ liệu tổng hợp trong lab. Đường dương của AD-60 mới chỉ được cho thấy bởi phép thử ở API và SQL thô; chưa có hành trình Chromium nào cho năm phần vì chưa có trang. "
    f"Trên SQLite {V['skip_pct']} phần trăm phép thử của bộ mặc định bị bỏ qua ({F1[3]} trên {F1[1]}): nhánh PostgreSQL lab của từng tệp mới đã chạy riêng ở lượt viết mã, nhưng bộ đầy đủ chưa chạy lại từ lượt {N['pg_run']}. "
    f"Về đột biến: mỗi phần của AD-60 đều được đo ({MUTTEXT}); ở lượt 96 một đột biến còn xanh tới khi tìm ra phép thử thật sự assert luật đó.",
    f"8. **Đơn giản hóa.** (a) Giữ: mô tả một lần mỗi lượt ở bảng lượt; mỗi module đi theo phiếu → mã → trang → tài liệu và đóng; quy định của review lần thứ 10 và review lần thứ 11. "
    f"(b) Một lượt giữ khóa tới {V['line_cap']} phút mà còn việc thì dừng ở trạng thái nhất quán và để phần còn lại sang lượt sau, thay vì kéo dài (lượt {V['long8']} giữ {V['max8']} phút). "
    f"(c) Trước khi viết trang của một hạng mục có nhiều route: lập bảng màn hình ↔ route ↔ vai cho cả hạng mục một lần, rồi mỗi lượt dựng một phần. "
    f"(d) Ghi chép: số liệu của một lần review gom bằng script ở lượt trước; dòng lỗi thời của sổ in nguyên văn bằng lệnh trong chính lượt sửa rồi mới viết phép thay có đối chiếu.",
    f"9. **Chuyển trọng tâm.** Không đổi: trang `#/influence` của năm phần (hành trình Chromium), tài liệu `docs/INFLUENCE-OPERATIONS.md`, đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ ở lượt đóng), rồi AD-59; AD-61 sau nhóm đó. "
    f"Khoảng trống lớn nhất vẫn là năng lực AI; đề xuất G-10 chờ chủ dự án kể từ lượt {N['g10_run']}.",
    f"10. **Đổi cách làm từ lượt này.** (1) Bài học của lượt {FAILED} áp dụng ngay: không chờ tác tử chạy nền khi đang giữ khóa; lượt này đọc `date` ngay khi tác tử trả lời (khóa mới {AGENT_AGE} phút). "
    f"(2) Hai bộ đếm đặt lại bằng hai lần review của lượt này: «từ review 8» và «từ lần rà 32»; lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN}, lần rà 32 lần thứ tư ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt). "
    f"(3) Tám dòng lỗi thời của sổ sửa lại bằng phép thay có đối chiếu: dòng «Milestone» (giờ đóng của AD-36 là 00:10 theo bảng lượt, dòng M2 của mục 9 và dòng AD-36; danh sách lần review), dòng AGY-03 và dòng SAA-05 ở mục 11 (AD-58 đã đóng; AD-59 đã có), "
    f"sáu câu đo cũ ở dòng «Sàn test» còn trỏ phiếu AD-57 và AD-58 «ở mục 8» trong khi hai phiếu đã sang lưu trữ phần E, khối M3 ở mục 9 (AD-55 không còn là việc còn lại), dòng AD-05 ở mục 7 và gạch đầu dòng AD-05 ở mục 9 (dòng 5 đã có phép thử từ khi AD-56 đóng), "
    f"và dòng «Việc kế» (còn hẹn review lần này ở đầu lượt {FAILED}). (4) Lượt {N['next_run']} dựng trang `#/influence` theo bảng màn hình ↔ route ↔ vai; ở lượt đóng `AD-60` chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ. "
    f"(5) Lượt này không đổi mã nên không chạy lại bộ mặc định: cây mã đúng bằng cây của sàn (`{F1[0]}`), fingerprint runtime `APPROVED` ở đầu lượt.",
]
assert len(REVIEW) == 12
c.review(REVIEW)
c.decision(f"| {DAY} | Trang `#/influence` của `AD-60` dựng theo một bảng màn hình ↔ route ↔ vai lập trước cho {V['routes']} route của năm phần, mỗi lượt một phần trang; ở lượt đóng hạng mục chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab; "
           f"một lượt giữ khóa tới {V['line_cap']} phút mà còn việc thì dừng ở trạng thái nhất quán | AD-60 đã có mã của năm phần sau {I8['AD-60']} lượt mà chưa có trang; {V['over8']} trong bảy lượt của cửa sổ giữ khóa quá 60 phút (trung bình {V['mean8']} phút so với {V['prev_mean']} của cửa sổ trước); "
           f"bộ PostgreSQL đầy đủ chưa chạy lại từ lượt {N['pg_run']} trong khi bốn họ migration đã thêm sau đó | Dồn trang của cả năm phần tới sau mã phần năm (đã để giao diện là phần bị bỏ lớn nhất của hạng mục); từng phần trang tự dựng mà không có bảng chung; giữ nhịp một việc mỗi lượt như cũ "
           f"| Bảng {V['routes']} route có thể thiếu một vai hoặc một màn hình: hành trình của lượt trang sẽ bắt; lượt chạy lại bộ đầy đủ giữ khóa lâu, nếu đỏ ở tệp lượt không chạm thì theo quy tắc đã có (tái lập điều kiện ranh giới, sửa gốc, không chạy lại để lấy xanh) "
           f"| Vòng tự động (quyết định kỹ thuật, đảo ngược được; chủ dự án có thể bác) |")
# --- the third 32-run review (ledger section 9, after the second block) ----------------------------------------------------------------
BLOCK = (
    f"**Rà 32 (lần thứ ba; ghi ở lượt {AT} ngày {DAY}; chi tiết ở review 8 lần thứ {REVIEW_NO} của lưu trữ phần A).** Lộ trình giữ thứ tự đã có: hoàn tất `AD-60` (trang `#/influence` của năm phần, tài liệu `docs/INFLUENCE-OPERATIONS.md`, đóng ở mức L3 trong lab), rồi `AD-59`, rồi `AD-61`; "
    f"sau đó AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5. Khoảng cách tới mục tiêu, theo thứ tự trọng yếu: năng lực AI vẫn đứng yên, chờ quyết định XD-02 và đề xuất G-10 (0 lượt gọi mô hình trong {V['model_runs']} lượt gần nhất có tệp đo, container `amc-auto-model` không chạy); "
    f"người dùng thật chưa có, mọi bằng chứng là trong lab với dữ liệu tổng hợp; nhu cầu thị trường vẫn chưa có bằng chứng nào, đề xuất G-8 chờ chủ dự án; nợ kiểm: bộ PostgreSQL đầy đủ chưa chạy lại từ lượt {N['pg_run']} ({V['pg_time']} ngày 13/12/2026 trên cây `3f627c5`), "
    f"sau đó bốn họ migration mới hoặc bổ sung, xếp chạy lại ở lượt đóng `AD-60`. Việc đã có trong cửa sổ: {V['runs32']} lượt có tiến triển (lượt {V['window32'][0]} đến {V['window32'][1]}) giữ khóa {V['total32']} phút ({V['hours32']} giờ), trung bình {V['mean32']}; "
    f"bảy hạng mục đóng ở mức L3 trong lab (AD-07, AD-08, AD-09, AD-19, AD-56, AD-58, AD-57); số hạng mục từ {V['items32_start']} lên {len(items)}, đã đóng từ {V['done32_start']} lên {DONE}; "
    f"bộ mặc định từ {F32[1]} phép thử thu thập ({F32[2]} đạt, {F32[3]} bỏ qua) ở commit ghi sổ của lượt {N['rec32_run']} lên {F1[1]} ({F1[2]} đạt, {F1[3]} bỏ qua); bài học từ {L32} lên {L1}. "
    f"Nhận xét về nhịp độ: mỗi module trong sandbox ít lượt; từ lượt {N['rec8_run']} {V['over90']} trong {V['windows9']} lượt giữ khóa quá 60 phút (lượt {', '.join(str(n) for n in OVER90[:-1])} và {OVER90[-1]}, trong đó lượt {FAILED} không ra kết quả), trung bình {V['mean8']} phút ở bảy lượt {V['window8'][0]} đến {V['window8'][1]}: "
    f"giữ một việc một lượt, dừng ở trạng thái nhất quán khi khóa tới {V['line_cap']} phút, và không dồn giao diện của một hạng mục tới sau phần mã cuối."
)
c.after("**Rà 32 (lần thứ hai", ["", BLOCK])
c.decision(f"| {DAY} | Lộ trình giữ thứ tự sau lần rà 32 lần thứ ba: hoàn tất `AD-60` (trang, tài liệu, đóng ở mức L3 trong lab), rồi `AD-59`, rồi `AD-61`; chạy lại bộ PostgreSQL đầy đủ và toàn bộ hành trình ở lượt đóng `AD-60` "
           f"| {V['runs32']} lượt có tiến triển của cửa sổ đóng {c.fact(closed32=DONE - V['done32_start'])['closed32']} hạng mục ở mức L3 trong lab (nhưng chưa có trang nào cho {V['routes']} route của AD-60); năng lực AI đứng yên vì chờ XD-02; bộ PostgreSQL đầy đủ chưa chạy lại từ lượt {N['pg_run']} trong khi bốn họ migration đã thêm sau đó "
           f"| Đổi thứ tự để làm phần năng lực AI trước (chờ quyết định chủ dự án, không tự quyết); dời việc chạy lại bộ đầy đủ tới hết giai đoạn (rủi ro lỗi chỉ hiện trên PostgreSQL ở migration đã cài) "
           f"| Một lượt chạy lại bộ đầy đủ giữ khóa lâu (lần trước {V['pg_time']}, 1123 đạt); nếu đỏ ở tệp lượt không chạm thì theo quy tắc đã có: tái lập điều kiện ranh giới, sửa gốc, không chạy lại để lấy xanh "
           f"| Vòng tự động (không đổi ưu tiên đã duyệt) |")
# --- the journal row ---------------------------------------------------------------------------------------------------------------------
c.journal(
    f"| 2026-12-14, {LOCK} đến {AT} | {ITEM} | Review quản trị lần thứ {REVIEW_NO} và lần rà 32 lần thứ ba viết ở đầu lượt (sau tám lượt có tiến triển kể từ review lần thứ {PREV_REVIEW_NO}, một lượt thất bại là lượt {FAILED} ở giữa; bảy lượt trước lượt này giữ khóa {V['total8']} phút, "
    f"{V['runs32']} lượt có tiến triển trước lượt này của cửa sổ 32 giữ khóa {V['total32']} phút; số liệu gom bằng script ở lượt {N['prev']}, số của sổ tại hai commit cũ đo lại trong lượt này). Nhận xét chính: thời gian trung bình của một lượt gấp ba cửa sổ trước ({V['mean8']} phút so với {V['prev_mean']}); "
    f"{V['routes']} route của AD-60 chưa có trang; năng lực AI đứng yên (0 lượt gọi mô hình trong {V['model_runs']} lượt gần nhất có tệp đo); lộ trình giữ thứ tự. Tám dòng lỗi thời của sổ sửa lại bằng phép thay có đối chiếu (xem review). Không đổi mã, không chạy test. "
    f"Sổ đọc trọn bởi một tác tử chỉ đọc ({LINES_READ} dòng bọc, không kể dòng trống), tác tử trả lời khi khóa mới {AGENT_AGE} phút; phiên in nguyên văn từng dòng mình sửa bằng script. "
    f"Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười một liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt {N['prev']} nhả khóa). "
    f"| commit sổ và lưu trữ của lượt này (không đổi mã) | không chạy test (cây mã bằng cây của sàn `{F1[0]}`: {F1[1]} thu thập, {F1[2]} đạt, {F1[3]} bỏ qua); `$W/evidence/AD-60/review-facts-98.txt`, `$W/logs/{PREFIX}-*` (không kể tệp chứa token) "
    f"| Lượt {N['next_run']}: trang `#/influence` của cả năm phần theo bảng màn hình ↔ route ↔ vai, rồi tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab |")

# --- the ledger: counters, schedule, previous run, item in progress --------------------------------------------------------------------
c.counters(*NEW_COUNTERS, NEW_NOTE)
trust_text(lich)
ACTIVE = re.search(r"ở đầu lượt 97 và lượt 98 \(lượt 98 mở lúc \d\d:\d\d, \d+ phút sau khi lượt 97 nhả khóa lúc \d\d:\d\d:\d\d\), lượt thứ mười liên tiếp báo hoạt động trở lại", lich)
assert ACTIVE and [int(x) for x in re.findall(r"\d+", ACTIVE.group(0))[:2]] == [97, 98]
for old, new in (
        (re.search(r"\(lần kiểm gần nhất \d\d/\d\d/\d{4} lúc \d\d:\d\d\)", lich).group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ mười một liên tiếp báo hoạt động trở lại"),
        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),
        (sched.group(0), f"review 8 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ {REVIEW_NO}), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
                         f"lần rà 32 gần nhất ở đầu lượt {AT} ngày {DAY} (lần thứ ba), lần kế ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)")):
    c.swap("| Lịch |", old, new)
assert words(RUN) == "chín mươi chín" and words(values[1] + 1) == "chín mươi bảy"
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ {REVIEW_NO} và lần rà 32 lần thứ ba viết ở đầu lượt (sau tám lượt có tiến triển kể từ review lần thứ {PREV_REVIEW_NO}, một lượt thất bại là lượt {FAILED} ở giữa): "
    f"thời gian trung bình của một lượt gấp ba cửa sổ trước ({V['mean8']} phút so với {V['prev_mean']}); {V['routes']} route của AD-60 chưa có trang; lộ trình giữ thứ tự; hai bộ đếm đặt lại. Tám dòng lỗi thời của sổ sửa lại bằng phép thay có đối chiếu (dòng «Milestone», AGY-03, SAA-05, «Sàn test», khối M3, AD-05 ở mục 7 và ở mục 9, «Việc kế»). "
    f"Không đổi mã, không chạy lại bộ mặc định (cây mã bằng cây của sàn `{F1[0]}`). Sổ đọc trọn bởi một tác tử chỉ đọc ({LINES_READ} dòng bọc), tác tử trả lời khi khóa mới {AGENT_AGE} phút. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ mười một liên tiếp |"))
c.swap("| Hạng mục đang làm |", "Việc kế: lượt 99 lấy khóa bằng mã `AD-60`, mở bằng review 8 lần thứ 12 và lần rà 32 lần thứ ba (dòng «Lịch»; lượt 98 có khóa mà không viết được review), rồi trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab.",
       f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và làm trang `#/influence` của cả năm phần theo bảng màn hình ↔ route ↔ vai (review 8 lần thứ {REVIEW_NO}), rồi tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng ở mức L3 trong lab.")
# --- the stale rows the reviews found: each one printed by script in this run before the swap -----------------------------------------
MS = c.rows[c._line("| Milestone |")]
assert MS.count("00:11") == 1 and MS.count("lần thứ 11 viết ở lượt 09:50 ngày 14/12/2026") == 1
c.swap("| Milestone |", "`AD-36` đóng ở mức L2 ở lượt 00:11 ngày 12/12/2026 (gói XD-02 có số đo nền và giá)", f"`AD-36` đóng ở mức L2 ở lượt 00:10 ngày 12/12/2026 (gói XD-02 có số đo nền và giá; giờ sửa lại ở lượt {RUN} theo bảng lượt của lưu trữ phần A và dòng M2 của mục 9)")
c.swap("| Milestone |", "Review quản trị sau tám lượt có tiến triển: lần thứ 11 viết ở lượt 09:50 ngày 14/12/2026, lần thứ 10 ở lượt 02:40 ngày 14/12/2026, lần thứ 9 ở lượt 21:42 ngày 13/12/2026, lần thứ 8 ở lượt 09:19 ngày 13/12/2026 (lưu trữ phần A).",
       f"Review quản trị sau tám lượt có tiến triển: lần thứ {REVIEW_NO} viết ở lượt {AT} ngày {DAY}, lần thứ {PREV_REVIEW_NO} ở lượt 09:50 ngày 14/12/2026, lần thứ {PREV_REVIEW_NO - 1} ở lượt 02:40 ngày 14/12/2026 và lần thứ {PREV_REVIEW_NO - 2} ở lượt 21:42 ngày 13/12/2026 (lưu trữ phần A).")
for prefix, item, state, extra in (
        ("| AGY-03 ở sandbox", "AD-58", "đã đóng", f"AD-58 đóng ở mức L3 trong lab ở lượt 04:25 ngày 14/12/2026 (hợp đồng và phụ lục có từ `424b4f4`); hóa đơn, thuế, chữ ký số vẫn chờ chủ dự án"),
        ("| SAA-05 ở sandbox", "AD-59", "còn mở", "AD-59 mở ở mục 7 cho phần ngoài tín hiệu nghiệm thu của module, còn mở")):
    c.swap(prefix, "phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng", f"phần ngoài tín hiệu nghiệm thu của module là hạng mục {item} ({state})")
    c.pipe(prefix, f"{extra} (sửa ở lượt {RUN})")
k = c._line("| Sàn test |")
trust_text(c.rows[k])
for item, n in (("AD-57", 2), ("AD-58", 4)):
    old = f"Lý do ghi ở trường 11 của phiếu {item} ở mục 8."
    assert c.rows[k].count(old) == n, (item, c.rows[k].count(old))
    c.rows[k] = c.rows[k].replace(old, f"Lý do ghi ở trường 11 của phiếu {item}, nay ở lưu trữ phần E.")
assert c.rows[k].count("phiếu AD-60 ở mục 8") == 5 and c.rows[k].count("ở mục 8") == 5, c.rows[k].count("ở mục 8")
c.swap("**M3 chốt lúc 01:00 ngày 13/12/2026", "Việc còn lại: AD-55 (chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3), AD-14 đến AD-18",
       "Việc còn lại lúc chốt: AD-55 (chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3; đóng ở lượt 01:59 ngày 13/12/2026), AD-14 đến AD-18")
c.swap("| AD-05 |", "hai dòng còn phần đóng bằng lý do (AD-56, AD-52), chi tiết", "hai dòng còn phần đóng bằng lý do (AD-56, AD-52; dòng 5 có phép thử từ lượt 00:36 ngày 14/12/2026 khi AD-56 đóng, còn AD-52), chi tiết")
c.swap("- AD-05:", "hai dòng còn phần đóng bằng lý do (dòng 5: AD-56; trường hợp tenant tạm ngưng của dòng 6: AD-52)",
       "hai dòng còn phần đóng bằng lý do (dòng 5: AD-56, có phép thử từ lượt 00:36 ngày 14/12/2026 khi hạng mục đóng; trường hợp tenant tạm ngưng của dòng 6: AD-52)")
# --- next work (section 0) ---------------------------------------------------------------------------------------------------------------
c.swap(VK, "Review quản trị lần thứ 11 viết ở đầu lượt 90 (sau tám lượt có tiến triển, không lượt nào thất bại hay không có khóa ở giữa), lần thứ 12 mở ở đầu lượt 98 (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt), lần rà 32 kế tiếp ở đầu lượt 99 (lượt 71 và lượt 98 thất bại dời thêm hai lượt, theo quy tắc của dòng «Lịch»; sửa ở lượt 98).",
       f"Review quản trị lần thứ {REVIEW_NO} viết ở đầu lượt {RUN} (sau tám lượt có tiến triển kể từ review lần thứ {PREV_REVIEW_NO}, một lượt thất bại là lượt {FAILED} ở giữa), lần thứ {NEXT_REVIEW_NO} mở ở đầu lượt {NEXT_REVIEW_RUN} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt); "
       f"lần rà 32 lần thứ ba ở đầu lượt {RUN}, lần kế ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt {RUN}).")
c.swap(VK, "review 8 lần thứ 9 xếp sau AD-56: AD-58, rồi AD-57, rồi AD-60, rồi AD-59.", f"review 8 lần thứ 9 xếp sau AD-56: AD-58, rồi AD-57, rồi AD-60, rồi AD-59; review 8 lần thứ {REVIEW_NO} giữ thứ tự đó cho phần còn lại (AD-60 rồi AD-59).")
c.swap(VK, "lần rà 32 lần thứ hai ở đầu lượt 65: lộ trình giữ thứ tự.", f"lần rà 32 lần thứ hai ở đầu lượt 65: lộ trình giữ thứ tự; lần thứ ba ở đầu lượt {RUN}: lộ trình giữ thứ tự.")
MODEL_OLD = "`$W/tmp/r66.py` cho lượt review 8, `$W/tmp/r65.py` cho lần rà 32)"
MODEL_NEW = (f"`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 (review viết theo số liệu gom bằng script ở lượt trước, khối rà 32 ở mục 9, hai bộ đếm đặt lại, các dòng lỗi thời sửa lại bằng phép thay có đối chiếu sau khi in nguyên văn), " + MODEL_OLD)
c.swap(VK, MODEL_OLD, MODEL_NEW)
TAILOLD = re.search(r"Việc kế: hai lần review ở đầu lượt 99 \(review 8 lần thứ 12 và lần rà 32 lần thứ ba\), rồi trang `#/influence` của cả năm phần, tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `AD-60` ở mức L3 trong lab \([^)]*\), rồi AD-59 theo review 8 lần thứ \d+; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi\.", vk)
assert TAILOLD and vk.rstrip().endswith(TAILOLD.group(0) + " |"), "the tail of the next work must end the row"
c.swap(VK, TAILOLD.group(0), f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` và làm trang `#/influence` của cả năm phần (mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`), "
                             f"rồi tài liệu `docs/INFLUENCE-OPERATIONS.md` và đóng `{ITEM}` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ), rồi AD-59 theo review 8 lần thứ {REVIEW_NO}; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi.")
knext = c.rows[c._line("| Kế tiếp |")]
trust_text(knext)
c.swap("| Kế tiếp |", "Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026 và lần thứ hai ở lượt 08:27 ngày 13/12/2026: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án.",
       f"Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026, lần thứ hai ở lượt 08:27 ngày 13/12/2026 và lần thứ ba ở lượt {AT} ngày {DAY}: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án.")
NEXTOLD = re.search(r"Lượt 97 \(18:37\): mã phần năm của AD-60 \([^();]*`26253da`\)", knext)
assert NEXTOLD and knext.rstrip().endswith(NEXTOLD.group(0) + " |"), knext[-200:]
c.tail("| Kế tiếp |", NEXTOLD.group(0), NEXTOLD.group(0) + f"; Lượt {RUN} ({AT}): review quản trị lần thứ {REVIEW_NO} và lần rà 32 lần thứ ba, tám dòng lỗi thời của sổ sửa lại")
# --- the checkpoint for run 100 -----------------------------------------------------------------------------------------------------------
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("mở phiếu và quyết định thứ sáu")
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{ITEM}` (đang IN_PROGRESS; mã phần một ở `7f27941`, phần hai ở `08940d2`, phần ba ở `2d4fb97`, phần bốn ở `ecc2f15`, phần năm ở `26253da`, `influence_versions=[1, 2, 3, 4, 5, 6]`) và làm trang `#/influence` của cả năm phần "
    f"(hai lần review đã viết ở lượt {RUN}: review 8 lần thứ {REVIEW_NO} và lần rà 32 lần thứ ba; mẫu: `$W/tmp/r78.py` cho lượt chỉ có giao diện của một hạng mục đã mở, `$W/tmp/r64.py`). "
    f"Thứ tự: (0) Bài học lượt {FAILED} giữ hiệu lực: đọc `date` ngay sau khi lấy khóa, sau mỗi bước và ngay khi một tác tử chạy nền trả lời; khóa quá sáu mươi phút thì chốt ngay bằng `$W/tmp/r98.py`. "
    f"(1) TRƯỚC khi vẽ: đọc mục 9, phiếu `{ITEM}` ở mục 8, quyết định thiết kế ở lưu trữ phần B và `AGENTS.md`; lập bảng màn hình ↔ route ↔ vai theo mã server cho {V['routes']} route của `app/influence_execution.py` rồi vẽ trang và viết kỳ vọng theo bảng ấy (quy định (f) của review 11 và quyết định của lượt {RUN} ở lưu trữ phần B). (2) "
)
REST = CP[a1:]
assert REST.count("Lần review 8 kế (lần thứ 12) ở đầu lượt 99, lần rà 32 kế ở đầu lượt 99.") == 1
REST = REST.replace("Lần review 8 kế (lần thứ 12) ở đầu lượt 99, lần rà 32 kế ở đầu lượt 99.", f"Lần review 8 kế (lần thứ {NEXT_REVIEW_NO}) ở đầu lượt {NEXT_REVIEW_RUN}, lần rà 32 kế (lần thứ tư) ở đầu lượt {NEXT_R32} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt).")
STALEOLD = re.search(r"Dòng lỗi thời còn lại của sổ \(.*?sửa dần ở các lượt review bằng phép thay có đối chiếu\.", REST)
assert STALEOLD, "the sentence about the stale rows must be in the checkpoint"
REST = REST.replace(STALEOLD.group(0), f"Các dòng lỗi thời của sổ (bản đọc trọn lượt {RUN - 2} và bản đọc trọn lượt {RUN}) đã sửa ở lượt {RUN} bằng phép thay có đối chiếu (tám dòng: xem review 8 lần thứ {REVIEW_NO} ở lưu trữ phần A). Còn ghi để chủ dự án hoặc lần rà 32 sau quyết, chưa sửa: AD-52 ghi `OPEN` trong khi cả hạng mục chờ chủ dự án quyết; AD-29 đòi «Xác minh ở GitHub main trước» trong khi chưa đẩy lên GitHub cho tới khi chủ dự án yêu cầu.")
assert REST.count("(mẫu lượt đóng: `$W/tmp/r79.py`, `r86.py`); câu hỏi thiết kế còn nợ") == 1
REST = REST.replace("(mẫu lượt đóng: `$W/tmp/r79.py`, `r86.py`); câu hỏi thiết kế còn nợ",
                    f"(mẫu lượt đóng: `$W/tmp/r79.py`, `r86.py`; ở lượt đóng chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab, bộ đầy đủ chạy lần cuối ở lượt {N['pg_run']}); câu hỏi thiết kế còn nợ")
TIMEOLD = "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm)."
assert REST.count(TIMEOLD) == 1
REST = REST.replace(TIMEOLD, TIMEOLD + " Một lượt giữ khóa tới sáu mươi phút mà còn việc thì dừng ở trạng thái nhất quán và để phần còn lại sang lượt sau.")
b0, b1 = REST.index("Bắt đầu bằng: mục 9 của sổ"), REST.index("trang `#/quotes` và `#/contracts` của `app/static` (mẫu trang của hạng mục đã mở)")
REST = REST[:b0] + f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8, quyết định thiết kế ở lưu trữ phần B, `$W/tmp/r78.py` (lượt chỉ có giao diện của một hạng mục đã mở), `$W/tmp/r97.py` (mẫu lượt viết mã của một hạng mục đã mở), `$W/tmp/r98.py` (lượt chốt ngắn khi khóa quá hạn), " + REST[b1:]
SCHEDOLD = re.search(r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt \d+ và lượt \d+ \(sau chuỗi \d+ lượt \d+\.\.\d+ báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt \d+, không tự tạo lịch mới\.", REST)
assert SCHEDOLD and REST.count(MODEL_OLD) == 1, (bool(SCHEDOLD), REST.count(MODEL_OLD))
REST = REST.replace(SCHEDOLD.group(0), f"Lịch: ứng dụng báo `enabled` {EN}, `{ST}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {N['next_run']}, không tự tạo lịch mới.")
REST = REST.replace(MODEL_OLD, MODEL_NEW)
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson(f"Một lần review đến hạn nên viết trong cùng lượt bằng số liệu đã gom bằng script từ lượt trước (lượt {N['prev']} gom ở `$W/tmp/r98-review-facts.txt`, lượt {RUN} đọc lại rồi viết, khóa chưa tới {V['line_cap']} phút khi chốt); "
         f"một dòng bị gọi là lỗi thời phải được in nguyên văn bằng lệnh trong chính lượt sửa trước khi viết phép thay có đối chiếu: ở lượt {RUN} ba trong tám dòng sửa lại do tác tử đọc sổ chỉ ra, và một giờ đóng ở dòng «Milestone» chỉ được sửa sau khi đối chiếu bảng lượt, dòng M2 và dòng hạng mục. Lượt {RUN}.")
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": ITEM, "kind": "review8+ra32 (no code)", "prev": PREV, "lock": LOCKSEC, "lock_date": LOCKDATE, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "new_note": NEW_NOTE, "windows": {"w8": W8, "w32": W32, "runs": {n: RUNS[n] for n in RUNS}, "over90": OVER90},
             "floors": {"rec8": F0, "rec32": F32, "now": F1, "grow8": GROW}, "commits": {"rec8": REC8, "rec32": REC32}, "items": {"total": len(items), "done": DONE, "tally": dict(tally), "t32": dict(T32), "t8": dict(T8)},
             "lessons": [L32, L8, L1], "gap": GAP, "prev_release": PREV_RELEASE, "lines_read": LINES_READ, "agent_age": AGENT_AGE, "agent_clock": AGENT_CLOCK, "model_runs": MODEL_RUNS,
             "stale_rows": 8, "review_lines": len(REVIEW), "block_chars": len(BLOCK), "review_chars": [len(x) for x in REVIEW], "next_run": RUN + 1, "next_review_run": NEXT_REVIEW_RUN, "next_r32": NEXT_R32}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-99.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
