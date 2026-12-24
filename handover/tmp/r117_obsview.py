"""Run 117: print the steps and the readings of a journey observation file (read-back for the records).
Usage: r117_obsview.py <observation json>"""
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print("browser", data.get("browser"), "| steps", data.get("steps"))
for row in data.get("readings", []):
    print(row["stage"], row["viewport"], row["theme"], "samples", row["text_samples"], "min ratio", row["minimum_ratio"])
