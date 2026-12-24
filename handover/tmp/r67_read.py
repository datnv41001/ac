"""Run 67, read-only: the rows of the ledger that order this run's work, printed from the real file into a UTF-8 file:
the stage paragraph of section 9 (six criteria for the four sandbox modules), the sheet of AD-07, the rows of section 0 that
name the next run, and the newest row of the archive journal.
Usage: r67_read.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
lines = []
for n, line in enumerate(ledger, start=1):
    if "Module ở giai đoạn" in line or line.startswith("**Module ở giai đoạn") or "sáu tiêu chí" in line.lower() and line.startswith(("**", "Module", "Giai đoạn")):
        lines.append(f"L{n}: {line}")
lines.append("")
lines.append("=== section 9 headings and paragraphs mentioning the stage")
sec9 = next(n for n, line in enumerate(ledger) if line.startswith("## 9."))
sec10 = next(n for n, line in enumerate(ledger) if line.startswith("## 10."))
for n in range(sec9, sec10):
    if ledger[n].strip():
        lines.append(f"L{n + 1}: {ledger[n][:2600]}")
h = next(n for n, line in enumerate(ledger) if line.startswith("### AD-07 ·"))
e = next(n for n in range(h + 1, len(ledger)) if ledger[n].startswith(("### ", "## ")))
lines.append("")
lines.append("=== sheet of AD-07")
lines += [f"L{n + 1}: {ledger[n]}" for n in range(h, e)]
lines.append("")
lines.append("=== newest archive journal row")
lines.append(next(line for line in archive if line.startswith("| 2026-12-13, 08:35 đến ")))
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written")
