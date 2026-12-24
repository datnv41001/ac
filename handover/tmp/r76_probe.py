"""Run 76, read-only: print the anchors the closing script relies on, from the real files.
Usage: r76_probe.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
lines = []
MODEL = "`$W/tmp/r75.py` cho lượt đóng hạng mục tài liệu (phiếu sang lưu trữ phần E),"


def show(label, text, width=700):
    lines.append(f"{label} | {len(text)} chars | {text[:width]}")


s11 = next(n for n, line in enumerate(L) if line.startswith("## 11."))
end11 = next(n for n in range(s11 + 1, len(L)) if L[n].startswith("## "))
lines.append(f"##### ledger section 11: lines {s11 + 1} to {end11} ({end11 - s11} lines)")
for n in range(s11, end11):
    if L[n].startswith("|"):
        show(f"11 line {n + 1}", L[n], 420)
lines.append("##### occurrences of the model list sentence")
for name, rows in (("ledger", L), ("archive", A)):
    for n, line in enumerate(rows):
        if line.count(MODEL):
            show(f"{name} line {n + 1} x{line.count(MODEL)}", line[line.index(MODEL) - 60: line.index(MODEL) + 700], 800)
k = next(n for n, line in enumerate(L) if line.startswith("**Checkpoint cho lượt kế"))
show(f"checkpoint line {k + 1} ({len(L[k])} chars)", L[k], 6000)
for n, line in enumerate(L):
    if line.startswith(("| Việc kế |", "| Kế tiếp |", "| Hạng mục đang làm |", "| AD-56 |", "| Lịch |", "| Lượt trước |", "| Hạng mục của vòng tự động |")):
        show(f"ledger line {n + 1} ({len(line)} chars)", line, 5000)
s8 = next(n for n, line in enumerate(L) if line.startswith("## 8."))
s9 = next(n for n, line in enumerate(L) if line.startswith("## 9."))
lines.append(f"##### section 8: lines {s8 + 1} to {s9 + 1}")
for n in range(s8, s9 + 1):
    show(f"8 line {n + 1}", L[n], 300)
Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines ->", Path(out).name)
