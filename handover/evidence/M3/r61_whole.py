"""Read-only: the new lines of the archive preview that are not verbatim lines of HEAD's ledger, whole and wrapped, plus the
closing paragraph of the matrix and the roadmap line taken from the closing script's own texts.
Usage: r61_whole.py <repo> <preview> <out>"""
import subprocess
import sys
from pathlib import Path

repo, preview, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])


def head(path):
    return subprocess.run(["git", "-C", repo, "show", f"HEAD:{path}"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n").split("\n")


LEDGER = set(head("docs/AMC-AUTO-DEV-LEDGER.md"))
lines = preview.read_text(encoding="utf-8").split("\n")
start = lines.index("ARCHIVE")
arch = [line for line in lines[start + 2:lines.index("LESSONS", start)] if line and line not in LEDGER]
L = [f"new archive lines that are not verbatim ledger lines: {len(arch)}"]
for n, line in enumerate(arch, start=1):
    for part in range(0, max(1, len(line)), 1500):
        L.append(f"[{n}] {line[part:part + 1500]}")
    L.append("")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(L[0])
