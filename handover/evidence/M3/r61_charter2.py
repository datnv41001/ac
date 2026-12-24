"""Read-only: what the milestone closing still has to look at with its own eyes — the order of the roadmap entries, and the parts
F, G and H of the Master Instructions (how many groups, journeys and criteria they list) next to the ledger items that cover them.
Usage: r61_charter2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []
road = (repo / "docs/AMC-ROADMAP.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
L.append("== roadmap lines 8..30")
for n in range(8, min(31, len(road))):
    L.append(f"{n:>3} | {len(road[n]):>4} | {road[n][:210]}{'…' if len(road[n]) > 210 else ''}")
mi = (repo / "docs/AMC-MASTER-INSTRUCTIONS.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
L.append("")
L.append(f"== Master Instructions: {len(mi)} lines; headings")
for n, line in enumerate(mi):
    if line.startswith("#"):
        L.append(f"{n:>4} | {line[:150]}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L[:1]))
print(f"written {len(L)} lines")
