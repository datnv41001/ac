import json, re, sys
from pathlib import Path
F = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
def mask(v):
    return re.sub(r"[0-9a-fA-F]{32,}", "<hex>", json.dumps(v, ensure_ascii=False))
for k in ("lock", "gap", "prev_release", "facts", "agent_age", "head", "next_run", "lines", "grown", "items"):
    print(k, "=", mask(F.get(k))[:400])
