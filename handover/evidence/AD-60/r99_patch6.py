"""Run 99: three more corrections found while reading the ledger half of the dry-run preview (two parentheticals in a row in «Milestone»;
a total of mutations that may count one set twice; the origin of the stale rows).
Usage: r99_patch6.py <r99.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)


sub('"`AD-36` đóng ở mức L2 ở lượt 00:11 ngày 12/12/2026", f"`AD-36` đóng ở mức L2 ở lượt 00:10 ngày 12/12/2026 (giờ sửa lại ở lượt {RUN}',
    '"`AD-36` đóng ở mức L2 ở lượt 00:11 ngày 12/12/2026 (gói XD-02 có số đo nền và giá)", f"`AD-36` đóng ở mức L2 ở lượt 00:10 ngày 12/12/2026 (gói XD-02 có số đo nền và giá; giờ sửa lại ở lượt {RUN}')
sub("Về đột biến: năm phần của AD-60 đo {V['mutations_total']} đột biến, {V['mutations_total']} bị bắt; ở lượt 96",
    "Về đột biến: mỗi phần của AD-60 đều được đo ({MUTTEXT}); ở lượt 96")
sub("Các dòng lỗi thời của sổ tìm thấy ở lần đọc trọn lượt {RUN - 2} đã sửa ở lượt {RUN} bằng phép thay có đối chiếu (tám dòng:",
    "Các dòng lỗi thời của sổ (bản đọc trọn lượt {RUN - 2} và bản đọc trọn lượt {RUN}) đã sửa ở lượt {RUN} bằng phép thay có đối chiếu (tám dòng:")
p.write_text(s, encoding="utf-8")
print("patched three passages")
