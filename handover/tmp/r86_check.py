"""Run 86: count the phrases of the preview by script (zero lint problems is not proof).
Usage: r86_check.py <repo> <W> [--file <preview>]"""
import json
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = Path(sys.argv[sys.argv.index("--file") + 1]) if "--file" in sys.argv else W / "tmp" / "r86_preview.txt"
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


report(len(L) == 18, f"ledger has 18 new lines: {len(L)}")
row = one("| Hạng mục đang làm |")
for phrase in ("Không còn hạng mục IN_PROGRESS: `AD-58`", "đóng ở mức L3 trong lab", "`424b4f4`",
               "lượt 87 lấy khóa bằng mã `AD-57` và mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã",
               "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"):
    once(row, phrase, "Hạng mục đang làm")
row = one("| Việc kế |")
for phrase in ("`AD-58` đóng ở mức L3 trong lab",
               "`AD-58` hoàn tất ở `424b4f4`",
               "Việc kế: mở `AD-57` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-60, AD-59 theo review 8 lần thứ 10; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. |"):
    once(row, phrase, "Việc kế")
row = one("| Lượt trước |")
for phrase in ("2026-12-14, 04:05 đến ", "`AD-58` (đóng ở mức L3 trong lab), không gọi mô hình.",
               "Hoàn tất phần hai và đóng (`424b4f4`):", "004_quote_step_nobody.sql", "`test_quotes.py` + `test_contracts.py`: SQLite 13/13, PostgreSQL lab 26/26.",
               "Bộ mặc định trên cây sạch `424b4f4`: 1171 thu thập, 729 đạt, 442 bỏ qua, 0 lỗi, 43 subtest đạt",
               "fingerprint `1855f6266233` (204 khóa)", "lượt thứ mười ba liên tiếp, trong khi lượt vẫn tới |"):
    once(row, phrase, "Lượt trước")
row = one("| Lịch |")
for phrase in ("(lần kiểm gần nhất 14/12/2026 lúc 04:03)", "ở đầu mười ba lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85 và 86 liên tiếp",
               "(lượt này mở lúc 04:05, 7 phút sau khi lượt 85 nhả khóa lúc 03:58:05)",
               "Tám mươi sáu lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi lăm lượt có tiến triển",
               "trong khi cả mười ba lượt vẫn được kích hoạt và tới"):
    once(row, phrase, "Lịch")
row = one("| Lab |")
once(row, "năm dòng migration của support desk, thương mại, thanh toán, PR & Influence và bộ nhận webhook ở mức 1, dòng báo giá và hợp đồng ở mức 4", "Lab")
row = one("| Sàn test |")
for phrase in ("trên cây sạch `424b4f4` (hoàn tất và đóng AD-58:", "tài liệu AGY-03): 1171 phép thử thu thập, 729 đạt, 442 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt",
               "So với sàn trước đó (729 đạt, 442 bỏ qua): không đổi số.",
               "Trước đó, lượt 03:56 ngày 14/12/2026 trên cây `2882088` ("):
    once(row, phrase, "Sàn test")
row = one("| Fingerprint runtime |")
for phrase in ("fingerprint mới nhất `1855f6266233` ghi ở lượt 04:07 ngày 14/12/2026",
               "204 fingerprint trong tệp khóa; trước đó fingerprint `e988ca1723de`",
               "203 fingerprint trong tệp khóa lúc đó (3 lần append trong lượt);"):
    once(row, phrase, "Fingerprint runtime")
for prefix, value, pattern in (
        ("Lượt đã lấy khóa, tính dồn", "86", r"^\| Lượt đã lấy khóa, tính dồn \| 86 \| Không \|$"),
        ("Trong đó có tiến triển", "85", r"^\| Trong đó có tiến triển \| 85 \| Không \|$"),
        ("Lượt có tiến triển từ review 8 gần nhất", "4", r"^\| Lượt có tiến triển từ review 8 gần nhất \| 4 \| Sau review quản trị lần thứ 10; review gần nhất ở đầu lượt 02:40 ngày 14/12/2026 \|$"),
        ("Lượt có tiến triển từ lần rà 32 gần nhất", "20", r"^\| Lượt có tiến triển từ lần rà 32 gần nhất \| 20 \| Chỉ sau một lần rà 32; review 8 không đổi số này \|$")):
    hits = [line for line in L if line.startswith(f"| {prefix} |")]
    report(len(hits) == 1 and bool(re.match(pattern, hits[0])), f"counter row {prefix!r} == {value}")
row = next((line for line in L if line.startswith("**Checkpoint cho lượt kế")), "")
for phrase in ("Việc ưu tiên: lượt 87 lấy khóa bằng mã `AD-57`",
               "và của báo giá ở mức 4; ghi fingerprint runtime",
               "Lịch: ở đầu mười ba lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85 và 86 liên tiếp",
               "Đầu lượt 87 nếu vẫn báo như vậy"):
    once(row, phrase, "checkpoint")
row = next((line for line in L if line.startswith("| AD-58 | 3 · ")), "")
report(row.endswith("| DONE |") and "đóng ở mức L3 trong lab, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |" in row, "section 7 row of AD-58 is DONE")
row = one("| Hạng mục của vòng tự động |")
once(row, "62 hạng mục (AD-00 đến AD-61): DONE 22, OPEN 37, IN_PROGRESS 0, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |", "summary")
row = one("| Giai đoạn |")
once(row, "AD-58 (biểu giá, báo giá, đơn hàng, hợp đồng và phụ lục trong sandbox của AGY-03) đóng ở mức L3 trong lab", "Giai đoạn")
row = one("| Kiểm thử |")
once(row, "Mặc định 1171 phép thử trên SQLite: 729 đạt, 442 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt ", "Kiểm thử")
once(row, "AD-56 và AD-58, nay ở lưu trữ phần E).", "Kiểm thử AD-58 in E")
row = one("| Kế tiếp |")
report(bool(re.search(r"; Lượt 86 \(\d\d:\d\d\): trang phần hai `#/contracts`, hành trình Chromium 5/5, vá `quote_step\(\)` v4, tài liệu AGY-03 và đóng AD-58 ở mức L3 trong lab \(`424b4f4`\) \|$", row)), "Kế tiếp ends with run 86")

journal = [line for line in A if line.startswith("| 2026-12-14, 04:05 đến ")]
decisions = [line for line in A if line.startswith("| 14/12/2026 | Đóng `AD-58` ở mức L3 trong lab")]
measures = [line for line in A if line.startswith("| `tests/test_quotes.py` + `tests/test_contracts.py`") or line.startswith("| Bộ mặc định trên SQLite, cây sạch `424b4f4`")]
report(len(journal) == 1 and len(decisions) == 1 and len(measures) == 2, f"archive top 4 rows ok: {len(journal)}/{len(decisions)}/{len(measures)}")
for line, cells in ((journal[0] if journal else "", 6), (decisions[0] if decisions else "", 6), (measures[0] if measures else "", 2), (measures[1] if len(measures) > 1 else "", 2)):
    report(bool(line) and line.count(" | ") == cells - 1 and line.endswith(" |") and " | |" not in line, f"row has {cells} cells: {line[:60]}")
report(any(line.startswith("### AD-58 · ") for line in A), "archive part E contains AD-58 heading")
report(any(line.startswith("**Kết quả.** Đóng ở mức L3 trong lab sau bảy lượt") for line in A), "archive part E has Kết quả")
report(any(line.startswith("**Thách thức dành cho người phản biện.**") for line in A), "archive part E has Thách thức")
report(len(N) == 1 and N[0].startswith("137. ") and N[0].endswith("Lượt 86."), f"one lesson line 137: {[line[:12] for line in N]}")
lock = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lock["fingerprints"])
report(keys[-1].startswith("1855f6266233") and len(keys) == 204 and keys[-2].startswith("e988ca1723de"), "fingerprint matches lock file")
GONE = ("ở đầu mười hai lượt 74", "trong khi cả mười hai lượt vẫn được kích hoạt", "Tám mươi lăm lượt định kỳ", "tám mươi bốn lượt có tiến triển",
        "Đầu lượt 86 nếu vẫn báo như vậy", "203 fingerprint trong tệp khóa (3 lần append trong lượt);", "và của báo giá ở mức 3;",
        "DONE 21, OPEN 37, IN_PROGRESS 1", "| Lượt đã lấy khóa, tính dồn | 85 |", "| Trong đó có tiến triển | 84 |",
        "| Lượt có tiến triển từ review 8 gần nhất | 3 |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 19 |")
for phrase in GONE:
    report(body.count(phrase) == 0, f"gone: {phrase[:80]!r} ({body.count(phrase)})")
print("BAD checks:", bad)
sys.exit(0 if bad == 0 else 1)
