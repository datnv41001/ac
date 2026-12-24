# r123m_obs.py — run 123 (main session): read the observations JSON of the fourth journey (read-only).
# Usage: r123m_obs.py <json>
import json, sys, os
d = json.load(open(sys.argv[1], encoding="utf-8"))
r = d["readings"]
print("keys:", sorted(d))
print("steps:", d.get("steps"), "| browser:", d.get("browser"), "| viewports:", d.get("viewports"), "| themes:", d.get("themes"))
print("readings:", len(r), "| stages:", sorted({x["stage"] for x in r}), "| min ratio:", min(x["minimum_ratio"] for x in r),
      "| all reflow:", all(x["reflow"] for x in r), "| failures:", sum(x["contrast_failures"] + x["unresolved"] + x["running_motion"] for x in r))
print("text samples per reading:", [x["text_samples"] for x in r])
print("file:", os.path.basename(sys.argv[1]), os.path.getsize(sys.argv[1]), "bytes")
