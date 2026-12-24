"""Run 117: the spot check of the committed records of the run, by commands that share no code with r117.py (the reading is done
from Git, the logs, the facts file and the lock file). Every check prints ok or RED. With --seed=N the texts are given deliberate
faults in memory first, ONE per run (--seed=1 … 6: a counter, a hash in the floor head, a floor number, a lost «Trước đó» link,
a doubled clause, a removed erratum row) and at least one check is required to go RED: a control that never fires proves nothing.
Usage: r117_spotcheck.py <repo> <W> [--seed=N]"""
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
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-117.json").read_text(encoding="utf-8"))
LOCK_AT = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", facts["lock"]).group(1)  # the lock file text in the facts holds the start
CODE, SHEET, FPC = facts["head"], facts["sheet_commit"], facts["fingerprint"]["count"]
FLOOR = [facts["default"].get("collected"), facts["default"].get("passed"), facts["default"].get("skipped"), facts["default"].get("subtests")]
T = facts["tests"]
MUTATIONS = {
    1: lambda led, arc: (led.replace("| Lượt đã lấy khóa, tính dồn | 117 |", "| Lượt đã lấy khóa, tính dồn | 118 |", 1), arc),
    2: lambda led, arc: (led.replace(f"trên cây sạch `{CODE}` (trang phần một của AD-59", f"trên cây sạch `{CODE[:-1] + ('0' if CODE[-1] != '0' else '1')}` (trang phần một của AD-59", 1), arc),
    3: lambda led, arc: (led.replace(f"{FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt", f"{FLOOR[0]} phép thử thu thập, {FLOOR[1] - 1} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt", 1), arc),
    4: lambda led, arc: (led.replace(". Trước đó, lượt 00:29 ngày 16/12/2026 trên cây sạch `b9b207c`", ". Lượt 00:29 ngày 16/12/2026 trên cây sạch `b9b207c`", 1), arc),  # the «Trước đó» link to the run-116 head loses its marker
    5: lambda led, arc: (led.replace("Quy tắc giữ nguyên: luật nói", "Giữ quy định review lần thứ 12: tối đa 700 ký tự. Quy tắc giữ nguyên: luật nói", 1), arc),
    6: lambda led, arc: (led, "\n".join(line for line in arc.split("\n") if "đính chính một câu của review 8 lần thứ 14" not in line)),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    if SEED == 4:
        assert ". Trước đó, lượt 00:29 ngày 16/12/2026 trên cây sạch `b9b207c`" in led, "the seed-4 fault is not plantable on this ledger"
    led, arc = MUTATIONS[SEED](led, arc)

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", f"{facts['prev']}..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
check(f"three commits after {facts['prev']} in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 117 sheet:")
      and subjects[1].startswith("AD-59 part one page:") and subjects[2].startswith("AD-59 run 117 records:"))
ITEM, REC = (c[:7] for c in chain[1:])
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == CODE and REC == git("rev-parse", "--short", "HEAD").strip())
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"sheet commit touches the ledger only {files(SHEET)}", files(SHEET) == ["docs/AMC-AUTO-DEV-LEDGER.md"])
check(f"records commit touches the three record documents {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
check(f"item commit carries seven files incl. the runtime lock record ({len(files(ITEM))})", len(files(ITEM)) == 7 and "migrations/registry-runtime.lock.json" in files(ITEM)
      and "tests/browser_billing.py" in files(ITEM) and "app/billing.py" in files(ITEM))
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
check(f"counters {counters}", counters == [117, 115, 2, 27, 2, 18])
lich = re.search(r"^\| Lịch \| .*$", led, re.M).group(0)
check("«Lịch»: runs 116 and 117, totals in words, next review 123, next rà 32 at 131",
      all(s in lich for s in (f"ở đầu lượt 116 và lượt 117", "Một trăm mười bảy lượt định kỳ có khóa", "một trăm mười lăm lượt có tiến triển",
                              "lần thứ 15 mở ở đầu lượt 123", "lần kế ở đầu lượt 131 ", f"nhả khóa lúc {facts['prev_release']}")))
prev = re.search(r"^\| Lượt trước \| .*$", led, re.M).group(0)
check("«Lượt trước» names this run with its times, item commit, the new fingerprint, the journey red then green",
      prev.startswith(f"| Lượt trước | Lượt định kỳ {facts['lock_day']}, {LOCK_AT} đến {facts['at']}: `AD-59`") and f"`{ITEM}`" in prev
      and f"`{facts['fingerprint']['fp']}`" in prev and "đỏ trên trang cũ" in prev)
hd = re.search(r"^\| Hạng mục đang làm \| .*$", led, re.M).group(0)
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, part one coded and paged, next run 118", hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and f"`{ITEM}`" in hd and "lượt 118" in hd)
vk = re.search(r"^\| Việc kế \| .*$", led, re.M).group(0)
check("«Việc kế»: the plan of run 118 (mutations of the except branches, then part two AND part three)",
      "Việc kế: lượt 118 lấy khóa bằng mã `AD-59` rồi đo đột biến nhánh `except` của các đường ghi của phần một, rồi phần hai và phần ba theo phiếu" in vk)
fp = re.search(r"^\| Fingerprint runtime \| .*$", led, re.M).group(0)
check(f"«Fingerprint runtime»: newest {facts['fingerprint']['fp']}, {FPC} in the lock file, run 116's ca75c9b93a41 before it",
      fp.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{facts['fingerprint']['fp']}`") and f"{FPC} fingerprint trong tệp khóa" in fp
      and "`ca75c9b93a41`" in fp and "không nằm trong fingerprint" in fp)
floor = re.search(r"^\| Sàn test \| .*$", led, re.M).group(0)
prev_led = git("show", f"{facts['prev']}:docs/AMC-AUTO-DEV-LEDGER.md")
prev_floor = re.search(r"^\| Sàn test \| .*$", prev_led, re.M).group(0)
prev_kt = re.search(r"^\| Kiểm thử \| .*$", prev_led, re.M).group(0)
kt = re.search(r"^\| Kiểm thử \| .*$", led, re.M).group(0)
if facts["mode"] == "finished":
    head = re.search(rf"Mặc định \(SQLite\): chạy lại ở lượt {facts['default']['suite_at']} ngày {facts['default']['suite_day']} trên cây sạch `{CODE}` \(trang phần một của AD-59[^|]*\): {FLOOR[0]} phép thử thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt \([^)]*\); sàn không đổi số[^|]*? Trước đó, lượt 00:29 ngày 16/12/2026 trên cây sạch `b9b207c`", floor)
    check("«Sàn test»: new floor head on the item commit with the old head kept behind «Trước đó», numbers unchanged", head is not None and floor.count("Trước đó, ") >= 1 and "sàn không đổi số" in floor)
    check("«Kiểm thử» starts with the new floor head naming the item commit, numbers unchanged",
          kt.startswith(f"| Kiểm thử | Mặc định {FLOOR[0]} phép thử trên SQLite: {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, 0 lỗi, 0 xfail, {FLOOR[3]} subtest đạt (lần đạt sàn gần nhất: lượt {facts['default']['suite_at']} ngày {facts['default']['suite_day']}, cây `{CODE}`, sàn không đổi số;"))
else:
    check("«Sàn test» and «Kiểm thử» stay as run 116 wrote them (the suite was still running)", floor == prev_floor and kt == prev_kt and "vẫn đang chạy lúc ghi sổ" in prev)
row59 = re.search(r"^\| AD-59 \| .*$", led, re.M).group(0)
check("section 7: AD-59 still IN_PROGRESS with its part-one code and page", row59.endswith("| IN_PROGRESS |") and f"trang phần một `#/billing` ở `{ITEM}`" in row59 and f"phần một có mã ở `b9b207c`" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()  # the full hash is read from Git, never typed
check("sheet: field 5 names the item commit and not the records commit, field 8 the page and GET /plans, field 11 the run-117 journey and its short test note",
      "5. Current baseline commit |" in sheet and REC not in sheet and f"`main` tại `{full}`" in sheet and "`GET /plans`" in sheet and "«Hóa đơn»" in sheet
      and "Lượt 117:" in sheet and "hai tệp phép thử `tests/test_billing.py` và `tests/test_billing_invoicing.py` chạy trên SQLite và trên nhánh lab" in sheet
      and "Ruff đạt; hai nhánh xanh." in sheet)
cp = re.search(r"^\*\*Checkpoint cho lượt kế .*$", led, re.M).group(0)
check(f"checkpoint: written at {facts['at']} on {facts['write_day']}, priority of run 118, each standing clause once, no orphan marker, billing line at level 2",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {facts['at']} ngày {facts['write_day']}).** Việc ưu tiên: lượt 118 lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "(4) quy tắc" not in cp and "Quy tắc giữ nguyên:" in cp and "của thanh toán ở mức 2" in cp)
check("section 9: the M3 sentence repaired from the two lines below it", "Ghi tiêu chí vào đây trước khi bắt đầu — đã ghi ở đoạn ngay dưới đây (lượt 00:22 ngày 12/12/2026); M3 chốt lúc 01:00 ngày 13/12/2026 (đoạn «M3 chốt» ở dưới)." in led)
check("the three repairs of this run: «Chưa có người chấm.» once, «không tự tạo lịch mới» once, «Việc kế» names part two AND part three, the risk row updated and still open",
      next(r for r in led.split("\n") if r.startswith("| Chất lượng đầu ra |")).count("Chưa có người chấm.") == 1 and next(r for r in led.split("\n") if r.startswith("**Checkpoint cho lượt kế")).count("không tự tạo lịch mới") == 1 and "rồi phần hai và phần ba theo phiếu" in vk
      and "Lượt 117: trang `#/billing` có thêm mục «Hóa đơn»" in led and "chưa sửa gốc |" in led)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: the row of run 117 on top ({cells(rows[ji + 2])} cells), the erratum of run 116 under it, then the row of run 116",
      rows[ji + 2].startswith(f"| {facts['lock_day']}, {LOCK_AT} đến {facts['at']} | AD-59 |") and cells(rows[ji + 2]) == 6 and f"`{ITEM}`" in rows[ji + 2]
      and "đính chính một câu của review 8 lần thứ 14" in rows[ji + 3] and rows[ji + 4].startswith("| 2026-12-16, 00:13 đến 00:30 | AD-59 |"))
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check(f"fingerprint table: {FPC} (this run) above 218", rows[fi + 2].startswith(f"| {FPC} | trước `{CODE}`") and f"`{facts['fingerprint']['full']}`" in rows[fi + 2]
      and rows[fi + 3].startswith("| 218 | trước `b9b207c`") and "`ca75c9b93a41af0a" in rows[fi + 3])
check("measurements of this run: the targeted tests, the journey red then green, the default suite (run 116's targeted row stays)",
      sum(1 for r in rows if r.startswith((f"| Mục tiêu AD-59 phần một (`tests/test_billing_invoicing.py` kiểm thêm giá", "| Hành trình Chromium «Hóa đơn» của trang phần một", f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`"))) == 3
      and sum(1 for r in rows if r.startswith("| Mục tiêu AD-59 phần một (")) == 2)
check("no decision row for this run", sum(1 for r in rows if r.startswith(f"| {facts['lock_day']} |")) == 0)
last = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)][-1]
check(f"last lesson {last[:6]}", last.startswith("165. Gán lại một hàm theo tên riêng của module") and last.endswith("Lượt 117."))

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59c-default-1.log")
if facts["mode"] == "finished":
    check(f"default log: tree {CODE} uncommitted=0, exit 0, {FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests",
          d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ") and "pytest exit=0" in d
          and f"{FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests passed" in d)
else:
    check("default log: started, not finished (mode running)", d.split("\n")[0].startswith(f"tree {CODE} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
          and "pytest exit=" not in d)
check(f"targeted logs: SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, lab {T['lab'][0]} passed, the journey red ({T['journey_red'][0]} failure) then green ({T['journey_green'][0]} passed)",
      f"{T['sqlite'][0]} passed, {T['sqlite'][1]} skipped" in log("AD-59c-sqlite-1.log") and f"{T['lab'][0]} passed" in log("AD-59c-lab-1.log")
      and f"{T['journey_red'][0]} failed" in log("AD-59c-journey-red.log") and f"{T['journey_green'][0]} passed" in log("AD-59c-journey-1.log"))
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file: {len(keys)} fingerprints, newest == the ledger row and == the append log",
      len(keys) == FPC and keys[-1].startswith(facts["fingerprint"]["fp"]) and keys[-2].startswith("ca75c9b93a41")
      and re.search(r"recorded ([0-9a-f]{64}) for", log("AD-59c-fp-append.out")).group(1) == keys[-1])
check("migrate log ends current, no migration", "Migrations and releases are current." in log("AD-59c-lab-migrate.log") and "RESULT: APPROVED" in log("AD-59c-fp-check-committed.out"))
check("lock copy and release log: item AD-59, own token masked, run-end",
      "item=AD-59" in log("AD-59c-lock.txt") and f"started={facts['lock_day']}T" in log("AD-59c-lock.txt") and "nhả khóa lúc" in log("AD-59c-release.log") and "run lock released" in log("AD-59c-release.log"))
check("facts file agrees with the ledger: counters, item commit, floor or running state", facts["counters_after"] == counters and facts["head"] == ITEM
      and (facts["mode"] != "finished" or [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == [1253, 769, 484, 43]))
ts = (W / "evidence" / "AD-59" / "token-scan-117.txt").read_text(encoding="utf-8")
check("token scan of the run is CLEAN (r52_token_scan.py: the token lives only in the run-begin record)", "SCAN clean" in ts and "TOKEN OUTSIDE" not in ts)
check("model calls before and after: 0", "model calls before: 0" in log("AD-59c-model-before.txt") and "model calls after: 0" in log("AD-59c-model-after.txt"))

if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    assert facts["mode"] == "finished", "the seeded faults exercise the floor rows: run them in the finished mode"
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-117.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
