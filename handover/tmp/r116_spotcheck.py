"""Run 116: the spot check of the committed records of the run, by commands that share no code with r116.py (the reading is done
from Git, the logs and the lock file). Every check prints ok or RED. With --seeded the texts are given deliberate faults in
memory first, ONE per run (--seed=1 … 6: a counter, a hash in the floor head, a floor number, a lost «Trước đó» link, a doubled clause, a removed erratum row) and at least one
check is required to go RED: a control that never fires proves nothing.
Usage: r116_spotcheck.py <repo> <W> [--seeded]"""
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
MUTATIONS = {
    1: lambda led, arc: (led.replace("| Lượt đã lấy khóa, tính dồn | 116 |", "| Lượt đã lấy khóa, tính dồn | 117 |", 1), arc),
    2: lambda led, arc: (led.replace("trên cây sạch `b9b207c` (mã phần một của AD-59", "trên cây sạch `b9b207d` (mã phần một của AD-59", 1), arc),
    3: lambda led, arc: (led.replace("1253 phép thử thu thập, 769 đạt, 484 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (446,45 s). So với", "1253 phép thử thu thập, 761 đạt, 484 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (446,45 s). So với", 1), arc),
    4: lambda led, arc: (led.replace(". Trước đó, lượt 10:22 ngày 15/12/2026 trên cây sạch `4161326`", ". Lượt 10:22 ngày 15/12/2026 trên cây sạch `4161326`", 1), arc),
    5: lambda led, arc: (led.replace("Quy tắc giữ nguyên: luật nói", "Giữ quy định review lần thứ 12: tối đa 700 ký tự. Quy tắc giữ nguyên: luật nói", 1), arc),
    6: lambda led, arc: (led, "\n".join(line for line in arc.split("\n") if "đính chính một câu của review 8 lần thứ 14" not in line)),
}
if SEED:
    assert SEED in MUTATIONS, SEED
    led, arc = MUTATIONS[SEED](led, arc)

# --- Git --------------------------------------------------------------------------------------------------------------------------------
chain = git("rev-list", "--reverse", "462654e..HEAD").split()
subjects = [git("log", "-1", "--format=%s", c) for c in chain]
check(f"three commits after 462654e in the order sheet, item, records ({len(chain)})", len(chain) == 3 and subjects[0].startswith("AD-59 run 116 sheet:")
      and subjects[1].startswith("AD-59 part one:") and subjects[2].startswith("AD-59 run 116 records:"))
SHEET, ITEM, REC = (c[:7] for c in chain)
check(f"item commit is {ITEM} and records commit is {REC}", ITEM == "b9b207c" and REC == "a41a73b")
files = lambda c: sorted(git("show", "--name-only", "--format=", c).split())  # noqa: E731
check(f"sheet commit touches the ledger only {files(SHEET)}", files(SHEET) == ["docs/AMC-AUTO-DEV-LEDGER.md"])
check(f"records commit touches the three record documents {files(REC)}", files(REC) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
check(f"item commit carries nine files incl. the runtime lock record ({len(files(ITEM))})", len(files(ITEM)) == 9 and "migrations/registry-runtime.lock.json" in files(ITEM)
      and "tests/test_billing_invoicing.py" in files(ITEM) and "migrations/billing/002_invoicing.sql" in files(ITEM))
num = git("show", "--numstat", "--format=", REC).strip().split("\n")
check(f"archive of the records commit only gains lines ({[n.split('\t')[0:2] for n in num if 'ARCHIVE' in n]})",
      all(n.split("\t")[1] == "0" for n in num if "ARCHIVE" in n) and sum(int(n.split("\t")[0]) for n in num if "ARCHIVE" in n) == 7)
check(f"branch main, tree clean, no lock, backup == HEAD ({git('rev-parse', '--short', 'HEAD').strip()})", git("rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
      and not git("status", "--porcelain").strip() and not (W / "lab" / "RUN.lock").exists()
      and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())

# --- the ledger ---------------------------------------------------------------------------------------------------------------------------
counters = [int(re.search(rf"^\| {label} \| (\d+) \|", led, re.M).group(1)) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
check(f"counters {counters}", counters == [116, 114, 2, 27, 1, 17])
lich = re.search(r"^\| Lịch \| .*$", led, re.M).group(0)
check("«Lịch»: runs 115 and 116, totals in words, next review 123, next rà 32 at 131",
      all(s in lich for s in ("ở đầu lượt 115 và lượt 116", "Một trăm mười sáu lượt định kỳ có khóa", "một trăm mười bốn lượt có tiến triển",
                              "lần thứ 15 mở ở đầu lượt 123", "lần kế ở đầu lượt 131 ", "nhả khóa lúc 23:15:55")))
prev = re.search(r"^\| Lượt trước \| .*$", led, re.M).group(0)
check("«Lượt trước» names this run with its times, item commit, both fingerprints' final one, the agents and the three repairs",
      prev.startswith("| Lượt trước | Lượt định kỳ 2026-12-16, 00:13 đến 00:30: `AD-59`") and f"`{ITEM}`" in prev and "`ca75c9b93a41`" in prev
      and "438131 token" in prev and "34063607 token" in prev and "31778278 token" in prev and "dòng đính chính ở lưu trữ" in prev)
hd = re.search(r"^\| Hạng mục đang làm \| .*$", led, re.M).group(0)
check("«Hạng mục đang làm»: AD-59 IN_PROGRESS, part one coded, next run 117", hd.startswith("| Hạng mục đang làm | `AD-59` đang làm (IN_PROGRESS)") and f"`{ITEM}`" in hd and "lượt 117" in hd)
vk = re.search(r"^\| Việc kế \| .*$", led, re.M).group(0)
check("«Việc kế»: the plan of run 117 (page of part one, mutations, part two)", "Việc kế: lượt 117 lấy khóa bằng mã `AD-59` và vẽ trang phần một `#/billing`" in vk)
fp = re.search(r"^\| Fingerprint runtime \| .*$", led, re.M).group(0)
check("«Fingerprint runtime»: newest ca75c9b93a41, 218 in the lock file, the draft 3e8192b739de before it",
      fp.startswith("| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `ca75c9b93a41` ghi ở lượt 00:17 ngày 16/12/2026") and "218 fingerprint trong tệp khóa; trước đó fingerprint nháp `3e8192b739de`" in fp)
floor = re.search(r"^\| Sàn test \| .*$", led, re.M).group(0)
head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt 00:29 ngày 16/12/2026 trên cây sạch `b9b207c` \(mã phần một của AD-59.*?\): 1253 phép thử thu thập, 769 đạt, 484 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt \(446,45 s\)\. So với sàn trước đó \(761 đạt, 477 bỏ qua\): thêm 8 đạt và 7 bỏ qua.*?sàn mới 1253, 769, 484, 43\. Trước đó, lượt 10:22 ngày 15/12/2026 trên cây sạch `4161326`", floor)
check("«Sàn test»: new floor head on b9b207c with the old head kept behind «Trước đó»", head is not None and floor.count("Trước đó, ") >= 1)
kt = re.search(r"^\| Kiểm thử \| .*$", led, re.M).group(0)
check("«Kiểm thử» starts with the new floor", kt.startswith("| Kiểm thử | Mặc định 1253 phép thử trên SQLite: 769 đạt, 484 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lần đạt sàn gần nhất: lượt 00:29 ngày 16/12/2026, cây `b9b207c`"))
row59 = re.search(r"^\| AD-59 \| .*$", led, re.M).group(0)
check("section 7: AD-59 still IN_PROGRESS with its part-one commit", row59.endswith("| IN_PROGRESS |") and f"phần một có mã ở `{ITEM}`" in row59)
sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
full = git("rev-parse", ITEM).strip()  # the full hash is read from Git, never typed
check("sheet: field 5 names the item commit, field 11 the two branches, field 8 the tax-rate routes",
      "5. Current baseline commit |" in sheet and "a41a73b" not in sheet and f"`main` tại `{full}`" in sheet and "SQLite 13 đạt, 11 bỏ qua; PostgreSQL lab (`AMC_TEST_PG=1`) 24 đạt" in sheet and "`GET /tax-rates`" in sheet and "`POST /tax-rates`" in sheet)
cp = re.search(r"^\*\*Checkpoint cho lượt kế .*$", led, re.M).group(0)
check("checkpoint: written at 00:30 on 16/12/2026, priority of run 117, each standing clause once, no orphan marker, billing line at level 2",
      cp.startswith("**Checkpoint cho lượt kế (ghi lúc 00:30 ngày 16/12/2026).** Việc ưu tiên: lượt 117 lấy khóa bằng mã `AD-59`")
      and cp.count("Giữ quy định review lần thứ 12") == 1 and cp.count("Điều kiện thời gian giữ nguyên") == 1 and cp.count("Một lượt giữ khóa tới sáu mươi phút") == 1
      and "(4) quy tắc" not in cp and "Quy tắc giữ nguyên:" in cp and "của thanh toán ở mức 2" in cp)
check("section 9: the M3 sentence repaired from the two lines below it", "Ghi tiêu chí vào đây trước khi bắt đầu — đã ghi ở đoạn ngay dưới đây (lượt 00:22 ngày 12/12/2026); M3 chốt lúc 01:00 ngày 13/12/2026 (đoạn «M3 chốt» ở dưới)." in led)
itemrows = [r for r in led.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in itemrows:
    key = r.rstrip().split("|")[-2].strip()
    tally[key] = tally.get(key, 0) + 1
check(f"items {len(itemrows)}: {dict(sorted(tally.items()))}", (len(itemrows), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 25, 33, 1, 3))

# --- the archive and the lessons --------------------------------------------------------------------------------------------------------
rows = arc.split("\n")
ji = next(i for i, r in enumerate(rows) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check(f"journal: erratum row on top ({cells(rows[ji + 2])} cells), the row of run 116 under it ({cells(rows[ji + 3])} cells)",
      "đính chính một câu của review 8 lần thứ 14" in rows[ji + 2] and cells(rows[ji + 2]) == 6 and rows[ji + 3].startswith("| 2026-12-16, 00:13 đến 00:30 | AD-59 |") and cells(rows[ji + 3]) == 6
      and f"`{ITEM}`" in rows[ji + 3] and "bản nháp `3e8192b739de`" in rows[ji + 3])
fi = next(i for i, r in enumerate(rows) if r.startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |"))
check("fingerprint table: 218 (final) above 217 (draft)", rows[fi + 2].startswith("| 218 | trước `b9b207c`") and "`ca75c9b93a41af0a" in rows[fi + 2] and rows[fi + 3].startswith("| 217 | bản nháp") and "`3e8192b739de8054" in rows[fi + 3])
check("measurements: the default suite, the two red lab runs, the targeted tests", sum(1 for r in rows if r.startswith(("| Bộ mặc định trên SQLite, cây sạch `b9b207c`", "| Nhánh lab của mục tiêu AD-59 phần một, hai lần đỏ", "| Mục tiêu AD-59 phần một ("))) == 3)
check("no decision row for this run", sum(1 for r in rows if r.startswith("| 2026-12-16 |")) == 0)
last = [r for r in les.split("\n") if re.match(r"^\d+\. ", r)][-1]
check(f"last lesson {last[:6]}", last.startswith("164. Một migration cho hai nhánh") and last.endswith("Lượt 116."))

# --- the logs against the ledger --------------------------------------------------------------------------------------------------------
d = log("AD-59b-default-1.log")
check("default log: tree b9b207c uncommitted=0, exit 0, 769 passed, 484 skipped, 43 subtests",
      d.split("\n")[0] == "tree b9b207c uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started 00:21:36 on 2026-12-16" and "pytest exit=0" in d
      and "769 passed, 484 skipped, 43 subtests passed in 446.45s" in d)
check("targeted logs: SQLite 13 passed 11 skipped, lab 24 passed, the two earlier lab runs red (7 and 2 failures)",
      "13 passed, 11 skipped" in log("AD-59b-sqlite-1.log") and "24 passed in 29.54s" in log("AD-59b-lab-1.log")
      and "7 failed, 17 passed" in log("AD-59b-lab-0-red.log") and "2 failed, 22 passed" in log("AD-59b-lab-1-2-red.log"))
lockdoc = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lockdoc["fingerprints"])
check(f"runtime lock file: {len(keys)} fingerprints, newest == the ledger row, the one before == the draft",
      len(keys) == 218 and keys[-1].startswith("ca75c9b93a41") and keys[-2].startswith("3e8192b739de")
      and re.search(r"recorded ([0-9a-f]{64}) for", log("AD-59b-fp-append.out")).group(1) == keys[-1] and re.search(r"recorded ([0-9a-f]{64}) for", log("AD-59b-fp-append-1.out")).group(1) == keys[-2])
check("lab read-back: versions [1, 2], three tables with row security forced, four SECURITY DEFINER functions",
      "billing versions: [(1,), (2,)]" in log("AD-59b-lab-versions.log") and log("AD-59b-lab-versions.log").count("row security enabled True, forced True") == 3
      and log("AD-59b-lab-versions.log").count("security definer True") == 4)
check("lock copy and release log: item AD-59, 00:13:35 to 00:30:49, own token, run-end",
      "item=AD-59" in log("AD-59b-lock.txt") and "started=2026-12-16T00:13:35" in log("AD-59b-lock.txt") and "nhả khóa lúc 00:30:49" in log("AD-59b-release.log") and "run lock released" in log("AD-59b-release.log"))
facts = json.loads((W / "evidence" / "AD-59" / "closing-facts-116.json").read_text(encoding="utf-8"))
check("facts file agrees with the ledger: counters, item commit, floor, draft", facts["counters_after"] == counters and facts["head"] == ITEM
      and [facts["default"][k] for k in ("collected", "passed", "skipped", "subtests")] == [1253, 769, 484, 43] and facts["draft"]["fp"] == "3e8192b739de" and facts["draft"]["red1"] == [7, 17])
check("token scan of the run is CLEAN", "RESULT: token scan of run 116: CLEAN" in (W / "evidence" / "AD-59" / "token-scan-116.txt").read_text(encoding="utf-8"))
check("model calls before and after: 0", "model calls before: 0" in log("AD-59b-model-before.txt") and "model calls after: 0" in log("AD-59b-model-after.txt"))

if SEED:  # the control of the control: one deliberate fault must make at least one check go RED
    names = [line[4:70] for line in OUT if line.startswith("RED ")]
    print(f"seed {SEED}: {RED} of {len(OUT)} checks RED: " + " | ".join(names))
    sys.exit(0 if RED else 1)
OUT.append(f"RESULT: spot check {len(OUT) - RED} ok, {RED} red")
(W / "evidence" / "AD-59" / "spotcheck-116.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
print("\n".join(OUT))
sys.exit(1 if RED else 0)
