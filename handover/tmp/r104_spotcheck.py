"""Run 104, read-only: spot check the committed records of this run against HEAD~1, the logs and the lock file. The sheet moved to
archive part E is compared field by field with the sheet of HEAD~1 (nine fields identical, six grown by a suffix); the floor row of
HEAD equals HEAD~1 with its pointer changed and nothing else. Prints every failed check with the facts behind it; never prints the
run token. Usage: r104_spotcheck.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DOCS = ["docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
PREV, CODE = "2b99a1a", "6dac3ab"
GROWN = {"5", "6", "10", "11", "14", "15"}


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
check("HEAD~1 is the records commit of run 103", git("rev-parse", "--short", "HEAD~1").strip() == PREV)
check("HEAD subject", git("log", "-1", "--format=%s").startswith("AD-54b (lượt 104)"), git("log", "-1", "--format=%s")[:80])
files = sorted(git("show", "--name-only", "--format=", "HEAD").split())
check("the records commit holds the three documents only", files == sorted(DOCS), files)
check("tree clean", git("status", "--short").strip() == "", git("status", "--short")[:200])
check("the code did not change between the item commit and HEAD", git("diff", "--stat", CODE, "HEAD", "--", "app", "tests", "migrations").strip() == "")

ledger, old = show("HEAD", DOCS[0]), show("HEAD~1", DOCS[0])
archive, olda = show("HEAD", DOCS[1]), show("HEAD~1", DOCS[1])
lessons, oldl = show("HEAD", DOCS[2]), show("HEAD~1", DOCS[2])

# the sheet left section 8 and sits in archive part E
check("no AD-54 heading in the ledger", not any(line.startswith("### AD-54 · ") for line in ledger))
check("no field row naming AD-54 in the ledger", not any(re.match(r"^\| 1\. Task ID \| AD-54\.", line) for line in ledger))
start = old.index(row(old, "### AD-54 · "))
end = next(i for i in range(start + 1, len(old)) if old[i].startswith(("### ", "## ")))
oldsheet = [line for line in old[start:end]]
while oldsheet and oldsheet[-1] == "":
    oldsheet.pop()
oldfields = {re.match(r"^\| (\d+)\. ", line).group(1): line for line in oldsheet if re.match(r"^\| \d+\. ", line)}
h = archive.index(row(archive, "### AD-54 · "))
e_idx = next(i for i, line in enumerate(archive) if line.startswith("## E. Phiếu của hạng mục đã đóng"))
f_idx = next(i for i, line in enumerate(archive) if line.startswith("## F. Kiểm chứng lịch tự động"))
check("the sheet of AD-54 is in archive part E", e_idx < h < f_idx)
block = archive[h:f_idx]
while block and block[-1] == "":
    block.pop()
newfields = {re.match(r"^\| (\d+)\. ", line).group(1): line for line in block if re.match(r"^\| \d+\. ", line)}
check("15 fields in the archive block and 15 in the old sheet", sorted(newfields, key=int) == [str(n) for n in range(1, 16)] == sorted(oldfields, key=int))
for n in sorted(oldfields, key=int):
    if n in GROWN:
        base = oldfields[n].rstrip()[:-1].rstrip()
        check(f"field {n} grew by a suffix", newfields[n].startswith(base + " ") and newfields[n].endswith(" |") and len(newfields[n]) > len(oldfields[n]), newfields[n][:120])
    else:
        check(f"field {n} identical", newfields[n] == oldfields[n])
check("the two paragraphs and the heading of the sheet are carried unchanged", block[0] == oldsheet[0] and block[4] == oldsheet[2] and block[6] == oldsheet[4] and block[7] == "")
check("the closing paragraph, the table and the two texts of the closing", block[2].startswith("Đóng ở lượt định kỳ ") and "Mức đạt: L3 trong lab" in block[2] and "không phải nghiệm thu nghiệp vụ L4" in block[2]
      and block[8:10] == ["| Trường | Nội dung |", "|---|---|"] and block[25] == "" and block[26].startswith("**Kết quả.** Đóng ở mức L3 trong lab") and block[27] == ""
      and block[28].startswith("**Thách thức dành cho người phản biện.** ") and len(block) == 29, (len(block), block[25][:60], block[26][:60], block[28][:60]))
check("field 10 within 700 characters of growth and field 11 within 500", len(newfields["10"]) - len(oldfields["10"]) <= 700 and len(newfields["11"]) - len(oldfields["11"]) <= 500,
      (len(newfields["10"]) - len(oldfields["10"]), len(newfields["11"]) - len(oldfields["11"])))
check("before part E the archive gained exactly the journal row, the decision row and two measure rows", len([line for line in archive[:e_idx] if line and line not in olda]) == 4, len([line for line in archive[:e_idx] if line and line not in olda]))
added = [line for line in archive if line and line not in olda]
removed = [line for line in olda if line and line not in archive]
check("archive gained 25 new lines and lost none", len(added) == 25 and not removed, (len(added), len(removed)))
check("journal row of this run with six cells", sum(1 for line in added if line.startswith("| 2026-12-15, 04:02 đến ") and " | AD-54 | " in line and line.count(" | ") == 5) == 1)
check("one decision row of this run", sum(1 for line in added if line.startswith("| 15/12/2026 | Đóng `AD-54` ở mức L3")) == 1)
check("two measure rows", sum(1 for line in added if line.startswith(f"| Đóng AD-54: `tests/test_review_lifecycle.py`") or line.startswith(f"| Bộ mặc định của lượt 103 trên SQLite, cây sạch `{CODE}`")) == 2)
newl = [line for line in lessons if line and line not in oldl]
check("one new lesson, number 152", len(newl) == 1 and newl[0].startswith("152. ") and newl[0].endswith("Lượt 104."), [line[:80] for line in newl])
check("no lesson lost", not [line for line in oldl if line and line not in lessons])

# the ledger rows
check("section 7 row of AD-54 is DONE", row(ledger, "| AD-54 | 2 ·").endswith("phiếu và thách thức phản biện ở lưu trữ phần E | DONE |"), row(ledger, "| AD-54 | 2 ·")[-160:])
r54_old = row(old, "| AD-54 | 2 ·")
check("section 7 row changed only at its end", row(ledger, "| AD-54 | 2 ·")[:600] == r54_old[:600])
check("dashboard row", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" == row(ledger, "| Hạng mục của vòng tự động |"),
      row(ledger, "| Hạng mục của vòng tự động |"))
items = [r for r in ledger if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in items:
    status = r.rstrip().split("|")[-2].strip()
    tally[status] = tally.get(status, 0) + 1
check("section 7 tally DONE 24, OPEN 34, IN_PROGRESS 1, BLOCKED-OWNER 3 of 62", (len(items), tally.get("DONE"), tally.get("OPEN"), tally.get("IN_PROGRESS"), tally.get("BLOCKED-OWNER")) == (62, 24, 34, 1, 3), tally)
check("counters rows", row(ledger, "| Lượt đã lấy khóa, tính dồn |").startswith("| Lượt đã lấy khóa, tính dồn | 104 |") and row(ledger, "| Trong đó có tiến triển |").startswith("| Trong đó có tiến triển | 102 |")
      and "| 2 |" in row(ledger, "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |") and row(ledger, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[2].strip() == "5"
      and row(ledger, "| Lượt có tiến triển từ lần rà 32 gần nhất |").split("|")[2].strip() == "5")
nolock = int(row(ledger, "| Lượt BUSY hoặc BLOCKED: không có khóa |").split("|")[2].strip())
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
check("runs without a lock equal the tally lines", nolock == len(tally_lines) == int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip()), (nolock, len(tally_lines)))
lich = row(ledger, "| Lịch |")
check("Lịch names runs 103 and 104 and the release of 103", "ở đầu lượt 103 và lượt 104 (lượt 104 mở lúc 04:02, 28 phút sau khi lượt 103 nhả khóa lúc 03:33:58), lượt thứ mười sáu liên tiếp" in lich, lich[-700:])
check("Lịch counts 104 locked runs and 102 with progress", "Một trăm bốn lượt định kỳ có khóa tính đến lượt này; trong đó một trăm hai lượt có tiến triển" in lich)
prev = row(ledger, "| Lượt trước |")
check("Lượt trước", re.match(r"^\| Lượt trước \| Lượt định kỳ 2026-12-15, 04:02 đến \d\d:\d\d: `AD-54` \(DONE\), không gọi mô hình\. Đóng hạng mục ở mức L3 trong lab", prev) is not None, prev[:140])
cp = row(ledger, "**Checkpoint cho lượt kế")
check("checkpoint opens with the write time and run 105", re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày 15/12/2026\)\.\*\* Việc ưu tiên: lượt 105 lấy khóa bằng mã `AD-60` \(", cp) is not None, cp[:170])
check("checkpoint no longer plans run 104", "lượt 104 lấy khóa bằng mã `AD-54`" not in cp and "Bắt đầu bằng: phiếu `AD-60` ở mục 8," in cp and "`automation_check.py` ở đầu lượt 105" in cp)
check("checkpoint keeps the next review and the next 32-run review", "ở đầu lượt 107" in cp and "ở đầu lượt 131" in cp)
check("Hạng mục đang làm and Việc kế", "đóng ở mức L3 trong lab ở lượt 104" in row(ledger, "| Hạng mục đang làm |") and row(ledger, "| Hạng mục đang làm |").count("Việc kế: lượt 105 lấy khóa bằng mã `AD-60` và dựng giao diện phần bốn") == 1
      and row(ledger, "| Việc kế |").count("Việc kế: lượt 105 lấy khóa bằng mã `AD-60` và dựng giao diện phần bốn") == 1 and "lượt 104 lấy khóa bằng mã `AD-54`" not in row(ledger, "| Việc kế |"))
check("Kế tiếp ends with the entry of run 104", row(ledger, "| Kế tiếp |").rstrip().endswith("bộ mặc định không chạy lại vì mã không đổi) |"))
fl, ofl = row(ledger, "| Sàn test |"), row(old, "| Sàn test |")
check("floor row: only the pointer changed", fl == ofl.replace("Lý do ghi ở trường 11 của phiếu AD-54 ở mục 8.", "Lý do ghi ở trường 11 của phiếu AD-54, nay ở lưu trữ phần E."), (len(ofl), len(fl)))
kt = row(ledger, "| Kiểm thử |")
check("Kiểm thử opens with the floor and points to part E for AD-54", kt.startswith("| Kiểm thử | Mặc định 1234 phép thử trên SQLite: 759 đạt, 475 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt 03:31 ngày 15/12/2026, cây `6dac3ab`")
      and "trường 11 của phiếu AD-60 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-54, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E" in kt)
check("risk row says closed", "Đã xử lý ở lượt 103 (`6dac3ab`), hạng mục đóng ở mức L3 trong lab ở lượt 104:" in row(ledger, "| Trên máy có đồng hồ thô (15,6 ms một bước"))
fpr_old, fpr = row(old, "| Fingerprint runtime |"), row(ledger, "| Fingerprint runtime |")
check("Fingerprint runtime row unchanged", fpr == fpr_old)
# the two stale wordings the full read found
h15_old = [line for line in old if line.startswith("| 15. Stop, rollback, handoff | Dừng khi sắp quá hai giờ")]
h15_new = [line for line in ledger if line.startswith("| 15. Stop, rollback, handoff | Dừng khi sắp quá hai giờ")]
check("field 15 of the AD-60 sheet changed only the run number of the page of part four", len(h15_old) == len(h15_new) == 1 and h15_new[0] == h15_old[0].replace(
    "rồi lượt 104 lấy khóa bằng mã `AD-60` và dựng giao diện phần bốn", "rồi lượt 105 lấy khóa bằng mã `AD-60` và dựng giao diện phần bốn"), [len(h15_old), len(h15_new)])
hd = row(ledger, "| Hạng mục đang làm |")
check("the three page parts carry their own hours", "giao diện phần một (ứng viên) ở `152d649` từ lượt 22:52 ngày 14/12/2026, phần hai (bản thảo) ở `1843293` từ lượt 23:31 ngày 14/12/2026, phần ba (hồ sơ thỏa thuận) ở `68762f4` từ lượt 02:43 ngày 15/12/2026" in hd, hd[hd.index("giao diện phần một"):hd.index("giao diện phần một") + 260])

# the logs behind the numbers
sqlite = (W / "logs" / "AD-54b-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
lab = (W / "logs" / "AD-54b-lab-1.log").read_text(encoding="utf-8", errors="replace")
check("SQLite and lab verdicts in their logs", "7 passed, 10 skipped in 20.15s" in sqlite and "pytest exit=0" in sqlite and "17 passed in 68.17s" in lab and "pytest exit=0" in lab
      and f"tree {PREV} uncommitted=0" in sqlite.split("\n")[0] and f"tree {PREV} uncommitted=0" in lab.split("\n")[0])
cross = (W / "evidence" / "AD-54" / "crosscheck-104.txt").read_text(encoding="utf-8")
check("cross-check 15/15", "RESULT: CROSSCHECK 15/15" in cross and "FAILED" not in cross)
facts = json.loads((W / "evidence" / "AD-54" / "closing-facts-104.json").read_text(encoding="utf-8"))
check("closing facts: floor, counters, code", facts["floor"] == [1234, 759, 475, 43] and facts["counters_after"][:3] == [104, 102, 2] and facts["counters_after"][3] == nolock and facts["code"] == CODE and facts["calls"]["calls"]["used"] == 0)

# the token of this run is in none of the documents and evidence files
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-54b-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)
texts = [git("show", f"HEAD:{doc}") for doc in DOCS] + [p.read_text(encoding="utf-8", errors="replace") for p in sorted((W / "evidence" / "AD-54").iterdir()) if p.is_file()]
check("token in none of the documents and evidence files", not any(secret in t for t in texts), len(texts))
print(f"head {head}; write time of the records {re.search(r'ghi lúc (\d\d:\d\d)', cp).group(1)}; nolock {nolock}")
print(f"RESULT: spotcheck-104: {len(ok)} ok, {len(bad)} failed" + ("" if not bad else " -> " + "; ".join(bad)))
