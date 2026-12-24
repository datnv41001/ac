import sys
from pathlib import Path
s = Path(sys.argv[1]).read_text(encoding="utf-8")
lines = s.split("\n")
for i, line in enumerate(lines[:120], 1):
    odd = sorted(set(ch for ch in line if ord(ch) > 127))
    if odd:
        print(i, [(ch, hex(ord(ch))) for ch in odd], line[:70])
print("CR in text:", "\r" in s)
