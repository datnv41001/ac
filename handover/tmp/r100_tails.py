"""Run 100, read-only: print the tail of given text files (verbatim). Usage: r100_tails.py <out> <chars> <file>..."""
import sys
from pathlib import Path

out, chars = Path(sys.argv[1]), int(sys.argv[2])
res = []
for name in sys.argv[3:]:
    p = Path(name)
    text = p.read_text(encoding="utf-8")
    res.append(f"===== {p.parent.name}/{p.name} ({len(text)} chars, {len(text.splitlines())} lines, CR {text.count(chr(13))}) …")
    res.append(text[-chars:])
Path(out).write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines")
