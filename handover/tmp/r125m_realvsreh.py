"""Run 125 (main session): the REAL preview of the closing (dry run under the lock) against the last green REHEARSAL preview of the
finished mode, line by line: equal lines are counted only; differing lines are shown as a TOKEN diff (replace / insert /
delete blocks with a little context), so that the main session reads every passage that differs from what it already read.
Usage: r125m_realvsreh.py <real preview> <rehearsal preview> <out>"""
import difflib
import re
import sys
from pathlib import Path

real, reh, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
a = reh.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
b = real.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
TOK = re.compile(r"[\w]+|[^\w\s]|\s+")
lines = [f"real {real.name}: {len(b)} lines | rehearsal {reh.name}: {len(a)} lines"]
same = differ = 0
for n, (x, y) in enumerate(zip(a, b), 1):
    if x == y:
        same += 1
        continue
    differ += 1
    tx, ty = TOK.findall(x), TOK.findall(y)
    sm = difflib.SequenceMatcher(None, tx, ty, autojunk=False)
    blocks = [op for op in sm.get_opcodes() if op[0] != "equal"]
    lines.append(f"=== line {n}: {len(blocks)} differing passages | rehearsal {len(x)} chars -> real {len(y)} chars | head: {y[:70]}")
    shown = 0
    for tag, i1, i2, j1, j2 in blocks:
        if shown >= 40:
            lines.append("   … more passages not shown")
            break
        shown += 1
        before = "".join(tx[max(0, i1 - 6):i1])
        old = "".join(tx[i1:i2])
        new = "".join(ty[j1:j2])
        after = "".join(tx[i2:i2 + 6])
        lines.append(f"   [{tag}] …{before}⟦-{old}⟧⟦+{new}⟧{after}…")
if len(a) != len(b):
    lines.append(f"LINE COUNT DIFFERS: rehearsal {len(a)} vs real {len(b)}")
lines.append(f"SUMMARY: {same} lines equal, {differ} lines differ")
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(lines[-1], "->", out.name, "|", out.stat().st_size, "bytes")
