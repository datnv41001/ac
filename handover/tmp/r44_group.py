"""The three routes of the workspace group in the third inventory: path, body model, identifier fields, nested models."""
import json, sys
rows = json.load(open(sys.argv[1], encoding="utf-8"))
tails = ("/business-workspace/briefs", "/business-workspace/marketing/clarifications/approve", "/business-desk/grants")
for row in rows:
    if any(row["path"].endswith(tail) for tail in tails):
        print(json.dumps(row, ensure_ascii=False, indent=1))
print("keys of a row:", sorted(rows[0]))
