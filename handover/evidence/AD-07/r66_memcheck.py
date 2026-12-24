"""Read-only: the memory note's state, history and order lines and the index pointer after the update of run 66.
Usage: r66_memcheck.py <memory dir> <out>"""
import sys
from pathlib import Path

mem = Path(sys.argv[1])
note = (mem / "amc-project-location-and-env-caveats.md").read_bytes()
index = (mem / "MEMORY.md").read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ")
out = [f"note bytes {len(note)} | lines {len(lines)} | state lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- Current state after run')]}",
       f"history lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- History kept below')]}",
       f"order lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- Next run order written in the ledger')]}",
       f"lines that should be gone: {sum(line.startswith(DROP) for line in lines)}",
       f"per-run lines kept (run notes and lessons): {sum(1 for line in lines if ' scheduled run' in line[:60] or line.startswith('- Lessons from that run') or line.startswith('- Tooling notes'))}"]
state = next(line for line in lines if line.startswith("- Current state after run 66 ("))
order = next(line for line in lines if line.startswith("- Next run order written in the ledger after run 66:"))
out += ["state head: " + state[:300], "state tail: " + state[-220:], "order: " + order]
amc = next(line for line in index.decode("utf-8").split("\n") if line.startswith("- [AMC project location"))
start, end = amc.index("«state»"), amc.index("«/state»")
out += [f"index lines {index.decode('utf-8').count(chr(10))} | AMC line {len(amc)} chars", "index pointer: " + amc[start:end]]
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(" | ".join(out[:5]))
