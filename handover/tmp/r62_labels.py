"""Read-only: the two time labels of a run — the write time from the ledger row that holds an ASCII needle (the «Lượt trước» row
of the run) and the release time from the release log — printed as ASCII for the shell.
Usage: r62_labels.py <ledger> <release log> <ascii needle>"""
import re
import sys
from pathlib import Path

ledger, release_log, needle = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
rows = [line for line in ledger.read_text(encoding="utf-8").split("\n") if needle in line and re.search(re.escape(needle) + r" \S+ (\d\d:\d\d)", line)]
assert len(rows) == 1, len(rows)
at = re.search(re.escape(needle) + r" \S+ (\d\d:\d\d)", rows[0]).group(1)
lines = [line for line in release_log.read_text(encoding="utf-8").split("\n") if "run-end" in line and "run lock released" in line]
assert len(lines) == 1, len(lines)
release = re.search(r"(\d\d:\d\d:\d\d)", lines[0]).group(1)
print("AT=" + at)
print("RELEASE=" + release)
