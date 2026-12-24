"""Run 100, read-only: print an outline of a JSON file (keys and short values) for reading. Usage: r100_outline.py <json> <out>"""
import json
import sys
from pathlib import Path

obj = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
out = []


def walk(o, pre, depth):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, (dict, list)) and depth < 3:
                out.append(f"{pre}{k}: {type(v).__name__}[{len(v)}]")
                walk(v, pre + "  ", depth + 1)
            else:
                text = json.dumps(v, ensure_ascii=False)
                out.append(f"{pre}{k}: {text[:230]}")
    elif isinstance(o, list):
        for i, v in enumerate(o[:40]):
            if isinstance(v, (dict, list)) and depth < 3:
                out.append(f"{pre}[{i}]: {type(v).__name__}[{len(v)}]")
                walk(v, pre + "  ", depth + 1)
            else:
                out.append(f"{pre}[{i}]: {json.dumps(v, ensure_ascii=False)[:230]}")


walk(obj, "", 0)
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines")
