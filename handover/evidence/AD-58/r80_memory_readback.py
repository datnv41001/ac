"""Run 80: the memory note and the index read back from the files after the write.
Usage: r80_memory_readback.py <memory dir> <records commit> <previous records commit>"""
import re
import sys
from pathlib import Path

MEM, HEAD, PREV = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
note = (MEM / "amc-project-location-and-env-caveats.md").read_bytes()
index = (MEM / "MEMORY.md").read_bytes()
assert b"\r" not in note and b"\r" not in index
N, X = note.decode("utf-8").split("\n"), index.decode("utf-8")
states = [line for line in N if line.startswith("- Current state after run ")]
assert len(states) == 1 and states[0].startswith(f"- Current state after run 80 (14/12/2026 01:12, HEAD `{HEAD}`"), states[0][:90]
assert states[0].rstrip().endswith("no model calls unless a budget is written first") and "{N[" not in states[0] and "57 distinct values in 834429 calls" not in states[0], "a run-79 detail survived"
for needle in ("ITEM IN_PROGRESS: AD-58", "PART ONE TO BUILD (runs 81 and later)", "SEVEN DESIGN DECISIONS in archive part B", "REVIEW 10 MUST ALSO re-check the numbers of the archive rows",
               "LIMIT of that lint: a number is accepted without a fact when it stands within 24 characters", "the «Sàn test» chain names the floor of run 78 again", "records commit `" + HEAD + "`",
               "LESSONS NOT YET IN THE PROJECT FILE" , "OWED CORRECTION"):
    if needle in ("LESSONS NOT YET IN THE PROJECT FILE", "OWED CORRECTION"):
        assert needle not in states[0], needle
    else:
        assert states[0].count(needle) == 1, needle
assert sum(1 for line in N if line.startswith("- Next run order written in the ledger after run 80: run 81 takes the lock with `AD-58`")) == 1
assert sum(1 for line in N if line.startswith("- Next run order written in the ledger after run 79:")) == 0
history = [line for line in N if line.startswith("- History kept below: ")]
assert len(history) == 1 and "removed after run 80 (" in history[0] and "memory-before-r80/" in history[0] and "memory-before-r79/" not in history[0], history[0][:200]
iline = [line for line in X.split("\n") if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1
pointer = iline[0][iline[0].index("«state»") + len("«state»"):iline[0].index("«/state»")]
assert pointer.startswith(f" state after run 80 (14/12/2026 01:12, HEAD `{HEAD}`): AD-58 IN_PROGRESS — opened by its fifteen-field sheet before any code") and "state after run 79 (" not in X
assert pointer.count("READ `date` RIGHT AFTER TAKING THE LOCK") == 1 and "items 62, DONE 21 " in pointer and "`r80.py` of a run that opens an item by its sheet right after a closing run" in pointer and PREV not in pointer
assert X.count("«state»") == X.count("«/state»") == 1
print("read-back ok: one state bullet for run 80, one order line, one history line, one index pointer;", len(N), "note lines,", len(states[0]), "state chars")
