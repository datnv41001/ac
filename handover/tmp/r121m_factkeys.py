import json, sys
F = json.load(open(sys.argv[1], encoding="utf-8"))
def short(v, n=150):
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + "..."
for k, v in F.items():
    if isinstance(v, dict):
        print(f"{k}: dict keys={sorted(v.keys())}")
        for kk, vv in v.items():
            print(f"    {kk}: {short(vv, 150)}")
    else:
        print(f"{k}: {short(v, 160)}")
