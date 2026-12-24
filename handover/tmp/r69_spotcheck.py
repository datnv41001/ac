"""Run 69, read-only: the records as they are in the real files after the write and the commits, read back and compared with what
the closing script meant to write. Hashes come from Git and from the registry file, the suite numbers from the test log, the
start time from the masked copy of the lock: nothing is typed. Prints one line per check and exits with code 1 when one fails.
Usage: r69_spotcheck.py <repo> <W> <AT written>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


CODE = git("log", "--format=%h", "-1", "--grep", "Add the subscription page of SAA-05")
SHEET = git("log", "--format=%h", "-1", "--grep", "Open AD-08")
FP = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])[-1][:12]
FPCOUNT = len(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
summary = next(line for line in (W / "logs" / "AD-08b-default.log").read_text(encoding="utf-8", errors="replace").split("\n") if re.search(r"^\d+ passed", line))
PASSED, SKIPPED, SUBTESTS = (int(re.search(pattern, summary).group(1)) for pattern in (r"(\d+) passed", r"(\d+) skipped", r"(\d+) subtests passed"))
COLLECTED = PASSED + SKIPPED
assert "failed" not in summary and summary.startswith(f"{PASSED} passed, {SKIPPED} skipped, {SUBTESTS} subtests passed in "), summary
STARTED = re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d):\d\d", (W / "logs" / "AD-08b-lock.txt").read_text(encoding="utf-8")).group(1)
out, bad = [], 0
for name in ("LEDGER", "ARCHIVE", "LESSONS"):
    raw = (repo / "docs" / f"AMC-AUTO-DEV-{name}.md").read_bytes()
    bare = raw.count(b"\n") - raw.count(b"\r\n")
    bad += bare != 0
    out.append(f"{name}: lines {raw.count(b'\n')}, bare LF {bare}, ends with CRLF {raw.endswith(b'\r\n')}")


def lines_of(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read().split("\r\n")


ledger, archive, lessons = lines_of(repo / "docs" / "AMC-AUTO-DEV-LEDGER.md"), lines_of(repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md"), lines_of(repo / "docs" / "AMC-AUTO-DEV-LESSONS.md")


def check(label, ok):
    global bad
    bad += not ok
    out.append(f"{'ok  ' if ok else 'FAIL'} {label}")


def row(prefix):
    hits = [line for line in ledger if line.startswith(prefix)]
    return hits[0] if len(hits) == 1 else None


def counter(label):
    line = row(f"| {label} |")
    return None if line is None else [cell.strip() for cell in line.split("|")[2:-1]]


check("schedule line intact", ledger[4].startswith("**Trạng thái lịch: ĐANG CHẠY.**"))
REVIEW_NOTE = "Sau review quản trị lần thứ 8; review gần nhất ở đầu lượt 09:19 ngày 13/12/2026"
COUNTERS = [("Lượt đã lấy khóa, tính dồn", "69", "Không"), ("Trong đó có tiến triển", "69", "Không"), ("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "0", "Không"),
            ("Lượt BUSY hoặc BLOCKED: không có khóa", "12", "Không"), ("Lượt có tiến triển từ review 8 gần nhất", "3", REVIEW_NOTE),
            ("Lượt có tiến triển từ lần rà 32 gần nhất", "4", "Chỉ sau một lần rà 32; review 8 không đổi số này")]
for label, value, note in COUNTERS:
    check(f"counter «{label}»", counter(label) == [value, note])
ITEM = row("| AD-08 |")
check("AD-08 row DONE", ITEM is not None and ITEM.endswith("đóng ở mức L3 trong lab sau khi đối chiếu sáu tiêu chí của giai đoạn, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
      and f"lượt {AT} ngày 13/12/2026" not in ITEM)
check("item totals row", row("| Hạng mục của vòng tự động |") == "| Hạng mục của vòng tự động | 58 hạng mục (AD-00 đến AD-57): DONE 18, OPEN 37, IN_PROGRESS 0, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |")
statuses = sorted(line.rstrip().split("|")[-2].strip() for line in ledger if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line))
check("status of every item row", len(statuses) == 58 and statuses.count("DONE") == 18 and statuses.count("IN_PROGRESS") == 0 and statuses.count("BLOCKED-OWNER") == 3 and statuses.count("OPEN") == 37)
LICH = row("| Lịch |") or ""
check("Lịch", LICH.endswith("Sáu mươi chín lượt định kỳ có tiến triển tính đến lượt này; mười hai lượt không có khóa; review 8 gần nhất ở đầu lượt 09:19 ngày 13/12/2026 (lần thứ 8), lần thứ 9 mở ở lượt 74; lần rà 32 gần nhất ở đầu lượt 08:27 ngày 13/12/2026 (lần thứ hai), lần kế ở đầu lượt 97 |"))
FLOOR = row("| Sàn test |") or ""
check("floor row", f"chạy lại ở lượt {AT} ngày 13/12/2026 trên cây `{CODE}`" in FLOOR
      and f"{COLLECTED} phép thử thu thập, {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt (" in FLOOR
      and "So với sàn trước đó (707 đạt, 416 bỏ qua): không đổi. Lý do ghi ở trường 11 của phiếu AD-08, nay ở lưu trữ phần E." in FLOOR and "Lý do ghi ở trường 11 của phiếu AD-08." not in FLOOR)
check("PG full row", (row("| Bộ đầy đủ có PostgreSQL |") or "").endswith(f"Trong lượt {AT} (AD-08 có giao diện rồi đóng): bộ này vẫn chưa chạy lại sau các thay đổi của AD-07 và AD-08, chạy lại khi kết thúc giai đoạn bốn module; lượt này không đổi tệp dưới `app/` ngoài `app/static` và không đổi `migrations/`, nên phép thử lab của ba tệp phép thử của module không chạy lại (số đo gần nhất ở trên) |"))
FPROW = row("| Fingerprint runtime |") or ""
check("fingerprint row", FPROW.startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP}` ghi ở lượt ") and f"{FPCOUNT} fingerprint trong tệp khóa" in FPROW
      and f"Trong lượt 68 fingerprint được ghi trước mỗi lần chạy migrate của lab" in FPROW and "Trong lượt này fingerprint" not in FPROW)
check("lab row unchanged", (row("| Lab |") or "").startswith("| Lab | Đo ở lượt 10:32 ngày 13/12/2026: `amc-auto-pg` đang chạy") and "của thanh toán ở mức 1" in (row("| Lab |") or ""))
CP = next((line for line in ledger if line.startswith("**Checkpoint cho lượt kế (ghi lúc")), "")
check("checkpoint", CP.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 13/12/2026).** Việc ưu tiên: lượt 70 lấy khóa với mã `AD-09` (MKT-14 PR & Influence trong sandbox; lượt đó không mở đầu bằng review, lần thứ 9 mở ở lượt 74)")
      and CP.endswith("không tự tạo lịch mới.") and "`$W/tmp/r69.py` (lượt giao diện rồi đóng hạng mục)" in CP and "của thanh toán ở mức 1; ghi fingerprint runtime của cây trước khi chạy `migrate`" in CP)
VIEC = row("| Việc kế |") or ""
check("việc kế", f"`AD-08` đóng ở mức L3 trong lab ở lượt {AT} ngày 13/12/2026 (phiếu ở lưu trữ phần E; phần ngoài tín hiệu nghiệm thu của SAA-05 lập hạng mục riêng khi bắt đầu)," in VIEC
      and VIEC.endswith(f"AD-08 đóng ở mức L3 trong lab ở lượt {AT} ngày 13/12/2026 (phiếu ở lưu trữ phần E). |") and "`AD-08` (SAA-05 Subscription & Billing, sandbox; mở ở lượt 68" not in VIEC
      and "`$W/tmp/r67.py` và `$W/tmp/r69.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục," in VIEC and "`AD-09` (mỗi module còn lại:" in VIEC)
HMD = row("| Hạng mục đang làm |") or ""
check("hạng mục đang làm", HMD.startswith(f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-08 (SAA-05 Subscription & Billing trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày 13/12/2026")
      and "Lượt kế lấy khóa với mã `AD-09` (MKT-14 PR & Influence trong sandbox), lập phiếu ở mục 8 trước khi làm." in HMD)
sheet = [n for n, line in enumerate(ledger) if line.startswith("### AD-08 · SAA-05 Subscription & Billing trong sandbox")]
part9 = next((n for n, line in enumerate(ledger) if line.startswith("## 9. Milestone hiện tại")), None)
check("the sheet of AD-08 left section 8", len(sheet) == 0 and part9 is not None and not any(line.startswith("### AD-") for line in ledger[part9:]))
check("milestone unchanged", "lần thứ 8 viết ở lượt 09:19 ngày 13/12/2026, lần thứ 7 ở lượt 23:07 ngày 12/12/2026 (lưu trữ phần A)" in (row("| Milestone |") or ""))
M3 = next((line for line in ledger if line.startswith("**M3 chốt lúc 01:00 ngày")), "")
check("M3 paragraph", M3.endswith(f"(AD-07 đóng ở lượt 09:45 ngày 13/12/2026, AD-08 đóng ở lượt {AT} ngày 13/12/2026); việc hiện tại là AD-09."))
RISK = next((line for line in ledger if line.startswith("| SAA-05 ở sandbox (AD-08,")), "")
check("SAA-05 risk row", RISK.count(" | ") == 3 and RISK.endswith("| Mở từ lượt 10:02 ngày 13/12/2026 |") and f"giao diện có từ lượt {AT}; hạng mục AD-08 đóng ở mức L3 trong lab, phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng |" in RISK)
AGY = next((line for line in ledger if line.startswith("| AGY-03 ở sandbox (AD-07,")), "")
check("AGY-03 risk row unchanged", AGY.endswith("| Mở từ lượt 08:41 ngày 13/12/2026 |") and "giao diện có từ lượt 09:45" in AGY)
check("Giai đoạn", f"AD-08 đóng ở mức L3 trong lab ở lượt {AT} ngày 13/12/2026; hiện tại một module còn lại trong sandbox (AD-09);" in (row("| Giai đoạn |") or ""))
check("Kiểm thử", (row("| Kiểm thử |") or "").startswith(f"| Kiểm thử | Mặc định {COLLECTED} phép thử trên SQLite: {PASSED} đạt, {SKIPPED} bỏ qua, 0 lỗi, 0 xfail, {SUBTESTS} subtest đạt (lượt {AT} ngày 13/12/2026, cây `{CODE}`;")
      and "trường 11 của phiếu AD-05, AD-06, AD-07 và AD-08, nay ở lưu trữ phần E)." in (row("| Kiểm thử |") or ""))
KE = row("| Kế tiếp |") or ""
check("Kế tiếp", KE.endswith(f"Lượt 69 ({AT}): giao diện của module thanh toán với hành trình Chromium và đóng AD-08 ở mức L3 trong lab (`{CODE}`) |"))
WAIT = row("| Chờ chủ dự án |") or ""
check("chờ chủ dự án unchanged", "Thêm từ lượt 10:32 ngày 13/12/2026 (AD-08): đổi gói ở sandbox chỉ có hiệu lực từ kỳ kế tiếp" in WAIT and WAIT.endswith("hạn mức và giá của các gói thật. |"))
STALE = ["Sáu mươi tám lượt", "{'", "xem trường 15 của phiếu),", "còn giao diện và phần đóng", "chưa có giao diện nên chưa rà và chưa đóng", "Trong lượt này fingerprint được ghi", "AD-08 đang làm"]
check("no stale phrase left in the ledger", not any(phrase in line for phrase in STALE for line in ledger))
table = next((n for n, line in enumerate(archive) if line == "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"), None)
JOURNAL = [line for line in archive if line.startswith(f"| 2026-12-13, {STARTED} đến ")]
check("one journal row, six cells, first in the table", len(JOURNAL) == 1 and JOURNAL[0].count(" | ") == 5 and archive[table + 2] == JOURNAL[0] and JOURNAL[0].startswith(f"| 2026-12-13, {STARTED} đến {AT} | AD-08 | ")
      and JOURNAL[0].endswith("| Lượt 70: mở `AD-09` (MKT-14) với phiếu ở mục 8 trước khi làm |"))
MARKS = ["Trên trang thuê bao, khi máy chủ trả", "Biểu mẫu cấp việc không hiện khi thuê bao đã kết thúc"]
check("two decision rows of this run with six cells", all(sum(1 for line in archive if line.startswith("| 13/12/2026 | ") and mark in line and line.count(" | ") == 5) == 1 for mark in MARKS))
MEASURE = [line for line in archive if line.startswith(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày 13/12/2026 | ")]
check("one measurement row, two cells", len(MEASURE) == 1 and MEASURE[0].count(" | ") == 1 and f"{PASSED} đạt, {SKIPPED} bỏ qua" in MEASURE[0])
head = next((n for n, line in enumerate(archive) if line.startswith("### AD-08 · SAA-05 Subscription & Billing trong sandbox")), None)
partF = next((n for n, line in enumerate(archive) if line.startswith("## F. Kiểm chứng lịch tự động")), None)
block = archive[head:partF] if head is not None and partF is not None else []
fields = [line for line in block if re.match(r"^\| \d+\. ", line)]
closing = next((line for line in block if line.startswith("Đóng ở lượt định kỳ")), "")
check("the sheet is in archive part E with its result and its challenges", head is not None and partF is not None and head < partF and len(fields) == 15
      and block[1] == "" and block[2].startswith("Đóng ở lượt định kỳ") and block[3] == "" and block[4].startswith("Phiếu mở lúc") and f"Đóng ở lượt định kỳ {AT} ngày 13/12/2026." in closing
      and f"Phiếu mở ở commit `{SHEET}`;" in closing and sum(1 for line in block if line.startswith("**Kết quả.**")) == 1 and sum(1 for line in block if line.startswith("**Thách thức dành cho người phản biện.**")) == 1
      and block[-1] == "" and f"Tiến độ lượt {AT}" in next((line for line in fields if line.startswith("| 10. ")), "") and f"Bàn giao từ lượt {AT}: AD-08 đóng" in next((line for line in fields if line.startswith("| 15. ")), "")
      and archive[head - 1].startswith("**Thách thức dành cho người phản biện.**") and "(11) Hành trình duyệt đo ở chế độ giảm chuyển động" in block[-2])
last = [line for line in lessons if re.match(r"^\d+\. ", line)][-2:]
check("lessons 110 and 111", [int(line.split(".")[0]) for line in last] == [110, 111] and not any(line == "" for line in lessons[4:-1]) and lessons[-1] == ""
      and "get_by_label(..., exact=True)" in last[1] and "biến toàn cục" in last[0])
STATUS = (repo / "docs" / "IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8")
AGYLINE = next((line for line in STATUS.replace("\r\n", "\n").split("\n") if line.startswith("**Thương mại (AGY-03) ·")), "")
check("module docs state the level", "**Thanh toán và thuê bao (SAA-05) · sandbox, vòng tự động nội bộ ngày 13/12/2026; mục `AD-08` đóng ở mức L3 trong lab.** Một agency" in STATUS
      and "Bằng chứng ở mức L3 trong lab (tích hợp đã xác minh trong lab, chưa nghiệm thu nghiệp vụ): phép thử đi hết tín hiệu nghiệm thu «Đổi gói và hủy. Đối chiếu entitlement theo kỳ trước khi cấp việc.»" in STATUS
      and "| SAA-05, SAA-09 | Đặc tả; phần trong sandbox ở mức L3 trong lab |" in STATUS and "chưa rà sáu tiêu chí" not in STATUS.split("**Thanh toán và thuê bao")[1].split("\n")[0]
      and AGYLINE.count("Chờ chủ dự án: ai là người có thẩm quyền ký phía agency;") == 1 and "bằng bàn phím). Bằng chứng ở mức L3 trong lab" in AGYLINE)
TRACE = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
TROW = next((line for line in TRACE.replace("\r\n", "\n").split("\n") if line.startswith("| SAA-05 |")), "")
check("traceability row", TROW.startswith("| SAA-05 | Subscription & Billing | in_progress | [API](../app/billing.py) · [phép thử API](../tests/test_billing.py) · [hành trình Chromium](../tests/browser_billing.py); ")
      and "có trong sandbox ở mức L3 trong lab: mục `AD-08` đóng ngày 13/12/2026 (" in TROW and TROW.endswith("của các gói thật | mở |") and TROW.count(" | ") == 5
      and "| SAA-05 | Subscription & Billing | not_started |" not in TRACE)
out.append(f"closing facts file: {(W / 'evidence' / 'AD-08' / 'closing-facts-69.json').exists()}")
sys.stdout.buffer.write(("\n".join(out) + f"\nchecks failed: {bad}\n").encode("utf-8"))
raise SystemExit(1 if bad else 0)
