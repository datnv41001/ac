"""Run 67, read-only: the records as they are in the real files after the write and the commit, read back and compared with what
the closing script meant to write. Prints one line per check and exits with code 1 when one fails.
Usage: r67_spotcheck.py <repo> <W> <AT written>"""
import re
import sys
from pathlib import Path

repo, W, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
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
COUNTERS = [("Lượt đã lấy khóa, tính dồn", "67", "Không"), ("Trong đó có tiến triển", "67", "Không"), ("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "0", "Không"),
            ("Lượt BUSY hoặc BLOCKED: không có khóa", "12", "Không"), ("Lượt có tiến triển từ review 8 gần nhất", "1", "Sau review quản trị lần thứ 8; review gần nhất ở đầu lượt 09:19 ngày 13/12/2026"),
            ("Lượt có tiến triển từ lần rà 32 gần nhất", "2", "Chỉ sau một lần rà 32; review 8 không đổi số này")]
for label, value, note in COUNTERS:
    check(f"counter «{label}»", counter(label) == [value, note])
ITEM = row("| AD-07 |")
check("AD-07 row DONE with the closing", ITEM is not None and ITEM.endswith("phiếu và thách thức phản biện ở lưu trữ phần E | DONE |") and "`5e66d86`" not in ITEM and "giao diện trong workspace với hành trình Chromium" in ITEM)
check("item totals row", row("| Hạng mục của vòng tự động |") == "| Hạng mục của vòng tự động | 58 hạng mục (AD-00 đến AD-57): DONE 17, OPEN 38, IN_PROGRESS 0, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |")
statuses = sorted(line.rstrip().split("|")[-2].strip() for line in ledger if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line))
check("status of every item row", len(statuses) == 58 and statuses.count("DONE") == 17 and statuses.count("IN_PROGRESS") == 0 and statuses.count("BLOCKED-OWNER") == 3)
LICH = row("| Lịch |") or ""
check("Lịch", LICH.endswith("Sáu mươi bảy lượt định kỳ có tiến triển tính đến lượt này; mười hai lượt không có khóa; review 8 gần nhất ở đầu lượt 09:19 ngày 13/12/2026 (lần thứ 8), lần thứ 9 mở ở lượt 74; lần rà 32 gần nhất ở đầu lượt 08:27 ngày 13/12/2026 (lần thứ hai), lần kế ở đầu lượt 97 |"))
FLOOR = row("| Sàn test |") or ""
check("floor row", f"trên cây `5e66d86`" in FLOOR and "1115 phép thử thu thập, 703 đạt, 412 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (" in FLOOR
      and "So với sàn trước đó (703 đạt, 412 bỏ qua): không đổi. Lý do ghi ở trường 11 của phiếu AD-07, nay ở lưu trữ phần E." in FLOOR and FLOOR.count("chạy lại ở lượt") >= 1)
check("PG full row", (row("| Bộ đầy đủ có PostgreSQL |") or "").endswith("nên phép thử lab của hai tệp phép thử của module không chạy lại (số đo gần nhất ở trên) |"))
check("fingerprint row unchanged", (row("| Fingerprint runtime |") or "").startswith("| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `2dccd09d4328` ghi ở lượt 08:56 ngày 13/12/2026"))
check("lab row unchanged", (row("| Lab |") or "").startswith("| Lab | Đo ở lượt 09:19 ngày 13/12/2026: `amc-auto-pg` đang chạy"))
CP = next((line for line in ledger if line.startswith("**Checkpoint cho lượt kế (ghi lúc")), "")
check("checkpoint", CP.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 13/12/2026).** Việc ưu tiên: lượt 68 lấy khóa với mã `AD-08` (SAA-05 Subscription & Billing trong sandbox, không PSP; lượt đó không mở đầu bằng review, lần thứ 9 mở ở lượt 74)")
      and CP.endswith("không tự tạo lịch mới.") and "r67.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục" in CP and "lượt này không mở đầu" not in CP)
VIEC = row("| Việc kế |") or ""
check("việc kế", "`AD-07` đóng ở mức L3 trong lab ở lượt" + f" {AT} ngày 13/12/2026 (phiếu ở lưu trữ phần E; phần ngoài tín hiệu nghiệm thu của AGY-03 lập hạng mục riêng khi bắt đầu), `AD-08`, `AD-09`" in VIEC
      and VIEC.endswith(f"AD-07 đóng ở mức L3 trong lab ở lượt {AT} ngày 13/12/2026 (phiếu ở lưu trữ phần E). |") and "(AGY-03 Commercial, sandbox; mở ở lượt 66" not in VIEC)
check("no sheet of AD-07 left in section 8", not any(line.startswith("### AD-07 ") for line in ledger) and any(line.startswith("### AD-") for line in ledger))
check("milestone unchanged", "lần thứ 8 viết ở lượt 09:19 ngày 13/12/2026, lần thứ 7 ở lượt 23:07 ngày 12/12/2026 (lưu trữ phần A)" in (row("| Milestone |") or ""))
M3 = next((line for line in ledger if line.startswith("**M3 chốt lúc 01:00 ngày")), "")
check("M3 paragraph", M3.endswith(f"Từ lúc chốt, AD-55, AD-06 và AD-07 đã đóng ở mức L3 trong lab (AD-07 đóng ở lượt {AT} ngày 13/12/2026); việc hiện tại là AD-08 và AD-09."))
RISK = next((line for line in ledger if line.startswith("| AGY-03 ở sandbox (AD-07,")), "")
check("AGY-03 risk row", f"giao diện có từ lượt {AT}; hạng mục AD-07 đóng ở mức L3 trong lab" in RISK and RISK.count(" | ") == 3 and RISK.endswith("| Mở từ lượt 08:41 ngày 13/12/2026 |"))
check("Giai đoạn", f"AD-07 đóng ở mức L3 trong lab ở lượt {AT} ngày 13/12/2026; hiện tại hai module còn lại trong sandbox (AD-08 và AD-09);" in (row("| Giai đoạn |") or ""))
check("Kiểm thử", (row("| Kiểm thử |") or "").startswith(f"| Kiểm thử | Mặc định 1115 phép thử trên SQLite: 703 đạt, 412 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt {AT} ngày 13/12/2026, cây `5e66d86`;"))
KE = row("| Kế tiếp |") or ""
check("Kế tiếp", KE.endswith(f"(`060b128`); Lượt 67 ({AT}): giao diện của module thương mại với hành trình Chromium và đóng AD-07 ở mức L3 trong lab (`5e66d86`) |"))
STALE = ["còn giao diện và phần đóng", "còn giao diện với hành trình duyệt", "AD-07 đang làm", "hiện tại ba module còn lại", "chưa có giao diện nên chưa rà", "Sáu mươi sáu lượt", "xem trường 15 của phiếu),", "{'"]
check("no stale phrase left in the ledger", not any(phrase in line for phrase in STALE for line in ledger))
heads = [n for n, line in enumerate(archive) if line.startswith("### AD-07 · AGY-03 Commercial trong sandbox")]
part_f = next((n for n, line in enumerate(archive) if line.startswith("## F. Kiểm chứng lịch tự động")), None)
check("one AD-07 sheet in archive part E, right before part F", len(heads) == 1 and part_f is not None and heads[0] < part_f
      and archive[part_f - 1] == "" and archive[part_f - 2].startswith("**Thách thức dành cho người phản biện.**") and archive[heads[0] + 2].startswith("Đóng ở lượt định kỳ " + AT + " ngày 13/12/2026. Mức đạt: L3 trong lab")
      and sum(1 for line in archive[heads[0]:part_f] if line.startswith("**Kết quả.**")) == 1 and sum(1 for line in archive[heads[0]:part_f] if re.match(r"^\| \d+\. ", line)) == 15
      and any(line.startswith("### AD-06 ") for n, line in enumerate(archive) if n < heads[0]))
table = next((n for n, line in enumerate(archive) if line == "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"), None)
JOURNAL = [line for line in archive if line.startswith("| 2026-12-13, 09:31 đến ")]
check("one journal row, six cells, first in the table", len(JOURNAL) == 1 and JOURNAL[0].count(" | ") == 5 and archive[table + 2] == JOURNAL[0]
      and JOURNAL[0].endswith("| Lượt 68: mở `AD-08` (SAA-05) với phiếu ở mục 8 trước khi làm |"))
NEW_DECISIONS = [line for line in archive if line.startswith("| 13/12/2026 | ") and line.count(" | ") == 5 and ("Đóng AD-07 (AGY-03 trong sandbox) ở mức L3 trong lab trong chính lượt có giao diện" in line or "khi máy chủ trả 409" in line)]
check("two decision rows of this run with six cells", len(NEW_DECISIONS) == 2)
MEASURE = [line for line in archive if line.startswith(f"| Bộ mặc định, cây `5e66d86`, lượt {AT} ngày 13/12/2026 | ")]
check("one measurement row, two cells", len(MEASURE) == 1 and MEASURE[0].count(" | ") == 1 and "(không đổi sàn)" in MEASURE[0])
last = [line for line in lessons if re.match(r"^\d+\. ", line)][-2:]
check("lessons 105 and 106", [int(line.split(".")[0]) for line in last] == [105, 106])
status = (repo / "docs" / "IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8")
trace = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
check("module docs state the level", status.count("**Thương mại (AGY-03) · sandbox, vòng tự động nội bộ ngày 13/12/2026; mục `AD-07` đóng ở mức L3 trong lab.**") == 1
      and "chưa rà sáu tiêu chí" not in status and trace.count("mục `AD-07` đóng ngày 13/12/2026 ở mức L3 trong lab;") == 1 and "chưa đóng hạng mục" not in trace)
out.append(f"closing facts file: {(W / 'evidence' / 'AD-07' / 'closing-facts-67.json').exists()}")
sys.stdout.buffer.write(("\n".join(out) + f"\nchecks failed: {bad}\n").encode("utf-8"))
raise SystemExit(1 if bad else 0)
