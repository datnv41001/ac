"""Run 74, read-only: the exact characters around the stray quote in field 10 of the sheet of AD-19, and the section 9 rows that name AD-56.
Usage: r74_probe3.py <repo>"""
import sys
from pathlib import Path

L = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
s = next(n for n, line in enumerate(L) if line.startswith("### AD-19 "))
row = next(line for line in L[s:s + 40] if line.startswith("| 10. Acceptance criteria |"))
tail = row[-430:]
print(len(row), ascii(tail))
s9 = next(n for n, line in enumerate(L) if line.startswith("## 9."))
s10 = next(n for n, line in enumerate(L) if line.startswith("## 10."))
for n in range(s9, s10):
    if "AD-56" in L[n]:
        k = L[n].find("AD-56")
        print("section 9 line", n + 1, ascii(L[n][:90]), "...", ascii(L[n][max(0, k - 160):k + 200]))
