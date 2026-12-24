"""Run 131 (main session, post-release): fourth repair of tmp/r131_spotcheck.py — seed 12 (the item hash altered in «Kế tiếp»)
turned no check red: no check read that segment. One check added: the segment of run 131 in «Kế tiếp» names the item commit,
the new floor and the two arms.
Usage: r131m_fix_spotcheck4.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_spotcheck.py"
t = path.read_text(encoding="utf-8")
OLD = '''phép thử |" in [r for r in arc_lines if r.startswith(f"| Phép thử và đột biến của phần một của `AD-61` (")][0])
'''
NEW = OLD + '''        check("«Kế tiếp»: the segment of run 131 names the item commit, the two arms and the new floor",
              f"Lượt {RUN} ({AT}):" in KE_LINE and f"`{CODE}`" in KE_LINE and f"ba dòng ma trận; SQLite {D['sqlite'][0]} đạt {D['sqlite'][1]} bỏ qua, lab {D['lab'][0]} đạt; sàn mới {D['floor']['collected']}" in KE_LINE)
'''
assert t.count(OLD) == 1, t.count(OLD)
t = t.replace(OLD, NEW)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"spot check: one check added for «Kế tiếp»; {len(t.splitlines())} lines")
