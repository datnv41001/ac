"""Run 132 (main session): print every KEY path of a facts JSON with its scalar value (lists: the keys of their first element and
their length), so that the markers of the texts drafts can be mapped to real keys. Read-only.
Usage: r132m_factkeys.py <json> [<json> ...]"""
import json
import sys
from pathlib import Path

for arg in sys.argv[1:]:
    p = Path(arg)
    d = json.loads(p.read_text(encoding="utf-8"))
    print(f"=== {p.name}: {len(d)} top-level keys, {p.stat().st_size} bytes")
    for k, v in d.items():
        if isinstance(v, dict):
            print(f"{k}: dict({len(v)})")
            for k2, v2 in v.items():
                s = json.dumps(v2, ensure_ascii=False)
                print(f"   .{k2}: {s[:200]}{'…' if len(s) > 200 else ''}")
        elif isinstance(v, list):
            s = json.dumps(v, ensure_ascii=False)
            print(f"{k}: list({len(v)}) {s[:260]}{'…' if len(s) > 260 else ''}")
            if v and isinstance(v[0], dict):
                print(f"   [0] keys: {list(v[0].keys())}")
        else:
            s = json.dumps(v, ensure_ascii=False)
            print(f"{k}: {s[:220]}{'…' if len(s) > 220 else ''}")
