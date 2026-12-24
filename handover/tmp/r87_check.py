"""Run 87: count the phrases of the preview by script (zero lint problems is not proof).
Usage: r87_check.py <repo> <W> [--file <preview>]"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = Path(sys.argv[sys.argv.index("--file") + 1]) if "--file" in sys.argv else W / "tmp" / "r87_preview.txt"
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


report(len(L) == 31, f"ledger has 31 new non-empty lines: {len(L)}")
row = one("| Hạng mục đang làm |")
for phrase in ("`AD-57` đang làm (IN_PROGRESS)", "phiếu 15 trường ở mục 8 lập trước khi viết mã",
               "lượt 88 lấy khóa bằng mã `AD-57` và viết mã phần một theo phiếu.", "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"):
    once(row, phrase, "Hạng mục đang làm")
row = one("| Việc kế |")
for phrase in ("`AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của hai module) còn mở; `AD-57` đang làm;",
               "`AD-57` (SAA-09 ngoài tín hiệu nghiệm thu trong sandbox: trung tâm trợ giúp, phiếu hỗ trợ nối AD-06, cờ tính năng theo tenant) đã mở bằng phiếu",
               "Việc kế: viết mã phần một của `AD-57` (phép thử cháy trước, migration v2, API), rồi trang/phần hai và đóng ở mức L3 trong lab, rồi AD-60, AD-59 theo review 8 lần thứ 10; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. |"):
    once(row, phrase, "Việc kế")
row = one("| Lượt trước |")
for phrase in ("2026-12-14, 04:29 đến ", "`AD-57` (IN_PROGRESS), không gọi mô hình. Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã",
               "5 quyết định thiết kế ở lưu trữ phần B và 3 nguồn ở phần C.",
               "Không viết mã, không chạy lại bộ thử (sàn giữ nguyên 1171 thu thập, 729 đạt, 442 bỏ qua trên `424b4f4`).",
               "lượt thứ mười bốn liên tiếp, trong khi lượt vẫn tới |"):
    once(row, phrase, "Lượt trước")
row = one("| Lịch |")
for phrase in ("(lần kiểm gần nhất 14/12/2026 lúc 04:27)", "ở đầu mười bốn lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86 và 87 liên tiếp",
               "(lượt này mở lúc 04:29, 4 phút sau khi lượt 86 nhả khóa lúc 04:25:37)",
               "Tám mươi bảy lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi sáu lượt có tiến triển",
               "trong khi cả mười bốn lượt vẫn được kích hoạt và tới"):
    once(row, phrase, "Lịch")
row = one("| Chờ chủ dự án |")
once(row, "(AD-57, phần ngoài tín hiệu nghiệm thu của SAA-09): cấu hình model và chọn nhà cung cấp ngoài (XD-02);", "Chờ chủ dự án")
for prefix, value, pattern in (
        ("Lượt đã lấy khóa, tính dồn", "87", r"^\| Lượt đã lấy khóa, tính dồn \| 87 \| Không \|$"),
        ("Trong đó có tiến triển", "86", r"^\| Trong đó có tiến triển \| 86 \| Không \|$"),
        ("Lượt có tiến triển từ review 8 gần nhất", "5", r"^\| Lượt có tiến triển từ review 8 gần nhất \| 5 \| Sau review quản trị lần thứ 10; review gần nhất ở đầu lượt 02:40 ngày 14/12/2026 \|$"),
        ("Lượt có tiến triển từ lần rà 32 gần nhất", "21", r"^\| Lượt có tiến triển từ lần rà 32 gần nhất \| 21 \| Chỉ sau một lần rà 32; review 8 không đổi số này \|$")):
    hits = [line for line in L if line.startswith(f"| {prefix} |")]
    report(len(hits) == 1 and bool(re.match(pattern, hits[0])), f"counter row {prefix!r} == {value}")
row = next((line for line in L if line.startswith("**Checkpoint cho lượt kế")), "")
for phrase in ("Việc ưu tiên: lượt 88 lấy khóa bằng mã `AD-57`", "Lịch: ở đầu mười bốn lượt 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86 và 87 liên tiếp",
               "Đầu lượt 88 nếu vẫn báo như vậy"):
    once(row, phrase, "checkpoint")
row = next((line for line in L if line.startswith("| AD-57 | 3 · ")), "")
report(row.endswith("| IN_PROGRESS |") and "Mở bằng phiếu 15 trường ở mục 8 ở lượt 87" in row, "section 7 row of AD-57 is IN_PROGRESS")
row = one("| Hạng mục của vòng tự động |")
once(row, "62 hạng mục (AD-00 đến AD-61): DONE 22, OPEN 36, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |", "summary")
row = one("| Kế tiếp |")
report(bool(re.search(r"; Lượt 87 \(\d\d:\d\d\): mở AD-57 bằng phiếu 15 trường ở mục 8 trước khi viết mã \(5 quyết định ở phần B, 3 nguồn ở phần C, không viết mã\) \|$", row)), "Kế tiếp ends with run 87")
FIELDS = {re.match(r"^\| (\d+)\. ", line).group(1): line for line in L if re.match(r"^\| \d+\. ", line)}
report(sorted(FIELDS, key=int) == [str(n) for n in range(1, 16)], f"AD-57 sheet carries all 15 fields: {sorted(FIELDS, key=int)}")
report(any(line.startswith("### AD-57 · ") for line in L), "ledger carries AD-57 sheet heading")

journal = [line for line in A if line.startswith("| 2026-12-14, 04:29 đến ")]
decisions = [line for line in A if line.startswith("| 14/12/2026 | ") and ("Vòng tự động" in line)]
sources = [line for line in A if line.startswith("| 14/12/2026 | ") and ("Vòng tự động" not in line)]
report(len(A) == 9 and len(journal) == 1 and len(decisions) == 5 and len(sources) == 3, f"archive: 1 journal + 5 decisions + 3 sources = {len(A)} ({len(journal)}/{len(decisions)}/{len(sources)})")
for line in A:
    report(line.count(" | ") == 5 and line.endswith(" |") and " | |" not in line, f"archive 6-cell row: {line[:65]}")
report(len(N) == 0, f"no new lesson in opening run: {len(N)}")

GONE = ("ở đầu mười ba lượt 74", "trong khi cả mười ba lượt vẫn được kích hoạt", "Tám mươi sáu lượt định kỳ", "tám mươi lăm lượt có tiến triển",
        "Đầu lượt 87 nếu vẫn báo như vậy", "DONE 22, OPEN 37, IN_PROGRESS 0",
        "| Lượt đã lấy khóa, tính dồn | 86 |", "| Trong đó có tiến triển | 85 |",
        "| Lượt có tiến triển từ review 8 gần nhất | 4 |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 20 |")
for phrase in GONE:
    report(body.count(phrase) == 0, f"gone: {phrase[:80]!r} ({body.count(phrase)})")
print("BAD checks:", bad)
sys.exit(0 if bad == 0 else 1)
