"""Run 84: count the phrases of the preview by script (zero lint problems is not proof).
Usage: r84_check.py <repo> <W> [--file <preview>] [--where]"""
import json
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = Path(sys.argv[sys.argv.index("--file") + 1]) if "--file" in sys.argv else W / "tmp" / "r84_preview.txt"
text = path.read_text(encoding="utf-8")
first, last = text.index("\nLEDGER\n"), text.index("\nPROBLEMS\n")
body = text[first:last]
ledger, archive = body.split("\nARCHIVE\n")
arows_text, lessons = archive.split("\nLESSONS\n")
L = [line for line in ledger.split("\n") if line.strip() and line.strip() != "LEDGER"]
A = [line for line in arows_text.split("\n") if line.strip()]
N = [line for line in lessons.split("\n") if line.strip()]
bad = 0


def report(ok, label):
    global bad
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {label}")


def one(prefix):
    hits = [line for line in L if line.startswith(prefix)]
    report(len(hits) == 1, f"one new line starting {prefix!r}: {len(hits)}")
    return hits[0] if hits else ""


def once(line, phrase, label=""):
    got = line.count(phrase)
    report(got == 1, f"{label or 'row'} carries once {phrase[:70]!r}: {got}")


report(len(L) == 19, f"ledger has 19 new lines: {len(L)}")
row = one("| Hạng mục đang làm |")
for phrase in ("phần một hoàn chỉnh ở `4b4d231` (mã), `32daaa7` (phép thử chèn đối thủ), `46a3240` (trang `#/quotes`), `b6b84ef`",
               "lượt 85 lấy khóa bằng mã `AD-58` mở rộng phiếu cho hợp đồng và phụ lục trước khi viết mã",
               "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"):
    once(row, phrase, "Hạng mục đang làm")
row = one("| Việc kế |")
for phrase in ("phần một đã hoàn chỉnh: mã `4b4d231`, phép thử chèn đối thủ `32daaa7`, trang `#/quotes` `46a3240`",
               "bản sửa lọc `sent_at` (migration v2) cùng tài liệu `docs/COMMERCIAL-QUOTES.md` ở `b6b84ef`",
               "Việc kế: hợp đồng và phụ lục của `AD-58` (mở rộng phiếu trước mã), rồi đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 10; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. |"):
    once(row, phrase, "Việc kế")
row = one("| Lượt trước |")
for phrase in ("2026-12-14, 03:13 đến ", "`AD-58` (IN_PROGRESS), không gọi mô hình. Hoàn tất phần một (`b6b84ef`)",
               "SQLite 7 đạt / 7 bỏ qua, PostgreSQL lab 14 đạt; hành trình Chromium 3 đạt.",
               "Bộ mặc định trên `b6b84ef`: 1159 thu thập, 723 đạt, 436 bỏ qua, 0 lỗi, 43 subtest đạt",
               "fingerprint `0716ec16012b` ghi trước lab migrate.", "lượt thứ mười một liên tiếp, trong khi lượt vẫn tới |"):
    once(row, phrase, "Lượt trước")
row = one("| Lịch |")
for phrase in ("(lần kiểm gần nhất 14/12/2026 lúc 03:10)", "ở đầu mười một lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83 và 84 liên tiếp",
               "(lượt này mở lúc 03:13, 6 phút sau khi lượt 83 nhả khóa lúc 03:06:45)",
               "Tám mươi bốn lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi ba lượt có tiến triển",
               "trong khi cả mười một lượt vẫn được kích hoạt và tới"):
    once(row, phrase, "Lịch")
row = one("| Lab |")
once(row, "năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá ở mức 2", "Lab")
row = one("| Sàn test |")
for phrase in ("trên cây `b6b84ef` (sửa lọc `sent_at` của AD-58", "1159 phép thử thu thập, 723 đạt, 436 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt",
               "So với sàn trước đó (722 đạt, 435 bỏ qua): thêm 1 đạt và 1 bỏ qua", "Trước đó, lượt 03:06 ngày 14/12/2026 trên cây `46a3240` ("):
    once(row, phrase, "Sàn test")
row = one("| Fingerprint runtime |")
for phrase in ("fingerprint mới nhất `0716ec16012b` ghi ở lượt 03:16 ngày 14/12/2026", "200 fingerprint trong tệp khóa; trước đó fingerprint `2c5a2fe24b9a`",
               "199 fingerprint trong tệp khóa lúc đó;"):
    once(row, phrase, "Fingerprint runtime")
for prefix, value, pattern in (
        ("Lượt đã lấy khóa, tính dồn", "84", r"^\| Lượt đã lấy khóa, tính dồn \| 84 \| Không \|$"),
        ("Trong đó có tiến triển", "83", r"^\| Trong đó có tiến triển \| 83 \| Không \|$"),
        ("Lượt có tiến triển từ review 8 gần nhất", "2", r"^\| Lượt có tiến triển từ review 8 gần nhất \| 2 \| Sau review quản trị lần thứ 10; review gần nhất ở đầu lượt 02:40 ngày 14/12/2026 \|$"),
        ("Lượt có tiến triển từ lần rà 32 gần nhất", "18", r"^\| Lượt có tiến triển từ lần rà 32 gần nhất \| 18 \| Chỉ sau một lần rà 32; review 8 không đổi số này \|$")):
    hits = [line for line in L if line.startswith(f"| {prefix} |")]
    report(len(hits) == 1 and bool(re.match(pattern, hits[0])), f"counter row {prefix!r} == {value}")
row = next((line for line in L if line.startswith("**Checkpoint cho lượt kế")), "")
for phrase in ("Việc ưu tiên: lượt 85 lấy khóa bằng mã `AD-58` (đang IN_PROGRESS; phần một đã hoàn chỉnh ở `4b4d231`, `32daaa7`, `46a3240`, `b6b84ef`) và làm phần hai (hợp đồng và phụ lục trong sandbox)",
               "và của báo giá ở mức 2; ghi fingerprint runtime", "Lịch: ở đầu mười một lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83 và 84 liên tiếp",
               "Đầu lượt 85 nếu vẫn báo như vậy"):
    once(row, phrase, "checkpoint")
row = next((line for line in L if line.startswith("| AD-58 | 3 · ")), "")
report(row.endswith("| IN_PROGRESS |") and "lượt 84: sửa lọc `sent_at` cho báo giá nháp rút trước khi gửi (migration v2) và tài liệu phần một `docs/COMMERCIAL-QUOTES.md` (`b6b84ef`);" in row, "section 7 row of AD-58 names run 84")
FIELDS = {re.match(r"^\| (\d+)\. ", line).group(1): line for line in L if re.match(r"^\| \d+\. ", line)}
report(sorted(FIELDS, key=int) == ["10", "11", "14", "15"], f"grown fields are 10, 11, 14, 15: {sorted(FIELDS, key=int)}")
for number, phrases in (
        ("10", ("sửa lọc `sent_at IS NOT NULL` ở `app/quotes.py` và migration `002_withdrawn_draft_hidden.sql`", "Viết tài liệu phần một `docs/COMMERCIAL-QUOTES.md`", "Chưa làm: hợp đồng và phụ lục (mở rộng phiếu trước mã), phần đóng ở mức L3 trong lab. |")),
        ("11", ("Kết quả lượt 84: `tests/test_quotes.py` (8 hàm, 14 thu thập) đạt SQLite 7/7 và PostgreSQL lab 14/14", "bộ mặc định 1159 thu thập (723 đạt, 436 bỏ qua, +1/+1)", "fingerprint `0716ec16012b` ghi trước lab migrate. |")),
        ("14", ("Thêm lượt 84: `docs/COMMERCIAL-QUOTES.md`, `$W/evidence/AD-58/client-sent-390-dark-r84.png`", "`AD-58e-default.log`; công cụ `$W/tmp/r84.py`. |")),
        ("15", ("Bàn giao từ lượt 84: phần một đã hoàn chỉnh mã, trang, tài liệu (`docs/COMMERCIAL-QUOTES.md`) và bản sửa lọc `sent_at` (`b6b84ef`)", "lượt 85 lấy khóa bằng mã `AD-58`"))):
    for phrase in phrases:
        once(FIELDS.get(number, ""), phrase, f"field {number}")
row = one("| Kiểm thử |")
once(row, "Mặc định 1159 phép thử trên SQLite: 723 đạt, 436 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt ", "Kiểm thử")
row = one("| Kế tiếp |")
report(bool(re.search(r"; Lượt 84 \(\d\d:\d\d\): sửa lọc `sent_at` cho báo giá nháp rút trước khi gửi \(migration v2\) và tài liệu phần một `docs/COMMERCIAL-QUOTES\.md` của AD-58 \(`b6b84ef`\) \|$", row)), "Kế tiếp ends with run 84")
journal = [line for line in A if line.startswith("| 2026-12-14, 03:13 đến ")]
decisions = [line for line in A if line.startswith("| 14/12/2026 | Siết lọc hiển thị `sent_at IS NOT NULL`")]
measures = [line for line in A if line.startswith("| `tests/test_quotes.py` trên SQLite") or line.startswith("| Bộ mặc định trên SQLite, cây `b6b84ef`")]
report(len(A) == 4 and len(journal) == 1 and len(decisions) == 1 and len(measures) == 2, f"archive: 4 lines ({len(A)})")
for line, cells in ((journal[0] if journal else "", 6), (decisions[0] if decisions else "", 6), (measures[0] if measures else "", 2), (measures[1] if len(measures) > 1 else "", 2)):
    report(bool(line) and line.count(" | ") == cells - 1 and line.endswith(" |") and " | |" not in line, f"row has {cells} cells: {line[:60]}")
report(len(N) == 1 and N[0].startswith("135. ") and N[0].endswith("Lượt 84."), f"one lesson line 135: {[line[:12] for line in N]}")
lock = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lock["fingerprints"])
report(keys[-1].startswith("0716ec16012b") and len(keys) == 200 and keys[-2].startswith("2c5a2fe24b9a"), "fingerprint matches lock file")
GONE = ("ở đầu mười lượt 74", "trong khi cả mười lượt vẫn được kích hoạt", "Tám mươi ba lượt định kỳ", "tám mươi hai lượt có tiến triển",
        "Đầu lượt 84 nếu vẫn báo như vậy", "199 fingerprint trong tệp khóa;", "và của báo giá ở mức 1;",
        "Việc kế: tài liệu phần một của `AD-58` và sửa lọc báo giá nháp rút chưa gửi",
        "| Lượt đã lấy khóa, tính dồn | 83 |", "| Trong đó có tiến triển | 82 |",
        "| Lượt có tiến triển từ review 8 gần nhất | 1 |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 17 |")
for phrase in GONE:
    report(body.count(phrase) == 0, f"gone: {phrase[:80]!r} ({body.count(phrase)})")
print("BAD checks:", bad)
sys.exit(0 if bad == 0 else 1)
