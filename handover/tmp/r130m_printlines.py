"""Run 130 (main session, read-only): print lines of a file with numbers (Python -X utf8: no mojibake). Usage: r130m_printlines.py <file> <from> <to> [maxchars]"""
import sys
from pathlib import Path
lines = Path(sys.argv[1]).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
a, b = int(sys.argv[2]), int(sys.argv[3])
cap = int(sys.argv[4]) if len(sys.argv) > 4 else 100000
for n in range(a, min(b, len(lines)) + 1):
    print(f"L{n}: {lines[n - 1][:cap]}")
print(f"({len(lines)} lines in file)")
