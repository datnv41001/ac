"""Run 131 (main session): print only the spans that differ between two text files (token diff), with a little context on
both sides — used to confirm that a repair changed exactly the intended passages of the preview reading.
Usage: r131m_spandiff.py <old file> <new file> [context tokens]"""
import difflib
import re
import sys
from pathlib import Path

old, new = (Path(p).read_text(encoding="utf-8") for p in sys.argv[1:3])
CTX = int(sys.argv[3]) if len(sys.argv) > 3 else 14
tok = re.compile(r"\S+|\s+")
a, b = tok.findall(old), tok.findall(new)
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
n = 0
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    n += 1
    before = "".join(a[max(0, i1 - CTX):i1])
    after = "".join(a[i2:i2 + CTX])
    print(f"--- {n}. {tag}")
    print(f"    OLD …{before}【{''.join(a[i1:i2])}】{after}…")
    print(f"    NEW …{before}【{''.join(b[j1:j2])}】{after}…")
print(f"{n} differing span(s); old {len(old)} chars, new {len(new)} chars")
