"""Run 99: the floor row names the tree first and gives the counts at the end of its parenthetical, so the reader takes the two apart.
Usage: r99_patch2.py <r99.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
lines = p.read_text(encoding="utf-8").split("\n")
BS = chr(92)
at = [n for n, line in enumerate(lines) if line == "    return [m.group(1)] + [int(m.group(n)) for n in (2, 3, 4, 5)]"]
assert len(at) == 1, at
n = at[0]
assert "Mặc định " in lines[n - 2] and "trên cây" in lines[n - 2] and "subtest đạt" in lines[n - 1], lines[n - 2:n]
new = [
    '    tree = re.search(r"trên cây `([0-9a-f]{7})`", san)',
    '    m = re.search(r"(' + BS + 'd+) phép thử thu thập, (' + BS + 'd+) đạt, (' + BS + 'd+) bỏ qua, 0 lỗi, 0 xfail, (' + BS + 'd+) subtest đạt", san[tree.start():])',
    "    return [tree.group(1)] + [int(m.group(n)) for n in (1, 2, 3, 4)]",
]
lines[n - 2:n + 1] = new
p.write_text("\n".join(lines), encoding="utf-8")
print("patched floor_at:")
for line in new:
    print("   " + line)
