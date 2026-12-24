"""Run 96: list the ledger lines that differ between HEAD~1 and HEAD by their first 60 characters (old and new), read-only.
Usage: r96_changed.py <repo> <out>"""
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


new = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
old = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
oldset = set(old)
res = [f"old lines {len(old)} new lines {len(new)}"]
i = 0
added = [line for line in new if line not in oldset]
res.append(f"added lines: {len(added)}")
for n, line in enumerate(added, 1):
    res.append(f"ADDED at new index {new.index(line)}: {line[:90]}")
changed = [(n, o) for n, o in enumerate(old) if o not in new]
res.append(f"changed old lines: {len(changed)}")
for n, o in changed:
    res.append(f"{n + 1}: {o[:70]}")
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines written")
