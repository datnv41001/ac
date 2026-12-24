"""Run 131 (main session, post-release): fourth repair of tmp/r131m_post.py — the rehearsal of the whole driver on a temporary W
(tmp/r131m_post_rehearse.sh 3) stopped at the line the first repair added: it read «closing-facts-131.txt»; the file of the
records tool is «closing-facts-131.json».
Usage: r131m_fix_post4.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131m_post.py"
t = path.read_text(encoding="utf-8")
OLD = '(E / "closing-facts-131.txt").read_text(encoding="utf-8")'
NEW = '(E / "closing-facts-131.json").read_text(encoding="utf-8")'
assert t.count(OLD) == 1, t.count(OLD)
t = t.replace(OLD, NEW)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131m_post.py repaired: facts file name; {len(t.splitlines())} lines")
