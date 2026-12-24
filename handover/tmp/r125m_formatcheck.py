"""Run 125 (main session): print the shapes the memory patch relies on, from the REAL files (read-only; the lock copy is the
masked one, the token line is never printed)."""
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
release = (W / "logs" / "AD-59k-release.log").read_bytes().decode("utf-8").replace("\r\n", "\n")
lock = (W / "logs" / "AD-59k-lock.txt").read_bytes().decode("utf-8").replace("\r\n", "\n")
print("release.log lines:")
for line in release.split("\n"):
    print("  ", line)
print("lock copy: lines =", len(lock.split("\n")), "| token lines masked:", [l for l in lock.split("\n") if l.startswith("token=")])
for line in lock.split("\n"):
    if not line.startswith("token="):
        print("  ", line)
m = re.search(r"^started=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)$", lock, re.M)
print("started match:", m.group(1) if m else None)
m2 = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d) bằng run-end với token của chính lượt này", release)
print("release match:", m2.group(1) if m2 else None)
