"""Run 86, read-only: spot check committed records (closing AD-58 at L3 in lab) against closing-facts-86.json, labels-86.txt, Git, backup and logs.
Usage: r86_spotcheck.py <repo> <W>"""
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
FACTS = json.loads((EVIDENCE / "closing-facts-86.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-86.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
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

check("facts file: run 86, 17 item files, fingerprint 204, floor 1171/729/442/43",
      F["run"] == 86 and F["item"] == "AD-58" and CODE == "424b4f4" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and len(F["files"]) == 17 and F["fingerprint_count"] == 204 and (COLLECTED, PASSED, SKIPPED, SUBTESTS) == (1171, 729, 442, 43))
check("counters increment total/progressed/since-8/since-32",
      CA == [86, 85, 1, 12, 4, 20] and CB == [85, 84, 1, 12, 3, 19], (CA, CB))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit on main above 424b4f4 above d341e84",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip() and git("log", "-3", "--format=%h").split() == [head, CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
FILES = ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
check("records commit touches ledger, archive, lessons only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == FILES)
check("item commit holds the 17 files and parent is d341e84",
      sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(F["files"]) and git("rev-parse", "--short", f"{CODE}^").strip() == PREV)

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 86, 424b4f4, 1171/729/442, fingerprint 1855f6266233, 13th paused run",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-58` (đóng ở mức L3 trong lab), không gọi mô hình.")
      and CODE in prev_row and "1171 thu thập, 729 đạt, 442 bỏ qua" in prev_row and "1855f6266233" in prev_row and "lượt thứ mười ba liên tiếp" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("«Lab» records quotes and contracts line at level 4", "dòng báo giá và hợp đồng ở mức 4" in row(LEDGER, "| Lab |"))
check("«Fingerprint runtime» records 1855f6266233 (204 keys) written before lab migrate",
      "fingerprint mới nhất `1855f6266233`" in row(LEDGER, "| Fingerprint runtime |") and "204 fingerprint trong tệp khóa;" in row(LEDGER, "| Fingerprint runtime |")
      and datetime.fromtimestamp((W / "logs" / "AD-58g-lock-append-1.log").stat().st_mtime) <= datetime.fromtimestamp((W / "logs" / "AD-58g-lab-migrate-1.log").stat().st_mtime))
check("AD-58 sheet left ledger section 8 and sits in archive part E within review-10 caps",
      not any(line.startswith("### AD-58 · ") for line in L)
      and any(line.startswith("### AD-58 · ") for line in A)
      and F["grown"]["10"] <= 700 and F["grown"]["11"] <= 500, F["grown"])
check("section 7 marks AD-58 DONE and section 12 reports DONE 22, IN_PROGRESS 0",
      row(LEDGER, "| AD-58 |").endswith("| DONE |")
      and "DONE 22, OPEN 37, IN_PROGRESS 0, BLOCKED 3" in row(LEDGER, "| Hạng mục của vòng tự động |"))
check("«Lịch» reports 13 consecutive paused runs (74..86) and 86/85",
      "ở đầu mười ba lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85 và 86 liên tiếp" in row(LEDGER, "| Lịch |")
      and "Tám mươi sáu lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi lăm lượt có tiến triển" in row(LEDGER, "| Lịch |"))
san, old_san = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
TAIL = old_san[old_san.index("mã phần hai của AD-58"):]
check("«Sàn test» records 1171/729/442 (unchanged) on clean 424b4f4 and preserves run-85 chain",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {CDAY} trên cây sạch `{CODE}`")
      and "1171 phép thử thu thập, 729 đạt, 442 bỏ qua" in san and san.endswith(TAIL))
check("section 10 byte-identical to HEAD~1",
      LEDGER[LEDGER.index("## 10. Việc thuộc chủ dự án"):LEDGER.index("## 11. Rủi ro và blocker")] == OLD_LEDGER[OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"):OLD_LEDGER.index("## 11. Rủi ro và blocker")])
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of run 85", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-58 |") and A[t + 3].startswith("| 2026-12-14, 03:33 đến 03:56 | AD-58 |"))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do |"))
check("decision row sits on top of run 85 decision", A[dt + 2].startswith(f"| {CDAY} | Đóng `AD-58` ở mức L3 trong lab") and A[dt + 3].startswith("| 14/12/2026 | Hợp đồng (`commercial_contracts`) lập từ một SOW đã ký"))
mt = next(n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |"))
check("two measurements on top of part D", A[mt + 2].startswith(f"| Bộ mặc định trên SQLite, cây sạch `{CODE}`") and A[mt + 3].startswith("| `tests/test_quotes.py` + `tests/test_contracts.py`"))
check("archive from part F onward unchanged; archive grew by 4 + archive_block lines",
      A[A.index("## F. Kiểm chứng lịch tự động"):] == OLD_ARCHIVE.split("\n")[OLD_ARCHIVE.split("\n").index("## F. Kiểm chứng lịch tự động"):]
      and len(A) == len(OLD_ARCHIVE.split("\n")) + 4 + F["archive_block"])
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
old_numbered = [line for line in git("show", f"HEAD~1:{FILES[2]}").replace("\r\n", "\n").split("\n") if re.match(r"^\d+\. ", line)]
check("lessons gains exactly 137 after 136 unchanged", len(numbered) == 137 and numbered[:136] == old_numbered and numbered[136].startswith("137. ") and numbered[136].endswith("Lượt 86."))
scan = log("AD-58g-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-58g-run-begin.out']" in scan)
release = log("AD-58g-release.log")
check("release log clean and no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-86.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 22" in guard and "protected ledger sections identical to HEAD: 6" in guard and "archive numstat: 0 removed," in guard and "token and secret scan of the diff: clean" in guard)
check("run logs green",
      "1 failed" in log("AD-58g-quote-step-red-lab.log")
      and "1 failed" in log("AD-58g-browser-red.log")
      and "13 passed, 13 skipped" in log("AD-58g-quotes-contracts-sqlite.log")
      and "26 passed" in log("AD-58g-quotes-contracts-lab.log")
      and "5 passed" in log("AD-58g-journeys.log")
      and "All checks passed!" in log("AD-58g-ruff-1.log")
      and "RESULT: APPROVED" in log("AD-58g-lock-check-3.log")
      and "Migrations and releases are current." in log("AD-58g-lab-migrate-1.log")
      and log("AD-58g-default.log").split("\n")[0] == f"tree {CODE} uncommitted=0")
shape = log("AD-58g-shape.log")
check("shape check: 3 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
