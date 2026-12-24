"""Run 99, read-only: print the lines of the two review models that the run needs (structure of r82.py, the ra-32 block of r65.py).
Usage: r99_models.py <tmp dir> <out>"""
import re
import sys
from pathlib import Path

tmp, out = Path(sys.argv[1]), Path(sys.argv[2])
res = []
r82 = (tmp / "r82.py").read_text(encoding="utf-8").split("\n")
res.append("== r82.py: " + str(len(r82)) + " lines")
want = re.compile(r"counters|c\.review|Phạm vi|review_note|R8|R32|NEXT|journal|Lượt trước|c\.fact\(|c\.swap|c\.replace|c\.pipe|c\.after|c\.lesson|c\.write|c\.head|c\.clock|c\.automation|c\.model_calls|def |^[A-Z_0-9]+ = |DRY|argv|labels|tally|folded|BUSY")
for n, line in enumerate(r82, 1):
    if want.search(line):
        res.append(f"{n}: " + (line if len(line) <= 520 else line[:520] + " …[cut " + str(len(line) - 520) + "]"))
r65 = (tmp / "r65.py").read_text(encoding="utf-8").split("\n")
res.append("== r65.py: " + str(len(r65)) + " lines")
for n, line in enumerate(r65, 1):
    if re.search(r"Rà 32|c\.after|c\.decision|counters|NEXT_R|review_note|c\.review", line):
        res.append(f"{n}: " + (line if len(line) <= 1500 else line[:1500] + " …[cut " + str(len(line) - 1500) + "]"))
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines;", out.stat().st_size, "bytes")
