import sys
from pathlib import Path
rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
for n, row in enumerate(rows):
    if row.startswith("**M2"):
        at = row.find("AD-36` đóng")
        print(n, len(row), "count00:10", row.count("00:10 ngày 12/12/2026"), "|", row[max(0, at - 60):at + 70])
