"""Run 108, read-only: an old string of r108.py that does not match its row — find the first differing character against the real text.
Usage: r108_why.py <repo> <r108.py> <row prefix> <marker>"""
import ast
import sys
from pathlib import Path

repo, script, prefix, marker = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
row = next(r for r in (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n") if r.startswith(prefix))
tree = ast.parse(script.read_text(encoding="utf-8"))
olds = [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith(marker)]
print("old strings starting with the marker in the script:", len(olds))
at = row.index(marker)
for old in olds:
    real = row[at:at + len(old)]
    diff = next((i for i, (a, b) in enumerate(zip(old, real)) if a != b), None)
    print("count in row:", row.count(old), "| length:", len(old), "| first difference at:", diff)
    if diff is not None:
        print("  script:", repr(old[max(0, diff - 25):diff + 25]))
        print("    file:", repr(real[max(0, diff - 25):diff + 25]))
