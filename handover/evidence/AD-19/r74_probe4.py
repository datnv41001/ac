"""Run 74, read-only: the last three rows of archive part G and what follows the table (the model for a new proposal).
Usage: r74_probe4.py <repo> <out>"""
import sys
from pathlib import Path

A = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
g = next(n for n, line in enumerate(A) if line.startswith("## G."))
rows = [n for n in range(g, len(A)) if A[n].startswith("| G-")]
last = rows[-1]
out = [f"part G at line {g + 1}; rows {[A[n][:6] for n in rows]}; last row at line {last + 1}"]
for n in rows[-3:]:
    out.append(f"line {n + 1} | {len(A[n])} chars | " + A[n][:1500])
out.append("after the table: " + repr([x[:100] for x in A[last + 1:last + 6]]))
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines")
