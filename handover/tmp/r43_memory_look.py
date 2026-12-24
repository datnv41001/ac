"""Sizes of the memory files: the index line by line (number, characters, first 90 characters) and the outline of the AMC note."""
import sys
from pathlib import Path
folder = Path(sys.argv[1])
rows = (folder / "MEMORY.md").read_text(encoding="utf-8").split("\n")
print("MEMORY.md lines", len(rows), "| chars", sum(len(r) for r in rows))
for number, row in enumerate(rows, 1):
    print(f"  {number:2} {len(row):6} {row[:90]}")
note = (folder / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
lines = note.split("\n")
print("NOTE lines", len(lines), "| chars", len(note), "| crlf", "\r\n" in note)
for number, row in enumerate(lines, 1):
    if number <= 14 or row.startswith("#") or row.startswith("- ") and len(row) < 160:
        print(f"  {number:3} {len(row):6} {row[:150]}")
print("bullets starting with '- ' and a run number:", sum(1 for r in lines if r.startswith("- ") and len(r) >= 160))
