"""Condensed copy of a closing preview for reading: every line keeps its head and, when long, its tail.
Usage: r52_condense.py <preview> <out> [head chars=1700] [tail chars=500]"""
import sys
from pathlib import Path

source, out = Path(sys.argv[1]), Path(sys.argv[2])
head, tail = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1700, 500)
kept = []
for line in source.read_text(encoding="utf-8").splitlines():
    kept.append(line if len(line) <= head + tail + 60 else line[:head] + f"   …[{len(line) - head - tail} chars]…   " + line[-tail:])
out.write_text("\n\n".join(kept), encoding="utf-8", newline="")
print("condensed lines", len(kept), "| chars", sum(len(line) for line in kept), "of", source.stat().st_size)
