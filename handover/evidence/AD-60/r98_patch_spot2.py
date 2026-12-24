"""Run 98: patch the spot check after its first run (the hold minutes were typed from the dry-run preview, 153; the real
write and the release measured 156). Each replacement must match exactly once.
Usage: r98_patch_spot2.py <r98_spotcheck.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
EDITS = [
    ("7, 146, 153, 99)", "7, 146, HELD, 99)"),
    ('check("facts file: run 98, item AD-60, head d0488a6, kind failed',
     'HELD = int(re.search(r"age=([0-9]+) minutes", log("AD-60g-release.log")).group(1))  # the minutes the release tool measured\n'
     'check("facts file: run 98, item AD-60, head d0488a6, kind failed'),
    ('and "phiên làm việc đứng khoảng 146 phút trong lúc chờ một tác tử chỉ đọc đọc trọn sổ ở nền (490 dòng bọc); khi tiếp tục thì khóa đã 153 phút, quá hạn hai giờ, nên chốt ngay" in prev_row',
     'and f"phiên làm việc đứng khoảng 146 phút trong lúc chờ một tác tử chỉ đọc đọc trọn sổ ở nền (490 dòng bọc); khi tiếp tục thì khóa đã {HELD} phút, quá hạn hai giờ, nên chốt ngay" in prev_row'),
    ('SENT = "Lặp lại ở lượt 98 (AD-60, khóa từ 18:51 ngày 14/12/2026, 153 phút khi chốt):',
     'SENT = f"Lặp lại ở lượt 98 (AD-60, khóa từ 18:51 ngày 14/12/2026, {HELD} phút khi chốt):'),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8")
print("patched", len(EDITS))
