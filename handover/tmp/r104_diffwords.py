"""Run 104: keep only the differences between two previews that are not a bare change of digits (a write time).
Usage: r104_diffwords.py <fragments> <out>"""
import re
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
kept = []
for line in lines:
    m = re.match(r"^(.*?) \[(\w+)\] was '(.*?)' / now '(.*?)' \|(.*)$", line)
    if m and m.group(3).strip("0123456789:") == "" and m.group(4).strip("0123456789:") == "":
        continue
    kept.append(line)
Path(sys.argv[2]).write_text("\n".join(kept) + "\n", encoding="utf-8")
print(len(lines), len(kept))
