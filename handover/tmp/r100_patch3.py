"""Run 100: in the row of the current item the parenthetical about review 8 stayed attached to the wrong phrase after the sentence
was rewritten (read in the dry-run preview). Usage: r100_patch3.py <r100.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = "ở lưu trữ phần B (review 8 lần thứ {N['review_no']}), rồi các phần ba đến năm, tài liệu"
new = "ở lưu trữ phần B (quyết định của lượt {RUN}; thứ tự của review 8 lần thứ {N['review_no']}), rồi các phần ba đến năm, tài liệu"
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new), encoding="utf-8")
print("r100.py patched: 1 swap")
