"""Run 125: the spot check of the committed records of the run, by commands that share no code with r125.py (the reading is done
from Git, the logs, the facts file and the lock file). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 6: a counter, the item commit in «Hạng mục đang làm», a doubled not-made list,
a floor number, a lost fingerprint-table row, a lost journal row of run 125) and at least one check is required to go RED: a
control that never fires proves nothing. Every fault is planted on WHOLE lines and every seed asserts it is plantable on this
ledger before the fault is applied. Seed 4 exercises the floor rows and runs in the finished mode only.
Usage: r125_spotcheck.py <repo> <W> [--seed=N]"""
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
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-125.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)
CODE, PREV, SHEET = facts["head"], facts["prev"], facts["sheet_commit"]
T_, FP, MUTF = facts["tests"], facts["fingerprint"], facts["mutations"]
D = facts["default"]
LED_LINES = led.split("\n")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
HD_LINE = row(LED_LINES, "| Hạng mục đang làm |")
HD_ANCHOR = f"Phần ba có phép thử và đột biến ở `{CODE}` từ lượt"
NOTMADE = "Chưa làm: `docs/BILLING-OPERATIONS.md`, một lượt trang hiện ghi chú của quyết định."
H59 = next(i for i, r in enumerate(LED_LINES) if r.startswith("### AD-59 · "))
NOTMADE_LINE = next(r for r in LED_LINES[H59:] if r.startswith("| 10. Acceptance criteria |"))
FP_LINE = row(LED_LINES, "| Fingerprint runtime |")
FLOOR_LINE = row(LED_LINES, "| Sàn test |")
JOURNAL_ANCHOR = f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |"
FPTAB_ANCHOR = f"| {FP['count']} | trước `{CODE}`"
MUTATIONS = {
    1: lambda l, a: ("\n".join((COUNTER_LINE.replace("| 125 |", "| 126 |", 1) if r == COUNTER_LINE else r) for r in l.split("\n")), a),
    2: lambda l, a: ("\n".join((HD_LINE.replace(HD_ANCHOR, HD_ANCHOR.replace(CODE, CODE[:-1] + ("0" if CODE[-1] != "0" else "1")), 1) if r == HD_LINE else r) for r in l.split("\n")), a),
    3: lambda l, a: ("\n".join((NOTMADE_LINE.replace(NOTMADE, NOTMADE + " " + NOTMADE, 1) if r == NOTMADE_LINE else r) for r in l.split("\n")), a),
    4: lambda l, a: ("\n".join((FLOOR_LINE.replace(f"{D['collected']} phép thử thu thập", f"{D['collected'] + 1} phép thử thu thập", 1) if r == FLOOR_LINE else r) for r in l.split("\n")), a) if facts["mode"] == "finished" else (l, a),
    5: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(FPTAB_ANCHOR))),
    6: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(JOURNAL_ANCHOR))),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    if SEED == 4:
        assert facts["mode"] == "finished", "the seeded fault exercises the floor row: run it in the finished mode"
    planted = {"1": lambda: COUNTER_LINE == "| Lượt đã lấy khóa, tính dồn | 125 | Không |",
               "2": lambda: HD_ANCHOR in HD_LINE,
               "3": lambda: led.count(NOTMADE) == 1,
               "4": lambda: f"{D['collected']} phép thử thu thập" in FLOOR_LINE,
               "5": lambda: sum(1 for r in arc.split("\n") if r.startswith(FPTAB_ANCHOR)) == 1,
               "6": lambda: sum(1 for r in arc.split("\n") if r.startswith(JOURNAL_ANCHOR)) == 1}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    led, arc = MUTATIONS[SEED](led, arc)
    led_lines = led.split("\n")
else:
    led_lines = led.split("\n")

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
check(f"three commits after {PREV} in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 125 sheet:")
      and subjects[1].startswith("AD-59 part three except tests:") and subjects[2].startswith("AD-59 run 125 records:"))
SHEET7, ITEM, REC = (c[:7] for c in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"sheet commit carries only the ledger ({files(SHEET7)})", files(SHEET7) == ["docs/AMC-AUTO-DEV-LEDGER.md"] and SHEET7 == SHEET)
check(f"item commit carries exactly the two item files plus the lock record ({len(facts['files'])})", files(ITEM) == sorted(facts["files"])
      and "migrations/registry-runtime.lock.json" in files(ITEM) and len(files(ITEM)) == facts["files_count"] == 3)
check(f"records commit touches the three record documents {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check(f"archive of the records commit only gains lines ({[n.split(chr(9))[0:2] for n in num if 'ARCHIVE' in n]})",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and sum(int(n.split("\t")[0]) for n in num if "ARCHIVE" in n) >= 8)
check(f"branch main, tree clean, no lock, backup == HEAD ({git('rev-parse', '--short', 'HEAD').strip()})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("no migrate log of this run exists (the run must not migrate)", not (W / "logs" / "AD-59k-lab-migrate.log").exists())

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters} (a run with progress since review 15: the counter reads 2)", counters == [125, 123, 2, 45 + facts["tally_delta"], 2, 26])
review_note = row(led_lines, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip()
check(f"the note of the review counter keeps review 15 of run 123 (no reset this run)", review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026")
lich = row(led_lines, "| Lịch |")
check("«Lịch»: the review clause keeps review 15 with review 16 at run 131, the totals in words read 125 and 123, the two latest runs are 124 and 125",
      "review 8 gần nhất ở đầu lượt 17:46 ngày 17/12/2026 (lần thứ 15), lần thứ 16 mở ở đầu lượt 131 " in lich
      and "Một trăm hai mươi lăm lượt định kỳ có khóa" in lich and "một trăm hai mươi ba lượt có tiến triển" in lich
      and f"trạng thái `{facts['app']['status']}` ở đầu lượt 124 và lượt 125 (lượt 125 mở lúc " in lich and f"nhả khóa lúc {facts['prev_release']}" in lich)
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times, the item commit, the de-duplicated guard and the new fingerprint, and says NO migrate ran",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`") and f"`{CODE}`" in prev_row
      and "lớp bảo vệ của `write_run`" in prev_row and f"fingerprint runtime `{FP['fp']}` ({FP['count']} trong tệp khóa)" in prev_row and "không migrate trong lượt này" in prev_row)
check("«Lượt trước» carries the open «Chỉ báo, chưa sửa» list with counts re-read, the corrected death time 18:11 of run 124's dead agents and the full reader of this run",
      "Chỉ báo, chưa sửa" in prev_row and "đều đứng trong «Việc kế» hai lần" in prev_row
      and f"chưa nói đến lần chạy lại ở lượt {facts['carried_reports']['pg_rerun_run']} khi đóng AD-60" in prev_row
      and "18:11 giờ địa phương" in prev_row and "Bản đọc trọn sổ của lượt 125" in prev_row and "chưa làm, đọc lại" not in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, part three's tests and mutations at the item commit, eight sheet amendments named, next run 126 writes the operations document",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and HD_ANCHOR in hd and f"lượt {facts['next_run']} viết `docs/BILLING-OPERATIONS.md`" in hd
      and f"trường 8, trường 11 ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']} (phép thử và đột biến của phần ba; commit phiếu `{SHEET}`)" in hd
      and hd.count("commit phiếu `") == 8)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan of run 126 (docs/BILLING-OPERATIONS.md), review 16 at run 131, the amendment list carries part three and the fixed journeys, the decision count re-read",
      f"Việc kế: lượt {facts['next_run']} viết `docs/BILLING-OPERATIONS.md`" in vk
      and f"lần thứ 16 mở ở đầu lượt 131 " in vk
      and f"bổ sung phép thử và đột biến của phần ba ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']}" in vk
      and f"hành trình nghiệm thu cố định của phần ba chốt ở lượt {facts['at']} ngày {facts['write_day']}" in vk
      and f"{facts['mutations']['killed']} trên {facts['mutations']['total']} đột biến bị bắt trên lab" in vk
      and bool(re.search(r"\), (\d+) quyết định ở lưu trữ phần B;", vk))
      and int(re.search(r"\), (\d+) quyết định ở lưu trữ phần B;", vk).group(1)) == (facts["decisions"]["after"] if not facts["decisions"]["mismatch"] else facts["decisions"]["row_carried"])
      and "hành trình nghiệm thu cố định của phần hai chốt" in vk)
fp = row(led_lines, "| Fingerprint runtime |")
check(f"«Fingerprint runtime»: {FP['fp']} no. {FP['count']} on top with NO migrate said, the record of run 124 moved behind (seed 5 breaks the table row, not this row)",
      fp.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP['fp']}`") and f"{FP['count']} fingerprint trong tệp khóa" in fp
      and f"trước đó fingerprint `2d202fae656d`" in fp and "222 fingerprint trong tệp khóa lúc đó" in fp and "không migrate trong lượt này" in fp)
floor = row(led_lines, "| Sàn test |")
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_floor = row(prev_led.split("\n"), "| Sàn test |")
if facts["mode"] == "finished":
    seg124 = prev_floor[prev_floor.index("Mặc định (SQLite): chạy lại ở lượt"):prev_floor.index("Trước đó, lượt ")].rstrip()
    seg123 = prev_floor[prev_floor.index("Trước đó, lượt "):]
    body124 = seg124[len("Mặc định (SQLite): chạy lại ở lượt "):]
    dem124 = ("Trước đó, lượt " + body124).replace("`tests/test_billing.py`, fingerprint runtime", "`tests/test_billing.py`, `migrations/registry-runtime.lock.json`, fingerprint runtime")
    check(f"«Sàn test»: new floor head at {CODE} ({D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}), the demoted run-124 head stands behind «Trước đó, lượt» with the lock record named (seed 4 touches it)",
          f"chạy lại ở lượt" in floor and f"trên cây sạch `{CODE}`" in floor
          and f"{D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in floor
          and f"sàn mới {D['collected']}, {D['passed']}, {D['skipped']}, {D['subtests']}" in floor
          and f"thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua" in floor
          and dem124 in floor and dem124.count("migrations/registry-runtime.lock.json") == 1 and floor.endswith(seg123))
else:
    check("«Sàn test» = the row of run 124, unchanged (the suite was still running)", floor == prev_floor)
lab = row(led_lines, "| Lab |")
check("«Lab» unchanged by this run (no migrate, the billing line keeps level 5)", lab == row(prev_led.split("\n"), "| Lab |") and "[1, 2, 3, 4, 5]" in lab)
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS with part three's tests and mutations and the fixed journey, the part-two mislabel gone from the tail",
      row59.endswith("| IN_PROGRESS |") and f"phần ba có phép thử và đột biến ở `{CODE}`" in row59
      and f"{MUTF['killed']} trên {MUTF['total']} đột biến nhánh `except` và nhánh từ chối bị bắt trên lab" in row59
      and "hành trình nghiệm thu cố định của phần ba chốt ở lưu trữ phần B" in row59
      and "còn tài liệu `docs/BILLING-OPERATIONS.md`, trang hiện ghi chú của quyết định | IN_PROGRESS |" in row59
      and "còn đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần hai" not in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()
check("sheet: field 5 names the item commit on the sheet commit with the new fingerprint, field 10 the progress, the journey and the not-made list, field 15 the guard repair and the handoff to run 126",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and "cha là commit bổ sung phiếu" in sheet
      and f"fingerprint runtime `{FP['fp']}`" in sheet and NOTMADE in sheet and "Hành trình nghiệm thu cố định của phần ba" in sheet
      and "sửa trước khi đo" in sheet and f"Lượt {facts['next_run']} viết `docs/BILLING-OPERATIONS.md`" in sheet
      and "«từ chối phải có ghi chú» vẫn là câu hỏi mở" in sheet)
check("the not-made list of field 10 stands once in the ledger and never names part two's journey (seed 3 doubles it)", led.count(NOTMADE) == 1
      and "hành trình nghiệm thu cố định của phần hai" not in NOTMADE)
check(f"the amendment of field 11 and the progress note fit the cap of 500 whole-run characters (amendment measured {facts['sheet']['amend11']})",
      "Bổ sung ở lượt 125" in sheet and facts["sheet"]["amend11"] + 1 + len(next(r for r in sheet.split("\n") if r.startswith("| 11. ")).split("Lượt 125:", 1)[1].rstrip(" |")) <= 500)
check("sheet fields 8 and 11 carry the amendment of this run", all("Bổ sung ở lượt 125" in next(r for r in sheet.split("\n") if r.startswith(f"| {n}. ")) for n in ("8", "11"))
      and "write_run" in next(r for r in sheet.split("\n") if r.startswith("| 8. ")))
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 126 (docs, the page that shows the note), review 16 at run 131, the run-125 sentence before the run-124 sentence, part F -> part A repaired",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt {facts['next_run']} viết `docs/BILLING-OPERATIONS.md`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "docs/BILLING-OPERATIONS.md" in cp and f"Lần review 8 kế (lần thứ 16) ở đầu lượt 131" in cp
      and "Lượt 125 bổ sung trường 8, trường 11" in cp and "Lượt 124 bổ sung trường 8, trường 9, trường 11" in cp
      and cp.index("Lượt 125 bổ sung") < cp.index("Lượt 124 bổ sung")
      and cp.count("r78.py") == 1 and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp and "của thanh toán ở mức 5" in cp
      and "lưu trữ phần A có 5 ô cho 6 cột" in cp and "lưu trữ phần F có 5 ô cho 6 cột" not in cp)
ktrow = row(led_lines, "| Kiểm thử |")
if facts["mode"] == "finished":
    check("«Kiểm thử»: the new floor head at the item commit, parentheses balanced",
          f"Mặc định {D['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua" in ktrow and f"cây `{CODE}`" in ktrow
          and ktrow.count("(") == ktrow.count(")"))
else:
    check("«Kiểm thử»: the row stands unchanged in the running mode (the suite was still running)", ktrow == row(git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), "| Kiểm thử |"))
check("«Lượt trước» ends with a complete sentence that names run 125 as the fourth consecutive active run; the checkpoint keeps the page of part three and the pointers of «Bắt đầu bằng»",
      prev_row.rstrip().endswith("liên tiếp báo hoạt động trở lại). |") and f"`{facts['app']['status']}` ở đầu lượt {facts['run']} (lượt thứ bốn liên tiếp" in prev_row
      and "Sửa trong lượt này nhờ bản đọc trọn sổ" in prev_row
      and "trang phần ba ở `c4b02db`" in cp
      and "phép thử và đột biến ở" in cp and "`app/static/` (trang phần ba)" in cp)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))
check("«Hạng mục của vòng tự động» agrees with the tally", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 25, OPEN 33, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in led)

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 125 on top ({cells(rows[ji + 2])} cells), the erratum row under it, then run 124 and run 123",
      rows[ji + 2].startswith(JOURNAL_ANCHOR) and cells(rows[ji + 2]) == 6 and "lớp bảo vệ của `write_run`" in rows[ji + 2] and "không migrate" in rows[ji + 2]
      and "dòng đính chính ghi kèm sổ của lượt 125" in rows[ji + 3] and "18:11" in rows[ji + 3] and cells(rows[ji + 3]) == 6
      and rows[ji + 4].startswith("| 2026-12-17, 20:31 đến 20:47 | AD-59 |") and rows[ji + 5].startswith("| 2026-12-17, 17:31 đến 17:46 | AD-59 |"))
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
day59 = facts["lock_day"][8:] + "/" + facts["lock_day"][5:7] + "/" + facts["lock_day"][:4]
check("part B: TWO decision rows of run 125 on top (the fixed journey of part three, then the de-duplication), the design row of run 124 under them",
      rows[di + 2].startswith("| " + day59 + " | Hành trình nghiệm thu cố định của phần ba AD-59")
      and f"{MUTF['killed']} trong {MUTF['total']} đột biến" in rows[di + 2] and CODE in rows[di + 2] and "{" not in rows[di + 2] and "}" not in rows[di + 2]
      and rows[di + 3].startswith("| " + day59 + " | AD-59, lượt 125: bỏ hai bản sao của lớp bảo vệ")
      and "Vòng tự động (quyết định kỹ thuật, đảo ngược được)" in rows[di + 2] and cells(rows[di + 2]) == cells(rows[di + 3]) == 6
      and rows[di + 4].startswith("| 17/12/2026 | AD-59: giữ ghi chú của quyết định hoàn tiền"))
pi = next(i for i, r in enumerate(rows) if r.startswith("| 16/12/2026 | Hành trình nghiệm thu cố định của phần hai AD-59"))
check("the journey of part two (fixed in run 121) keeps its committed decision row", pi > di and "Vòng tự động" in rows[pi])
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table: {FP['count']} on top with the full digest, run 124's row under it (seed 5 drops the new row)",
      rows[fi + 2].startswith(f"| {FP['count']} | trước `{CODE}`") and FP["full"] in rows[fi + 2] and rows[fi + 3].startswith("| 222 | trước `2fb45c4`"))
check("measurements of this run: the target row, the mutation row, the default suite row (new floor) and the clone-rehearsal row on top of the table",
      sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần ba (test_a_payment")) == 1
      and sum(1 for r in rows if r.startswith("| Đột biến nhánh `except` và nhánh từ chối của phần ba AD-59")) == 1
      and sum(1 for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")) == 1
      and sum(1 for r in rows if r.startswith("| Tập dượt trước khóa trên bản sao mã")) == 1
      and (facts["mode"] != "finished" or "sàn mới" in [r for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")][0])
      and "không phải số đo dưới khóa" in [r for r in rows if r.startswith("| Tập dượt trước khóa trên bản sao mã")][0])
nums = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)]
prev_nums = [r for r in git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md").split("\n") if re.match(r"^\d+\. ", r)]
expect_no = len(prev_nums) + 1
last = nums[-1]
check(f"last lesson {last[:6]} (numbered {expect_no}, one more than before)", last.startswith(f"{expect_no}. ") and last.endswith(f"Lượt {facts['run']}.") and len(nums) == len(prev_nums) + 1
      and "`write_run`" in last and "«thành công»" in last)

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59k-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {CODE} uncommitted=0, exit 0, {D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests",
          d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in d)
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"sqlite targeted log: {T_['sqlite'][0]} passed, {T_['sqlite'][1]} skipped, exit 0",
      f"{T_['sqlite'][0]} passed, {T_['sqlite'][1]} skipped" in log("AD-59k-sqlite-1.log") and "pytest exit=0" in log("AD-59k-sqlite-1.log")
      and log("AD-59k-sqlite-1.log").split("\n")[0].startswith(f"tree {SHEET7}+code uncommitted=3 | AD-59 part three except tests, targeted tests on SQLite, AMC_TEST_PG unset, started "))
check(f"lab targeted log: {T_['lab'][0]} passed, exit 0",
      f"{T_['lab'][0]} passed" in log("AD-59k-lab-1.log") and "pytest exit=0" in log("AD-59k-lab-1.log")
      and log("AD-59k-lab-1.log").split("\n")[0].startswith(f"tree {SHEET7}+code uncommitted=3 | AD-59 part three except tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "))
lockdoc = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file carries {FP['count']} fingerprints, newest {FP['fp']}…, the append recorded it, NO migrate ran",
      len(keys) == FP["count"] == 223 and keys[-1].startswith(FP["fp"]) and re.search(r"^recorded [0-9a-f]{64} for", log("AD-59k-fp-append.out"), re.M)
      and "RESULT: APPROVED" in log("AD-59k-fpcheck-head.out") and "RESULT: APPROVABLE" in log("AD-59k-fp-check.out")
      and "RESULT: APPROVED" in log("AD-59k-fp-check-2.out") and "RESULT: APPROVED" in log("AD-59k-fp-check-committed.out"))
check("mutation log: every mutant killed, 3 of 3 controls green, the tree unchanged, exit 0",
      f"RESULT: {MUTF['killed']} of {MUTF['total']} mutations killed; controls that stayed green: {MUTF['controls_green']} of {MUTF['controls_total']}" in log(facts["mutations"]["log"])
      and "tree before the mutations: [] | after: []" in log(facts["mutations"]["log"]) and "\nexit=0" in log(facts["mutations"]["log"]))
check("ruff clean and sheet log written", "All checks passed!" in log("AD-59k-ruff.log") and "written" in log("AD-59k-sheet-write.out"))
check("lock copy and release logs: item AD-59, run-end of this run and of the run before",
      "item=AD-59" in log("AD-59k-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59k-lock.txt") and "nhả khóa lúc" in log("AD-59j-release.log")
      and "nhả khóa lúc" in log("AD-59k-release.log") and "run lock released" in log("AD-59k-release.log"))
check("facts file agrees with the ledger: counters, item commit, sheet commit, floor or running state, fingerprint no. 223 equals the clone's record, no migrate",
      facts["counters_after"] == counters and facts["head"] == ITEM and facts["sheet_commit"] == SHEET and facts["prev"] == PREV and facts["fingerprint"]["count"] == 223
      and facts["fingerprint"]["clone_fp"] == facts["fingerprint"]["full"] and facts["fingerprint"]["no_migrate"] is True
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == [int(D["collected"]), int(D["passed"]), int(D["skipped"]), int(D["subtests"])]))
check("model calls before and after: 0", "model calls before: 0" in log("AD-59k-model-before.txt") and "model calls after: 0" in log("AD-59k-model-after.txt"))
check("the preparation logs sit in the workspace tools of this run (rehearsal facts only)",
      (W / "tmp" / "r125-w0" / "logs" / "AD-59k-sqlite-rehearsal-1.log").exists() and (W / "tmp" / "r125-w0" / "logs" / "AD-59k-reh-default-1.log").exists())
if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-125.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
