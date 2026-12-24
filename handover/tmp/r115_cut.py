"""Run 115: print the lines <from> to <to> (1-based, inclusive) of a text file, each cut to <width> characters, with its line number.
For reading the structural parts of model scripts without loading their long text lines.
Usage: r115_cut.py <file> <from> <to> <width>"""
import sys
from pathlib import Path

path, a, b, width = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
lines = path.read_text(encoding="utf-8").split("\n")
for n in range(a, min(b, len(lines)) + 1):
    print(f"{n}\t{lines[n - 1][:width]}")
