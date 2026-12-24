"""Third proofreading pass of r63.py: the padding of the lock tool's lines is matched by a pattern, not by a typed string.
Usage: r63_fix3.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
OLD = ' and "already recorded           : True" in LOCK and FP != FIRST'
NEW = ' and re.search(r"already recorded\s+: True", LOCK) and FP != FIRST'
assert text.count(OLD) == 1, text.count(OLD)
path.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
print("applied")
