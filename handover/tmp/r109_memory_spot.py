"""Run 109: put the result of the spot check into the state bullet of the memory note (one counted insertion on the one line that
starts with «- Current state after run 109»).
Usage: r109_memory_spot.py <memory dir> <spotcheck file>"""
import re
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
spot = re.search(r"RESULT: spotcheck-109: (\d+) ok, (\d+) failed", Path(sys.argv[2]).read_text(encoding="utf-8"))
assert spot, "no RESULT line"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run 109 (")]
assert len(hits) == 1, hits
anchor = "checked against the journal row. "
line = lines[hits[0]]
assert line.count(anchor) == 1 and "Spot check" not in line[:line.index("Owner decisions still open:")], (line.count(anchor), line.count("Spot check"))
lines[hits[0]] = line.replace(anchor, anchor + f"Spot check of the committed records: {spot.group(1)} ok, {spot.group(2)} failed. ")
note.write_bytes(eol.join(lines).encode("utf-8"))
print(f"spot sentence inserted: {spot.group(0)} | bullet chars: {len(lines[hits[0]])}")
