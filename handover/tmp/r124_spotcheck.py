"""Run 124: the spot check of the committed records of the run, by commands that share no code with r124.py (the reading is done
from Git, the logs, the facts file and the lock file). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 6: a counter, the item commit in «Hạng mục đang làm», a doubled not-made list,
a floor number, a lost fingerprint-table row, a lost journal row of run 124) and at least one check is required to go RED: a
control that never fires proves nothing. Every fault is planted on WHOLE lines and every seed asserts it is plantable on this
ledger before the fault is applied. Seed 4 exercises the floor rows and runs in the finished mode only.
Usage: r124_spotcheck.py <repo> <W> [--seed=N]"""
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
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-124.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)
CODE, PREV, SHEET = facts["head"], facts["prev"], facts["sheet_commit"]
T_, FP = facts["tests"], facts["fingerprint"]
D = facts["default"]
LED_LINES = led.split("\n")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
HD_LINE = row(LED_LINES, "| Hạng mục đang làm |")
HD_ANCHOR = f"Ghi chú của quyết định hoàn tiền ở `{CODE}` từ lượt"
NOTMADE = "Chưa làm: đột biến nhánh `except` của phần ba (đo trên đường `decide_refund` đã đổi), hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md`, trang hiện ghi chú của quyết định."
H59 = next(i for i, r in enumerate(LED_LINES) if r.startswith("### AD-59 · "))
NOTMADE_LINE = next(r for r in LED_LINES[H59:] if r.startswith("| 10. Acceptance criteria |"))
FP_LINE = row(LED_LINES, "| Fingerprint runtime |")
FLOOR_LINE = row(LED_LINES, "| Sàn test |")
JOURNAL_ANCHOR = f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |"
FPTAB_ANCHOR = f"| {FP['count']} | trước `{CODE}`"
MUTATIONS = {
    1: lambda l, a: ("\n".join((COUNTER_LINE.replace("| 124 |", "| 125 |", 1) if r == COUNTER_LINE else r) for r in l.split("\n")), a),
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
    planted = {"1": lambda: COUNTER_LINE == "| Lượt đã lấy khóa, tính dồn | 124 | Không |",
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
check(f"three commits after {PREV} in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 124 sheet:")
      and subjects[1].startswith("AD-59 decision note code:") and subjects[2].startswith("AD-59 run 124 records:"))
SHEET7, ITEM, REC = (c[:7] for c in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"sheet commit carries only the ledger ({files(SHEET7)})", files(SHEET7) == ["docs/AMC-AUTO-DEV-LEDGER.md"] and SHEET7 == SHEET)
check(f"item commit carries exactly the seven item files plus the lock record ({len(facts['files'])})", files(ITEM) == sorted(facts["files"])
      and "migrations/registry-runtime.lock.json" in files(ITEM) and len(files(ITEM)) == facts["files_count"] == 8)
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
check(f"counters {counters} (a run with progress since review 15: the counter reads 1)", counters == [124, 122, 2, 45 + facts["tally_delta"], 1, 25])
review_note = row(led_lines, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip()
check(f"the note of the review counter keeps review 15 of run 123 (no reset this run)", review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026")
lich = row(led_lines, "| Lịch |")
check("«Lịch»: the review clause keeps review 15 with review 16 at run 131, the totals in words read 124 and 122, the two latest runs are 123 and 124",
      "review 8 gần nhất ở đầu lượt 17:46 ngày 17/12/2026 (lần thứ 15), lần thứ 16 mở ở đầu lượt 131 " in lich
      and "Một trăm hai mươi bốn lượt định kỳ có khóa" in lich and "một trăm hai mươi hai lượt có tiến triển" in lich
      and f"trạng thái `{facts['app']['status']}` ở đầu lượt 123 và lượt 124 (lượt 124 mở lúc " in lich and f"nhả khóa lúc {facts['prev_release']}" in lich)
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times, the item commit, migration 005 and the new fingerprint, and the migrate that applied it",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`") and f"`{CODE}`" in prev_row
      and "005_refund_note.sql" in prev_row and f"fingerprint runtime `{FP['fp']}` ({FP['count']} trong tệp khóa)" in prev_row and "lab trả" in prev_row)
check("«Lượt trước» carries the open «Chỉ báo, chưa sửa» list with counts re-read, names the two dead agents without token totals and the second reader that finished before the lock",
      "Chỉ báo, chưa sửa" in prev_row and "đều đứng trong «Việc kế» hai lần" in prev_row
      and f"đứng trong «Việc kế» hai lần; câu «bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn» (1 chỗ) chưa nói đến lần chạy lại ở lượt {facts['carried_reports']['pg_rerun_run']}" in prev_row
      and "không có tổng token để ghi" in prev_row and "do một tác tử đọc khác làm sau khi đặt lại hạn mức" in prev_row and "chưa làm, đọc lại" not in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, the note code at the item commit, seven sheet amendments named, next run 125 mutates the changed route",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and HD_ANCHOR in hd and f"lượt {facts['next_run']} đo đột biến nhánh `except`" in hd
      and f"trường 8, trường 9, trường 11 ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']} (ghi chú quyết định hoàn tiền; commit phiếu `{SHEET}`)" in hd
      and hd.count("commit phiếu `") == 7)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan of run 125 (the except mutations on the changed route, the fixed journeys, docs/BILLING-OPERATIONS.md), review 16 at run 131, the amendment list carries the note",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường của phần ba" in vk
      and f"lần thứ 16 mở ở đầu lượt 131 " in vk and f"bổ sung ghi chú quyết định hoàn tiền ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']}" in vk
      and "Review quản trị lần thứ 15 viết ở đầu lượt 123" in vk)
fp = row(led_lines, "| Fingerprint runtime |")
check(f"«Fingerprint runtime»: {FP['fp']} no. {FP['count']} on top, the record of run 123 moved behind (seed 5 breaks the table row, not this row)",
      fp.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP['fp']}`") and f"{FP['count']} fingerprint trong tệp khóa" in fp
      and f"trước đó fingerprint `e7000ae9da77`" in fp and "221 fingerprint trong tệp khóa lúc đó" in fp)
floor = row(led_lines, "| Sàn test |")
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_floor = row(prev_led.split("\n"), "| Sàn test |")
if facts["mode"] == "finished":
    check(f"«Sàn test»: new floor head at {CODE} ({D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}), the run-123 head stands behind «Trước đó, lượt» unchanged (seed 4 touches it)",
          f"chạy lại ở lượt" in floor and f"trên cây sạch `{CODE}`" in floor
          and f"{D['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in floor
          and f"sàn mới {D['collected']}, {D['passed']}, {D['skipped']}, {D['subtests']}" in floor
          and f"thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua" in floor
          and floor.endswith(prev_floor[prev_floor.index("Trước đó, lượt "):]))
else:
    check("«Sàn test» = the row of run 123, unchanged (the suite was still running)", floor == prev_floor)
lab = row(led_lines, "| Lab |")
check("«Lab»: the billing line answers level 5 with the migrate of this run said once, the rest of the row stands",
      "dòng thanh toán ở mức 5" in lab and "[1, 2, 3, 4, 5]" in lab and "hai bản sao nháp của lab đã chạy nó trong tập dượt trước khóa" in lab
      and "dòng thanh toán ở mức 4 (migration `004_payments.sql`" not in lab)
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS with the note code and the owed pieces",
      row59.endswith("| IN_PROGRESS |") and f"ghi chú của quyết định hoàn tiền ở `{CODE}`" in row59 and "005_refund_note.sql" in row59
      and "còn đột biến nhánh `except` của phần ba, hành trình nghiệm thu cố định của phần hai và của phần ba, tài liệu `docs/BILLING-OPERATIONS.md`, trang hiện ghi chú | IN_PROGRESS |" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()
check("sheet: field 5 names the item commit on the sheet commit with the new fingerprint, field 10 the progress and the not-made list, field 15 the order change and the handoff to run 125",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and "cha là commit bổ sung phiếu" in sheet
      and f"fingerprint runtime `{FP['fp']}`" in sheet and NOTMADE in sheet
      and "đổi thứ tự so với bàn giao của lượt 123" in sheet and f"Lượt {facts['next_run']} đo đột biến nhánh `except` của các đường của phần ba" in sheet
      and "docs/BILLING-OPERATIONS.md" in sheet and "«từ chối phải có ghi chú» vẫn là câu hỏi mở" in sheet)
check("the not-made list of field 10 stands once in the ledger (seed 3 doubles it)", led.count(NOTMADE) == 1)
check(f"the amendment of field 11 and the progress note fit the cap of 500 whole-run characters (amendment measured {facts['sheet']['amend11']})",
      "Bổ sung ở lượt 124" in sheet and facts["sheet"]["amend11"] + 1 + len(next(r for r in sheet.split("\n") if r.startswith("| 11. ")).split("Lượt 124:", 1)[1].rstrip(" |")) <= 500)
check("sheet fields 8, 9 and 11 carry the amendment of this run", all("Bổ sung ở lượt 124" in next(r for r in sheet.split("\n") if r.startswith(f"| {n}. ")) for n in ("8", "9", "11"))
      and "decision_note" in next(r for r in sheet.split("\n") if r.startswith("| 8. ")) and "[1, 2, 3, 4, 5]" in next(r for r in sheet.split("\n") if r.startswith("| 9. ")))
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 125 (mutations on the changed route, fixed journeys, docs), review 16 at run 131, the run-124 sentence before the run-123 sentence",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt {facts['next_run']} lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "docs/BILLING-OPERATIONS.md" in cp and f"Lần review 8 kế (lần thứ 16) ở đầu lượt 131" in cp
      and "Lượt 124 bổ sung trường 8, trường 9, trường 11" in cp and "Lượt 123 bổ sung trường 8 và trường 11" in cp
      and cp.index("Lượt 124 bổ sung") < cp.index("Lượt 123 bổ sung")
      and cp.count("r78.py") == 1 and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp and "của thanh toán ở mức 5" in cp)
ktrow = row(led_lines, "| Kiểm thử |")
risk = row(led_lines, "| Docker Desktop bị «Reset to factory defaults»")
check("repairs of the ledger read: the risk row of section 11 names the three lockless arrivals as before run 122, «Kiểm thử» closes its parentheses, «Lịch» keeps `enabled` 0",
      "3 lượt làm việc liên tiếp trước lượt 122 kết thúc không có khóa vì cùng lỗi môi trường" in risk and "của lượt 122 kết thúc không có khóa" not in risk
      and ktrow.count("(") == ktrow.count(")") and "nay ở lưu trữ phần E." in ktrow and "nay ở lưu trữ phần E)." not in ktrow
      and "trước đó `enabled` 0, trạng thái `paused`" in lich)
check("«Lượt trước» ends with a complete sentence that names run 124 as the third active run; the checkpoint keeps the page of part three and the pointers of «Bắt đầu bằng»",
      prev_row.rstrip().endswith("liên tiếp báo hoạt động trở lại). |") and f"`{facts['app']['status']}` ở đầu lượt {facts['run']} (lượt thứ ba liên tiếp" in prev_row
      and "Sửa trong lượt này nhờ bản đọc trọn sổ" in prev_row
      and "trang phần ba ở `c4b02db` từ lượt 17:46 ngày 17/12/2026 («Thanh toán giả định», «Hoàn tiền», «Nhắc nợ», hành trình Chromium thứ tư" in cp
      and "`app/static/` (trang phần ba), `tests/browser_billing.py`, `tests/test_billing_payments.py`, ghi chú của quyết định hoàn tiền ở" in cp)
check("«Lab» keeps the story of 004 under the level 5 of this run", "migration `004_payments.sql` chạy lần đầu lúc 13:50 ngày 17/12/2026" in lab and "migrate dưới khóa của lượt 122 thấy hiện hành" in lab)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))
check("«Hạng mục của vòng tự động» agrees with the tally", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 25, OPEN 33, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in led)

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Việc kế |")) if False else next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 124 on top ({cells(rows[ji + 2])} cells), the row of run 123 under it",
      rows[ji + 2].startswith(JOURNAL_ANCHOR) and cells(rows[ji + 2]) == 6 and "005_refund_note.sql" in rows[ji + 2] and "đổi thứ tự" in rows[ji + 2]
      and rows[ji + 3].startswith("| 2026-12-17, 17:31 đến 17:46 | AD-59 |"))
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("part B: the decision row of the order change on top, the design row of part three under it",
      rows[di + 2].startswith("| " + facts["lock_day"][8:] + "/" + facts["lock_day"][5:7] + "/" + facts["lock_day"][:4] + " | AD-59: giữ ghi chú của quyết định hoàn tiền") and "đo trước khi sửa là phải đo lại" in rows[di + 2]
      and "Vòng tự động (quyết định kỹ thuật, đảo ngược được)" in rows[di + 2] and cells(rows[di + 2]) == 6
      and rows[di + 3].startswith("| 17/12/2026 | Thiết kế của phần ba AD-59"))
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table: {FP['count']} on top with the full digest, run 123's row under it (seed 5 drops the new row)",
      rows[fi + 2].startswith(f"| {FP['count']} | trước `{CODE}`") and FP["full"] in rows[fi + 2] and rows[fi + 3].startswith("| 221 | trước `c054c7b`"))
check("measurements of this run: the target row, the default suite row (new floor) and the scratch-rehearsal row on top of the table",
      sum(1 for r in rows if r.startswith(f"| Mục tiêu AD-59 ghi chú quyết định hoàn tiền")) == 1
      and sum(1 for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")) == 1
      and sum(1 for r in rows if r.startswith("| Tập dượt trước khóa trên hai bản sao nháp")) == 1
      and (facts["mode"] != "finished" or "sàn mới" in [r for r in rows if r.startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`")][0])
      and "không phải số đo dưới khóa" in [r for r in rows if r.startswith("| Tập dượt trước khóa trên hai bản sao nháp")][0])
nums = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)]
prev_nums = [r for r in git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md").split("\n") if re.match(r"^\d+\. ", r)]
expect_no = len(prev_nums) + 1
last = nums[-1]
check(f"last lesson {last[:6]} (numbered {expect_no}, one more than before)", last.startswith(f"{expect_no}. ") and last.endswith(f"Lượt {facts['run']}.") and len(nums) == len(prev_nums) + 1
      and "RETURNS trigger" in last and "GUARDS" in last)

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59j-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {CODE} uncommitted=0, exit 0, {D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests",
          d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in d)
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"sqlite targeted log: {T_['sqlite'][0]} passed, {T_['sqlite'][1]} skipped, exit 0",
      f"{T_['sqlite'][0]} passed, {T_['sqlite'][1]} skipped" in log("AD-59j-sqlite-1.log") and "pytest exit=0" in log("AD-59j-sqlite-1.log")
      and log("AD-59j-sqlite-1.log").split("\n")[0].startswith(f"tree {SHEET7}+note uncommitted=8 | AD-59 refund decision note, targeted tests on SQLite, AMC_TEST_PG unset, started "))
check(f"lab targeted log: {T_['lab'][0]} passed, exit 0",
      f"{T_['lab'][0]} passed" in log("AD-59j-lab-1.log") and "pytest exit=0" in log("AD-59j-lab-1.log")
      and log("AD-59j-lab-1.log").split("\n")[0].startswith(f"tree {SHEET7}+note uncommitted=8 | AD-59 refund decision note, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started "))
check(f"lab version read after the migrate answers [1, 2, 3, 4, 5]", log("AD-59j-labver-after-migrate.out").strip().splitlines()[-1].endswith("[1, 2, 3, 4, 5]"))
lockdoc = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file carries {FP['count']} fingerprints, newest {FP['fp']}…, the append recorded it, the migrate follows the append",
      len(keys) == FP["count"] == 222 and keys[-1].startswith(FP["fp"]) and re.search(r"^recorded [0-9a-f]{64} for", log("AD-59j-fp-append.out"), re.M)
      and "RESULT: APPROVED" in log("AD-59j-fpcheck-head.out") and "RESULT: APPROVABLE" in log("AD-59j-fp-check.out")
      and "RESULT: APPROVED" in log("AD-59j-fp-check-2.out") and "RESULT: APPROVED" in log("AD-59j-fp-check-committed.out")
      and "Migrations and releases are current." in log("AD-59j-lab-migrate.log"))
check("ruff clean and sheet log written", "All checks passed!" in log("AD-59j-ruff.log") and "written" in log("AD-59j-sheet-write.out"))
check("lock copy and release log: item AD-59, own token masked, run-end",
      "item=AD-59" in log("AD-59j-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59j-lock.txt") and "nhả khóa lúc" in log("AD-59i-release.log") and "run lock released" in log("AD-59i-release.log"))
check("facts file agrees with the ledger: counters, item commit, sheet commit, floor or running state, fingerprint no. 222 equals the clone's record",
      facts["counters_after"] == counters and facts["head"] == ITEM and facts["sheet_commit"] == SHEET and facts["prev"] == PREV and facts["fingerprint"]["count"] == 222
      and facts["fingerprint"]["clone_fp"] == facts["fingerprint"]["full"]
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == [int(D["collected"]), int(D["passed"]), int(D["skipped"]), int(D["subtests"])]))
check("model calls before and after: 0", "model calls before: 0" in log("AD-59j-model-before.txt") and "model calls after: 0" in log("AD-59j-model-after.txt"))
check("the preparation logs sit in the workspace tools of this run (rehearsal facts only)",
      (W / "tmp" / "r124-w" / "logs" / "AD-59j-scratch-publish-1.log").exists() and (W / "tmp" / "r124-w" / "logs" / "AD-59j-reh2-default-1.log").exists())
if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-124.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
