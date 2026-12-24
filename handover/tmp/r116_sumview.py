"""Run 116: print the summary lines of the evidence with line numbers and lengths (a read-back for the final report).
Usage: r116_sumview.py <summary file> <chars per line>"""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
n = int(sys.argv[2])
for i, row in enumerate(rows, start=1):
    if row:
        print(f"[{i}] ({len(row)}) {row[:n]}")
