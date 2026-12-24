"""Run 85, read-only: spot check committed records against closing-facts-85.json, labels-85.txt, Git, backup and logs.
Usage: r85_spotcheck.py <repo> <W>"""
import json
import re
import subprocess
import sys
from datetime import datetime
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


EVIDENCE = W / "evidence" / "AD-58"
FACTS = json.loads((EVIDENCE / "closing-facts-85.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-85.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
CDAY, PREV, CODE, F = FACTS["day"], FACTS["prev"], FACTS["code"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
D = F["default"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")

check("facts file: run 85, 10 item files, fingerprint 203, floor 1171/729/442/43",
      F["run"] == 85 and F["item"] == "AD-58" and CODE == "2882088" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and len(F["files"]) == 10 and F["fingerprint_count"] == 203 and (COLLECTED, PASSED, SKIPPED, SUBTESTS) == (1171, 729, 442, 43))
check("counters increment total/progressed/since-8/since-32",
      CA == [85, 84, 1, 12, 3, 19] and CB == [84, 83, 1, 12, 2, 18], (CA, CB))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit on main above 2882088 above c212f7c",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip() and git("log", "-3", "--format=%h").split() == [head, CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
FILES = ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
check("records commit touches ledger, archive, lessons only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == FILES)
num = {parts[2]: (int(parts[0]), int(parts[1])) for parts in (line.split("\t") for line in git("diff", "--numstat", "HEAD~1", "HEAD").strip().split("\n"))}
check("numstat: ledger 22/22 (20 r85.py + 2 r85_sheet.py fields 6 & 8), archive +4/0, lessons +1/0",
      num[FILES[1]] == (22, 22) and num[FILES[0]] == (4, 0) and num[FILES[2]] == (1, 0), num)
check("item commit holds the 10 files and parent is c212f7c",
      sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(F["files"]) and git("rev-parse", "--short", f"{CODE}^").strip() == PREV)

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 85, 2882088, 1171/729/442, fingerprint e988ca1723de, 12th paused run",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-58` (IN_PROGRESS), không gọi mô hình. Mã phần hai (`{CODE}`)")
      and "1171 thu thập, 729 đạt, 442 bỏ qua" in prev_row and "e988ca1723de" in prev_row and "lượt thứ mười hai liên tiếp" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("«Lab» records quotes and contracts line at level 3", "dòng báo giá và hợp đồng ở mức 3" in row(LEDGER, "| Lab |"))
check("«Fingerprint runtime» records e988ca1723de (203 keys); append-1 <= migrate-1, append-2 <= migrate-2, append-3 <= lab-3",
      "fingerprint mới nhất `e988ca1723de`" in row(LEDGER, "| Fingerprint runtime |") and "203 fingerprint trong tệp khóa" in row(LEDGER, "| Fingerprint runtime |")
      and datetime.fromtimestamp((W / "logs" / "AD-58f-lock-append-1.log").stat().st_mtime) <= datetime.fromtimestamp((W / "logs" / "AD-58f-lab-migrate-1.log").stat().st_mtime)
      and datetime.fromtimestamp((W / "logs" / "AD-58f-lock-append-2.log").stat().st_mtime) <= datetime.fromtimestamp((W / "logs" / "AD-58f-lab-migrate-2.log").stat().st_mtime)
      and datetime.fromtimestamp((W / "logs" / "AD-58f-lock-append-3.log").stat().st_mtime) <= datetime.fromtimestamp((W / "logs" / "AD-58f-contracts-lab-3.log").stat().st_mtime))
h = next(n for n, line in enumerate(L) if line.startswith("### AD-58 · "))
fields = [line for line in L[h:h + 24] if re.match(r"^\| \d+\. ", line)]
old_fields = [line for line in OLD_LEDGER.split("\n")[next(n for n, line in enumerate(OLD_LEDGER.split("\n")) if line.startswith("### AD-58 · ")):][:24] if re.match(r"^\| \d+\. ", line)]
F9 = {line[2:line.index(".")].strip(): line for line in fields}
OF = {line[2:line.index(".")].strip(): line for line in old_fields}
check("eight fields unchanged; seven fields grew (6, 8, 9, 10, 11, 14, 15) within review-10 caps (<=700 / <=500 total vs HEAD~1)",
      all(F9[n] == OF[n] for n in ("1", "2", "3", "4", "5", "7", "12", "13"))
      and all(F9[n].startswith(OF[n][:-2].rstrip()) and len(F9[n]) > len(OF[n]) for n in ("6", "8", "9", "10", "11", "14", "15"))
      and F["grown"]["10"] <= 700 and F["grown"]["11"] <= 500, F["grown"])
check("«Lịch» reports 12 consecutive paused runs (74..85) and 85/84",
      "ở đầu mười hai lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84 và 85 liên tiếp" in row(LEDGER, "| Lịch |")
      and "Tám mươi lăm lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi bốn lượt có tiến triển" in row(LEDGER, "| Lịch |"))
san, old_san = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
TAIL = old_san[old_san.index("sửa lọc `sent_at` của AD-58"):]
check("«Sàn test» records 1171/729/442 (+6/+6) on 2882088 and preserves run-84 chain",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {CDAY} trên cây `{CODE}`")
      and "1171 phép thử thu thập, 729 đạt, 442 bỏ qua" in san and san.endswith(TAIL))
check("section 10 byte-identical to HEAD~1",
      LEDGER[LEDGER.index("## 10. Việc thuộc chủ dự án"):LEDGER.index("## 11. Rủi ro và blocker")] == OLD_LEDGER[OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"):OLD_LEDGER.index("## 11. Rủi ro và blocker")])
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of run 84", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-58 |") and A[t + 3].startswith("| 2026-12-14, 03:13 đến 03:26 | AD-58 |"))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do |"))
check("decision row sits on top of run 84 decision", A[dt + 2].startswith(f"| {CDAY} | Hợp đồng (`commercial_contracts`) lập từ một SOW đã ký") and A[dt + 3].startswith("| 14/12/2026 | Siết lọc hiển thị `sent_at IS NOT NULL`"))
mt = next(n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |"))
check("two measurements on top of part D", A[mt + 2].startswith(f"| Bộ mặc định trên SQLite, cây `{CODE}`") and A[mt + 3].startswith("| `tests/test_contracts.py` trên SQLite"))
check("archive from part F onward unchanged; +4 lines",
      A[A.index("## F. Kiểm chứng lịch tự động"):] == OLD_ARCHIVE.split("\n")[OLD_ARCHIVE.split("\n").index("## F. Kiểm chứng lịch tự động"):] and len(A) == len(OLD_ARCHIVE.split("\n")) + 4)
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
old_numbered = [line for line in git("show", f"HEAD~1:{FILES[2]}").replace("\r\n", "\n").split("\n") if re.match(r"^\d+\. ", line)]
check("lessons gains exactly 136 after 135 unchanged", len(numbered) == 136 and numbered[:135] == old_numbered and numbered[135].startswith("136. ") and numbered[135].endswith("Lượt 85."))
scan = log("AD-58f-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-58f-run-begin.out']" in scan)
release = log("AD-58f-release.log")
check("release log clean and no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-85.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 21" in guard and "protected ledger sections identical to HEAD: 6" in guard and "archive numstat: 0 removed, 4 added" in guard and "token and secret scan of the diff: clean" in guard)
check("run logs green",
      "1 error" in log("AD-58f-contracts-red-sqlite.log")
      and "columns too narrow: 0" in log("AD-58f-widths.log")
      and "1 passed" in log("AD-58f-inventory.log")
      and "6 passed, 6 skipped" in log("AD-58f-contracts-sqlite-5.log")
      and "12 passed" in log("AD-58f-contracts-lab-3.log")
      and "24 passed" in log("AD-58f-quotes-commercial-lab.log")
      and "RESULT: 4 of 4 mutations killed" in log("AD-58f-mutation-summary.log")
      and "All checks passed!" in log("AD-58f-ruff-1.log")
      and "RESULT: APPROVED" in log("AD-58f-lock-check-3.log")
      and "Migrations and releases are current." in log("AD-58f-lab-migrate-2.log")
      and log("AD-58f-default.log").split("\n")[0] == f"tree {CODE} uncommitted=1")
shape = log("AD-58f-shape.log")
check("shape check: 3 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
