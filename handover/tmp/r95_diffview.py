"""Run 95: compare two rendered previews line by line; for every differing line print the differing middle of the old and the
new line (common prefix and suffix cut), so that only what really changed has to be read.
Usage: r95_diffview.py <provisional view> <real view>"""
import sys
from pathlib import Path

a = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
b = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
assert len(a) == len(b), (len(a), len(b))
same = 0
for n, (old, new) in enumerate(zip(a, b), 1):
    if old == new:
        same += 1
        continue
    p = 0
    while p < min(len(old), len(new)) and old[p] == new[p]:
        p += 1
    s = 0
    while s < min(len(old), len(new)) - p and old[-1 - s] == new[-1 - s]:
        s += 1
    print(f"--- line {n}: old {len(old)} -> new {len(new)} chars | head: {old[max(0, p - 40):p + 60]!r}")
    print("    OLD:", old[p:len(old) - s][:700])
    print("    NEW:", new[p:len(new) - s][:700])
print(f"lines {len(a)}; identical {same}; differing {len(a) - same}")
