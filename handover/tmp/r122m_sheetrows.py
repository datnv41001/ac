import sys
from pathlib import Path
lines = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
for n, l in enumerate(lines, 1):
    if l.startswith("| ") or l.startswith("### ") or l.startswith("**"):
        print(n, len(l), l[:110].replace("\n", " "))
