"""Run 110: repair the doubled anchor in the state bullet (the new head ended with the anchor and the kept tail starts with it).
Usage: r110_memfix2.py <memory dir>"""
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
anchor = "Review findings to carry:"
double = (anchor + anchor).encode("utf-8")
assert raw.count(double) == 1, raw.count(double)
new = raw.replace(double, anchor.encode("utf-8"))
lines = new.decode("utf-8").split("\n")
hits = [line for line in lines if line.startswith("- Current state after run ")]
assert len(hits) == 1 and hits[0].count(anchor) == 1 and hits[0].count("Owner decisions still open:") == 1
assert len(new) == len(raw) - len(anchor.encode("utf-8"))
note.write_bytes(new)
print(f"anchor doubled once, repaired: {len(raw)} -> {len(new)} bytes; anchor count now {hits[0].count(anchor)}")
