"""Run 75, read-only: the records read back from the committed files and compared with the facts (closing-facts-75.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count.
Usage: r75_spotcheck.py <repo> <W>"""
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


FACTS = json.loads((W / "evidence" / "AD-19" / "closing-facts-75.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in log("AD-19c-labels.txt").split("\n") if "=" in line)
DMY = f"{LABELS['DAY'][8:10]}/{LABELS['DAY'][5:7]}/{LABELS['DAY'][:4]}"
AT, STARTED, RELEASE = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
D, N, I = FACTS["default"], FACTS["review"], FACTS["items"]
check("facts file: run 75, counters after [75, 74, 1, 12, 1, 9], default 712 / 420 / 43, 10 matrix rows, items 62 / DONE 20",
      FACTS["run"] == 75 and FACTS["counters_after"] == [75, 74, 1, 12, 1, 9] and (D["passed"], D["skipped"], D["subtests"]) == (712, 420, 43)
      and FACTS["matrix_rows"] == 10 and I["total"] == 62 and I["done"] == 20 and not D.get("provisional"), (FACTS["run"], FACTS["counters_after"]))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is the records commit, branch main, tree clean", head == "e7d32d0" and git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip(), head)
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(head))
last = git("log", "-3", "--format=%h").split()
check("three newest commits: records, the item's files, the records of run 74", last == ["e7d32d0", FACTS["code"], FACTS["prev"]], last)
check("the records commit touches the ledger and the archive only",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"])
check("the item's commit touches the matrix, the threat model and the reading test only",
      sorted(git("show", "--name-only", "--format=", FACTS["code"]).split()) == ["docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md", "docs/AMC-THREAT-MODEL-STAGE3.md", "tests/test_threat_model_stage3.py"])
# --- the ledger ---
row = next(line for line in L if line.startswith("| Lượt trước |"))
check("«Lượt trước»: day, start, end, the item closed, no model call",
      row.startswith(f"| Lượt trước | Lượt định kỳ {LABELS['DAY']}, {STARTED} đến {AT}: `AD-19` (đóng), không gọi mô hình. Thêm mục «Dòng thêm bởi AD-19»"), row[:150])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), FACTS["counters_after"]):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("items row: 62 items, DONE 20, OPEN 39, IN_PROGRESS 0, BLOCKED 3", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 20, OPEN 39, IN_PROGRESS 0, BLOCKED 3 (" in LEDGER)
check("no item row is IN_PROGRESS any more", not re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M))
check("section 7: AD-19 DONE, AD-61 OPEN",
      bool(re.search(r"^\| AD-19 \|.*\| DONE \|$", LEDGER, re.M)) and bool(re.search(r"^\| AD-61 \|.*\| OPEN \|$", LEDGER, re.M)) and LEDGER.index("| AD-19 |") < LEDGER.index("| AD-61 |"))
check("the sheet of AD-19 left section 8", not any(line.startswith("### AD-19 ") for line in L))
for code, level in (("T-03", "mức trung bình"), ("T-06", "mức thấp")):
    own = [line for line in L if line.startswith(f"| {code} · ")]
    check(f"risk row {code}: one row, level «{level}», item AD-61", len(own) == 1 and level in own[0] and "(AD-61)" in own[0] and own[0].endswith("|"), own and own[0][-120:])
hm = next(line for line in L if line.startswith("| Hạng mục đang làm |"))
check("«Hạng mục đang làm»: no item in progress, next is AD-56 with a 15-field sheet",
      hm.startswith("| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-19") and "mở `AD-56` bằng phiếu 15 trường ở mục 8 trước khi viết mã" in hm)
cp = next(line for line in L if line.startswith("**Checkpoint cho lượt kế"))
check("checkpoint: written in this run, run 76 takes the lock with AD-56, names r75.py once",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DMY}).** Việc ưu tiên: lượt 76 lấy khóa bằng mã `AD-56`") and cp.count("$W/tmp/r75.py") == 1 and "(mã, migration, phép thử, tài liệu module) commit riêng trước guard" in cp)
check("the M3 line names AD-14 to AD-18 as what remained", any(line.startswith("**M3 chốt lúc 01:00 ngày") and "AD-14 đến AD-18" in line for line in L))
lich = next(line for line in L if line.startswith("| Lịch |"))
check("«Lịch»: the schedule still reported paused in runs 74 and 75; the tenth review at the head of run 82",
      "`enabled` 0, trạng thái `paused`" in lich and "ở đầu lượt 74 và lượt 75" in lich and "lần thứ 10 mở ở đầu lượt 82" in lich and "Bảy mươi lăm lượt định kỳ có khóa" in lich)
san = next(line for line in L if line.startswith("| Sàn test |"))
check("«Sàn test»: new head with the tree, the time and the floor", san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DMY} trên cây `{FACTS['code']}`")
      and "1132 phép thử thu thập, 712 đạt, 420 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in san, san[:200])
# --- the matrix and the threat model ---
mraw = (repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes()
mold = subprocess.run(["git", "-C", str(repo), "show", f"{FACTS['prev']}:docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"], capture_output=True, check=True).stdout
mlines = mraw.decode("utf-8").split("\r\n")
old_lines = mold.decode("utf-8").replace("\r\n", "\n").split("\n")
check("matrix: CRLF only; every line of the previous version is still in front; the new section sits right before «## Kiểm lại»",
      mraw.count(b"\r\n") == mraw.count(b"\n") and mlines[:231] == old_lines[:231] and mlines[231] == "## Dòng thêm bởi AD-19" and old_lines[231] == "## Kiểm lại"
      and mlines.index("## Kiểm lại") > 231 and sum(line.startswith("| 75 |") for line in mlines) == 10)
doc = (repo / "docs" / "AMC-THREAT-MODEL-STAGE3.md").read_text(encoding="utf-8")
check("threat model: the two gaps point at AD-61, no gap points at AD-19 any more", "| AD-61 · trung bình |" in doc and "| AD-61 · thấp |" in doc and "| AD-19 · trung bình |" not in doc and "| AD-19 · thấp |" not in doc)
# --- the archive ---
h = [n for n, line in enumerate(A) if line.startswith("### AD-19 · ")]
f = next(n for n, line in enumerate(A) if line.startswith("## F. Kiểm chứng lịch tự động"))
check("archive part E: one sheet of AD-19, closed in this run, with «Kết quả» and «Thách thức» right before part F",
      len(h) == 1 and h[0] < f and A[h[0] + 2].startswith(f"Đóng ở lượt định kỳ {AT} ngày {DMY}. Mức đạt: L3 trong lab") and A[f - 2].startswith("**Thách thức dành cho người phản biện.**")
      and A[f - 4].startswith("**Kết quả.**") and A[f - 1] == "" and A[f - 3] == "")
j = [n for n, line in enumerate(A) if line.startswith(f"| 2026-12-13, {STARTED} đến {AT} | AD-19 |")]
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, the first data row of the run table", len(j) == 1 and j[0] == t + 2 and A[j[0]].count("|") == 7, (j, t))
d1 = [line for line in A if line.startswith(f"| {DMY} | Đóng AD-19 với phần phép thử còn thiếu chuyển sang hạng mục riêng AD-61")]
m1 = [n for n, line in enumerate(A) if line.startswith(f"| Bộ mặc định trên SQLite, cây `{FACTS['code']}`, lượt {AT} ngày {DMY} |")]
m2 = [n for n, line in enumerate(A) if line.startswith(f"| Bốn tệp phép thử của bốn module (") and f"lượt {AT} ngày {DMY} |" in line]
check("one decision about closing AD-19; two measurement rows, the default suite on top", len(d1) == 1 and len(m1) == 1 and len(m2) == 1 and m1[0] == m2[0] - 1, (d1, m1, m2))
# --- the logs ---
default = log("AD-19c-default.log")
check("default suite log: tree c483d65 clean, the verdict, exit 0", "tree c483d65 uncommitted=0" in default and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in default and "pytest exit=0" in default)
check("red first, then green twice; the four files on SQLite and on the lab", "1 failed, 1 passed" in log("AD-19c-red.log") and "2 passed" in log("AD-19c-green.log") and "2 passed" in log("AD-19c-green-pg.log")
      and "16 passed, 17 skipped" in log("AD-19c-four-sqlite.log") and "33 passed" in log("AD-19c-four-pg.log"))
scan = log("AD-19c-token-scan.log")
check("token scan clean; the token lives in one log only", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-19c-run-begin.out']" in scan)
release = log("AD-19c-release.log")
check("release log: HEAD equals the backup, released with run-end", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "trùng khít: yes" in release)
app = log("AD-19c-automation-check.log")
check("automation check: prompt identical to its copy, schedule reported paused", app.count("IDENTICAL") == 1 and "enabled: 0 | status: paused" in app)
check("no model call in this run", "model calls after: 0" in log("AD-19c-model-after.txt"))
check("guard and shape check passed", "counters [75, 74, 1, 12, 1, 9] | items 62 | DONE 20" in log("AD-19c-guard.log") and "protected ledger sections identical to HEAD: 6" in log("AD-19c-guard.log")
      and all("unterminated': 0" in line for line in log("AD-19c-shape.log").split("\n") if " now {" in line))
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
