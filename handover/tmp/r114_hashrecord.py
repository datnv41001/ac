"""Run 114: compose the record of the hash flow (the outputs of the passes kept in tmp) as evidence/hash-flow-114.txt; the pass that
follows lists this file itself.
Usage: r114_hashrecord.py <tmp dir> <evidence dir> <pass output files...>"""
import sys
from pathlib import Path

T, E = Path(sys.argv[1]), Path(sys.argv[2])
parts = ["hash flow of run 114 (evidence/AD-60 is shared by the runs of the item; each pass = r114_hash_flow.py <evidence dir> <tmp dir>, output kept in tmp)", ""]
for name in sys.argv[3:]:
    parts.append(f"===== {name} =====")
    parts.append((T / name).read_text(encoding="utf-8").rstrip())
    parts.append("")
parts.append("This file was written after the passes shown above and is listed by the pass that follows it; the final verification is r41_hashes.py without arguments (its output is kept in tmp as r114-hash-final.out).")
(E / "hash-flow-114.txt").write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")
print("written", len(parts), "parts")
