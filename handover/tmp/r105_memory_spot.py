"""Run 105: put the result of the spot check into the state bullet of the memory note (one counted insertion on the one line that
starts with «- Current state after run 105»). Usage: r105_memory_spot.py <memory dir> <spotcheck file>"""
import re
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
text = note.read_text(encoding="utf-8")
spot = re.search(r"RESULT: spotcheck-105: (\d+) ok, (\d+) failed", Path(sys.argv[2]).read_text(encoding="utf-8"))
assert spot and spot.group(2) == "0", spot and spot.group(0)
lines = text.split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run 105 (")]
assert len(hits) == 1, hits
anchor = "section 11 now names the four page commits. "
line = lines[hits[0]]
assert line.count(anchor) == 1 and "Spot check" not in line[:line.index("Owner decisions still open:")], (line.count(anchor), line.count("Spot check"))
lines[hits[0]] = line.replace(anchor, anchor + f"Spot check {spot.group(1)} ok. ")
note.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("spot sentence inserted:", spot.group(0), "| bullet chars:", len(lines[hits[0]]))
