"""Print the browser observations of the support desk journey (r64)."""
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf8"))
print("browser", data["browser"], "| viewports", data["viewports"], "| themes", data["themes"])
for name, value in data["steps"].items():
    print(f"  {name}: {value} ms")
rows = data["readings"]
print("readings", len(rows), "| min ratio", min(r["minimum_ratio"] for r in rows), "| max samples", max(r["text_samples"] for r in rows))
for row in rows:
    print("  ", row["stage"], row["viewport"], row["theme"], "samples", row["text_samples"], "min", row["minimum_ratio"])
