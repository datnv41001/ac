# r122m_rowprint.py — run 122 (main session): print rows (or a window of a row) of the REAL preview, wrapped, for reading.
# Usage: r122m_rowprint.py <preview> <out> <item> [<item> ...]
#   item = <line number>                     -> the whole row
#   item = <line number>:<anchor>:<length>   -> <length> chars of the row starting 200 chars before the first <anchor>
import sys

lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
out = []
WRAP = 900
for item in sys.argv[3:]:
    parts = item.split(":")
    row = lines[int(parts[0]) - 1]
    if len(parts) == 3:
        i = row.index(parts[1])
        start = max(0, i - 200)
        row = row[start:start + int(parts[2])]
        out.append(f"##### line {parts[0]} window at «{parts[1]}» (row {len(lines[int(parts[0]) - 1])} chars)")
    else:
        out.append(f"##### line {parts[0]} ({len(row)} chars)")
    while len(row) > WRAP:
        out.append(row[:WRAP] + " ⏎")
        row = "    " + row[WRAP:]
    out.append(row)
    out.append("")
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out))
print("rows", len(sys.argv[3:]), "->", sys.argv[2])
