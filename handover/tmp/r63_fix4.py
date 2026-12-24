"""Fourth proofreading pass of r63.py: the first recorded fingerprint of the run is the one of the first check (before the first
append), not the one of the third check (before the second append).
Usage: r63_fix4.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
OLD = 'FIRST = re.search(r"fingerprint\s+: ([0-9a-f]{64})", c.log(f"{PREFIX}-lock-check-3.log")).group(1)'
NEW = 'FIRST = re.search(r"fingerprint\s+: ([0-9a-f]{64})", c.log(f"{PREFIX}-lock-check-1.log")).group(1)'
assert text.count(OLD) == 1, text.count(OLD)
path.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
print("applied")
