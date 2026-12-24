"""Run 100, read-only: print the archive's review headings and the first (f) clause of the given archive lines (to check a citation).
Usage: r100_f_clauses.py <archive> <out> <line numbers, comma separated>"""
import re
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out = []
for i, r in enumerate(rows):
    if r.startswith("**Review") or r.startswith("#"):
        out.append(f"{i + 1} {r[:110]}")
for n in [int(x) for x in sys.argv[3].split(",")]:
    row = rows[n - 1]
    out.append(f"{n} head: {row[:60]}")
    for m in list(re.finditer(re.escape("(f)"), row))[:1]:
        out.append(f"{n} (f) …" + row[m.start(): m.start() + 520])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines")
