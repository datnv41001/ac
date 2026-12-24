"""Run 117: show WHERE two masked lines differ (first differing character with context on both sides).
Usage: r117_cmpdiff.py <comparison file of r116_cmp.py> <out>"""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
out = []
for n, row in enumerate(rows):
    if row.startswith("REH: ") and n + 1 < len(rows) and rows[n + 1].startswith("REAL: "):
        a, b = row[5:], rows[n + 1][6:]
        k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        out += [f"first difference at character {k} of {len(a)} / {len(b)}", "REH:  …" + a[max(0, k - 160):k + 200], "REAL: …" + b[max(0, k - 160):k + 200], ""]
    elif row.startswith("#####"):
        out.append(row)
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(out), "lines")
