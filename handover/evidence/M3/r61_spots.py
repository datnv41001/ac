"""Read-only: show only what changes. For every new line of the preview, the line of HEAD's ledger or archive with the same label
is found, and only the replaced or inserted segments are printed with context; lines moved verbatim from the ledger to the
archive are counted; brand-new lines are printed whole, wrapped.
Usage: r61_spots.py <repo> <preview> <out>"""
import difflib
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])


def head(path):
    return subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n").split("\n")


old_rows = head("docs/AMC-AUTO-DEV-LEDGER.md") + head("docs/AMC-AUTO-DEV-ARCHIVE.md")
old_set = set(old_rows)
text = preview.read_text(encoding="utf-8").split("\n")
L, section, moved = [], None, 0


def label(line):
    return line[:34] if line.startswith("|") else line[:24]


def wrap(line, width=1500):
    return [line[n:n + width] for n in range(0, len(line), width)] or [""]


for line in text:
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS", ""):
        if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
            section = line
            L.append(f"==== {line}")
        continue
    if line in old_set:
        moved += 1
        continue
    same = [r for r in old_rows if label(r) == label(line) and len({r, line}) == 2]
    if not same:
        L.append(f"NEW ({len(line)} chars):")
        L += ["    " + part for part in wrap(line)]
        continue
    before = max(same, key=len)
    L.append(f"CHANGED ({len(before)} -> {len(line)} chars) {label(line).strip()[:40]}")
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, before, line, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        L.append(f"    {tag}: -[{before[i1:i2][:300]}{'…' if i2 - i1 > 300 else ''}]")
        L.append(f"    {' ' * len(tag)}  +[{line[max(0, j1 - 40):j1]}▶{line[j1:j2]}◀{line[j2:j2 + 40]}]")
L.insert(0, f"lines moved verbatim: {moved}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L[:1]), "| output lines", len(L))
