"""Run 98: the short closing of a run that took the lock and produced no verified result. The turn stalled for more than
two hours while a read-only subagent read the ledger; when it resumed the lock was past its two-hour limit, so the two
reviews (review 8 #12 and the third 32-run review) were NOT written and move to run 99 with the facts already collected.
Records only: counters (one more failed run, the busy arrivals), «Lịch», «Lượt trước», the next-work rows, the checkpoint,
one sentence in the two-hour rule row of section 11, one journal row. No code, no test run.
Usage: r98.py <repo> <W> [--dry]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

PREFIX, ITEM = "AD-60g", "AD-60"
c = Closing(repo, W, DRY, "r98")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]
H = c.head()
assert H["head"] == H["backup"] == "d0488a6", H
CODE = H["head"]
c.fact(names=["AD-60", "AD-59", "AD-61", "d0488a6", "r98_review_facts.py", "r98-review-facts.txt", "automation_check.py", "AGENTS.md", "r82.py", "r65.py", "r97.py", "r98.py"],
       status=[200, 404], steps=[0, 1], widths=[1440, 820, 390], caps=[700, 500], level=3, small=list(range(10)))
for number in (98, 99, 71, 12, 3, 7, 60, 146, 490, 413, 127):
    c.fact(**{f"n{number}": number})


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
LOCKDATE = c.fact(lock_date=re.search(r"started=(\d{4}-\d\d-\d\d)T", c.log(f"{PREFIX}-lock.txt")).group(1))["lock_date"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-60f-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
NOW_FULL = datetime.now().strftime("%H:%M:%S")
HELD = c.fact(held_minutes=(seconds(NOW_FULL) - seconds(LOCKFULL)) // 60, clock_at_write=NOW_FULL)["held_minutes"]
# The two clock readings of this turn: the last one before the stall (printed by a command of this run) and the first one after it.
BEFORE_STALL, AFTER_STALL = c.fact(stall_clocks=["18:55:39", "21:21:21"])["stall_clocks"]
STALL = c.fact(stall_minutes=(seconds(AFTER_STALL) - seconds(BEFORE_STALL)) // 60)["stall_minutes"]
assert HELD >= 125 and STALL >= 120, (HELD, STALL)
assert "RESULT: APPROVED" in c.log(f"{PREFIX}-fp-check-pre.log")
WRAP = (W / "tmp" / "r98-ledger-wrap.txt").read_text(encoding="utf-8")
LINES, NONEMPTY = c.fact(lines_read=len(WRAP.splitlines()), lines_nonempty=sum(1 for row in WRAP.splitlines() if row.strip()))["lines_read"], sum(1 for row in WRAP.splitlines() if row.strip())
assert (LINES, NONEMPTY) == (490, 413), (LINES, NONEMPTY)
FACTLINES = c.fact(fact_lines=len((W / "tmp" / "r98-review-facts.txt").read_text(encoding="utf-8").splitlines()))["fact_lines"]
assert FACTLINES == 127, FACTLINES

values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [97, 96, 1, 20, 7, 31], values
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
assert folded_before == values[3] == 20, folded_before
ARRIVALS = c.fact(arrivals=len(tally_lines) - folded_before)["arrivals"]
assert ARRIVALS == 7, ARRIVALS
RUN, NEXT = values[0] + 1, values[0] + 2
NEW = [RUN, values[1], values[2] + 1, values[3] + ARRIVALS, values[4], values[5]]
assert NEW == [98, 96, 2, 27, 7, 31], NEW
N = c.fact(run=RUN, next=NEXT, prev=values[0], counters_before=values, counters_after=NEW)
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
DONE = sum(1 for r in items if r.rstrip().split("|")[-2].strip() == "DONE")
assert (len(items), DONE) == (62, 23), (len(items), DONE)
c.items(len(items), DONE)
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note.startswith("Sau review quản trị lần thứ 11;")

BUSY = f"Gộp {ARRIVALS} lượt kích hoạt tới trong lúc giữ khóa (tổng {NEW[3]}). " if ARRIVALS else ""
c.journal(
    f"| {LOCKDATE}, {LOCK} đến {AT} | {ITEM} | Lượt có khóa mà không ra kết quả kiểm chứng: không đổi mã, không viết được review 8 lần thứ 12 và lần rà 32 lần thứ ba. "
    f"Việc đã làm: kiểm tra trước khóa sạch (lời gọi trùng khít với bản sao, lịch `enabled` {EN}, `{ST}`), fingerprint `APPROVED`, đọc trọn sổ bằng một tác tử chỉ đọc ({LINES} dòng bọc, {NONEMPTY} dòng không trống; không có yêu cầu dừng, không blocker mới), "
    f"đọc mục 9, gom số liệu của hai lần review bằng `$W/tmp/r98_review_facts.py` (kết quả `$W/tmp/r98-review-facts.txt`, {FACTLINES} dòng; `$W/tmp/r98_review_facts2.py` chưa chạy được vì lỗi tách dòng của chính script). "
    f"Nguyên nhân: phiên làm việc đứng khoảng {STALL} phút (đồng hồ {BEFORE_STALL} trước khi đứng, {AFTER_STALL} khi tiếp tục) trong lúc chờ tác tử đọc sổ trả lời; khi tiếp tục thì khóa đã {HELD} phút, quá hạn hai giờ, nên chốt ngay, không viết review. "
    f"{BUSY}Chi phí đo được: {CALLS['calls']['after']} lần gọi mô hình. | commit sổ của lượt này (không có commit mã) | không chạy phép thử nào trong lượt này (cây không đổi mã, HEAD `{CODE}`) | Lượt {NEXT}: hai lần review ở đầu lượt (số liệu đã gom), rồi trang `#/influence`, tài liệu và đóng ở mức L3 trong lab |")

c.counters(*NEW, review_note)
lich = c.rows[c._line("| Lịch |")]
CHECKED = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
OPENED = re.search(r"ở đầu lượt (\d+) \(lượt này mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt (\d+) nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ (hai|ba|bốn|năm|sáu|bảy|tám|chín) liên tiếp báo hoạt động trở lại\.", lich)
COUNTS = re.search(r"([A-Za-zÀ-Ỹà-ỹ ]+?) lượt định kỳ có khóa tính đến lượt này; trong đó ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt có tiến triển và (một|hai|ba) lượt có khóa mà không ra kết quả kiểm chứng \(([^)]*)\); ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt không có khóa;", lich)
R8 = re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\)", lich)
R32 = re.search(r"lần kế ở đầu lượt (\d+) \(([^)]*)\) \|", lich.rstrip())
assert CHECKED and OPENED and COUNTS and R8 and R32, (CHECKED, OPENED, COUNTS, R8, R32)
assert (OPENED.group(1), OPENED.group(4), OPENED.group(6)) == (str(values[0]), str(values[0] - 1), "chín"), OPENED.groups()
assert (COUNTS.group(1).strip().lower(), COUNTS.group(2), COUNTS.group(3), COUNTS.group(4), COUNTS.group(5)) == (words(values[0]), words(values[1]), "một", "lượt 13:13 ngày 13/12/2026", "hai mươi"), COUNTS.groups()
LEAD = " " if COUNTS.group(1).startswith(" ") else ""
assert (R8.group(1), R8.group(2)) == ("12", str(RUN)) and (R32.group(1), R32.group(2)) == (str(RUN), "lượt 71 thất bại dời thêm một lượt; sửa ở lượt 97"), (R8.groups(), R32.groups())
for old, new in (
    (CHECKED.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
    (OPENED.group(0), f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ mười liên tiếp báo hoạt động trở lại."),
    (COUNTS.group(0), f"{LEAD}{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển và hai lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026 và lượt {LOCK} ngày {DAY}); {words(NEW[3])} lượt không có khóa;"),
    (R8.group(0), f"lần thứ {R8.group(1)} mở ở đầu lượt {NEXT} (mỗi lượt thất bại hoặc không có khóa dời thêm một lượt)"),
    (R32.group(0), f"lần kế ở đầu lượt {NEXT} (lượt 71 và lượt {RUN} thất bại dời thêm hai lượt; sửa ở lượt {RUN}) |"),
):
    c.swap("| Lịch |", old, new)
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ 2026-12-14, {LOCK} đến {AT}: `{ITEM}` (IN_PROGRESS), không gọi mô hình. Lượt có khóa mà không ra kết quả kiểm chứng, không đổi mã, không viết được hai lần review: phiên làm việc đứng khoảng {STALL} phút trong lúc chờ một tác tử chỉ đọc đọc trọn sổ ở nền ({LINES} dòng bọc); khi tiếp tục thì khóa đã {HELD} phút, quá hạn hai giờ, nên chốt ngay. "
    f"Đã làm được và giữ lại cho lượt {NEXT}: đọc trọn sổ (không có yêu cầu dừng), đọc mục 9, gom số liệu của hai lần review bằng script (`$W/tmp/r98_review_facts.py`, kết quả `$W/tmp/r98-review-facts.txt`). {BUSY}Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt |"))
c.swap("| Hạng mục đang làm |", f"Việc kế: lượt {RUN} lấy khóa bằng mã `{ITEM}`, mở bằng review 8 lần thứ 12 và lần rà 32 lần thứ ba (dòng «Lịch»), rồi trang",
       f"Việc kế: lượt {NEXT} lấy khóa bằng mã `{ITEM}`, mở bằng review 8 lần thứ 12 và lần rà 32 lần thứ ba (dòng «Lịch»; lượt {RUN} có khóa mà không viết được review), rồi trang")
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
R32OLD = f"lần rà 32 kế tiếp ở đầu lượt {RUN} (lượt 71 thất bại dời thêm một lượt, theo quy tắc của dòng «Lịch»; sửa ở lượt 97)."
assert vk.count(R32OLD) == 1, vk.count(R32OLD)
c.swap(VK, R32OLD, f"lần rà 32 kế tiếp ở đầu lượt {NEXT} (lượt 71 và lượt {RUN} thất bại dời thêm hai lượt, theo quy tắc của dòng «Lịch»; sửa ở lượt {RUN}).")
TAILOLD = f"Việc kế: hai lần review ở đầu lượt {RUN} (review 8 lần thứ 12 và lần rà 32 lần thứ ba)"
assert vk.count(TAILOLD) == 1, vk.count(TAILOLD)
c.swap(VK, TAILOLD, f"Việc kế: hai lần review ở đầu lượt {NEXT} (review 8 lần thứ 12 và lần rà 32 lần thứ ba)")
c.pipe("| Quy tắc hai giờ của khóa (ghi ở lượt 13:13 ngày 13/12/2026): ",
       f"Lặp lại ở lượt {RUN} ({ITEM}, khóa từ {LOCK} ngày {DAY}, {HELD} phút khi chốt): phiên đứng trong lúc chờ tác tử chỉ đọc đọc sổ ở nền; từ lượt {NEXT} đọc sổ trong phiên chính theo từng phần, hoặc đóng lượt ngay khi khóa quá sáu mươi phút.")
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
CPOLD = re.search(r"\*\*Checkpoint cho lượt kế \(ghi lúc (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})\)\.\*\* Việc ưu tiên: lượt (\d+) lấy khóa bằng mã `AD-60`", cp)
assert CPOLD and (CPOLD.group(1), CPOLD.group(3)) == ("18:37", str(RUN)), (CPOLD and CPOLD.groups())
c.swap(CP, CPOLD.group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt {NEXT} lấy khóa bằng mã `AD-60`")
STEP1 = "(1) TRƯỚC khi làm: đọc mục 9, dòng «Lịch» và `AGENTS.md`; "
assert cp.count(STEP1) == 1
c.swap(CP, STEP1, f"(0) Bài học lượt {RUN}: có khóa lúc {LOCK} nhưng phiên đứng khoảng {STALL} phút trong lúc chờ tác tử đọc sổ chạy nền trả lời, rồi khóa quá hạn hai giờ nên không viết được review — ở lượt {NEXT} đọc `date` ngay sau mỗi bước, đọc sổ trong phiên chính theo từng phần hoặc gọi tác tử đọc rồi đóng lượt ngay khi khóa đã quá sáu mươi phút; số liệu của hai lần review đã gom ở `$W/tmp/r98-review-facts.txt` (`$W/tmp/r98_review_facts.py`), chỉ cần đọc lại rồi viết review. " + STEP1)
SCHEDOLD = "ở đầu lượt 96 và lượt 97 (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 98, không tự tạo lịch mới."
assert cp.count(SCHEDOLD) == 1
c.swap(CP, SCHEDOLD, f"ở đầu lượt 97 và lượt {RUN} (sau chuỗi 15 lượt 74..88 báo tạm dừng); tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT}, không tự tạo lịch mới.")
NEXTREV = f"Lần review 8 kế (lần thứ 12) ở đầu lượt {RUN}, lần rà 32 kế ở đầu lượt {RUN}."
assert cp.count(NEXTREV) == 1
c.swap(CP, NEXTREV, f"Lần review 8 kế (lần thứ 12) ở đầu lượt {NEXT}, lần rà 32 kế ở đầu lượt {NEXT}.")
MODELS = "`$W/tmp/r82.py`, `r65.py`, `r97.py` (mẫu lượt viết mã của một hạng mục đã mở)"
assert cp.count(MODELS) == 1
c.swap(CP, MODELS, f"`$W/tmp/r82.py`, `r65.py` (lượt review), `r98.py` (lượt chốt ngắn khi khóa quá hạn), `r97.py` (mẫu lượt viết mã của một hạng mục đã mở)")
c.lesson(f"Khi đang giữ khóa runtime, không chờ một tác tử chạy nền mà không có mốc giờ: lượt {RUN} gọi một tác tử chỉ đọc đọc trọn sổ, phiên làm việc đứng khoảng {STALL} phút, khóa vượt hạn hai giờ và hai lần review không viết được (cùng dạng lượt 71). Trước khi chờ đọc `date`; khóa đã quá ba mươi phút thì tự đọc phần cần thiết; khi tác tử trả lời mà khóa đã quá sáu mươi phút thì chốt lượt ngay. Lượt {RUN}.")
print(c.write())
if not DRY:
    (W / "logs" / "run-tally.folded").write_text(f"{len(tally_lines)}\n", encoding="utf-8")
    facts = {"run": RUN, "kind": "failed: lock held, no verified result", "at": AT, "day": DAY, "item": ITEM, "head": CODE, "lock": LOCKFULL, "held_minutes": HELD,
             "clock_at_write": NOW_FULL, "stall_clocks": [BEFORE_STALL, AFTER_STALL], "stall_minutes": STALL, "arrivals": ARRIVALS, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW, "gap": GAP, "prev_release": PREV_RELEASE, "lines_read": LINES, "lines_nonempty": NONEMPTY,
             "fact_lines": FACTLINES, "items": {"total": len(items), "done": DONE}, "reviews_moved_to": NEXT}
    (W / "evidence" / "AD-60" / "closing-facts-98.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
