import sys
from pathlib import Path
M = Path(sys.argv[1])
note = (M / "amc-project-location-and-env-caveats.md").read_bytes()
assert b"\r" not in note
lines = note.decode("utf-8").split("\n")
out = []
for n, line in enumerate(lines):
    if line.startswith("- Current state after run "):
        out.append(f"{n}: STATE len {len(line)} | Owner decisions still open: at {line.find('Owner decisions still open:')} | head: {line[:260]}")
        out.append("   TAIL (last 700): ..." + line[-700:])
    else:
        out.append(f"{n}: len {len(line)} | {line[:170]}")
index = (M / "MEMORY.md").read_bytes()
assert b"\r" not in index
for n, line in enumerate(index.decode("utf-8").split("\n")):
    if "AMC project location" in line:
        a, b = line.index("«state»"), line.index("«/state»")
        out.append(f"INDEX {n}: len {len(line)} | state block {b - a} chars | STAND at {line.find('READ `date` RIGHT AFTER TAKING THE LOCK') - a} | head: {line[a:a + 200]}")
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines")
