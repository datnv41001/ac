"""Run 82, read-only: the records read back from the committed files and compared with the facts (closing-facts-82.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count.
Usage: r82_spotcheck.py <repo> <W>"""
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
FACTS = json.loads((EVIDENCE / "closing-facts-82.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-82.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]
CDAY, PREV, CODE, F = FACTS["day"], FACTS["prev"], FACTS["code"], FACTS
CA, CB = F["counters_after"], F["counters_before"]
D, RV = F["default"], F["review"]
COLLECTED, PASSED, SKIPPED, SUBTESTS = D["passed"] + D["skipped"], D["passed"], D["skipped"], D["subtests"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")

check("facts file: run 82, review 10 + AD-58 rival tests without a model call, four item files",
      F["run"] == 82 and F["item"] == "AD-58" and CODE == "32daaa7" and F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and len(F["files"]) == 4
      and F["items"] == {"total": 62, "done": 21, "tally": {"OPEN": 37, "DONE": 21, "BLOCKED-OWNER": 3, "IN_PROGRESS": 1}}, (F["run"], F["items"], F["calls"], len(F["files"])))
check("facts file: default suite, SQLite/lab runs, 6 mutations, fingerprint 199, archive re-check 80/80",
      D["exit"] == 0 and (D["passed"], D["skipped"], D["subtests"]) == (722, 435, 43) and F["red"]["3"][1:3] == ["6", "6"]
      and F["lab"][1] == "12" and F["lab"][0] is None and F["mutations"] == 6 and F["fingerprint_count"] == 199 and F["recheck"] == [80, 69, 11],
      (D, F["lab"], F["recheck"]))
check("counters after reset review-8 to 0 and increment total/progressed/since-32",
      CA == [CB[0] + 1, CB[1] + 1, CB[2], CB[3], 0, CB[5] + 1] and CB == [81, 80, 1, 12, 7, 15], (CA, CB))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is a records commit on main with a clean tree, directly above the item commit, which is directly above run 81 records",
      git("branch", "--show-current").strip() == "main" and not git("status", "--porcelain").strip() and git("log", "-3", "--format=%h").split() == [head, CODE, PREV],
      (head, git("log", "-3", "--format=%h").split()))
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD").strip())
FILES = ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"]
check("the records commit touches the ledger, the archive and the lessons only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == FILES)
num = {parts[2]: (int(parts[0]), int(parts[1])) for parts in (line.split("\t") for line in git("diff", "--numstat", "HEAD~1", "HEAD").strip().split("\n"))}
led, arc, les = num[FILES[1]], num[FILES[0]], num[FILES[2]]
check("numstat of the records commit: ledger 22/22, archive +17/0, lessons +2/0", led == (22, 22) and arc == (17, 0) and les == (2, 0), (led, arc, les))
check("the item commit holds exactly the four item files and its parent is run 81 records",
      sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(F["files"]) and git("rev-parse", "--short", f"{CODE}^").strip() == PREV
      and not set(git("show", "--name-only", "--format=", CODE).split()) & set(FILES))
check("the ledger at the item commit is the ledger of run 81 records (sheet amendment committed with records)",
      git("show", f"{CODE}:docs/AMC-AUTO-DEV-LEDGER.md") == git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"))

# --- the ledger ---
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước»: day, start, end, review 10, item commit, floor, paused 9th run",
      prev_row.startswith(f"| Lượt trước | Lượt định kỳ {DAY}, {STARTED} đến {AT}: `AD-58` (IN_PROGRESS), không gọi mô hình. Review quản trị lần thứ 10 viết ở đầu lượt")
      and f"(`{CODE}`)" in prev_row and f"{COLLECTED} thu thập, {PASSED} đạt, {SKIPPED} bỏ qua" in prev_row and "lượt thứ chín liên tiếp" in prev_row, prev_row[:160])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("review-8 counter note names review 10 and this run", f"| Lượt có tiến triển từ review 8 gần nhất | 0 | Sau review quản trị lần thứ 10; review gần nhất ở đầu lượt {AT} ngày {CDAY} |" in LEDGER)
check("items row: 62 items, DONE 21, OPEN 37, IN_PROGRESS 1, BLOCKED 3",
      "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 21, OPEN 37, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in LEDGER)
check("three stale section-0 rows corrected: Milestone, Lab, Chờ chủ dự án",
      f"lần thứ 10 viết ở lượt {AT} ngày {CDAY}, lần thứ 9 ở lượt 21:42 ngày 13/12/2026" in row(LEDGER, "| Milestone |")
      and f"Đo ở lượt {AT} ngày {CDAY}: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; sáu dòng migration" in row(LEDGER, "| Lab |")
      and "bốn đề xuất chờ duyệt ở lưu trữ phần G: G-7" in row(LEDGER, "| Chờ chủ dự án |") and "và G-10 (" in row(LEDGER, "| Chờ chủ dự án |"))
progress = re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
r58 = row(LEDGER, "| AD-58 |")
check("AD-58 is the only item in progress and names run 82 commit",
      progress == ["AD-58"] and f"lượt 82: phép thử chèn đối thủ cho từng nhánh bắt lỗi và hai sửa đổi (`{CODE}`);" in r58 and r58.endswith("| IN_PROGRESS |"), (progress, r58[-220:]))
h = next(n for n, line in enumerate(L) if line.startswith("### AD-58 · "))
fields = [line for line in L[h:h + 24] if re.match(r"^\| \d+\. ", line)]
old_fields = [line for line in OLD_LEDGER.split("\n")[next(n for n, line in enumerate(OLD_LEDGER.split("\n")) if line.startswith("### AD-58 · ")):][:24] if re.match(r"^\| \d+\. ", line)]
nums = [line[2:line.index(".")].strip() for line in fields]
F9 = dict(zip(nums, fields))
OF = dict(zip([line[2:line.index(".")].strip() for line in old_fields], old_fields))
check("ten fields of the sheet unchanged; five fields grew (9, 10, 11, 14, 15) and fields 10/11 carry the pre-code amendment",
      all(F9[n] == OF[n] for n in ("1", "2", "3", "4", "5", "6", "7", "8", "12", "13"))
      and all(F9[n].startswith(OF[n][:-2].rstrip()) and len(F9[n]) > len(OF[n]) for n in ("9", "10", "11", "14", "15"))
      and "(có phép thử chèn đối thủ)." in F9["10"] and "Sửa ở lượt 82, trước khi sửa mã" in F9["11"]
      and F["grown"]["10"] <= 700 and F["grown"]["11"] <= 500, F["grown"])
check("field 9 corrects the run-81 SQLite mirror claim", "Sửa ở lượt 82: câu «mỗi trigger của PostgreSQL có bản giữ tương ứng trong SQLite» của lượt 81 chưa chính xác." in F9["9"])
hm = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-58 names 4b4d231 and 32daaa7; next run 83 builds the page",
      f"mã phần một ở `4b4d231`, phép thử chèn đối thủ và hai sửa đổi ở `{CODE}` (lượt {AT} ngày {CDAY})" in hm
      and "lượt 83 lấy khóa bằng mã `AD-58` và làm trang của phần một theo phiếu." in hm)
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: run 83 builds the page, states review-10 discipline, names r82.py, reports 9th paused run",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {CDAY}).** Việc ưu tiên: lượt 83 lấy khóa bằng mã `AD-58`")
      and "mẫu: `$W/tmp/r78.py`" in cp and "Quy định của review lần thứ 10 từ lượt này: mỗi lượt thêm tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11" in cp
      and cp.count("$W/tmp/r82.py") == 1 and "ở đầu chín lượt 74, 75, 76, 77, 78, 79, 80, 81 và 82 liên tiếp" in cp and "Đầu lượt 83 nếu vẫn báo như vậy" in cp)
lich = row(LEDGER, "| Lịch |")
checked = datetime.fromtimestamp((W / "logs" / "AD-58c-prelock.log").stat().st_mtime).strftime("%H:%M")
check("«Lịch»: checked time, 9 paused runs, 82 with lock / 81 progressed, review 10 now / review 11 at run 90",
      f"(lần kiểm gần nhất {CDAY} lúc {checked})" in lich and "ở đầu chín lượt 74, 75, 76, 77, 78, 79, 80, 81 và 82 liên tiếp" in lich
      and "Tám mươi hai lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi mốt lượt có tiến triển" in lich
      and f"ở đầu lượt {AT} ngày {CDAY} (lần thứ 10), lần thứ 11 mở ở đầu lượt 90" in lich)
san, old_san = row(LEDGER, "| Sàn test |"), row(OLD_LEDGER, "| Sàn test |")
TAIL = old_san[old_san.index("thêm tệp phép thử của AD-58"):]
check("«Sàn test»: new head with 1157/722/435/43 on 32daaa7, then the run-81 floor word for word",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {CDAY} trên cây `{CODE}`")
      and f"{COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt ({D['seconds'].replace('.', ',')} s). So với sàn trước đó (720 đạt, 433 bỏ qua): thêm 2 đạt và 2 bỏ qua" in san
      and san.endswith(TAIL) and f"Trước đó, lượt 01:58 ngày 14/12/2026 trên cây `4b4d231` ({TAIL}" in san)
check("«Kiểm thử» carries the new floor and tree 32daaa7",
      row(LEDGER, "| Kiểm thử |").startswith(f"| Kiểm thử | Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt (lượt {AT} ngày {CDAY}, cây `{CODE}`"))
fp = row(LEDGER, "| Fingerprint runtime |")
keys = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
check("«Fingerprint runtime»: 2c5a2fe24b9a (199 keys) written before lab migrate, 198 lúc đó",
      f"fingerprint mới nhất `{keys[-1][:12]}` ghi ở lượt {F['appends'][0]} ngày {CDAY}" in fp and "199 fingerprint trong tệp khóa;" in fp
      and "198 fingerprint trong tệp khóa lúc đó;" in fp and keys[-1].startswith("2c5a2fe24b9a") and keys[-2].startswith("b3a7888b6d9c")
      and datetime.fromtimestamp((W / "logs" / "AD-58c-lock-append-1.log").stat().st_mtime) <= datetime.fromtimestamp((W / "logs" / "AD-58c-lab-migrate-1.log").stat().st_mtime))
a10, b10 = LEDGER.index("## 10. Việc thuộc chủ dự án"), LEDGER.index("## 11. Rủi ro và blocker")
o10, p10 = OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"), OLD_LEDGER.index("## 11. Rủi ro và blocker")
check("section 10 of the ledger is byte-identical to HEAD~1", LEDGER[a10:b10] == OLD_LEDGER[o10:p10])
vk = row(LEDGER, "| Việc kế |")
check("«Việc kế»: review 10 / 11 at run 90, r82.py once, AD-58 next is the page",
      "Review quản trị lần thứ 10 viết ở đầu lượt 82" in vk and "lần thứ 11 mở ở đầu lượt 90" in vk and vk.count("$W/tmp/r82.py") == 1
      and "Việc kế: trang của phần một của `AD-58` (hành trình Chromium)" in vk)
kt = row(LEDGER, "| Kế tiếp |")
check("«Kế tiếp» appends run 82 after run 81",
      kt.endswith(f"; Lượt 82 ({AT}): review quản trị lần thứ 10, kiểm lại số của lưu trữ bằng script (0 sai), phép thử chèn đối thủ cho từng nhánh bắt lỗi của báo giá với hai sửa đổi (`{CODE}`), ba dòng lỗi thời của mục 0 sửa lại |")
      and kt.startswith(row(OLD_LEDGER, "| Kế tiếp |")[:-2].rstrip()))

# --- the archive ---
r10 = [n for n, line in enumerate(A) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 10)")]
r9 = [n for n, line in enumerate(A) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 9)")]
check("review 10 block sits directly above review 9 in archive part A", len(r10) == 1 and len(r9) == 1 and r10[0] + 13 == r9[0], (r10, r9))
j = [n for n, line in enumerate(A) if line.startswith(f"| {DAY}, {STARTED} đến {AT} | AD-58 |")]
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, first data row above run 81",
      len(j) == 1 and j[0] == t + 2 and A[j[0]].count("|") == 7 and A[t + 3].startswith("| 2026-12-14, 01:26 đến 01:58 | AD-58 |"), (j, t))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("one new decision on top of part B (record discipline from run 83)",
      A[dt + 2].startswith(f"| {CDAY} | Từ lượt 83: mỗi lượt thêm tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11") and A[dt + 2].count(" | ") == 5
      and A[dt + 3].startswith("| 14/12/2026 | SOW của một đơn hàng do nhân viên lập"))
mt = next(n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |"))
check("two new measurements on top of part D: default suite, then quotes lab/SQLite + 6 mutations (5 except + 1 guard)",
      A[mt + 2].startswith(f"| Bộ mặc định trên SQLite, cây `{CODE}`") and A[mt + 3].startswith(f"| `tests/test_quotes.py` trên PostgreSQL lab (`AMC_TEST_PG=1`), cây `{CODE}`")
      and "6 (5 nhánh bắt lỗi của một đường ghi bị vô hiệu, 1 guard SQLite bị tắt)" in A[mt + 3])
OA = OLD_ARCHIVE.split("\n")
fpart = next(n for n, line in enumerate(A) if line.startswith("## F. Kiểm chứng lịch tự động"))
ofpart = next(n for n, line in enumerate(OA) if line.startswith("## F. Kiểm chứng lịch tự động"))
check("archive from part F onward unchanged; total lines +17", A[fpart:] == OA[ofpart:] and len(A) == len(OA) + 17)

# --- the lessons ---
numbered = [line for line in LESSONS.split("\n") if re.match(r"^\d+\. ", line)]
old_numbered = [line for line in git("show", f"HEAD~1:{FILES[2]}").replace("\r\n", "\n").split("\n") if re.match(r"^\d+\. ", line)]
check("lessons gains exactly 132 and 133 after 131 unchanged",
      len(numbered) == 133 and numbered[:131] == old_numbered and numbered[131].startswith("132. ") and numbered[132].startswith("133. ")
      and numbered[131].endswith("Lượt 82.") and numbered[132].endswith("Lượt 82."))

# --- evidence and logs ---
check("evidence files exist", all((EVIDENCE / name).exists() for name in ("closing-facts-82.json", "labels-82.txt", "guard-82.log", "review10-facts.json", "review10-archive-recheck.txt", "seed-82.log")))
scan = log("AD-58c-token-scan.log")
check("token scan clean; only run-begin.out holds the token", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-58c-run-begin.out']" in scan)
release = log("AD-58c-release.log")
check("release log: run-end with own token, no lock left, backup matches HEAD",
      f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "token của lượt này khớp token trong tệp khóa: yes" in release
      and "không gọi run-revoke" in release and "trùng khít: yes" in release and git("rev-parse", "HEAD").strip() in release)
pre = log("AD-58c-prelock.log")
check("pre-lock checks: IDENTICAL and schedule paused", pre.count("IDENTICAL") == 1 and f"enabled: {F['app']['enabled']} | status: {F['app']['status']}" in pre)
guard = (EVIDENCE / "guard-82.log").read_text(encoding="utf-8")
check("guard: protected sections 6, counters, archive +17/0, secret scan clean",
      f"counters {CA} | items 62 | DONE 21" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and "archive numstat: 0 removed, 17 added" in guard and "## 10." not in guard.split("sections changed:")[1]
      and "token and secret scan of the diff: clean" in guard)
check("run logs: old-code red, SQLite guard red, SQLite green, lab 12 passed, 6/6 mutations, ruff, lock, migrate, default",
      "UNIQUE constraint failed: quotes.tenant_id" in log("AD-58c-rival-red2-sqlite.log")
      and "assert 200 == 409" in log("AD-58c-rival2-sqlite.log")
      and "6 passed, 6 skipped" in log("AD-58c-rival3-sqlite.log")
      and "12 passed in" in log("AD-58c-rival1-lab.log")
      and "RESULT: 6 of 6 mutations killed" in log("AD-58c-mutation-summary.log")
      and "All checks passed!" in log("AD-58c-ruff-1.log")
      and "RESULT: APPROVABLE" in log("AD-58c-lock-check-1.log")
      and "RESULT: APPROVED" in log("AD-58c-lock-check-2.log")
      and "Migrations and releases are current." in log("AD-58c-lab-migrate-1.log")
      and log("AD-58c-default.log").split("\n")[0] == f"tree {CODE} uncommitted=1")
shape = log("AD-58c-shape.log")
check("shape check: 3 files, 0 unterminated rows", len(re.findall(r" now \{", shape)) == 3 and all("unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)))
check("no lock file is left", not (W / "lab" / "RUN.lock").exists() and "run lock: none" in release)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
