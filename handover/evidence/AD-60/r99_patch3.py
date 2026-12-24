"""Run 99: the head of the floor row says «trên cây sạch» when the default suite ran on a committed tree.
Usage: r99_patch3.py <r99.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = 'tree = re.search(r"trên cây `([0-9a-f]{7})`", san)'
new = 'tree = re.search(r"trên cây (?:sạch )?`([0-9a-f]{7})`", san)'
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new), encoding="utf-8")
print("patched:", new)
