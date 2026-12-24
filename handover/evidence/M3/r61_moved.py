"""Read-only: every table or heading line among the new lines of the archive preview — verbatim from HEAD's ledger, already in
HEAD's archive, or neither.
Usage: r61_moved.py <repo> <preview> <out>"""
import subprocess
import sys
from pathlib import Path

repo, preview, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])


def head(path):
    return subprocess.run(["git", "-C", repo, "show", f"HEAD:{path}"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n").split("\n")


LEDGER, ARCHIVE = set(head("docs/AMC-AUTO-DEV-LEDGER.md")), set(head("docs/AMC-AUTO-DEV-ARCHIVE.md"))
lines = preview.read_text(encoding="utf-8").split("\n")
start = lines.index("ARCHIVE")
arch = lines[start + 2:lines.index("LESSONS", start)]
while arch and arch[-1] == "":
    arch.pop()
rows = [line for line in arch if line.startswith("|") or line.startswith("### ")]
res = [f"archive new lines: {len(arch)}; table or heading lines among them: {len(rows)}"]
for line in rows:
    where = ("ledger " if line in LEDGER else "") + ("archive" if line in ARCHIVE else "")
    res.append(f"{len(line):>6} | {where or 'NEITHER':<14} | {line[:100]}")
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(res[0], "| neither:", sum("NEITHER" in r for r in res))
