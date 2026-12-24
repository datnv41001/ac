import sys
from pathlib import Path
rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
row = next(r for r in rows if r.startswith("**M2"))
print([hex(ord(ch)) for ch in row[:8]], row.count("AD-36 đóng ở lượt 00:10 ngày 12/12/2026"))
print("rows starting **M2:", sum(1 for r in rows if r.startswith("**M2")))
