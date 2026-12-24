"""Run 103: why the «Lượt trước» check of the spot check failed although the committed row reads as expected.
Usage: r103_dbg3.py <ledger>"""
import sys
from pathlib import Path

ledger = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
hits = [line for line in ledger if line.startswith("| Lượt trước |")]
print("rows:", len(hits))
row = hits[0]
want = "| Lượt định kỳ 2026-12-15, 03:04 đến 03:32: `AD-54` (IN_PROGRESS)"
print("startswith:", row.startswith(want), "| len want", len(want), "| len row head", len(row[:len(want)]))
n = 0
while n < len(want) and row[n] == want[n]:
    n += 1
print("first difference at", n)
if n < len(want):
    print("row :", ascii(row[max(0, n - 12):n + 12]))
    print("want:", ascii(want[max(0, n - 12):n + 12]))
print("head:", ascii(row[:len(want) + 2]))
