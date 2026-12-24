"""Run 107: put the result of the spot check into the state bullet of the memory note (one counted insertion on the one line that
starts with «- Current state after run 107»). The spot check of this run fails by design on one open record error, so both numbers
of its RESULT line are inserted.
Usage: r107_memory_spot.py <memory dir> <spotcheck file>"""
import re
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
spot = re.search(r"RESULT: spotcheck-107: (\d+) ok, (\d+) failed", Path(sys.argv[2]).read_text(encoding="utf-8"))
assert spot, "no RESULT line"
text = note.read_text(encoding="utf-8")
lines = text.split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run 107 (")]
assert len(hits) == 1, hits
anchor = "three findings of the reader checked by command). "
line = lines[hits[0]]
assert line.count(anchor) == 1 and "Spot check" not in line[:line.index("Owner decisions still open:")], (line.count(anchor), line.count("Spot check"))
lines[hits[0]] = line.replace(anchor, anchor + f"Spot check {spot.group(1)} ok, {spot.group(2)} failed (the open «Lịch» error). ")
note.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print(f"spot sentence inserted: {spot.group(0)} | bullet chars: {len(lines[hits[0]])}")
