"""Read-only: every place the ledger and the archive describe how the error-hygiene test treats a closed connection (AD-53),
with context, written to one UTF-8 file for reading.
Usage: r61_ad53.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []
PATTERN = re.compile(r"AD-53|kết nối bị đóng|đóng kết nối|đóng một số kết nối|kết nối thay vì")
for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"):
    for n, line in enumerate((repo / name).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n"), start=1):
        for m in PATTERN.finditer(line):
            L.append(f"{name.split('/')[-1][:14]} L{n} c{m.start()} ({len(line)}): …{line[max(0, m.start() - 200):m.end() + 330]}…")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"occurrences {len(L)}")
