import json, sys
for name in sys.argv[1:]:
    data = json.load(open(name, encoding="utf-8"))
    short = name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    if isinstance(data, list):
        with_ids = [row for row in data if row.get("ids")]
        print(short, "list", len(data), "| rows with ids", len(with_ids), "| keys of a row", sorted(data[0]))
        print("    sample with ids:", {k: (v if not isinstance(v, list) else v[:2]) for k, v in with_ids[0].items()})
    else:
        print(short, type(data).__name__, len(data))
        key = next(k for k in data if "claim-desk" in k)
        print("    sample:", key, "->", data[key][:3])
