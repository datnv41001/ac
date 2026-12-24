"""Run 110: one counted wording repair in the new head of the state bullet (no number changes).
Usage: r110_memfix.py <memory dir>"""
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
old = "(the page numbers keep the dot in prose: `513`, 1045.40)".encode("utf-8")
new = "(the suite seconds keep the dot in prose: 1045.40)".encode("utf-8")
assert raw.count(old) == 1, raw.count(old)
note.write_bytes(raw.replace(old, new))
after = note.read_bytes()
assert after.count(new) == 1 and after.count(old) == 0 and len(after) == len(raw) - (len(old) - len(new))
print(f"repaired one phrase: {len(raw)} -> {len(after)} bytes")
