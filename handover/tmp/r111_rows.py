"""Run 111: write the rows that differ in meaning from the provisional reading (the reader text, the remarks, the repaired rows) to a file."""
import sys
from pathlib import Path
src, prev, dst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = src.read_text(encoding="utf-8").split("\n")
out = []
for i, line in enumerate(lines):
    if line.startswith("##### CHANGED ROW | Lượt trước"):
        out.extend(lines[i:i + 18])
    if line.startswith("##### CHANGED ROW | MKT-14 ở sandbox"):
        out.extend(lines[i:i + 5])
    if line.startswith("##### CHANGED ROW | Hạng mục đang làm"):
        out.extend(lines[i:i + 9])
j = next(line for line in prev.read_text(encoding="utf-8").split("\n") if line.startswith("| 2026-12-15, 11:01 đến"))
out.append("JOURNAL WHOLE ROW: " + j)
dst.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("written", len(out), "| journal chars", len(j))
