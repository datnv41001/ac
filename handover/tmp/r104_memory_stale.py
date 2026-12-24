"""Run 104: three stale wordings the full read found and this run did not fix are appended to the end of the state bullet (one
counted insertion on the one line that starts with «- Current state after run 104»). Usage: r104_memory_stale.py <memory dir>"""
import sys
from pathlib import Path

NOTE = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
lines = NOTE.read_text(encoding="utf-8").split("\n")
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run 104 (")]
assert len(hits) == 1, hits
ADD = (" Found by the full read of run 104 and NOT fixed: the opening sentence of «Kế tiếp» still reads as a plan for AD-06 to AD-09 and AD-56 although all are DONE; "
       "«Hạng mục đang làm» writes «6/6 đột biến» for the part-two code of `08940d2` while field 11 of the AD-60 sheet says 4/6 at run 94 (6/6 only from run 95); "
       "the review-32 text of run 98 in the archive (not editable: the archive only gains lines) gives 1212 minutes over 31 runs as «trung bình 38» (39,1 by division; "
       "maybe 32 runs were meant). Fixed at run 104: field 15 of the AD-60 sheet named run 104 for the page of part four (now 105); the three page parts in "
       "«Hạng mục đang làm» now carry their own hours.")
assert "Found by the full read of run 104 and NOT fixed" not in lines[hits[0]]
lines[hits[0]] = lines[hits[0]].rstrip() + ADD
NOTE.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("state bullet now", len(lines[hits[0]]), "chars")
