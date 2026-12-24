"""Run 79: the other ledger rows the closing touches — the checkpoint, the item row of AD-56, the two lines of section 9 and the two
risk rows of section 11 in full, and every place the Milestone row names AD-56.
Usage: r79_rows2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []


def whole(n):
    lines.append(f"===== line {n} (length {len(rows[n - 1])})")
    lines.append(rows[n - 1])


whole(39)
hits = [n for n, row in enumerate(rows, 1) if row.startswith("| AD-56 | ")]
assert len(hits) == 1, hits
whole(hits[0])
whole(282)
whole(284)
whole(379)
whole(388)
for n in (14, 19):
    row = rows[n - 1]
    for m in re.finditer("AD-56", row):
        lines.append(f"===== line {n} around AD-56 at {m.start()} of {len(row)}")
        lines.append(row[max(0, m.start() - 350):m.end() + 450])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written; item row at line", hits[0])
