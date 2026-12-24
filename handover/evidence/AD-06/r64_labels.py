"""Read-only: the two time labels of run 64 — the write time from the ledger's «Lượt trước» row and the release time from the
release log — printed as ASCII for the shell. The needles live in this file because they hold Vietnamese letters.
Usage: r64_labels.py <ledger> <release log>"""
import re
import sys
from pathlib import Path

ledger, release_log = Path(sys.argv[1]), Path(sys.argv[2])
rows = [line for line in ledger.read_text(encoding="utf-8").split("\n") if line.startswith("| Lượt trước |")]
assert len(rows) == 1, len(rows)
times = re.search(r"Lượt định kỳ 2026-12-13, (\d\d:\d\d) đến (\d\d:\d\d): `AD-06` \(IN_PROGRESS\), không gọi mô hình\. Giao diện", rows[0])
assert times and times.group(1) == "02:51", rows[0][:160]
lines = [line for line in release_log.read_text(encoding="utf-8").split("\n") if "run-end" in line and "run lock released" in line]
assert len(lines) == 1, len(lines)
release = re.search(r"(\d\d:\d\d:\d\d)", lines[0]).group(1)
print("AT=" + times.group(2))
print("RELEASE=" + release)
