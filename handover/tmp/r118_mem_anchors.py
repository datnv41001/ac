"""Run 118: print the anchors of the tail of the «Current state» bullet (read-only), for the memory update after the run.
Usage: r118_mem_anchors.py <memory dir>"""
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
print("state bullets:", [(n + 1, lines[n][21:40], len(lines[n])) for n in hits])
old = lines[hits[0]]
MARK = "(5) LESSONS OF THE TURN"
print("MARK count:", old.count(MARK), "| at", old.find(MARK), "| HOW present:", "read with `grep -m1" in old)
tail = old[old.index(MARK):]
print("tail length:", len(tail))
for needle in ("Counters now 117", "`r81.py` (sheet amended before code)", "r117.py` (page run", "(asked again by AD-59 at run 115;", "guard of a run that changes no item status", "LESSONS OF THE TURN"):
    print(repr(needle), "count:", tail.count(needle))
i = tail.find("Counters now")
print("COUNTERS:", tail[i:i + 140])
i = tail.find("`r81.py`")
print("MODELS:", tail[i:i + 520])
i = tail.find("(asked again by AD-59")
print("ASKED:", tail[i:i + 260])
