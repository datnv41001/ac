"""Read-only. Print ledger lines from START to STOP (1-based, inclusive), wrapped, to a UTF-8 file; with A:B only the
characters A..B of each line. Usage: r65_print_lines.py <ledger> <out> <start> <stop> [A:B]"""
import sys
from pathlib import Path

ledger, out = Path(sys.argv[1]), Path(sys.argv[2])
start, stop = int(sys.argv[3]), int(sys.argv[4])
cut = sys.argv[5] if len(sys.argv) > 5 else None
rows = ledger.read_text(encoding="utf-8").split("\n")
lines = []
for n in range(start - 1, min(stop, len(rows))):
    text = rows[n]
    if cut:
        a, b = (int(x) if x else None for x in cut.split(":"))
        text = text[a:b]
    lines.append(f"[{n + 1}]")
    lines.extend([text[k:k + 900] for k in range(0, len(text), 900)] or [""])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", len(lines), "lines")
