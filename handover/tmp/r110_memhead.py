"""Run 110: write the head of the state bullet (the part up to and including the anchor «Review findings to carry:») to tmp.
Usage: r110_memhead.py <memory dir> <out file>"""
import sys
from pathlib import Path

raw = (Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md").read_bytes()
hits = [line for line in raw.decode("utf-8").split("\n") if line.startswith("- Current state after run ")]
assert len(hits) == 1 and hits[0].startswith("- Current state after run 110 ("), len(hits)
anchor = "Review findings to carry:"
assert hits[0].count(anchor) == 1
head = hits[0][:hits[0].index(anchor) + len(anchor)]
assert "password" not in head.lower() and "bearer " not in head.lower() and "authorization" not in head.lower()
Path(sys.argv[2]).write_text(head + "\n", encoding="utf-8", newline="\n")
print(f"head written: {len(head)} chars; bullet {len(hits[0])} chars")
