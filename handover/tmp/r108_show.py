"""Run 108, read-only: print exact text of the ledger from one marker for a given number of characters (anchors read from the file).
Usage: r108_show.py <repo> <out> <row prefix> <marker> <chars>"""
import sys
from pathlib import Path

repo, out, prefix, marker, size = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
row = next(r for r in rows if r.startswith(prefix))
at = row.index(marker)
out.write_text(f"row {prefix!r} len {len(row)} | marker at {at}, count {row.count(marker)}\n" + row[at:at + size] + "\n", encoding="utf-8")
print("shown", size, "chars from", at)
