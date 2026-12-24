"""Show every place where the state bullet of the memory note still says the rest of AD-05 needs a real run or a model. Read only.
Usage: r54_memory_spots.py <memory dir>"""
import re
import sys
from pathlib import Path

note = (Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
state = next(l for l in note.split("\n") if l.startswith("- Current state after run "))
out = Path(sys.argv[1]).parent.parent.parent.parent.parent.parent  # unused
for word in ("real-run", "real run", "needs the model", "need the model", "model budget"):
    for m in re.finditer(word, state):
        print(f"--- {word} at {m.start()}: …{state[max(0, m.start() - 260):m.end() + 200]}…")
print("state chars", len(state))
