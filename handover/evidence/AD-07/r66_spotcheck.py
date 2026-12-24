"""Run 66, read-only: the records as they are in the real files after the write, read back and compared with what the closing
script meant to write. Prints one line per check and exits with code 1 when one fails.
Usage: r66_spotcheck.py <repo> <AT written>"""
import re
import sys
from pathlib import Path

repo, AT = Path(sys.argv[1]), sys.argv[2]
out, bad = [], 0
for name in ("LEDGER", "ARCHIVE", "LESSONS"):
    raw = (repo / "docs" / f"AMC-AUTO-DEV-{name}.md").read_bytes()
    bare = raw.count(b"\n") - raw.count(b"\r\n")
    bad += bare != 0
    out.append(f"{name}: lines {raw.count(b'\n')}, bare LF {bare}, ends with CRLF {raw.endswith(b'\r\n')}")
def lines_of(name):
    """The lines of one document with its line endings kept (the three documents are CRLF)."""
    with open(repo / "docs" / f"AMC-AUTO-DEV-{name}.md", encoding="utf-8", newline="") as handle:
        return handle.read().split("\r\n")


ledger, archive, lessons = lines_of("LEDGER"), lines_of("ARCHIVE"), lines_of("LESSONS")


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
COUNTERS = [("Lượt đã lấy khóa, tính dồn", "66", "Không"), ("Trong đó có tiến triển", "66", "Không"), ("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "0", "Không"),
            ("Lượt BUSY hoặc BLOCKED: không có khóa", "12", "Không"), ("Lượt có tiến triển từ review 8 gần nhất", "0", f"Sau review quản trị lần thứ 8; review gần nhất ở đầu lượt {AT} ngày 13/12/2026"),
            ("Lượt có tiến triển từ lần rà 32 gần nhất", "1", "Chỉ sau một lần rà 32; review 8 không đổi số này")]
for label, value, note in COUNTERS:
    check(f"counter «{label}»", counter(label) == [value, note])
ITEM = row("| AD-07 |")
check("AD-07 row IN_PROGRESS with the progress of this run", ITEM is not None and ITEM.endswith("còn giao diện và phần đóng | IN_PROGRESS |") and f"lượt {AT} ngày 13/12/2026" in ITEM and "`060b128`" in ITEM)
check("item totals row", row("| Hạng mục của vòng tự động |") == "| Hạng mục của vòng tự động | 58 hạng mục (AD-00 đến AD-57): DONE 16, OPEN 38, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |")
check("status of every item row", sorted(line.rstrip().split("|")[-2].strip() for line in ledger if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line)).count("IN_PROGRESS") == 1)
check("Lịch", (row("| Lịch |") or "").endswith(f"Sáu mươi sáu lượt định kỳ có tiến triển tính đến lượt này; mười hai lượt không có khóa; review 8 gần nhất ở đầu lượt {AT} ngày 13/12/2026 (lần thứ 8), lần thứ 9 mở ở lượt 74; lần rà 32 gần nhất ở đầu lượt 08:27 ngày 13/12/2026 (lần thứ hai), lần kế ở đầu lượt 97 |"))
FLOOR = row("| Sàn test |") or ""
check("floor row", f"trên cây `060b128`" in FLOOR and "1115 phép thử thu thập, 703 đạt, 412 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (363,37 s)" in FLOOR and "Lý do ghi ở trường 11 của phiếu AD-07." in FLOOR
      and "4 hàm phép thử của AD-07 dùng fixture có hai nhánh cơ sở dữ liệu, 2 hàm không dùng fixture, trong đó một hàm chỉ chạy trên PostgreSQL lab; ở bộ mặc định 5 biến thể đạt và 5 bị bỏ qua" in FLOOR)
check("PG full row", (row("| Bộ đầy đủ có PostgreSQL |") or "").endswith("chạy lại trên cây `060b128`: 18 đạt (32,34 s) |"))
check("fingerprint row", (row("| Fingerprint runtime |") or "").startswith("| Fingerprint runtime | Đang `APPROVED`; fingerprint mới nhất `2dccd09d4328` ghi ở lượt 08:56 ngày 13/12/2026") and "189 fingerprint" in (row("| Fingerprint runtime |") or ""))
check("lab row", (row("| Lab |") or "").startswith(f"| Lab | Đo ở lượt {AT} ngày 13/12/2026: `amc-auto-pg` đang chạy") and "4 lần thử trước lúc ghi dừng" in (row("| Lab |") or "") and "`4" not in (row("| Lab |") or ""))
CP = next((line for line in ledger if line.startswith("**Checkpoint cho lượt kế (ghi lúc")), "")
check("checkpoint", CP.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 13/12/2026).** Việc ưu tiên: lượt 67 lấy khóa với mã `AD-07`") and CP.endswith("không tự tạo lịch mới.")
      and "ghi fingerprint runtime của cây trước khi chạy `migrate`" in CP and "r66.py` và `$W/tmp/r66_brief.py`" in CP)
VIEC = row("| Việc kế |") or ""
check("việc kế", "còn giao diện với hành trình duyệt, rồi rà sáu tiêu chí và đóng hạng mục, xem trường 15 của phiếu" in VIEC and "Review quản trị lần thứ 9 mở ở lượt 74, lần rà 32 kế tiếp ở đầu lượt 97." in VIEC
      and VIEC.endswith(f"AD-07 đã có dữ liệu và API của AGY-03 ở lượt {AT} ngày 13/12/2026 (`d75599b`, `060b128`); review 8 lần thứ 8 ở đầu lượt này. |"))
check("milestone", f"Review quản trị sau tám lượt có tiến triển: lần thứ 8 viết ở lượt {AT} ngày 13/12/2026, lần thứ 7 ở lượt 23:07 ngày 12/12/2026 (lưu trữ phần A)." in (row("| Milestone |") or ""))
h = next((n for n, line in enumerate(ledger) if line == "### AD-07 · AGY-03 Commercial trong sandbox: SOW có các bản đánh số, ký đúng bản hiện tại"), None)
sheet = ledger[h:] if h is not None else []
fields = {line.split("|")[1].strip(): line for line in sheet if re.match(r"^\| (?:6|10|11|14|15)\. ", line)}
check("sheet still in section 8 with five grown fields", h is not None and len(fields) == 5 and all(f"lượt {AT}" in line for line in fields.values()) and max(len(line) for line in fields.values()) <= 1500
      and all(line.endswith(" |") for line in fields.values()))
check("sheet field 11 counts", "`6` hàm phép thử (4 dùng fixture `api`)" in fields.get("11. Test requirements", ""))
risk = next((n for n, line in enumerate(ledger) if line.startswith("| SAA-09 ở sandbox (AD-06):")), None)
check("two risk rows after the SAA-09 row, four cells each", risk is not None and ledger[risk + 1].startswith("| `auto_lab.py migrate` của lab") and ledger[risk + 2].startswith("| AGY-03 ở sandbox (AD-07,")
      and ledger[risk + 3] == "" and all(ledger[risk + k].count(" | ") == ledger[risk].count(" | ") == 3 for k in (1, 2)))
check("Giai đoạn", "AD-07 mở ở lượt 08:41 ngày 13/12/2026 và đã có dữ liệu, API với phép thử (còn giao diện và phần đóng); hiện tại ba module còn lại trong sandbox (AD-07 đến AD-09);" in (row("| Giai đoạn |") or ""))
KE = row("| Kế tiếp |") or ""
check("Kiểm thử", (row("| Kiểm thử |") or "").startswith("| Kiểm thử | Mặc định 1115 phép thử trên SQLite: 703 đạt, 412 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt"))
check("Kế tiếp", "lần thứ 8 viết ở đầu lượt 66 (" + AT + " ngày 13/12/2026)" in KE and "lần thứ 9 mở ở lượt 74." in KE and KE.endswith("ghim route vào bảng kiểm kê (`060b128`) |"))
STALE = ["lần thứ 8 mở ở lượt 66", "lần thứ 7 viết ở lượt 23:07", "review 8 gần nhất ở đầu lượt 23:07", "Sáu mươi lăm lượt", "lần thứ 7; review gần nhất", "mẫu `$W/tmp/r58.py`; ghi gọn",
         "fingerprint mới nhất `99b81f5d8492`", "Đo lúc 14:05 ngày 12/12/2026", "{'"]
check("no stale phrase left in the ledger", not any(phrase in line for phrase in STALE for line in ledger))
heads = [n for n, line in enumerate(archive) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 8)")]
prev = [n for n, line in enumerate(archive) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 7)")]
numbered = [line for line in archive[heads[0]:heads[0] + 30]] if heads else []
check("one review-8 block, above the review-7 block", len(heads) == 1 and len(prev) == 1 and heads[0] < prev[0] and "trên" not in "")
check("review block: ten numbered questions", sum(bool(re.match(r"^\d+\. \*\*", line)) for line in numbered[:23]) == 10 and [int(line.split(".")[0]) for line in numbered[:23] if re.match(r"^\d+\. \*\*", line)] == list(range(1, 11))
      and f"viết lúc {AT} ngày 13/12/2026 ở đầu lượt 66" in archive[heads[0]] and archive[heads[0] + 23] == "")
table = next((n for n, line in enumerate(archive) if line == "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"), None)
JOURNAL = [line for line in archive if line.startswith("| 2026-12-13, 08:35 đến ")]
check("one journal row, six cells, first in the table", len(JOURNAL) == 1 and JOURNAL[0].count(" | ") == 5 and archive[table + 2] == JOURNAL[0] and JOURNAL[0].endswith(f"| Lượt 67: giao diện của module thương mại với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím |"))
DECISIONS = [line for line in archive if line.startswith("| 13/12/2026 | ") and line.count(" | ") == 5]
check("four decision rows of today with six cells", len(DECISIONS) >= 4 and sum(1 for line in DECISIONS if "review 8 lần thứ 8" in line or "Thao tác ký của khách" in line or "Giá của một bản SOW" in line or "Trong sandbox của AGY-03" in line) == 4)
MEASURE = [line for line in archive if line.startswith(f"| Bộ mặc định, cây `060b128`, lượt {AT} ngày 13/12/2026 | ")]
check("one measurement row, two cells", len(MEASURE) == 1 and MEASURE[0].count(" | ") == 1 and "703 đạt, 412 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (363,37 s); thu thập 1115" in MEASURE[0] and "1 lỗi (354,00 s;" in MEASURE[0])
last = [line for line in lessons if re.match(r"^\d+\. ", line)][-3:]
check("lessons 102 to 104", [int(line.split(".")[0]) for line in last] == [102, 103, 104] and all(len(line) < 900 for line in last))
out.append(f"closing facts file: {(Path(sys.argv[3]) / 'evidence' / 'AD-07' / 'closing-facts-66.json').exists()}")
sys.stdout.buffer.write(("\n".join(out) + f"\nchecks failed: {bad}\n").encode("utf-8"))
raise SystemExit(1 if bad else 0)
