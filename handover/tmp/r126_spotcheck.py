"""Run 126: the spot check of the committed records of the run, by commands that share no code with r126.py (the reading is done
from Git, the logs, the facts file and the lock file). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 5: a counter, the journal row of run 126, the repair sentence of «Lượt trước»,
the inserted sentence of «Hạng mục đang làm», the repaired file list of «Sàn test») and at least one check is required to go RED:
a control that never fires proves nothing. Every fault is planted on WHOLE lines (a line replaced or removed, never a newline
glued to a prefix) and every seed asserts it is plantable on this ledger before the fault is applied.
Usage: r126_spotcheck.py <repo> <W> [--seed=N]"""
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


led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")
les = git("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md")
log = lambda name: (W / "logs" / name).read_text(encoding="utf-8", errors="replace")  # noqa: E731
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-126.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)
CODE, PREV, FLOOR_TREE = facts["head"], facts["prev"], facts["floor_tree"]
D, FP, FL = facts["doccheck"], facts["fingerprint"], facts["floor"]
LED_LINES = led.split("\n")
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_arc = git("show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md")
prev_les = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md")
COUNTER_LINE = row(LED_LINES, "| Lượt đã lấy khóa, tính dồn |")
HD_LINE = row(LED_LINES, "| Hạng mục đang làm |")
LP_LINE = row(LED_LINES, "| Lượt trước |")
HD_INSERT = f"Tài liệu vận hành `docs/BILLING-OPERATIONS.md` và dòng SAA-05 của hai tài liệu trạng thái ở `{CODE}`"
REPAIR_INTRO = "Sửa trong lượt này nhờ bản đọc trọn sổ (mỗi chỗ một lệnh): đầu hiện tại của «Sàn test» liệt kê hai tệp"
JOURNAL_ANCHOR = f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |"
SAN_OLDSPAN = f"`tests/test_billing_payments.py`, fingerprint runtime `{FP['fp']}`"
SAN_NEWSPAN = f"`tests/test_billing_payments.py`, `migrations/registry-runtime.lock.json`, fingerprint runtime `{FP['fp']}`"
REPAIR_FULL = f"{REPAIR_INTRO} — commit `{FLOOR_TREE}` đổi ba tệp, danh sách thêm tệp `migrations/registry-runtime.lock.json`. "
MUTATIONS = {
    1: lambda l, a: "\n".join((COUNTER_LINE.replace("| 126 |", "| 127 |", 1) if r == COUNTER_LINE else r) for r in l.split("\n")),
    2: lambda l, a: "\n".join(r for r in a.split("\n") if not r.startswith(JOURNAL_ANCHOR)),
    3: lambda l, a: "\n".join((LP_LINE.replace(REPAIR_FULL, "Sửa trong lượt này nhờ bản đọc trọn sổ (mỗi chỗ một lệnh): đầu hiện tại của «Sàn test» đã đủ tệp. ", 1) if r == LP_LINE else r) for r in l.split("\n")),
    4: lambda l, a: "\n".join((HD_LINE.replace(HD_INSERT + " từ lượt", "Tài liệu vận hành `docs/BILLING-OPERATIONS.md` viết ở lượt", 1) if r == HD_LINE else r) for r in l.split("\n")),
    5: lambda l, a: "\n".join((row(l.split("\n"), "| Sàn test |").replace(SAN_NEWSPAN, SAN_OLDSPAN, 1) if r == row(l.split("\n"), "| Sàn test |") else r) for r in l.split("\n")),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    planted = {"1": lambda: "| 126 |" in COUNTER_LINE,
               "2": lambda: sum(1 for r in arc.split("\n") if r.startswith(JOURNAL_ANCHOR)) == 1,
               "3": lambda: REPAIR_FULL in LP_LINE,
               "4": lambda: HD_INSERT in HD_LINE,
               "5": lambda: SAN_NEWSPAN in row(LED_LINES, "| Sàn test |")}[str(SEED)]()
    assert planted, f"the seed-{SEED} fault is not plantable on this ledger"
    if SEED in (1, 3, 4, 5):
        led = MUTATIONS[SEED](led, arc)
    else:
        arc = MUTATIONS[SEED](led, arc)
    led_lines = led.split("\n")
else:
    led_lines = led.split("\n")

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", cc) for cc in chain]
check(f"two commits after {PREV} in the order item, records ({len(chain)})", len(chain) == 2 and subjects[0].startswith("AD-59 billing operations document:")
      and subjects[1].startswith("AD-59 run 126 records:"))
ITEM, REC = (cc[:7] for cc in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda cc: sorted(git("show", "--name-only", "--format=", cc).split())  # noqa: E731
check(f"item commit carries exactly the three documents ({len(facts['files'])})", files(ITEM) == sorted(facts["files"])
      and files(ITEM) == ["docs/BILLING-OPERATIONS.md", "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"])
check(f"records commit touches the ledger and the archive only, no lesson in this run {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"])
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check("the ledger of the records commit only rewrites, the archive only gains lines, the lessons file untouched",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and all(n.split("\t")[0] != "0" for n in num if n.endswith("AMC-AUTO-DEV-LEDGER.md"))
      and not any(n.endswith("AMC-AUTO-DEV-LESSONS.md") for n in num))
check(f"branch main, tree clean, no lock, backup == HEAD ({git('rev-parse', '--short', 'HEAD').strip()})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check(f"no suite, no append, no migrate log of this label exists ({len([n for n in ('default-1.log', 'sqlite-1.log', 'lab-1.log', 'ruff.log', 'fp-append.out', 'lab-migrate.log') if (W / 'logs' / f'AD-59l-{n}').exists()])} found)",
      not any((W / "logs" / f"AD-59l-{n}").exists() for n in ("default-1.log", "sqlite-1.log", "lab-1.log", "ruff.log", "fp-append.out", "lab-migrate.log")))
since_floor = [f for f in git("diff", "--name-only", FLOOR_TREE, "HEAD").split() if f]
check(f"the code tree still equals the tree of the floor {FLOOR_TREE} ({len(since_floor)} files since, all docs/)", bool(since_floor) and all(f.startswith("docs/") for f in since_floor))

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters} (no lockless run happened between the runs: the tally fold stays)", counters == [126, 124, 2, 45 + facts["tally_delta"], 3, 27])
review_note = row(led_lines, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3].strip()
check("the note of the review counter keeps review 15 of run 123 (no reset this run)", review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026")
lich = row(led_lines, "| Lịch |")
check("«Lịch»: the review clause keeps review 15 with review 16 at run 131, the totals in words read 126 and 124, the two latest runs are 125 and 126 with the gap",
      "review 8 gần nhất ở đầu lượt 17:46 ngày 17/12/2026 (lần thứ 15), lần thứ 16 mở ở đầu lượt 131 " in lich
      and "Một trăm hai mươi sáu lượt định kỳ có khóa" in lich and "một trăm hai mươi bốn lượt có tiến triển" in lich
      and f"trạng thái `{facts['app']['status']}` ở đầu lượt 125 và lượt 126 (lượt 126 mở lúc " in lich
      and f"nhả khóa lúc {facts['prev_release']}" in lich and f"lượt thứ năm liên tiếp báo hoạt động trở lại" in lich
      and f"(lần kiểm gần nhất {facts['day']} lúc {facts['app']['checked']})" in lich)
prev_row = row(led_lines, "| Lượt trước |")
check("«Lượt trước» names this run with its times, the item commit, the document check and the floor that stays, and says no model call and no fingerprint",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59` (IN_PROGRESS), không gọi mô hình") and f"`{CODE}`" in prev_row
      and f"{D['names_ok']} tên khác nhau trong dấu nháy đơn của ba tệp đều có trong mã, {D['statements_ok']} câu số đo lại đều đúng" in prev_row
      and f"sàn giữ {FL[0]} thu thập ({FL[1]} đạt, {FL[2]} bỏ qua, {FL[3]} subtest) đo trên cây `{FLOOR_TREE}`" in prev_row
      and "không fingerprint mới" in prev_row and "không migrate" in prev_row)
check("«Lượt trước» carries the repair sentence of this run's read (the third file of the floor commit named), the carried block with the rewritten decision item and the run-125 history",
      "Sửa trong lượt này nhờ bản đọc trọn sổ" in prev_row and "`migrations/registry-runtime.lock.json`" in prev_row
      and "Chỉ báo, chưa sửa" in prev_row and "đều đứng trong «Việc kế» hai lần" in prev_row
      and f"cho ra {facts['decisions']['before']} dòng ({facts['decisions']['prev']} dòng trước hai dòng của lượt 125)" in prev_row
      and "lượt này — số ở dòng" not in prev_row
      and "Sửa trong lượt 125 nhờ bản đọc trọn sổ (lịch sử)" in prev_row)
check("«Lượt trước» re-verifies the still-open items by command (1755 in «Lịch», 1756 in the two archive rows, the +17 commit message, the three end labels of run 113) and ends with the application state",
      f"khoảng giữa lượt 121 và lượt 122 là {facts['still_open']['gap_lich']} phút ở «Lịch» nhưng {facts['still_open']['gap_archive']} phút" in prev_row
      and f"thông điệp commit `{facts['still_open']['cc']}` nói «archive +{facts['still_open']['cc_say']}» mà `git show --numstat` cho {facts['still_open']['cc_num']} dòng thêm ở lưu trữ" in prev_row
      and "phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc (15:02 ở sổ, 15:10 ở dòng số đo của phần D, 15:15 là giờ ghi của lượt ở dòng nhật ký)" in prev_row
      and f"Ứng dụng báo lịch `enabled` {facts['app']['enabled']}, `{facts['app']['status']}` ở đầu lượt 126 (lượt thứ năm liên tiếp báo hoạt động trở lại). |" in prev_row)
hd = row(led_lines, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, the document sentence inserted after the page sentence, the plan now names the page run of 127 and review 16 / ra 32 at 131",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and HD_INSERT in hd and f"từ lượt {facts['at']} ngày {facts['write_day']}" in hd
      and f"{D['names_ok']} tên khác nhau đối chiếu bằng lệnh với mã" in hd
      and f"Việc kế: lượt {facts['next_run']} là một lượt trang cho trang hiện ghi chú của quyết định hoàn tiền" in hd
      and f"lượt {facts['next_r32']}. `AD-35` chờ chủ dự án" in hd and hd.count("mục tiêu SQLite") == 1)
vk = row(led_lines, "| Việc kế |")
check("«Việc kế»: the plan head names the page run of 127 with the page files, the carried decision count 12 stands, review 16 and ra 32 open at 131",
      f"Việc kế: lượt {facts['next_run']} là một lượt trang cho trang hiện ghi chú của quyết định hoàn tiền (`app/static/billing-desk.js`, `tests/browser_billing.py`" in vk
      and "), 12 quyết định ở lưu trữ phần B;" in vk and f"lượt {facts['next_r32']} (mỗi lượt thất bại" in vk)
ke = row(led_lines, "| Kế tiếp |")
check("«Kế tiếp»: the run-126 segment appended to the last segment with the item commit, the names and the floor numbers",
      f"; Lượt 126 ({facts['at']}): tài liệu vận hành của phần thanh toán của AD-59 (`{CODE}`)" in ke
      and f"{D['names_ok']} tên khác nhau đối chiếu bằng lệnh với mã; không đổi mã, không fingerprint mới, sàn giữ {FL[0]} thu thập ({FL[1]} đạt, {FL[2]} bỏ qua)" in ke)
fp = row(led_lines, "| Fingerprint runtime |")
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
check("«Fingerprint runtime» stands as run 125 wrote it (no append this run)", fp == row(prev_led.split("\n"), "| Fingerprint runtime |") and f"fingerprint mới nhất `{FP['fp']}`" in fp and f"{FP['count']} fingerprint trong tệp khóa" in fp)
floor = row(led_lines, "| Sàn test |")
prev_floor = row(prev_led.split("\n"), "| Sàn test |")
HEADM = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`", prev_floor)
check(f"«Sàn test»: the head keeps the floor head of run 125 ({HEADM.group(1)} ngày {HEADM.group(2)}, cây {HEADM.group(3)}) and its numbers {FL[0]}/{FL[1]}/{FL[2]}/{FL[3]} and now names THREE files",
      HEADM is not None and HEADM.group(0) in floor and f"trên cây sạch `{FLOOR_TREE}`" in floor
      and f"{FL[0]} phép thử thu thập, {FL[1]} đạt, {FL[2]} bỏ qua, 0 lỗi, 0 xfail, {FL[3]} subtest đạt" in floor
      and f"sàn mới {FL[0]}, {FL[1]}, {FL[2]}, {FL[3]}" in floor
      and SAN_NEWSPAN in floor and floor.count(SAN_NEWSPAN) == 1 and floor.count("`migrations/registry-runtime.lock.json`") >= 2)
san_tail = floor[floor.index("Trước đó, lượt "):]
check("«Sàn test»: the demoted run-124 entry and the older entries keep their text (the row only gained the third file in its head)",
      row(prev_led.split("\n"), "| Sàn test |")[row(prev_led.split("\n"), "| Sàn test |").index("Trước đó, lượt "):] == san_tail)
check("«Kiểm thử», «Lab», «Bộ đầy đủ có PostgreSQL» and the item summary row stand as run 125 wrote them",
      row(led_lines, "| Kiểm thử |") == row(prev_led.split("\n"), "| Kiểm thử |") and row(led_lines, "| Lab |") == row(prev_led.split("\n"), "| Lab |")
      and row(led_lines, "| Bộ đầy đủ có PostgreSQL |") == row(prev_led.split("\n"), "| Bộ đầy đủ có PostgreSQL |")
      and row(led_lines, "| Hạng mục của vòng tự động |") == row(prev_led.split("\n"), "| Hạng mục của vòng tự động |"))
row59 = row(led_lines, "| AD-59 | ")
check("section 7: AD-59 still IN_PROGRESS with the documents named and the page run still to come",
      row59.endswith("còn trang hiện ghi chú của quyết định, lượt đóng hạng mục | IN_PROGRESS |")
      and f"tài liệu vận hành `docs/BILLING-OPERATIONS.md` và dòng SAA-05 của hai tài liệu trạng thái ở `{CODE}` (lượt {facts['at']} ngày {facts['write_day']}; không đổi mã, không fingerprint mới)" in row59
      and "còn tài liệu `docs/BILLING-OPERATIONS.md`, trang hiện ghi chú của quyết định | IN_PROGRESS |" not in row59
      and "phần ba có phép thử và đột biến ở `13eddc9`" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()
check("sheet: field 5 names the item commit over the records of run 125 with the fingerprint kept and the floor kept, field 10 the document progress, field 13 the handbook written before closing, field 14 the tools, field 15 the handoff to the page run",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and f"cha là `{PREV}` ghi sổ của lượt 125" in sheet
      and f"fingerprint runtime giữ `{FP['fp']}`, {FP['count']} trong tệp khóa" in sheet
      and f"sàn giữ {FL[0]} thu thập ({FL[1]} đạt, {FL[2]} bỏ qua, {FL[3]} subtest) đo trên cây `{FLOOR_TREE}`" in sheet
      and f"Tiến độ lượt 126 ({facts['at']} ngày {facts['write_day']}, tài liệu ở `{CODE}`)" in sheet
      and f"{D['names_ok']} tên khác nhau trong dấu nháy đơn đối chiếu bằng lệnh với mã, {D['statements_ok']} câu số đo lại bằng lệnh" in sheet
      and "Chưa làm: một lượt trang hiện ghi chú của quyết định, lượt đóng hạng mục." in sheet
      and f"Lượt 126: `docs/BILLING-OPERATIONS.md` viết trước lượt đóng" in sheet
      and f"Thêm lượt 126: `$W/logs/AD-59l-*`" in sheet and "closing-facts-126.json" in sheet
      and f"Bàn giao từ lượt 126: lượt {facts['next_run']} là một lượt trang" in sheet and "«từ chối phải có ghi chú» vẫn là câu hỏi mở của chủ dự án" in sheet)
prev_sheet = prev_led[prev_led.index("### AD-59 · "):]
prev_sheet = prev_sheet[:prev_sheet.index("\n### ") if "\n### " in prev_sheet else len(prev_sheet)]


def field_lines(text):
    return {re.match(r"^\| (\d+)\. ", ln).group(1): ln for ln in text.split("\n") if re.match(r"^\| \d+\. ", ln)}


F_NOW, F_PREV = field_lines(sheet), field_lines(prev_sheet)
grown = {n: len(F_NOW[n]) - len(F_PREV[n]) for n in F_NOW}
check(f"only fields 5, 10, 13, 14, 15 grew ({ {n: grown[n] for n in ('5', '10', '13', '14', '15')} }), field 10 within the cap of 700",
      sorted(n for n in grown if grown[n] != 0) == ["10", "13", "14", "15", "5"] and grown["10"] <= 700
      and all(grown[n] > 0 for n in ("5", "13", "14", "15")))
cp = row(led_lines, "**Checkpoint cho lượt kế ")
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 127 (the page that shows the note), the run-126 sentence before the run-125 sentence, review 16 and ra 32 at 131, the pointers of «Bắt đầu bằng» swapped",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt {facts['next_run']} là một lượt trang")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "Lượt 126 viết tài liệu vận hành `docs/BILLING-OPERATIONS.md`" in cp and "Lượt 125 bổ sung trường 8, trường 11" in cp
      and cp.index("Lượt 126 viết tài liệu") < cp.index("Lượt 125 bổ sung")
      and f"Lịch: ứng dụng báo `enabled` {facts['app']['enabled']}, `{facts['app']['status']}` ở đầu lượt 125 và lượt 126 (lượt thứ năm liên tiếp), trước đó `paused` ở đầu lượt 121" in cp
      and f"automation_check.py` ở đầu lượt {facts['next_run']}" in cp
      and "(trường 8: ghi chú của quyết định trên trang; trường 10 và trường 15: việc của lượt 127)" in cp
      and cp.count("r78.py") == 1 and f"Lần review 8 kế (lần thứ 16) ở đầu lượt {facts['next_r32']}" in cp
      and "tài liệu ở `{CODE}`: `docs/BILLING-OPERATIONS.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md`".replace("{CODE}", CODE) in cp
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
check(f"journal: the row of run 126 on top ({cells(rows[ji + 2])} cells), then the row of run 125 with the erratum under it, then run 124",
      rows[ji + 2].startswith(JOURNAL_ANCHOR) and cells(rows[ji + 2]) == 6 and f"`{CODE}` (3 tệp tài liệu)" in rows[ji + 2]
      and f"{D['names_ok']} tên khác nhau trong dấu nháy đơn của ba tệp đều có trong mã, {D['statements_ok']} câu số đo lại đều đúng" in rows[ji + 2]
      and "không gọi mô hình" in rows[ji + 2] and f"sàn giữ {FL[0]} thu thập" in rows[ji + 2]
      and f"Lượt {facts['next_run']}: một lượt trang cho trang hiện ghi chú của quyết định hoàn tiền" in rows[ji + 2]
      and rows[ji + 3] == prev_rows[pj + 2] and "lớp bảo vệ của `write_run`" in rows[ji + 3]
      and rows[ji + 4] == prev_rows[pj + 3] and "18:11" in rows[ji + 4] and cells(rows[ji + 4]) == 6
      and rows[ji + 5] == prev_rows[pj + 4])
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
DB = 0
for r in rows[di + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DB += 1
check(f"part B: no decision row added by this run, the name count of the AD-59 rows is {DB} (the number the carried item now states)", DB == facts["decisions"]["before"] == 13
      and rows[di + 2].startswith("| 17/12/2026 | Hành trình nghiệm thu cố định của phần ba AD-59"))
prev_arc = git("show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
check("no measurement row and no fingerprint-table row added by this run (the archive gained the journal row only)",
      sum(1 for r in rows if r.startswith("|")) == sum(1 for r in prev_arc.split("\n") if r.startswith("|")) + 1
      and row(prev_arc.split("\n"), "| Lần | Commit | Interpreter | Fingerprint | Lý do |") == row(rows, "| Lần | Commit | Interpreter | Fingerprint | Lý do |")
      and rows[[i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |")][0] + 2].startswith(f"| {FP['count']} | trước `{FLOOR_TREE}`"))
prev_les = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LESSONS.md")
check("the lessons file untouched by this run (no lesson)", les.replace("\r\n", "\n") == prev_les.replace("\r\n", "\n") and les.strip() != "")

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
dc = log("AD-59l-doccheck-committed.out")
dcw = log("AD-59l-doccheck-working.out")
check(f"committed document check: tree {CODE} uncommitted=0, {D['names_ok']} of {D['names_total']} names, {D['statements_ok']} statements ok",
      dc.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | document check of AD-59")
      and f"NAMES: RESULT: names {D['names_ok']} of {D['names_total']} names found" in dc
      and dc.rstrip().endswith(f"RESULT: names {D['names_ok']} of {D['names_total']} names found; statement checks {D['statements_ok']} ok, 0 failed"))
check(f"the working-tree check agrees (tree {PREV} uncommitted=3, identical from line 2 on)",
      dcw.split("\n")[0].startswith(f"tree {PREV} uncommitted=3 | document check of AD-59") and dcw.split("\n")[1:] == dc.split("\n")[1:])
handbook = git("show", "HEAD:docs/BILLING-OPERATIONS.md").replace("\r\n", "\n")
HEADINGS = [line[3:] for line in handbook.split("\n") if line.startswith("## ")]
check("the handbook carries the five sections of docs/PR16-ONBOARDING.md in its order and a title naming AD-08, AD-59 and SAA-05",
      HEADINGS == ["Hành trình và trạng thái", "Lưu trữ và nâng cấp", "API, giao diện và ma trận quyền", "Mô hình đe dọa và ranh giới vận hành", "Nghiệm thu và bằng chứng"]
      and handbook.startswith("# Thanh toán giả định, hóa đơn, hoàn tiền và nhắc nợ trong sandbox (AD-08, AD-59; module SAA-05)\n"))
check("model calls before and after: 0", "before: 0" in log("AD-59l-model-before.txt") and "after: 0" in log("AD-59l-model-after.txt"))
check("automation log: one IDENTICAL line, enabled 1, status active; the masked lock copy names item AD-59",
      log("AD-59l-automation.log").count("IDENTICAL") == 1 and "DIFFERENT" not in log("AD-59l-automation.log")
      and "enabled: 1 | status: active" in log("AD-59l-automation.log") and "item=AD-59" in log("AD-59l-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59l-lock.txt"))
lockdoc = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file carries {FP['count']} fingerprints, newest {FP['fp']}…, both checks APPROVED, no append log",
      len(keys) == FP["count"] == 223 and keys[-1].startswith(FP["fp"]) and keys[-1] == FP["full"]
      and "RESULT: APPROVED" in log("AD-59l-fpcheck-head.out") and "RESULT: APPROVED" in log("AD-59l-fpcheck-committed.out")
      and FP["full"] in log("AD-59l-fpcheck-head.out") and FP["full"] in log("AD-59l-fpcheck-committed.out")
      and not (W / "logs" / "AD-59l-fp-append.out").exists())
check("the release of run 125 and the release of this run are both in the workspace logs",
      f"nhả khóa lúc {facts['prev_release']}" in log("AD-59k-release.log") and "nhả khóa lúc" in log("AD-59l-release.log") and "run lock released" in log("AD-59l-release.log"))
check("facts file agrees with the ledger: counters, item commit, floor, doccheck numbers, no append, items tally",
      facts["counters_after"] == counters and facts["head"] == ITEM and facts["prev"] == PREV and facts["floor"] == FL
      and facts["floor_tree"] == FLOOR_TREE and facts["doccheck"]["names_ok"] == facts["doccheck"]["names_total"]
      and facts["doccheck"]["statements_failed"] == 0 and facts["fingerprint"]["no_append"] is True
      and [facts["items"]["total"], facts["items"]["done"], facts["items"]["tally"]["OPEN"], facts["items"]["tally"]["IN_PROGRESS"], facts["items"]["tally"]["BLOCKED-OWNER"]] == [62, 25, 33, 1, 3])
check("the reader report of this run sits in the workspace tools and states the full coverage",
      (W / "tmp" / "agent-126-read.txt").exists() and "LINES READ: 515 of 515" in (W / "tmp" / "agent-126-read.txt").read_text(encoding="utf-8"))
if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    print(f"seed {SEED}: {len(RED)} of {len(OUT)} checks RED: " + " | ".join(RED[:1]))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - len(RED)} ok, {len(RED)} red")
(W / "evidence" / "AD-59" / "spotcheck-126.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
