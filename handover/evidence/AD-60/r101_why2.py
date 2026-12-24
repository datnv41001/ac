"""Run 101, read-only: bisect a line that does not compile by compiling growing prefixes (closed with a quote and a bracket).
Usage: r101_why.py <script> <line number>"""
import sys
from pathlib import Path

s = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")[int(sys.argv[2]) - 1]
body = s.strip()[2:-1]  # without the f, the opening and the closing quote
for k in range(20, len(body) + 1, 1):
    piece = body[:k]
    if piece.count("{") != piece.count("}"):
        continue
    try:
        compile("T=J=F=S=None\nx=(f\"" + piece + "\")", "t", "exec")
    except SyntaxError as e:
        print("first failing prefix ends at", k, e.msg, "| tail:", repr(piece[max(0, k - 60):k]))
        break
else:
    print("every balanced prefix compiles;", len(body), "chars")
