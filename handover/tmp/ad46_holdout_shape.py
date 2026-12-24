"""Shape of the WF-03 holdout facts, read-only. Usage: ad46_holdout_shape.py <repo>"""
import json, sys
from collections import Counter
from pathlib import Path
cases = json.loads((Path(sys.argv[1]) / "tests/evaluation/c3/holdout-v1.json").read_text(encoding="utf-8"))["cases"]
wf = [c for c in cases if c["workflow"] == "WF-03"]
print("WF-03 cases:", len(wf), "| facts per case:", dict(Counter(len(c["facts"]) for c in wf)))
print("fact keys:", dict(Counter(k for c in wf for f in c["facts"] for k in f)))
print("categories:", dict(Counter(f.get("category") for c in wf for f in c["facts"])))
print("case keys with simple values:", {k: type(v).__name__ for k, v in wf[0].items()})
print("first case:", json.dumps({k: wf[0][k] for k in ("id", "persona", "company", "brand", "product", "sku", "market", "locale", "region", "channel", "objective", "kpi", "kpi_unit", "kpi_window", "hypotheses")}, ensure_ascii=False)[:900])
print("first facts:", json.dumps(wf[0]["facts"], ensure_ascii=False)[:700])
