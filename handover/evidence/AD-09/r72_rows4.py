"""Run 72, read-only: the two places that list the closing-script models (the end of the «Việc kế» row and the end of the checkpoint),
read from the ledger itself. The needles live in this file because they hold Vietnamese letters.
Usage: r72_rows4.py <ledger> <out>"""
import sys
from pathlib import Path

ledger, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = ledger.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []
for prefix, marker in (("| Việc kế |", "Khâu chốt giữ nguyên"), ("**Checkpoint cho lượt kế", "sau khi đổi `app/` hay `migrations/`")):
    line = next(row for row in rows if row.startswith(prefix))
    a = line.index(marker)
    part = line[a:]
    lines += [f"##### {prefix} | row {len(line)} chars | from the marker: {len(part)} chars"] + [part[k:k + 900] for k in range(0, len(part), 900)] + [""]
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines ->", out.name)
