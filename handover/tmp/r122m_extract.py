# r122m_extract.py — run 122: copy the sheet of AD-59 (section 8) and the AD-59 decision rows of archive part B from the
# committed documents into separate wrapped files for reading. Reads tmp copies only; writes its outputs under tmp.
import re, subprocess, sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])


def show(path):
    return subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"], capture_output=True, encoding="utf-8", check=True).stdout


ledger = show("docs/AMC-AUTO-DEV-LEDGER.md")
i = ledger.index("### AD-59 · ")
j = ledger.find("\n### ", i + 1)
sheet = ledger[i:j if j > 0 else len(ledger)]
(out / "r122-sheet.md").write_text(sheet, encoding="utf-8", newline="\n")
archive = show("docs/AMC-AUTO-DEV-ARCHIVE.md")
rows = [r for r in archive.split("\n") if "AD-59" in r and (r.startswith("| 15/12/2026 |") or r.startswith("| 16/12/2026 |"))]
(out / "r122-design-rows.txt").write_text("\n\n".join(rows) + "\n", encoding="utf-8", newline="\n")
print("sheet chars", len(sheet), "lines", sheet.count("\n"), "| design rows", len(rows), [len(r) for r in rows])
