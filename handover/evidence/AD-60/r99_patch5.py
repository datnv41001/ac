"""Run 99: two sentences of the review corrected after reading the dry-run preview against the journal rows of runs 94 to 97.
Usage: r99_patch5.py <r99.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)


sub("lượt 97 ghi một lỗi sản phẩm khi đo đột biến; cùng dạng với review lần thứ 8 và 9. ",
    "lượt 97 thiếu một route đọc một kết quả cho tới khi phép thử hành trình bắt; cùng dạng với review lần thứ 8 và 9. ")
sub("(b) AD-60 mở bằng phiếu {15} trường với {6} quyết định thiết kế (lượt {V['short8']}), rồi có đủ mã",
    "(b) AD-60 mở bằng phiếu 15 trường ở lượt {V['short8']} (sáu quyết định thiết kế tính đến lượt này), rồi có đủ mã")
p.write_text(s, encoding="utf-8")
print("patched two sentences")
