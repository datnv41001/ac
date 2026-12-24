"""Run 68, read-only: a map of the wrapped ledger (line number, kind, first cell) so the rows to edit can be read at their place.
Usage: r68_map.py <wrapped ledger> <out>"""
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
out = []
for n, line in enumerate(lines, 1):
    if not line.strip():
        continue
    if line.startswith("#"):
        out.append(f"{n:4d} H {len(line):5d} {line[:110]}")
    elif line.startswith("|"):
        cells = line.split(" | ")
        out.append(f"{n:4d} T {len(line):5d} {cells[0][2:62]}")
    else:
        out.append(f"{n:4d} P {len(line):5d} {line[:110]}")
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"{len(lines)} lines, {len(out)} listed")
