"""Any text file with its long lines cut into numbered pieces (for a reader with a line limit). Usage: r42_wrap_generic.py <in> <out> [width]"""
import sys
WIDTH = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
rows = open(sys.argv[1], encoding="utf-8").read().split("\n")
out = []
for number, row in enumerate(rows, 1):
    pieces = [row[start:start + WIDTH] for start in range(0, len(row), WIDTH)] or [""]
    for index, piece in enumerate(pieces, 1):
        out.append(f"[{number}/{index}] {piece}" if len(pieces) > 1 else piece)
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out))
