"""Run 83, read-only: spot check committed records against closing-facts-83.json, labels-83.txt, Git, backup and logs.
Usage: r83_spotcheck.py <repo> <W>"""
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
FACTS = json.loads((EVIDENCE / "closing-facts-83.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-83.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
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

check("facts file: run 83, UI run of AD-58 without model call, 8 item files, 18 pictures",
      F["run"] == 83 and F["item"] == "AD-58" and CODE == "46a3240" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0}
      and len(F["files"]) == 8 and F["pictures"] == 18 and F["readings"] == 18 and F["fingerprint_count"] == 199, (F["run"], len(F["files"]), F["pictures"]))
check("counters after increment total/progressed/since-8/since-32",
      CA == [CB[0] + 1, CB[1] + 1, CB[2], CB[3], CB[4] + 1, CB[5] + 1] and CB == [82, 81, 1, 12, 0, 16], (CA, CB))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is records commit on main above item commit 46a3240 above run 82 records 6c176b8",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip() and git("log", "-3", "--format=%h").split() == [head, CODE, PREV])
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
FILES = ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
check("records commit touches ledger, archive, lessons only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == FILES)
num = {parts[2]: (int(parts[0]), int(parts[1])) for parts in (line.split("\t") for line in git("diff", "--numstat", "HEAD~1", "HEAD").strip().split("\n"))}
check("numstat: ledger 17/17, archive +4/0, lessons +1/0", num[FILES[1]] == (17, 17) and num[FILES[0]] == (4, 0) and num[FILES[2]] == (1, 0), num)
check("item commit holds exactly the 8 UI/test files and parent is run 82 records",
      sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(F["files"]) and git("rev-parse", "--short", f"{CODE}^").strip() == PREV)

prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước» names run 83 times, 46a3240, 3 passed, 18 screenshots, 10th paused run",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-58` (IN_PROGRESS), không gọi mô hình. Trang phần một `#/quotes` (`{CODE}`)")
      and "lượt thứ mười liên tiếp" in prev_row and f"{COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua" in prev_row)
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("AD-58 is the only IN_PROGRESS item and names 46a3240",
      re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-58"] and f"lượt 83: trang phần một `#/quotes` và hành trình Chromium (`{CODE}`);" in row(LEDGER, "| AD-58 |"))
h = next(n for n, line in enumerate(L) if line.startswith("### AD-58 · "))
fields = [line for line in L[h:h + 24] if re.match(r"^\| \d+\. ", line)]
old_fields = [line for line in OLD_LEDGER.split("\n")[next(n for n, line in enumerate(OLD_LEDGER.split("\n")) if line.startswith("### AD-58 · ")):][:24] if re.match(r"^\| \d+\. ", line)]
F9 = {line[2:line.index(".")].strip(): line for line in fields}
OF = {line[2:line.index(".")].strip(): line for line in old_fields}
check("eleven fields unchanged; four fields grew (10, 11, 14, 15) strictly within review-10 caps (<=700 / <=500)",
      all(F9[n] == OF[n] for n in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "12", "13"))
      and all(F9[n].startswith(OF[n][:-2].rstrip()) and len(F9[n]) > len(OF[n]) for n in ("10", "11", "14", "15"))
      and F["grown"]["10"] <= 700 and F["grown"]["11"] <= 500, F["grown"])
check("«Lịch» reports 10 consecutive paused runs (74..83) and 83 runs with lock / 82 progressed",
      "ở đầu mười lượt 74, 75, 76, 77, 78, 79, 80, 81, 82 và 83 liên tiếp" in row(LEDGER, "| Lịch |")
      and "Tám mươi ba lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi hai lượt có tiến triển" in row(LEDGER, "| Lịch |"))
san, old_san = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
TAIL = old_san[old_san.index("thêm hai hàm phép thử của AD-58"):]
check("«Sàn test» keeps floor unchanged on 46a3240 and preserves run-82 chain verbatim",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {CDAY} trên cây `{CODE}`")
      and "So với sàn trước đó (722 đạt, 435 bỏ qua): không đổi số." in san and san.endswith(TAIL))
check("section 10 byte-identical to HEAD~1",
      LEDGER[LEDGER.index("## 10. Việc thuộc chủ dự án"):LEDGER.index("## 11. Rủi ro và blocker")] == OLD_LEDGER[OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"):OLD_LEDGER.index("## 11. Rủi ro và blocker")])
check("«Kế tiếp» appends run 83 after run 82",
      row(LEDGER, "| Kế tiếp |").endswith(f"; Lượt 83 ({AT}): trang phần một `#/quotes` của AD-58 (`{CODE}`): biểu giá, báo giá, đặt hàng theo digest, lập SOW từ đơn hàng; hành trình Chromium 3 đạt ở ba độ rộng, sáng và tối, bằng bàn phím |")
      and row(LEDGER, "| Kế tiếp |").startswith(row(OLD_LEDGER, "| Kế tiếp |")[:-2].rstrip()))

t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row sits on top of run 82", A[t + 2].startswith(f"| {DAY}, {STARTED} đến {AT} | AD-58 |") and A[t + 3].startswith("| 2026-12-14, 02:11 đến 02:40 | AD-58 |"))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do |"))
check("decision row sits on top of run 82 decision", A[dt + 2].startswith(f"| {CDAY} | Trang biểu giá và báo giá phần một") and A[dt + 3].startswith("| 14/12/2026 | Từ lượt 83:"))
mt = next(n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |"))
check("two measurements on top of part D", A[mt + 2].startswith(f"| Bộ mặc định trên SQLite, cây `{CODE}`") and A[mt + 3].startswith(f"| `tests/browser_quotes.py` trên Chromium"))
check("archive from part F onward unchanged; +4 lines",
      A[A.index("## F. Kiểm chứng lịch tự động"):] == OLD_ARCHIVE.split("\n")[OLD_ARCHIVE.split("\n").index("## F. Kiểm chứng lịch tự động"):] and len(A) == len(OLD_ARCHIVE.split("\n")) + 4)

numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
old_numbered = [line for line in git("show", f"HEAD~1:{FILES[2]}").replace("\r\n", "\n").split("\n") if re.match(r"^\d+\. ", line)]
check("lessons gains exactly 134 after 133 unchanged", len(numbered) == 134 and numbered[:133] == old_numbered and numbered[133].startswith("134. ") and numbered[133].endswith("Lượt 83."))

scan = log("AD-58d-token-scan.log")
check("token scan clean", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-58d-run-begin.out']" in scan)
release = log("AD-58d-release.log")
check("release log clean and no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and not (W / "lab" / "RUN.lock").exists())
guard = (EVIDENCE / "guard-83.log").read_text(encoding="utf-8")
check("guard clean", f"counters {CA} | items 62 | DONE 21" in guard and "protected ledger sections identical to HEAD: 6" in guard and "archive numstat: 0 removed, 4 added" in guard and "token and secret scan of the diff: clean" in guard)
check("run logs present and green",
      "1 failed" in log("AD-58d-journey-red.log") and "3 passed" in log("AD-58d-journeys-committed.log")
      and "All checks passed!" in log("AD-58d-ruff-1.log") and "RESULT: APPROVED" in log("AD-58d-lock-check-1.log")
      and log("AD-58d-default.log").split("\n")[0] == f"tree {CODE} uncommitted=0")
shape = log("AD-58d-shape.log")
check("shape check: 3 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
