"""Run 68: one history line too many. The memory script of each run adds its own «History kept below» line and never removes
the one of the run before (run 67 left three, run 68 four). Keep the first, which names the newest run; the others say the same
sentence with an older run number.
Usage: r68_memfix.py <memory dir> [--write]"""
import re
import sys
from pathlib import Path

note = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
assert b"\r" not in raw
lines = raw.decode("utf-8").split("\n")
history = [n for n, line in enumerate(lines) if line.startswith("- History kept below")]
assert len(history) == 4 and "removed after run 68 (" in lines[history[0]], history
runs = [int(re.search(r"removed after run (\d+) \(", lines[n]).group(1)) for n in history]
assert runs == [68, 67, 66, 65], runs
kept = [line for n, line in enumerate(lines) if n not in history[1:]]
assert len(lines) - len(kept) == 3 and kept[history[0]] == lines[history[0]]
print(f"history lines at {[n + 1 for n in history]} name runs {runs}; keeping the first | note {len(raw)} -> {len(chr(10).join(kept).encode('utf-8'))} bytes, {len(kept)} lines")
if "--write" in sys.argv:
    note.write_bytes("\n".join(kept).encode("utf-8"))
    print("written")
