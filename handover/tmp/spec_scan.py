"""Scan a closing spec before use: slips, swap anchors, replace prefixes, brief fields, paths."""
import json, re, sys
from pathlib import Path

spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
repo, W = Path(sys.argv[2]), Path(sys.argv[3])
texts = []


def walk(value, key=""):
    if isinstance(value, dict):
        for name, item in value.items():
            walk(item, key + "/" + name)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            walk(item, key + f"[{i}]")
    elif isinstance(value, str):
        texts.append((key, value))


walk(spec)
problems = []
for key, text in texts:
    if any(ord(ch) > 0x2FFF for ch in text):
        problems.append((key, "char above U+2FFF"))
    if "  " in text:
        problems.append((key, "double space"))
    if re.search(r"[a-zà-ỹ]\.[A-Z0-9]", text):
        problems.append((key, "glued"))
ledger = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
for i, step in enumerate(spec["swaps"]):
    n = sum(line.count(step["old"]) for line in ledger.splitlines() if line.startswith(step["prefix"]))
    if n != 1:
        problems.append((f"swap {i} {step['prefix']}", f"old occurs {n} times"))
for prefix in spec["replace"]:
    n = sum(1 for line in ledger.splitlines() if line.startswith(prefix))
    if n != 1:
        problems.append((f"replace {prefix!r}", f"prefix starts {n} lines"))
for field in spec["brief"]:
    if not any(line.startswith("| " + field + " |") for line in ledger.splitlines()):
        problems.append((f"brief {field!r}", "no such field"))
if not any(line.startswith(spec["brief_heading"]) for line in ledger.splitlines()):
    problems.append(("brief_heading", "not a ledger line"))
paths = set()
for _, text in texts:
    for m in re.finditer(r"`((?:tests|app|docs|scripts|catalog)/[A-Za-z0-9_./-]+)`", text):
        paths.add(("R", m.group(1)))
    for m in re.finditer(r"`\$W/((?:tmp|logs|evidence)/[A-Za-z0-9_./-]+)`", text):
        paths.add(("W", m.group(1)))
missing = [kind + ":" + p for kind, p in sorted(paths) if not (repo if kind == "R" else W).joinpath(p).exists() and "*" not in p]
print("swaps:", len(spec["swaps"]), "| replace:", len(spec["replace"]), "| brief fields:", list(spec["brief"]), "| paths checked:", len(paths))
print("missing paths:", missing or "none")
print("problems:", problems or "none")
