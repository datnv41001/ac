"""Run 126 (main session): every occurrence of a needle in the ledger and the archive with a span of context around it, by
characters (never `cut -c`), into a file to be read. Read-only.
Usage: r126m_where.py <repo docs dir> <out> <needle> [before] [after]"""
import sys
from pathlib import Path

docs, out, needle = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
before = int(sys.argv[4]) if len(sys.argv) > 4 else 350
after = int(sys.argv[5]) if len(sys.argv) > 5 else 500
lines = []
for name in ("AMC-AUTO-DEV-LEDGER.md", "AMC-AUTO-DEV-ARCHIVE.md"):
    text = (docs / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
    for number, line in enumerate(text.split("\n"), 1):
        start = line.find(needle)
        while start >= 0:
            lines.append(f"=== {name} line {number} (len {len(line)}) at char {start}:")
            lines.append("…" + line[max(0, start - before):start + len(needle) + after] + "…")
            start = line.find(needle, start + 1)
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(len([l for l in lines if l.startswith("===")]), "occurrences ->", out.name)
