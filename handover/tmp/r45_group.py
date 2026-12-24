"""The two routes of the workforce group in the third inventory."""
import json, sys
rows = json.load(open(sys.argv[1], encoding="utf-8"))
for row in rows:
    if row["path"].endswith("/workforce/briefs/{bid}/run") or row["path"].endswith("/workforce/runs/{rid}/storyboard-edition"):
        print(json.dumps(row, ensure_ascii=False, indent=1))
