"""Run 101, read-only: find why one line of a script does not compile (compile each line of a range alone and print odd characters).
Usage: r101_why.py <script> <first line> <last line>"""
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
for n in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
    s = lines[n - 1]
    try:
        compile("T=J=F=S=None\nx=(" + s + ")", str(n), "exec")
        print(n, "ok", "| non-ascii:", sorted({hex(ord(c)) + " " + c for c in s if ord(c) > 127}))
    except SyntaxError as e:
        print(n, "ERR offset", e.offset, e.msg, "| near:", repr(s[max(0, (e.offset or 1) - 40):(e.offset or 1) + 12]))
        print("   non-ascii:", sorted({hex(ord(c)) + " " + c for c in s if ord(c) > 127}))
