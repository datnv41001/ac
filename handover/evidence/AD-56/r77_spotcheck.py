"""Run 77, read-only: the records read back from the committed files and compared with the facts (closing-facts-77.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count. Every count is read from
a file; none is typed here.
Usage: r77_spotcheck.py <repo> <W>"""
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


FACTS = json.loads((W / "evidence" / "AD-56" / "closing-facts-77.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in log("AD-56b-labels.txt").split("\n") if "=" in line)
DMY = f"{LABELS['DAY'][8:10]}/{LABELS['DAY'][5:7]}/{LABELS['DAY'][:4]}"
AT, STARTED, RELEASE = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
D, I, CODE, PREV, FP = FACTS["default"], FACTS["items"], FACTS["code"], FACTS["prev"], FACTS["fingerprint"]
check("facts file: run 77, counters after [77, 76, 1, 12, 3, 11], the item commit, one item in progress, no model call, a new fingerprint",
      FACTS["run"] == 77 and FACTS["counters_after"] == [77, 76, 1, 12, 3, 11] and I["total"] == 62 and I["done"] == 20 and I["tally"]["IN_PROGRESS"] == 1
      and FACTS["calls"]["calls"]["used"] == 0 and len(FP) == 12 and FP != FACTS["fingerprints_before"], (FACTS["run"], FACTS["counters_after"]))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is a records commit on main with a clean tree, above the item commit and the records of run 76", git("branch", "--show-current").strip() == "main"
      and not git("status", "--porcelain").strip() and git("log", "-3", "--format=%h").split()[1:] == [CODE, PREV], head)
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(head))
check("the records commit touches the ledger, the archive and the lessons only",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"])
check("the item commit touches exactly the files of the facts list", sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted(FACTS["files"]))
num = {parts[2]: (int(parts[0]), int(parts[1])) for parts in (line.split("\t") for line in git("diff", "--numstat", "HEAD~1", "HEAD").strip().split("\n"))}
led, arc, les = (num[name] for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"))
OLD_LESSONS = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LESSONS.md").replace("\r\n", "\n")
numbered = lambda text: [line for line in text.split("\n") if re.match(r"^\d+\. ", line)]
check("numstat of the records commit: ledger adds as many lines as it replaces, archive only gains, the lessons gain exactly the new lesson lines",
      led[0] == led[1] and arc[1] == 0 and arc[0] >= 3 and les[1] == 0 and les[0] == len(numbered(LESSONS)) - len(numbered(OLD_LESSONS)), (led, arc, les))
# --- the ledger ---
row = next(line for line in L if line.startswith("| Lượt trước |"))
check("«Lượt trước»: day, start, end, the item in progress, the item commit", row.startswith(
    f"| Lượt trước | Lượt định kỳ {LABELS['DAY']}, {STARTED} đến {AT}: `AD-56` (IN_PROGRESS), không gọi mô hình. Mã của bộ nhận webhook đầu tiên trong sandbox (commit `{CODE}`)"), row[:150])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), FACTS["counters_after"]):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("items row: 62 items, DONE 20, OPEN 38, IN_PROGRESS 1, BLOCKED 3, unchanged", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 20, OPEN 38, IN_PROGRESS 1, BLOCKED 3 (" in LEDGER
      and next(line for line in L if line.startswith("| Hạng mục của vòng tự động |")) == next(line for line in OLD_LEDGER.split("\n") if line.startswith("| Hạng mục của vòng tự động |")))
progress = re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
r56 = next(line for line in L if line.startswith("| AD-56 |"))
check("exactly one item row is IN_PROGRESS (AD-56) and it names the item commit", progress == ["AD-56"] and f"Mã của hạng mục ở `{CODE}`" in r56, progress)
h = [n for n, line in enumerate(L) if line.startswith("### AD-56 · ")]
fields = {int(re.match(r"^\| (\d+)\. ", L[n]).group(1)): L[n] for n in range(h[0], h[0] + 30) if re.match(r"^\| \d+\. ", L[n])} if h else {}
check("the sheet of AD-56 keeps its fifteen fields in section 8", len(h) == 1 and sorted(fields) == list(range(1, 16)) and L[h[0] + 24].startswith("## 9. Milestone hiện tại và tiêu chí"))
check("five fields of the sheet carry the progress of this run",
      f"Tiến độ lượt {AT} ngày {DMY}" in fields.get(10, "") and f"`{FP}`" in fields.get(10, "") and "Chốt ở lượt 77: cài đặt giao dịch" in fields.get(9, "")
      and "Kết quả lượt 77: `tests/test_webhooks.py` có 5 hàm" in fields.get(11, "") and "Thêm lượt 77:" in fields.get(14, "") and "Bàn giao từ lượt 77:" in fields.get(15, ""))
hm = next(line for line in L if line.startswith("| Hạng mục đang làm |"))
check("«Hạng mục đang làm»: AD-56 with the item commit, the rest named, next run by code", hm.startswith(f"| Hạng mục đang làm | `AD-56` đang làm (IN_PROGRESS), mã ở `{CODE}` (lượt {AT} ngày {DMY})")
      and "còn giao diện cho đúng người nhận, tài liệu của module, dòng mới của ma trận cho dòng 5" in hm and "lượt 78 lấy khóa bằng mã `AD-56`" in hm)
cp = next(line for line in L if line.startswith("**Checkpoint cho lượt kế"))
check("checkpoint: written in this run, run 78 continues AD-56 with the UI, the module document and the matrix row, names r77.py and r76.py once each, keeps its last clause",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DMY}).** Việc ưu tiên: lượt 78 lấy khóa bằng mã `AD-56` (đang IN_PROGRESS; mã ở `{CODE}`)") and "`docs/WEBHOOK-RECEIVER.md`" in cp
      and cp.count("$W/tmp/r77.py") == 1 and cp.count("$W/tmp/r76.py") == 1 and "(mã, migration, phép thử, tài liệu module) commit riêng trước guard" in cp
      and cp.endswith("nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
lich = next(line for line in L if line.startswith("| Lịch |"))
check("«Lịch»: the schedule still reported paused in runs 74 to 77; the tenth review at the head of run 82",
      "`enabled` 0, trạng thái `paused`" in lich and "ở đầu bốn lượt 74, 75, 76 và 77 liên tiếp" in lich and "lần thứ 10 mở ở đầu lượt 82" in lich and "lần thứ 10 mở ở đầu lượt 82" in lich and "lần kế ở đầu lượt 97" in lich)
san = next(line for line in L if line.startswith("| Sàn test |"))
check("«Sàn test»: new head with the tree, the time and the new numbers",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DMY} trên cây `{CODE}`")
      and f"{D['passed'] + D['skipped']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in san and "Trước đó, lượt" in san, san[:200])
kt = next(line for line in L if line.startswith("| Kiểm thử |"))
check("«Kiểm thử»: the default numbers of this run", kt.startswith(f"| Kiểm thử | Mặc định {D['passed'] + D['skipped']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {DMY}, cây `{CODE}`;"), kt[:200])
fpr = next(line for line in L if line.startswith("| Fingerprint runtime |"))
check("the fingerprint row names the new fingerprint, the count of the lock file and the earlier one",
      f"fingerprint mới nhất `{FP}`" in fpr and f"{FACTS['fingerprint_count']} fingerprint trong tệp khóa" in fpr and "`17de091a4f70` ghi ở lượt 11:44" in fpr)
a10, b10 = LEDGER.index("## 10. Việc thuộc chủ dự án"), LEDGER.index("## 11. Rủi ro và blocker")
o10, p10 = OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"), OLD_LEDGER.index("## 11. Rủi ro và blocker")
check("section 10 of the ledger is not changed", LEDGER[a10:b10] == OLD_LEDGER[o10:p10])
vk = next(line for line in L if line.startswith("| Việc kế |"))
check("«Việc kế»: the item has its code, the rest is named, the model list names r77.py", f"đã có mã ở `{CODE}`" in vk and "việc kế: giao diện cho đúng người nhận với hành trình duyệt" in vk and vk.count("$W/tmp/r77.py") == 1
      and "Việc kế: phần còn lại của `AD-56` (giao diện, tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab)" in vk)
check("the run table of the ledger names this run with the item commit", f"Lượt {FACTS['run']} ({AT}): mã của bộ nhận webhook của AD-56 (`{CODE}`)" in next(line for line in L if line.startswith("| Kế tiếp |")))
# --- the code ---
tests = (repo / "tests" / "test_webhooks.py").read_text(encoding="utf-8")
check("the test file has as many functions as field 11 of the sheet says, and the module and its migration carry the system actor",
      len(re.findall(r"^def test_", tests, re.M)) == int(re.search(r"`tests/test_webhooks.py` có (\d+) hàm", fields[11]).group(1)) and 'RECEIVER = "webhook-receiver"' in (repo / "app" / "webhooks.py").read_text(encoding="utf-8")
      and (repo / "migrations" / "webhooks" / "001_receiver.sql").exists() and "webhook-receiver" in (repo / "migrations" / "webhooks" / "001_receiver.sql").read_text(encoding="utf-8"))
for name, needle in (("migrations/apply.py", "amc_acl.webhook_versions"), ("app/database.py", "webhooks_installed(conn)"), ("app/main.py", "app.include_router(webhook_receive_router)")):
    check(f"{name} registers the webhook line", needle in (repo / name).read_text(encoding="utf-8"))
# --- the archive ---
j = [n for n, line in enumerate(A) if line.startswith(f"| 2026-12-13, {STARTED} đến {AT} | AD-56 |")]
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, the first data row of the run table, names the item commit", len(j) == 1 and j[0] == t + 2 and A[j[0]].count("|") == 7 and f"`{CODE}`" in A[j[0]], (j, t))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("one new decision on top of the decision table: the system actor of the receiver", A[dt + 2].startswith(f"| {DMY} | Bộ nhận webhook ghi sự kiện và hiệu ứng với tên hệ thống `webhook-receiver`") and A[dt + 2].count(" | ") == 5 and "webhook-receiver" not in A[dt + 3])
mt = next(n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |"))
check("two measurement rows on top of the measurement table: the default suite, then the test file on the lab",
      A[mt + 2].startswith(f"| Bộ mặc định trên SQLite, cây `{CODE}`, lượt {AT} ngày {DMY} | {D['passed'] + D['skipped']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua") and f"`{FP}`" in A[mt + 2]
      and A[mt + 3].startswith(f"| `tests/test_webhooks.py` trên PostgreSQL lab (`AMC_TEST_PG=1`), cây chưa commit `{CODE}`, lượt {AT} ngày {DMY} | 8 đạt, 1 bỏ qua"))
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
check("the archive from part E to its end (closed sheets, schedule proofs, proposals) is not changed", ARCHIVE[ARCHIVE.index("## E."):] == OLD_ARCHIVE[OLD_ARCHIVE.index("## E."):])
numbers = [int(re.match(r"^(\d+)\. ", line).group(1)) for line in numbered(LESSONS)]
OLD_MAX = max(int(re.match(r"^(\d+)\. ", line).group(1)) for line in numbered(OLD_LESSONS))
check("lessons: exactly one new lesson, numbered after the last one, about reading the answer before the commit",
      max(numbers) == OLD_MAX + 1 == len(numbers) and f"{OLD_MAX + 1}. Một đường trả về mới của một route cũng phải đọc câu trả lời" in LESSONS)
# --- the logs ---
check("red before the code, then green on SQLite and on the lab", "ImportError: cannot import name 'webhooks'" in log("AD-56b-red.log") and "3 passed, 6 skipped" in log("AD-56b-green-5.log")
      and "8 passed, 1 skipped" in log("AD-56b-lab-3.log") and "2 failed, 6 passed, 1 skipped" in log("AD-56b-lab-1.log") and "1 failed, 7 passed, 1 skipped" in log("AD-56b-lab-2.log"))
check("widths, inventory, ruff, runtime lock and the lab migrate", "RESULT: all character columns hold their longest value" in log("AD-56b-widths-2.log") and "1 passed" in log("AD-56b-inventory.log")
      and "All checks passed!" in log("AD-56b-ruff-3.log") and "RESULT: APPROVED" in log("AD-56b-lock-check-final.log") and "Migrations and releases are current." in log("AD-56b-migrate-1.log"))
default = log("AD-56b-default.log")
check("default suite log: the item tree clean, the verdict, exit 0", f"tree {CODE} uncommitted=0" in default and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in default
      and "pytest exit=0" in default and D["exit"] == 0)
scan = log("AD-56b-token-scan.log")
check("token scan clean; the token lives in one log only", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-56b-run-begin.out']" in scan)
release = log("AD-56b-release.log")
check("release log: HEAD equals the backup, released with run-end, no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "trùng khít: yes" in release)
pre = log("AD-56b-prelock.log")
check("pre-lock checks: prompt identical to its copy, schedule reported paused, fingerprint approved before the code", pre.count("IDENTICAL") == 1 and "enabled: 0 | status: paused" in pre and "RESULT: APPROVED" in pre)
check("no model call in this run", FACTS["calls"]["calls"] == {"before": 0, "after": 0, "used": 0})
guard = log("AD-56b-guard.log")
check("guard: protected sections identical to HEAD, counters and items", f"counters {FACTS['counters_after']} | items 62 | DONE 20" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and f"archive numstat: 0 removed, {arc[0]} added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-56b-shape.log")
check("shape check: no unterminated row in the three files; the new archive row has six cells", all(f"unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
