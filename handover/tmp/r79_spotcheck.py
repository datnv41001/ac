"""Run 79, read-only: the records read back from the committed files and compared with the facts (closing-facts-79.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count. Every count is read from
a file; none is typed here.
Usage: r79_spotcheck.py <repo> <W>"""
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


EVIDENCE = W / "evidence" / "AD-56"
FACTS = json.loads((EVIDENCE / "closing-facts-79.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (EVIDENCE / "labels-79.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
DMY = f"{LABELS['DAY'][8:10]}/{LABELS['DAY'][5:7]}/{LABELS['DAY'][:4]}"
AT, STARTED, RELEASE = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"]
CDAY = FACTS["day"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
D, I, CODE, PREV, FPF, CA, CB = FACTS["default"], FACTS["items"], FACTS["code"], FACTS["prev"], FACTS["fingerprints"], FACTS["counters_after"], FACTS["counters_before"]
check("facts file: run 79, counters after, the item commit, no item in progress, no model call, two fingerprints",
      FACTS["run"] == 79 and CA == [CB[0] + 1, CB[1] + 1, CB[2], CB[3], CB[4] + 1, CB[5] + 1] and CB == [78, 77, 1, 12, 4, 12] and I["total"] == 62 and I["done"] == 21
      and I["tally"].get("IN_PROGRESS", 0) == 0 and I["tally"].get("DONE") == 21 and FACTS["calls"]["calls"]["used"] == 0 and FPF["count"] == 197 and len(FPF["first"]) == len(FPF["last"]) == 12, (FACTS["run"], CA))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is a records commit on main with a clean tree, above the item commit and the records of run 78", git("branch", "--show-current").strip() == "main"
      and not git("status", "--porcelain").strip() and git("log", "-3", "--format=%h").split() == [head, CODE, PREV], head)
check("backup/HEAD.txt equals HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(head))
check("the records commit touches the ledger and the archive only", sorted(git("show", "--name-only", "--format=", "HEAD").split()) == ["docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md"])
FILES = sorted(["app/webhooks.py", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md", "docs/AMC-THREAT-MODEL-STAGE3.md", "docs/WEBHOOK-RECEIVER.md", "migrations/registry-runtime.lock.json", "tests/test_webhooks.py"])
check("the item commit touches exactly the six files of the item", sorted(git("show", "--name-only", "--format=", CODE).split()) == FILES)
num = {parts[2]: (int(parts[0]), int(parts[1])) for parts in (line.split("\t") for line in git("diff", "--numstat", "HEAD~1", "HEAD").strip().split("\n"))}
led, arc = num["docs/AMC-AUTO-DEV-LEDGER.md"], num["docs/AMC-AUTO-DEV-ARCHIVE.md"]
check("numstat of the records commit: the ledger loses the sheet, the archive only gains", led[0] < led[1] and arc[1] == 0 and arc[0] >= 3, (led, arc))
# --- the ledger ---
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước»: day, start, end, the item closed, the item commit", prev_row.startswith(
    f"| Lượt trước | Lượt định kỳ {LABELS['DAY']}, {STARTED} đến {AT}: `AD-56` (đóng), không gọi mô hình.") and f"commit `{CODE}`" in prev_row, prev_row[:150])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), CA):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("items row: 62 items, DONE 21, OPEN 38, IN_PROGRESS 0, BLOCKED 3",
      "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 21, OPEN 38, IN_PROGRESS 0, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in LEDGER)
progress = re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
r56 = row(LEDGER, "| AD-56 |")
check("no item row is IN_PROGRESS; the row of AD-56 is DONE and names the item commit and the document", not progress and r56.endswith("| DONE |")
      and f"hai phép thử hồi quy ở `{CODE}`" in r56 and "`docs/WEBHOOK-RECEIVER.md`" in r56, progress)
check("the sheet of AD-56 left section 8", "### AD-56 · " not in LEDGER)
hm = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: nothing in progress, AD-56 closed, the next run opens AD-58", hm.startswith("| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: `AD-56`")
      and f"đóng ở mức L3 trong lab ở lượt {AT} ngày {CDAY}" in hm and "lượt 80 lấy khóa bằng mã `AD-58` và mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã" in hm)
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: written in this run, the next run opens AD-58 by its sheet, names r79.py once, keeps its first and last clauses",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {CDAY}).** Việc ưu tiên: lượt 80 lấy khóa bằng mã `AD-58` (không còn hạng mục IN_PROGRESS; AD-56 đóng ở mức L3 trong lab ở lượt {AT} ngày {CDAY})")
      and "TRƯỚC khi viết mã" in cp and "`| AD-58 |` của mục 7" in cp and cp.count("$W/tmp/r79.py") == 1 and "(mã, migration, phép thử, tài liệu module) commit riêng trước guard" in cp
      and "Lịch: ở đầu sáu lượt 74, 75, 76, 77, 78 và 79 liên tiếp" in cp and "Đầu lượt 80 nếu vẫn báo như vậy" in cp and cp.endswith("nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
lich = row(LEDGER, "| Lịch |")
check("«Lịch»: checked at 23:58 on 13/12, the schedule reported paused in runs 74 to 79, seventy-nine runs with the lock and seventy-eight with progress",
      "(lần kiểm gần nhất 13/12/2026 lúc 23:58)" in lich and "ở đầu sáu lượt 74, 75, 76, 77, 78 và 79 liên tiếp" in lich and "trong khi cả sáu lượt vẫn được kích hoạt và tới" in lich
      and "(lượt này mở lúc 23:58, 6 phút sau khi lượt 78 nhả khóa lúc 23:51:53)" in lich and "Bảy mươi chín lượt định kỳ có khóa tính đến lượt này; trong đó bảy mươi tám lượt có tiến triển" in lich
      and "lần thứ 10 mở ở đầu lượt 82" in lich and "lần kế ở đầu lượt 97" in lich)
san = row(LEDGER, "| Sàn test |")
check("«Sàn test»: new head with the tree, the time, the numbers and the reason of the floor", san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {CDAY} trên cây `{CODE}`")
      and f"{D['passed'] + D['skipped']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in san
      and "So với sàn trước đó (715 đạt, 426 bỏ qua): thêm 1 đạt và 3 bỏ qua" in san and "Trước đó, lượt 23:08 ngày 13/12/2026 trên cây `6818319`" in san, san[:200])
print(f"{'NOTE' if 'trên cây `9fa285f`' not in san else 'ok  '} | the chain of «Sàn test» names the floor of run 78 (tree 9fa285f): {'it does not; the closing of run 79 replaced that sentence; the number is in archive part D (row of run 78) and in field 11 of the sheet of AD-56; restore the sentence at the next records write' if 'trên cây `9fa285f`' not in san else 'yes'}")
check("the floor of run 78 is still recorded in archive part D", any(line.startswith("| Bộ mặc định trên SQLite, cây `9fa285f`, lượt 23:51 ngày 13/12/2026 | 1141 thu thập, 715 đạt, 426 bỏ qua") for line in A))
kt = row(LEDGER, "| Kiểm thử |")
check("«Kiểm thử»: the default numbers of this run", kt.startswith(f"| Kiểm thử | Mặc định {D['passed'] + D['skipped']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {CDAY}, cây `{CODE}`;"), kt[:200])
fpr = row(LEDGER, "| Fingerprint runtime |")
check("the fingerprint row names the newest fingerprint, the first of this run and the count", fpr != row(OLD_LEDGER, "| Fingerprint runtime |")
      and f"fingerprint mới nhất `{FPF['last']}` ghi ở lượt {FPF['at'][1]} ngày {CDAY}" in fpr and f"`{FPF['first']}` ở lượt {FPF['at'][0]} cùng ngày" in fpr and f"{FPF['count']} fingerprint trong tệp khóa" in fpr)
a10, b10 = LEDGER.index("## 10. Việc thuộc chủ dự án"), LEDGER.index("## 11. Rủi ro và blocker")
o10, p10 = OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"), OLD_LEDGER.index("## 11. Rủi ro và blocker")
check("section 10 of the ledger is not changed", LEDGER[a10:b10] == OLD_LEDGER[o10:p10])
vk = row(LEDGER, "| Việc kế |")
check("«Việc kế»: AD-56 closed with the item commit, the next item opens by its sheet, the model list names r79.py once",
      f"đóng ở mức L3 trong lab ở lượt {AT} ngày {CDAY}: mã ở `6818319`" in vk and f"hai sửa đổi của bộ nhận ở `{CODE}`" in vk and vk.count("$W/tmp/r79.py") == 1
      and "Việc kế: mở `AD-58` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-57, AD-60, AD-59" in vk and "đang làm (IN_PROGRESS)" not in vk)
check("the run table of the ledger names this run with the item commit", f"Lượt 79 ({AT}): tài liệu module `docs/WEBHOOK-RECEIVER.md`" in row(LEDGER, "| Kế tiếp |") and f"đóng AD-56 ở mức L3 trong lab (`{CODE}`)" in row(LEDGER, "| Kế tiếp |"))
check("section 11: the risk row of the matrix and the risk row of the receiver carry this run",
      "dòng 5 có phép thử từ lượt 79 ngày 14/12/2026" in row(LEDGER, "| Hai dòng của ma trận còn phần chưa có phép thử") and "| Chủ dự án quyết AD-52; phần dòng 5 đã có phép thử (AD-56 đóng) |" in row(LEDGER, "| Hai dòng của ma trận còn phần chưa có phép thử")
      and row(LEDGER, "| Bộ nhận webhook ở sandbox (AD-56").endswith(f"Phần sandbox đóng ở mức L3 trong lab ở lượt {AT} ngày {CDAY} (AD-56); dòng này còn mở cho phần nhà cung cấp thật và kho bí mật. |"))
check("section 9 and 12: M3, the stage, the value and the testing rows speak of the closed item",
      f"AD-56 đóng ở mức L3 trong lab ở lượt {AT} ngày {CDAY}; việc hiện tại là AD-58" in row(LEDGER, "**M3 chốt lúc 01:00 ngày")
      and f"AD-56 (bộ nhận webhook đầu tiên trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {CDAY}; việc hiện tại là AD-58, rồi AD-57, AD-60, AD-59" in row(LEDGER, "| Giai đoạn |")
      and "trừ phần còn thiếu của một dòng đã có hạng mục (trường hợp tenant tạm ngưng của dòng 6, AD-52)" in row(LEDGER, "| Giá trị đang tạo |"))
# --- the code and the documents ---
tests = (repo / "tests" / "test_webhooks.py").read_text(encoding="utf-8")
names = re.findall(r"^def (test_\w+)\(", tests, re.M)
check("the test file has as many functions as the facts say, among them the two regression tests", len(names) == FACTS["doc"]["functions"] == 7
      and "test_two_deliveries_with_the_same_clock_value_keep_their_order_of_arrival" in names and "test_a_delivery_that_loses_the_race_to_its_own_twin_gets_the_twin_s_answer_and_records_nothing_more" in names)
receiver = (repo / "app" / "webhooks.py").read_text(encoding="utf-8")
check("the receiver stamps each event after the newest one of its endpoint and names the endpoint by values read before the write",
      receiver.count("func.max(Received.created_at)") == 1 and receiver.count("enter(db, endpoint_id, tenant_id)") == 1 and "enter(db, endpoint.id, endpoint.tenant_id)" not in receiver
      and "endpoint_id, tenant_id = endpoint.id, endpoint.tenant_id" in receiver and "return 200, prior.first_result" not in receiver)
doc = (repo / "docs" / "WEBHOOK-RECEIVER.md").read_text(encoding="utf-8")
cited = set(re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", doc))
check("the module document: five parts, nine citations that exist, the level and what is not done", sum(1 for line in doc.split("\n") if line.startswith("## ")) == 5
      and len(cited) == len(FACTS["doc"]["cites"]) and [list(x) for x in sorted(cited)] == FACTS["doc"]["cites"] and all(f"def {function}(" in (repo / file).read_text(encoding="utf-8") for file, function in cited)
      and "L3 trong lab" in doc and "Phần chưa làm" in doc and "Một mô hình, một phiên" in doc and "chưa có đánh giá độc lập" in doc)
mraw = (repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes()
mlines = mraw.decode("utf-8").replace("\r\n", "\n").split("\n")
new_row = [line for line in mlines if line.startswith("| 5 (dòng bổ sung sau AD-56) |")]
old_row = [line for line in mlines if line.startswith("| 5 | Failed/replayed webhooks cannot duplicate ad spend, postings, emails or invoices. |")]
check("the matrix: CRLF kept, the original row 5 unchanged, the new row under it with the citations of the facts", mraw.count(b"\r\n") == mraw.count(b"\n") and len(old_row) == 1 and " | Không có | chưa có | " in old_row[0]
      and len(new_row) == 1 and mlines[mlines.index(old_row[0]) + 1] == new_row[0] and re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", new_row[0]) == [tuple(x) for x in FACTS["matrix_cites"]]
      and any(line.startswith("Bổ sung sau AD-56 (lượt 79") for line in mlines))
trow = [line for line in (repo / "docs" / "AMC-THREAT-MODEL-STAGE3.md").read_text(encoding="utf-8").split("\n") if line.startswith("| 5 | ")]
check("the threat model: one row 5 and it cites the webhook test", len(trow) == 1 and "`tests/test_webhooks.py::test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing`" in trow[0])
# --- the archive ---
j = [n for n, line in enumerate(A) if line.startswith(f"| {LABELS['DAY']}, {STARTED} đến {AT} | AD-56 |")]
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, the first data row of the run table, names the item commit", len(j) == 1 and j[0] == t + 2 and A[j[0]].count("|") == 7 and f"`{CODE}`" in A[j[0]], (j, t))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("one new decision on top of the decision table: closing AD-56 after the two fixes", A[dt + 2].startswith(f"| {CDAY} | Đóng AD-56 ở mức L3 trong lab sau khi sửa hai lỗi của bộ nhận")
      and A[dt + 2].count(" | ") == 5 and "sửa hai lỗi của bộ nhận" not in A[dt + 3])
mt = next(n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |"))
check("three measurement rows on top of the measurement table: the default suite, the journey, the test file",
      A[mt + 2].startswith(f"| Bộ mặc định trên SQLite, cây `{CODE}`, lượt {AT} ngày {CDAY} | {D['passed'] + D['skipped']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua")
      and A[mt + 3].startswith("| Hành trình `tests/browser_webhooks.py` (hai hàm) trên Chromium với SQLite, AD-56 |") and A[mt + 4].startswith("| `tests/test_webhooks.py` (7 hàm), cây có hai sửa đổi"))
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
sheets = [n for n, line in enumerate(A) if line.startswith("### AD-56 · ")]
fpart = next(n for n, line in enumerate(A) if line.startswith("## F. Kiểm chứng lịch tự động"))
block = A[sheets[0]:fpart] if sheets else []
check("the closed sheet of AD-56 is in part E once, with its fifteen fields, the closing line, the result and the challenge, right before part F",
      len(sheets) == 1 and sheets[0] > next(n for n, line in enumerate(A) if line.startswith("## E.")) and sum(1 for line in block if re.match(r"^\| \d+\. ", line)) == 15
      and block[2].startswith(f"Đóng ở lượt định kỳ {AT} ngày {CDAY}. Mức đạt: L3 trong lab") and f"Phiếu mở ở commit `{FACTS['opened']}`" in block[2]
      and sum(1 for line in block if line.startswith("**Kết quả.**")) == 1 and sum(1 for line in block if line.startswith("**Thách thức dành cho người phản biện.**")) == 1
      and block[-2].startswith("**Thách thức dành cho người phản biện.**") and block[-1] == "" and A[fpart - 1] == "")
check("the archive after part F (schedule proofs, proposals) is not changed", A[fpart:] == OLD_ARCHIVE.split("\n")[next(n for n, line in enumerate(OLD_ARCHIVE.split("\n")) if line.startswith("## F. Kiểm chứng lịch tự động")):])
check("the lessons file is not changed by this run", git("diff", "--numstat", "HEAD~1", "HEAD", "--", "docs/AMC-AUTO-DEV-LESSONS.md").strip() == "")
# --- the evidence ---
check("evidence: the facts file, the labels, the preview and the release text exist", all((EVIDENCE / name).exists() for name in ("closing-facts-79.json", "labels-79.txt", "preview-79.txt", "release-79.txt")))
# --- the logs ---
def last(name):
    return next((line.strip() for line in reversed(log(name).split("\n")) if re.search(r"^\d+ (passed|failed)", line)), "")


check("the journey went red once before the fixes and green in three runs after them", last("AD-56d-browser.log").startswith("1 failed, 1 passed") and "pytest exit=1" in log("AD-56d-browser.log")
      and all(last(f"AD-56d-browser{n}.log").startswith("2 passed") and "pytest exit=0" in log(f"AD-56d-browser{n}.log") for n in (2, 3, 4)))
check("the test file before the fixes (3 and 6 skipped on SQLite, 8 and 1 skipped on the lab) and after them (4 and 9, 11 and 2)",
      last("AD-56d-webhooks-sqlite.log").startswith("3 passed, 6 skipped") and last("AD-56d-webhooks-lab.log").startswith("8 passed, 1 skipped")
      and last("AD-56d-webhooks4-sqlite.log").startswith(f"{FACTS['last']['sqlite']['passed']} passed, {FACTS['last']['sqlite']['skipped']} skipped")
      and last("AD-56d-webhooks4-lab.log").startswith(f"{FACTS['last']['lab']['passed']} passed, {FACTS['last']['lab']['skipped']} skipped"))
check("the two regression tests were red before their fix: the order test on both branches, the race test on the lab with the expired object",
      last("AD-56d-order-red-sqlite.log").startswith("1 failed, 1 skipped") and last("AD-56d-order-red-lab.log").startswith("2 failed") and last("AD-56d-race-red-lab.log").startswith("1 failed, 1 skipped")
      and "ObjectDeletedError" in log("AD-56d-race-red-lab.log") and "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" in log("AD-56d-order-red-sqlite.log"))
check("the first run after the first fix met the primary key left in the lab by the pinned ids (a red of the test, recorded)", "webhook_events_pkey" in log("AD-56d-webhooks2-lab.log")
      and last("AD-56d-webhooks2-lab.log").startswith("1 failed, 9 passed, 1 skipped") and last("AD-56d-webhooks3-sqlite.log").startswith("1 failed, 3 passed, 9 skipped"))
check("ruff, the two runtime locks, the reading tests on both branches", "All checks passed!" in log("AD-56d-ruff.log")
      and all("RESULT: APPROVED" in log(f"AD-56d-lock-check-{n}.log") for n in ("2", "4")) and all("RESULT: APPROVABLE" in log(f"AD-56d-lock-check-{n}.log") for n in ("1", "3"))
      and last("AD-56d-reading-sqlite.log").startswith("2 passed") and last("AD-56d-reading-lab.log").startswith("2 passed"))
default = log("AD-56d-default.log")
check("default suite log: the item tree with the ledger alone uncommitted, the verdict, exit 0", f"tree {CODE} uncommitted=1" in default and "uncommitted files:  M docs/AMC-AUTO-DEV-LEDGER.md;" in default
      and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in default and "pytest exit=0" in default and D["exit"] == 0)
scan = log("AD-56d-token-scan.log")
check("token scan clean; the token lives in one log only", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-56d-run-begin.out']" in scan)
release = log("AD-56d-release.log")
check("release log: HEAD equals the backup, released with run-end, no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "trùng khít: yes" in release)
pre = log("AD-56d-prelock.log")
check("pre-lock checks: prompt identical to its copy, schedule reported paused", pre.count("IDENTICAL") == 1 and "enabled: 0 | status: paused" in pre)
check("no model call in this run", FACTS["calls"]["calls"] == {"before": 0, "after": 0, "used": 0})
guard = log("AD-56d-guard.log")
check("guard: protected sections identical to HEAD, counters and items", f"counters {CA} | items 62 | DONE 21" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and f"archive numstat: 0 removed, {arc[0]} added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-56d-shape.log")
check("shape check: no unterminated row in the three files; the new archive row has six cells", all(f"unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
