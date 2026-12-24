"""Run 74, read-only: the tail of archive part G (the newest proposal, as the model for a new one), the section-11 table head and
its last three rows, the section-10 table head and its last three rows, and the rows of section 0 the closing script edits.
Wrapped at 900.
Usage: r74_rows2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def wrap(label, line, width=900):
    return [f"{label} | {len(line)} chars"] + [line[k:k + width] for k in range(0, len(line), width)]


A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
g = next(n for n, line in enumerate(A) if line.startswith("## G."))
out_lines.append(f"##### ARCHIVE part G from line {g + 1} to the end ({len(A)} lines)")
for n in range(g, len(A)):
    if A[n].strip():
        out_lines += wrap(f"archive line {n + 1}", A[n])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
s10 = next(n for n, line in enumerate(L) if line.startswith("## 10."))
s11 = next(n for n, line in enumerate(L) if line.startswith("## 11."))
s12 = next(n for n, line in enumerate(L) if line.startswith("## 12."))
out_lines.append(f"##### SECTION 10 lines {s10 + 1} to {s11}: head and last rows")
for n in list(range(s10, min(s10 + 9, s11))) + list(range(max(s10, s11 - 4), s11)):
    if L[n].strip():
        out_lines += wrap(f"ledger line {n + 1}", L[n])
out_lines.append(f"##### SECTION 11 lines {s11 + 1} to {s12}: head and last rows")
for n in list(range(s11, min(s11 + 10, s12))) + list(range(max(s11, s12 - 4), s12)):
    if L[n].strip():
        out_lines += wrap(f"ledger line {n + 1}", L[n])
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
