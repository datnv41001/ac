# r121m_memlook.py — run 121: write the current «Current state» bullet of the project memory note (and the hook line of
# MEMORY.md) into a UTF-8 file for reading; marks the paragraphs. Reading aid only, writes nothing but its output file.
import sys
from pathlib import Path

MEM, OUT = Path(sys.argv[1]), Path(sys.argv[2])
note = (MEM / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
hits = [line for line in note.splitlines() if line.startswith("- Current state after run ")]
with open(OUT, "w", encoding="utf-8", newline="\n") as h:
    h.write(f"state bullets: {len(hits)}; starts: {[b[:34] for b in hits]}\n")
    old = hits[0]
    h.write(f"length {len(old)}; EOL of note: {'CRLF' if chr(13) in note else 'LF'}\n")
    for mark in ("(1) OPEN RECORD DEFECTS", "(2) PAGE FACTS", "(3) NEXT (run 121)", "(4) Tools of run 120", "(5) LESSONS OF THE TURN", "Counters now", "models `$W/tmp/r120.py`", "`r82.py`"):
        h.write(f"MARK {mark!r}: count {old.count(mark)} at {old.find(mark)}\n")
    i = old.find("(3) NEXT (run 121)")
    tail = old[i:]
    for n in range(0, len(tail), 1500):
        h.write(f"\n[TAIL {n}-{min(n + 1500, len(tail))} of {len(tail)}]\n{tail[n:n + 1500]}\n")
    index = (MEM / "MEMORY.md").read_text(encoding="utf-8")
    hook = [line for line in index.splitlines() if "state after run 120:" in line]
    h.write(f"\nMEMORY.md hook lines with «state after run 120:»: {len(hook)}\n")
    for line in hook:
        j = line.find("state after run 120:")
        h.write(line[max(0, j - 60):j + 420] + "\n")
print("written", OUT, OUT.stat().st_size)
