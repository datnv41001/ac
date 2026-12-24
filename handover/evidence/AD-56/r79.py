"""Run 79: the last part of AD-56 and its closing. The item's files (the module document, the matrix row, the threat model's row 5, two
small changes of the webhook receiver, two regression tests, the runtime lock file) are committed on their own before this script runs.
The script grows six fields of the sheet, moves the sheet from ledger section 8 to archive part E with «Kết quả» and «Thách thức dành
cho người phản biện», closes the item, and writes the rows of sections 0, 7, 9, 11 and 12, the journal, one decision, three measurement
rows and the checkpoint for the next run (AD-58 opens by its sheet). --dry --provisional tests the anchors with the expected numbers
of the default suite while that suite still runs; the real write needs the suite's verdict.
Usage: r79.py <repo> <W> <item commit> [--dry] [--provisional]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W, ITEM = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
DRY, PROVISIONAL = "--dry" in sys.argv[4:], "--provisional" in sys.argv[4:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

PREFIX, PREV, NEXT = "AD-56d", "b2528be", "AD-58"
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"
BRIEF = "### AD-56 · "
DOC, TEST, JOURNEY, MATRIX, THREAT = "docs/WEBHOOK-RECEIVER.md", "tests/test_webhooks.py", "tests/browser_webhooks.py", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md", "docs/AMC-THREAT-MODEL-STAGE3.md"
RECEIVER, LOCKFILE = "app/webhooks.py", "migrations/registry-runtime.lock.json"
CHECKPOINT = "**Checkpoint cho lượt kế"
EVIDENCE = W / "evidence" / "AD-56"
c = Closing(repo, W, DRY, "r79")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def d(value):
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mươi" if value == 10 else "mười " + units[value % 10]
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def verdict(name, expect_exit=None):
    """The verdict line of one pytest log; the exit code is checked when the log carries one or when one is expected."""
    text = c.log(name)
    body = text.replace("\r\n", "\n").split("\n")
    line = next((row.strip() for row in reversed(body) if re.search(r"^\d+ (?:passed|failed)", row)), "")
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    code = re.search(r"pytest exit=(\d+)", text)
    if code is not None:
        assert expect_exit is None or int(code.group(1)) == expect_exit, (name, line, code.group(1))
    else:
        assert expect_exit is None, (name, line, "the log carries no exit code")
    c.values.update({d(float(re.search(r"in ([\d.]+)s", line).group(1)))})
    return dict(line=line, seconds=float(re.search(r"in ([\d.]+)s", line).group(1)), **counts)


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def stamp_of(name):
    when = datetime.fromtimestamp((W / "logs" / name).stat().st_mtime)
    return when.strftime("%H:%M"), when.strftime("%d/%m/%Y")


# --- facts: Git, the lock, the model, the automation, the suites -------------------------------------------------------------------
H = c.head()
assert H["head"] == ITEM and H["backup"] == PREV, H
c.commits(PREV, {ITEM: sorted([RECEIVER, DOC, LOCKFILE, MATRIX, TEST, THREAT])})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
CHECKED, CHECK_DAY = stamp_of(f"{PREFIX}-prelock.log")
c.fact(checked=CHECKED, check_day=CHECK_DAY)
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCKDAY = re.search(r"started=(\d{4}-\d\d-\d\d)T\d\d:\d\d:\d\d", c.log(f"{PREFIX}-lock.txt")).group(1)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-56c-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
if PROVISIONAL and "pytest exit=" not in c.log(f"{PREFIX}-default.log"):
    D = {"exit": 0, "passed": 716, "skipped": 429, "subtests": 43, "seconds": "0", "provisional": True}
else:
    D = c.pytest_log(f"{PREFIX}-default.log")["pytest"]
assert not (D.get("provisional") and not DRY), "the real write needs the verdict of the default suite"
head = c.log(f"{PREFIX}-default.log").split("\n")[:2]
assert head[0] == f"tree {ITEM} uncommitted=1" and head[1] == f"uncommitted files:  M {LEDGER};", head
OLD_FLOOR = (715, 426)  # the floor of run 78, read again from the «Sàn test» row below
assert (D["exit"], D["passed"], D["skipped"], D["subtests"]) == (0, OLD_FLOOR[0] + 1, OLD_FLOOR[1] + 3, 43), D
FIRST = {branch: verdict(f"{PREFIX}-webhooks-{branch}.log") for branch in ("sqlite", "lab")}
LAST = {branch: verdict(f"{PREFIX}-webhooks4-{branch}.log", expect_exit=0) for branch in ("sqlite", "lab")}
c.fact(first_sqlite=[FIRST["sqlite"]["passed"], FIRST["sqlite"]["skipped"]], first_lab=[FIRST["lab"]["passed"], FIRST["lab"]["skipped"]],
       last_sqlite=[LAST["sqlite"]["passed"], LAST["sqlite"]["skipped"]], last_lab=[LAST["lab"]["passed"], LAST["lab"]["skipped"]])
assert (FIRST["sqlite"]["passed"], FIRST["sqlite"]["skipped"], FIRST["lab"]["passed"], FIRST["lab"]["skipped"]) == (3, 6, 8, 1), FIRST
assert (LAST["sqlite"].get("failed", 0), LAST["lab"].get("failed", 0)) == (0, 0), LAST
A, L0 = LAST["sqlite"], LAST["lab"]
JRED = verdict(f"{PREFIX}-browser.log", expect_exit=1)
assert (JRED["failed"], JRED["passed"]) == (1, 1), JRED
c.fact(journey_red=[JRED["failed"], JRED["passed"]])
TRIPS = [verdict(f"{PREFIX}-browser{n}.log", expect_exit=0) for n in (2, 3, 4)]
assert all(trip["passed"] == 2 and not trip.get("failed") for trip in TRIPS), TRIPS
READ = [verdict(f"{PREFIX}-reading-{branch}.log", expect_exit=0) for branch in ("sqlite", "lab")]
assert all(item["passed"] == 2 for item in READ), READ
ORDER_RED = {branch: verdict(f"{PREFIX}-order-red-{branch}.log", expect_exit=1) for branch in ("sqlite", "lab")}
RACE_RED = verdict(f"{PREFIX}-race-red-lab.log", expect_exit=1)
assert ORDER_RED["sqlite"]["failed"] == 1 and ORDER_RED["lab"]["failed"] == 2 and RACE_RED["failed"] == 1, (ORDER_RED, RACE_RED)
assert "ObjectDeletedError" in c.log(f"{PREFIX}-race-red-lab.log") and "webhook_events_pkey" in c.log(f"{PREFIX}-webhooks2-lab.log")
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log")
CLOCK = re.search(r"calls (\d+) distinct (\d+) in ([\d.]+) s", c.log(f"{PREFIX}-clock.log"))
FP = {}
for key, name in (("first", "2"), ("last", "4")):
    text = c.log(f"{PREFIX}-lock-check-{name}.log")
    assert "already recorded           : True" in text and "RESULT: APPROVED" in text, (name, text[-200:])
    FP[key] = re.search(r"fingerprint\s+: ([0-9a-f]{64})", text).group(1)[:12]
T1, T2 = stamp_of(f"{PREFIX}-lock-append.log")[0], stamp_of(f"{PREFIX}-lock-append-2.log")[0]
COUNT = len(json.loads((repo / LOCKFILE).read_text(encoding="utf-8"))["fingerprints"])
MRAW = (repo / MATRIX).read_bytes()
assert MRAW.count(b"\r\n") == MRAW.count(b"\n"), "the matrix keeps CRLF"
MLINES = MRAW.decode("utf-8").replace("\r\n", "\n").split("\n")
MTOP = MLINES[:MLINES.index("## Dòng thiếu, xếp cho AD-05")]
MROWS = [line for line in MTOP if line.startswith("| 5 (dòng bổ sung sau AD-56) |")]
MCITES = re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", MROWS[0]) if MROWS else []
assert len(MROWS) == 1 and len(MCITES) == 6 and {file for file, _ in MCITES} == {TEST, JOURNEY}, (len(MROWS), len(MCITES))
assert any(line.startswith("Bổ sung sau AD-56 (lượt 79") for line in MTOP)
DOCTEXT = (repo / DOC).read_text(encoding="utf-8")
DCITES = set(re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", DOCTEXT))
assert len(DCITES) == 9 and all(f"def {function}(" in (repo / file).read_text(encoding="utf-8") for file, function in DCITES), sorted(DCITES)
assert sum(1 for line in DOCTEXT.split("\n") if line.startswith("## ")) == 5 and "L3 trong lab" in DOCTEXT and "Phần chưa làm" in DOCTEXT
TROW = [line for line in (repo / THREAT).read_text(encoding="utf-8").split("\n") if line.startswith("| 5 | ")]
assert len(TROW) == 1 and f"`{TEST}::test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing`" in TROW[0]
FUNCS = len(re.findall(r"^def test_", (repo / TEST).read_text(encoding="utf-8"), re.M))
assert FUNCS == 7
# --- counters, schedule, items --------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [78, 77, 1, 12, 4, 12], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(8)) == ("9", "10", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
N = c.fact(run=RUN, prev_run=RUN - 1, prev_progressed=values[1], next_run=RUN + 1, review_no=int(sched.group(3)), paused_runs=[74, 75, 76, 77, 78, RUN],
           functions=FUNCS, journey_functions=2, trips=len(TRIPS), cites=len(MCITES), doc_cites=len(DCITES), six=6, fields=15,
           calls=int(CLOCK.group(1)), distinct=int(CLOCK.group(2)), window=float(CLOCK.group(3)), fp=[FP["first"], FP["last"]], count=COUNT,
           collected=D["passed"] + D["skipped"], default=[D["passed"], D["skipped"], D["subtests"]], more=[D["passed"] - OLD_FLOOR[0], D["skipped"] - OLD_FLOOR[1]],
           red={"order": [ORDER_RED["sqlite"]["failed"], ORDER_RED["lab"]["failed"]], "race": RACE_RED["failed"]}, enabled=APPF["app"]["enabled"])
assert int(sched.group(5)) == 82 and int(sched.group(8)) == 97, sched.groups()
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally_before = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items), tally_before["DONE"], tally_before["OPEN"], tally_before["IN_PROGRESS"], tally_before["BLOCKED-OWNER"], blocked) == (62, 20, 38, 1, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally_before, blocked)
WRAPPED = c.fact(wrapped_lines=len((W / "tmp" / "r79-ledger-wrap.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")))["wrapped_lines"]
c.tally_folded()
EN, ST = APPF["app"]["enabled"], APPF["app"]["status"]
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
MODEL_OLD = "`$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu (phiếu sang lưu trữ phần E),"
MODEL_NEW = (f"`$W/tmp/r79.py` cho lượt đóng một hạng mục đã có mã và giao diện (tài liệu module, dòng ma trận, hai sửa đổi phát hiện khi chạy lại phép thử ở lượt đóng, hai fingerprint mới), "
             "`$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu (phiếu sang lưu trữ phần E),")
TRIP_SECONDS = "; ".join(d(trip["seconds"]) for trip in TRIPS)
RESULTS = (f"`{TEST}` với {FUNCS} hàm: SQLite {A['passed']} đạt, {A['skipped']} bỏ qua; PostgreSQL lab (`AMC_TEST_PG=1`) {L0['passed']} đạt, {L0['skipped']} bỏ qua; "
           f"hai hàm của `{JOURNEY}` đạt ở {len(TRIPS)} lần chạy liên tiếp trên Chromium với SQLite; bộ mặc định trên SQLite trên cây `{ITEM}`: {N['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({d(D['seconds'])} s)")

# --- the sheet grows by one text per field, then leaves ledger section 8 for archive part E -------------------------------------
FIELDS = ("5. Current baseline commit", "6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
assert len(before) == 6, before
for k in range(h, e):
    trust_text(c.rows[k])
c.brief(BRIEF, "5. Current baseline commit", f"Lúc đóng (lượt {AT} ngày {DAY}): tệp của hạng mục ở `{ITEM}`, sàn bộ mặc định đo trên cây `{ITEM}`.")
c.brief(BRIEF, "6. Scope", f"Tiến độ lượt {AT} ngày {DAY}: tài liệu module `{DOC}`, dòng bổ sung của ma trận cho dòng 5 và dòng 5 của `{THREAT}`, hai sửa đổi của bộ nhận với hai phép thử hồi quy, rồi đóng hạng mục.")
c.brief(BRIEF, "10. Acceptance criteria", (
    f"Đối chiếu lúc đóng (lượt {AT} ngày {DAY}): (1) chuỗi nghiệm thu và phép thử âm của dòng 5 đạt trên SQLite và PostgreSQL lab; (2) cô lập tenant ở API và ở SQL thô, audit của thao tác ghi và cổng khởi động đạt; "
    f"(3) giao diện đạt ở ba độ rộng, sáng và tối, bằng bàn phím, và hành trình đạt ở {len(TRIPS)} lần chạy liên tiếp sau hai sửa đổi; (4) dòng 5 của ma trận có dòng dẫn tới phép thử của `{TEST}` và `{JOURNEY}`; "
    f"(5) ruff đạt; bộ mặc định {N['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi; (6) hai fingerprint mới được ghi; (7) tài liệu module ghi mức L3 trong lab và phần chưa làm. Đóng ở mức L3 trong lab."))
c.brief(BRIEF, "11. Test requirements", (
    f"Lượt {AT}: thêm hai hàm vào `{TEST}` (thứ tự sự kiện cùng dấu giờ; nhánh đua với đối thủ chèn qua kết nối khác, chỉ PostgreSQL), mỗi hàm chạy đỏ trước khi sửa rồi xanh sau, trên SQLite và với `AMC_TEST_PG=1` (nhánh có nghĩa). "
    f"Kết quả cuối của tệp: SQLite {A['passed']} đạt, {A['skipped']} bỏ qua ({d(A['seconds'])} s); lab {L0['passed']} đạt, {L0['skipped']} bỏ qua ({d(L0['seconds'])} s). "
    f"Hành trình Chromium chạy lại ở đầu lượt thì đỏ một hàm ({d(JRED['seconds'])} s), sau hai sửa đổi đạt ở {len(TRIPS)} lần chạy liên tiếp ({TRIP_SECONDS} s); "
    f"hai hàm của `tests/test_threat_model_stage3.py` đạt trên SQLite và với nhánh PostgreSQL lab. Bộ mặc định trên cây `{ITEM}`: {N['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi ({d(D['seconds'])} s); "
    f"sàn tăng bốn phép thử thu thập (một đạt, ba bỏ qua), ghi ở dòng «Sàn test». Vấp của lượt, mỗi vấp một lần đỏ do phép thử chứ không do sản phẩm: phép thử thứ nhất lấy mã từ danh sách đã rỗng; phép thử hồi quy ghim mã cố định va với dòng còn sót trong lab từ lần chạy đỏ trước (nay tiền tố ngẫu nhiên mỗi lần chạy)."))
c.brief(BRIEF, "14. Required evidence", (
    f"Thêm ở lượt {AT}: `closing-facts-79.json`, `summary-lines-79.txt`, nhãn giờ, phép kiểm đọc lại, công cụ của lượt trong danh sách hash (`r79_matrix.py`, `r79.py`); `$W/logs/{PREFIX}-*` (không kể tệp chứa token)."))
c.brief(BRIEF, "15. Stop, rollback, handoff", (
    f"Bàn giao từ lượt {AT}: AD-56 đóng ở mức L3 trong lab; lượt kế mở `{NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã; phần chưa làm của bộ nhận ghi ở `{DOC}` và ở thách thức phản biện dưới phiếu."))
after = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
GROWN = c.fact(grown={field: after[field] - before[field] for field in FIELDS}, lengths=list(after.values()))["grown"]
assert len(GROWN) == 6 and max(GROWN.values()) <= 1500, (GROWN, after)
sheet = list(c.rows[h:e])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 23 and sheet[1] == "" and sheet[2].startswith("Phiếu mở lúc") and sheet[3] == "" and sheet[4].startswith("Ưu tiên bậc") and sheet[5] == "", sheet[:3]
assert sheet[6] == "| Trường | Nội dung |" and sheet[7] == "|---|---|" and sheet[8].startswith("| 1. Task ID |") and sheet[17].startswith("| 10. Acceptance criteria |") and sheet[22].startswith("| 15. Stop, rollback, handoff |"), [line[:40] for line in sheet[6:9] + sheet[16:18] + sheet[22:]]
assert c.rows[h - 1] == "" and c.rows[e - 1] == "" and c.rows[e].startswith("## 9. Milestone hiện tại và tiêu chí"), (c.rows[h - 1][:40], c.rows[e][:30])
trust_text(*sheet)
del c.rows[h:e]
OPENED = git("log", "--format=%h", "-S", BRIEF, "--", LEDGER).splitlines()[-1]
assert OPENED == "c0a29bb" and "mở AD-56 bằng phiếu" in c.rows[c._line("| Kế tiếp |")] and "run 76" in git("log", "--format=%s", "-1", OPENED), OPENED
c.fact(opened=OPENED)
CLOSING = (f"Đóng ở lượt định kỳ {AT} ngày {DAY}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: phép thử chạy bằng pytest trên SQLite và PostgreSQL lab, hành trình Chromium trên máy chủ cục bộ; "
           f"tài liệu module đối chiếu với mã khi viết, không có phép thử đọc tài liệu); không phải đánh giá bảo mật độc lập và không phải nghiệm thu nghiệp vụ. Phiếu mở ở commit `{OPENED}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (f"**Kết quả.** Đóng ở mức L3 trong lab sau bốn lượt có kết quả của hạng mục (lượt mở bằng phiếu, lượt viết mã, lượt giao diện, lượt đóng). "
          "(1) Bộ nhận có chữ ký, sổ ghi hiệu ứng có khóa duy nhất, API quản lý và phép thử: `6818319`. (2) Trang điểm nhận và sự kiện cho nhân viên với hành trình Chromium: `9fa285f`. "
          f"(3) Tài liệu module `{DOC}`: năm phần theo mẫu của `docs/PR16-ONBOARDING.md`, dẫn tới {len(DCITES)} phép thử, ghi mức L3 trong lab và phần chưa làm; ma trận `{MATRIX}`: dòng bổ sung cho dòng 5 ngay dưới dòng gốc trong bảng các dòng bắt buộc, dẫn tới {len(MCITES)} phép thử, tám dòng gốc giữ nguyên; dòng 5 của `{THREAT}` dẫn tới phép thử webhook. "
          "(4) Ở lượt đóng, chạy lại hành trình thì đỏ một hàm; hai lỗi của bộ nhận tìm thấy và sửa, mỗi lỗi một phép thử hồi quy đỏ trước, xanh sau: thứ tự hai sự kiện cùng dấu giờ do `id` ngẫu nhiên quyết định (đồng hồ của máy chạy nhích từng bước vài miligiây; nay bộ nhận đóng dấu mỗi sự kiện ngay sau sự kiện mới nhất của điểm nhận đó); "
          "nhánh «cùng một sự kiện tới hai lần đồng thời» trả lỗi máy chủ trên PostgreSQL vì đọc lại điểm nhận của đối tượng đã hết hạn sau khi rollback và đọc câu trả lời sau commit (nay đọc các giá trị đó trước khi ghi và câu trả lời trong giao dịch còn giữ chứng minh). "
          f"(5) `{TEST}` với {FUNCS} hàm: SQLite {A['passed']} đạt, {A['skipped']} bỏ qua; PostgreSQL lab {L0['passed']} đạt, {L0['skipped']} bỏ qua; hành trình đạt ở {len(TRIPS)} lần chạy liên tiếp sau hai sửa đổi; hai hàm đọc tài liệu đạt trên SQLite và trên lab. "
          f"(6) Hai fingerprint runtime ghi (`{FP['first']}`, `{FP['last']}`); ruff đạt; bộ mặc định {N['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi; sàn tăng bốn phép thử thu thập. Hạn chế còn mở ở phần «Thách thức» ngay dưới.")
CHALLENGE = ("**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên viết mã, phép thử, hành trình và tài liệu; chưa có người phản biện độc lập; «L3 trong lab» nói về tích hợp đã đo, không phải nghiệm thu nghiệp vụ và không phải đánh giá bảo mật. "
             "(2) Hai lỗi của bộ nhận chỉ lộ ra ở lượt đóng, sau khi hạng mục đã có mã và giao diện «đạt»: một lỗi do độ phân giải đồng hồ của máy chạy, một lỗi ở nhánh chỉ chạy trên PostgreSQL; các nhánh khác của module có thể còn lỗi cùng dạng. "
             "(3) Nhánh đua mới được thử bằng một đối thủ chèn qua kết nối khác đúng lúc tra trước khi chèn, không phải tải đồng thời thật; dấu giờ tăng dần theo điểm nhận cũng chưa thử với hai tiến trình thật cùng lúc. "
             "(4) Chỉ có nhà cung cấp thử trong sandbox, không gọi mạng; chữ ký, thân sự kiện và mã sự kiện đều do phép thử tự tạo. "
             "(5) Bí mật ký lưu dạng thường trong bảng của module; kho bí mật cho nhà cung cấp thật là quyết định và chi tiêu của chủ dự án (mục 10 của sổ, dòng rủi ro ở mục 11). "
             "(6) Chứng minh của bộ nhận là khóa ký của tiến trình API: một tiến trình có khóa đó ghi được sự kiện với tên hệ thống; một cài đặt giao dịch thì ai viết SQL thô với vai runtime cũng tự đặt được, chỉ là hàng rào. "
             "(7) Danh sách sự kiện ghép hiệu ứng theo mã sự kiện, nên một sự kiện không có hiệu ứng (chỉ viết được bằng SQL thô với chứng minh của bộ nhận) làm trang nhân viên lỗi; mới đọc theo mã, chưa có phép thử và chưa sửa. "
             "(8) Hành trình Chromium chỉ chạy trên SQLite, không thuộc bộ mặc định và chưa chạy trên PostgreSQL lab; bộ đầy đủ có PostgreSQL chưa chạy lại sau khi cài dòng migration của module. "
             "(9) Tiền tố tuyến nhận là `/api/webhooks/<provider>`, khác điều lệ (`/v1/webhooks/<provider>`); chưa quyết, gộp vào hạng mục của module tích hợp khi có nhà cung cấp thật. "
             "(10) Sự kiện chưa được nối vào việc của sản phẩm: phép thử dòng 5 chứng minh bộ nhận không nhân đôi, chưa chứng minh một dòng sự kiện không thể tạo hai việc trong sản phẩm. "
             "(11) Cơ sở dữ liệu lab không được dọn giữa các lần chạy: các dòng sự kiện của phép thử vẫn còn ở đó, một lần đỏ của lượt đóng là do phép thử ghim mã cố định va vào chúng.")
f = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f - 1] == "" and c.arows[f - 2].startswith("**Thách thức dành cho người phản biện.**") and c.arows[f - 3] == "" and c.arows[f - 4].startswith("**Kết quả.**"), c.arows[f - 4][:40]
assert not any(line.startswith("### AD-56 ") for line in c.arows), "AD-56 already has a sheet in the archive"
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f - 1:f - 1] = BLOCK
c.fact(block=len(BLOCK))

# --- archive: journal, decision, measurement ----------------------------------------------------------------------------------------------
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | AD-56 | Tài liệu module `{DOC}` (năm phần theo mẫu của `docs/PR16-ONBOARDING.md`, mức L3 trong lab và phần chưa làm); ma trận `{MATRIX}`: dòng bổ sung cho dòng 5 ngay dưới dòng gốc trong bảng các dòng bắt buộc ({len(MCITES)} phép thử dẫn tới), viết bằng script giữ CRLF; "
    f"dòng 5 của `{THREAT}` dẫn tới phép thử webhook. Chạy lại hành trình Chromium ở đầu lượt thì đỏ một hàm (hai sự kiện kề nhau đổi chỗ): gốc là đồng hồ `utcnow()` của máy chạy nhích từng bước vài miligiây ({N['distinct']} giá trị khác nhau trong {N['calls']} lần gọi trong {d(N['window'])} s), nên hai lần gửi liên tiếp có thể cùng dấu giờ và thứ tự khi đó do `id` ngẫu nhiên quyết định; "
    "phép thử hồi quy ghim đồng hồ và mã, đỏ trên SQLite và lab, rồi sửa bộ nhận (dấu giờ tăng dần theo điểm nhận), xanh. Lần chạy đầu sau sửa gặp trùng khóa chính trên lab (mã ghim cố định còn sót) và lộ lỗi thứ hai: nhánh «cùng một sự kiện tới hai lần đồng thời» trả lỗi máy chủ trên PostgreSQL (đọc lại điểm nhận của đối tượng đã hết hạn sau khi rollback, rồi đọc câu trả lời sau commit); "
    f"phép thử chỉ cho PostgreSQL với đối thủ chèn qua kết nối khác đúng lúc tra trước khi chèn, đỏ, rồi sửa, xanh. Hai fingerprint ghi (`{FP['first']}`, `{FP['last']}`). {RESULTS}. "
    "Đóng AD-56 ở mức L3 trong lab sau khi đối chiếu bảy điểm của trường 10 (phiếu, «Kết quả» và «Thách thức dành cho người phản biện» ở lưu trữ phần E). "
    f"Ứng dụng vẫn báo lịch `enabled` {EN}, `{ST}` ở đầu lượt trong khi lượt tới ({GAP} phút sau khi lượt trước nhả khóa). Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng có nội dung), phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt trước và đọc lại từng dòng mình sửa. "
    f"| `{ITEM}` (bộ nhận, phép thử, tài liệu, ma trận, mô hình đe dọa, tệp khóa runtime), commit sổ, lưu trữ của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` (không kể tệp chứa token) | Lượt {N['next_run']}: mở `{NEXT}` bằng phiếu 15 trường ở mục 8 trước khi viết mã |")
c.decision(f"| {DAY} | Đóng AD-56 ở mức L3 trong lab sau khi sửa hai lỗi của bộ nhận tìm thấy khi chạy lại ở lượt đóng, thay vì để hạng mục IN_PROGRESS thêm một lượt | Cả hai lỗi nhỏ, nằm trong một hàm của bộ nhận, mỗi lỗi có phép thử hồi quy đỏ trước và xanh sau trên SQLite và PostgreSQL lab; hành trình đạt ở {len(TRIPS)} lần chạy liên tiếp sau khi sửa; phần chưa làm (nhà cung cấp thật, kho bí mật, nối sự kiện vào việc của sản phẩm, phép thử tải đồng thời thật) không thuộc phạm vi hạng mục | Giữ hạng mục mở thêm một lượt để tìm lỗi cùng dạng ở nhánh khác; hoặc đóng mà không sửa, ghi ở mục 11 | Các nhánh khác của module chưa được đo lại với dữ liệu lạ; hai sửa đổi chưa có người phản biện | Vòng tự động (quyết định kỹ thuật trong phạm vi đã ủy quyền; chủ dự án có thể đổi) |")
c.measure(f"| `{TEST}` ({FUNCS} hàm), cây có hai sửa đổi của lượt {AT} ngày {DAY} | SQLite: {A['passed']} đạt, {A['skipped']} bỏ qua, 0 lỗi ({d(A['seconds'])} s); PostgreSQL lab với `AMC_TEST_PG=1`: {L0['passed']} đạt, {L0['skipped']} bỏ qua, 0 lỗi ({d(L0['seconds'])} s). Đo khi đóng AD-56. Trước hai sửa đổi: SQLite {FIRST['sqlite']['passed']} đạt, {FIRST['sqlite']['skipped']} bỏ qua; lab {FIRST['lab']['passed']} đạt, {FIRST['lab']['skipped']} bỏ qua. "
          f"Hai phép thử hồi quy đỏ trước khi sửa: phép thử thứ tự, SQLite {ORDER_RED['sqlite']['failed']} lỗi và {ORDER_RED['sqlite']['skipped']} bỏ qua, lab {ORDER_RED['lab']['failed']} lỗi; phép thử đua, lab {RACE_RED['failed']} lỗi và {RACE_RED['skipped']} bỏ qua |")
c.measure(f"| Hành trình `{JOURNEY}` (hai hàm) trên Chromium với SQLite, AD-56 | Chạy lại ở đầu lượt {AT} ngày {DAY}, trước hai sửa đổi: {JRED['failed']} lỗi, {JRED['passed']} đạt ({d(JRED['seconds'])} s). Sau hai sửa đổi: đạt ở {len(TRIPS)} lần chạy liên tiếp ({TRIP_SECONDS} s) |")
c.measure(f"| Bộ mặc định trên SQLite, cây `{ITEM}`, lượt {AT} ngày {DAY} | {N['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({d(D['seconds'])} s). Sàn tăng bốn phép thử thu thập: hai hàm mới của `{TEST}` (một đạt, ba bỏ qua) (AD-56) |")

# --- the ledger: sections 7, 11, 9, 12 -------------------------------------------------------------------------------------------------
c.swap("| AD-56 |", "còn tài liệu module, dòng mới của ma trận và phần đóng | IN_PROGRESS |",
       f"tài liệu của module ở `{DOC}`, dòng bổ sung của ma trận cho dòng 5 và hai sửa đổi của bộ nhận với hai phép thử hồi quy ở `{ITEM}` (lượt {RUN}, {AT} ngày {DAY}); đóng ở mức L3 trong lab, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 21, 38, 0, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
RISK = "| Hai dòng của ma trận còn phần chưa có phép thử"
c.swap(RISK, "trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; dòng 5 chờ bộ nhận webhook.",
       f"trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; dòng 5 có phép thử từ lượt {RUN} ngày {DAY} (bộ nhận webhook của AD-56 đóng ở mức L3 trong lab).")
c.swap(RISK, "| Vòng tự động (AD-56); chủ dự án quyết AD-52 |", "| Chủ dự án quyết AD-52; phần dòng 5 đã có phép thử (AD-56 đóng) |")
c.swap(RISK, "AD-05 đóng ở lượt 61 (01:00 ngày 13/12/2026); trước đó nó mô tả", f"AD-05 đóng ở lượt 61 (01:00 ngày 13/12/2026); dòng 5 có phép thử và AD-56 đóng ở lượt {RUN} ({AT} ngày {DAY}); trước đó nó mô tả")
M3 = "**M3 chốt lúc 01:00 ngày"
trust_text(c.rows[c._line(M3)])
c.swap(M3, "Phần còn thiếu có hạng mục: dòng 5 chờ bộ nhận webhook đầu tiên (AD-56), trường hợp tenant tạm ngưng của dòng 6 chờ AD-52.",
       f"Phần còn thiếu có hạng mục: trường hợp tenant tạm ngưng của dòng 6 chờ AD-52; dòng 5 có phép thử từ lượt {RUN} ngày {DAY} (AD-56 đóng ở mức L3 trong lab).")
c.swap(M3, "việc hiện tại là AD-19.", f"AD-19 đóng ở mức L3 trong lab ở lượt 22:09 ngày 13/12/2026; AD-56 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {NEXT} (phần ngoài tín hiệu nghiệm thu của AGY-03), rồi AD-57, AD-60, AD-59.")
c.pipe("| Bộ nhận webhook ở sandbox (AD-56, mở ở lượt 22:33 ngày 13/12/2026)", f"Phần sandbox đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY} (AD-56); dòng này còn mở cho phần nhà cung cấp thật và kho bí mật.")
c.swap("| Giai đoạn |", "việc hiện tại là AD-19 rồi AD-56; phần còn lại của M2 chờ chủ dự án",
       f"AD-19 đóng ở mức L3 trong lab ở lượt 22:09 ngày 13/12/2026; AD-56 (bộ nhận webhook đầu tiên trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}; việc hiện tại là {NEXT}, rồi AD-57, AD-60, AD-59; phần còn lại của M2 chờ chủ dự án")
KT = c.rows[c._line("| Kiểm thử |")]
MARK2 = "và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09 và AD-19 ở lưu trữ phần E)."
k0, k1 = KT.index("Mặc định 1141 phép thử trên SQLite: 715 đạt"), KT.index(MARK2) + len(MARK2)
KT_OLD = KT[k0:k1]
trust_text(KT)
assert "1141 phép thử trên SQLite: 715 đạt, 426 bỏ qua" in KT_OLD, KT_OLD[:80]
c.rows[c._line("| Kiểm thử |")] = KT.replace(KT_OLD, (
    f"Mặc định {N['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {DAY}, cây `{ITEM}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19 và AD-56, nay ở lưu trữ phần E)."))
c.swap("| Giá trị đang tạo |", "trừ phần còn thiếu của hai dòng đã có hạng mục", "trừ phần còn thiếu của một dòng đã có hạng mục (trường hợp tenant tạm ngưng của dòng 6, AD-52)")
c.tail("| Kế tiếp |", "hành trình Chromium đạt ở ba độ rộng, sáng và tối, bằng bàn phím", (
    f"hành trình Chromium đạt ở ba độ rộng, sáng và tối, bằng bàn phím; Lượt {RUN} ({AT}): tài liệu module `{DOC}`, dòng bổ sung của ma trận cho dòng 5, hai sửa đổi của bộ nhận với hai phép thử hồi quy (thứ tự sự kiện cùng dấu giờ; nhánh đua trên PostgreSQL), đóng AD-56 ở mức L3 trong lab (`{ITEM}`)"))

# --- the ledger: section 0 ---------------------------------------------------------------------------------------------------------------
c.counters(*NEW_COUNTERS, review_note)
L = "| Lịch |"
c.swap(L, "(lần kiểm gần nhất 13/12/2026 lúc 23:22)", f"(lần kiểm gần nhất {CHECK_DAY} lúc {CHECKED})")
c.swap(L, "ở đầu năm lượt 74, 75, 76, 77 và 78 liên tiếp", f"ở đầu {words(6)} lượt 74, 75, 76, 77, 78 và {RUN} liên tiếp")
c.swap(L, "(lượt này mở lúc 23:22, 13 phút sau khi lượt 77 nhả khóa lúc 23:09:19)", f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {N['prev_run']} nhả khóa lúc {PREV_RELEASE})")
c.swap(L, "Bảy mươi tám lượt định kỳ có khóa tính đến lượt này; trong đó bảy mươi bảy lượt có tiến triển", f"{words(NEW_COUNTERS[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(NEW_COUNTERS[1])} lượt có tiến triển")
c.swap(L, "trong khi cả năm lượt vẫn được kích hoạt và tới", "trong khi cả sáu lượt vẫn được kích hoạt và tới")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `AD-56` (đóng), không gọi mô hình. Tài liệu module `{DOC}`, dòng bổ sung của ma trận cho dòng 5 và dòng 5 của `{THREAT}`; chạy lại hành trình Chromium thì đỏ một hàm: hai lỗi của bộ nhận tìm thấy và sửa, mỗi lỗi một phép thử hồi quy, hai fingerprint mới (`{FP['first']}`, `{FP['last']}`); commit `{ITEM}`. "
    f"{RESULTS}. Ứng dụng báo lịch `enabled` {EN}, `{ST}` ở đầu lượt, lượt thứ sáu liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: `AD-56` (bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY} (tài liệu module, dòng bổ sung của ma trận, hai sửa đổi của bộ nhận; chi tiết ở bảng lượt và phần E của lưu trữ; thách thức phản biện ở ngay dưới phiếu). "
    f"Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{NEXT}` và mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã, theo dòng «Việc kế». `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
c.swap(VK, "`AD-56` (bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5) đã có mã ở `6818319` và giao diện ở `9fa285f` (lượt 23:51 ngày 13/12/2026): bộ nhận, sổ ghi, API quản lý, năm hàm phép thử đạt trên SQLite và PostgreSQL lab, trang điểm nhận và sự kiện với hành trình Chromium; việc kế: tài liệu của module, dòng mới của ma trận cho dòng 5, rồi đóng ở mức L3 trong lab.",
      f"`AD-56` (bộ nhận webhook đầu tiên trong sandbox và phép thử âm của dòng 5) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}: mã ở `6818319`, giao diện ở `9fa285f`, tài liệu module `{DOC}`, dòng bổ sung của ma trận cho dòng 5 và hai sửa đổi của bộ nhận ở `{ITEM}`.")
c.swap(VK, "Việc kế: phần còn lại của `AD-56` (tài liệu module, dòng 5 của ma trận, đóng ở mức L3 trong lab), rồi AD-58, AD-57, AD-60, AD-59 theo review 8 lần thứ 9;",
      "Việc kế: mở `AD-58` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 9;")
c.swap(VK, MODEL_OLD, MODEL_NEW)
ST_ROW = c.rows[c._line("| Sàn test |")]
k0 = ST_ROW.index("Mặc định (SQLite): chạy lại ở lượt 23:51 ngày 13/12/2026 trên cây `9fa285f`")
MARK = "So với sàn trước đó (715 đạt, 426 bỏ qua): không đổi số."
ST_OLD = ST_ROW[k0:ST_ROW.index(MARK) + len(MARK)]
trust_text(ST_ROW)
FLOOR_PREV = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", ST_OLD)
assert (int(FLOOR_PREV.group(2)), int(FLOOR_PREV.group(3))) == OLD_FLOOR, FLOOR_PREV.groups()
c.rows[c._line("| Sàn test |")] = ST_ROW.replace(ST_OLD, (
    f"Mặc định (SQLite): chạy lại ở lượt {AT} ngày {DAY} trên cây `{ITEM}` (đóng AD-56: hai sửa đổi nhỏ của `{RECEIVER}` và hai hàm phép thử mới trong `{TEST}`; tài liệu và ma trận không ảnh hưởng bộ thử): "
    f"{N['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({d(D['seconds'])} s). "
    f"So với sàn trước đó ({FLOOR_PREV.group(2)} đạt, {FLOOR_PREV.group(3)} bỏ qua): thêm {N['more'][0]} đạt và {N['more'][1]} bỏ qua, đều do hai hàm phép thử mới (mỗi hàm dùng fixture `api` cho hai phép thử thu thập: hàm thứ tự sự kiện một đạt và một bỏ qua, hàm đua chỉ dành cho PostgreSQL cho hai bỏ qua); không phép thử nào khác đổi trạng thái. "
    f"Lý do ghi ở trường 11 của phiếu AD-56, nay ở lưu trữ phần E."))
FP_OLD = "Đang `APPROVED`; fingerprint mới nhất `93486ec4bc28` ghi ở lượt 23:00 ngày 13/12/2026 sau khi sửa nhánh gửi lại của bộ nhận webhook AD-56 (đọc câu trả lời trước khi commit; phát hiện trên PostgreSQL lab),"
c.swap("| Fingerprint runtime |", FP_OLD, (
    f"Đang `APPROVED`; fingerprint mới nhất `{FP['last']}` ghi ở lượt {T2} ngày {DAY} sau khi sửa nhánh đua của bộ nhận webhook AD-56 (đọc mã điểm nhận trước khi ghi và câu trả lời trước khi commit; phát hiện trên PostgreSQL lab), "
    f"sau một fingerprint khác `{FP['first']}` ở lượt {T1} cùng ngày khi cho dấu giờ của sự kiện tăng dần theo điểm nhận (thứ tự tới giữ được khi đồng hồ đứng yên), {COUNT} fingerprint trong tệp khóa; "
    "trước đó fingerprint `93486ec4bc28` ghi ở lượt 23:00 ngày 13/12/2026 sau khi sửa nhánh gửi lại của bộ nhận webhook AD-56 (đọc câu trả lời trước khi commit; phát hiện trên PostgreSQL lab),"))

# --- the checkpoint for the next run -------------------------------------------------------------------------------------------------------
k = c._line(CHECKPOINT)
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
assert CP.startswith("**Checkpoint cho lượt kế (ghi lúc ") and a0 < a1
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{NEXT}` (không còn hạng mục IN_PROGRESS; AD-56 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY}) và mở hạng mục bằng phiếu 15 trường ở mục 8 TRƯỚC khi viết mã: trường 4 dẫn mẫu ở `docs/PR16-ONBOARDING.md`; "
    "nội dung ở dòng `| AD-58 |` của mục 7 (phần ngoài tín hiệu nghiệm thu của AGY-03, thương mại trong sandbox, theo dòng của AD-07). "
    "Bắt đầu bằng: dòng `| AD-58 |` của mục 7, phiếu AD-07 đã đóng ở lưu trữ phần E, mã của AGY-03 đã có (`d75599b`, `060b128`, giao diện ở `5e66d86`): `app/commercial.py`, thư mục `migrations/commercial/`, `tests/test_commercial.py`; phần B của lưu trữ; "
    "quyết định thiết kế của phiếu mới ghi ở lưu trữ phần B; phép thử âm cháy trước khi viết chức năng mới (AGENTS.md: cross-tenant và cross-brand IDOR). "
    f"Mở xong còn giờ thì làm theo phiếu; mỗi lần đổi `app/` hay `migrations/` theo quy trình `auto_runtime_lock.py`. Sau {NEXT}: AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
OLD_NOTE = f"Lịch: ở đầu năm lượt 74, 75, 76, 77 và 78 liên tiếp ứng dụng báo `enabled` 0, `paused` trong khi cả năm lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {RUN} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."
assert REST.count(OLD_NOTE) == 1, REST[-700:]
REST = REST.replace(OLD_NOTE, (
    f"Lịch: ở đầu {words(6)} lượt 74, 75, 76, 77, 78 và {RUN} liên tiếp ứng dụng báo `enabled` {EN}, `{ST}` trong khi cả {words(6)} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. "
    f"Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."))
assert REST.count(MODEL_OLD) == 1
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST.replace(MODEL_OLD, MODEL_NEW)
print(c.write())
if not DRY:
    facts = {"run": RUN, "at": AT, "day": DAY, "item": "AD-56", "code": ITEM, "prev": PREV, "lock": LOCKFULL, "default": D, "collected": N["collected"], "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "doc": {"cites": sorted(DCITES), "functions": FUNCS}, "matrix_cites": MCITES,
             "first": FIRST, "last": LAST, "journey_red": JRED, "trips": TRIPS, "reading": READ, "order_red": ORDER_RED, "race_red": RACE_RED,
             "fingerprints": {"first": FP["first"], "last": FP["last"], "count": COUNT, "at": [T1, T2]}, "items": {"total": len(items), "done": DONE, "tally": dict(tally)},
             "grown": GROWN, "gap": GAP, "prev_release": PREV_RELEASE, "opened": OPENED}
    (EVIDENCE / "closing-facts-79.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
