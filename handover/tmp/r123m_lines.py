# r123m_lines.py — run 123 (main session): print lines <from>..<to> of a UTF-8 text file, truncated to <maxchars> CHARACTERS
# per line (cut -c splits multibyte characters on this console). Read-only.
# Usage: r123m_lines.py <file> <from> <to> <maxchars> [<grep substring>]
import sys

path, start, end, width = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
needle = sys.argv[5] if len(sys.argv) > 5 else None
lines = open(path, encoding="utf-8").read().split("\n")
shown = 0
for n in range(start, min(end, len(lines)) + 1):
    row = lines[n - 1]
    if needle is not None and needle not in row:
        continue
    i = row.find(needle) if needle else 0
    i = max(0, i - 80)
    print(f"{n} ({len(row)}): {row[i:i + width]}")
    shown += 1
print(f"lines total {len(lines)} | shown {shown}")
