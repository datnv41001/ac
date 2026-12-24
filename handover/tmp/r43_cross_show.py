import json, sys
rows = json.load(open(sys.argv[1], encoding="utf-8"))
print(type(rows).__name__, len(rows))
items = rows if isinstance(rows, list) else list(rows.values()) if all(not isinstance(v, (list, dict)) for v in rows.values()) else rows
first = items[0] if isinstance(items, list) else None
print("keys of a row:", sorted(first) if isinstance(first, dict) else first)
for row in (items if isinstance(items, list) else []):
    text = json.dumps(row, ensure_ascii=False)
    if any(s in text for s in ("business-workspace/briefs", "clarifications/approve", "business-desk/grants", "briefs/{bid}/run", "storyboard-edition")):
        print(text[:700])
