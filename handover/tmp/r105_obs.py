import json, sys
from pathlib import Path
obs = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print("viewports:", obs["viewports"])
print("themes:", obs["themes"], "| synthetic:", obs["synthetic"])
for r in obs["readings"]:
    print(r["stage"], r["viewport"], r["theme"], r["minimum_ratio"], r["contrast_failures"], r["unresolved"], r["running_motion"], r["reflow"])
print("steps:", obs["steps"])
