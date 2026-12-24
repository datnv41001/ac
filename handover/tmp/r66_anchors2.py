"""Run 66, read-only: every ledger row that speaks about the eighth-run review or its counters, with the context around each
mention, so that the closing script replaces every stale statement and no other.
Usage: r66_anchors2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
NEEDLES = ("review 8", "Review 8", "tám lượt", "lần thứ 7", "lần thứ 8", "lần thứ 9", "review quản trị", "Review quản trị")
lines = []
for n, line in enumerate(rows, start=1):
    if re.match(r"^\| (AD|XD)-\d+[a-z]? \| ", line):
        continue
    for m in re.finditer("|".join(re.escape(needle) for needle in NEEDLES), line):
        lines.append(f"L{n} {line[:20]}… …{line[max(0, m.start() - 110):m.end() + 170]}…")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "mentions")
