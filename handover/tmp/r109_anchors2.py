"""Run 109: print the anchors of the AD-60 sheet and of the rows the closing script edits, for reading before a dry run.
Usage: r109_anchors2.py <repo> <out> [what]   (what: sheet | rows | all)"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
what = sys.argv[3] if len(sys.argv) > 3 else "all"
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []
if what in ("sheet", "all"):
    start = next(i for i, r in enumerate(rows) if r.startswith("### AD-60 · "))
    end = next(i for i in range(start + 1, len(rows)) if rows[i].startswith(("### ", "## ")))
    lines.append(f"sheet rows {start}..{end}")
    for i in range(start, end):
        if re.match(r"^\| \d+\. ", rows[i]):
            number = re.match(r"^\| (\d+)\. ", rows[i]).group(1)
            if number in ("6", "8", "10", "11", "14", "15"):
                lines.append(f"--- field {number} (line {i}, {len(rows[i])} chars)")
                lines.append(rows[i])
if what in ("rows", "all"):
    for label in ("| AD-60 |", "| Hạng mục đang làm |", "| Việc kế |", "| Kế tiếp |", "**Checkpoint cho lượt kế", "| Fingerprint runtime |", "| Lượt trước |"):
        hits = [i for i, r in enumerate(rows) if r.startswith(label)]
        lines.append(f"--- {label} lines {hits} lens {[len(rows[i]) for i in hits]}")
        for i in hits:
            lines.append(rows[i])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", len(lines), "lines")
