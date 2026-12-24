"""Fix three formatting faults the closing script left in the AD-25 documents. Usage: ad25_fix3.py <repo>"""

import sys
from pathlib import Path

repo = Path(sys.argv[1])


def patch(name, changes):
    path = repo / name
    with open(path, newline="") as handle:
        text = handle.read()
    for old, new, count in changes:
        assert text.count(old) == count, (name, old, text.count(old))
        text = text.replace(old, new)
    for line in text.splitlines():
        assert not line.startswith("|") or line.endswith("|"), line[:80]
    with open(path, "w", newline="") as handle:
        handle.write(text)
    print("patched", name, len(changes))


measure = "5/5 bản trả về đầu phải sửa; mỗi bản một lỗi lặp trường và sáu câu bằng chứng chờ giải quyết; 5/11 trường của bản nội bộ đã đúng bằng đề xuất tất định, 6/6 trường do mô hình viết thì khác."
patch("docs/AMC-AUTO-DEV-LEDGER.md", [
    # seconds() received the unit already
    ("(365,61s s)", "(365,61 s)", 1),
    # the summary row lost its first cell
    ("\r\nAD-34: kiểm kê tài sản đánh giá AI có sẵn, bảng 21 tiêu chí", "\r\n| Kế tiếp | AD-34: kiểm kê tài sản đánh giá AI có sẵn, bảng 21 tiêu chí", 1),
    ("Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5\r\n", "Kế thừa: AD-39 đến AD-46 theo thứ tự ưu tiên ở mục 5 |\r\n", 1),
    # the quality row: the old pointer to AD-25 becomes the measurement, and the glued sentence goes
    (" Đo trên năm lần chạy của AD-25 (2026-12-11): " + measure, "", 1),
    ("Đo lại trên luồng Hà Nội: AD-25.", "Đo trên năm lần chạy của AD-25 (2026-12-11): " + measure, 1),
])
patch("docs/AMC-AUTO-DEV-ARCHIVE.md", [
    ("(365,61s s)", "(365,61 s)", 1),
])
