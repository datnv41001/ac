import re, sys
from pathlib import Path
text = Path(sys.argv[1]).read_bytes().decode("utf-8").replace("\r\n", "\n")
lines = text.split("\n")
for number, line in enumerate(lines, 1):
    if re.search(r"deciders|readers|\.hidden\s*=|canDecide|canRead|isAdmin|role ===|r ===|\['viewer'", line):
        print(f"{number:4d}: {line.strip()[:170]}")
