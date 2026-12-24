"""Run 73, read-only: the ledger rows the closing of the stage will edit besides the ones already dumped — every row that says how
long the full PostgreSQL suite takes, the section-11 row that carries its last measurement, the rows of section 12, the sheet of
AD-19 (field lengths) and the order of the blocks at the head of archive part A. Read from the real files, wrapped at 900.
Usage: r73_rows2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def wrap(line):
    return [line[k:k + 900] for k in range(0, len(line), 900)]


ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
head = next(n for n, line in enumerate(ledger) if line.startswith("## 12."))
for n, line in enumerate(ledger, start=1):
    if "khoảng 43 phút" in line or "Bộ PostgreSQL đầy đủ chạy lại ở lượt" in line or n > head:
        out_lines += [f"----- ledger line {n} | {len(line)} chars"] + wrap(line if n <= head else line[:700])
h = next(n for n, line in enumerate(ledger) if line.startswith("### AD-19 "))
e = next(n for n in range(h + 1, len(ledger)) if ledger[n].startswith("## "))
out_lines.append(f"##### SHEET AD-19: ledger lines {h + 1} to {e} ({e - h} lines)")
for n in range(h, e):
    if ledger[n].startswith("| "):
        out_lines.append(f"field {ledger[n].split('|')[1].strip()} | {len(ledger[n])} chars")
out_lines.append(f"line before the sheet: {ledger[h - 1][:60]!r} | line after the sheet: {ledger[e][:40]!r} | last sheet line: {ledger[e - 1][:30]!r}")
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out_lines.append("##### ARCHIVE lines 14 to 20 and the line before review 8 (first 110 chars)")
for n in list(range(13, 20)) + [40, 41, 42]:
    out_lines.append(f"{n + 1}: {archive[n][:110]!r}")
d = next(n for n, line in enumerate(archive) if line.startswith("## D. Số đo nền"))
out_lines.append("##### ARCHIVE part D head")
for n in range(d, d + 8):
    out_lines.append(f"{n + 1}: {archive[n][:200]!r}")
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
