"""Run 98: second patch of the spot check: the stall minutes come from the facts file (145), not from memory.
Usage: r98_patch_spot3.py <r98_spotcheck.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
EDITS = [
    ('7, 146, HELD, 99)', '7, F["stall_minutes"], HELD, 99)'),
    ('146 stall minutes, 153 held minutes at the write', 'the stall minutes (145) and the hold minutes (156) measured by the write and by the release'),
    ('f"phiên làm việc đứng khoảng 146 phút trong lúc chờ một tác tử chỉ đọc đọc trọn sổ ở nền (490 dòng bọc)',
     'f"phiên làm việc đứng khoảng {F[\'stall_minutes\']} phút trong lúc chờ một tác tử chỉ đọc đọc trọn sổ ở nền (490 dòng bọc)'),
    ('and "phiên làm việc đứng khoảng 145 phút (đồng hồ 18:55:39 trước khi đứng, 21:21:21 khi tiếp tục)" in jr',
     'and f"phiên làm việc đứng khoảng {F[\'stall_minutes\']} phút (đồng hồ 18:55:39 trước khi đứng, 21:21:21 khi tiếp tục)" in jr'),
    ('and "(0) Bài học lượt 98: có khóa lúc 18:51 nhưng phiên đứng khoảng 145 phút trong lúc chờ tác tử đọc sổ chạy nền trả lời" in cp',
     'and f"(0) Bài học lượt 98: có khóa lúc 18:51 nhưng phiên đứng khoảng {F[\'stall_minutes\']} phút trong lúc chờ tác tử đọc sổ chạy nền trả lời" in cp'),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:60])
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8")
print("patched", len(EDITS))
