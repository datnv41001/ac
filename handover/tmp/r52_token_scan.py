"""Token scan after a run: the run token may live in exactly one file, the run-begin output. The token itself is never printed.
Usage: r52_token_scan.py <W> <run-begin.out>"""
import re
import sys
from pathlib import Path

W, begin = Path(sys.argv[1]), Path(sys.argv[2])
found = re.search(rb"token=(\S+)", begin.read_bytes())
assert found, "no token line in the run-begin output"
token = found.group(1)
assert len(token) >= 16, len(token)
hits, scanned = [], 0
for folder in ("logs", "tmp", "lab", "backup", "evidence"):
    for path in sorted((W / folder).rglob("*")):
        if path.is_file():
            scanned += 1
            if token in path.read_bytes():
                hits.append(path.relative_to(W).as_posix())
print("files scanned", scanned, "| files holding the token", len(hits), hits)
print("SCAN", "clean" if hits == [begin.relative_to(W).as_posix()] else "TOKEN OUTSIDE THE RUN-BEGIN OUTPUT")
