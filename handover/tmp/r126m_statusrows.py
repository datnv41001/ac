"""Run 126 (main session): the lines of the two status documents that speak of SAA-05 / subscriptions / billing, whole lines
with their numbers, into a file. Read-only. Usage: r126m_statusrows.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []
for name in ("docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"):
    text = (repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
    lines.append(f"=== {name}: {len(text)} lines")
    for number, line in enumerate(text, 1):
        if any(k in line for k in ("SAA-05", "AD-08", "thuê bao", "Thanh toán:", "AD-59")):
            lines.append(f"--- L{number} (len {len(line)}): {line}")
Path(sys.argv[2]).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(len(lines), "lines ->", out.name)
