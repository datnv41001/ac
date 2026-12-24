"""Read-only: the memory note's state lines, the order lines and the index pointer after the update of run 64.
Usage: r64_memcheck.py <memory dir> <out>"""
import sys
from pathlib import Path

mem = Path(sys.argv[1])
note = (mem / "amc-project-location-and-env-caveats.md").read_bytes()
index = (mem / "MEMORY.md").read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
out = [f"note lines {len(lines)} | state lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- Current state after run')]}",
       f"superseded lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- Superseded detail kept from the state after run')]}",
       f"order lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- Next run order written in the ledger')][:3]}"]
state = next(line for line in lines if line.startswith("- Current state after run 64 ("))
out += ["state head: " + state[:260], "state tail: " + state[-200:]]
amc = next(line for line in index.decode("utf-8").split("\n") if line.startswith("- [AMC project location"))
start, end = amc.index("«state»"), amc.index("«/state»")
out += ["index pointer: " + amc[start:end]]
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(" | ".join(out[:3]))
