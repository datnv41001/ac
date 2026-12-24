"""Run 108, read-only: every «ghi ở lượt» of the ledger with its context, and how many follow the shape «fingerprint … ghi ở lượt HH:MM ngày D».
Usage: r108_conv.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
L, shaped, total = [], 0, 0
for i, row in enumerate(rows):
    for m in re.finditer(r"ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", row):
        total += 1
        before = row[max(0, m.start() - 70):m.start()]
        ok = bool(re.search(r"fingerprint[^;|]{0,40}$", before))
        shaped += ok
        L.append(f"line {i + 1} | shaped {ok} | …{before}>>{m.group(0)}<<{row[m.end():m.end() + 24]}…")
    for m in re.finditer(r"ghi ở lượt (?!\d\d:\d\d ngày)", row):
        L.append(f"line {i + 1} | NOT followed by a time | …{row[max(0, m.start() - 90):m.start()]}>>{row[m.start():m.end() + 30]}<<…")
    loose = len(re.findall("ghi ở lượt", row)) - len(re.findall(r"ghi ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})", row))
    if loose:
        L.append(f"line {i + 1} | {loose} occurrence(s) NOT followed by «HH:MM ngày D»")
L.append(f"RESULT: {total} occurrences with «HH:MM ngày D» in {len([r for r in rows if 'ghi ở lượt' in r])} rows; {shaped} preceded by «fingerprint …»")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(L[-1])
