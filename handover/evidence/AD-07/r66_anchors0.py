"""Run 66, read-only: where the script templates are named in the ledger (every row that names `$W/tmp/r`), with context.
Usage: r66_anchors0.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
lines = []
for n, line in enumerate(rows, start=1):
    for m in re.finditer(r"\(mẫu[: ][^()]{0,900}\)", line):
        lines.append(f"L{n} {line[:24]}… {m.group(0)}")
    for m in re.finditer(r"mẫu[: ]", line):
        pass
lines.append(f"count rows with 'mẫu': {sum('mẫu' in line for line in rows)}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "hits")
