"""Read-only: the two time labels of the run, taken from the files that hold them — the write time from the ledger row
«Lượt trước» and the release time from the release log — printed as ASCII for the shell.
Usage: r61_labels.py <repo> <W>"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
row = [line for line in ledger.split("\n") if line.startswith("| Lượt trước |")]
assert len(row) == 1, len(row)
at = re.search(r"2026-12-13, 00:21 \S+ (\d\d:\d\d)", row[0])
release = re.search(r"(\d\d:\d\d:\d\d)", [line for line in (W / "logs" / "AD-05ap-release.log").read_text(encoding="utf-8").split("\n") if "run-end" in line][0])
assert at and release, (row[0][:80])
print("AT=" + at.group(1))
print("RELEASE=" + release.group(1))
