"""Run 111: put the memory note back from its backup after the failed assert of r111_memory.py (the new head held the anchor a second
time, inside the sentence about the hazard of run 110). Only the state bullet line may differ between the note and its backup.
Usage: r111_memrestore.py <memory dir> <W>"""
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
NAME = "amc-project-location-and-env-caveats.md"
note, backup = MEM / NAME, W / "logs" / "memory-before-r111" / NAME
cur, old = note.read_bytes(), backup.read_bytes()
eol = b"\r\n" if b"\r\n" in old else b"\n"
assert (b"\r\n" in cur) == (eol == b"\r\n")
a, b = cur.split(eol), old.split(eol)
assert len(a) == len(b), (len(a), len(b))
diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
assert len(diff) == 1, diff
i = diff[0]
assert a[i].startswith("- Current state after run 111 (".encode("utf-8")) and b[i].startswith("- Current state after run 110 (".encode("utf-8")), i
assert a[i].count(b"Review findings to carry:") == 2 and b[i].count(b"Review findings to carry:") == 1
note.write_bytes(old)
assert note.read_bytes() == old
print(f"note put back from the backup: one line differed (the state bullet, anchor count {a[i].count(b'Review findings to carry:')} -> {b[i].count(b'Review findings to carry:')}); {len(b)} lines")
