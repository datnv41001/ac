"""Run 85: count the phrases of the preview by script (zero lint problems is not proof).
Usage: r85_check.py <repo> <W> [--file <preview>]"""
import json
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = Path(sys.argv[sys.argv.index("--file") + 1]) if "--file" in sys.argv else W / "tmp" / "r85_preview.txt"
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


report(len(L) == 20, f"ledger has 20 new lines: {len(L)}")
row = one("| Hạng mục đang làm |")
for phrase in ("phần một hoàn chỉnh (`4b4d231`, `32daaa7`, `46a3240`, `b6b84ef`) và mã phần hai",
               "ở `2882088`",
               "lượt 86 lấy khóa bằng mã `AD-58` làm trang phần hai, tài liệu và đóng ở mức L3 trong lab.",
               "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"):
    once(row, phrase, "Hạng mục đang làm")
row = one("| Việc kế |")
for phrase in ("Việc kế: trang phần hai (hợp đồng và phụ lục, mã ở `2882088`), tài liệu, cập nhật AGY-03 và đóng `AD-58` ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 10; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. |",):
    once(row, phrase, "Việc kế")
row = one("| Lượt trước |")
for phrase in ("2026-12-14, 03:33 đến ", "`AD-58` (IN_PROGRESS), không gọi mô hình. Mã phần hai (`2882088`)",
               "`tests/test_contracts.py` (7 hàm): SQLite 6 đạt / 6 bỏ qua, PostgreSQL lab 12 đạt; `test_quotes.py` + `test_commercial.py` lab 24 đạt; 4/4 đột biến bị bắt.",
               "Bộ mặc định trên `2882088`: 1171 thu thập, 729 đạt, 442 bỏ qua, 0 lỗi, 43 subtest đạt",
               "fingerprint `e988ca1723de` ghi.", "lượt thứ mười hai liên tiếp, trong khi lượt vẫn tới |"):
    once(row, phrase, "Lượt trước")
row = one("| Lịch |")
for phrase in ("(lần kiểm gần nhất 14/12/2026 lúc 03:29)", "ở đầu mười hai lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84 và 85 liên tiếp",
               "(lượt này mở lúc 03:33, 6 phút sau khi lượt 84 nhả khóa lúc 03:26:53)",
               "Tám mươi lăm lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi bốn lượt có tiến triển",
               "trong khi cả mười hai lượt vẫn được kích hoạt và tới"):
    once(row, phrase, "Lịch")
row = one("| Lab |")
once(row, "năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá và hợp đồng ở mức 3", "Lab")
row = one("| Sàn test |")
for phrase in ("trên cây `2882088` (mã phần hai của AD-58: `tests/test_contracts.py` 7 hàm, 12 thu thập, 6 đạt, 6 bỏ qua",
               "1171 phép thử thu thập, 729 đạt, 442 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt",
               "So với sàn trước đó (723 đạt, 436 bỏ qua): thêm 6 đạt và 6 bỏ qua",
               "Trước đó, lượt 03:26 ngày 14/12/2026 trên cây `b6b84ef` ("):
    once(row, phrase, "Sàn test")
row = one("| Fingerprint runtime |")
for phrase in ("fingerprint mới nhất `e988ca1723de` ghi ở lượt 03:46 ngày 14/12/2026",
               "203 fingerprint trong tệp khóa (3 lần append trong lượt); trước đó fingerprint `0716ec16012b`",
               "200 fingerprint trong tệp khóa lúc đó;"):
    once(row, phrase, "Fingerprint runtime")
for prefix, value, pattern in (
        ("Lượt đã lấy khóa, tính dồn", "85", r"^\| Lượt đã lấy khóa, tính dồn \| 85 \| Không \|$"),
        ("Trong đó có tiến triển", "84", r"^\| Trong đó có tiến triển \| 84 \| Không \|$"),
        ("Lượt có tiến triển từ review 8 gần nhất", "3", r"^\| Lượt có tiến triển từ review 8 gần nhất \| 3 \| Sau review quản trị lần thứ 10; review gần nhất ở đầu lượt 02:40 ngày 14/12/2026 \|$"),
        ("Lượt có tiến triển từ lần rà 32 gần nhất", "19", r"^\| Lượt có tiến triển từ lần rà 32 gần nhất \| 19 \| Chỉ sau một lần rà 32; review 8 không đổi số này \|$")):
    hits = [line for line in L if line.startswith(f"| {prefix} |")]
    report(len(hits) == 1 and bool(re.match(pattern, hits[0])), f"counter row {prefix!r} == {value}")
row = next((line for line in L if line.startswith("**Checkpoint cho lượt kế")), "")
for phrase in ("Việc ưu tiên: lượt 86 lấy khóa bằng mã `AD-58` (đang IN_PROGRESS; phần một hoàn chỉnh, mã phần hai ở `2882088`)",
               "và của báo giá ở mức 3; ghi fingerprint runtime",
               "Lịch: ở đầu mười hai lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84 và 85 liên tiếp",
               "Đầu lượt 86 nếu vẫn báo như vậy"):
    once(row, phrase, "checkpoint")
row = next((line for line in L if line.startswith("| AD-58 | 3 · ")), "")
report(row.endswith("| IN_PROGRESS |") and "lượt 85: mã phần hai (hợp đồng từ SOW đã ký và phụ lục đánh số, migration v3, 7 hàm phép thử, 4/4 đột biến, `2882088`);" in row, "section 7 row of AD-58 names run 85")
FIELDS = {re.match(r"^\| (\d+)\. ", line).group(1): line for line in L if re.match(r"^\| \d+\. ", line)}
report(sorted(FIELDS, key=int) == ["9", "10", "11", "14", "15"], f"grown fields in r85.py are 9, 10, 11, 14, 15: {sorted(FIELDS, key=int)}")
for number, phrases in (
        ("9", ("Bổ sung lượt 85: phần hai thêm hai bảng (`commercial_contracts`, `commercial_annexes`)", "`migrations/quotes/003_contracts.sql` (`amc_acl.quote_versions` mức 3)")),
        ("10", ("(`2882088`): mã phần hai đạt trên SQLite và PostgreSQL lab; 4/4 đột biến bị bắt", "Chưa làm: trang phần hai với hành trình Chromium, tài liệu phần hai, cập nhật AGY-03 và đóng L3. |")),
        ("11", ("Kết quả lượt 85: `tests/test_contracts.py` (7 hàm, 12 thu thập) đạt SQLite 6/6 và PostgreSQL lab 12/12", "bộ mặc định 1171 thu thập (729 đạt, 442 bỏ qua, +6/+6)", "fingerprint `e988ca1723de`. |")),
        ("14", ("Thêm lượt 85: `$W/logs/AD-58f-contracts-red-sqlite.log`", "công cụ `$W/tmp/r85_sheet.py`, `r85_widths.py`, `r85_mutate.py`, `r85.py`. |")),
        ("15", ("Bàn giao từ lượt 85: mã phần hai ở `2882088`; lượt 86 lấy khóa bằng mã `AD-58`", "đóng `AD-58` ở mức L3 trong lab. |"))):
    for phrase in phrases:
        once(FIELDS.get(number, ""), phrase, f"field {number}")
row = one("| Kiểm thử |")
once(row, "Mặc định 1171 phép thử trên SQLite: 729 đạt, 442 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt ", "Kiểm thử")
row = one("| Kế tiếp |")
report(bool(re.search(r"; Lượt 85 \(\d\d:\d\d\): mã phần hai của AD-58 \(hợp đồng từ SOW đã ký và phụ lục đánh số, migration v3, 7 hàm phép thử, 4/4 đột biến, `2882088`\) \|$", row)), "Kế tiếp ends with run 85")
journal = [line for line in A if line.startswith("| 2026-12-14, 03:33 đến ")]
decisions = [line for line in A if line.startswith("| 14/12/2026 | Hợp đồng (`commercial_contracts`) lập từ một SOW đã ký")]
measures = [line for line in A if line.startswith("| `tests/test_contracts.py` trên SQLite") or line.startswith("| Bộ mặc định trên SQLite, cây `2882088`")]
report(len(A) == 4 and len(journal) == 1 and len(decisions) == 1 and len(measures) == 2, f"archive: 4 lines ({len(A)})")
for line, cells in ((journal[0] if journal else "", 6), (decisions[0] if decisions else "", 6), (measures[0] if measures else "", 2), (measures[1] if len(measures) > 1 else "", 2)):
    report(bool(line) and line.count(" | ") == cells - 1 and line.endswith(" |") and " | |" not in line, f"row has {cells} cells: {line[:60]}")
report(len(N) == 1 and N[0].startswith("136. ") and N[0].endswith("Lượt 85."), f"one lesson line 136: {[line[:12] for line in N]}")
lock = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lock["fingerprints"])
report(keys[-1].startswith("e988ca1723de") and len(keys) == 203 and keys[-4].startswith("0716ec16012b"), "fingerprint matches lock file")
GONE = ("ở đầu mười một lượt 74", "trong khi cả mười một lượt vẫn được kích hoạt", "Tám mươi bốn lượt định kỳ", "tám mươi ba lượt có tiến triển",
        "Đầu lượt 85 nếu vẫn báo như vậy", "200 fingerprint trong tệp khóa;", "và của báo giá ở mức 2;",
        "Việc kế: hợp đồng và phụ lục của `AD-58` (mở rộng phiếu trước mã)",
        "| Lượt đã lấy khóa, tính dồn | 84 |", "| Trong đó có tiến triển | 83 |",
        "| Lượt có tiến triển từ review 8 gần nhất | 2 |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 18 |")
for phrase in GONE:
    report(body.count(phrase) == 0, f"gone: {phrase[:80]!r} ({body.count(phrase)})")
print("BAD checks:", bad)
sys.exit(0 if bad == 0 else 1)
