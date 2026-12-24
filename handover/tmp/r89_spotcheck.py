"""Run 89, read-only: spot check committed records (AD-57 part-two feature flags on 5058d5b) against closing-facts-89.json, labels-89.txt, Git, backup and logs.
Usage: r89_spotcheck.py <repo> <W>"""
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
FACTS = json.loads((EVIDENCE / "closing-facts-89.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-89.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
CODE, PREV, F = FACTS["code"], FACTS["prev"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
A = ARCHIVE.split("\n")

check("facts file: run 89, item AD-57, code 5058d5b, 0 model calls, 4/4 mutations killed",
      F["run"] == 89 and F["item"] == "AD-57" and CODE == "5058d5b" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and F["mutations"] == 4)
check("counters increment total/progressed/since-8/since-32",
      CA == [89, 88, 1, 15, 7, 23] and CB == [88, 87, 1, 15, 6, 22], (CA, CB))
check("review-10 caps obeyed on AD-57 sheet (<=700 field 10, <=500 field 11)",
      F["grown"]["10"] <= 700 and F["grown"]["11"] <= 500, F["grown"])
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit above item commit 5058d5b above 38f7ff7 on clean main",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-3", "--format=%h").split() == [head, CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger and archive only",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"])
check("item commit touches exact 10 files", sorted(git("show", "--name-only", "--format=", CODE).split()) == F["files"])

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 89, AD-57, 5058d5b, 1189/737/452/43, 4/4 mutations, enabled 1 active",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-57` (IN_PROGRESS), không gọi mô hình.")
      and f"`{CODE}`" in prev_row and "1189 thu thập, 737 đạt, 452 bỏ qua, 0 lỗi, 43 subtest đạt" in prev_row
      and "4/4 đột biến" in prev_row and "`enabled` 1, `active`" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("«Lab» reports support desk level 3 and quotes level 4",
      "dòng support desk ở mức 3, dòng báo giá và hợp đồng ở mức 4" in row(LEDGER, "| Lab |"))
check("«Fingerprint runtime» leads with 9e5565ce9e6b and 206 fingerprints",
      "fingerprint mới nhất `9e5565ce9e6b`" in row(LEDGER, "| Fingerprint runtime |") and "206 fingerprint trong tệp khóa;" in row(LEDGER, "| Fingerprint runtime |"))
check("«Sàn test» and «Kiểm thử» report 1189/737/452/43 on 5058d5b",
      f"trên cây `{CODE}`" in row(LEDGER, "| Sàn test |") and "1189 phép thử thu thập, 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in row(LEDGER, "| Sàn test |")
      and "Mặc định 1189 phép thử trên SQLite: 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in row(LEDGER, "| Kiểm thử |"))
check("«Lịch» reports enabled 1 active and 89/88",
      "`enabled` 1, trạng thái `active` ở đầu lượt 89" in row(LEDGER, "| Lịch |")
      and "Tám mươi chín lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi tám lượt có tiến triển" in row(LEDGER, "| Lịch |"))
check("section 10 byte-identical to HEAD~1",
      LEDGER[LEDGER.index("## 10. Việc thuộc chủ dự án"):LEDGER.index("## 11. Rủi ro và blocker")] == OLD_LEDGER[OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"):OLD_LEDGER.index("## 11. Rủi ro và blocker")])
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of run 88", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-57 |") and A[t + 3].startswith("| 2026-12-14, 04:40 đến 05:04 | AD-57 |"))
d_idx = A.index("## D. Số đo nền và fingerprint runtime")
e_idx = A.index("## E. Phiếu của hạng mục đã đóng")
check("2 new measurement rows in part D, part E onward unchanged, archive +3 lines",
      len(A) == len(OLD_ARCHIVE.split("\n")) + 3
      and A[e_idx:] == OLD_ARCHIVE.split("\n")[OLD_ARCHIVE.split("\n").index("## E. Phiếu của hạng mục đã đóng"):]
      and sum(1 for line in A[d_idx:e_idx] if CODE in line) == 2)
scan = log("AD-57c-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-57c-run-begin.out']" in scan)
release = log("AD-57c-release.log")
check("release log clean and no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-89.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 22" in guard and "protected ledger sections identical to HEAD: 6" in guard and "archive numstat: 0 removed, 3 added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-57c-shape.log")
check("shape check: 2 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 2 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
