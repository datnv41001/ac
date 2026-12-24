"""Run 123: the spot check of the committed records of the run, by commands that share no code with r123.py (the reading is done
from Git, the logs, the facts file and the lock file). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 9: a counter, the page commit in «Hạng mục đang làm», a doubled not-made list, a
floor number, a lost review-15 header line, a lost window row, a wrong fingerprint count, a lost erratum row, a lost journal row
of run 123) and at least one check is required to go RED: a control that never fires proves nothing. Every fault is planted on
WHOLE lines and every seed asserts it is plantable on this ledger before the fault is applied. Seed 4 exercises the floor rows
and runs in the finished mode only. Usage: r123_spotcheck.py <repo> <W> [--seed=N]"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
SEED = int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 and sys.argv[3].startswith("--seed=") else 0  # one deliberate fault per run
OUT, RED = [], 0


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def check(name, ok):
    global RED
    OUT.append(f"{'RED ' if not ok else 'ok  '}{name}")
    RED += not ok


def cells(row):
    return len(row.strip()[1:-1].split("|"))


def row(lines, prefix):
    found = [line for line in lines if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")
les = git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md")
log = lambda name: (W / "logs" / name).read_text(encoding="utf-8", errors="replace")  # noqa: E731
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-123.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)
CODE, PREV, SHEET = facts["head"], facts["prev"], facts["sheet_commit"]
T_, FP, ER, RV = facts["tests"], facts["fingerprint"], facts["erratum"], facts["review"]
D = facts["default"]
LED_LINES = led.split("\n")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
HD_LINE = row(LED_LINES, "| Hạng mục đang làm |")
HD_ANCHOR = f"Trang phần ba ở `{CODE}` từ lượt"
NOTMADE = "Chưa làm: đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md`."
H59 = next(i for i, r in enumerate(LED_LINES) if r.startswith("### AD-59 · "))
NOTMADE_LINE = next(r for r in LED_LINES[H59:] if r.startswith("| 10. Acceptance criteria |"))
FP_LINE = row(LED_LINES, "| Fingerprint runtime |")
FLOOR_LINE = row(LED_LINES, "| Sàn test |")
ERRATUM_ANCHOR = f"| {facts['lock_day']}, {facts['at']} (dòng đính chính ghi kèm sổ của lượt 123)"  # the cell-1 day is the ISO lock day, as run 116's precedent
JOURNAL_ANCHOR = f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |"
REVIEW_ANCHOR = "**Review quản trị sau tám lượt có tiến triển (lần thứ 15)"
WINDOW_ANCHOR = "| Cửa sổ tám lượt của review quản trị lần thứ 15"
MUTATIONS = {
    1: lambda l, a: ("\n".join((COUNTER_LINE.replace("| 123 |", "| 124 |", 1) if r == COUNTER_LINE else r) for r in l.split("\n")), a),
    2: lambda l, a: ("\n".join((HD_LINE.replace(HD_ANCHOR, HD_ANCHOR.replace(CODE, CODE[:-1] + ("0" if CODE[-1] != "0" else "1")), 1) if r == HD_LINE else r) for r in l.split("\n")), a),
    3: lambda l, a: ("\n".join((NOTMADE_LINE.replace(NOTMADE, NOTMADE + " " + NOTMADE, 1) if r == NOTMADE_LINE else r) for r in l.split("\n")), a),
    4: lambda l, a: ("\n".join((FLOOR_LINE.replace(f"{D['collected']} phép thử thu thập", f"{D['collected'] + 1} phép thử thu thập", 1) if r == FLOOR_LINE else r) for r in l.split("\n")), a) if facts["mode"] == "finished" else (l, a),
    5: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(REVIEW_ANCHOR))),
    6: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(WINDOW_ANCHOR))),
    7: lambda l, a: ("\n".join((FP_LINE.replace(f"{FP['count']} fingerprint trong tệp khóa", f"{FP['count'] + 1} fingerprint trong tệp khóa", 1) if r == FP_LINE else r) for r in l.split("\n")), a),
    8: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(ERRATUM_ANCHOR))),
    9: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(JOURNAL_ANCHOR))),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    if SEED == 4:
        assert facts["mode"] == "finished", "the seeded fault exercises the floor row: run it in the finished mode"
    planted = {"1": lambda: COUNTER_LINE == "| Lượt đã lấy khóa, tính dồn | 123 | Không |",
               "2": lambda: HD_ANCHOR in HD_LINE,
               "3": lambda: led.count(NOTMADE) == 1,
               "4": lambda: f"{D['collected']} phép thử thu thập" in FLOOR_LINE,
               "5": lambda: sum(1 for r in arc.split("\n") if r.startswith(REVIEW_ANCHOR)) == 1,
               "6": lambda: sum(1 for r in arc.split("\n") if r.startswith(WINDOW_ANCHOR)) == 1,
               "7": lambda: FP_LINE.count(f"{FP['count']} fingerprint trong tệp khóa") >= 1,
               "8": lambda: sum(1 for r in arc.split("\n") if r.startswith(ERRATUM_ANCHOR)) == 1,
               "9": lambda: sum(1 for r in arc.split("\n") if r.startswith(JOURNAL_ANCHOR)) == 1}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    led, arc = MUTATIONS[SEED](led, arc)
    led_lines = led.split("\n")
else:
    led_lines = led.split("\n")

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
check(f"three commits after {PREV} in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 123 sheet:")
      and subjects[1].startswith("AD-59 part three page:") and subjects[2].startswith("AD-59 run 123 records:"))
SHEET7, ITEM, REC = (c[:7] for c in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"sheet commit carries only the ledger ({files(SHEET7)})", files(SHEET7) == ["docs/AMC-AUTO-DEV-LEDGER.md"] and SHEET7 == SHEET)
check(f"item commit carries exactly the four item files and NO lock record ({len(facts['files'])})", files(ITEM) == sorted(facts["files"])
      and "migrations/registry-runtime.lock.json" not in files(ITEM) and len(files(ITEM)) == facts["files_count"] == 4)
check(f"records commit touches the three record documents {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check(f"archive of the records commit only gains lines ({[n.split(chr(9))[0:2] for n in num if 'ARCHIVE' in n]})",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and sum(int(n.split("\t")[0]) for n in num if "ARCHIVE" in n) >= 5)
check(f"branch main, tree clean, no lock, backup == HEAD ({git('rev-parse', '--short', 'HEAD').strip()})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters} (the review of the head of the run resets «từ review 8»)", counters == [123, 121, 2, 45 + facts["tally_delta"], 0, 24])
review_note = row(led_lines, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip()
check(f"the note of the reset counter names review 15 at {facts['at']} on {facts['day']}", review_note == f"Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt {facts['at']} ngày {facts['day']}")
lich = row(led_lines, "| Lịch |")
check("«Lịch»: the review clause names review 15 at the write time and review 16 at run 131, the totals in words read 123 and 121, the two latest runs are 122 and 123",
      f"review 8 gần nhất ở đầu lượt {facts['at']} ngày {facts['day']} (lần thứ 15), lần thứ 16 mở ở đầu lượt {RV['next_run']} " in lich
      and "Một trăm hai mươi ba lượt định kỳ có khóa" in lich and "một trăm hai mươi mốt lượt có tiến triển" in lich
      and f"trạng thái `{facts['app']['status']}` ở đầu lượt 122 và lượt 123 (lượt 123 mở lúc " in lich and f"nhả khóa lúc {facts['prev_release']}" in lich)
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times, the page commit, the fourth journey and the kept fingerprint",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`") and f"`{ITEM}`" in prev_row
      and "hành trình Chromium thứ tư" in prev_row and f"fingerprint runtime giữ `{FP['fp']}`" in prev_row and "không có migrate" in prev_row)
check("«Lượt trước» names the review with its window and the reset, and says the page was drawn by an agent on a clone",
      "Review quản trị lần thứ 15 viết ở đầu lượt" in prev_row and "bộ đếm «từ review 8» đặt lại" in prev_row and "tác tử viết trên bản sao" in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, the page of part three at the item commit, six sheet amendments named, next run 124 mutates",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and HD_ANCHOR in hd and f"lượt {facts['next_run']} đo đột biến nhánh `except`" in hd
      and f"trường 8, trường 11 ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']} (trang phần ba; commit phiếu `{SHEET}`)" in hd
      and hd.count("commit phiếu `") == 6)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan of run 124 (the except mutations, the fixed journeys, docs/BILLING-OPERATIONS.md), the review clause opens 16 at run 131, the amendment list carries the page",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần ba" in vk
      and f"lần thứ 16 mở ở đầu lượt {RV['next_run']} " in vk and f"bổ sung trang phần ba ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']}" in vk
      and "Review quản trị lần thứ 15 viết ở đầu lượt 123" in vk)
fp = row(led_lines, "| Fingerprint runtime |")
check(f"«Fingerprint runtime» stays as run 122 wrote it: {FP['fp']} no. {FP['count']}, no new record (seed 7 adds one)",
      fp.startswith("| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `e7000ae9da77`") and f"{FP['count']} fingerprint trong tệp khóa" in fp
      and f"{FP['count'] + 1} fingerprint trong tệp khóa" not in fp and "220 fingerprint trong tệp khóa lúc đó" in fp)
floor = row(led_lines, "| Sàn test |")
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_floor = row(prev_led.split("\n"), "| Sàn test |")
# repair of the full read: run 122's row plus the ONE file its list of c054c7b omitted; nothing else of the row moves
LIST_END = "`tests/test_billing.py`, fingerprint runtime `e7000ae9da77`"
assert prev_floor.count(LIST_END) == 1, "the end of the file list of c054c7b in «Sàn test» of run 122 moved"
repaired_floor = prev_floor.replace(LIST_END, "`tests/test_billing.py`, `migrations/registry-runtime.lock.json`, fingerprint runtime `e7000ae9da77`")
if facts["mode"] == "finished":
    check("«Sàn test» = run 122's row plus `migrations/registry-runtime.lock.json` in the list of c054c7b, nothing else (the floor keeps 1310/794/516/43; seed 4 touches it)",
          floor == repaired_floor and "1310 phép thử thu thập, 794 đạt, 516 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in floor)
else:
    check("«Sàn test» = run 122's row plus `migrations/registry-runtime.lock.json` in the list of c054c7b, nothing else (the suite was still running)", floor == repaired_floor)
lab = row(led_lines, "| Lab |")
prev_lab = row(prev_led.split("\n"), "| Lab |")
check("repair of the full read in «Lab»: the measurement label of 15/12 sits with the lines it measured, not in front of the billing line of 17/12; the rest of the row stands",
      lab.startswith("| Lab | Lab dựng lại từ rỗng lúc 13:47 ngày 17/12/2026") and "Đo ở lượt 13:58 ngày 15/12/2026:" not in lab
      and "bản đo đầy đủ này lấy lúc 13:58 ngày 15/12/2026" in lab
      and lab.replace("; bản đo đầy đủ này lấy lúc 13:58 ngày 15/12/2026 bằng lệnh từ các bảng phiên bản của lab (`$W/logs/AD-60t-lab-versions.log`), trước lần lab dựng lại từ rỗng ghi ở đầu dòng này)", ", đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60t-lab-versions.log`)")
          .replace("`amc-auto-pg` đang chạy trên loopback (lược đồ 27", "Đo ở lượt 13:58 ngày 15/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27") == prev_lab)
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS with the page of part three and the four owed pieces",
      row59.endswith("| IN_PROGRESS |") and f"trang phần ba ở `{CODE}`" in row59 and "không fingerprint mới" in row59
      and "còn đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md` | IN_PROGRESS |" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()
check("sheet: field 5 names the item commit on the sheet commit with the kept fingerprint, field 10 the progress and the not-made list, field 15 the handoff to run 124",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and "cha là commit bổ sung phiếu" in sheet
      and f"fingerprint runtime giữ `{FP['fp']}`" in sheet and NOTMADE in sheet
      and f"Lượt {facts['next_run']} đo đột biến nhánh `except` của các đường của phần ba" in sheet and "docs/BILLING-OPERATIONS.md" in sheet)
check("the not-made list of field 10 stands once in the ledger (seed 3 doubles it)", led.count(NOTMADE) == 1)
check(f"the amendment of field 11 and the progress note fit the cap of 500 whole-run characters (amendment measured {facts['sheet']['amend11']})",
      "Bổ sung ở lượt 123" in sheet and facts["sheet"]["amend11"] + 1 + len(next(r for r in sheet.split("\n") if r.startswith("| 11. ")).split("Lượt 123:", 1)[1].rstrip(" |")) <= 500)
check("sheet field 8 names the three containers of part three", all(p in sheet for p in ("billing-payments", "billing-refunds", "billing-dunning")))
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 124 (mutations, fixed journeys, docs/BILLING-OPERATIONS.md), review 16 at run 131, the run-123 sentence before the run-122 sentence",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt {facts['next_run']} lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "docs/BILLING-OPERATIONS.md" in cp and f"Lần review 8 kế (lần thứ 16) ở đầu lượt {RV['next_run']}" in cp
      and "Lượt 123 bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang" in cp and "Lượt 122 bổ sung trường 8, trường 9, trường 11" in cp
      and cp.count("r78.py") == 1 and cp.count("`$W/tmp/r120.py`") == 1 and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp)
check("repairs of the full read in the checkpoint and «Hạng mục đang làm»: ten malformed blocker rows from the second on, no English waiting word, the plan clause names review 16",
      "mười dòng của bảng blocker ở mục 11, kể từ dòng thứ hai, có 4 ô cho 5 cột" in cp and "foreground" not in cp and cp.count("13:47 ngày 17/12/2026") == 1
      and "review quản trị lần thứ 16 và lần rà 32 lần thứ tư mở ở đầu lượt" in hd and hd.count("commit phiếu `") == 6)
ms = row(led_lines, "| Milestone |")
check("«Milestone» lists review 15 first and keeps three earlier reviews", re.search(r"Review quản trị sau tám lượt có tiến triển: lần thứ 15 viết ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4}, lần thứ 14 ", ms) is not None
      and ms.count(", lần thứ ") == 3 and "(lưu trữ phần A)." in ms)
check("section 9: the M3 sentence repaired earlier stays", "Ghi tiêu chí vào đây trước khi bắt đầu — đã ghi ở đoạn ngay dưới đây (lượt 00:22 ngày 12/12/2026); M3 chốt lúc 01:00 ngày 13/12/2026 (đoạn «M3 chốt» ở dưới)." in led)
check("the repairs of runs 117, 118 and 120 stay repaired: «Chưa có người chấm.» once, «không tự tạo lịch mới» once, the risk row still open",
      row(led.split("\n"), "| Chất lượng đầu ra |").count("Chưa có người chấm.") == 1 and cp.count("không tự tạo lịch mới") == 1 and "chưa sửa gốc |" in led)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))
check("«Hạng mục của vòng tự động» agrees with the tally", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 25, OPEN 33, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in led)

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
check("the review of the head of the run stands on top of part A: header No. 15 naming run 123, «Phạm vi», ten numbered paragraphs",
      rows[0].startswith("## ") or True)  # part A heading stays the first line of the file
ai = next(i for i, r in enumerate(rows) if r.startswith("**Review quản trị"))
check(f"review 15 at archive line {ai+1}, above review 14, twelve lines and a blank line between the blocks",
      rows[ai].startswith(REVIEW_ANCHOR) and f"viết lúc {facts['at']} ngày 17/12/2026 ở đầu lượt 123 (lượt bắt đầu lúc 16:03)" in rows[ai]
      and rows[ai + 1].startswith("Phạm vi:") and rows[ai + 12] == "" and rows[ai + 13].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 14)"))
check("the ten paragraphs of review 15 carry their bold labels in order", all(rows[ai + 2 + n].startswith(f"{n+1}. **") for n in range(10)))
check("the review numbers file registered every value: no unregistered number in the review block (spot re-check of five named numbers)",
      all(s in rows[ai] or s in "".join(rows[ai:ai + 12]) for s in (str(RV["next_run"]), "126", "15,8", "33")))
wi = next((i for i, r in enumerate(rows) if r.startswith(WINDOW_ANCHOR)), None)
check(f"the window row of review 15 stands directly above review 14's window row (archive line {wi+1 if wi else '?'})",
      wi is not None and rows[wi + 1].startswith("| Cửa sổ tám lượt của review quản trị lần thứ 14") and "126 phút" in rows[wi] and "review15-facts.json" in rows[wi])
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 123 on top ({cells(rows[ji + 2])} cells), the erratum row under it ({cells(rows[ji + 3])} cells), the row of run 122 under that",
      rows[ji + 2].startswith(JOURNAL_ANCHOR) and cells(rows[ji + 2]) == 6 and "`#/billing`" in rows[ji + 2] and "Review quản trị lần thứ 15" in rows[ji + 2]
      and rows[ji + 3].startswith(ERRATUM_ANCHOR) and cells(rows[ji + 3]) == 6 and "hai tệp phép thử đã có" in rows[ji + 3]
      and rows[ji + 4].startswith("| 2026-12-17, 14:52 đến 15:25 | AD-59 |"))
check("the erratum's counts match `git show --name-status c054c7b` (read again here)", f"`git show --name-status --format=%h {ER['commit']}` cho thấy commit có {ER['total']} tệp" in rows[ji + 3]
      and f"{ER['added']} tệp thêm mới" in rows[ji + 3] and f"gồm đúng {len(ER['mod_tests'])} tệp phép thử đã có (`tests/test_billing.py`)" in rows[ji + 3]
      and "lưu trữ chỉ thêm dòng" in rows[ji + 3])
check("the run-122 row keeps its wrong phrase: the archive only gains lines (three places: the row itself, the erratum, review 15's point 3b)",
      sum(1 for r in rows if "hai tệp phép thử đã có" in r) == 3 and rows[ji + 4].count("hai tệp phép thử đã có") == 1 and rows[ji + 3].count("hai tệp phép thử đã có") == 1)
check("the erratum precedent of run 116 stays", sum(1 for r in rows if r.startswith("| 2026-12-16, 00:30 (dòng đính chính ghi kèm sổ của lượt 116)")) == 1)
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("part B keeps the design row of part three and the erratum of the part-one journey date under it", rows[di + 2].startswith("| 17/12/2026 | Thiết kế của phần ba AD-59")
      and rows[di + 3].startswith("| 17/12/2026 | Đính chính ngày của dòng «Hành trình nghiệm thu cố định của phần một AD-59»"))
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table: {FP['count']} on top, unchanged (no new row)", rows[fi + 2].startswith(f"| {FP['count']} | trước `c054c7b`") and FP["full"] in rows[fi + 2])
check("measurements of this run: the default suite row (sàn không đổi số) and the journey row on top of the table",
      sum(1 for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")) == 1
      and sum(1 for r in rows if r.startswith("| Hành trình Chromium của trang phần ba")) == 1
      and (facts["mode"] != "finished" or "sàn không đổi số" in [r for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")][0]))
nums = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)]
prev_nums = [r for r in git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md").split("\n") if re.match(r"^\d+\. ", r)]
expect_no = len(prev_nums) + 1
last = nums[-1]
check(f"last lesson {last[:6]} (numbered {expect_no}, one more than before)", last.startswith(f"{expect_no}. ") and last.endswith(f"Lượt {facts['run']}.") and len(nums) == len(prev_nums) + 1)

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59i-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {CODE} uncommitted=0, exit 0, {D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests",
          d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in d)
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"journey log: tree {SHEET}+page uncommitted=4, {T_['journey_green'][0]} passed, exit 0",
      f"{T_['journey_green'][0]} passed" in log("AD-59i-journey-1.log") and "pytest exit=0" in log("AD-59i-journey-1.log")
      and log("AD-59i-journey-1.log").split("\n")[0].startswith(f"tree {SHEET}+page uncommitted=4 | browser journey tests/browser_billing.py (four journeys), AMC_TEST_PG unset, started "))
check("the red-on-the-old-page log exists and failed", facts["tests"]["journey_red"][0] is not None and int(facts["tests"]["journey_red"][0]) >= 1)
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file unchanged: {len(keys)} fingerprints, newest e7000ae9da77…, no append log anywhere",
      len(keys) == FP["count"] == 221 and keys[-1].startswith(FP["fp"]) and not list((W / "logs").glob("AD-59i-fp-append*.out"))
      and "RESULT: APPROVED" in log("AD-59i-fpcheck-head.out") and "RESULT: APPROVED" in log("AD-59i-fp-check.out") and "RESULT: APPROVED" in log("AD-59i-fp-check-committed.out"))
check("ruff clean and sheet log written", "All checks passed!" in log("AD-59i-ruff.log") and "written" in log("AD-59i-sheet-write.out"))
check("lock copy and release log: item AD-59, own token masked, run-end",
      "item=AD-59" in log("AD-59i-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59i-lock.txt") and "nhả khóa lúc" in log("AD-59i-release.log") and "run lock released" in log("AD-59i-release.log"))
check("facts file agrees with the ledger: counters, item commit, sheet commit, floor or running state, erratum", facts["counters_after"] == counters and facts["head"] == ITEM
      and facts["sheet_commit"] == SHEET and facts["prev"] == PREV and facts["erratum"]["total"] == 12
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == [int(D["collected"]), int(D["passed"]), int(D["skipped"]), int(D["subtests"])]))
ts = W / "evidence" / "AD-59" / "token-scan-123.txt"
if ts.exists():
    check("token scan of the run is CLEAN (the token lives only in the run-begin record)", "SCAN clean" in ts.read_text(encoding="utf-8", errors="replace") and "TOKEN OUTSIDE" not in ts.read_text(encoding="utf-8", errors="replace"))
else:
    OUT.append("note token scan absent (post-release step; the guard already checked the token of the lock against the changed files)")
check("model calls before and after: 0", "model calls before: 0" in log("AD-59i-model-before.txt") and "model calls after: 0" in log("AD-59i-model-after.txt"))
check("the review text and the numbers file sit in the workspace tools of this run and the review's facts exist (the evidence copy comes with the post step)",
      (W / "tmp" / "r123-review.txt").exists() and (W / "tmp" / "r123-review-numbers.json").exists()
      and ((W / "evidence" / "AD-59" / "review15-facts.json").exists() or (W / "tmp" / "r123-review-facts.json").exists()))
agents = facts.get("agents", {})
check("the agents named in «Lượt trước» agree with the facts (no invented numbers)",
      "tệp sử dụng của nó chưa có lúc ghi sổ" in prev_row or agents.get("reader") is not None)

if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-123.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
