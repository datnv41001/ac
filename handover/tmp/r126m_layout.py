"""Run 126 (main session): the row prefixes of the ledger (first 110 chars of every line whose number is below a limit, or of
every line that starts with '|'), into a file. Read-only. Usage: r126m_layout.py <ledger> <out> <max line>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_bytes().decode("utf-8").replace("\r\n", "\n")
limit = int(sys.argv[3])
out = []
for number, line in enumerate(text.split("\n"), 1):
    if number <= limit:
        out.append(f"{number:4d} len {len(line):6d} | {line[:110]}")
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(out), "lines")
