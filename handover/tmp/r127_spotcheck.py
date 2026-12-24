"""Run 127: the spot check of the committed records of the run, by commands that share no code with r127.py (the reading is done
from Git, the logs, the facts file and the lock file). Page-run checks: two commits after 38ab5ce in the order sheet, item; the
item commit holds exactly five files; the records commit touches the ledger and the archive only; the «Sàn test» head names the
item commit with the same numbers as the demoted run-125 head; the journey logs and the default log against the ledger.
With --seed=N the texts are given deliberate faults in memory first, ONE per run (--seed=1 … 7: a counter, the journal row of
run 127, the page sentence of «Lượt trước», the inserted sentence of «Hạng mục đang làm», the new head of «Sàn test», the
«Chưa làm» tail of field 10, the priority sentence of the checkpoint) and at least one check is required to go RED: a control
that never fires proves nothing. Every fault is planted on WHOLE lines (a line replaced or removed, never a newline glued to a
prefix) and every seed asserts it is plantable on this ledger before the fault is applied.
Usage: r127_spotcheck.py <repo> <W> [--seed=N]"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
SEED = int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 and sys.argv[3].startswith("--seed=") else 0  # one deliberate fault per run
OUT, RED = [], []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def check(name, ok):
    OUT.append(f"{'RED ' if not ok else 'ok  '}{name}")
    if not ok:
        RED.append(name)


def cells(row):
    return len(row.strip()[1:-1].split("|"))


def row(lines, prefix):
    found = [line for line in lines if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def sheet_row(lines, prefix):
    """One field row of the AD-59 sheet: «| 10. Acceptance criteria |» also stands in other items' sheets, so the row is
    found inside the AD-59 heading range."""
    start = next(i for i, l in enumerate(lines) if l.startswith("### AD-59 · "))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
    found = [lines[i] for i in range(start, end) if lines[i].startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")
les = git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md")
log = lambda name: (W / "logs" / name).read_text(encoding="utf-8", errors="replace")  # noqa: E731
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-127.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)
CODE, SHEET, PREV = facts["head"], facts["sheet_commit"], facts["prev"]
D, FP, FL, J, SU = facts["doccheck"], facts["fingerprint"], facts["default"], facts["journeys"], facts["default"]
LED_LINES = led.split("\n")
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_arc = git("show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md")
prev_les = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
HD_LINE = row(LED_LINES, "| Hạng mục đang làm |")
LP_LINE = row(LED_LINES, "| Lượt trước |")
SAN_LINE = row(LED_LINES, "| Sàn test |")
F10_LINE = sheet_row(LED_LINES, "| 10. Acceptance criteria |")
HD_INSERT = f"Trang `#/billing` hiện ghi chú của quyết định hoàn tiền ở `{CODE}` từ lượt {facts['at']} ngày {facts['write_day']}"
PAGESENT = "mang «ghi chú của quyết định: …» khi người duyệt có ghi chú"
NEWSAN_HEAD = f"Mặc định (SQLite): chạy lại ở lượt {SU['suite_at']} ngày {facts['write_day']} trên cây sạch `{CODE}`"
CHUALAM_NEW = "Chưa làm: lượt đóng hạng mục. |"
CHUALAM_OLD = "Chưa làm: một lượt trang hiện ghi chú của quyết định, lượt đóng hạng mục. |"
JOURNAL_ANCHOR = f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |"
MUTATIONS = {
    1: lambda l, a: "\n".join((COUNTER_LINE.replace("| 127 |", "| 128 |", 1) if r == COUNTER_LINE else r) for r in l.split("\n")),
    2: lambda l, a: "\n".join(r for r in a.split("\n") if not r.startswith(JOURNAL_ANCHOR)),
    3: lambda l, a: "\n".join((LP_LINE.replace(PAGESENT, "mang ghi chú của quyết định khi người duyệt có ghi chú", 1) if r == LP_LINE else r) for r in l.split("\n")),
    4: lambda l, a: "\n".join((HD_LINE.replace(HD_INSERT, f"Trang `#/billing` vẽ ở lượt {facts['at']}", 1) if r == HD_LINE else r) for r in l.split("\n")),
    5: lambda l, a: "\n".join((SAN_LINE.replace(NEWSAN_HEAD, f"Mặc định (SQLite): chạy lại ở lượt {SU['suite_at']} trên cây sạch `{PREV}`", 1) if r == SAN_LINE else r) for r in l.split("\n")),
    6: lambda l, a: "\n".join((F10_LINE.replace(CHUALAM_NEW, CHUALAM_OLD, 1) if r == F10_LINE else r) for r in l.split("\n")),
    7: lambda l, a: "\n".join((row(l.split("\n"), "**Checkpoint cho lượt kế ").replace(f"Việc ưu tiên: lượt {facts['next_run']} là lượt đóng hạng mục AD-59", f"Việc ưu tiên: lượt {facts['run']} vẽ trang", 1) if r == row(l.split("\n"), "**Checkpoint cho lượt kế ") else r) for r in l.split("\n")),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    planted = {"1": lambda: "| 127 |" in COUNTER_LINE,
               "2": lambda: sum(1 for r in arc.split("\n") if r.startswith(JOURNAL_ANCHOR)) == 1,
               "3": lambda: PAGESENT in LP_LINE,
               "4": lambda: HD_INSERT in HD_LINE,
               "5": lambda: NEWSAN_HEAD in SAN_LINE,
               "6": lambda: F10_LINE.rstrip().endswith(CHUALAM_NEW),
               "7": lambda: f"Việc ưu tiên: lượt {facts['next_run']} là lượt đóng hạng mục AD-59" in row(LED_LINES, "**Checkpoint cho lượt kế ")}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    if SEED == 2:
        arc = MUTATIONS[SEED](led, arc)
    else:
        led = MUTATIONS[SEED](led, arc)
    led_lines = led.split("\n")
else:
    led_lines = led.split("\n")

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", cc) for cc in chain]
check(f"two commits after {PREV} in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 127 sheet:")
      and subjects[1].startswith("AD-59 page of the decision note:") and subjects[2].startswith("AD-59 run 127 records:"))
SHEET7, ITEM, REC = (cc[:7] for cc in chain)
check(f"sheet commit is {SHEET7}, item commit is {ITEM}, records commit is {REC}", SHEET7 == SHEET and ITEM == CODE
      and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda cc: sorted(git("show", "--name-only", "--format=", cc).split())  # noqa: E731
check(f"the sheet commit holds the ledger only and the item commit exactly the five files ({facts['files_count']})",
      files(SHEET) == ["docs/AMC-AUTO-DEV-LEDGER.md"] and files(ITEM) == sorted(facts["files"]) and len(facts["files"]) == 5)
check(f"records commit touches the ledger and the archive only, no lesson in this run {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"])
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check("the ledger of the records commit rewrites, the archive only gains lines, the lessons file untouched",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and all(n.split("\t")[0] != "0" for n in num if n.endswith("AMC-AUTO-DEV-LEDGER.md"))
      and not any(n.endswith("AMC-AUTO-DEV-LESSONS.md") for n in num))
check(f"branch main, tree clean, no lock, backup == HEAD ({git('rev-parse', '--short', 'HEAD').strip()})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check(f"no lab suite, no append, no migrate log of this label exists ({len([n for n in ('lab-1.log', 'sqlite-1.log', 'fp-append.out', 'lab-migrate.log') if (W / 'logs' / f'AD-59m-{n}').exists()])} found)",
      not any((W / "logs" / f"AD-59m-{n}").exists() for n in ("lab-1.log", "sqlite-1.log", "fp-append.out", "lab-migrate.log")))
DJ = git("diff", "--numstat", "--format=", f"{PREV}..{ITEM}", "--", "tests/browser_billing.py").strip()
check(f"the journey file only grows ({DJ})", DJ.split("\t")[1] == "0" if DJ else False)

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters} (no lockless run happened between the runs: the tally fold stays)", counters == [127, 125, 2, 45 + facts["tally_delta"], 4, 28])
review_note = row(led_lines, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip()
check("the note of the review counter keeps review 15 of run 123 (no reset this run)", review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026")
lich = row(led_lines, "| Lịch |")
check("«Lịch»: the review clause keeps review 15 with review 16 at run 131, the totals in words read 127 and 125, the two latest runs are 126 and 127 with the gap, the ordinal is «sáu»",
      "review 8 gần nhất ở đầu lượt 17:46 ngày 17/12/2026 (lần thứ 15), lần thứ 16 mở ở đầu lượt 131 " in lich
      and "Một trăm hai mươi bảy lượt định kỳ có khóa" in lich and "một trăm hai mươi lăm lượt có tiến triển" in lich
      and f"trạng thái `{facts['app']['status']}` ở đầu lượt 126 và lượt 127 (lượt 127 mở lúc " in lich
      and f"nhả khóa lúc {facts['prev_release']}" in lich and "lượt thứ sáu liên tiếp báo hoạt động trở lại" in lich
      and f"(lần kiểm gần nhất {facts['day']} lúc {facts['app']['checked']})" in lich
      and "và hai lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026 và lượt 21:27 ngày 14/12/2026)" in lich)
check("the ordinal of the streak: no «lượt thứ năm liên tiếp» remains and exactly three «lượt thứ sáu liên tiếp» stand (Lượt trước, Lịch, checkpoint)",
      "lượt thứ năm liên tiếp" not in led
      and led.count("lượt thứ sáu liên tiếp") == 3
      and row(led_lines, "| Lượt trước |").count("lượt thứ sáu liên tiếp") == 1 and lich.count("lượt thứ sáu liên tiếp") == 1
      and row(led_lines, "**Checkpoint cho lượt kế ").count("lượt thứ sáu liên tiếp") == 1)
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times, the sheet and item commits, the page sentence, the document check, the floor that keeps and no fingerprint",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59` (IN_PROGRESS), không gọi mô hình") and f"`{CODE}`" in prev_row
      and f"phiếu ở `{SHEET}`" in prev_row and PAGESENT in prev_row
      and f"{D['names_ok']} tên có trong mã, {D['statements_ok']} câu số đo lại đúng" in prev_row
      and f"bộ mặc định trên cây `{CODE}`: {FL['collected']} thu thập ({FL['passed']} đạt, {FL['skipped']} bỏ qua, {FL['subtests']} subtest), sàn giữ số" in prev_row
      and "không fingerprint mới" in prev_row and "không migrate" in prev_row
      and f"đỏ trên trang cũ ({J['red'][0]} lỗi, {str(J['red'][4]).replace('.', ',')} s)" in prev_row
      and f"{J['green'][0]} đạt, {str(J['green'][1]).replace('.', ',')} s" in prev_row)
check("«Lượt trước» carries the no-new-fault intro of this run's read, the carried block, the run-126 history and the still-open reports re-verified by command",
      "Bản đọc trọn sổ của lượt này không tìm ra chỗ đếm sai mới" in prev_row and "Chỉ báo, chưa sửa" in prev_row
      and "đều đứng trong «Việc kế» hai lần" in prev_row and "cho ra 13 dòng (11 dòng trước hai dòng của lượt 125)" in prev_row
      and "Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử)" in prev_row
      and f"khoảng giữa lượt 121 và lượt 122 là {facts['still_open']['gap_lich']} phút ở «Lịch» nhưng {facts['still_open']['gap_archive']} phút" in prev_row
      and f"thông điệp commit `{facts['still_open']['cc']}` nói «archive +{facts['still_open']['cc_say']}» mà `git show --numstat` cho {facts['still_open']['cc_num']} dòng thêm ở lưu trữ" in prev_row
      and "phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc" in prev_row
      and f"Ứng dụng báo lịch `enabled` {facts['app']['enabled']}, `{facts['app']['status']}` ở đầu lượt 127 (lượt thứ sáu liên tiếp báo hoạt động trở lại). |" in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: the page sentence inserted after the handbook sentence, the plan now names the closing run 128, the carried wording item stands once",
      HD_INSERT in hd and "hành trình Chromium thứ năm; ba tài liệu sửa trong cùng lượt" in hd
      and f"Việc kế: lượt {facts['next_run']} là lượt đóng hạng mục (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ trên nhánh lab" in hd
      and f"lượt {facts['next_r32']}. `AD-35` chờ chủ dự án" in hd and hd.count("mục tiêu SQLite") == 1
      and "Việc kế: lượt 127 là một lượt trang" not in hd)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan head names the closing run 128, the carried decision count 12 stands, review 16 and ra 32 open at 131",
      f"Việc kế: lượt {facts['next_run']} là lượt đóng hạng mục AD-59 (chạy lại toàn bộ hành trình Chromium và bộ PostgreSQL đầy đủ trên nhánh lab, đối chiếu trường 10 bằng lệnh, phiếu sang lưu trữ phần E) (phần ba đủ:" in vk
      and "), 12 quyết định ở lưu trữ phần B;" in vk and f"lượt {facts['next_r32']} (mỗi lượt thất bại" in vk)
ke = row(led_lines, "| Kế tiếp |")
check("«Kế tiếp»: the run-127 segment appended to the last segment with the item commit, the journey verdict and the floor numbers",
      f"; Lượt 127 ({facts['at']}): trang `#/billing` hiện ghi chú của quyết định hoàn tiền (`{CODE}`" in ke
      and f"hành trình thứ năm đỏ trên trang cũ rồi xanh, {J['green'][0]} đạt, {str(J['green'][1]).replace('.', ',')} s" in ke
      and f"không fingerprint mới, sàn giữ {FL['collected']} thu thập ({FL['passed']} đạt, {FL['skipped']} bỏ qua)" in ke)
fp = row(led_lines, "| Fingerprint runtime |")
check("«Fingerprint runtime» stands as run 126 wrote it (no append this run)", fp == row(prev_led.split("\n"), "| Fingerprint runtime |")
      and f"fingerprint mới nhất `{FP['fp']}`" in fp and f"{FP['count']} fingerprint trong tệp khóa" in fp)
floor = row(led_lines, "| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", floor)
check(f"«Sàn test»: the new head names this run ({SU['suite_at']} ngày {facts['write_day']}, cây {CODE}) with the same numbers as the demoted head {FL['old_floor'][0]}/{FL['old_floor'][1]}/{FL['old_floor'][2]}/{FL['old_floor'][3]}",
      HEADM is not None and HEADM.group(0) == NEWSAN_HEAD and HEADM.group(3) == CODE
      and f"{FL['collected']} phép thử thu thập, {FL['passed']} đạt, {FL['skipped']} bỏ qua, 0 lỗi, 0 xfail, {FL['subtests']} subtest đạt, sàn giữ số" in floor
      and "sàn giữ số (trang và hành trình không thêm phép thử nào vào bộ mặc định" in floor
      and f"fingerprint runtime `8102935b98cf`, không migrate" in floor)
check("«Sàn test»: the demoted run-125 head stands right behind the new one («Trước đó, lượt 23:26 ngày 17/12/2026 trên cây sạch `13eddc9`») with its own numbers kept, no doubled lead",
      "Trước đó, lượt 23:26 ngày 17/12/2026 trên cây sạch `13eddc9`" in floor and "Trước đó, lượt Trước đó" not in floor
      and f"{FL['old_floor'][0]} phép thử thu thập, {FL['old_floor'][1]} đạt, {FL['old_floor'][2]} bỏ qua, 0 lỗi, 0 xfail, {FL['old_floor'][3]} subtest đạt" in floor
      and floor.count("Trước đó, lượt") == row(prev_led.split("\n"), "| Sàn test |").count("Trước đó, lượt") + 1)
check("«Kiểm thử», «Lab», «Bộ đầy đủ có PostgreSQL» and the item summary row stand as run 126 wrote them",
      row(led_lines, "| Kiểm thử |") == row(prev_led.split("\n"), "| Kiểm thử |") and row(led_lines, "| Lab |") == row(prev_led.split("\n"), "| Lab |")
      and row(led_lines, "| Bộ đầy đủ có PostgreSQL |") == row(prev_led.split("\n"), "| Bộ đầy đủ có PostgreSQL |")
      and row(led_lines, "| Hạng mục của vòng tự động |") == row(prev_led.split("\n"), "| Hạng mục của vòng tự động |"))
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS, the page named, only the closing run left",
      row59.endswith("trang hiện ghi chú của quyết định hoàn tiền ở `{}` (lượt {} ngày {}; hành trình thứ năm; không fingerprint mới); còn lượt đóng hạng mục | IN_PROGRESS |".format(CODE, facts['at'], facts['write_day']))
      and "còn trang hiện ghi chú của quyết định, lượt đóng hạng mục | IN_PROGRESS |" not in row59
      and "tài liệu vận hành `docs/BILLING-OPERATIONS.md` và dòng SAA-05 của hai tài liệu trạng thái ở `2d778ea`" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()
check("sheet: field 5 names the item commit over the sheet commit and the records of run 126 with the fingerprint kept and the floor kept, field 10 the page progress ending «Chưa làm: lượt đóng hạng mục.», field 13 the three documents repaired, field 14 the tools, field 15 the handoff to the closing run",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and f"cha là `{SHEET}` ghi trường 8 và trường 11 của phiếu trước khi vẽ, trên `{PREV}` ghi sổ của lượt 126" in sheet
      and f"fingerprint runtime giữ `8102935b98cf`, {FP['count']} trong tệp khóa" in sheet
      and f"Bộ mặc định trên cây `{CODE}`: {FL['collected']} thu thập ({FL['passed']} đạt, {FL['skipped']} bỏ qua, {FL['subtests']} subtest)" in sheet
      and f"Tiến độ lượt 127 ({facts['at']} ngày {facts['write_day']}, trang ở `{CODE}`)" in sheet
      and f"ba tài liệu nói đúng trạng thái mới ({D['names_ok']} tên, {D['statements_ok']} câu đối chiếu bằng lệnh)" in sheet
      and f"sàn {FL['collected']} thu thập ({FL['passed']} đạt, {FL['skipped']} bỏ qua, {FL['subtests']} subtest) trên cây `{CODE}`" in sheet
      and "Chưa làm: lượt đóng hạng mục." in sheet and "Chưa làm: một lượt trang hiện ghi chú của quyết định, lượt đóng hạng mục." not in sheet
      and f"Lượt 127: năm hành trình xanh dưới khóa ({J['green'][0]} đạt, {str(J['green'][1]).replace('.', ',')} s)" in sheet
      and f"Thêm lượt 127: `$W/logs/AD-59m-*`" in sheet and "closing-facts-127.json" in sheet
      and f"Bàn giao từ lượt 127: lượt {facts['next_run']} là lượt đóng hạng mục AD-59" in sheet and "«từ chối phải có ghi chú» vẫn là câu hỏi mở của chủ dự án" in sheet
      and "các câu «trang chưa hiện ghi chú» của `docs/BILLING-OPERATIONS.md`, `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` sửa theo trang mới trong cùng lượt" in sheet)
prev_sheet = prev_led[prev_led.index("### AD-59 · "):]
prev_sheet = prev_sheet[:prev_sheet.index("\n### ") if "\n### " in prev_sheet else len(prev_sheet)]


def field_lines(text):
    return {re.match(r"^\| (\d+)\. ", ln).group(1): ln for ln in text.split("\n") if re.match(r"^\| \d+\. ", ln)}


F_NOW, F_PREV = field_lines(sheet), field_lines(prev_sheet)
grown = {n: len(F_NOW[n]) - len(F_PREV[n]) for n in F_NOW}
check(f"only fields 5, 8, 10, 11, 13, 14, 15 grew — 8 and 11 carry the sheet amendment, the rest the records ({ {n: grown[n] for n in ('5', '8', '10', '11', '13', '14', '15')} }), field 10 within the cap of 700 and field 11 within the cap of 500 (sheet included)",
      sorted(n for n in grown if grown[n] != 0) == ["10", "11", "13", "14", "15", "5", "8"] and grown["10"] <= 700 and grown["11"] <= 500
      and all(grown[n] > 0 for n in ("5", "8", "13", "14", "15")))
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 128 (the closing run), the run-127 sentence before the run-126 sentence, review 16 and ra 32 at 131, the pointers of «Bắt đầu bằng» swapped",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt {facts['next_run']} là lượt đóng hạng mục AD-59")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and f"Lượt 127 vẽ ghi chú của quyết định hoàn tiền trên trang ở `{CODE}`" in cp and "Lượt 126 viết tài liệu vận hành `docs/BILLING-OPERATIONS.md`" in cp
      and cp.index("Lượt 127 vẽ ghi chú") < cp.index("Lượt 126 viết tài liệu")
      and f"Lịch: ứng dụng báo `enabled` {facts['app']['enabled']}, `{facts['app']['status']}` ở đầu lượt 126 và lượt 127 (lượt thứ sáu liên tiếp), trước đó `paused` ở đầu lượt 121" in cp
      and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp
      and "(trường 10 và trường 15: việc của lượt 128)" in cp and "(trường 8: ghi chú của quyết định trên trang" not in cp
      and cp.count("r78.py") == 1 and f"Lần review 8 kế (lần thứ 16) ở đầu lượt {facts['next_r32']}" in cp
      and f"trang hiện ghi chú của quyết định ở `{CODE}`; phần ba có mã ở `c054c7b`" in cp
      and "của thanh toán ở mức 5" in cp and "bảng điều khiển `/operator/*` và việc nối cổng cấp việc vào đường điều phối thật chỉ mở khi chủ dự án quyết (các câu hỏi giữ nguyên ở dòng «Chờ chủ dự án»)." in cp)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
prev_rows = prev_arc.split("\n")
pj = next(i for i, r in enumerate(prev_rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 127 on top ({cells(rows[ji + 2])} cells), then the row of run 126, then run 125",
      rows[ji + 2].startswith(JOURNAL_ANCHOR) and cells(rows[ji + 2]) == 6 and f"`{CODE}` (5 tệp: trang, hành trình, ba tài liệu)" in rows[ji + 2]
      and f"{D['names_ok']} tên có trong mã, {D['statements_ok']} câu số đo lại đúng" in rows[ji + 2]
      and PAGESENT in rows[ji + 2] and f"đỏ trên trang cũ ({J['red'][0]} lỗi, {str(J['red'][4]).replace('.', ',')} s)" in rows[ji + 2] and f"xanh dưới khóa ({J['green'][0]} đạt, {str(J['green'][1]).replace('.', ',')} s)" in rows[ji + 2]
      and f"commit `{SHEET}`" in rows[ji + 2] and f"bộ mặc định trên cây `{CODE}`: {FL['collected']} thu thập" in rows[ji + 2]
      and f"Lượt {facts['next_run']}: lượt đóng hạng mục AD-59" in rows[ji + 2]
      and rows[ji + 3] == prev_rows[pj + 2] and "Tài liệu vận hành của phần thanh toán AD-59" in rows[ji + 3]
      and rows[ji + 4] == prev_rows[pj + 3] and cells(rows[ji + 4]) == 6 and rows[ji + 5] == prev_rows[pj + 4])
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
DB = 0
for r in rows[di + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DB += 1
check(f"part B: no decision row added by this run, the name count of the AD-59 rows is {DB} (the number the carried item states)", DB == facts["decisions"]["before"] == 13
      and rows[di + 2].startswith("| 17/12/2026 | Hành trình nghiệm thu cố định của phần ba AD-59"))
prev_arc_lf = git("show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
check("no measurement row and no fingerprint-table row added by this run (the archive gained the journal row only)",
      sum(1 for r in rows if r.startswith("|")) == sum(1 for r in prev_arc_lf.split("\n") if r.startswith("|")) + 1
      and row(prev_arc_lf.split("\n"), "| Lần | Commit | Interpreter | Fingerprint | Lý do |") == row(rows, "| Lần | Commit | Interpreter | Fingerprint | Lý do |")
      and rows[[i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |")][0] + 2].startswith(f"| {FP['count']} | trước `13eddc9`"))
prev_les_lf = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n")
check("the lessons file untouched by this run (no lesson)", les.replace("\r\n", "\n") == prev_les_lf.replace("\r\n", "\n") and les.strip() != "")

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
dc = log("AD-59m-doccheck-committed.out")
dcw = log("AD-59m-doccheck-working.out")
check(f"committed document check: tree {CODE} uncommitted=0, {D['names_ok']} of {D['names_total']} names, {D['statements_ok']} statements ok",
      dc.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | document check of AD-59")
      and f"NAMES: RESULT: names {D['names_ok']} of {D['names_total']} names found" in dc
      and dc.rstrip().endswith(f"RESULT: names {D['names_ok']} of {D['names_total']} names found; statement checks {D['statements_ok']} ok, 0 failed"))
check(f"the working-tree check agrees (tree {SHEET} uncommitted=5, identical from line 2 on)",
      dcw.split("\n")[0].startswith(f"tree {SHEET} uncommitted=5 | document check of AD-59") and dcw.split("\n")[1:] == dc.split("\n")[1:])
check("model calls before and after: 0", "before: 0" in log("AD-59m-model-before.txt") and "after: 0" in log("AD-59m-model-after.txt"))
check("automation log: one IDENTICAL line, enabled 1, status active; the masked lock copy names item AD-59",
      log("AD-59m-automation.log").count("IDENTICAL") == 1 and "DIFFERENT" not in log("AD-59m-automation.log")
      and "enabled: 1 | status: active" in log("AD-59m-automation.log") and "item=AD-59" in log("AD-59m-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59m-lock.txt"))
lockdoc = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file carries {FP['count']} fingerprints, newest {FP['fp']}…, the three checks APPROVED, no append log",
      len(keys) == FP["count"] == 223 and keys[-1].startswith(FP["fp"]) and keys[-1] == FP["full"]
      and "RESULT: APPROVED" in log("AD-59m-fpcheck-head.out") and "RESULT: APPROVED" in log("AD-59m-fp-check.out") and "RESULT: APPROVED" in log("AD-59m-fp-check-committed.out")
      and FP["full"] in log("AD-59m-fpcheck-head.out") and FP["full"] in log("AD-59m-fp-check-committed.out")
      and not (W / "logs" / "AD-59m-fp-append.out").exists())
redlog = log("AD-59m-journey-red.log")
jlog = log("AD-59m-journey-1.log")
check("the journey logs: the fifth red on the old page (1 failed) and five green under the lock on the item commit",
      "1 failed in 11.50s" in redlog and "pytest exit=1" in redlog
      and jlog.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | browser journey tests/browser_billing.py (five journeys), AMC_TEST_PG unset, started ")
      and "5 passed" in jlog and jlog.rstrip().endswith("pytest exit=0"))
dlog = log("AD-59m-default-1.log")
check(f"the default suite on the item commit keeps the floor ({FL['collected']} passed {FL['passed']}, skipped {FL['skipped']}, subtests {FL['subtests']})",
      dlog.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
      and f"{FL['passed']} passed, {FL['skipped']} skipped, {FL['subtests']} subtests passed in" in dlog and dlog.rstrip().endswith("pytest exit=0"))
check("the release of run 126 and the release of this run are both in the workspace logs",
      f"nhả khóa lúc {facts['prev_release']}" in log("AD-59l-release.log") and "nhả khóa lúc" in log("AD-59m-release.log") and "run lock released" in log("AD-59m-release.log"))
check("facts file agrees with the ledger: counters, item commit, sheet commit, floor, doccheck numbers, no append, items tally",
      facts["counters_after"] == counters and facts["head"] == ITEM and facts["sheet_commit"] == SHEET and facts["prev"] == PREV
      and [facts["default"]["collected"], facts["default"]["passed"], facts["default"]["skipped"], facts["default"]["subtests"]] == [facts["default"]["old_floor"][0], facts["default"]["old_floor"][1], facts["default"]["old_floor"][2], facts["default"]["old_floor"][3]]
      and facts["doccheck"]["names_ok"] == facts["doccheck"]["names_total"]
      and facts["doccheck"]["statements_failed"] == 0 and facts["fingerprint"]["no_append"] is True
      and [facts["items"]["total"], facts["items"]["done"], facts["items"]["tally"]["OPEN"], facts["items"]["tally"]["IN_PROGRESS"], facts["items"]["tally"]["BLOCKED-OWNER"]] == [62, 25, 33, 1, 3])
check("the reader report of this run sits in the workspace tools and states the full coverage and the character reconciliation",
      (W / "tmp" / "agent-127-read.txt").exists() and "LINES READ: 517 of 517" in (W / "tmp" / "agent-127-read.txt").read_text(encoding="utf-8")
      and "= 306266" in (W / "tmp" / "agent-127-read.txt").read_text(encoding="utf-8"))
if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    print(f"seed {SEED}: {len(RED)} of {len(OUT)} checks RED: " + " | ".join(RED[:1]))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - len(RED)} ok, {len(RED)} red")
(W / "evidence" / "AD-59" / "spotcheck-127.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
