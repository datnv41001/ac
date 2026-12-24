"""Read-only: how many fingerprints the runtime lock file holds and which one is last. Usage: r63_lockcount.py <repo>"""
import json
import sys
from pathlib import Path

data = json.loads((Path(sys.argv[1]) / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
def walk(node, path=""):
    if isinstance(node, dict):
        for key, value in node.items():
            walk(value, path + "/" + key)
    elif isinstance(node, list):
        print("list", path, "len", len(node))
        for item in node[-2:]:
            print("   item keys:", sorted(item) if isinstance(item, dict) else type(item).__name__, "|", (json.dumps(item)[:230] if isinstance(item, dict) else item))
    else:
        print("leaf", path, "=", str(node)[:100])
walk(data)
