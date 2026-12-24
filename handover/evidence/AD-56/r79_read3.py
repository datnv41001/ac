"""Run 79: where the ledger and the archive speak of the threat model, the matrix and the new matrix row (context of each match),
to follow the written plan for row 5 and to see which places go stale when AD-56 closes.
Usage: r79_read3.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []
NEEDLES = ["THREAT-MODEL", "NEGATIVE-TEST-MATRIX", "dòng mới", "r60_matrix", "bảng các dòng bắt buộc"]


def file_rows(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"):
    rows = file_rows(repo / name)
    for needle in NEEDLES:
        hits = 0
        for n, row in enumerate(rows, 1):
            for m in re.finditer(re.escape(needle), row):
                hits += 1
                if hits <= 8:
                    lines.append(f"===== {name} line {n} / «{needle}» / match {hits}")
                    lines.append(row[max(0, m.start() - 300):m.end() + 500])
        lines.append(f"===== {name}: «{needle}» occurs in {hits} places")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written")
