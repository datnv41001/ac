"""Run 119: the spot check of the committed records of the run, by commands that share no code with r119.py (the reading is done
from Git, the logs, the facts file and the lock file). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 6: a counter, a hash in the floor head, a floor number, a lost «Trước đó» link,
a doubled clause, a removed decision row) and at least one check is required to go RED: a control that never fires proves nothing.
Every seed asserts it is plantable on this ledger before the fault is applied.
Usage: r119_spotcheck.py <repo> <W> [--seed=N]"""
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


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")
les = git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md")
log = lambda name: (W / "logs" / name).read_text(encoding="utf-8", errors="replace")  # noqa: E731
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-119.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)  # the lock file text in the facts holds the start
CODE, PREV, SHEET = facts["head"], facts["prev"], facts["sheet_commit"]
T, F_ = facts["tests"], facts["fingerprint"]
D = facts["default"]
OLDHEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `[0-9a-f]{7}`", git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"))  # the head the «Trước đó» link must name
assert OLDHEAD, "the ledger of the previous commit has no floor head"
FLOOR = [D.get("collected"), D.get("passed"), D.get("skipped"), D.get("subtests")]
NOTMADE = "Chưa làm: trang phần hai, đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai, phần ba."
REASON11 = "đều do tệp mới `tests/test_billing_balance.py` của phần hai"
MUTATIONS = {
    1: lambda led, arc: (led.replace("| Lượt đã lấy khóa, tính dồn | 119 |", "| Lượt đã lấy khóa, tính dồn | 120 |", 1), arc),
    2: lambda led, arc: (led.replace(f"trên cây sạch `{CODE}` (mã phần hai của AD-59", f"trên cây sạch `{CODE[:-1] + ('0' if CODE[-1] != '0' else '1')}` (mã phần hai của AD-59", 1), arc),
    3: lambda led, arc: (led.replace(f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt", f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2] - 1} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt", 1), arc),
    4: lambda led, arc: (led.replace(f". Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `84c635d`", f". Lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `84c635d`", 1), arc),  # the «Trước đó» link to the run-118 head loses its marker
    5: lambda led, arc: (led.replace(NOTMADE, NOTMADE + " " + NOTMADE, 1), arc),
    6: lambda led, arc: (led, "\n".join(line for line in arc.split("\n") if "Thiết kế của phần hai AD-59" not in line)),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    if SEED in (2, 3, 4):
        assert facts["mode"] == "finished", "the seeded faults exercise the floor rows: run them in the finished mode"
    planted = {"1": lambda: "| Lượt đã lấy khóa, tính dồn | 119 |" in led,
               "2": lambda: f"trên cây sạch `{CODE}` (mã phần hai của AD-59" in led,
               "3": lambda: f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt" in led,
               "4": lambda: f". Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `84c635d`" in led,
               "5": lambda: led.count(NOTMADE) == 1,
               "6": lambda: "Thiết kế của phần hai AD-59" in arc}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    led, arc = MUTATIONS[SEED](led, arc)

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
check(f"three commits after {PREV} in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 119 sheet:")
      and subjects[1].startswith("AD-59 part two code:") and subjects[2].startswith("AD-59 run 119 records:"))
SHEET7, ITEM, REC = (c[:7] for c in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"sheet commit carries only the ledger ({files(SHEET7)})", files(SHEET7) == ["docs/AMC-AUTO-DEV-LEDGER.md"] and SHEET7 == SHEET)
check(f"item commit carries exactly the item files plus the lock record ({len(facts['files'])})", files(ITEM) == sorted(facts["files"])
      and "migrations/registry-runtime.lock.json" in files(ITEM) and len(files(ITEM)) == facts["files_count"] == 12)
check(f"records commit touches the three record documents {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check(f"archive of the records commit only gains lines ({[n.split(chr(9))[0:2] for n in num if 'ARCHIVE' in n]})",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and sum(int(n.split("\t")[0]) for n in num if "ARCHIVE" in n) >= 4)
check(f"branch main, tree clean, no lock, backup == HEAD ({git('rev-parse', '--short', 'HEAD').strip()})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters}", counters == [119, 117, 2, 27, 4, 20])
lich = re.search(r"^\| Lịch \| .*$", led, re.M).group(0)
check("«Lịch»: runs 118 and 119, totals in words, next review 123, next rà 32 at 131",
      all(s in lich for s in ("ở đầu lượt 118 và lượt 119", "Một trăm mười chín lượt định kỳ có khóa", "một trăm mười bảy lượt có tiến triển",
                              "lần thứ 15 mở ở đầu lượt 123", "lần kế ở đầu lượt 131 ", f"nhả khóa lúc {facts['prev_release']}")))
prev_row = re.search(r"^\| Lượt trước \| .*$", led, re.M).group(0)
check("«Lượt trước» names this run with its times, item commit, the migration and the three pieces of part two",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`") and f"`{ITEM}`" in prev_row
      and "003_balance.sql" in prev_row and "xem trước tính tiền theo tỷ lệ thuần không khóa và không ghi gì" in prev_row and "tín dụng chỉ thêm theo thứ tự" in prev_row)
hd = re.search(r"^\| Hạng mục đang làm \| .*$", led, re.M).group(0)
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, part one complete, part two has its code, next run 120 draws its page",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and f"phần hai có mã ở `{ITEM}`" in hd and f"lượt {facts['next_run']} vẽ trang phần hai" in hd
      and f"trường 8, trường 9, trường 11 ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']} (phần hai; commit phiếu `{SHEET}`)" in hd)
vk = re.search(r"^\| Việc kế \| .*$", led, re.M).group(0)
check("«Việc kế»: the plan of run 120 (field 8 for the page before the page, the Chromium journey, the mutations and the fixed journey of part two in a later run, then part three), the opening sentence names all three sheet amendments, the r119.py model is named",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi vẽ trang phần hai theo phiếu" in vk and "bổ sung trường 8 cho trang trước khi vẽ trang" in vk
      and "bổ sung phần hai ở lượt" in vk and "8 quyết định ở lưu trữ phần B;" in vk and "$W/tmp/r119.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã" in vk)
fp = re.search(r"^\| Fingerprint runtime \| .*$", led, re.M).group(0)
check(f"«Fingerprint runtime» has a NEW head: {F_['fp']} no. {F_['count']} (recorded before the migrate), run 117's e63a9293b3a9 kept behind «trước đó»",
      fp.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{F_['fp']}` ghi ở lượt {F_['appended']} ngày {F_['append_day']} sau khi thêm mã phần hai của AD-59")
      and f"{F_['count']} fingerprint trong tệp khóa" in fp and "trước đó fingerprint `e63a9293b3a9` ghi ở lượt 01:30 ngày 16/12/2026" in fp
      and "219 fingerprint trong tệp khóa lúc đó" in fp)
floor = re.search(r"^\| Sàn test \| .*$", led, re.M).group(0)
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_floor = re.search(r"^\| Sàn test \| .*$", prev_led, re.M).group(0)
prev_kt = re.search(r"^\| Kiểm thử \| .*$", prev_led, re.M).group(0)
kt = re.search(r"^\| Kiểm thử \| .*$", led, re.M).group(0)
if facts["mode"] == "finished":
    head = re.search(rf"Mặc định \(SQLite\): chạy lại ở lượt {D['suite_at']} ngày {D['suite_day']} trên cây sạch `{CODE}` \(mã phần hai của AD-59[^|]*\): {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt \([^)]*\)[^|]*?sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}\. Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `84c635d`", floor)
    check("«Sàn test»: NEW floor head on the item commit with the moved numbers and their reason, the old head kept behind «Trước đó»",
          head is not None and floor.count("Trước đó, ") >= 1 and REASON11 in floor
          and f"Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `84c635d`" in floor
          and "1257 phép thử thu thập, 769 đạt, 488 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in floor)  # the old head's numbers, intact behind the chain
    check("«Kiểm thử» starts with the new floor head naming the item commit and the reason",
          kt.startswith(f"| Kiểm thử | Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {D['suite_at']} ngày {D['suite_day']}, cây `{CODE}`, sàn mới sau khi thêm tệp `tests/test_billing_balance.py` của phần hai AD-59;"))
else:
    check("«Sàn test» and «Kiểm thử» stay as run 118 wrote them (the suite was still running)", floor == prev_floor and kt == prev_kt and "vẫn đang chạy lúc ghi sổ" in prev_row)
row59 = re.search(r"^\| AD-59 \| .*$", led, re.M).group(0)
check("section 7: AD-59 still IN_PROGRESS with part two's code and the four pieces still owed",
      row59.endswith("| IN_PROGRESS |") and f"phần hai có mã ở `{ITEM}`" in row59 and "003_balance.sql" in row59
      and "còn trang phần hai, đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai và phần ba | IN_PROGRESS |" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()  # the full hash is read from Git, never typed
check("sheet: field 5 names the item commit on the sheet commit, field 10 the three pieces and the not-made list, field 11 the progress note within the amendment's budget, field 15 the handoff to run 120",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and "cha là commit bổ sung phiếu" in sheet and "mức 3" in sheet
      and "xem trước tính tiền theo tỷ lệ trả dòng âm và dòng dương đúng số tay" in sheet and NOTMADE in sheet
      and f"Lượt {facts['run']}:" in sheet and "tests/test_billing_balance.py" in sheet
      and (f"sàn mới {FLOOR[0]} ({FLOOR[1]} đạt, {FLOOR[2]} bỏ qua)" in sheet if facts["mode"] == "finished"
           else "bộ mặc định khởi động lúc" in sheet and "vẫn đang chạy lúc ghi sổ" in sheet)
      and "Lượt 120 vẽ trang phần hai" in sheet and "004_payments.sql" in sheet and "bổ sung trường 8 cho trang TRƯỚC khi vẽ trang" in sheet)
check("the not-made list of field 10 stands once in the ledger (seed 5 doubles it)", led.count(NOTMADE) == 1)
amend11 = facts["sheet"]["amend11"]
check(f"the amendment of field 11 and the progress note fit the cap of 500 whole-run characters (amendment measured {amend11})",
      "Bổ sung ở lượt 119: tệp mới `tests/test_billing_balance.py`" in led and amend11 <= 360
      and f"note budget {facts['sheet']['note_budget']}" not in led)  # the budget itself is never printed into the ledger
cp = re.search(r"^\*\*Checkpoint cho lượt kế .*$", led, re.M).group(0)
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 120 (field 8 for the page before the page, the Chromium journey, then the mutations and the fixed journey of part two in a later run), each standing clause once, the lab runs the billing line at level 3",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt 120 lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "bổ sung trường 8 cho trang trước khi vẽ trang" in cp and "của thanh toán ở mức 3" in cp and "Lượt 119 bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã" in cp)
FX = facts["fixes_numbers"]
check(f"the three counted repairs of this run's read stay repaired: the r117 and r116 template sentences once in «Việc kế», r78.py once in the checkpoint, the sheet time of run 116 read from Git ({FX['sheet116']})",
      len(facts["fixes"]) == 3 and vk.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and vk.count("`$W/tmp/r116.py` cho lượt viết mã") == 1 and cp.count("r78.py") == 1
      and f"trường 8 ở lượt {FX['sheet116']} ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`)" in hd and "Ba lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này" in prev_row and f"bổ sung hai đường tỷ lệ thuế ở lượt {FX['sheet116']} ngày 16/12/2026" in vk)
check("the records say the lab ran 003 before the lock: the rehearsal migrate log exists, the lab answered [1, 2, 3] before the lock and after the migrate of the lock phase",
      facts["lab"]["rehearsal_migrate_at"] is not None and facts["lab"]["version_after_migrate"] == "billing_versions [1, 2, 3]"
      and "billing_versions [1, 2, 3]" in log("AD-59e-labver-before-lock.out") and "billing_versions [1, 2, 3]" in log("AD-59e-labver-after-migrate.out")
      and "áp lên lab lần đầu ở lượt tập dượt trước khóa" in prev_row)
check("section 9: the M3 sentence repaired earlier stays", "Ghi tiêu chí vào đây trước khi bắt đầu — đã ghi ở đoạn ngay dưới đây (lượt 00:22 ngày 12/12/2026); M3 chốt lúc 01:00 ngày 13/12/2026 (đoạn «M3 chốt» ở dưới)." in led)
check("the repairs of runs 117 and 118 stay repaired: «Chưa có người chấm.» once, «không tự tạo lịch mới» once, «bốn đường ghi» gone outside «Lượt trước», the risk row still open",
      next(r for r in led.split("\n") if r.startswith("| Chất lượng đầu ra |")).count("Chưa có người chấm.") == 1 and next(r for r in led.split("\n") if r.startswith("**Checkpoint cho lượt kế")).count("không tự tạo lịch mới") == 1
      and all("bốn đường ghi" not in r for r in led.split("\n") if not r.startswith("| Lượt trước |")) and "chưa sửa gốc |" in led)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 119 on top ({cells(rows[ji + 2])} cells), the row of run 118 under it",
      rows[ji + 2].startswith(f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |") and cells(rows[ji + 2]) == 6 and f"`{ITEM}`" in rows[ji + 2]
      and rows[ji + 3].startswith("| 2026-12-16, 03:02 đến 03:13 | AD-59 |"))
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check(f"ONE decision row for the design of part two on top of part B ({cells(rows[di + 2])} cells, decided 16/12/2026, both commits inside, the viewer risk named)",
      rows[di + 2].startswith("| 16/12/2026 | Thiết kế của phần hai AD-59") and cells(rows[di + 2]) == 6 and f"`{SHEET}`" in rows[di + 2] and f"`{ITEM}`" in rows[di + 2]
      and "người xem trước đọc kết quả là số sẽ phải trả" in rows[di + 2] and "quyết định 15/12/2026" in rows[di + 2])
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table: {F_['count']} on top (the item commit, the full fingerprint from the facts)", rows[fi + 2].startswith(f"| {F_['count']} | trước `{CODE}`")
      and f"`{F_['full']}`" in rows[fi + 2] and rows[fi + 3].startswith("| 219 | trước `802bb3b`"))
check("measurements of this run: the targeted tests of part two, the default suite (run 118's rows stay)",
      sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần hai (`tests/test_billing_balance.py` mới")) == 1
      and sum(1 for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")) == 1
      and sum(1 for r in rows if r.startswith("| Bộ mặc định trên SQLite, cây sạch `84c635d`")) == 1)
last = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)][-1]
check(f"last lesson {last[:6]}", last.startswith("167. Một phép tính tiền theo tỷ lệ") and last.endswith(f"Lượt {facts['run']}."))

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59e-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {CODE} uncommitted=0, exit 0, {FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests",
          d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests passed" in d)
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"targeted logs: SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, lab {T['lab'][0]} passed, both on tree {SHEET}+part2",
      f"{T['sqlite'][0]} passed, {T['sqlite'][1]} skipped" in log("AD-59e-sqlite-1.log") and f"{T['lab'][0]} passed" in log("AD-59e-lab-1.log")
      and log("AD-59e-sqlite-1.log").split("\n")[0].startswith(f"tree {SHEET}+part2 uncommitted=") and log("AD-59e-lab-1.log").split("\n")[0].startswith(f"tree {SHEET}+part2 uncommitted=")
      and "AMC_TEST_PG unset" in log("AD-59e-sqlite-1.log").split("\n")[0] and "AMC_TEST_PG=1" in log("AD-59e-lab-1.log").split("\n")[0])
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file: {len(keys)} fingerprints, newest is this run's {F_['fp']}; the head check APPROVED, the copied-tree check APPROVABLE, the append recorded it, the committed tree APPROVED",
      len(keys) == F_["count"] == 220 and keys[-1].startswith(F_["fp"])
      and "RESULT: APPROVED" in log("AD-59e-fpcheck-head.out") and "RESULT: APPROVABLE" in log("AD-59e-fp-check.out")
      and f"recorded {F_['full']}" in log("AD-59e-fp-append.out") and "RESULT: APPROVED" in log("AD-59e-fp-check-2.out")
      and "RESULT: APPROVED" in log("AD-59e-fp-check-committed.out") and not (W / "logs" / "AD-59e-fp-append-1.out").exists())
check("migrate, ruff, sheet logs: the migrate ran AFTER the append and ends current, ruff clean, the sheet commit logged",
      "Migrations and releases are current." in log("AD-59e-lab-migrate.log")
      and (W / "logs" / "AD-59e-fp-append.out").stat().st_mtime < (W / "logs" / "AD-59e-lab-migrate.log").stat().st_mtime
      and "All checks passed!" in log("AD-59e-ruff.log") and "written" in log("AD-59e-sheet-write.out"))
check("lock copy and release log: item AD-59, own token masked, run-end",
      "item=AD-59" in log("AD-59e-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59e-lock.txt") and "nhả khóa lúc" in log("AD-59e-release.log") and "run lock released" in log("AD-59e-release.log"))
check("facts file agrees with the ledger: counters, item commit, sheet commit, floor or running state", facts["counters_after"] == counters and facts["head"] == ITEM
      and facts["sheet_commit"] == SHEET and facts["prev"] == PREV
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == FLOOR))
ts = W / "evidence" / "AD-59" / "token-scan-119.txt"
if ts.exists():
    check("token scan of the run is CLEAN (the token lives only in the run-begin record)", "SCAN clean" in ts.read_text(encoding="utf-8", errors="replace") and "TOKEN OUTSIDE" not in ts.read_text(encoding="utf-8", errors="replace"))
else:
    OUT.append("note token scan absent (post-release step; the guard already checked the token of the lock against the changed files)")
check("model calls before and after: 0", "model calls before: 0" in log("AD-59e-model-before.txt") and "model calls after: 0" in log("AD-59e-model-after.txt"))
agents = facts["agents"]
check("the agents named in «Lượt trước» agree with the facts (whichever usage files existed are named, no invented numbers)",
      (agents["reader"] is not None or "chưa có lúc ghi sổ" in prev_row) and (agents["code"] is not None or "tệp sử dụng của nó chưa có lúc ghi sổ" in prev_row
           or (bool((agents.get("failed") or {}).get("code")) and f"tệp sử dụng của nó ghi trạng thái `{agents['failed']['code']['status']}`" in prev_row))
      and (agents["records"] is not None or "chưa có lúc ghi sổ" in prev_row))

if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-119.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
