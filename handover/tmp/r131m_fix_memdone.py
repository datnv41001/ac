"""Run 131 (main session): repair of the DONE paragraph of tmp/r131m_memory_patch.py after its rehearsal on the temporary W —
reading the preview: «three verbatim» while the sha list holds five verbatim files (three reports and two saved final messages)
plus one NOTE; the count of the token scan was not shown. Both are READ from the evidence files now.
Usage: r131m_fix_memdone.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131m_memory_patch.py"
t = path.read_text(encoding="utf-8")
EDITS = [
    ('''    NHASH = len((E / "hashes-131.txt").read_text(encoding="utf-8").split("\\n")) - 1\n''',
     '''    NHASH = len((E / "hashes-131.txt").read_text(encoding="utf-8").split("\\n")) - 1
    aglines = [x for x in (E / "agent-131-reports-sha256.txt").read_text(encoding="utf-8").split("\\n") if "evidence/AD-61/agent-131-" in x and " <- " in x]
    NNOTE = sum(1 for x in aglines if "NOTE of the main session" in x)
    NVERB = len(aglines) - NNOTE
    SCANNED = scan_txt.split("\\n")[0].strip()[:150]
'''),
    ("is clean (started {SCAN_START}); the spot check", "is clean (started {SCAN_START}; «{SCANNED}»); the spot check"),
    ("and the agent reports (three verbatim, one NOTE about the stopped records agent) are in evidence/AD-61; ",
     "and the agent reports ({NVERB} verbatim files: the reports and the final messages the main session saved; {NNOTE} NOTE about the stopped records agent) are in evidence/AD-61; "),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:70])
    t = t.replace(old, new)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131m_memory_patch.py repaired: DONE paragraph reads its counts ({len(EDITS)} edits); {len(t.splitlines())} lines")
