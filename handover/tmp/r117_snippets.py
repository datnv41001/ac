"""Run 117: print the passages of the ledger that the full read flagged (needle, with <width> characters of context each side).
Usage: r117_snippets.py <ledger> <width> <needle>..."""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
width = int(sys.argv[2])
for needle in sys.argv[3:]:
    start, hits = 0, []
    while True:
        at = text.find(needle, start)
        if at < 0:
            break
        hits.append(at)
        start = at + len(needle)
    print(f"=== {needle!r}: {len(hits)} occurrence(s)")
    for at in hits:
        line = text.count("\n", 0, at) + 1
        print(f"[line {line}] …{text[max(0, at - width):at + len(needle) + width]}…")
