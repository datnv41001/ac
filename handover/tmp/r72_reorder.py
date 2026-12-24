"""Run 72: swap steps 4 and 5 of the journey draft. The contact approves the claim first (that action reads the list again),
then the owner changes the image rights, so the contact's page still shows the first revision of the image rights when they try
to approve it. The needles live in this file because they hold Vietnamese letters.
Usage: r72_reorder.py <draft journey>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
rows = path.read_text(encoding="utf-8").split("\n")
starts = [n for n, line in enumerate(rows) if line.startswith("            # 4. The owner changes the image rights")]
mids = [n for n, line in enumerate(rows) if line.startswith("            # 5. The contact approves the claim")]
ends = [n for n, line in enumerate(rows) if line.startswith("            # 6. The contact approves the image rights")]
assert len(starts) == len(mids) == len(ends) == 1 and starts[0] < mids[0] < ends[0], (starts, mids, ends)
start, mid, end = starts[0], mids[0], ends[0]
first, second = rows[start:mid], rows[mid:end]
assert first[-1] == "" and second[-1] == "", (first[-1], second[-1])
first = [line.replace("# 4. The owner changes", "# 5. The owner changes", 1) for line in first]
second = [line.replace("# 5. The contact approves", "# 4. The contact approves", 1) for line in second]
rows[start:end] = second + first
path.write_text("\n".join(rows), encoding="utf-8", newline="\n")
order = [line.strip()[:60] for line in rows if line.strip().startswith(("# 3.", "# 4.", "# 5.", "# 6.", "# 7.", "# 8.", "# 9.", "# 10."))]
print(len(rows), "lines")
for line in order:
    print(" ", line.encode("ascii", "replace").decode("ascii"))
