"""Run 113: a reading copy of the reading file of the closing preview: every line is kept; a line over 1500 characters (a whole sheet row
whose text was read before: only its end was appended to) keeps its last 520 characters, which holds the splice and the appended text.
Usage: r113_cutread.py <reading file> <out>"""
import sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
out, cut = [], 0
for line in src.read_text(encoding="utf-8").split("\n"):
    if len(line) > 1500:
        out.append(f"[…{len(line) - 520} characters cut; the last 520:] " + line[-520:])
        cut += 1
    else:
        out.append(line)
dst.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"reading copy: {len(out)} lines, {sum(len(x) for x in out)} chars, {cut} long lines cut to their last 520 characters")
