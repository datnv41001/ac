"""Compile-check of the pin mutation in memory (nothing written) and print of the mutated line."""
import json, sys
from pathlib import Path
repo = Path(sys.argv[1])
spec = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
text = (repo / spec["file"]).read_text(encoding="utf-8")
assert text.count(spec["old"]) == 1
mutated = text.replace(spec["old"], spec["new"])
for line in mutated.split("\n"):
    if spec["new"] in line:
        print("mutated line:", line.strip())
try:
    compile(mutated, spec["file"], "exec")
    print("compiles: yes")
except SyntaxError as exc:
    print("compiles: NO ->", exc)
