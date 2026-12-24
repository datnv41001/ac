"""Run 116: the archive rows and the fingerprint row of the rehearsal preview, for a targeted read of the two-record shape.
Usage: r116_spans3.py <preview> <out>"""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
out = []
for line in rows:
    if line.startswith(("| 2026-12-1", "| 217 |", "| 218 |", "| Nhánh lab", "| Bộ mặc định trên SQLite", "| Mục tiêu AD-59")):
        out.append(line)
    if line.startswith("| Fingerprint runtime |"):
        out.append("FP ROW (new head): " + line[:1500])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(out), "spans")
