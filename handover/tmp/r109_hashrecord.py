"""Run 109: compose the record of the hash flow (the outputs of the passes kept in tmp) as evidence/hash-flow-109b.txt; a later pass of
r109_hash_flow.py lists or updates this file itself.
Usage: r109_hashrecord.py <tmp dir> <evidence dir> <pass output files...>"""
import sys
from pathlib import Path

T, E = Path(sys.argv[1]), Path(sys.argv[2])
parts = ["hash flow of run 109 (evidence/AD-60 is shared by the runs of the item; each pass = r109_hash_flow.py <evidence dir> <tmp dir>, output kept in tmp)",
         "pass 2 stopped on its own assertion (no new name to list at that moment: `assert names and …`); its output is kept below as it came.", ""]
for name in sys.argv[3:]:
    parts.append(f"===== {name} =====")
    parts.append((T / name).read_text(encoding="utf-8").rstrip())
    parts.append("")
parts.append("This file was written after pass 3 and is listed by the pass that follows it; the final verification is r41_hashes.py without arguments.")
(E / "hash-flow-109b.txt").write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")
print("written", len(parts), "parts")
