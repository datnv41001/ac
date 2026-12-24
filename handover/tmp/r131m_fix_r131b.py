"""Run 131 (main session): second exact-match repair of tmp/r131.py after the own rehearsal (green-item attempt 2, 15:51):
C5  the fourth ra-32 block is inserted right AFTER the third block (the precedent of run 99, as the docstring says) — the rows
    then stand in chronological order — but the assertion demanded «fourth first, third second» (newest first): the dry run
    stopped there. The assertion now demands four blocks in chronological order and the new block exactly between the third
    block and the list that follows it.
Usage: r131m_fix_r131b.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131.py"
text = path.read_text(encoding="utf-8")
OLD = 'assert order[0].startswith("**Rà 32 (lần thứ tư") and order[1].startswith("**Rà 32 (lần thứ ba"), order\n'
NEW = ('assert len(order) == 4 and order[0].startswith("**Rà 32 (ghi ở lượt ") and order[1].startswith("**Rà 32 (lần thứ hai") \\\n'
       '    and order[2].startswith("**Rà 32 (lần thứ ba") and order[3].startswith("**Rà 32 (lần thứ tư"), order  # chronological: the new block right after the third (the precedent of run 99)\n'
       '_i3r = next(i for i, r in enumerate(c.rows) if r.startswith("**Rà 32 (lần thứ ba"))\n'
       'assert c.rows[_i3r + 1] == "" and c.rows[_i3r + 2] == BLOCK and c.rows[_i3r + 3] == "" and c.rows[_i3r + 4].startswith("- AD-04"), "the fourth block must stand between the third block and the list after it"\n')
assert text.count(OLD) == 1, text.count(OLD)
text = text.replace(OLD, NEW)
ast.parse(text)
path.write_text(text, encoding="utf-8", newline="\n")
print(f"r131.py: C5 repaired ({len(text.splitlines())} lines)")
