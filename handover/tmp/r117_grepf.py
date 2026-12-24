"""Run 117: print the lines of a text file that contain any of the given needles (UTF-8 safe). Usage: r117_grepf.py <file> <width> <needle>..."""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
width = int(sys.argv[2])
for n, row in enumerate(rows, start=1):
    if any(needle in row for needle in sys.argv[3:]):
        print(f"{n}: {row.strip()[:width]}")
