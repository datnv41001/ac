"""Read-only: the time labels of run 73 — the end of the write from the ledger's «Lượt trước» row, the day and the start time from
the masked copy of the lock file, the release time from the release log — printed as ASCII for the shell. The needles live in
this file because they hold Vietnamese letters.
Usage: r73_labels.py <ledger> <release log> <masked lock copy>"""
import re
import sys
from pathlib import Path

ledger, release_log, lock_copy = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lock = lock_copy.read_text(encoding="utf-8")
day, started = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d):\d\d", lock).groups()
rows = [line for line in ledger.read_text(encoding="utf-8").split("\n") if line.startswith("| Lượt trước |")]
assert len(rows) == 1, len(rows)
times = re.search(r"Lượt định kỳ " + re.escape(day) + r", (\d\d:\d\d) đến (\d\d:\d\d): `AD-56` \(IN_PROGRESS\), không gọi mô hình\.", rows[0])
assert times and times.group(1) == started, (rows[0][:170], started)
lines = [line for line in release_log.read_text(encoding="utf-8").split("\n") if "nhả khóa lúc" in line and "run-end" in line]
assert len(lines) == 1, len(lines)
release = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", lines[0]).group(1)
print("DAY=" + day)
print("STARTED=" + started)
print("AT=" + times.group(2))
print("RELEASE=" + release)
