"""The ledger with every long line cut into numbered pieces, so that a reader with a line limit loses nothing."""
import sys
rows = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
if rows and rows[-1] == "":
    rows.pop()
WIDTH, out = 1800, []
for number, row in enumerate(rows, 1):
    pieces = [row[start:start + WIDTH] for start in range(0, len(row), WIDTH)] or [""]
    for index, piece in enumerate(pieces, 1):
        out.append(f"L{number}/{len(pieces)}| {piece}" if len(pieces) > 1 else f"L{number}| {piece}")
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("ledger lines", len(rows), "| chars", sum(len(row) for row in rows), "| longest line", max(len(row) for row in rows),
      "| lines over 1800 chars", sum(1 for row in rows if len(row) > 1800), "| wrapped lines", len(out))
