"""Run 121: the spot check of the committed records of the run, by commands that share no code with r121.py (the reading is done
from Git, the logs, the facts file and the lock record). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 9: a counter, the item hash in a row, a doubled not-made sentence, the floor numbers
of the «Sàn test» head, the mutation counts of the journey row, the journey row removed from part B, a wrong fingerprint count,
the «Trước đó» link of the floor row) and at least one check is required to go RED:
a control that never fires proves nothing. Every seed asserts it is plantable on this ledger before the fault is applied.
Usage: r121_spotcheck.py <repo> <W> [--seed=N]"""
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
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-121.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)  # the lock file text in the facts holds the start
TREE, PREV, ITEMC = facts["tree"], facts["prev"], facts["item_commit"]
T, F_, MU, JR, D = facts["tests"], facts["fingerprint"], facts["mutations"], facts["journey"], facts["default"]
FX = facts["fixes_numbers"]  # the counts of the counting block (the repairs of runs 119 and 120 stand; the main session's repairs are empty here)
PIECE = (f"ở `{TREE}`" if ITEMC != "none" else f"đo trên cây `{PREV[:7]}`")  # the piece the rows name for the tests and mutations of part two
ITEM_ANCHOR = f"phép thử và đột biến của phần hai {PIECE}"  # seed 2 corrupts the hash inside: the «Hạng mục đang làm» row holds the first occurrence
NOTMADE = "Chưa làm: phần ba."
FLOORHEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt",
                      row(git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Sàn test |"))
assert FLOORHEAD, "the head of «Sàn test» is not in the known form"
MUTCOUNT = f"{MU['killed']} trong {MU['total']} đột biến nhánh `except`"  # seed 5 lowers the killed count in the journey row
JOURNEY_ROW = f"| {JR['day']} | Hành trình nghiệm thu cố định của phần hai AD-59"  # seed 6 removes the whole row from part B
AMEND119 = re.search(r"trường 8, trường 9, trường 11 ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} \(phần hai; commit phiếu `4a01c99`\)", row(led.split("\n"), "| Hạng mục đang làm |")).group(0)
OLDLINK = re.search(r"Trước đó, lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", row(led.split("\n"), "| Sàn test |"))
assert OLDLINK, "the floor row of the committed ledger has no «Trước đó» link"
MUTATIONS = {
    1: lambda led, arc: (led.replace("| Lượt đã lấy khóa, tính dồn | 121 |", "| Lượt đã lấy khóa, tính dồn | 122 |", 1), arc),
    2: lambda led, arc: (led.replace(ITEM_ANCHOR, ITEM_ANCHOR.replace(TREE, TREE[:-1] + ("0" if TREE[-1] != "0" else "1")), 1), arc),
    3: lambda led, arc: (led.replace(NOTMADE, NOTMADE + " " + NOTMADE, 1), arc),
    4: lambda led, arc: (led.replace(f": {FLOORHEAD.group(5)} phép thử thu thập", f": {int(FLOORHEAD.group(5)) + 1} phép thử thu thập", 1), arc),  # the floor head's collected count grows by one
    5: lambda led, arc: (led, arc.replace(MUTCOUNT, MUTCOUNT.replace(f"{MU['killed']} trong", f"{MU['killed'] - 1} trong"), 1)),  # the journey row's killed count
    9: lambda led, arc: (led.replace(AMEND119, "", 1), arc),  # the amendment of run 119 removed from the sentence of «Hạng mục đang làm»
    6: lambda led, arc: (led, "\n".join([line for line in arc.split("\n") if not line.startswith(JOURNEY_ROW)])),  # the journey row (the whole line) removed from part B
    7: lambda led, arc: (led.replace("220 fingerprint trong tệp khóa", "221 fingerprint trong tệp khóa", 1), arc),
    8: lambda led, arc: (led.replace(f". Trước đó, lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`", f". Lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`", 1), arc),  # the «Trước đó» link loses its marker
}
if SEED:
    assert SEED in MUTATIONS, SEED
    planted = {"1": lambda: "| Lượt đã lấy khóa, tính dồn | 121 |" in led,
               "2": lambda: led.count(ITEM_ANCHOR) >= 1,
               "3": lambda: led.count(NOTMADE) == 1,
               "4": lambda: f": {FLOORHEAD.group(5)} phép thử thu thập" in led,
               "5": lambda: arc.count(MUTCOUNT) >= 1,
               "6": lambda: sum(1 for line in arc.split("\n") if line.startswith(JOURNEY_ROW)) == 1,
               "7": lambda: led.count("220 fingerprint trong tệp khóa") == 1,
               "8": lambda: f". Trước đó, lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`" in led,
               "9": lambda: led.count(AMEND119) == 1}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    led, arc = MUTATIONS[SEED](led, arc)
    led_lines = led.split("\n")
else:
    led_lines = led.split("\n")

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
if ITEMC != "none":
    check(f"two commits after {PREV} in the order item, records ({len(chain)})", len(chain) == 2 and subjects[0].startswith("AD-59 part two tests and mutations:")
          and subjects[1].startswith("AD-59 run 121 records:"))
    ITEM, REC = chain[0][:7], chain[1][:7]
    check(f"item commit is {ITEM} and records commit is {REC}", ITEM == TREE and REC == git("rev-parse", "--short", "HEAD").strip())
    files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
    check(f"item commit carries exactly the item files ({files(ITEM)})", files(ITEM) == sorted(facts["files"]) and len(files(ITEM)) == facts["files_count"] == 1
          and "migrations/registry-runtime.lock.json" not in files(ITEM))
    DIFF = git("diff", "-U0", f"{PREV}..{ITEM}", "--", *facts["files"]).splitlines()
    NEWF = [l[1:] for l in DIFF if l.startswith("+") and re.match(r"\+def test_\w+", l)]
    check(f"the item commit only adds test functions ({len(NEWF)} added, none removed) and they match the facts",
          len(NEWF) == facts["new_funcs"] and not [l for l in DIFF if l.startswith("-") and re.match(r"-def test_\w+", l)]
          and sorted(re.match(r"def (test_\w+)", l).group(1) for l in NEWF) == sorted(facts["new_func_names"]))
else:
    check(f"ONE commit after {PREV}: the records, straight on the records of run 120 ({len(chain)})", len(chain) == 1 and subjects[0].startswith("AD-59 run 121 records:"))
    REC = chain[0][:7]
    check(f"records commit is {REC} and sits on {PREV}", REC == git("rev-parse", "--short", "HEAD").strip() and git("rev-parse", "--short", "HEAD~1").strip() == PREV[:7])
check(f"records commit touches the three record documents {sorted(git('show', '--name-only', '--format=', REC).split())}",
      sorted(git("show", "--name-only", "--format=", REC).split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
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
check(f"counters {counters}", counters == [121, 119, 2, 27, 6, 22])
lich = row(led_lines, "| Lịch |")
check("«Lịch»: runs 120 and 121, totals in words, next review 123, next rà 32 at 131",
      (f"trạng thái `{facts['app']['status']}` ở đầu lượt 120 và lượt 121 (" in lich if facts["app_before"]["state_same"] else
       f"trạng thái `{facts['app']['status']}` ở đầu lượt 121 (lượt 121 mở lúc " in lich
       and f"trước đó `enabled` {facts['app_before']['enabled']}, trạng thái `{facts['app_before']['status']}` ở đầu lượt 119 và lượt 120, sau " in lich)
      and all(s in lich for s in ("Một trăm hai mươi mốt lượt định kỳ có khóa", "một trăm mười chín lượt có tiến triển",
                              "lần thứ 15 mở ở đầu lượt 123", "lần kế ở đầu lượt 131 ", f"nhả khóa lúc {facts['prev_release']}")))
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times, the piece, the mutations, the journey, no fingerprint and no migrate",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`")
      and f"Phép thử và đột biến của phần hai AD-59 {PIECE}" in prev_row
      and f"{MU['killed']} bị bắt" in prev_row and f"{MU['controls_green']} phép đối chứng xanh" in prev_row
      and "hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B" in prev_row and "không fingerprint mới" in prev_row and "không migrate" in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, the tests and mutations of part two, the journey fixed, the plan of run 122 opens part three",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and ITEM_ANCHOR in hd and f"{MU['killed']} trong {MU['total']} đột biến" in hd
      and "hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B" in hd
      and f"Việc kế: lượt {facts['next_run']} mở phần ba theo phiếu" in hd and "004_payments.sql" in hd
      and "trường 8 ở lượt 00:13 ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`)" in hd)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan of run 122 (part three: the sheet first, migration 004_payments.sql, one fingerprint, the lab branch, then the page), the opening names the fixed journey and 9 decisions, the model sentences r119, r121+r118, r120 once each",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi mở phần ba theo phiếu" in vk
      and "migration `004_payments.sql` đưa dòng thanh toán lên `[1, 2, 3, 4]`, một fingerprint mới, nhánh lab, rồi trang phần ba" in vk
      and "hành trình nghiệm thu cố định của phần hai chốt ở lượt" in vk and "9 quyết định ở lưu trữ phần B;" in vk
      and vk.count("`$W/tmp/r119.py` cho lượt viết mã") == 1 and vk.count("`$W/tmp/r121.py` và `$W/tmp/r118.py` cho lượt phép thử") == 1
      and vk.count("`$W/tmp/r120.py` cho lượt vẽ trang") == 1 and vk.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and vk.count("`$W/tmp/r116.py` cho lượt viết mã") == 1)
fp = row(led_lines, "| Fingerprint runtime |")
fp_prev = row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Fingerprint runtime |")
check(f"«Fingerprint runtime» is UNCHANGED: still {F_['fp']} no. {F_['count']} from run 119 (the row is byte-identical to the previous commit's row)",
      fp == fp_prev and fp.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{F_['fp']}` ghi ở lượt")
      and f"{F_['count']} fingerprint trong tệp khóa" in fp and "219 fingerprint trong tệp khóa lúc đó" in fp)
floor = row(led_lines, "| Sàn test |")
floor_prev = row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Sàn test |")
kt = row(led_lines, "| Kiểm thử |")
kt_prev = row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Kiểm thử |")
PREVFLOORHEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", floor_prev)
assert PREVFLOORHEAD, "the previous floor row has no head"
if facts["mode"] == "finished" and D.get("floor_moved"):
    DP, DS = D.get("floor_dpass", 0), D.get("floor_dskip", 0)
    check(f"«Sàn test» moved its head to the tree {TREE} with the new floor {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']} and keeps the «Trước đó» chain of run 119",
          f"trên cây sạch `{TREE}`" in floor and f"{D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in floor
          and f"sàn mới {D['collected']}, {D['passed']}, {D['skipped']}, {D['subtests']}" in floor
          and f"({D['old_floor'][1]} đạt, {D['old_floor'][2]} bỏ qua)" in floor and f"thêm {DP} đạt và {DS} bỏ qua" in floor
          and f"Trước đó, lượt {PREVFLOORHEAD.group(1)} ngày {PREVFLOORHEAD.group(2)} trên cây sạch `{PREVFLOORHEAD.group(3)}`" in floor)
    check("«Kiểm thử» moved its head to the same floor and demotes the old head with its own reason",
          f"Mặc định {D['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lần đạt sàn gần nhất: lượt" in kt
          and f"cây `{TREE}`, sàn mới sau khi thêm các phép thử của phần hai AD-59; lượt {PREVFLOORHEAD.group(1)} ngày {PREVFLOORHEAD.group(2)}, cây `{PREVFLOORHEAD.group(3)}`," in kt)
else:
    old_head = D.get("old_head", "39e913e")
    check(f"«Sàn test» is UNCHANGED: the head still names {old_head} with 1270/776/494/43 and keeps the «Trước đó» chain",
          floor == floor_prev and f"trên cây sạch `{old_head}`" in floor and "1270 phép thử thu thập, 776 đạt, 494 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in floor
          and f". Trước đó, lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`" in floor)
    check("«Kiểm thử» is UNCHANGED (sàn không đổi số)", kt == kt_prev)
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS with the tests and mutations of part two and only part three owed",
      row59.endswith("| IN_PROGRESS |") and ITEM_ANCHOR in row59 and f"{MU['killed']} trong {MU['total']} đột biến" in row59
      and "hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B" in row59 and "còn phần ba | IN_PROGRESS |" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", TREE).strip()  # the full hash is read from Git, never typed
check("sheet: field 5 names the tree (or the item commit) with the fingerprint kept, field 10 the progress, the journey sentence and the not-made list, field 11 the mutation note, field 15 the handoff to run 122",
      "5. Current baseline commit |" in sheet and REC not in sheet and (f"`main` tại `{full}`" in sheet if ITEMC != "none" else f"`main` giữ `{PREV}`" in sheet and "KHÔNG có commit hạng mục" in sheet)
      and "không fingerprint mới" in sheet and f"fingerprint runtime giữ `{F_['fp']}`" in sheet
      and f"phép thử ở `{TREE}`" in sheet and NOTMADE in sheet and JR["day"] in sheet
      and f"Lượt {facts['run']}:" in sheet and f"{MU['killed']} trong {MU['total']} đột biến" in sheet
      and (f"sàn mới {D['collected']} thu thập" in sheet if facts["mode"] == "finished" and D.get("floor_moved") else
           "sàn không đổi số" in sheet if facts["mode"] == "finished" else "bộ mặc định khởi động lúc" in sheet and "vẫn đang chạy lúc ghi sổ" in sheet)
      and f"Lượt {facts['next_run']} mở phần ba theo phiếu" in sheet and "004_payments.sql" in sheet)
check("the not-made list of field 10 stands once in the ledger (seed 3 doubles it)", led.count(NOTMADE) == 1)
check("the journey sentence of field 10 is the file's text (read from the facts, once)", led.count(facts["journey"]["field10_text"]) == 1)
check("the caps of review 12 hold: field 10 and field 11 grew within 700 and 500 whole-run characters (measured, from the facts)",
      facts["total_growth"]["10"] <= 700 and facts["total_growth"]["11"] <= 500 and facts["grown"]["10"] == facts["total_growth"]["10"])
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run {facts['next_run']} (part three: the sheet first, migration 004_payments.sql, one fingerprint, the lab branch, then the page), r78.py once, r120.py once (r117 moved to the general list), the run-121 sentence before the run-120 sentence",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt 122 lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "mở phần ba theo phiếu: bổ sung trường 8, trường 9, trường 11 trước mã (tên bảng, hàm, tệp phép thử), migration `004_payments.sql`" in cp
      and cp.count("r78.py") == 1 and cp.count("`$W/tmp/r120.py`") == 1 and cp.count("`$W/tmp/r117.py`") == 0
      and "Lượt 121 đo đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai" in cp and "Lượt 120 bổ sung trường 8 và trường 11 của phiếu trước khi vẽ trang" in cp
      and cp.index("Lượt 121 đo đột biến") < cp.index("Lượt 120 bổ sung trường 8")
      and f"automation_check.py` ở đầu lượt 122" in cp and "Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in cp and "lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in cp)
check("the repairs of run 120 stay repaired: the lab row names the billing line at level 3 with its re-read, the «Kiểm thử» row names the AD-59 sheet in section 8, r78.py once in the checkpoint",
      len(facts["fixes"]) == 1 and f"dòng thanh toán ở mức 3 theo lần đọc lúc 05:48 ngày 16/12/2026" in row(led_lines, "| Lab |")
      and "phiếu AD-59 ở mục 8" in row(led_lines, "| Kiểm thử |") and cp.count("r78.py") == 1)
check("the repair of this run's full read stands: the amendment sentence of «Hạng mục đang làm» names four sheet amendments with the one of run 119, «Lượt trước» tells the repair and the report-only findings",
      led.count(AMEND119) == 1 and hd.count("commit phiếu `") == 4 and "trường 8 ở lượt 00:13 ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`)" in hd
      and prev_row.count(" Một lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này") == 1 and prev_row.count("Chỉ báo, chưa sửa:") == 1 and len(facts["fixes"]) == 1)
check("«Lượt trước» tells the two repairs of the lab-only tests exactly when the pre-lock rehearsal logs were there (numbers from the facts)",
      ((facts["agents"].get("pre_lock_rehearsal") or {}).get("reh_failed") == 2 and prev_row.count("sửa hai chỗ") == 1 and f"{facts['agents']['pre_lock_rehearsal']['reh_killed']} trong {facts['agents']['pre_lock_rehearsal']['reh_total']} đột biến bị bắt" in prev_row)
      or (facts["agents"].get("pre_lock_rehearsal") is None and "sửa hai chỗ" not in prev_row))
check("a parked agent is named with its status and the totals of the system notification, never as failed",
      all(f"trạng thái `parked`" in prev_row for k in facts["agents"].get("parked", [])) and not any(k in (facts["agents"].get("failed") or {}) for k in facts["agents"].get("parked", [])))
check("«Lượt trước» names the three agents of the run in the shapes the facts hold (a failed one with its status, no invented numbers)",
      (facts["agents"]["reader"] is not None or "chưa có lúc ghi sổ" in prev_row)
      and (facts["agents"]["tests"] is not None or "chưa có lúc ghi sổ" in prev_row
           or (bool((facts["agents"].get("failed") or {}).get("tests")) and f"tệp sử dụng của nó ghi trạng thái `{facts['agents']['failed']['tests']['status']}`" in prev_row))
      and (facts["agents"]["records"] is not None or "chưa có lúc ghi sổ" in prev_row))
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
check(f"journal: the row of run 121 on top ({cells(rows[ji + 2])} cells), the row of run 120 under it",
      rows[ji + 2].startswith(f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |") and cells(rows[ji + 2]) == 6
      and f"{MU['killed']} bị bắt" in rows[ji + 2] and "Hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B" in rows[ji + 2]
      and rows[ji + 3].startswith("| 2026-12-16, 06:30 đến 06:41 | AD-59 |"))
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check(f"decision: the journey row of part two on top ({cells(rows[di + 2])} cells, day {JR['day']}), the design row of 16/12/2026 under it",
      rows[di + 2].startswith(JOURNEY_ROW) and cells(rows[di + 2]) == 6 and f"{MU['killed']} trong {MU['total']} đột biến" in rows[di + 2]
      and "{" not in rows[di + 2] and "}" not in rows[di + 2]
      and rows[di + 3].startswith("| 16/12/2026 | Thiết kế của phần hai AD-59"))
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table: STILL {F_['count']} on top, run 119's row byte-for-byte (no record this run)",
      rows[fi + 2].startswith(f"| {F_['count']} | trước `39e913e`") and f"`{F_['full']}`" in rows[fi + 2]
      and rows[fi + 2] == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n"), f"| {F_['count']} | trước `39e913e`")
      and rows[fi + 3].startswith("| 219 | trước `802bb3b`"))
check("measurements of this run: the targeted tests, the mutations and the default suite (run 120's rows stay)",
      sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần hai (bốn tệp phép thử của phần hai), SQLite rồi PostgreSQL lab, ")
          and (f"cây chưa commit lúc chạy được commit ở `{TREE}`" in r if ITEMC != "none" else f"cây sạch `{PREV[:7]}`, không commit hạng mục" in r)) == 1
      and sum(1 for r in rows if r.startswith("| Đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai AD-59")) == 1
      and sum(1 for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{TREE}`")) == 1
      and sum(1 for r in rows if r.startswith("| Bộ mặc định trên SQLite, cây sạch `0bef152`")) == 1)
last = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)][-1]
prev_les = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md")
last_prev_num = int(re.findall(r"^(\d+)\. ", prev_les, re.M)[-1])
check(f"last lesson {last[:6]} (one more than run 120's last lesson {last_prev_num}, signed with this run)",
      int(last.split(".", 1)[0]) == last_prev_num + 1 and last.endswith(f"Lượt {facts['run']}."))

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59g-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {TREE} uncommitted=0, exit 0, the floor numbers of the ledger ({D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']})",
          d.split("\n")[0].startswith(f"tree {TREE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in d and D["passed"] + D["skipped"] == D["collected"])
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {TREE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"targeted logs: SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped on tree {PREV[:7]}{'+' + 'tests' if ITEMC != 'none' else ''} uncommitted={facts['files_count']}, "
      f"lab {T['lab'][0]} passed on tree {TREE} uncommitted=0, no migrate log",
      f"{T['sqlite'][0]} passed, {T['sqlite'][1]} skipped" in log("AD-59g-sqlite-1.log") and f"{T['lab'][0]} passed" in log("AD-59g-lab-1.log")
      and log("AD-59g-sqlite-1.log").split("\n")[0].startswith(f"tree {PREV[:7]}{'+' + 'tests' if ITEMC != 'none' else ''} uncommitted={facts['files_count']} | AD-59 part two tests, targeted tests on SQLite, AMC_TEST_PG unset, started ")
      and log("AD-59g-lab-1.log").split("\n")[0].startswith(f"tree {TREE} uncommitted=0 | AD-59 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started ")
      and not (W / "logs" / "AD-59g-lab-migrate.log").exists() and not list((W / "logs").glob("AD-59g-fp-append*.out")))
mutlog = log(MU["log"])
check(f"lab mutation log {MU['log']}: first line names the tree {TREE}, {MU['total']} mutants all KILLED, {MU['controls_green']} controls SURVIVED, tree unchanged, exit=0, the RESULT line of the facts",
      mutlog.split("\n")[0].startswith(f"tree {TREE} uncommitted=0 | mutations of part two on the lab (probe_mutate.py, in memory), started ")
      and len(re.findall(r"^mutation \d+ \(\w+, .*\): KILLED \|", mutlog, re.M)) == MU["total"] == len(re.findall(r"^mutation \d+ \(", mutlog, re.M))
      and len(re.findall(r"^control \S+ \(.+\): SURVIVED \|", mutlog, re.M)) == MU["controls_green"] == 3
      and "tree before the mutations: [] | after: []" in mutlog and re.search(r"^exit=0$", mutlog, re.M)
      and f"RESULT: {MU['killed']} of {MU['total']} mutations killed; controls that stayed green: {MU['controls_green']} of {MU['controls_total']}" in mutlog)
sqlarm = (W / "tmp" / "r121-w0" / "logs" / MU["sqlite_arm"]["log"])
SQLTXT2 = sqlarm.read_text(encoding="utf-8", errors="replace") if sqlarm.exists() else ""
EX = MU["sqlite_arm"]["exit"]
check(f"the SQLite arm of the driver ({MU['sqlite_arm']['log']}) exists and carries the verdict of the facts ({MU['sqlite_arm']['killed']} of {MU['sqlite_arm']['total']}"
      + (f", exit {EX}" if EX is not None else ", no exit line in the log") + ")",
      sqlarm.exists() and re.search(rf"RESULT: {MU['sqlite_arm']['killed']} of {MU['sqlite_arm']['total']} mutations killed", SQLTXT2)
      and (EX is None or re.search(rf"^exit={EX}$", SQLTXT2, re.M)))
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock record: {len(keys)} fingerprints, newest {F_['fp']} from run 119, the checks APPROVED, no append log",
      len(keys) == F_["count"] == 220 and keys[-1].startswith(F_["fp"])
      and "RESULT: APPROVED" in log("AD-59g-fpcheck-head.out")
      and (ITEMC == "none" or "RESULT: APPROVED" in log("AD-59g-fp-check-committed.out"))
      and "APPROVABLE" not in log("AD-59g-fpcheck-head.out") and not (W / "logs" / "AD-59g-fp-append.out").exists())
check("ruff and the write: ruff clean when the item commit exists, the write completed",
      (ITEMC == "none" or "All checks passed!" in log("AD-59g-ruff.log")) and "written" in log("AD-59g-write.out"))
check("lock copy and release log: item AD-59, own token masked, run-end",
      "item=AD-59" in log("AD-59g-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59g-lock.txt")
      and (not (W / "logs" / "AD-59g-release.log").exists() or "nhả khóa lúc" in log("AD-59g-release.log")))
check("facts file agrees with the ledger: counters, tree, item commit or none, floor or running state, fingerprint unchanged, journey counts",
      facts["counters_after"] == counters and facts["tree"] == TREE and facts["prev"] == PREV
      and facts["fingerprint"]["recorded"] is False and facts["mutations"]["killed"] == facts["mutations"]["total"]
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == [int(FLOORHEAD.group(5)), int(FLOORHEAD.group(6)), int(FLOORHEAD.group(7)), int(FLOORHEAD.group(8))]
           and FLOORHEAD.group(3) == (TREE if D.get("floor_moved") else D.get("old_head", "39e913e"))))
check("model calls before and after: 0", "model calls before: 0" in log("AD-59g-model-before.txt") and "model calls after: 0" in log("AD-59g-model-after.txt"))
agents = facts["agents"]
ts = W / "evidence" / "AD-59" / "token-scan-121.txt"
if ts.exists():
    check("token scan of the run is CLEAN (the token lives only in the run-begin record)", "SCAN clean" in ts.read_text(encoding="utf-8", errors="replace") and "TOKEN OUTSIDE" not in ts.read_text(encoding="utf-8", errors="replace"))
else:
    OUT.append("note token scan absent (post-release step; the guard already checked the token of the lock against the changed files)")

if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-121.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
