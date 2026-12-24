"""Read-only: take the pattern of the line that starts with a given prefix from a script and find its shortest prefix that stops
matching the ledger row that starts with a row prefix (a Vietnamese letter typed differently fails and the eye cannot see which).
Usage: r62_pat2.py <script> <ledger> <script line prefix> <row prefix> <out>"""
import re
import sys
from pathlib import Path

script, ledger, start, row_prefix, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], Path(sys.argv[5])
line = [text for text in Path(script).read_text(encoding="utf-8").split("\n") if text.strip().startswith(start)]
assert len(line) == 1, len(line)
pattern = line[0].split('re.search(r"', 1)[1].split('", ', 1)[0]
rows = [text for text in Path(ledger).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n") if (row_prefix[1:] in text if row_prefix.startswith("~") else text.startswith(row_prefix))]
assert len(rows) == 1, len(rows)
row = rows[0]
L = [f"full match: {re.search(pattern, row)}"]
k = len(pattern)
for k in range(1, len(pattern) + 1):
    try:
        ok = re.search(pattern[:k], row) is not None
    except re.error:
        continue
    if not ok:
        break
L.append(f"first failing prefix ({k} of {len(pattern)})")
head = re.search(pattern[:k - 1], row)
i = head.end() if head else 0
L.append("pattern tail codepoints: " + " ".join(f"{ord(ch):04x}" for ch in pattern[max(0, k - 10):k + 2]))
L.append("row codepoints at that place: " + " ".join(f"{ord(ch):04x}" for ch in row[max(0, i - 8):i + 8]))
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(" | ".join(L))
