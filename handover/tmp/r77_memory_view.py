"""Run 77: the new lines of the memory dry run, for reading before the write. The carried part of the state bullet (from the
owner-decision anchor to its end) is the text of the run before, so only the new part is shown.
Usage: r77_memory_view.py <dry file> <out>"""
import sys
from pathlib import Path

dry = Path(sys.argv[1]).read_text(encoding="utf-8")
note, index = dry.split("\n\n===== INDEX =====\n")
lines = note.split("\n")
state = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 77 (")]
assert len(state) == 1, state
n = state[0]
assert lines[n + 1].startswith("- History kept below: ") and lines[n + 2].startswith("- Next run order written in the ledger after run 77: "), (lines[n + 1][:40], lines[n + 2][:60])
pointer = [line for line in index.split("\n") if line.startswith("- [AMC project location & env caveats](")]
assert len(pointer) == 1, pointer
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert pointer[0].count(STAND) == 1 and pointer[0].count("Owner decisions") <= 1
text = "\n".join([
    "### STATE: THE NEW PART (the carried part that follows the owner-decision anchor is the text of the run before)",
    lines[n][:lines[n].index("Owner decisions still open:")],
    "",
    "### HISTORY",
    lines[n + 1],
    "",
    "### ORDER",
    lines[n + 2],
    "",
    "### INDEX POINTER: THE NEW PART (the standing part from READ date on is the text of the run before with one model sentence grown)",
    pointer[0][:pointer[0].index(STAND)],
    "",
    "### INDEX POINTER: THE GROWN MODEL SENTENCE AND WHAT FOLLOWS IT",
    pointer[0][pointer[0].index("`r75.py` of a run that closes a documentation item"):pointer[0].index(STAND)],
]) + "\n"
Path(sys.argv[2]).write_text(text, encoding="utf-8")
print(f"{len(text)} chars written")
