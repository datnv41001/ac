"""Run 78, read-only: the records read back from the committed files and compared with the facts (closing-facts-78.json, the time
labels, Git, the backup and the logs). Each check prints «ok» or «FAILED»; the last line is the count. Every count is read from
a file; none is typed here.
Usage: r78_spotcheck.py <repo> <W>"""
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


FACTS = json.loads((W / "evidence" / "AD-56" / "closing-facts-78.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in log("AD-56c-labels.txt").split("\n") if "=" in line)
DMY = f"{LABELS['DAY'][8:10]}/{LABELS['DAY'][5:7]}/{LABELS['DAY'][:4]}"
AT, STARTED, RELEASE = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"]
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
LESSONS = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n")
OLD_LEDGER = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
L, A = LEDGER.split("\n"), ARCHIVE.split("\n")
D, I, CODE, FIRST, PREV, FP = FACTS["default"], FACTS["items"], FACTS["code"], FACTS["first"], FACTS["prev"], FACTS["fingerprint"]
check("facts file: run 78, counters after [78, 77, 1, 12, 4, 12], the item commit, one item in progress, no model call, the fingerprint unchanged",
      FACTS["run"] == 78 and FACTS["counters_after"] == [78, 77, 1, 12, 4, 12] and I["total"] == 62 and I["done"] == 20 and I["tally"]["IN_PROGRESS"] == 1
      and FACTS["calls"]["calls"]["used"] == 0 and FP == "93486ec4bc28" and FACTS["fingerprint_count"] == 195, (FACTS["run"], FACTS["counters_after"]))
head = git("rev-parse", "--short", "HEAD").strip()
check("HEAD is a records commit on main with a clean tree, above the item commit and the records of run 77", git("branch", "--show-current").strip() == "main"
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
prev_row = row(LEDGER, "| Lượt trước |")
check("«Lượt trước»: day, start, end, the item in progress, the item commit", prev_row.startswith(
    f"| Lượt trước | Lượt định kỳ {LABELS['DAY']}, {STARTED} đến {AT}: `AD-56` (IN_PROGRESS), không gọi mô hình. Giao diện của bộ nhận webhook (commit `{CODE}`)"), prev_row[:150])
for label, value in zip(("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
                         "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"), FACTS["counters_after"]):
    check(f"counter «{label}» = {value}", bool(re.search(r"^\| " + re.escape(label) + rf" \| {value} \| ", LEDGER, re.M)))
check("items row: 62 items, DONE 20, OPEN 38, IN_PROGRESS 1, BLOCKED 3, unchanged", "| Hạng mục của vòng tự động | 62 hạng mục (AD-00 đến AD-61): DONE 20, OPEN 38, IN_PROGRESS 1, BLOCKED 3 (" in LEDGER
      and row(LEDGER, "| Hạng mục của vòng tự động |") == row(OLD_LEDGER, "| Hạng mục của vòng tự động |"))
progress = re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
r56 = row(LEDGER, "| AD-56 |")
check("exactly one item row is IN_PROGRESS (AD-56) and it names the item commit and the page commit", progress == ["AD-56"] and f"Mã của hạng mục ở `{FIRST}`" in r56 and f"Giao diện của hạng mục ở `{CODE}`" in r56, progress)
h = [n for n, line in enumerate(L) if line.startswith("### AD-56 · ")]
fields = {int(re.match(r"^\| (\d+)\. ", L[n]).group(1)): L[n] for n in range(h[0], h[0] + 30) if re.match(r"^\| \d+\. ", L[n])} if h else {}
check("the sheet of AD-56 keeps its fifteen fields in section 8", len(h) == 1 and sorted(fields) == list(range(1, 16)) and L[h[0] + 24].startswith("## 9. Milestone hiện tại và tiêu chí"))
check("four fields of the sheet carry this run and field 9 does not",
      f"Tiến độ lượt {AT} ngày {DMY}: giao diện cho đúng người nhận" in fields.get(10, "") and f"Kết quả lượt {FACTS['run']}: `tests/browser_webhooks.py` có" in fields.get(11, "")
      and f"Thêm lượt {FACTS['run']}:" in fields.get(14, "") and f"Bàn giao từ lượt {FACTS['run']}:" in fields.get(15, "") and f"lượt {FACTS['run']}" not in fields.get(9, ""))
hm = row(LEDGER, "| Hạng mục đang làm |")
check("«Hạng mục đang làm»: AD-56 with both commits, the rest named, next run by code", hm.startswith(
    f"| Hạng mục đang làm | `AD-56` đang làm (IN_PROGRESS), mã ở `{FIRST}` và giao diện ở `{CODE}` (lượt {AT} ngày {DMY})")
    and "còn tài liệu của module, dòng mới của ma trận cho dòng 5" in hm and f"lượt {FACTS['review']['next_run']} lấy khóa bằng mã `AD-56`" in hm)
cp = row(LEDGER, "**Checkpoint cho lượt kế")
check("checkpoint: written in this run, the next run continues AD-56 with the module document, the matrix row and the closing, names r78.py and r77.py once each, keeps its last clause",
      cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DMY}).** Việc ưu tiên: lượt {FACTS['review']['next_run']} lấy khóa bằng mã `AD-56` (đang IN_PROGRESS; mã ở `{FIRST}`, giao diện ở `{CODE}`)")
      and "`docs/WEBHOOK-RECEIVER.md`" in cp and "«Thách thức dành cho người phản biện»" in cp and cp.count("$W/tmp/r78.py") == 1 and cp.count("$W/tmp/r77.py") == 1
      and "(mã, migration, phép thử, tài liệu module) commit riêng trước guard" in cp and "nếu `APPROVABLE` thì `append --reason` (tệp dưới `app/static` không nằm trong fingerprint" in cp
      and cp.endswith("nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
lich = row(LEDGER, "| Lịch |")
check("«Lịch»: the schedule still reported paused in runs 74 to 78; the tenth review at the head of run 82",
      "`enabled` 0, trạng thái `paused`" in lich and "ở đầu năm lượt 74, 75, 76, 77 và 78 liên tiếp" in lich and "trong khi cả năm lượt vẫn được kích hoạt" in lich
      and "lần thứ 10 mở ở đầu lượt 82" in lich and "lần kế ở đầu lượt 97" in lich)
san = row(LEDGER, "| Sàn test |")
check("«Sàn test»: new head with the tree, the time and the same numbers",
      san.startswith(f"| Sàn test | Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DMY} trên cây `{CODE}`")
      and f"{D['passed'] + D['skipped']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt" in san and "không đổi số. Trước đó, lượt" in san, san[:200])
kt = row(LEDGER, "| Kiểm thử |")
check("«Kiểm thử»: the default numbers of this run", kt.startswith(f"| Kiểm thử | Mặc định {D['passed'] + D['skipped']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {DMY}, cây `{CODE}`;"), kt[:200])
fpr = row(LEDGER, "| Fingerprint runtime |")
check("the fingerprint row is unchanged and still names the newest fingerprint", fpr == row(OLD_LEDGER, "| Fingerprint runtime |") and f"fingerprint mới nhất `{FP}`" in fpr)
a10, b10 = LEDGER.index("## 10. Việc thuộc chủ dự án"), LEDGER.index("## 11. Rủi ro và blocker")
o10, p10 = OLD_LEDGER.index("## 10. Việc thuộc chủ dự án"), OLD_LEDGER.index("## 11. Rủi ro và blocker")
check("section 10 of the ledger is not changed", LEDGER[a10:b10] == OLD_LEDGER[o10:p10])
vk = row(LEDGER, "| Việc kế |")
check("«Việc kế»: the item has its code and its page, the rest is named, the model list names r78.py", f"đã có mã ở `{FIRST}` và giao diện ở `{CODE}`" in vk and "việc kế: tài liệu của module, dòng mới của ma trận cho dòng 5" in vk
      and vk.count("$W/tmp/r78.py") == 1 and "Việc kế: phần còn lại của `AD-56` (tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab)" in vk)
check("the run table of the ledger names this run with the page commit", f"Lượt {FACTS['run']} ({AT}): giao diện của bộ nhận webhook của AD-56 (`{CODE}`)" in row(LEDGER, "| Kế tiếp |"))
# --- the code ---
tests = (repo / "tests" / "browser_webhooks.py").read_text(encoding="utf-8")
check("the journey file has as many test functions as field 11 of the sheet says", len(re.findall(r"^def test_", tests, re.M)) == int(re.search(r"`tests/browser_webhooks.py` có (\d+) hàm", fields[11]).group(1)))
html = (repo / "app" / "static" / "index.html").read_text(encoding="utf-8")
check("the page is registered once in the shell: stylesheet, script, link, section", html.count('href="/static/webhook-desk.css"') == 1 and html.count('src="/static/webhook-desk.js"') == 1
      and html.count('data-route="webhooks"') == 1 and 'class="nav staff-nav" aria-label="Điểm nhận webhook và sự kiện"' in html and html.count('id="webhook-desk"') == 1)
app = (repo / "app" / "static" / "app.js").read_text(encoding="utf-8")
check("the page is wired once in the app script and its icon exists", app.count("createWebhookDesk(api)") == 1 and app.count("webhookDesk.scope(state.tenantId,state.role,state.userId);") == 1
      and (repo / "app" / "static" / "interface-icons.svg").read_text(encoding="utf-8").count('<symbol id="webhooks"') == 1)
screens = (repo / "app" / "static" / "screens.js").read_text(encoding="utf-8")
check("a client contact is not allowed to the page: the whitelist of the screens is unchanged", "if (role === 'client_viewer') return ['reviews','workforce','account','support','commercial','influence'].includes(view);" in screens
      and "webhooks" not in screens)
desk = (repo / "app" / "static" / "webhook-desk.js").read_text(encoding="utf-8")
check("the page writes text only as text, asks nothing for a client contact, and drops the secret when its panel closes", "innerHTML" not in desk and "section.hidden=!t || r==='client_viewer'" in desk
      and "panel.hidden=true;panel.replaceChildren();" in desk and "r==='client_viewer')return;" in desk)
# --- the archive ---
j = [n for n, line in enumerate(A) if line.startswith(f"| 2026-12-13, {STARTED} đến {AT} | AD-56 |")]
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row: one, six cells, the first data row of the run table, names the item commit", len(j) == 1 and j[0] == t + 2 and A[j[0]].count("|") == 7 and f"`{CODE}`" in A[j[0]], (j, t))
dt = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
check("one new decision on top of the decision table: the page keeps the secret only in its panel", A[dt + 2].startswith(f"| {DMY} | Trang điểm nhận webhook giữ bí mật ký chỉ trong một bảng tạm trên trang")
      and A[dt + 2].count(" | ") == 5 and "bảng tạm trên trang" not in A[dt + 3])
mt = next(n for n, line in enumerate(A) if line.startswith("| Bộ test | Kết quả |"))
check("two measurement rows on top of the measurement table: the default suite, then the browser journey",
      A[mt + 2].startswith(f"| Bộ mặc định trên SQLite, cây `{CODE}`, lượt {AT} ngày {DMY} | {D['passed'] + D['skipped']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua") and FP in A[mt + 2]
      and A[mt + 3].startswith(f"| `tests/browser_webhooks.py` trên Chromium") and f"{FACTS['pictures']} tấm" in A[mt + 3])
OLD_ARCHIVE = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
check("the archive from part E to its end (closed sheets, schedule proofs, proposals) is not changed", ARCHIVE[ARCHIVE.index("## E."):] == OLD_ARCHIVE[OLD_ARCHIVE.index("## E."):])
numbers = [int(re.match(r"^(\d+)\. ", line).group(1)) for line in numbered(LESSONS)]
OLD_MAX = max(int(re.match(r"^(\d+)\. ", line).group(1)) for line in numbered(OLD_LESSONS))
check("lessons: exactly one new lesson, numbered after the last one, about looking at the pictures",
      max(numbers) == OLD_MAX + 1 == len(numbers) and f"{OLD_MAX + 1}. Kiểm tra tự động của một màn hình không thay được việc xem ảnh" in LESSONS)
# --- the evidence ---
shots = sorted((W / "evidence" / "AD-56" / "browser-committed").glob("*.png"))
obs = json.loads((W / "evidence" / "AD-56" / "browser-committed" / "browser-observations.json").read_text(encoding="utf-8"))
check("evidence: 18 pictures (three states, three widths, two themes) and one observation file with 18 readings and three timings",
      len(shots) == FACTS["pictures"] == 18 and len({p.name.rsplit("-", 1)[0] for p in shots}) == 9 and len(obs["readings"]) == 18 and len(obs["steps"]) == 3
      and min(r["minimum_ratio"] for r in obs["readings"]) == FACTS["ratio"] and obs["browser"] == FACTS["browser"], (len(shots), len(obs["readings"])))
# --- the logs ---
check("red without the page, red twice on the test, green at the third attempt, green on the committed tree",
      'waiting for locator("#webhook-title")' in log("AD-56c-journey-red.log") and "1 failed" in log("AD-56c-journey-red.log") and "2 failed" in log("AD-56c-journey-attempt1.log")
      and "1 failed, 1 passed" in log("AD-56c-journey-attempt2.log") and "2 passed" in log("AD-56c-journey-attempt3.log") and "3 passed" in log("AD-56c-journeys-committed.log"))
check("ruff and the runtime lock", "All checks passed!" in log("AD-56c-ruff-3.log") and "RESULT: APPROVED" in log("AD-56c-lock-check-before.log") and "RESULT: APPROVED" in log("AD-56c-baseline.log"))
default = log("AD-56c-default.log")
check("default suite log: the item tree clean, the verdict, exit 0", f"tree {CODE} uncommitted=0" in default and f"{D['passed']} passed, {D['skipped']} skipped, {D['subtests']} subtests passed" in default
      and "pytest exit=0" in default and D["exit"] == 0)
scan = log("AD-56c-token-scan.log")
check("token scan clean; the token lives in one log only", "SCAN clean" in scan and "files holding the token 1 ['logs/AD-56c-run-begin.out']" in scan)
release = log("AD-56c-release.log")
check("release log: HEAD equals the backup, released with run-end, no lock left", f"nhả khóa lúc {RELEASE} bằng run-end" in release and "run lock: none" in release and "trùng khít: yes" in release)
pre = log("AD-56c-prelock.log")
check("pre-lock checks: prompt identical to its copy, schedule reported paused", pre.count("IDENTICAL") == 1 and "enabled: 0 | status: paused" in pre)
check("no model call in this run", FACTS["calls"]["calls"] == {"before": 0, "after": 0, "used": 0})
guard = log("AD-56c-guard.log")
check("guard: protected sections identical to HEAD, counters and items", f"counters {FACTS['counters_after']} | items 62 | DONE 20" in guard and "protected ledger sections identical to HEAD: 6" in guard
      and f"archive numstat: 0 removed, {arc[0]} added" in guard and "token and secret scan of the diff: clean" in guard)
shape = log("AD-56c-shape.log")
check("shape check: no unterminated row in the three files; the new archive row has six cells", all(f"unterminated': 0" in part for part in re.findall(r" now \{[^}]*\}", shape)) and "new A row cells: 6" in shape)
failed = [name for name, ok in results if not ok]
print(f"RESULT: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
