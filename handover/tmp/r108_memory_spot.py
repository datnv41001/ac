"""Run 108: put the result of the spot check into the state bullet of the memory note (one counted insertion on the one line that
starts with «- Current state after run 108»).
Usage: r108_memory_spot.py <memory dir> <spotcheck file>"""
import re
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
spot = re.search(r"RESULT: spotcheck-108: (\d+) ok, (\d+) failed", Path(sys.argv[2]).read_text(encoding="utf-8"))
assert spot, "no RESULT line"
text = note.read_text(encoding="utf-8")
lines = text.split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run 108 (")]
assert len(hits) == 1, hits
anchor = "listed in the checkpoint). "
line = lines[hits[0]]
assert line.count(anchor) == 1 and "Spot check" not in line[:line.index("Owner decisions still open:")], (line.count(anchor), line.count("Spot check"))
lines[hits[0]] = line.replace(anchor, anchor + f"Spot check of the committed records: {spot.group(1)} ok, {spot.group(2)} failed. ")
note.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print(f"spot sentence inserted: {spot.group(0)} | bullet chars: {len(lines[hits[0]])}")
