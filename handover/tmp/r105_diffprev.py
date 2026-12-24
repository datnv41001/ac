"""Run 105: compare the provisional preview with the real one, line by line; print every differing span.
Usage: r105_diffprev.py <provisional preview> <real preview> <out>"""
import difflib
import sys
from pathlib import Path

a = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
b = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
out = [f"lines: provisional {len(a)}, real {len(b)}"]
pairs = 0
if len(a) == len(b):
    for n, (x, y) in enumerate(zip(a, b), 1):
        if x == y:
            continue
        pairs += 1
        out.append(f"--- line {n} differs ({len(x)} -> {len(y)} chars)")
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            if tag != "equal":
                out.append(f"   [{tag}] «{x[i1:i2]}» -> «{y[j1:j2]}»   at …{x[max(0, i1 - 30):i1]}|{x[i2:i2 + 30]}…")
out.append(f"differing lines: {pairs}")
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(out[0], "|", out[-1])
