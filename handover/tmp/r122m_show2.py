# r122m_show2.py — run 122: print the opening design decisions of part three (archive part B rows on the gateway, dunning,
# refunds) and sheet fields 6, 7, 12, 13 whole, wrapped for reading. Reads committed documents only.
# Usage: r122m_show2.py <repo> <out>
import subprocess, sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])


def show(path):
    return subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"], capture_output=True, encoding="utf-8", check=True).stdout


archive = show("docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
sheet = show("docs/AMC-AUTO-DEV-LEDGER.md")
i = sheet.index("### AD-59 · ")
j = sheet.find("\n### ", i + 1)
sheet = sheet[i:j if j > 0 else len(sheet)]
parts = ["### DESIGN ROWS OF THE OPENING (archive part B)"]
for n in (572, 573, 574):
    parts.append(f"[row {n}] " + archive[n - 1])
parts.append("\n### SHEET FIELDS 6, 7, 12, 13")
for line in sheet.split("\n"):
    if line.startswith(("| 6. ", "| 7. ", "| 12. ", "| 13. ")):
        parts.append(line)
out.write_text("\n\n".join(parts) + "\n", encoding="utf-8", newline="\n")
print("written", out.name, "chars", sum(len(p) for p in parts))
