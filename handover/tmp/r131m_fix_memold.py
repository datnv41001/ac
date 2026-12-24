"""Run 131 (main session, post-release): repair of tmp/r131m_memory_patch.py after the first real run of the evidence tool: its own
scan stopped on secret-like text in WEEK-OLD logs of another run (per-test lab DSNs in logs/AD-05-*.log of 12/12/2026); the
repaired evidence tool lists such old findings in secret-scan-old-findings-131.txt. The DONE paragraph of the closed record now
names that list and its count (read from the file, never typed).
Usage: r131m_fix_memold.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131m_memory_patch.py"
t = path.read_text(encoding="utf-8")
EDITS = [
    ('''    SCANNED = scan_txt.split("\\n")[0].strip()[:150]
''',
     '''    SCANNED = scan_txt.split("\\n")[0].strip()[:150]
    OLDF = E / f"secret-scan-old-findings-{RUN}.txt"  # secret-like text in files OLDER than this run, listed by the evidence tool for the owner
    NOLD = len([x for x in OLDF.read_text(encoding="utf-8").split("\\n") if " (char " in x]) if OLDF.exists() else 0
'''),
    ('''            f"is refused in the item shape; labels-131.txt, hashes-131.txt ({NHASH} files) and the agent reports''',
     '''            f"is refused in the item shape; "
            + (f"{NOLD} secret-like hits in files OLDER than this run (per-test lab DSNs in logs of 12/12/2026) are listed for the owner in secret-scan-old-findings-{RUN}.txt, left untouched; "
               if NOLD else "no secret-like hit outside this run's files; ")
            + f"labels-131.txt, hashes-131.txt ({NHASH} files) and the agent reports'''),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:70])
    t = t.replace(old, new)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131m_memory_patch.py repaired: the DONE paragraph names the old findings ({len(EDITS)} edits); {len(t.splitlines())} lines")
