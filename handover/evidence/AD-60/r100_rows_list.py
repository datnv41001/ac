"""Run 100, read-only: list the changed ledger rows of the dry-run preview and say which of them sit inside the sheet of the item.
Usage: r100_rows_list.py <repo> <preview> <out>"""
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
new, name = [], None
for line in preview.read_text(encoding="utf-8").split("\n"):
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        name = line
    elif name == "LEDGER":
        new.append(line)
old = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
sheet, inside = [], False
for row in old:
    if row.startswith("### "):
        inside = row.startswith("### AD-60 ")
    if inside:
        sheet.append(row)
res = []
for n, row in enumerate(new):
    if not row.strip():
        continue
    hits = [o for o in sheet if o[:24] == row[:24]]
    others = [o for o in old if o[:24] == row[:24]]
    res.append(f"{n + 1} {'SHEET' if hits else '     '} old rows with this prefix: {len(others)} | {row[:90]}")
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "changed rows;", sum(1 for r in res if " SHEET " in r), "in the sheet")
