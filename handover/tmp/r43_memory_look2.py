import sys
from pathlib import Path
lines = (Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8").split("\n")
for number in range(14, 100):
    row = lines[number - 1]
    print(f"{number:3} {len(row):6} {row[:125]}")
