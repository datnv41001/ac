"""Run 126 (main session): print chosen ledger rows IN FULL (whole lines, never cut by characters) into a file to be read.
Usage: r126m_rows.py <ledger> <out> <from>-<to>[,<from>-<to>…]"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
lines = []
for span in sys.argv[3].split(","):
    a, b = (int(x) for x in span.split("-"))
    for number in range(a, b + 1):
        lines.append(f"--- ledger line {number} (len {len(text[number - 1])}):")
        lines.append(text[number - 1])
Path(sys.argv[2]).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(len(lines), "lines ->", Path(sys.argv[2]).name)
