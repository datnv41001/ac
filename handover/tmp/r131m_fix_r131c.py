"""Run 131 (main session): third exact-match repair of tmp/r131.py after reading the REAL preview of the own rehearsal
(green-item attempt 2 + part C dry runs, tmp/r131m-readpreview-green-item.txt, read span by span at 15:55):
  C9  «Việc kế» ra-32 history: «… lộ trình giữ thứ tự. lần thứ tư ở đầu lượt 131 …» — a lower-case clause after a full stop;
      the third block's final full stop becomes a semicolon;
  C10 checkpoint «Bắt đầu bằng»: «… ở đầu lướtkèm phần một của hạng mục» / «… ở đầu lướtkhông có commit hạng mục» — two
      concatenated literals without a space;
  C11 (item shape) «chưa viết mã» would read false once the tests of part one are committed: «Hạng mục đang làm» and the
      checkpoint say «chưa có mã sản phẩm — hạng mục chỉ thêm phép thử và dòng ma trận» (the sheet's field 1 keeps its
      sentence: it describes run 130). The tool-list sentences that quote r76.py are not about AD-61 and stay.
Usage: r131m_fix_r131c.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131.py"
text = path.read_text(encoding="utf-8")
EDITS = [
    ('c.swap(VK, R32HIST, R32HIST + f" lần thứ tư ở đầu lượt {RUN}: lộ trình giữ thứ tự.")\n',
     'c.swap(VK, R32HIST, R32HIST[:-1] + f"; lần thứ tư ở đầu lượt {RUN}: lộ trình giữ thứ tự.")  # the third block ends with a full stop: it becomes a semicolon\n'),
    ('("kêm phần một của hạng mục), " if HAS_ITEM else "không có commit hạng mục), ")', None),  # placeholder, replaced below
    ('c.swap(HD, HD_PLAN.group(0), HDNEW)\n',
     'c.swap(HD, HD_PLAN.group(0), HDNEW)\n'
     'if HAS_ITEM:  # «chưa viết mã» would read false once the tests of part one are committed\n'
     '    NCM1 = "quét dòng 3 — độ rộng chờ G-9; chưa viết mã)"\n'
     '    assert c.rows[c._line(HD)].count(NCM1) == 1, c.rows[c._line(HD)].count(NCM1)\n'
     '    c.swap(HD, NCM1, "quét dòng 3 — độ rộng chờ G-9; chưa có mã sản phẩm — hạng mục chỉ thêm phép thử và dòng ma trận)")\n'),
    ('CPNEW = c.rows[c._line(CP)]\n',
     'if HAS_ITEM:  # the same sentence of the checkpoint\n'
     '    NCM2 = "trước khi viết mã; chưa viết mã; quyết định thiết kế ở lưu trữ phần B."\n'
     '    assert cp.count(NCM2) == 1, cp.count(NCM2)\n'
     '    c.swap(CP, NCM2, f"trước khi viết mã; chưa có mã sản phẩm — hạng mục chỉ thêm phép thử và dòng ma trận —, phép thử của phần một có từ lượt {AT} ngày {WDAY}; quyết định thiết kế ở lưu trữ phần B.")\n'
     'CPNEW = c.rows[c._line(CP)]\n'),
]
EDITS[1] = ('("kèm phần một của hạng mục), " if HAS_ITEM else "không có commit hạng mục), ")',
            '(" kèm phần một của hạng mục), " if HAS_ITEM else " — không có commit hạng mục), ")')
for n, (old, new) in enumerate(EDITS, 1):
    count = text.count(old)
    assert count == 1, (n, count, old[:80])
    text = text.replace(old, new)
ast.parse(text)
path.write_text(text, encoding="utf-8", newline="\n")
print(f"r131.py: C9, C10, C11 repaired ({len(text.splitlines())} lines)")
