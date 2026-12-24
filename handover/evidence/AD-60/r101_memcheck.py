"""Run 100, read-only: print the rebuilt head of the state line and the index pointer from the memory dry-run file (verbatim).
Usage: r100_memcheck.py <dry file> <out>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
note, index = text.split("\n\n===== INDEX =====\n")
out = []
for line in note.split("\n"):
    if line.startswith("- Current state after run 101 ("):
        out.append("STATE HEAD: " + line[:line.index("Owner decisions still open:")])
        carried = line[line.index("Known ledger inconsistencies"):]
        out.append("CARRIED (from «Known ledger inconsistencies», 1500 chars): " + carried[:1500])
        out.append("CARRIED FIELD 11: " + line[line.index("Field 11 of the AD-60 sheet"):line.index("Field 11 of the AD-60 sheet") + 520])
    if line.startswith("- Next run order written in the ledger after run 101 ("):
        out.append("ORDER: " + line)
for line in index.split("\n"):
    if line.startswith("- [AMC project location & env caveats]("):
        a = line.index("«state»")
        b = line.index("READ `date` RIGHT AFTER TAKING THE LOCK")
        out.append("INDEX POINTER HEAD: " + line[a:b])
        out.append("INDEX MODEL LIST TAIL: " + line[b:b + 2300][-900:])
    for prefix in ("- [AMC closing library gotchas](", "- [AMC browser journeys: import the file client fixture](", "- [Read the preview, not only the lint]("):
        if line.startswith(prefix):
            out.append("INDEX TAIL: …" + line[-760:])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines;", sum(len(o) for o in out), "chars")
