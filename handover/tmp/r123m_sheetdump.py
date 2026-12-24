# r123m_sheetdump.py — run 123 (main session): write the given rows of the ledger (by line number) to a file, wrapped.
# Usage: r123m_sheetdump.py <ledger> <out> <line>[,<line>...]
import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
out = []
for n in sys.argv[3].split(","):
    row = lines[int(n) - 1]
    out.append(f"##### line {n} ({len(row)} chars)")
    while len(row) > 1500:
        out.append(row[:1500])
        row = "    " + row[1500:]
    out.append(row)
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("rows", len(sys.argv[3].split(",")), "->", sys.argv[2])
