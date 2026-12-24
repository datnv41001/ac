"""Run 88, read-only: spot check committed records (AD-57 part-one code on 7ec5e98) against closing-facts-88.json, labels-88.txt, Git, backup and logs.
Usage: r88_spotcheck.py <repo> <W>"""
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
FACTS = json.loads((EVIDENCE / "closing-facts-88.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-88.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
CDAY, CODE, PREV, F = FACTS["day"], FACTS["code"], FACTS["prev"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")

check("facts file: run 88, item AD-57, code 7ec5e98, 0 model calls, 6/7 mutations killed",
      F["run"] == 88 and F["item"] == "AD-57" and CODE == "7ec5e98" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and F["mutations"] == 7 and F["mutations_killed"] == 6)
check("counters increment total/progressed/no-lock/since-8/since-32",
      CA == [88, 87, 1, 15, 6, 22] and CB == [87, 86, 1, 12, 5, 21], (CA, CB))
check("review-10 caps obeyed on AD-57 sheet (<=700 field 10, <=500 field 11)",
      F["grown"]["10"] <= 700 and F["grown"]["11"] <= 500, F["grown"])
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit above item commit 7ec5e98 above d7cc59b on clean main",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-3", "--format=%h").split() == [head, CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger and archive only",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"])
check("item commit touches exact 10 files", sorted(git("show", "--name-only", "--format=", CODE).split()) == F["files"])

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 88, AD-57, 7ec5e98, 1182/734/448, 6/7 mutations, 15th paused run",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-57` (IN_PROGRESS), không gọi mô hình.")
      and f"`{CODE}`" in prev_row and "1182 thu thập, 734 đạt, 448 bỏ qua" in prev_row and "6/7 đột biến" in prev_row and "lượt thứ mười lăm liên tiếp" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("«Lab» reports support desk level 2 and quotes level 4",
      "dòng support desk ở mức 2, dòng báo giá và hợp đồng ở mức 4" in row(LEDGER, "| Lab |"))
check("«Fingerprint runtime» leads with 96f3d6353682 and 205 fingerprints",
      "fingerprint mới nhất `96f3d6353682`" in row(LEDGER, "| Fingerprint runtime |") and "205 fingerprint trong tệp khóa;" in row(LEDGER, "| Fingerprint runtime |"))
check("«Sàn test» and «Kiểm thử» report 1182/734/448 on 7ec5e98",
      f"trên cây sạch `{CODE}`" in row(LEDGER, "| Sàn test |") and "1182 phép thử thu thập, 734 đạt, 448 bỏ qua, 0 lỗi, 0 xfail (" in row(LEDGER, "| Sàn test |")
      and "Mặc định 1182 phép thử trên SQLite: 734 đạt, 448 bỏ qua, 0 lỗi, 0 xfail (" in row(LEDGER, "| Kiểm thử |"))
check("«Lịch» reports 15 consecutive paused runs (74..88) and 88/87",
      "ở đầu mười lăm lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87 và 88 liên tiếp" in row(LEDGER, "| Lịch |")
      and "Tám mươi tám lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi bảy lượt có tiến triển" in row(LEDGER, "| Lịch |"))
check("section 10 byte-identical to HEAD~1",
      LEDGER[LEDGER.index("## 10. Việc thuộc chủ dự án"):LEDGER.index("## 11. Rủi ro và blocker")] == OLD_LEDGER[OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"):OLD_LEDGER.index("## 11. Rủi ro và blocker")])
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of run 87", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-57 |") and A[t + 3].startswith("| 2026-12-14, 04:29 đến 04:35 | AD-57 |"))
d_idx = A.index("## D. Số đo nền và fingerprint runtime")
e_idx = A.index("## E. Phiếu của hạng mục đã đóng")
check("2 new measurement rows in part D, part E onward unchanged, archive +3 lines",
      len(A) == len(OLD_ARCHIVE.split("\n")) + 3
      and A[e_idx:] == OLD_ARCHIVE.split("\n")[OLD_ARCHIVE.split("\n").index("## E. Phiếu của hạng mục đã đóng"):]
      and sum(1 for line in A[d_idx:e_idx] if CODE in line) == 2)
scan = log("AD-57b-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-57b-run-begin.out']" in scan)
release = log("AD-57b-release.log")
check("release log clean and no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-88.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 22" in guard and "protected ledger sections identical to HEAD: 6" in guard and "archive numstat: 0 removed, 3 added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-57b-shape.log")
check("shape check: 2 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 2 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
