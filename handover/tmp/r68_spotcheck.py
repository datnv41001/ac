"""Run 68, read-only: the records as they are in the real files after the write and the commit, read back and compared with what
the closing script meant to write. Hashes come from Git and from the registry file, never typed. Prints one line per check and
exits with code 1 when one fails.
Usage: r68_spotcheck.py <repo> <W> <AT written>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


MODULE = git("log", "--format=%h", "-1", "--", "app/billing.py")
SHEET = git("log", "--format=%h", "-1", "--grep", "Open AD-08")
FP = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])[-1][:12]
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
COUNTERS = [("Lượt đã lấy khóa, tính dồn", "68", "Không"), ("Trong đó có tiến triển", "68", "Không"), ("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "0", "Không"),
            ("Lượt BUSY hoặc BLOCKED: không có khóa", "12", "Không"), ("Lượt có tiến triển từ review 8 gần nhất", "2", "Sau review quản trị lần thứ 8; review gần nhất ở đầu lượt 09:19 ngày 13/12/2026"),
            ("Lượt có tiến triển từ lần rà 32 gần nhất", "3", "Chỉ sau một lần rà 32; review 8 không đổi số này")]
for label, value, note in COUNTERS:
    check(f"counter «{label}»", counter(label) == [value, note])
ITEM = row("| AD-08 |")
OPENED = re.search(r"mở ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", ITEM or "")
check("AD-08 row IN_PROGRESS with the module", ITEM is not None and OPENED and ITEM.endswith(f"dữ liệu và API của SAA-05 với phép thử đạt trên SQLite và PostgreSQL lab (`{MODULE}`); còn giao diện và phần đóng | IN_PROGRESS |"))
check("item totals row", row("| Hạng mục của vòng tự động |") == "| Hạng mục của vòng tự động | 58 hạng mục (AD-00 đến AD-57): DONE 17, OPEN 37, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |")
statuses = sorted(line.rstrip().split("|")[-2].strip() for line in ledger if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line))
check("status of every item row", len(statuses) == 58 and statuses.count("DONE") == 17 and statuses.count("IN_PROGRESS") == 1 and statuses.count("BLOCKED-OWNER") == 3)
LICH = row("| Lịch |") or ""
check("Lịch", LICH.endswith("Sáu mươi tám lượt định kỳ có tiến triển tính đến lượt này; mười hai lượt không có khóa; review 8 gần nhất ở đầu lượt 09:19 ngày 13/12/2026 (lần thứ 8), lần thứ 9 mở ở lượt 74; lần rà 32 gần nhất ở đầu lượt 08:27 ngày 13/12/2026 (lần thứ hai), lần kế ở đầu lượt 97 |"))
FLOOR = row("| Sàn test |") or ""
check("floor row", f"trên cây `{MODULE}`" in FLOOR and "1123 phép thử thu thập, 707 đạt, 416 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (" in FLOOR
      and "So với sàn trước đó (703 đạt, 412 bỏ qua): thêm 4 phép thử đạt và 4 phép thử bỏ qua;" in FLOOR and "Lý do ghi ở trường 11 của phiếu AD-08." in FLOOR and "1115 phép thử thu thập" not in FLOOR)
check("PG full row", (row("| Bộ đầy đủ có PostgreSQL |") or "").endswith(f"chạy lại trên cây `{MODULE}`: 26 đạt (44,13 s) |"))
check("fingerprint row", (row("| Fingerprint runtime |") or "").startswith(f"| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `{FP}` ghi ở lượt ") and "191 fingerprint trong tệp khóa" in (row("| Fingerprint runtime |") or ""))
check("lab row", (row("| Lab |") or "").startswith(f"| Lab | Đo ở lượt {AT} ngày 13/12/2026: `amc-auto-pg` đang chạy") and "của thanh toán ở mức 1" in (row("| Lab |") or "") and "lần thử thứ hai" in (row("| Lab |") or ""))
CP = next((line for line in ledger if line.startswith("**Checkpoint cho lượt kế (ghi lúc")), "")
check("checkpoint", CP.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 13/12/2026).** Việc ưu tiên: lượt 69 lấy khóa với mã `AD-08` (SAA-05 Subscription & Billing trong sandbox, không PSP; lượt này không mở đầu bằng review, lần thứ 9 mở ở lượt 74)")
      and CP.endswith("không tự tạo lịch mới.") and "của thanh toán ở mức 1; ghi fingerprint runtime của cây trước khi chạy `migrate`" in CP and "r68.py` và `$W/tmp/r68_brief.py` cho lượt mở một module mới có mã" in CP)
VIEC = row("| Việc kế |") or ""
check("việc kế", "`AD-08` (SAA-05 Subscription & Billing, sandbox; mở ở lượt 68, lập phiếu trước khi làm;" in VIEC and VIEC.endswith(f"AD-08 đã có dữ liệu và API của SAA-05 ở lượt {AT} ngày 13/12/2026 (`{MODULE}`). |")
      and "`AD-08`, `AD-09` (mỗi module:" not in VIEC and "r68.py` và `$W/tmp/r68_brief.py` cho lượt mở một module mới có mã" in VIEC)
HMD = row("| Hạng mục đang làm |") or ""
check("hạng mục đang làm", HMD.startswith(f"| Hạng mục đang làm | `AD-08` đang làm (IN_PROGRESS) từ lượt {OPENED.group(1) if OPENED else '?'} ngày 13/12/2026") and f"sau lượt {AT} đã có dữ liệu và API của SAA-05" in HMD)
sheet = [n for n, line in enumerate(ledger) if line.startswith("### AD-08 · SAA-05 Subscription & Billing trong sandbox")]
part9 = next((n for n, line in enumerate(ledger) if line.startswith("## 9. Milestone hiện tại")), None)
fields = {line.split(" | ")[0][2:]: line for line in ledger[sheet[0]:part9] if re.match(r"^\| \d+\. ", line)} if sheet and part9 is not None else {}
check("the sheet of AD-08 stays in section 8 with its fifteen fields", len(sheet) == 1 and part9 is not None and sheet[0] < part9 and len(fields) == 15
      and f"Tiến độ lượt {AT}" in fields.get("10. Acceptance criteria", "") and f"Tiến độ lượt {AT}" in fields.get("11. Test requirements", "")
      and f"Có từ lượt {AT}" in fields.get("6. Scope", "") and all(len(line) <= 1500 for line in fields.values()))
check("milestone unchanged", "lần thứ 8 viết ở lượt 09:19 ngày 13/12/2026, lần thứ 7 ở lượt 23:07 ngày 12/12/2026 (lưu trữ phần A)" in (row("| Milestone |") or ""))
M3 = next((line for line in ledger if line.startswith("**M3 chốt lúc 01:00 ngày")), "")
check("M3 paragraph", M3.endswith("việc hiện tại là AD-08 và AD-09."))
RISK = next((line for line in ledger if line.startswith("| SAA-05 ở sandbox (AD-08,")), "")
check("SAA-05 risk row", RISK.count(" | ") == 3 and RISK.endswith(f"| Mở từ lượt {OPENED.group(1) if OPENED else '?'} ngày 13/12/2026 |") and "chưa có giao diện nên chưa rà và chưa đóng" in RISK)
AGY = next((line for line in ledger if line.startswith("| AGY-03 ở sandbox (AD-07,")), "")
check("AGY-03 risk row unchanged", AGY.endswith("| Mở từ lượt 08:41 ngày 13/12/2026 |") and "giao diện có từ lượt 09:45" in AGY)
check("Giai đoạn", f"AD-08 mở ở lượt {OPENED.group(1) if OPENED else '?'} ngày 13/12/2026 và đã có dữ liệu, API với phép thử (còn giao diện và phần đóng); hiện tại hai module còn lại trong sandbox (AD-08 và AD-09);" in (row("| Giai đoạn |") or ""))
check("Kiểm thử", (row("| Kiểm thử |") or "").startswith(f"| Kiểm thử | Mặc định 1123 phép thử trên SQLite: 707 đạt, 416 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt {AT} ngày 13/12/2026, cây `{MODULE}`;"))
KE = row("| Kế tiếp |") or ""
check("Kế tiếp", KE.endswith(f"Lượt 68 ({AT}): mở AD-08 bằng phiếu (`{SHEET}`), dữ liệu và API của SAA-05 với phép thử đạt trên SQLite và PostgreSQL lab (`{MODULE}`) |"))
WAIT = row("| Chờ chủ dự án |") or ""
check("chờ chủ dự án", f"Thêm từ lượt {AT} ngày 13/12/2026 (AD-08): đổi gói ở sandbox chỉ có hiệu lực từ kỳ kế tiếp" in WAIT and WAIT.endswith("hạn mức và giá của các gói thật. |"))
STALE = ["Sáu mươi bảy lượt", "{'", "`AD-08`, `AD-09` (mỗi module:", "r66.py` và `$W/tmp/r66_brief.py` cho lượt mở một module", "lần thử trước lúc ghi dừng ở bước phát hành lại registry"]
check("no stale phrase left in the ledger", not any(phrase in line for phrase in STALE for line in ledger))
table = next((n for n, line in enumerate(archive) if line == "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"), None)
JOURNAL = [line for line in archive if line.startswith("| 2026-12-13, 09:53 đến ")]
check("one journal row, six cells, first in the table", len(JOURNAL) == 1 and JOURNAL[0].count(" | ") == 5 and archive[table + 2] == JOURNAL[0]
      and JOURNAL[0].endswith("| Lượt 69: giao diện của module thanh toán với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím, rồi rà sáu tiêu chí và đóng hạng mục |"))
MARKS = ["Trường `plan_code` trong thân của hai route", "Luật giữ editor vào những bước do đồng hồ tạo ra", "Cấp việc là một đơn vị của module", "Trong sandbox của SAA-05 (AD-08) một đổi gói có hiệu lực"]
check("four decision rows of this run with six cells", all(sum(1 for line in archive if line.startswith("| 13/12/2026 | ") and mark in line and line.count(" | ") == 5) == 1 for mark in MARKS))
MEASURE = [line for line in archive if line.startswith(f"| Bộ mặc định, cây `{MODULE}`, lượt {AT} ngày 13/12/2026 | ")]
check("one measurement row, two cells", len(MEASURE) == 1 and MEASURE[0].count(" | ") == 1 and "707 đạt, 416 bỏ qua" in MEASURE[0])
last = [line for line in lessons if re.match(r"^\d+\. ", line)][-3:]
check("lessons 107 to 109", [int(line.split(".")[0]) for line in last] == [107, 108, 109] and not any(line == "" for line in lessons[4:-1]) and lessons[-1] == "")
out.append(f"closing facts file: {(W / 'evidence' / 'AD-08' / 'closing-facts-68.json').exists()}")
out.append(f"module docs untouched: {git('diff', '--stat', 'HEAD~3', '--', 'docs/IMPLEMENTATION_STATUS.md', 'docs/PR9-TRACEABILITY.md') == ''}")
sys.stdout.buffer.write(("\n".join(out) + f"\nchecks failed: {bad}\n").encode("utf-8"))
raise SystemExit(1 if bad else 0)
