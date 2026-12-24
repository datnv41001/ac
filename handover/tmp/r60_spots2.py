"""Run 60 helper, read only: print the tail of one ledger row, the new measure row and the lessons of a closing preview.
Usage: r60_spots2.py <preview> <out>"""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
out = []
for prefix, size in (("| Kế tiếp |", 900), ("| Bộ mặc định, cây `41a79b9`", 900)):
    found = [r for r in rows if r.startswith(prefix)]
    out.append(f"### {prefix} | {'found' if found else 'NOT FOUND'}")
    if found:
        line = found[0]
        out.append(f"chars {len(line)} | TAIL| " + line[-size:])
lessons = [r for r in rows if r[:3] in ("95.", "96.")]
out.append("### lessons")
out += lessons
at = [n for n, r in enumerate(rows) if r == "LESSONS"]
if at:
    out.append("### after LESSONS: " + " || ".join(rows[at[0] + 1:at[0] + 4])[:1800])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("spots2", len(out), "lines")
