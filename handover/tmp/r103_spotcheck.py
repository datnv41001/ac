"""Run 103, read-only: spot check the committed records of this run against HEAD~1, the logs and the lock file.
Whole-row comparison for the floor row (the head demoted, the link repaired, the rest identical to HEAD~1).
Prints every failed check with the facts behind it; never prints the run token.
Usage: r103_spotcheck.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DOCS = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
CODE, REC = "6dac3ab", "2b99a1a"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def show(rev, doc):
    return git("show", f"{rev}:{doc}").replace("\r\n", "\n").split("\n")


def row(lines, prefix):
    hits = [line for line in lines if line.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


ok, bad = [], []


def check(name, cond, fact=""):
    (ok if cond else bad).append(name)
    if not cond:
        print("FAILED:", name, "|", str(fact)[:700])


head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is the records commit", head == REC, head)
check("HEAD~1 is the item commit", git("rev-parse", "--short", "HEAD~1").strip() == CODE)
check("HEAD subject", git("log", "-1", "--format=%s").startswith("AD-54a (lượt 103)"), git("log", "-1", "--format=%s")[:80])
files = sorted(git("show", "--name-only", "--format=", "HEAD").split())
check("the records commit holds the three documents", files == sorted(DOCS), files)
check("tree clean", git("status", "--short").strip() == "", git("status", "--short")[:200])

ledger, old = show("HEAD", DOCS[0]), show("HEAD~1", DOCS[0])
archive, olda = show("HEAD", DOCS[1]), show("HEAD~1", DOCS[1])
lessons, oldl = show("HEAD", DOCS[2]), show("HEAD~1", DOCS[2])

# the sheet of AD-54 (section 8): the last sheet before section 9
h = ledger.index(row(ledger, "### AD-54 ·"))
section9 = next(i for i, line in enumerate(ledger) if line.startswith("## 9."))
fields = []
for n in range(1, 16):
    hits = [i for i, line in enumerate(ledger) if line.startswith(f"| {n}. ")]
    assert hits, n
    fields.append(ledger[hits[-1]])
check("the 15 fields of the new sheet follow its heading and precede section 9", all(h < i < section9 for i in [ledger.index(f) for f in fields]))
check("field 1 of the sheet", fields[0] == "| 1. Task ID | AD-54. Mỗi lượt của hạng mục lấy khóa với mã `AD-54`. |", fields[0])
check("the sheet says it was written after the code", f"sau khi mã của hạng mục đã commit ở `{CODE}`" in ledger[h + 2], ledger[h + 2][:200])
check("field 10 within 700 characters", len(fields[9]) <= 700, len(fields[9]))
check("field 11 within 500 characters", len(fields[10]) <= 500, len(fields[10]))
print("field lengths:", [len(f) for f in fields])

# section 7, section 11
check("section 7 row of AD-54 is IN_PROGRESS", row(ledger, "| AD-54 | 2 ·").endswith("| IN_PROGRESS |"), row(ledger, "| AD-54 | 2 ·")[-120:])
check("section 11 risk row says handled", "Đã xử lý ở lượt 103 (`6dac3ab`)" in row(ledger, "| Trên máy có đồng hồ thô (15,6 ms một bước"))

# the floor row, whole: new head, then the old head demoted, then the rest identical to HEAD~1
fl, ofl = row(ledger, "| Sàn test |"), row(old, "| Sàn test |")
H = "Mặc định (SQLite): chạy lại ở lượt "
i = ofl.index(H)
otime = ofl[i + len(H):i + len(H) + 5]
link = "Trước đó, lượt " + otime
check("the demoted head's link is in the new row once", fl.count(link) == 1, fl.count(link))
j = fl.index(link)
check("floor row: everything after the link equals HEAD~1 from the old head's time", fl[j + len("Trước đó, lượt "):] == ofl[i + len(H):],
      (fl[j:j + 160], ofl[i:i + 160]))
check("floor head opens with this run's time, day and tree",
      fl.startswith("| Sàn test | Mặc định (SQLite): chạy lại ở lượt 03:31 ngày 15/12/2026 trên cây sạch `6dac3ab` ("), fl[:130])
check("floor head holds the new floor and says so", "1234 phép thử thu thập, 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in fl[:j] and "sàn mới 1234, 759, 475, 43" in fl[:j])
check("floor head has no claim of an uncommitted ledger", "chưa commit khi đo" not in fl[:j], fl[:j][-300:])
kt = row(ledger, "| Kiểm thử |")
check("Kiểm thử opens with the new floor", kt.startswith("| Kiểm thử | Mặc định 1234 phép thử trên SQLite: 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 03:31 ngày 15/12/2026, cây `6dac3ab`"), kt[:200])
check("Kiểm thử keeps the below-floor run of 102", f"lượt {otime} ngày 15/12/2026 trên cây `68762f4` dưới sàn 1 đạt" in kt, kt[150:330])

# dashboard and counters
check("dashboard row", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 23, OPEN 34, IN_PROGRESS 2 (AD-54, AD-60), BLOCKED 3" in row(ledger, "| Hạng mục của vòng tự động |"),
      row(ledger, "| Hạng mục của vòng tự động |")[:200])
counters = [line for line in ledger if line.startswith("| Lượt ") or line.startswith("| Trong đó có tiến triển |")]
for line in counters:
    print("counter row:", line[:150])
check("locked runs 103", row(ledger, "| Lượt đã lấy khóa, tính dồn |").startswith("| Lượt đã lấy khóa, tính dồn | 103 |"))
check("progressed runs 101", row(ledger, "| Trong đó có tiến triển |").startswith("| Trong đó có tiến triển | 101 |"))
check("since review 8: 4", "| 4 |" in row(ledger, "| Lượt có tiến triển từ review 8 gần nhất |"))
check("since review 32: 4", "| 4 |" in row(ledger, "| Lượt có tiến triển từ lần rà 32 gần nhất |"))

# the rows that tell this run and the next ones
check("Lượt trước", row(ledger, "| Lượt trước |").startswith("| Lượt trước | Lượt định kỳ 2026-12-15, 03:04 đến 03:32: `AD-54` (IN_PROGRESS)"), row(ledger, "| Lượt trước |")[:110])
cp = row(ledger, "**Checkpoint cho lượt kế")
check("checkpoint opens with the write time and run 104",
      cp.startswith("**Checkpoint cho lượt kế (ghi lúc 03:32 ngày 15/12/2026).** Việc ưu tiên: lượt 104 lấy khóa bằng mã `AD-54`"), cp[:170])
check("checkpoint names the next review and the next 32-run review", "ở đầu lượt 107" in cp and "ở đầu lượt 131" in cp)
check("checkpoint does not call r103.py a sheet-before-code model", "r103.py` cho lượt mở một hạng mục bằng phiếu" not in cp and "r103.py` cho lượt sửa gốc" in cp)
check("Hạng mục đang làm names AD-54", "`AD-54` (thứ tự lịch sử duyệt khi đồng hồ thô) cũng đang làm (IN_PROGRESS)" in row(ledger, "| Hạng mục đang làm |"))

# fingerprint: the lock file of the item commit and the two rows
fps = json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
keys = list(fps)
check("214 fingerprints in the lock file", len(keys) == 214, len(keys))
last, before = keys[-1], keys[-2]
fpr = row(ledger, "| Fingerprint runtime |")
check("ledger names the newest fingerprint", fpr.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{last[:12]}`"), fpr[:150])
check("ledger names the one before", f"trước đó fingerprint `{before[:12]}`" in fpr)
check("ledger says 214 in the file", "214 fingerprint trong tệp khóa;" in fpr)
drow = [line for line in archive if line.startswith(f"| 214 | trước `{CODE}`")]
check("archive part D holds the fingerprint row", len(drow) == 1 and last in drow[0] and "cpython-3.12.16" in drow[0], [line[:120] for line in drow])

# the archive only gained lines; the lesson
added = [line for line in archive if line and line not in olda]
removed = [line for line in olda if line and line not in archive]
check("archive gained six lines and lost none", len(added) == 6 and not removed, (len(added), len(removed)))
jrow = [line for line in archive if line.startswith("| 2026-12-15, 03:04 đến 03:32 | AD-54 |")]
check("journal row of this run", len(jrow) == 1 and jrow[0].count(" | ") == 5 and f"`{CODE}`" in jrow[0] and "1234 thu thập, 759 đạt, 475 bỏ qua" in jrow[0])
dec = [line for line in archive if line.startswith("| 15/12/2026 | Thứ tự sự kiện trong lịch sử duyệt")]
check("decision row with six cells", len(dec) == 1 and dec[0].rstrip().endswith("|") and dec[0].count(" | ") == 5, [line[:100] for line in dec])
check("three measure rows", sum(1 for line in added if line.startswith("| Bộ mặc định trên SQLite")) == 2 and sum(1 for line in added if line.startswith("| Phép thử hồi quy `tests/test_review_lifecycle.py::test_history")) == 1)
newl = [line for line in lessons if line and line not in oldl]
check("one new lesson, number 151", len(newl) == 1 and newl[0].startswith("151. ") and newl[0].endswith("Lượt 103."), [line[:80] for line in newl])
check("no lesson lost", not [line for line in oldl if line and line not in lessons])

# the logs behind the numbers
after = (W / "logs" / "AD-54a-default.log").read_text(encoding="utf-8", errors="replace")
check("after-suite verdict in its log", "759 passed, 475 skipped, 43 subtests passed in 637.70s" in after and "pytest exit=0" in after and f"tree {CODE} uncommitted=0" in after)
before_log = (W / "logs" / "AD-54a-default-before.log").read_text(encoding="utf-8", errors="replace")
check("before-suite verdict in its log", "758 passed, 474 skipped, 43 subtests passed in 666.94s" in before_log and "pytest exit=0" in before_log)
lab = (W / "logs" / "AD-54a-lab-1.log").read_text(encoding="utf-8", errors="replace")
check("lab verdict in its log", "17 passed in 95.90s" in lab)
red = (W / "logs" / "AD-54a-regression-red.log").read_text(encoding="utf-8", errors="replace")
green = (W / "logs" / "AD-54a-regression-green.log").read_text(encoding="utf-8", errors="replace")
check("red then green in the logs", "1 failed" in red and "('approved', '') != ('comment', 'first')" in red and "1 passed, 1 skipped" in green)
src = (repo / "tests" / "test_review_lifecycle.py").read_text(encoding="utf-8")
check("the regression test is in the committed file", src.count("def test_history_keeps_the_order_of_events_that_share_one_clock_tick(") == 1)
delivery = git("show", f"{CODE}:app/delivery.py")
check("the fix is in the committed module", delivery.count("def next_entry_stamp(db, review):") == 1 and "pg_advisory_xact_lock(hashtextextended(:review,54054))" in delivery
      and "created_at=next_entry_stamp(db, review)))" in delivery)

# the token of this run is in none of the documents and evidence files
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-54a-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)
texts = [git("show", f"HEAD:{doc}") for doc in DOCS] + [p.read_text(encoding="utf-8", errors="replace") for p in sorted((W / "evidence" / "AD-54").iterdir()) if p.is_file()]
check("token in none of the documents and evidence files", not any(secret in t for t in texts), len(texts))

print(f"RESULT: spotcheck-103: {len(ok)} ok, {len(bad)} failed" + ("" if not bad else " -> " + "; ".join(bad)))
