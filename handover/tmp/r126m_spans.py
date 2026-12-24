"""Run 126 (main session): print whole ledger rows and character spans of rows into a file to be read (never `cut -c`).
Usage: r126m_spans.py <ledger> <out> <line>[-<line>] | <line>:<from>:<to>  (several arguments allowed)"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
out = []
for arg in sys.argv[3:]:
    if ":" in arg:
        number, a, b = arg.split(":")
        row = text[int(number) - 1]
        a = int(a) if a else 0
        b = int(b) if b else len(row)
        out.append(f"--- ledger line {number} (len {len(row)}) chars [{a}:{b}]:")
        out.append(row[a:b])
    elif "-" in arg:
        a, b = (int(x) for x in arg.split("-"))
        for number in range(a, b + 1):
            out.append(f"--- ledger line {number} (len {len(text[number - 1])}):")
            out.append(text[number - 1])
    else:
        number = int(arg)
        out.append(f"--- ledger line {number} (len {len(text[number - 1])}):")
        out.append(text[number - 1])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(out), "lines ->", Path(sys.argv[2]).name)
