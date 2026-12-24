"""Run 76, read-only: the records read back from the committed files and compared with the facts (closing-facts-76.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count.
Usage: r76_spotcheck.py <repo> <W>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def check(name, condition, detail=""):
    results.append((name, bool(condition)))
    print(f"{'ok' if condition else 'FAILED'} | {name}" + (f" | {detail}" if not condition and detail else ""))


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


FACTS = json.loads((W / "evidence" / "AD-56" / "closing-facts-76.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in log("AD-56a-labels.txt").split("\n") if "=" in line)
DMY = f"{LABELS['DAY'][8:10]}/{LABELS['DAY'][5:7]}/{LABELS['DAY'][:4]}"
AT, STARTED, RELEASE = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
N, I, INV, CALLS = FACTS["review"], FACTS["items"], FACTS["inventory"], FACTS["calls"]["calls"]
check("facts file: run 76, counters after [76, 75, 1, 12, 2, 10], items 62 / DONE 20 with one in progress, six decisions, three sources, 23 sheet lines, no model call, no code commit",
      FACTS["run"] == 76 and FACTS["counters_after"] == [76, 75, 1, 12, 2, 10] and I["total"] == 62 and I["done"] == 20 and I["tally"]["IN_PROGRESS"] == 1
      and FACTS["decisions"] == 6 and FACTS["sources"] == 3 and FACTS["sheet_lines"] == 23 and CALLS["used"] == 0 and FACTS["code"] is None, (FACTS["run"], FACTS["counters_after"]))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is the records commit, branch main, tree clean", head == "c0a29bb" and git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip(), head)
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(head))
last = git("log", "-2", "--format=%h").split()
check("two newest commits: the records of run 76, then the records of run 75", last == ["c0a29bb", FACTS["prev"]], last)
check("the records commit touches the ledger, the archive and the lessons only",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
num = {parts[2]: parts[0] + "\t" + parts[1] for parts in (line.split("\t") for line in git("diff", "--numstat", "HEAD~1", "HEAD").strip().split("\n"))}
check("numstat: ledger +37 / -12, archive +10 / -0, lessons +1 / -0",
      num.get("docs/AMC-AUTO-DEV-LEDGER.md") == "37\t12" and num.get("docs/AMC-AUTO-DEV-ARCHIVE.md") == "10\t0" and num.get("docs/AMC-AUTO-DEV-LESSONS.md") == "1\t0", num)
# --- the ledger ---
row = next(line for line in L if line.startswith("| Lượt trước |"))
check("«Lượt trước»: day, start, end, the item in progress, no model call",
      row.startswith(f"| Lượt trước | Lượt định kỳ {LABELS['DAY']}, {STARTED} đến {AT}: `AD-56` (IN_PROGRESS), không gọi mô hình. Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã"), row[:150])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), FACTS["counters_after"]):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("items row: 62 items, DONE 20, OPEN 38, IN_PROGRESS 1, BLOCKED 3", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 20, OPEN 38, IN_PROGRESS 1, BLOCKED 3 (" in LEDGER)
progress = re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
check("exactly one item row is IN_PROGRESS and it is AD-56", progress == ["AD-56"], progress)
r56 = next(line for line in L if line.startswith("| AD-56 |"))
check("section 7: the AD-56 row tells where the sheet is and when it was opened",
      r56.endswith(f"Mở bằng phiếu 15 trường ở mục 8 ở lượt 76 ({AT} ngày {DMY}), trước khi viết mã; quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |"), r56[-170:])
h = [n for n, line in enumerate(L) if line.startswith("### AD-56 · ")]
check("the sheet of AD-56 is in section 8, after the sheet of AD-35, with fifteen numbered fields and the opening time of this run",
      len(h) == 1 and L[h[0] - 2].startswith("| 15. Stop, rollback, handoff |") and L[h[0] + 2] == f"Phiếu mở lúc {AT} ngày {DMY}, trước khi viết mã. Khóa lượt lấy với mã `AD-56`."
      and L[h[0] + 6] == "| Trường | Nội dung |" and [int(re.match(r"^\| (\d+)\. ", line).group(1)) for line in L[h[0] + 8:h[0] + 23]] == list(range(1, 16))
      and L[h[0] + 24].startswith("## 9. Milestone hiện tại và tiêu chí") and L.index("## 8. Phiếu hạng mục đang làm") < h[0] and next(n for n, line in enumerate(L) if line.startswith("### AD-35 ")) < h[0])
check("every sheet row keeps its two cells and its closing pipe", all(line.count(" | ") == 1 and line.endswith(" |") for line in L[h[0] + 8:h[0] + 23]))
risk = [n for n, line in enumerate(L) if line.startswith(f"| Bộ nhận webhook ở sandbox (AD-56, mở ở lượt {AT} ngày {DMY})")]
t06 = next(n for n, line in enumerate(L) if line.startswith("| T-06 · Trong bốn module chưa có phép thử cho thân phản hồi lỗi"))
check("one new risk row right after T-06, four cells, pointing at the owner's row of section 10",
      len(risk) == 1 and risk[0] == t06 + 1 and L[risk[0]].count(" | ") == 3 and L[risk[0]].endswith("|") and "Triển khai production: KMS, TLS, sao lưu, giám sát" in L[risk[0]], (risk, t06))
check("section 10 still holds the production KMS row and was not changed", any(line.startswith("| Triển khai production: KMS, TLS, sao lưu, giám sát |") for line in L)
      and LEDGER[LEDGER.index("## 10. Việc thuộc chủ dự án"):LEDGER.index("## 11. Rủi ro và blocker")] == OLD_LEDGER[OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"):OLD_LEDGER.index("## 11. Rủi ro và blocker")])
hm = next(line for line in L if line.startswith("| Hạng mục đang làm |"))
check("«Hạng mục đang làm»: AD-56 in progress since this run, next run writes the code",
      hm.startswith(f"| Hạng mục đang làm | `AD-56` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DMY}") and "lượt 77 lấy khóa bằng mã `AD-56` và viết mã theo phiếu" in hm)
cp = next(line for line in L if line.startswith("**Checkpoint cho lượt kế"))
check("checkpoint: written in this run, run 77 takes the lock with AD-56 and writes the code, names r76.py once, keeps its last clause",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DMY}).** Việc ưu tiên: lượt 77 lấy khóa bằng mã `AD-56` và viết mã theo phiếu ở mục 8")
      and cp.count("$W/tmp/r76.py") == 1 and "(mã, migration, phép thử, tài liệu module) commit riêng trước guard" in cp
      and cp.endswith("nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
lich = next(line for line in L if line.startswith("| Lịch |"))
check("«Lịch»: the schedule still reported paused in runs 74, 75 and 76; the tenth review at the head of run 82",
      "`enabled` 0, trạng thái `paused`" in lich and "ở đầu ba lượt 74, 75 và 76 liên tiếp" in lich and "lần thứ 10 mở ở đầu lượt 82" in lich and "Bảy mươi sáu lượt định kỳ có khóa" in lich)
same = all(next(line for line in L if line.startswith(prefix)) == next(line for line in OLD_LEDGER.split("\n") if line.startswith(prefix)) for prefix in ("| Sàn test |", "| Kiểm thử |"))
check("«Sàn test» and «Kiểm thử» are the rows of run 75 (no code, so no new measurement)", same)
check("no file under app, migrations, tests or scripts names webhook after this run",
      not subprocess.run(["git", "-C", str(repo), "grep", "-l", "-i", "webhook", "--", "app", "migrations", "tests", "scripts"], capture_output=True).stdout.strip())
# --- the archive ---
j = [n for n, line in enumerate(A) if line.startswith(f"| 2026-12-13, {STARTED} đến {AT} | AD-56 |")]
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, the first data row of the run table", len(j) == 1 and j[0] == t + 2 and A[j[0]].count("|") == 7, (j, t))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
keys = ("`POST /api/webhooks/<provider>`", "Chữ ký của sự kiện", "Idempotency nghiêm ngặt", "cài đặt giao dịch riêng", "Bí mật ký của điểm nhận", "Sổ ghi hiệu ứng bốn loại")
check("six decision rows of this day on top of the decision table, newest first, six cells each",
      all(A[dt + 2 + n].startswith(f"| {DMY} | ") and key in A[dt + 2 + n] and A[dt + 2 + n].count(" | ") == 5 for n, key in enumerate(keys)) and not any(key in A[dt + 8] for key in keys), [A[dt + 2 + n][:40] for n in range(6)])
st = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |"))
skeys = ("Tuyến webhook, chữ ký, idempotency", "Kiểm kê webhook trong repo", "Cách cho phép ghi không qua người dùng")
check("three source rows of this day on top of the source table", all(A[st + 2 + n].startswith(f"| {DMY} | ") and key in A[st + 2 + n] for n, key in enumerate(skeys)) and not any(key in A[st + 5] for key in skeys))
check("archive part G is not changed: G-10 is the last proposal", any(line.startswith("| G-10 |") for line in A) and not any(line.startswith("| G-11 |") for line in A))
# --- the lessons ---
numbers = [int(m.group(1)) for line in LESSONS.split("\n") for m in [re.match(r"^(\d+)\. ", line)] if m]
check("lessons: 125 numbered lessons, the new one is 125 and says what to read before a proposal", max(numbers) == 125 and len(numbers) == 125
      and "125. Trước khi lập đề xuất G-n cho một câu hỏi của chủ dự án, đọc đủ bảng mục 10 của sổ" in LESSONS and ". Lượt 76." in LESSONS)
# --- the logs ---
scan = log("AD-56a-token-scan.log")
check("token scan clean; the token lives in one log only", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-56a-run-begin.out']" in scan)
release = log("AD-56a-release.log")
check("release log: HEAD equals the backup, released with run-end, no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "trùng khít: yes" in release and "cây sạch sau commit ghi sổ: yes" in release)
pre = log("AD-56a-prelock.log")
check("pre-lock checks: prompt identical to its copy, schedule reported paused", pre.count("IDENTICAL") == 1 and "enabled: 0 | status: paused" in pre and "branch main head e7d32d0 dirty=0" in pre)
check("no model call in this run", CALLS == {"before": 0, "after": 0, "used": 0} and f"model calls after: {CALLS['after']}" in log("AD-56a-model-after.txt"))
guard = log("AD-56a-guard.log")
check("guard: protected sections identical to HEAD, counters and items", "counters [76, 75, 1, 12, 2, 10] | items 62 | DONE 20" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "archive numstat: 0 removed, 10 added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-56a-shape.log")
check("shape check: no unterminated row in the three files; the new archive row has six cells",
      shape.count("unterminated': 0") == 6 and "new A row cells: 6" in shape and re.findall(r"'placeholders': (\d+)", shape)[0::2] == re.findall(r"'placeholders': (\d+)", shape)[1::2])
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
