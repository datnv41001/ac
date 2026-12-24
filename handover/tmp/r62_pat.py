"""Read-only: find the shortest prefix of a pattern that stops matching a text (patterns with Vietnamese letters fail on one
wrong character and the eye cannot see which).
Usage: r62_pat.py <file> <line prefix> <pattern> <out>"""
import re
import sys
from pathlib import Path

file, prefix, pattern, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
rows = [line for line in Path(file).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n") if line.startswith(prefix)]
assert len(rows) == 1, len(rows)
L = [f"pattern {pattern.encode('ascii', 'backslashreplace').decode()}", f"full match: {re.search(pattern, rows[0])}"]
for k in range(1, len(pattern) + 1):
    try:
        ok = re.search(pattern[:k], rows[0]) is not None
    except re.error:
        continue
    if not ok:
        L.append(f"first failing prefix ({k}): {pattern[:k].encode('ascii', 'backslashreplace').decode()}")
        break
tail = pattern[:k][-6:]
i = rows[0].find(pattern[:k][:-2])
L.append(f"row around: {rows[0][max(0, i - 5):i + 40].encode('ascii', 'backslashreplace').decode()}")
L.append("pattern tail codepoints: " + " ".join(f"{ord(ch):04x}" for ch in pattern[:k][-8:]))
seg = rows[0][max(0, i - 5):i + 40]
L.append("row codepoints      : " + " ".join(f"{ord(ch):04x}" for ch in seg[:16]))
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("written", len(L))
