"""Run 128 (main session), post-release, LAST step: the run token may live in exactly one file, the run-begin output (model:
tmp/r52_token_scan.py, which the post driver ran over the whole W). This tool scans the files of the same five folders whose
modification time is not older than <since> (local time, +07:00) — the files written after the full scan started. The token
itself is never printed.
Usage: r128m_token_rescan.py <W> <run-begin.out> <since, e.g. 2026-12-18T02:40:00>"""
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

W, begin = Path(sys.argv[1]), Path(sys.argv[2])
LOCAL = timezone(timedelta(hours=7))
since = datetime.fromisoformat(sys.argv[3]).replace(tzinfo=LOCAL).timestamp()
found = re.search(rb"token=(\S+)", begin.read_bytes())
assert found, "no token line in the run-begin output"
token = found.group(1)
assert len(token) >= 16, len(token)
hits, recent, seen = [], 0, 0
for folder in ("logs", "tmp", "lab", "backup", "evidence"):
    for root, dirs, files in os.walk(W / folder):
        for name in files:
            path = Path(root, name)
            seen += 1
            try:
                if path.stat().st_mtime < since:
                    continue
                recent += 1
                if token in path.read_bytes():
                    hits.append(path.relative_to(W).as_posix())
            except OSError as error:
                print("not read:", path.relative_to(W).as_posix(), type(error).__name__)
print(f"files seen {seen} | modified since {sys.argv[3]} and scanned {recent} | files holding the token {len(hits)} {hits}")
# the run-begin output is older than <since> as a rule, so it is not among the rescanned files: clean = no recent file holds the token
print("RESCAN", "clean" if not hits or hits == [begin.relative_to(W).as_posix()] else "TOKEN OUTSIDE THE RUN-BEGIN OUTPUT")
