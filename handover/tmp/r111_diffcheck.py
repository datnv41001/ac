"""Run 111: the real write against the last read dry run: every differing span must be the write time only."""
import re, sys
from pathlib import Path
t = Path(sys.argv[1]).read_text(encoding="utf-8")
spans = [l for l in t.split("\n") if l.startswith("[") or l.startswith("NEW SPAN") or l.startswith("OLD ONLY") or l.startswith("NEW ONLY")]
changes = re.findall(r"OLD: «([^»]*)» \| NEW: «([^»]*)»", t)
others = [(a, b) for a, b in changes if not (re.fullmatch(r"\d\d:\d\d", a) and re.fullmatch(r"\d\d:\d\d", b))]
print(f"replace spans: {len(changes)} | time-only: {len(changes) - len(others)} | other: {others}")
lines = [l for l in t.split("\n") if l.startswith(("OLD ONLY", "NEW ONLY"))]
print(f"whole-line differences: {len(lines)}")
for l in lines[:12]:
    print("  ", l[:150])
