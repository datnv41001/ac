"""Run 131 (main session, post-release): third repair of tmp/r131_evidence.py — the assertion added by the second repair stopped
rehearsal 2 for a real fault of the original tool: hashes-131.txt is written but was never put on the tool's list (its count and
its print left the file out). One line added after the hashes file is written.
Usage: r131m_fix_post3.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_evidence.py"
t = path.read_text(encoding="utf-8")
OLD = '''fresh(f"hashes-{RUN}.txt", hashes)\n'''
NEW = OLD + '''copied.append(f"hashes-{RUN}.txt")\n'''
assert t.count(OLD) == 1, t.count(OLD)
t = t.replace(OLD, NEW)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131_evidence.py repaired: hashes file put on the list; {len(t.splitlines())} lines")
