"""Run 128 (main session, read-only): prints whole rows of the ledger at HEAD by unique prefix, and whole sections between two headings.
Usage: r128m_rows.py <repo> row:<prefix> ... | section:<heading prefix> ... (a section runs from its heading to the next same-level heading)"""
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
text = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")
rows = text.split("\n")
for arg in sys.argv[2:]:
    kind, _, value = arg.partition(":")
    if kind == "row":
        found = [r for r in rows if r.startswith(value)]
        print(f"\n===== ROWS starting {value!r}: {len(found)}")
        for r in found:
            print(r)
    elif kind == "section":
        level = value.count("#")
        start = next(i for i, r in enumerate(rows) if r.startswith(value))
        end = next((i for i in range(start + 1, len(rows)) if rows[i].startswith("#" * level + " ")), len(rows))
        print(f"\n===== SECTION {value!r}: lines {start + 1}-{end} ({end - start} lines, {sum(len(r) for r in rows[start:end])} chars)")
        print("\n".join(rows[start:end]))
