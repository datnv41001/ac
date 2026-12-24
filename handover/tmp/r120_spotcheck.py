"""Run 120: the spot check of the committed records of the run, by commands that share no code with r120.py (the reading is done
from Git, the logs, the facts file and the lock record). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 9: a counter, the item hash in a row, a doubled not-made sentence, the removed
«Trước đó» link of the floor, a changed journey count, a wrong fingerprint count, the stale phrase of «Lab» or the stale clause of «Kiểm thử» put back, the repairs
sentence of «Lượt trước» removed) and at least one check is required to go RED:
a control that never fires proves nothing. Every seed asserts it is plantable on this ledger before the fault is applied.
Usage: r120_spotcheck.py <repo> <W> [--seed=N]"""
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
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-120.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)  # the lock file text in the facts holds the start
CODE, PREV, SHEET = facts["head"], facts["prev"], facts["sheet_commit"]
T, F_ = facts["tests"], facts["fingerprint"]
FX = facts["fixes_numbers"]  # the two repairs of this run's full read: their old and new phrases (read from the facts file, never typed)
D = facts["default"]
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
FLOOR = [D.get("collected"), D.get("passed"), D.get("skipped"), D.get("subtests")]
NOTMADE = "Chưa làm: đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai, phần ba."
OLDLINK = re.search(r"\. Trước đó, lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", row(prev_led, "| Sàn test |"))  # the link the floor keeps behind the head
assert OLDLINK, "the floor row of the previous commit has no «Trước đó» link"
ITEMROWS = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
ITEM_ANCHOR = f"trang phần hai ở `{CODE}` từ lượt"  # seed 2 corrupts the FIRST occurrence: the «Hạng mục đang làm» row
JOURNEY_ANCHOR = f"lượt {facts['at']} ngày {facts['write_day']}: ba hành trình Chromium đạt"  # seed 5: the count named in the section 7 row
MUTATIONS = {
    1: lambda led, arc: (led.replace("| Lượt đã lấy khóa, tính dồn | 120 |", "| Lượt đã lấy khóa, tính dồn | 121 |", 1), arc),
    2: lambda led, arc: (led.replace(ITEM_ANCHOR, ITEM_ANCHOR.replace(CODE, CODE[:-1] + ("0" if CODE[-1] != "0" else "1")), 1), arc),
    3: lambda led, arc: (led.replace(NOTMADE, NOTMADE + " " + NOTMADE, 1), arc),
    4: lambda led, arc: (led.replace(f". Trước đó, lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`", f". Lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`", 1), arc),  # the «Trước đó» link of the floor loses its marker
    5: lambda led, arc: (led.replace(JOURNEY_ANCHOR, JOURNEY_ANCHOR.replace("ba hành trình", "hai hành trình"), 1), arc),
    6: lambda led, arc: (led.replace("220 fingerprint trong tệp khóa", "221 fingerprint trong tệp khóa", 1), arc),
    7: lambda led, arc: (led.replace(FX["lab_new"], FX["lab_old"], 1), arc),  # the stale phrase of «Lab» put back
    8: lambda led, arc: (led.replace(FX["kt_new"], FX["kt_old"], 1), arc),  # the stale clause of «Kiểm thử» put back
    9: lambda led, arc: (led.replace("Hai lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này", "Không lỗi đếm được nào đã sửa ở lượt này", 1), arc),  # the repairs sentence of «Lượt trước» removed
}
if SEED:
    assert SEED in MUTATIONS, SEED
    planted = {"1": lambda: "| Lượt đã lấy khóa, tính dồn | 120 |" in led,
               "2": lambda: led.count(ITEM_ANCHOR) >= 1,
               "3": lambda: led.count(NOTMADE) == 1,
               "4": lambda: f". Trước đó, lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`" in led,
               "5": lambda: led.count(JOURNEY_ANCHOR) == 1,
               "6": lambda: led.count("220 fingerprint trong tệp khóa") == 1,
               "7": lambda: led.count(FX["lab_new"]) == 1,
               "8": lambda: led.count(FX["kt_new"]) == 1,
               "9": lambda: led.count("Hai lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này") == 1}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    led, arc = MUTATIONS[SEED](led, arc)
    led_lines = led.split("\n")
else:
    led_lines = led.split("\n")

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
check(f"three commits after {PREV} in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 120 sheet:")
      and subjects[1].startswith("AD-59 part two page:") and subjects[2].startswith("AD-59 run 120 records:"))
SHEET7, ITEM, REC = (c[:7] for c in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"sheet commit carries only the ledger ({files(SHEET7)})", files(SHEET7) == ["docs/AMC-AUTO-DEV-LEDGER.md"] and SHEET7 == SHEET)
check(f"item commit carries exactly the four item files ({files(ITEM)})", files(ITEM) == sorted(facts["files"]) and len(files(ITEM)) == facts["files_count"] == 4
      and "migrations/registry-runtime.lock.json" not in files(ITEM))
check(f"records commit touches the three record documents {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check(f"archive of the records commit only gains lines ({[n.split(chr(9))[0:2] for n in num if 'ARCHIVE' in n]})",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and sum(int(n.split("\t")[0]) for n in num if "ARCHIVE" in n) >= 4)
check(f"branch main, tree clean, no lock, backup == HEAD ({git('rev-parse', '--short', 'HEAD').strip()})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
DIFFJ = git("diff", f"{PREV}..{ITEM}", "--numstat", "--", "tests/browser_billing.py").strip()
REMOVEDJ = [l[1:].rstrip("\r") for l in git("diff", "-U0", f"{PREV}..{ITEM}", "--", "tests/browser_billing.py").splitlines() if l.startswith("-") and not l.startswith("---")]
OLDJ = git("show", f"{PREV}:tests/browser_billing.py").replace("\r\n", "\n")
NEWJ = git("show", f"{ITEM}:tests/browser_billing.py").replace("\r\n", "\n")
MARKJ = '@pytest.mark.parametrize("api", ["sqlite"], indirect=True)'  # the decorator of the first journey
check("the journey file of the item commit keeps the two old journeys byte-identical (from the first decorator on the new file starts with the whole old tail; at most one line removed: the closing line of the module docstring)",
      (int(DIFFJ.split("\t")[1]) if DIFFJ else 0) == len(REMOVEDJ) <= 1 and all(l.endswith('the zone of the clock of the journey."""') for l in REMOVEDJ)
      and MARKJ in OLDJ and NEWJ[NEWJ.index(MARKJ):].startswith(OLDJ[OLDJ.index(MARKJ):]))

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters}", counters == [120, 118, 2, 27, 5, 21])
lich = row(led_lines, "| Lịch |")
check("«Lịch»: runs 119 and 120, totals in words, next review 123, next rà 32 at 131",
      all(s in lich for s in ("ở đầu lượt 119 và lượt 120", "Một trăm hai mươi lượt định kỳ có khóa", "một trăm mười tám lượt có tiến triển",
                              "lần thứ 15 mở ở đầu lượt 123", "lần kế ở đầu lượt 131 ", f"nhả khóa lúc {facts['prev_release']}")))
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times, the item commit, no fingerprint, the three pieces of the page and the journeys",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`") and f"`{ITEM}`" in prev_row
      and "không fingerprint mới" in prev_row and "Số ngày dùng thử (0 đến 30)" in prev_row and "Xem trước khi đổi gói" in prev_row
      and "mục «Tín dụng»" in prev_row and "không có migrate" in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
S116 = git("show", "-s", "--format=%ci", "c42ed19").strip()[11:16]  # the sheet times read from Git, here in the check itself
S117 = git("show", "-s", "--format=%ci", "5f73371").strip()[11:16]
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, the page of part two at the item commit, the sheet times of runs 116 and 117 read from Git stay repaired",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and f"trang phần hai ở `{ITEM}`" in hd and f"lượt {facts['next_run']} đo đột biến nhánh `except`" in hd
      and f"trường 8 ở lượt {S116} ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`)" in hd
      and f"trường 8, trường 11 ở lượt {S117} ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`)" in hd
      and f"trường 8, trường 11 ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']} (trang phần hai; commit phiếu `{SHEET}`)" in hd)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan of run 121 (the except mutations of the part-two routes and the fixed acceptance journey, then part three), the opening sentence names all four sheet amendments, r117 and r116 stand once each",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần hai" in vk
      and "hành trình nghiệm thu cố định của phần hai vào trường 10 và lưu trữ phần B, rồi phần ba theo phiếu" in vk
      and "bổ sung trang phần hai ở lượt" in vk and "8 quyết định ở lưu trữ phần B;" in vk
      and vk.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and vk.count("`$W/tmp/r116.py` cho lượt viết mã") == 1)
fp = row(led_lines, "| Fingerprint runtime |")
fp_prev = row(prev_led, "| Fingerprint runtime |")
check(f"«Fingerprint runtime» is UNCHANGED: still {F_['fp']} no. {F_['count']} from run 119 (the row is byte-identical to the previous commit's row)",
      fp == fp_prev and fp.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{F_['fp']}` ghi ở lượt")
      and f"{F_['count']} fingerprint trong tệp khóa" in fp and "219 fingerprint trong tệp khóa lúc đó" in fp)
floor = row(led_lines, "| Sàn test |")
floor_prev = row(prev_led, "| Sàn test |")
kt = row(led_lines, "| Kiểm thử |")
kt_prev = row(prev_led, "| Kiểm thử |")
lab = row(led_lines, "| Lab |")
lab_prev = row(prev_led, "| Lab |")
check(f"«Sàn test» is UNCHANGED: the head still names {D.get('old_head', '39e913e')} with 1270/776/494/43 and keeps the «Trước đó» chain of run 119",
      floor == floor_prev and f"trên cây sạch `{D.get('old_head', '39e913e')}`" in floor and "1270 phép thử thu thập, 776 đạt, 494 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in floor
      and f". Trước đó, lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`" in floor)
check("«Lab» and «Kiểm thử» differ from the previous commit's rows by their repaired phrase and clause only (AD-59 in section 8, AD-60 with the archived sheets; the billing line at level 3 with the time of its re-read)",
      kt == kt_prev.replace(FX["kt_old"], FX["kt_new"]) and kt_prev.count(FX["kt_old"]) == 1 and "phiếu AD-59 ở mục 8" in FX["kt_new"] and FX["kt_new"].endswith("AD-60, nay ở lưu trữ phần E")
      and lab == lab_prev.replace(FX["lab_old"], FX["lab_new"]) and lab_prev.count(FX["lab_old"]) == 1 and f"dòng thanh toán ở mức {FX['billing_level']}" in FX["lab_new"]
      and "thanh toán và bộ nhận webhook ở mức 1" not in lab and (FX["lab_read_at"] is None or f"theo lần đọc lúc {FX['lab_read_at']}" in lab))
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS with the page of part two and the three pieces still owed",
      row59.endswith("| IN_PROGRESS |") and f"trang phần hai ở `{ITEM}`" in row59
      and f"(lượt {facts['at']} ngày {facts['write_day']}: ba hành trình Chromium đạt ở ba bề rộng, sáng và tối, bằng bàn phím; SQLite {T['sqlite'][0]} đạt {T['sqlite'][1]} bỏ qua, PostgreSQL lab {T['lab'][0]} đạt, ruff đạt; fingerprint runtime giữ `{F_['fp']}`)" in row59
      and "còn đột biến nhánh `except` của phần hai, hành trình nghiệm thu cố định của phần hai và phần ba | IN_PROGRESS |" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()  # the full hash is read from Git, never typed
check("sheet: field 5 names the item commit with the fingerprint kept, field 10 the progress and the not-made list, field 11 the journey note within the amendment's budget, field 15 the handoff to run 121",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and "cha là commit bổ sung phiếu" in sheet
      and "không fingerprint mới" in sheet and f"fingerprint runtime giữ `{F_['fp']}`" in sheet
      and "Số ngày dùng thử (0 đến 30)" in sheet and NOTMADE in sheet
      and f"Lượt {facts['run']}:" in sheet and "screens-120" in sheet
      and (f"sàn không đổi số; ảnh ở" in sheet if facts["mode"] == "finished"
           else "bộ mặc định khởi động lúc" in sheet and "vẫn đang chạy lúc ghi sổ" in sheet)
      and f"Lượt {facts['next_run']} đo đột biến nhánh `except` của các đường của phần hai" in sheet and "004_payments.sql" in sheet)
check("the not-made list of field 10 stands once in the ledger (seed 3 doubles it)", led.count(NOTMADE) == 1)
amend11 = facts["sheet"]["amend11"]
check(f"the amendment of field 11 and the progress note fit the cap of 500 whole-run characters (amendment measured {amend11})",
      "Bổ sung ở lượt 120: hành trình Chromium thứ ba" in led and amend11 <= 330
      and f"note budget {facts['sheet']['note_budget']}" not in led)  # the budget itself is never printed into the ledger
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 121 (the except mutations of the part-two routes, the fixed journey, part three), r78.py once, r117.py once, the run-120 sentence before the run-119 sentence, the lab stays at level 3",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt 121 lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "đo đột biến nhánh `except` của các đường của phần hai (xem trước, tín dụng)" in cp and "không fingerprint mới vì tệp tĩnh và phép thử nằm ngoài fingerprint" in cp
      and cp.count("r78.py") == 1 and cp.count("`$W/tmp/r117.py`") == 1
      and "Lượt 120 bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang" in cp and "Lượt 119 bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã" in cp
      and cp.index("Lượt 120 bổ sung trường 8 và trường 11") < cp.index("Lượt 119 bổ sung trường 8, trường 9, trường 11")
      and "của thanh toán ở mức 3" in cp and f"automation_check.py` ở đầu lượt 121" in cp)
FX = facts["fixes_numbers"]
check(f"the repairs of run 119 stay repaired: the r117 and r116 template sentences once in «Việc kế», r78.py once in the checkpoint, the sheet times read from Git ({FX['sheet116']}, {FX['sheet117']})",
      len(facts["fixes"]) == 2 and f"trường 8 ở lượt {FX['sheet116']} ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`)" in hd
      and f"bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026" in vk)
check("«Lượt trước» tells the two counted repairs of this run's full read (rows «Lab» and «Kiểm thử»), names the report-only findings and states the sheet amendment once",
      prev_row.count("Hai lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này") == 1 and prev_row.count("ở dòng «Lab»,") == 1 and prev_row.count("ở dòng «Kiểm thử»,") == 1
      and prev_row.count("Chỉ báo, chưa sửa:") == 1 and prev_row.count(f"({facts['sheet']['at']} ngày {facts['sheet']['day']}") == 1)
check("section 9: the M3 sentence repaired earlier stays", "Ghi tiêu chí vào đây trước khi bắt đầu — đã ghi ở đoạn ngay dưới đây (lượt 00:22 ngày 12/12/2026); M3 chốt lúc 01:00 ngày 13/12/2026 (đoạn «M3 chốt» ở dưới)." in led)
check("the repairs of runs 117 and 118 stay repaired: «Chưa có người chấm.» once, «không tự tạo lịch mới» once in the checkpoint, the risk row still open",
      row(led.split("\n"), "| Chất lượng đầu ra |").count("Chưa có người chấm.") == 1 and cp.count("không tự tạo lịch mới") == 1 and "chưa sửa gốc |" in led)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 120 on top ({cells(rows[ji + 2])} cells), the row of run 119 under it",
      rows[ji + 2].startswith(f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |") and cells(rows[ji + 2]) == 6 and f"`{ITEM}`" in rows[ji + 2]
      and "không fingerprint mới" in rows[ji + 2] and rows[ji + 3].startswith("| 2026-12-16, 04:55 đến 05:05 | AD-59 |"))
check("NO decision row for the page: the top row of part B is still the design of part two of 16/12/2026",
      rows[next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")) + 2].startswith("| 16/12/2026 | Thiết kế của phần hai AD-59"))
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table: STILL {F_['count']} on top, run 119's row byte-for-byte (no record this run)",
      rows[fi + 2].startswith(f"| {F_['count']} | trước `39e913e`") and f"`{F_['full']}`" in rows[fi + 2]
      and rows[fi + 2] == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n"), f"| {F_['count']} | trước `39e913e`")
      and rows[fi + 3].startswith("| 219 | trước `802bb3b`"))
check("measurements of this run: the targeted tests, the journey and the default suite (run 119's rows stay)",
      sum(1 for r in rows if r.startswith(f"| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai, không đổi)")) == 1
      and sum(1 for r in rows if r.startswith("| Hành trình Chromium «Tín dụng» của trang phần hai")) == 1
      and sum(1 for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")) == 1
      and sum(1 for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `84c635d`")) == 1)
last = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)][-1]
check(f"last lesson {last[:6]}", last.startswith("168. Trang đã có hành trình khẳng định đúng danh sách nút") and last.endswith(f"Lượt {facts['run']}."))

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59f-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {CODE} uncommitted=0, exit 0, the floor kept 1270/776/494/43",
          d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests passed" in d and FLOOR[1] + FLOOR[2] == FLOOR[0])  # pytest -q prints no «collected» line: the real logs of runs 119 and 120 have none; the placeholder of the rehearsal did
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"journey logs: green {T['journey_green'][0]} passed on tree {CODE}, red {T['journey_red'][0]} failed on the old page",
      log("AD-59f-journey-1.log").split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | browser journey tests/browser_billing.py (three journeys), AMC_TEST_PG unset, started ")
      and f"{T['journey_green'][0]} passed" in log("AD-59f-journey-1.log") and "pytest exit=0" in log("AD-59f-journey-1.log")
      and re.search(rf"\b{T['journey_red'][0]} failed\b", log("AD-59f-journey-red.log")))
obs = json.loads((W / "evidence" / "AD-59" / "screens-120" / "browser-observations-balance.json").read_text(encoding="utf-8"))
stages = sorted({str(r.get("stage")) for r in obs["readings"]}) if isinstance(obs.get("readings"), list) else sorted(obs.get("readings", {}))
readn = len(obs.get("readings")) if isinstance(obs.get("readings"), list) else sum(obs.get("readings", {}).values())
check(f"the observation file of the third journey: steps {obs['steps']}, {readn} readings = {len(stages)} stages x 3 widths x 2 themes, {T['pictures_balance']} balance screenshots",
      obs["steps"]["preview_to_lines_ms"] == T["timings"]["preview_ms"] and obs["steps"]["credit_to_ledger_ms"] == T["timings"]["credit_ms"]
      and readn == len(stages) * 3 * 2 == T["read_n"] and len(list((W / "evidence" / "AD-59" / "screens-120").glob("balance-*.png"))) == T["pictures_balance"] >= len(stages) * 3 * 2)
check(f"targeted logs: SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped on tree {SHEET}+page uncommitted=4, lab {T['lab'][0]} passed on tree {CODE} uncommitted=0, no migrate log",
      f"{T['sqlite'][0]} passed, {T['sqlite'][1]} skipped" in log("AD-59f-sqlite-1.log") and f"{T['lab'][0]} passed" in log("AD-59f-lab-1.log")
      and log("AD-59f-sqlite-1.log").split("\n")[0].startswith(f"tree {SHEET}+page uncommitted=4 | AD-59 part two page, targeted tests on SQLite, AMC_TEST_PG unset, started ")
      and log("AD-59f-lab-1.log").split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | AD-59 part two page, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started ")
      and not (W / "logs" / "AD-59f-lab-migrate.log").exists() and not list((W / "logs").glob("AD-59f-fp-append*.out")))
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock record: {len(keys)} fingerprints, newest {F_['fp']} from run 119, all three checks APPROVED, no append log",
      len(keys) == F_["count"] == 220 and keys[-1].startswith(F_["fp"])
      and "RESULT: APPROVED" in log("AD-59f-fpcheck-head.out") and "RESULT: APPROVED" in log("AD-59f-fp-check.out")
      and "RESULT: APPROVED" in log("AD-59f-fp-check-committed.out")
      and "APPROVABLE" not in log("AD-59f-fp-check.out") and not (W / "logs" / "AD-59f-fp-append.out").exists())
check("ruff, sheet logs: ruff clean, the sheet commit logged, the write completed",
      "All checks passed!" in log("AD-59f-ruff.log") and "written" in log("AD-59f-sheet-write.out") and "written" in log("AD-59f-write.out"))
check("lock copy and release log: item AD-59, own token masked, run-end",
      "item=AD-59" in log("AD-59f-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59f-lock.txt") and "nhả khóa lúc" in log("AD-59f-release.log") and "run lock released" in log("AD-59f-release.log"))
check("facts file agrees with the ledger: counters, item commit, sheet commit, floor or running state, fingerprint unchanged",
      facts["counters_after"] == counters and facts["head"] == ITEM and facts["sheet_commit"] == SHEET and facts["prev"] == PREV
      and facts["fingerprint"]["recorded"] is False
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == FLOOR == [1270, 776, 494, 43]))
check("model calls before and after: 0", "model calls before: 0" in log("AD-59f-model-before.txt") and "model calls after: 0" in log("AD-59f-model-after.txt"))
agents = facts["agents"]
check("the agents named in «Lượt trước» agree with the facts (whichever usage files existed are named, a failed one with its status, no invented numbers)",
      (agents["reader"] is not None or "chưa có lúc ghi sổ" in prev_row)
      and (agents["page"] is not None or "tệp sử dụng của nó chưa có lúc ghi sổ" in prev_row
           or (bool((agents.get("failed") or {}).get("page")) and f"tệp sử dụng của nó ghi trạng thái `{agents['failed']['page']['status']}`" in prev_row))
      and (agents["records"] is not None or "chưa có lúc ghi sổ" in prev_row))
ts = W / "evidence" / "AD-59" / "token-scan-120.txt"
if ts.exists():
    check("token scan of the run is CLEAN (the token lives only in the run-begin record)", "SCAN clean" in ts.read_text(encoding="utf-8", errors="replace") and "TOKEN OUTSIDE" not in ts.read_text(encoding="utf-8", errors="replace"))
else:
    OUT.append("note token scan absent (post-release step; the guard already checked the token of the lock against the changed files)")

if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-120.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
