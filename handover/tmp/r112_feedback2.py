"""Run 112: add the lesson of a mistake made while collecting the evidence (the removal of a temporary folder chained to a failed command)
to the run-112 clause of the closing-library note. Backup: $W/logs/memory-before-r112/feedback/ (already holds the file before run 112).
Usage: r112_feedback2.py <memory dir> <W>"""
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
path = MEM / "feedback" / "amc-closing-library-gotchas.md"
raw = path.read_bytes()
old = b"(one missing backtick cost a false red)\n"
new = (b"(one missing backtick cost a false red); never chain the removal of a temporary folder to a command that can fail: a composition step "
       b"stopped on a failed check and the `rm -rf` written after it on the same command line ran anyway, so the standard outputs of the eight "
       b"rehearsal dry runs were lost (the rehearsal preview, its reading file and the tracebacks of attempts 2 to 8 remain) -> put a removal in "
       b"its own command, after reading the output of the step before it\n")
assert raw.count(old) == 1 and b"rehearsal dry runs were lost" not in raw, raw.count(old)
path.write_bytes(raw.replace(old, new))
after = path.read_bytes()
assert after.count(b"run 112:") == 1 and after == raw.replace(old, new) and b"\r\n" not in after
print(f"closing-library note: {len(raw)} -> {len(after)} bytes; the run-112 clause holds the cleanup lesson")
