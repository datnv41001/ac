"""Run 79: the memory note and the index read back from the files after the write.
Usage: r79_memory_readback.py <memory dir> <records commit>"""
import sys
from pathlib import Path

MEM, HEAD = Path(sys.argv[1]), sys.argv[2]
note = (MEM / "amc-project-location-and-env-caveats.md").read_bytes()
index = (MEM / "MEMORY.md").read_bytes()
assert b"\r" not in note and b"\r" not in index
N, X = note.decode("utf-8").split("\n"), index.decode("utf-8")
states = [line for line in N if line.startswith("- Current state after run ")]
assert len(states) == 1 and states[0].startswith(f"- Current state after run 79 (14/12/2026 00:36, HEAD `{HEAD}`"), states[0][:90]
assert states[0].rstrip().endswith("no model calls unless a budget is written first") and "{N[" not in states[0] and "57 distinct values in 834429 calls" in states[0]
assert sum(1 for line in N if line.startswith("- Next run order written in the ledger after run 79: run 80 takes the lock with `AD-58`")) == 1
assert sum(1 for line in N if line.startswith("- History kept below: ") and "removed after run 79 (" in line and "memory-before-r79/" in line) == 1
assert not any(line.startswith("- Current state after run 78 (") for line in N)
pointer = [line for line in X.split("\n") if line.startswith("- [AMC project location & env caveats](")]
assert len(pointer) == 1 and " state after run 79 (14/12/2026 00:36, HEAD `" + HEAD + "`): NO item IN_PROGRESS" in pointer[0]
assert "state after run 78 (" not in X and "items 62, DONE 21 «/state»" in pointer[0] and "`r79.py` of a run that closes an opened item after its code and page" in pointer[0]
assert X.count("«state»") == X.count("«/state»") == 1
print(f"read-back ok | note {len(note)} bytes, {len(N)} lines, state at line {N.index(states[0]) + 1} ({len(states[0])} chars) | index {len(index)} bytes, pointer {len(pointer[0])} chars")
