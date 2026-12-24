"""Print one region of the state bullet of the memory note. Read only. Usage: r54_memory_region.py <memory dir> <start> <end>"""
import sys
from pathlib import Path

note = (Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
state = next(l for l in note.split("\n") if l.startswith("- Current state after run "))
print(state[int(sys.argv[2]):int(sys.argv[3])])
