"""Summarise the skip and xfail records written by skip_inventory_plugin.py.

Usage: skip_report.py <skip-inventory.json>
"""

import collections
import json
import sys
from pathlib import Path

records = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print("records:", len(records), "| distinct nodeids:", len({r["nodeid"] for r in records}))
print("by outcome:", dict(collections.Counter((r["outcome"], r["when"], "xfail" if r["xfail"] else "skip") for r in records)))
reasons = collections.Counter(r["reason"] for r in records)
print("\nREASONS:", len(reasons))
for reason, count in reasons.most_common():
    files = sorted({r["file"] for r in records if r["reason"] == reason})
    print(f"{count:4d}  {reason[:150]}  [files: {len(files)}]")
files = collections.Counter(r["file"] for r in records)
print("\nFILES:", len(files))
for name, count in files.most_common():
    print(f"{count:4d}  {name}")
markers = collections.Counter(r["nodeid"].split("[")[-1].rstrip("]") if "[" in r["nodeid"] else "-" for r in records)
print("\nPARAMETRISED ID:", dict(markers))
