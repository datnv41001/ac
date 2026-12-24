"""Read-only: every place of the preview with two backticks in a row. Usage: r63_backticks.py <preview> <out>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
out = []
start = 0
while (at := text.find("``", start)) >= 0:
    out.append(text[max(0, at - 90):at + 60].replace("\n", " / "))
    start = at + 2
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out))
