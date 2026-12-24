import json, sys
spec = json.load(open(sys.argv[1], encoding="utf-8"))
print("brief keys:", list(spec["brief"]))
for key, value in spec["brief"].items():
    if key.startswith("14"):
        for start in range(0, len(value), 200):
            print("  ", value[start:start + 200])
