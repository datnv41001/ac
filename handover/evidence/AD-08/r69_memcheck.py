"""Read-only: the memory note's state, history and order lines, the index pointer and the two feedback index lines after the update
of run 69.
Usage: r69_memcheck.py <memory dir> <out>"""
import sys
from pathlib import Path

mem = Path(sys.argv[1])
note = (mem / "amc-project-location-and-env-caveats.md").read_bytes()
index = (mem / "MEMORY.md").read_bytes()
journey = (mem / "feedback" / "amc-browser-journey-import-file-client-fixture.md").read_bytes()
assert b"\r" not in note and b"\r" not in index and b"\r" not in journey
lines = note.decode("utf-8").split("\n")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ")
out = [f"note bytes {len(note)} | lines {len(lines)} | state lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- Current state after run')]}",
       f"history lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- History kept below')]}",
       f"order lines {[n + 1 for n, line in enumerate(lines) if line.startswith('- Next run order written in the ledger')]}",
       f"lines that should be gone (the new order line of run 69 counts itself): {sum(line.startswith(DROP) for line in lines)}",
       f"per-run lines kept (run notes and lessons): {sum(1 for line in lines if ' scheduled run' in line[:60] or line.startswith('- Lessons from that run') or line.startswith('- Tooling notes'))}"]
state = next(line for line in lines if line.startswith("- Current state after run 69 ("))
order = next(line for line in lines if line.startswith("- Next run order written in the ledger after run 69:"))
history = next(line for line in lines if line.startswith("- History kept below: "))
out += ["state head: " + state[:300], "state tail: " + state[-220:], "order: " + order, "history: " + history[:200]]
rows = index.decode("utf-8").split("\n")
amc = next(line for line in rows if line.startswith("- [AMC project location"))
start, end = amc.index("«state»"), amc.index("«/state»")
fb = next(line for line in rows if line.startswith("- [AMC browser journeys: import the file client fixture]("))
tables = next(line for line in rows if line.startswith("- [AMC new tables: SQLite vs PostgreSQL]("))
out += [f"index lines {index.decode('utf-8').count(chr(10))} | AMC line {len(amc)} chars | journey index line {len(fb)} chars", "index pointer: " + amc[start:end],
       "journey index tail: " + fb[-260:], "tables index head: " + tables[:150], "journey description: " + journey.decode("utf-8").split("\n")[2]]
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(" | ".join(out[:5]))
