"""Dump chosen ledger rows, wrapped, for reading. Usage: r54_dump_rows.py <ledger> <out> <line numbers, comma separated> [width]"""
import sys

rows = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
width = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
out = open(sys.argv[2], "w", encoding="utf-8", newline="\n")
for n in (int(x) for x in sys.argv[3].split(",")):
    r = rows[n - 1]
    pieces = [r[s:s + width] for s in range(0, len(r), width)]
    for i, p in enumerate(pieces, 1):
        out.write(f"L{n}/{len(pieces)}| {p}\n")
out.close()
print("dumped", len(pieces), "pieces of the last row")
