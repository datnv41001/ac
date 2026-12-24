"""Read-only: the tail of every ledger row that holds the commit of the reverse-direction test, from the committed file and from
the preview, to see which run-61 time label each one carries.
Usage: r62_tail.py <repo> <preview> <out>"""
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
HEADROW = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n").split("\n")
NOW = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
PRE = preview.read_text(encoding="utf-8").split("\n")
L = []
for label, rows in (("HEAD", HEADROW), ("worktree", NOW), ("preview", PRE)):
    for n, line in enumerate(rows, start=1):
        if "10794b3" in line and line.startswith("| K"):
            L.append(f"{label} L{n} ({len(line)}): …{line[-330:]}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(len(L), "rows")
