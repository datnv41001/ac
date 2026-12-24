"""Read-only: the new ledger lines and the new archive lines of a preview, for proofreading; long unchanged rows are shown by head
and tail, sheet lines moved verbatim from the ledger are counted only.
Usage: r62_view.py <repo> <preview> <out>"""
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ledger = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n").split("\n")
lines = preview.read_text(encoding="utf-8").split("\n")
s = lines.index("LEDGER")
a = lines.index("ARCHIVE", s)
z = lines.index("LESSONS", a)
L = []
for line in lines[s + 2:a]:
    if not line:
        continue
    if len(line) > 1500:
        L.append(f"[{len(line)} chars] {line[:900]} ...")
        L.append("    TAIL: " + line[-620:])
    else:
        L.append(line)
L.append("==== ARCHIVE (new lines that are not verbatim ledger lines)")
moved = 0
for line in lines[a + 2:z]:
    if not line:
        continue
    if line in ledger:
        moved += 1
        continue
    L.append(line)
L.insert(0, f"ledger lines {sum(1 for line in lines[s + 2:a] if line)} | archive lines {sum(1 for line in lines[a + 2:z] if line)} | moved verbatim {moved}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(L[0])
