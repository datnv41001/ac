"""Run 100, read-only: print the memory anchors the memory script of this run replaces (verbatim, from the files).
Usage: r100_memshow.py <memory dir> <out>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
note = (MEM / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
index = (MEM / "MEMORY.md").read_text(encoding="utf-8")
out = []
for n, line in enumerate(note.split("\n")):
    if line.startswith("- Current state after run ") or line.startswith("- Next run order written in the ledger after run "):
        out.append(f"NOTE line {n + 1} ({len(line)} chars): {line}")
out.append(f"note: {len(note.split(chr(10)))} lines, {len(note.encode('utf-8'))} bytes, CR: {note.count(chr(13))}")
for n, line in enumerate(index.split("\n")):
    if line.startswith("- [AMC project location & env caveats]("):
        a, b = line.index("«state»"), line.index("«/state»")
        out.append(f"INDEX line {n + 1} ({len(line)} chars): state block at {a}..{b}, STAND at {line.index('READ `date` RIGHT AFTER TAKING THE LOCK')}")
        out.append("STATE BLOCK: " + line[a:b])
        out.append("AFTER STATE: " + line[b:])
    if line.startswith("- [AMC closing library gotchas](") or line.startswith("- [AMC read a valid caller first](") or line.startswith("[AMC browser journeys: import the file client fixture]") or line.startswith("- [AMC browser journeys: import the file client fixture]("):
        out.append(f"INDEX line {n + 1} ({len(line)} chars), tail: …" + line[-420:])
out.append(f"index: {len(index.split(chr(10)))} lines, {len(index.encode('utf-8'))} bytes, CR: {index.count(chr(13))}")
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines")
