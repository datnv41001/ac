"""Run 131 (main session): repair of tmp/r131m_memory_patch.py — reading the rehearsal's preview showed «NEW FLOOR
amc-run-131-closed.md»: the floor variable NEW was shadowed by the file-name variable NEW of the same name. The floor variables
are renamed FLOOR / FLOOR_OLD (six short anchors, each found exactly once).
Usage: r131m_fix_memvar.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131m_memory_patch.py"
t = path.read_text(encoding="utf-8")
EDITS = [
    ('NEW, OLD = "/".join(', 'FLOOR, FLOOR_OLD = "/".join('),
    ("s → NEW FLOOR {NEW}, measured on the tree", "s → NEW FLOOR {FLOOR}, measured on the tree"),
    ("(before: {OLD} on `{D['old_head']}`;", "(before: {FLOOR_OLD} on `{D['old_head']}`;"),
    ("NEW floor {NEW} on `{ITEM}`", "NEW floor {FLOOR} on `{ITEM}`"),
    ("NEW FLOOR {NEW} measured on the tree", "NEW FLOOR {FLOOR} measured on the tree"),
    ("subtests; before: {OLD} on `{D['old_head']}`", "subtests; before: {FLOOR_OLD} on `{D['old_head']}`"),
    ("| floor {NEW} |", "| floor {FLOOR} |"),
    ("; new floor {NEW}; the records agent STOPPED", "; new floor {FLOOR}; the records agent STOPPED"),  # the frontmatter description
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:60])
    t = t.replace(old, new)
left = [i for i, l in enumerate(t.split("\n"), 1) if "FLOOR {NEW}" in l or "floor {NEW}" in l or "{OLD}" in l]  # `{NEW}` alone is the file name (legitimate)
assert not left, (left, "a use of the shadowed names is left")
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131m_memory_patch.py repaired: floor variables renamed ({len(EDITS)} anchors); {len(t.splitlines())} lines")
