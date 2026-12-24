"""Run 125 (main session): print WHOLE rows (or a character span of one row) of a preview file or a document, by characters (never
`cut -c`), so that a rewritten row can be read as it will stand. Read-only.
Usage: r125m_row.py <file> <row prefix> [from] [to] [nth]     (the first row that starts with the prefix, or the nth; a span of
       characters of that row, negative <from> counts from the end of the row)
       r125m_row.py <file> --around <needle> [before] [after]  (every line holding the needle, with a span around each occurrence)"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
lines = text.split("\n")
if sys.argv[2] == "--around":
    needle = sys.argv[3]
    before = int(sys.argv[4]) if len(sys.argv) > 4 else 200
    after = int(sys.argv[5]) if len(sys.argv) > 5 else 400
    for number, line in enumerate(lines, 1):
        start = line.find(needle)
        while start >= 0:
            print(f"--- line {number} (len {len(line)}) at {start}:")
            print(line[max(0, start - before):start + len(needle) + after])
            start = line.find(needle, start + 1)
    sys.exit(0)
prefix = sys.argv[2]
hits = [number for number, line in enumerate(lines, 1) if line.startswith(prefix)]
nth = int(sys.argv[5]) if len(sys.argv) > 5 else 0
assert len(hits) > nth, (prefix, hits)
row = lines[hits[nth] - 1]
a = int(sys.argv[3]) if len(sys.argv) > 3 else 0
b = int(sys.argv[4]) if len(sys.argv) > 4 else len(row)
print(f"--- {path.name}: line {hits[nth]} of {len(lines)} | {len(row)} chars | [{a}:{b}]")
print(row[a:b])
