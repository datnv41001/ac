"""Run 119: extract DAY, STARTED, AT, RELEASE from the committed ledger, the release log and the masked lock copy; the three
times must agree (the release log carries «nhả khóa lúc», the lock copy carries started=, the ledger's «Lượt trước» row names
the same run). Prints one LABEL=VALUE line each; no token is read or printed.
Usage: r119_labels.py <ledger> <release log> <lock copy>"""
import re
import sys
from pathlib import Path

ledger = Path(sys.argv[1]).read_text(encoding="utf-8")
release = Path(sys.argv[2]).read_text(encoding="utf-8")
lock = Path(sys.argv[3]).read_text(encoding="utf-8")
prev = next(line for line in ledger.splitlines() if line.startswith("| Lượt trước |"))
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", prev)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release)
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d):\d\d", lock)
assert m and rel and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2), (m, rel, lk)
assert "run lock released" in release, "the release log must carry the release of this run's lock"
print(f"DAY={m.group(1)}")
print(f"STARTED={m.group(2)}")
print(f"AT={m.group(3)}")
print(f"RELEASE={rel.group(1)}")
