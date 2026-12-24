"""Run 87, read-only: spot check committed records (opening AD-57 by sheet before code) against closing-facts-87.json, labels-87.txt, Git, backup and logs.
Usage: r87_spotcheck.py <repo> <W>"""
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


def row(text, prefix):
    found = [line for line in text.split("\n") if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


EVIDENCE = W / "evidence" / "AD-57"
FACTS = json.loads((EVIDENCE / "closing-facts-87.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-87.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
CDAY, PREV, F = FACTS["day"], FACTS["prev"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")

check("facts file: run 87, item AD-57, 0 model calls, 5 decisions, 3 sources",
      F["run"] == 87 and F["item"] == "AD-57" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and F["decisions"] == 5 and F["sources"] == 3)
check("counters increment total/progressed/since-8/since-32",
      CA == [87, 86, 1, 12, 5, 21] and CB == [86, 85, 1, 12, 4, 20], (CA, CB))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit on main directly above b54fc51 (no code commit)",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip() and git("log", "-2", "--format=%h").split() == [head, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
FILES = ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"]
check("records commit touches ledger and archive only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == FILES)

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 87, AD-57, 5 decisions, 3 sources, 14th paused run",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-57` (IN_PROGRESS), không gọi mô hình.")
      and "5 quyết định thiết kế ở lưu trữ phần B và 3 nguồn ở phần C." in prev_row and "lượt thứ mười bốn liên tiếp" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
h = next((n for n, line in enumerate(L) if line.startswith("### AD-57 · ")), -1)
check("AD-57 15-field sheet sits in ledger section 8 right before ## 9",
      h > 0 and L[h + 24].startswith("## 9. Milestone hiện tại")
      and [line[2:line.index(".")].strip() for line in L[h + 8:h + 23]] == [str(n) for n in range(1, 16)])
check("section 7 marks AD-57 IN_PROGRESS and section 12 reports DONE 22, OPEN 36, IN_PROGRESS 1",
      row(LEDGER, "| AD-57 |").endswith("| IN_PROGRESS |")
      and "DONE 22, OPEN 36, IN_PROGRESS 1, BLOCKED 3" in row(LEDGER, "| Hạng mục của vòng tự động |"))
check("«Lịch» reports 14 consecutive paused runs (74..87) and 87/86",
      "ở đầu mười bốn lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86 và 87 liên tiếp" in row(LEDGER, "| Lịch |")
      and "Tám mươi bảy lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi sáu lượt có tiến triển" in row(LEDGER, "| Lịch |"))
check("section 10 byte-identical to HEAD~1",
      LEDGER[LEDGER.index("## 10. Việc thuộc chủ dự án"):LEDGER.index("## 11. Rủi ro và blocker")] == OLD_LEDGER[OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"):OLD_LEDGER.index("## 11. Rủi ro và blocker")])
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of run 86", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-57 |") and A[t + 3].startswith("| 2026-12-14, 04:05 đến 04:25 | AD-58 |"))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do |"))
check("5 decisions sit on top of run 86 decision",
      A[dt + 2].startswith(f"| {CDAY} | Chia AD-57") and A[dt + 7].startswith("| 14/12/2026 | Đóng `AD-58` ở mức L3 trong lab"))
st = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Chủ đề | Nguồn |"))
check("3 sources sit on top of part C",
      A[st + 2].startswith(f"| {CDAY} | Chín phần của SAA-09") and A[st + 5].startswith("| 14/12/2026 | Chín phần của AGY-03"))
check("archive from part D onward unchanged; +9 lines",
      A[A.index("## D. Số đo nền và fingerprint runtime"):] == OLD_ARCHIVE.split("\n")[OLD_ARCHIVE.split("\n").index("## D. Số đo nền và fingerprint runtime"):]
      and len(A) == len(OLD_ARCHIVE.split("\n")) + 9)
scan = log("AD-57a-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-57a-run-begin.out']" in scan)
release = log("AD-57a-release.log")
check("release log clean and no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-87.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 22" in guard and "protected ledger sections identical to HEAD: 6" in guard and "archive numstat: 0 removed, 9 added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-57a-shape.log")
check("shape check: 2 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 2 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
