"""Run 117 records: extract the rows of the ledger (or archive) that start with one of the given prefixes, whole, to a file
for reading with the Read tool (long rows are wrapped by r42_wrap_generic.py afterwards, never cut -c).
Usage: r117_rowsel.py <doc> <out> <prefix1> [prefix2 ...]   (<doc> inside the repo, e.g. docs/AMC-AUTO-DEV-LEDGER.md)"""
import sys
from pathlib import Path

doc, out = Path(sys.argv[1]), Path(sys.argv[2])
prefixes = sys.argv[3:]
found = []
for line in doc.read_text(encoding="utf-8").split("\n"):
    if any(line.startswith(p) for p in prefixes):
        found.append(line)
Path(out).write_text("\n".join(found) + "\n", encoding="utf-8", newline="\n")
print(f"{len(found)} rows -> {out}")
