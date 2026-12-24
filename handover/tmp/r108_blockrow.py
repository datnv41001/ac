"""Run 108, read-only: is the blocker row the reader called broken really short of one cell? Print the header of its table, the row
and the cell counts of every row of that table; also the file time of the registry lock (the fingerprint the reader dated 03:10).
Usage: r108_blockrow.py <repo> <out>"""
import sys
import time
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
L = []
for i, line in enumerate(lines):
    if line.startswith("| Một dòng của ma trận còn phần chưa có phép thử"):
        j = i
        while j > 0 and lines[j - 1].startswith("|"):
            j -= 1
        L.append(f"row at line {i + 1}; table starts at line {j + 1}")
        for k in range(j, i + 1):
            L.append(f"  L{k + 1} cells={lines[k].count(' | ') + 1 if lines[k].startswith('|') else 0} | {lines[k][:150]}")
        L.append(f"  row cells: {lines[i].count(' | ') + 1} | last 160: …{lines[i][-160:]}")
        if i + 1 < len(lines) and lines[i + 1].startswith("|"):
            L.append(f"  NEXT L{i + 2} starts with a pipe: {lines[i + 1][:120]}")
lock = repo / "migrations" / "registry-runtime.lock.json"
L.append("registry-runtime.lock.json modified: " + time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(lock.stat().st_mtime)))
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(x.encode("ascii", "replace").decode() for x in L[:3]))
