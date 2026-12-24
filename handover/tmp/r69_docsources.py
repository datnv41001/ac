"""Run 69, read-only: the lines of the two module docs that speak of SAA-05, SAA-09 and AGY-03 (the paragraph of a closed module is
the model for the one this run writes), wrapped for reading.
Usage: r69_docsources.py <repo> <out>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
out = []
for name in ("IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md"):
    raw = (repo / "docs" / name).read_bytes()
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    out.append(f"=== {name}: {len(rows)} lines, {'CRLF' if b'\r\n' in raw else 'LF'} ===")
    for n, line in enumerate(rows, 1):
        if any(key in line for key in ("SAA-05", "SAA-09", "AGY-03", "SAA-06")):
            for k in range(0, len(line), 900):
                out.append(f"{n}: " + line[k:k + 900] if k == 0 else "    " + line[k:k + 900])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(" | ".join(out[::2][:2]), "| lines", len(out))
