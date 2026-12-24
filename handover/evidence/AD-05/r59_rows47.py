"""Read-only: what the matrix and the blocker row say about rows 4 and 7 (UTF-8 file for the Read tool).
Usage: r59_rows47.py <matrix> <ledger> <out>"""
import re
import sys
from pathlib import Path

matrix = Path(sys.argv[1]).read_bytes().decode("utf-8").split("\r\n")
ledger = Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out = []
out.append("### nine missing rows")
for number, line in enumerate(matrix[:40], 1):
    if re.match(r"^\d+\. ", line):
        out.append(f"{number}: {line[:400]}")
out.append("### table rows whose row number is 4 or 7")
for number, line in enumerate(matrix, 1):
    cells = line.split("|")
    if len(cells) > 4 and cells[1].strip().isdigit() and cells[3].strip() in ("4", "7"):
        out.append(f"{number}: {line[:900]}")
out.append("### paragraphs mentioning dòng 4 or dòng 7 (matrix)")
for number, line in enumerate(matrix, 1):
    if line and not line.startswith("|") and re.search(r"[Dd]òng 4|[Dd]òng 7", line):
        for m in re.finditer(r"[^.]*(?:[Dd]òng 4|[Dd]òng 7)[^.]*\.", line):
            out.append(f"{number}: {m.group(0).strip()[:500]}")
out.append("### blocker row: sentences mentioning dòng 4 or dòng 7 (ledger)")
for line in ledger:
    if line.startswith("| Chín dòng thiếu của ma trận") or line.startswith("### AD-05 · "):
        for m in re.finditer(r"[^.]*(?:[Dd]òng 4|[Dd]òng 7)[^.]*\.", line):
            out.append(f"[{line[:28]}] {m.group(0).strip()[:500]}")
out.append("### evidence files about workforce / rows 4 and 7")
for path in sorted(Path(sys.argv[3]).iterdir()):
    if re.search(r"workforce|row-?[47]|row4|row7", path.name, re.I):
        out.append(path.name)
Path(sys.argv[4]).write_text("\n".join(out), encoding="utf-8")
print("lines", len(out))
