"""Run 90, read-only: spot check committed records (review 11 + #/support-ops UI of AD-57 on e13a8cf, test fix 9f537d1) against
closing-facts-90.json, labels-90.txt, Git, backup and logs.
Usage: r90_spotcheck.py <repo> <W>"""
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
FACTS = json.loads((EVIDENCE / "closing-facts-90.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-90.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dates as dd/mm/yyyy except in the ISO row «Lượt trước»
CODE, FIX, PREV, F = FACTS["code"], FACTS["fix"], FACTS["prev"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
A, OA = ARCHIVE.split("\n"), OLD_ARCHIVE.split("\n")
D = F["default"]

check("facts file: run 90, item AD-57, code e13a8cf, fix 9f537d1, 0 model calls, review 11",
      F["run"] == 90 and F["item"] == "AD-57" and CODE == "e13a8cf" and FIX == "9f537d1" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and F["review"]["review_no"] == 11 and F["review"]["next_review_run"] == 98)
check("counters: total/progressed +1, failed kept, without lock +2 folded BUSY, since-8 reset, since-32 +1",
      CA == [90, 89, 1, 17, 0, 24] and CB == [89, 88, 1, 15, 7, 23] and F["tally_delta"] == 2
      and (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip() == "17"
      and sum(1 for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()) == 17, (CA, CB))
check("first default run red by one webhook test, third run green with the same floor",
      F["default_first"][:3] == ["1", "736", "452"] and (D["exit"], D["passed"], D["skipped"], D["subtests"]) == (0, 737, 452, 43)
      and F["default_second"][1:3] == ["737", "452"] and F["probe"] is True)
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit above fix 9f537d1 above item e13a8cf above a9edac8 on clean main",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip()
      and git("log", "-4", "--format=%h").split() == [head, FIX, CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
check("records commit touches ledger, archive and lessons only",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
check("item commit touches exact 7 files", sorted(git("show", "--name-only", "--format=", CODE).split()) == F["files"])
check("fix commit touches tests/test_webhooks.py only", git("show", "--name-only", "--format=", FIX).split() == ["tests/test_webhooks.py"])

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 90, AD-57, review 11, e13a8cf, 9f537d1, the red first run, 1189/737/452/43, enabled 1 active",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-57` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ 11")
      and f"`{CODE}`" in prev_row and f"`{FIX}`" in prev_row and "đỏ 1 phép thử" in prev_row
      and "1189 thu thập, 737 đạt, 452 bỏ qua, 0 lỗi, 43 subtest đạt" in prev_row and "`enabled` 1, `active`" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
                         "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("counter note names review 11", "| Lượt có tiến triển từ review 8 gần nhất | 0 | Sau review quản trị lần thứ 11; review gần nhất ở đầu lượt " in LEDGER)
check("«Lab» and «Fingerprint runtime» rows unchanged by this run",
      row(LEDGER, "| Lab |") == row(OLD_LEDGER, "| Lab |") and row(LEDGER, "| Fingerprint runtime |") == row(OLD_LEDGER, "| Fingerprint runtime |")
      and "fingerprint mới nhất `9e5565ce9e6b`" in row(LEDGER, "| Fingerprint runtime |") and "206 fingerprint trong tệp khóa;" in row(LEDGER, "| Fingerprint runtime |"))
san = row(LEDGER, "| Sàn test |")
check("«Sàn test» reports 1189/737/452/43 on 9f537d1, the red first run on e13a8cf, and keeps its «Trước đó» chain",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {VDAY} trên cây `{FIX}` (")
      and "1189 phép thử thu thập, 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in san and f"trên cây `{CODE}`: 736 đạt, 1 lỗi, 452 bỏ qua" in san
      and f"Trước đó, lượt 08:29 ngày 14/12/2026 trên cây `5058d5b` (mã phần hai của AD-57: " in san and " ()" not in san
      and san[san.index("Trước đó, lượt 08:29 ngày 14/12/2026"):] == row(OLD_LEDGER, "| Sàn test |")[row(OLD_LEDGER, "| Sàn test |").index("Mặc định (SQLite): chạy lại "):].replace("Mặc định (SQLite): chạy lại ở ", "Trước đó, ", 1))
kt = row(LEDGER, "| Kiểm thử |")
check("«Kiểm thử» reports 1189/737/452/43 on 9f537d1", f"(lượt {AT} ngày {VDAY}, cây `{FIX}`;" in kt and "Mặc định 1189 phép thử trên SQLite: 737 đạt, 452 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in kt)
lich = row(LEDGER, "| Lịch |")
check("«Lịch» reports enabled 1 active at run 90, review 11 now and #12 at run 98, rà 32 at 97",
      "`enabled` 1, trạng thái `active` ở đầu lượt 90" in lich and "Chín mươi lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi chín lượt có tiến triển" in lich
      and f"review 8 gần nhất ở đầu lượt {AT} ngày {VDAY} (lần thứ 11), lần thứ 12 mở ở đầu lượt 98" in lich and "lần kế ở đầu lượt 97 |" in lich)
ms = row(LEDGER, "| Milestone |")
check("«Milestone» lists review 11 first", f"Review quản trị sau tám lượt có tiến triển: lần thứ 11 viết ở lượt {AT} ngày {VDAY}, lần thứ 10 ở lượt 02:40 ngày 14/12/2026" in ms and "lần thứ 7 ở lượt 23:07" not in ms)
check("section 10 byte-identical to HEAD~1",
      LEDGER[LEDGER.index("## 10. Việc thuộc chủ dự án"):LEDGER.index("## 11. Rủi ro và blocker")] == OLD_LEDGER[OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"):OLD_LEDGER.index("## 11. Rủi ro và blocker")])
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of run 89", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-57 | Review quản trị lần thứ 11 ở đầu lượt") and A[t + 3].startswith("| 2026-12-14, 08:05 đến 08:29 | AD-57 |"))
first_review = next(n for n, line in enumerate(A) if line.startswith("**Review quản trị"))
check("review 11 sits above review 10 with its ten numbered points", "(lần thứ 11)" in A[first_review] and "(lần thứ 10)" in A[first_review + 13]
      and [A[first_review + n].split(" ")[0] + " " for n in range(2, 12)] == [f"{i}. " for i in range(1, 11)])
d_idx, e_idx = A.index("## D. Số đo nền và fingerprint runtime"), A.index("## E. Phiếu của hạng mục đã đóng")
added = len(A) - len(OA)
check("2 new measurement rows in part D, part E onward unchanged, archive +16 lines",
      added == 16 and A[e_idx:] == OA[OA.index("## E. Phiếu của hạng mục đã đóng"):]
      and sum(1 for line in A[d_idx:e_idx] if CODE in line or FIX in line) == 2
      and sum(1 for line in A[d_idx:e_idx] if "1 lỗi, 736 đạt, 452 bỏ qua (866,31 s)" in line) == 1)
check("lessons end with 138 and 139 of run 90", [line for line in LESSONS.split("\n") if re.match(r"^1[34]\d\. ", line)][-2:] == LESSONS.split("\n")[-3:-1]
      and all(line.rstrip().endswith("Lượt 90.") for line in LESSONS.split("\n")[-3:-1]) and LESSONS.split("\n")[-3].startswith("138. ") and LESSONS.split("\n")[-2].startswith("139. "))
scan = log("AD-57d-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-57d-run-begin.out']" in scan)
release = log("AD-57d-release.log")
check("release log clean and no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-90.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 22" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and f"archive numstat: 0 removed, {added} added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-57d-shape.log")
check("shape check: 3 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
