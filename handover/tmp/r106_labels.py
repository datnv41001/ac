"""Run 106: extract DAY, STARTED, AT, RELEASE from the committed ledger, the release log and the masked lock copy.
Usage: r106_labels.py <ledger> <release log> <lock copy> <out>"""
import re
import sys
from pathlib import Path

ledger, release, lock, out = (Path(p) for p in sys.argv[1:5])
rows = ledger.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
prev = [r for r in rows if r.startswith("| Lượt trước |")]
assert len(prev) == 1, len(prev)
m = re.search(r"^\| Lượt trước \| Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-60` \(IN_PROGRESS\)", prev[0])  # the row writes HH:MM
assert m, prev[0][:120]
started = re.search(r"^started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d):\d\d$", lock.read_text(encoding="utf-8").strip(), re.M)
assert started and (started.group(1), started.group(2)) == (m.group(1), m.group(2)), started and started.groups()
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release.read_text(encoding="utf-8"))
assert rel and len(re.findall(r"nhả khóa lúc \d\d:\d\d:\d\d", release.read_text(encoding="utf-8"))) == 1
day = f"{m.group(1)[8:]}/{m.group(1)[5:7]}/{m.group(1)[:4]}"
assert m.group(2) < m.group(3) + ":00" < rel.group(1)
out.write_text(f"DAY={day}\nSTARTED={m.group(2)}\nAT={m.group(3)}\nRELEASE={rel.group(1)}\n", encoding="utf-8")
print(f"DAY={day} STARTED={m.group(2)} AT={m.group(3)} RELEASE={rel.group(1)}")
