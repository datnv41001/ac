"""Run 111: compare every expected string of the checkpoint check with the committed row, one by one.
The strings are read from the source of the spot check tool with ast (no regex in this file: the shell mangles backslashes).
Usage: r111_cpcheck.py <r111_spotcheck.py> <ledger text at the records commit>"""
import ast
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_text(encoding="utf-8")
L = Path(sys.argv[2]).read_text(encoding="utf-8")
cp = [line for line in L.split("\n") if line.startswith("**Checkpoint cho lượt kế")]
print("checkpoint rows:", len(cp))
ns = {"F": {"at": "11:43", "day": "15/12/2026"}, "DOC": "docs/INFLUENCE-OPERATIONS.md", "CODE": "2932153"}
for node in ast.parse(src).body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("CP_NEW", "CP_GONE"):
        name = node.targets[0].id
        items = eval(ast.get_source_segment(src, node.value), ns)
        print(name, len(items))
        for s in items:
            print("  in" if s in cp[0] else "  MISSING", "|", s[:170])
row = cp[0]
i = row.find("Bắt đầu bằng:")
print("ROW:", row[i:i + 500])
print("LEN", len(row))
