"""Run 122: the spot check of the committed records of the run, by commands that share no code with r122.py (the reading is done
from Git, the logs, the facts file and the lock file). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 9: a counter, the item hash in «Hạng mục đang làm», a doubled not-made list, a
floor number, a lost decision row, a lost «Trước đó» link, a wrong fingerprint count, a lost erratum row, a lost lab-rebuild sentence) and at least one check
is required to go RED: a control that never fires proves nothing. Every fault is planted on WHOLE lines and every seed asserts it
is plantable on this ledger before the fault is applied. Seeds 4 and 6 exercise the floor rows and run in the finished mode only.
Usage: r122_spotcheck.py <repo> <W> [--seed=N]"""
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
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-122.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)  # the lock file text in the facts holds the start
CODE, PREV, SHEET = facts["head"], facts["prev"], facts["sheet_commit"]
T, F_ = facts["tests"], facts["fingerprint"]
D = facts["default"]
FX = facts["fixes_numbers"]
LB_, ST_ = facts["lab"], facts["stop"]  # patch 5: read before every check that uses them
LED_LINES = led.split("\n")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
HD_ANCHOR = f"phần ba có mã ở `{CODE}`"
HD_LINE = row(LED_LINES, "| Hạng mục đang làm |")
NOTMADE = "Chưa làm: trang phần ba, đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần ba."
FLOOR_LINE = row(LED_LINES, "| Sàn test |")
OLDHEAD = re.search(r"Trước đó, lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", FLOOR_LINE)  # the link to the run-121 head
assert OLDHEAD, "the floor row of the committed ledger has no «Trước đó» link"
FP_LINE = row(LED_LINES, "| Fingerprint runtime |")
LAB_LINE = row(LED_LINES, "| Lab |")
H59 = next(i for i, r in enumerate(LED_LINES) if r.startswith("### AD-59 · "))
NOTMADE_LINE = next(r for r in LED_LINES[H59:] if r.startswith("| 10. Acceptance criteria |"))
MUTCOUNT = f"{FX['ndec_after']} quyết định ở lưu trữ phần B"  # seed 5 lowers the measured count of the decisions
DECISION_ANCHOR = "| {day} | Thiết kế của phần ba AD-59".format(day=facts["day"])
ERRATUM_ANCHOR = "| {day} | Đính chính ngày của dòng «Hành trình nghiệm thu cố định của phần một AD-59»".format(day=facts["day"])
MUTATIONS = {
    1: lambda l, a: ("\n".join((COUNTER_LINE.replace("| 122 |", "| 123 |", 1) if r == COUNTER_LINE else r) for r in l.split("\n")), a),
    2: lambda l, a: ("\n".join((HD_LINE.replace(HD_ANCHOR, HD_ANCHOR.replace(CODE, CODE[:-1] + ("0" if CODE[-1] != "0" else "1")), 1) if r == HD_LINE else r) for r in l.split("\n")), a),
    3: lambda l, a: ("\n".join((NOTMADE_LINE.replace(NOTMADE, NOTMADE + " " + NOTMADE, 1) if r == NOTMADE_LINE else r) for r in l.split("\n")), a),
    4: lambda l, a: ("\n".join((FLOOR_LINE.replace(f"{D['collected']} phép thử thu thập", f"{D['collected'] + 1} phép thử thu thập", 1) if r == FLOOR_LINE else r) for r in l.split("\n")), a),
    5: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(DECISION_ANCHOR))),
    6: lambda l, a: ("\n".join((FLOOR_LINE.replace(f". Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `{OLDHEAD.group(3)}`",
                                                   f". Lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `{OLDHEAD.group(3)}`", 1) if r == FLOOR_LINE else r) for r in l.split("\n")), a),
    7: lambda l, a: ("\n".join((FP_LINE.replace(f"{F_['count']} fingerprint trong tệp khóa; ", f"{F_['count'] + 1} fingerprint trong tệp khóa; ", 1) if r == FP_LINE else r) for r in l.split("\n")), a),
    8: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(ERRATUM_ANCHOR))),
    9: lambda l, a: ("\n".join((LAB_LINE.replace("Lab dựng lại từ rỗng lúc", "Lab dựng lại lúc (seed 9) ", 1) if r == LAB_LINE else r) for r in l.split("\n")), a),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    if SEED in (4, 6):
        assert facts["mode"] == "finished", "the seeded faults exercise the floor rows: run them in the finished mode"
    planted = {"1": lambda: COUNTER_LINE == "| Lượt đã lấy khóa, tính dồn | 122 | Không |",
               "2": lambda: HD_ANCHOR in HD_LINE,
               "3": lambda: led.count(NOTMADE) == 1,
               "4": lambda: f"{D['collected']} phép thử thu thập" in FLOOR_LINE,
               "5": lambda: sum(1 for r in arc.split("\n") if r.startswith(DECISION_ANCHOR)) == 1,
               "6": lambda: f". Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `{OLDHEAD.group(3)}`" in FLOOR_LINE,
               "7": lambda: FP_LINE.count(f"{F_['count']} fingerprint trong tệp khóa; ") == 1,
               "8": lambda: sum(1 for r in arc.split("\n") if r.startswith(ERRATUM_ANCHOR)) == 1,
               "9": lambda: f"Lab dựng lại từ rỗng lúc {facts['lab']['rebuild_at']} ngày {facts['lab']['rebuild_day']}" in LAB_LINE}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    led, arc = MUTATIONS[SEED](led, arc)
    led_lines = led.split("\n")
else:
    led_lines = led.split("\n")

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
check(f"three commits after {PREV} in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 122 sheet:")
      and subjects[1].startswith("AD-59 part three code:") and subjects[2].startswith("AD-59 run 122 records:"))
SHEET7, ITEM, REC = (c[:7] for c in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"sheet commit carries only the ledger ({files(SHEET7)})", files(SHEET7) == ["docs/AMC-AUTO-DEV-LEDGER.md"] and SHEET7 == SHEET)
check(f"item commit carries exactly the item files plus the lock record ({len(facts['files'])})", files(ITEM) == sorted(facts["files"])
      and "migrations/registry-runtime.lock.json" in files(ITEM) and len(files(ITEM)) == facts["files_count"] == 12)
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
check(f"counters {counters}", counters == [122, 120, 2, 27 + facts["tally_delta"], 7, 23])
lich = row(led_lines, "| Lịch |")
app_now, app_before = facts["app"], facts["app_before"]
check("«Lịch»: the schedule sentence in the shape this run wrote, totals in words, next review and next rà 32 as the facts say",
      ((f"trạng thái `{app_now['status']}` ở đầu lượt 121 và lượt 122 (" in lich) if app_before["state_same"] else
       (f"trạng thái `{app_now['status']}` ở đầu lượt 122 (lượt 122 mở lúc " in lich and f"trước đó `enabled` {app_before['enabled']}, trạng thái `{app_before['status']}`" in lich))
      and all(s in lich for s in ("Một trăm hai mươi hai lượt định kỳ có khóa", "một trăm hai mươi lượt có tiến triển",
                                  f"lần thứ 15 mở ở đầu lượt {facts['next_review_run']}", f"lần kế ở đầu lượt {facts['next_r32']} ", f"nhả khóa lúc {facts['prev_release']}")))
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times, item commit, the migration, the gateway and the lab that ran 004 before the lock",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`") and f"`{ITEM}`" in prev_row
      and "004_payments.sql" in prev_row and "cổng giả định `AssumedGateway` trong tiến trình" in prev_row and "nhắc nợ `past_due` rồi `unpaid`" in prev_row
      and ("trước khóa" in prev_row and "migrate dưới khóa thấy hiện hành" in prev_row))
check("«Lượt trước» carries the two verifications of the full read with their counted numbers and keeps the other flags",
      "Hai việc của bản đọc trọn sổ xử lý ở lượt này" in prev_row and f"giữ khóa {FX['hold_109']} phút" in prev_row
      and prev_row.count("không kiểm được từ sổ") == 1 and prev_row.index("không kiểm được từ sổ") < prev_row.index("Chỉ báo, chưa sửa")
      and f"{FX['p116']} đạt {FX['k116']} bỏ qua" in prev_row and f"{FX['p117']} đạt {FX['k117']} bỏ qua" in prev_row
      and f"{FX['funcs_116']} hàm phép thử ở cả hai commit" in prev_row and prev_row.count("Chỉ báo, chưa sửa") == 1
      and f"dòng thứ hai của bảng blocker ở mục 11 có {FX['n_closes'][12]} ô cho {FX['n_closes'][13]} cột" in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, parts one and two complete, part three has its code, next run 123 draws its page, five sheet amendments named",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and HD_ANCHOR in hd and f"lượt {facts['next_run']} vẽ trang phần ba" in hd
      and f"trường 8, trường 9, trường 11 ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']} (phần ba; commit phiếu `{SHEET}`)" in hd
      and hd.count("commit phiếu `") == 5 and "Phần ba chưa viết mã" not in hd)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan of run 123 (field 8 for the page before the page, the Chromium journey, the mutations and the fixed journey of part three in a later run), the measured count of the decisions, the three model sentences once each",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi vẽ trang phần ba theo phiếu" in vk and "bổ sung trường 8 cho trang trước khi vẽ trang" in vk
      and MUTCOUNT in vk and "9 quyết định ở lưu trữ phần B" not in vk and f"bổ sung phần ba ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']}" in vk
      and vk.count("`$W/tmp/r120.py` cho lượt vẽ trang") == 1 and vk.count("`$W/tmp/r119.py` cho lượt viết mã") == 1
      and vk.count("`$W/tmp/r121.py` và `$W/tmp/r118.py` cho lượt phép thử") == 1
      and vk.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and vk.count("`$W/tmp/r116.py` cho lượt viết mã") == 1)
fp = row(led_lines, "| Fingerprint runtime |")
check(f"«Fingerprint runtime» has a NEW head: {F_['fp']} no. {F_['count']} (recorded before the migrate), run 119's abed244c30bd kept behind «trước đó»",
      fp.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{F_['fp']}` ghi ở lượt {F_['appended']} ngày {F_['append_day']} sau khi thêm mã phần ba của AD-59")
      and f"{F_['count']} fingerprint trong tệp khóa" in fp and "trước đó fingerprint `abed244c30bd` ghi ở lượt 04:55 ngày 16/12/2026" in fp
      and "220 fingerprint trong tệp khóa lúc đó" in fp)
floor = row(led_lines, "| Sàn test |")
kt = row(led_lines, "| Kiểm thử |")
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_floor = row(prev_led.split("\n"), "| Sàn test |")
prev_kt = row(prev_led.split("\n"), "| Kiểm thử |")
if facts["mode"] == "finished":
    head = re.search(rf"Mặc định \(SQLite\): chạy lại ở lượt {D['suite_at']} ngày {D['suite_day']} trên cây sạch `{CODE}` \(mã phần ba của AD-59[^|]*\): {D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt \([^)]*\)[^|]*?sàn mới {D['collected']}, {D['passed']}, {D['skipped']}, {D['subtests']}\. Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `{OLDHEAD.group(3)}`", floor)
    check("«Sàn test»: NEW floor head on the item commit with the moved numbers and their reason, the old head kept behind «Trước đó»",
          head is not None and floor.count("Trước đó, ") >= 1 and "đều do tệp mới `tests/test_billing_payments.py` của phần ba" in floor
          and f"Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `{OLDHEAD.group(3)}`" in floor
          and "1275 phép thử thu thập, 778 đạt, 497 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in floor)  # the old head's numbers, intact behind the chain
    check("«Kiểm thử» starts with the new floor head naming the item commit and the reason",
          kt.startswith(f"| Kiểm thử | Mặc định {D['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lần đạt sàn gần nhất: lượt {D['suite_at']} ngày {D['suite_day']}, cây `{CODE}`, sàn mới sau khi thêm tệp `tests/test_billing_payments.py` của phần ba AD-59;"))
else:
    check("«Sàn test» and «Kiểm thử» stay as run 121 wrote them (the suite was still running)", floor == prev_floor and kt == prev_kt and "vẫn đang chạy lúc ghi sổ" in prev_row)
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS with part three's code and the three pieces still owed",
      row59.endswith("| IN_PROGRESS |") and HD_ANCHOR in row59 and "004_payments.sql" in row59
      and "còn trang phần ba, đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần ba | IN_PROGRESS |" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()  # the full hash is read from Git, never typed
check("sheet: field 5 names the item commit on the sheet commit, field 10 the progress and the not-made list, field 11 the progress note within the amendment's budget, field 15 the handoff to run 123",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and "cha là commit bổ sung phiếu" in sheet and "mức 4" in sheet
      and "cổng giả định trong tiến trình trả lời tất định theo `simulated_outcome`" in sheet and NOTMADE in sheet
      and f"Lượt {facts['run']}:" in sheet and "tests/test_billing_payments.py" in sheet
      and (f"sàn mới {D['collected']} ({D['passed']} đạt, {D['skipped']} bỏ qua)" in sheet if facts["mode"] == "finished"
           else "bộ mặc định khởi động lúc" in sheet and "vẫn đang chạy lúc ghi sổ" in sheet)
      and f"Lượt {facts['next_run']} vẽ trang phần ba" in sheet and "bổ sung trường 8 cho trang TRƯỚC khi vẽ trang" in sheet)
check("the not-made list of field 10 stands once in the ledger (seed 3 doubles it)", led.count(NOTMADE) == 1)
amend11 = facts["sheet"]["amend11"]
check(f"the amendment of field 11 and the progress note fit the cap of 500 whole-run characters (amendment measured {amend11})",
      "Bổ sung ở lượt 122: tệp mới `tests/test_billing_payments.py`" in led and amend11 <= 360
      and f"note budget {facts['sheet']['note_budget']}" not in led)  # the budget itself is never printed into the ledger
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 123 (field 8 for the page before the page, the Chromium journey, then the mutations and the fixed journey of part three in a later run), each standing clause once, the lab runs the billing line at level 4",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt 123 lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "bổ sung trường 8 cho trang trước khi vẽ trang" in cp and "của thanh toán ở mức 4" in cp and "Lượt 122 bổ sung trường 8, trường 9, trường 11 của phiếu trước khi viết mã" in cp
      and cp.count("r78.py") == 1 and cp.count("`$W/tmp/r120.py`") == 1 and cp.count("`$W/tmp/r117.py`") == 0
      and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp
      and f"lab dựng lại từ rỗng lúc {LB_['rebuild_at']} ngày {LB_['rebuild_day']} sau lần reset Docker Desktop ngày {ST_['day']}" in cp
      and "thì đầu lượt phải `up`, kiểm fingerprint APPROVED, rồi `migrate`" in cp and "bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại, chia một lượt đo" in cp)
LB_, ST_ = facts["lab"], facts["stop"]
check("the lab row of the ledger names level 4 with the sentence about the pre-lock rehearsal and the rebuild from empty (seed 9 drops its words), and «Lượt trước» says the same and names the scratch copy and the stop",
      "dòng thanh toán ở mức 4" in row(led_lines, "| Lab |") and "trước khóa" in row(led_lines, "| Lab |")
      and f"Lab dựng lại từ rỗng lúc {LB_['rebuild_at']} ngày {LB_['rebuild_day']}" in row(led_lines, "| Lab |") and "`$W/logs/labrebuild-1-versions.out`" in row(led_lines, "| Lab |")
      and f"«Reset to factory defaults» lúc {ST_['reset_at']} ngày {ST_['day']}" in row(led_lines, "| Lab |") and "bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại" in row(led_lines, "| Lab |")
      and "áp lên lab ở lượt tập dượt trước khóa" in prev_row and "trên bản sao nháp của lab (`amc_test_r122_scratch`)" in prev_row
      and f"vòng lặp dừng từ {ST_['at']} ngày {ST_['day']}" in prev_row and f"lần gần nhất lúc {ST_['resume_at']} ngày {ST_['resume_day']}" in prev_row
      and f"{ST_['error_arrivals']} lượt liên tiếp cùng lỗi môi trường" in prev_row and f"{ST_['stop_arrivals']} lượt đến từ {ST_['first_stop_at']} đến {ST_['last_stop_at']}" in prev_row
      and "giả định ghi ở đây" in prev_row and prev_row.count("Bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại") == 1)
check("section 11 gains the two risk rows of this run: the Docker Desktop reset (with the lab rebuilt) and the lockless arrivals of the stop state",
      sum(1 for r in led.split("\n") if r.startswith(f"| Docker Desktop bị «Reset to factory defaults» lúc {ST_['reset_at']} ngày {ST_['day']}")) == 1
      and sum(1 for r in led.split("\n") if r.startswith("| `CronPauseSelf` trả `paused:false`")) == 1
      and all(cells(r) == 4 for r in led.split("\n") if r.startswith(("| Docker Desktop bị «Reset to factory defaults»", "| `CronPauseSelf` trả `paused:false`"))))
check("«Lịch» says that the gap of this run crosses a day (the stop of the loop) in a sentence of its own",
      f"Khoảng cách {facts['gap']} phút từ lúc lượt 121 nhả khóa ngày 16/12/2026 đến lúc lượt 122 lấy khóa đi qua lần dừng của vòng lặp" in lich
      and f"từ {ST_['at']} ngày {ST_['day']} đến {ST_['resume_at']} ngày {ST_['resume_day']}" in lich)
check("section 9: the M3 sentence repaired earlier stays", "Ghi tiêu chí vào đây trước khi bắt đầu — đã ghi ở đoạn ngay dưới đây (lượt 00:22 ngày 12/12/2026); M3 chốt lúc 01:00 ngày 13/12/2026 (đoạn «M3 chốt» ở dưới)." in led)
check("the repairs of runs 117, 118 and 120 stay repaired: «Chưa có người chấm.» once, «không tự tạo lịch mới» once, «bốn đường ghi» gone outside «Lượt trước», the risk row still open, the lab row names its re-read",
      row(led.split("\n"), "| Chất lượng đầu ra |").count("Chưa có người chấm.") == 1 and cp.count("không tự tạo lịch mới") == 1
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
check(f"journal: the row of run 122 on top ({cells(rows[ji + 2])} cells), the row of run 121 under it",
      rows[ji + 2].startswith(f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |") and cells(rows[ji + 2]) == 6 and f"`{ITEM}`" in rows[ji + 2]
      and rows[ji + 3].startswith("| 2026-12-16, 09:05 đến 09:36 | AD-59 |"))
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check(f"TWO decision rows on top of part B: the design of part three ({cells(rows[di + 2])} cells, both commits inside) and the erratum of the part-one journey date under it",
      rows[di + 2].startswith(DECISION_ANCHOR) and cells(rows[di + 2]) == 6 and f"`{SHEET}`" in rows[di + 2] and f"`{ITEM}`" in rows[di + 2]
      and "{" not in rows[di + 2] and "}" not in rows[di + 2]
      and rows[di + 3].startswith(ERRATUM_ANCHOR) and cells(rows[di + 3]) == 6 and "b9b207c" in rows[di + 3] and "15/12/2026" in rows[di + 3] and "16/12/2026" in rows[di + 3]
      and rows[di + 4].startswith("| 16/12/2026 | Hành trình nghiệm thu cố định của phần hai AD-59"))
check("the part-one journey row keeps its (wrong) date: the archive only gains lines", sum(1 for r in rows if r.startswith("| 15/12/2026 | Mỗi phần của `AD-59` đóng bằng một hành trình nghiệm thu cố định")) == 1)
check("the corrected statement of the 78-minute hold stands in the erratum-run records and the review-14 text keeps its 77",
      sum(1 for r in rows if "lượt 113 cũng giữ khóa 78 phút" in r) == FX["n_fix78"] and sum(1 for r in rows if "lượt 113 cũng 77 phút" in r) == FX["n_77"])
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table: {F_['count']} on top (the item commit, the full fingerprint from the facts)", rows[fi + 2].startswith(f"| {F_['count']} | trước `{CODE}`")
      and f"`{F_['full']}`" in rows[fi + 2] and rows[fi + 3].startswith("| 220 | trước `39e913e`"))
check("measurements of this run: the targeted tests of part three, the default suite (run 121's rows stay)",
      sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần ba (`tests/test_billing_payments.py` mới")) == 1
      and sum(1 for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")) == 1
      and sum(1 for r in rows if r.startswith("| Bộ mặc định trên SQLite, cây sạch `9e40027`")) == 1)
last = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)][-1]
check(f"last lesson {last[:6]}", last.startswith("170. Một luật chốt ở mức cơ sở dữ liệu") and last.endswith(f"Lượt {facts['run']}."))

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59h-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {CODE} uncommitted=0, exit 0, {D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests",
          d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in d)
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"targeted logs: SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, lab {T['lab'][0]} passed, both on tree {SHEET}+part3",
      f"{T['sqlite'][0]} passed, {T['sqlite'][1]} skipped" in log("AD-59h-sqlite-1.log") and f"{T['lab'][0]} passed" in log("AD-59h-lab-1.log")
      and log("AD-59h-sqlite-1.log").split("\n")[0].startswith(f"tree {SHEET}+part3 uncommitted=") and log("AD-59h-lab-1.log").split("\n")[0].startswith(f"tree {SHEET}+part3 uncommitted=")
      and "AMC_TEST_PG unset" in log("AD-59h-sqlite-1.log").split("\n")[0] and "AMC_TEST_PG=1" in log("AD-59h-lab-1.log").split("\n")[0])
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file: {len(keys)} fingerprints, newest is this run's {F_['fp']}; the head check APPROVED, the copied-tree check APPROVABLE, the append recorded it, the committed tree APPROVED",
      len(keys) == F_["count"] == 221 and keys[-1].startswith(F_["fp"])
      and "RESULT: APPROVED" in log("AD-59h-fpcheck-head.out") and "RESULT: APPROVABLE" in log("AD-59h-fp-check.out")
      and f"recorded {F_['full']}" in log("AD-59h-fp-append.out") and "RESULT: APPROVED" in log("AD-59h-fp-check-2.out")
      and "RESULT: APPROVED" in log("AD-59h-fp-check-committed.out") and not (W / "logs" / "AD-59h-fp-append-1.out").exists())
check("migrate, ruff, sheet logs: the migrate ran AFTER the append and ends current, ruff clean, the sheet commit logged",
      "Migrations and releases are current." in log("AD-59h-lab-migrate.log")
      and (W / "logs" / "AD-59h-fp-append.out").stat().st_mtime < (W / "logs" / "AD-59h-lab-migrate.log").stat().st_mtime
      and "All checks passed!" in log("AD-59h-ruff.log") and "written" in log("AD-59h-sheet-write.out"))
check("lock copy and release log: item AD-59, own token masked, run-end",
      "item=AD-59" in log("AD-59h-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59h-lock.txt") and "nhả khóa lúc" in log("AD-59h-release.log") and "run lock released" in log("AD-59h-release.log"))
check("facts file agrees with the ledger: counters, item commit, sheet commit, floor or running state", facts["counters_after"] == counters and facts["head"] == ITEM
      and facts["sheet_commit"] == SHEET and facts["prev"] == PREV
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == [int(D["collected"]), int(D["passed"]), int(D["skipped"]), int(D["subtests"])]))
ts = W / "evidence" / "AD-59" / "token-scan-122.txt"
if ts.exists():
    check("token scan of the run is CLEAN (the token lives only in the run-begin record)", "SCAN clean" in ts.read_text(encoding="utf-8", errors="replace") and "TOKEN OUTSIDE" not in ts.read_text(encoding="utf-8", errors="replace"))
else:
    OUT.append("note token scan absent (post-release step; the guard already checked the token of the lock against the changed files)")
check("model calls before and after: 0", "model calls before: 0" in log("AD-59h-model-before.txt") and "model calls after: 0" in log("AD-59h-model-after.txt"))
agents = facts["agents"]
check("the agents named in «Lượt trước» agree with the facts (whichever usage files existed are named, no invented numbers)",
      (agents["reader"] is not None or "chưa có lúc ghi sổ" in prev_row) and (agents["code"] is not None or "tệp sử dụng của nó chưa có lúc ghi sổ" in prev_row
           or (bool((agents.get("failed") or {}).get("code")) and f"tệp sử dụng của nó ghi trạng thái `{agents['failed']['code']['status']}`" in prev_row))
      and (agents["records"] is not None or "chưa có lúc ghi sổ" in prev_row))
check("the lab version the facts carry answers [1, 2, 3, 4] when the under-lock read exists",
      facts["lab"]["version_after_migrate"] is None or facts["lab"]["version_after_migrate"] == "billing_versions [1, 2, 3, 4]")

if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-122.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
