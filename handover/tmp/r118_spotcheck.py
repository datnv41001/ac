"""Run 118: the spot check of the committed records of the run, by commands that share no code with r118.py (the reading is done
from Git, the logs, the facts file and the lock file). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 6: a counter, a hash in the floor head, a floor number, a lost «Trước đó» link,
a doubled clause, a removed decision row) and at least one check is required to go RED: a control that never fires proves nothing.
Usage: r118_spotcheck.py <repo> <W> [--seed=N]"""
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
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-118.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)  # the lock file text in the facts holds the start
CODE, PREV = facts["head"], facts["prev"]
FLOOR = [facts["default"].get("collected"), facts["default"].get("passed"), facts["default"].get("skipped"), facts["default"].get("subtests")]
T, MU, F_ = facts["tests"], facts["mutations"], facts["fingerprint"]
OLDHEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `[0-9a-f]{7}`", git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"))  # the head the «Trước đó» link must name
assert OLDHEAD, "the ledger of the previous commit has no floor head"
MUTATIONS = {
    1: lambda led, arc: (led.replace("| Lượt đã lấy khóa, tính dồn | 118 |", "| Lượt đã lấy khóa, tính dồn | 119 |", 1), arc),
    2: lambda led, arc: (led.replace(f"trên cây sạch `{CODE}` (phép thử phần một của AD-59", f"trên cây sạch `{CODE[:-1] + ('0' if CODE[-1] != '0' else '1')}` (phép thử phần một của AD-59", 1), arc),
    3: lambda led, arc: (led.replace(f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt", f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2] - 1} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt", 1), arc),
    4: lambda led, arc: (led.replace(f". Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `802bb3b`", f". Lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `802bb3b`", 1), arc),  # the «Trước đó» link to the run-117 head loses its marker
    5: lambda led, arc: (led.replace("số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab", "số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab; số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab", 1), arc),
    6: lambda led, arc: (led, "\n".join(line for line in arc.split("\n") if "Hành trình nghiệm thu cố định của phần một AD-59" not in line)),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    if SEED == 4:
        assert facts["mode"] == "finished", "the seed-4 fault needs the floor chain: run it in the finished mode"
        assert f". Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `802bb3b`" in led, "the seed-4 fault is not plantable on this ledger"
    if SEED in (3, 5):
        assert facts["mode"] == "finished", "the seeded faults exercise the floor rows and field 11: run them in the finished mode"
    led, arc = MUTATIONS[SEED](led, arc)

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{PREV}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
check(f"two commits after {PREV} in the order item, records ({len(chain)})", len(chain) == 2 and subjects[0].startswith("AD-59 part one tests:")
      and subjects[1].startswith("AD-59 run 118 records:"))
ITEM, REC = (c[:7] for c in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"item commit carries exactly one file, the test file ({files(ITEM)})", files(ITEM) == ["tests/test_billing_invoicing.py"])
check(f"records commit touches the three record documents {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check(f"archive of the records commit only gains lines ({[n.split(chr(9))[0:2] for n in num if 'ARCHIVE' in n]})",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and sum(int(n.split("\t")[0]) for n in num if "ARCHIVE" in n) >= 5)
check(f"branch main, tree clean, no lock, backup == HEAD ({git('rev-parse', '--short', 'HEAD').strip()})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
testold = git("show", f"{PREV}:tests/test_billing_invoicing.py")
testnew = git("show", f"HEAD:tests/test_billing_invoicing.py")
check(f"the item adds {T['new_funcs']} lab-only test functions on top of the parent ({len(re.findall(r'^def test_', testnew, re.M)) - len(re.findall(r'^def test_', testold, re.M))})",
      len(re.findall(r"^def test_", testnew, re.M)) - len(re.findall(r"^def test_", testold, re.M)) == T["new_funcs"] == 4
      and "def lab(" in testnew and "08006" in testnew and "def lab(" not in testold)

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters}", counters == [118, 116, 2, 27, 3, 19])
lich = re.search(r"^\| Lịch \| .*$", led, re.M).group(0)
check("«Lịch»: runs 117 and 118, totals in words, next review 123, next rà 32 at 131",
      all(s in lich for s in ("ở đầu lượt 117 và lượt 118", "Một trăm mười tám lượt định kỳ có khóa", "một trăm mười sáu lượt có tiến triển",
                              "lần thứ 15 mở ở đầu lượt 123", "lần kế ở đầu lượt 131 ", f"nhả khóa lúc {facts['prev_release']}")))
prev = re.search(r"^\| Lượt trước \| .*$", led, re.M).group(0)
check("«Lượt trước» names this run with its times, item commit, the ten mutations and the fixed journey",
      prev.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`") and f"`{ITEM}`" in prev
      and "mười đột biến nhánh `except`" in prev and "lưu trữ phần B" in prev)
hd = re.search(r"^\| Hạng mục đang làm \| .*$", led, re.M).group(0)
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, part one complete (code, page, tests, mutations), next run 119 opens part two",
      hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and f"`{ITEM}`" in hd and f"lượt {facts['next_run']} mở phần hai" in hd)
vk = re.search(r"^\| Việc kế \| .*$", led, re.M).group(0)
check("«Việc kế»: the plan of run 119 (fields 8, 9, 11 before code, migration 003_balance.sql, fingerprint, lab arm, then its page), the opening sentence unchanged (eight decisions, no sheet amendment of this run named)",
      f"Việc kế: lượt {facts['next_run']} lấy khóa bằng mã `AD-59` rồi mở phần hai theo phiếu" in vk and "003_balance.sql" in vk and "8 quyết định ở lưu trữ phần B;" in vk and "bổ sung phép thử phần một" not in vk
      and "$W/tmp/r118.py` cho lượt phép thử và đột biến của một phần đã mở" in vk)
fp = re.search(r"^\| Fingerprint runtime \| .*$", led, re.M).group(0)
check("«Fingerprint runtime» is UNTOUCHED (still the head run 117 wrote: e63a9293b3a9, 219 in the lock file)",
      fp.startswith("| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `e63a9293b3a9` ghi ở lượt 01:30 ngày 16/12/2026") and "219 fingerprint trong tệp khóa" in fp)
floor = re.search(r"^\| Sàn test \| .*$", led, re.M).group(0)
prev_led = git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_floor = re.search(r"^\| Sàn test \| .*$", prev_led, re.M).group(0)
prev_kt = re.search(r"^\| Kiểm thử \| .*$", prev_led, re.M).group(0)
kt = re.search(r"^\| Kiểm thử \| .*$", led, re.M).group(0)
if facts["mode"] == "finished":
    head = re.search(rf"Mặc định \(SQLite\): chạy lại ở lượt {facts['default']['suite_at']} ngày {facts['default']['suite_day']} trên cây sạch `{CODE}` \(phép thử phần một của AD-59[^|]*\): {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt \([^)]*\)[^|]*?sàn mới {FLOOR[0]}, {FLOOR[1]}, {FLOOR[2]}, {FLOOR[3]}\. Trước đó, lượt 01:40 ngày 16/12/2026 trên cây sạch `802bb3b`", floor)
    check("«Sàn test»: NEW floor head on the item commit with the higher skips and their reason, the old head kept behind «Trước đó»",
          head is not None and floor.count("Trước đó, ") >= 1 and "bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab" in floor and f"Trước đó, lượt 01:40 ngày 16/12/2026 trên cây sạch `802bb3b`" in floor)
    check("«Kiểm thử» starts with the new floor head naming the item commit and the lab-only reason",
          kt.startswith(f"| Kiểm thử | Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {facts['default']['suite_at']} ngày {facts['default']['suite_day']}, cây `{CODE}`, sàn mới sau khi thêm bốn phép thử chỉ chạy trên lab của phần một AD-59;"))
else:
    check("«Sàn test» and «Kiểm thử» stay as run 117 wrote them (the suite was still running)", floor == prev_floor and kt == prev_kt and "vẫn đang chạy lúc ghi sổ" in prev)
row59 = re.search(r"^\| AD-59 \| .*$", led, re.M).group(0)
check("section 7: AD-59 still IN_PROGRESS with part one complete (code, page, tests, mutations)",
      row59.endswith("| IN_PROGRESS |") and f"phép thử phần một về cuộc đua và về lỗi khác loại ở `{ITEM}`" in row59 and "còn phần hai và phần ba | IN_PROGRESS |" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()  # the full hash is read from Git, never typed
check("sheet: field 5 names the item commit, no new fingerprint claimed, field 10 the race and the fixed journey, field 11 the four lab-only functions with the skip reason, field 15 the part-two handoff",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and "không fingerprint mới" in sheet
      and f"phép thử ở `{ITEM}`" in sheet and "Hành trình nghiệm thu cố định của phần một (đầy đủ ở lưu trữ phần B): mỗi kỳ một hóa đơn nháp ở giá giả định" in sheet
      and "mười đột biến nhánh `except` của ba đường ghi đều bị bắt" in sheet and "Chưa làm: phần hai, phần ba" in sheet
      and "Lượt 118:" in sheet and "fixture `lab`" in sheet
      and (f"số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab" in sheet if facts["mode"] == "finished"
           else "bộ mặc định khởi động lúc" in sheet and "vẫn đang chạy lúc ghi sổ" in sheet)
      and "Lượt 119 mở phần hai theo phiếu" in sheet and "003_balance.sql" in sheet)
routes = len(re.findall(r"^@router\.post\(", (repo / "app" / "billing_invoicing.py").read_text(encoding="utf-8"), re.M))
said = re.search(r"của ba đường ghi của phần một \(sửa ở lượt 118: đếm bằng lệnh (\d+) route `POST`, bản cũ ghi «bốn»\) trên lab", sheet)
fourrows = sum("bốn đường ghi" in r for r in git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"))
table = []
for r in led[led.index("| Hạng mục | Blocker |"):].split("\n")[1:]:
    if not r.startswith("|"):
        break
    table.append(r)
shortrows = sum(1 for r in table if not r.startswith("|---") and cells(r) == 4)
readlines = re.search(r"^READ (\d+) LINES: yes$", (W / "evidence" / "AD-59" / "agent-118-read.txt").read_text(encoding="utf-8"), re.M).group(1)
check("the skip clause of field 11 stands once in the ledger (seed 5 doubles it)", led.count("số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab") == 1)
check(f"repairs of the read of run 118: «bốn đường ghi» gone ({fourrows} rows of the previous ledger held it), field 15 names {routes} POST routes counted here again, {shortrows} four-cell risk rows after the blocker row flagged, {readlines} wrapped lines read",
      all("bốn đường ghi" not in r for r in led.split(chr(10)) if not r.startswith("| Lượt trước |")) and said is not None and int(said.group(1)) == routes  # the «Lượt trước» row QUOTES the repaired phrase
      and f"«bốn đường ghi của phần một» đứng ở {fourrows} dòng" in prev and f"là {shortrows} dòng rủi ro có 4 ô và không có dòng tiêu đề riêng" in prev
      and f"({readlines} dòng bọc) kiểm bằng lệnh" in prev and "sửa ở dòng «Hạng mục đang làm», ở checkpoint và ở trường 15" in prev)
cp = re.search(r"^\*\*Checkpoint cho lượt kế .*$", led, re.M).group(0)
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 119 (fields 8, 9, 11 before code, 003_balance.sql to [1, 2, 3]), each standing clause once",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt 119 lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "migration `003_balance.sql` đưa dòng thanh toán lên `[1, 2, 3]`" in cp and "của thanh toán ở mức 2" in cp)
check("section 9: the M3 sentence repaired earlier stays", "Ghi tiêu chí vào đây trước khi bắt đầu — đã ghi ở đoạn ngay dưới đây (lượt 00:22 ngày 12/12/2026); M3 chốt lúc 01:00 ngày 13/12/2026 (đoạn «M3 chốt» ở dưới)." in led)
check("the repairs of run 117 stay repaired: «Chưa có người chấm.» once, «không tự tạo lịch mới» once, the risk row still open",
      next(r for r in led.split("\n") if r.startswith("| Chất lượng đầu ra |")).count("Chưa có người chấm.") == 1 and next(r for r in led.split("\n") if r.startswith("**Checkpoint cho lượt kế")).count("không tự tạo lịch mới") == 1
      and "chưa sửa gốc |" in led)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 118 on top ({cells(rows[ji + 2])} cells), the row of run 117 under it",
      rows[ji + 2].startswith(f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |") and cells(rows[ji + 2]) == 6 and f"`{ITEM}`" in rows[ji + 2]
      and rows[ji + 3].startswith("| 2026-12-16, 01:30 đến 01:42 | AD-59 |"))
di = next(i for i, r in enumerate(rows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check(f"ONE decision row for the fixed journey on top of part B ({cells(rows[di + 2])} cells, decided 15/12/2026, item commit inside)",
      rows[di + 2].startswith("| 15/12/2026 | Hành trình nghiệm thu cố định của phần một AD-59") and cells(rows[di + 2]) == 6 and f"`{ITEM}`" in rows[di + 2]
      and "Quyết định 15/12/2026: mỗi phần đóng bằng một hành trình nghiệm thu cố định" in rows[di + 2] and "(8)" in rows[di + 2])
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table untouched: 219 (run 117) still on top", rows[fi + 2].startswith("| 219 | trước `802bb3b`") and "`e63a9293b3a9ee37e0d3e6366b0189f595dc537043acce795c29e74ac9c7a2e8`" in rows[fi + 2])
check("measurements of this run: the targeted tests, the ten mutations with their verdicts, the default suite (run 117's rows stay)",
      sum(1 for r in rows if r.startswith(("| Mục tiêu AD-59 phần một (`tests/test_billing_invoicing.py` kiểm thêm cuộc đua", "| Đột biến nhánh `except` của ba đường ghi của phần một AD-59", f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`"))) == 3
      and sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần một (")) == 3  # runs 116, 117 and 118 each hold one
      and all(f"đột biến {n} ({fn}): {v}" in "\n".join(rows) for n, fn, v in MU["rows"]))
last = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)][-1]
check(f"last lesson {last[:6]}", last.startswith("166. Một cuộc đua mà chỉ cơ sở dữ liệu thấy được") and last.endswith(f"Lượt {facts['run']}."))

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59d-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {CODE} uncommitted=0, exit 0, {FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests",
          d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests passed" in d)
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"targeted logs: SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, lab {T['lab'][0]} passed, both on tree {PREV}+tests uncommitted=1",
      f"{T['sqlite'][0]} passed, {T['sqlite'][1]} skipped" in log("AD-59d-sqlite-1.log") and f"{T['lab'][0]} passed" in log("AD-59d-lab-1.log")
      and log("AD-59d-sqlite-1.log").split("\n")[0].startswith(f"tree {PREV}+tests uncommitted=1 |") and log("AD-59d-lab-1.log").split("\n")[0].startswith(f"tree {PREV}+tests uncommitted=1 |"))
mut = log("AD-59d-mutate.log")
check(f"mutation log: {MU['total']} mutants all KILLED, {MU['controls_green']} controls SURVIVED, RESULT line, tree unchanged, exit 0",
      len(re.findall(r"mutation \d+ \(\w+, .*\): KILLED \| pytest exit \d+", mut)) == MU["total"] == 10
      and len(re.findall(r"control \S+ \([^)]*\): SURVIVED \| pytest exit \d+", mut)) == MU["controls_green"] == 3
      and f"RESULT: {MU['killed']} of {MU['total']} mutations killed; controls that stayed green: {MU['controls_green']} of {MU['controls_total']}" in mut
      and "tree before the mutations: [' M tests/test_billing_invoicing.py'] | after: [' M tests/test_billing_invoicing.py']" in mut
      and re.search(r"^mutate exit=0$", mut, re.M) is not None)
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file untouched: {len(keys)} fingerprints, newest still run 117's e63a9293b3a9",
      len(keys) == F_["count"] == 219 and keys[-1].startswith("e63a9293b3a9") and "RESULT: APPROVED" in log("AD-59d-fp-check.out") and "RESULT: APPROVED" in log("AD-59d-fpcheck-head.out")
      and not (W / "logs" / "AD-59d-fp-append.out").exists())
check("ruff and migrate logs: ruff clean, no migrate log of this run exists", "All checks passed!" in log("AD-59d-ruff.log") and not (W / "logs" / "AD-59d-lab-migrate.log").exists())
check("lock copy and release log: item AD-59, own token masked, run-end",
      "item=AD-59" in log("AD-59d-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59d-lock.txt") and "nhả khóa lúc" in log("AD-59d-release.log") and "run lock released" in log("AD-59d-release.log"))
check("facts file agrees with the ledger: counters, item commit, floor or running state", facts["counters_after"] == counters and facts["head"] == ITEM
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == [1257, 769, 488, 43]))
ts = W / "evidence" / "AD-59" / "token-scan-118.txt"
if ts.exists():
    check("token scan of the run is CLEAN (r52_token_scan.py: the token lives only in the run-begin record)", "SCAN clean" in ts.read_text(encoding="utf-8", errors="replace") and "TOKEN OUTSIDE" not in ts.read_text(encoding="utf-8", errors="replace"))
else:
    OUT.append("note token scan absent (post-release step; the guard already checked the token of the lock against the changed files)")
check("model calls before and after: 0", "model calls before: 0" in log("AD-59d-model-before.txt") and "model calls after: 0" in log("AD-59d-model-after.txt"))

if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    assert facts["mode"] == "finished", "the seeded faults exercise the floor rows: run them in the finished mode"
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-118.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
