import sys
from pathlib import Path
lines = (Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8").split("\n")
for number in range(1, 36):
    row = lines[number - 1]
    print(f"{number:3} {len(row):6} {row[:118]}")
print("...")
for number in range(160, len(lines) + 1):
    row = lines[number - 1]
    print(f"{number:3} {len(row):6} {row[:118]}")
