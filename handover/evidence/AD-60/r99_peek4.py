import re, sys
from pathlib import Path
arc = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").splitlines()
out = []
for r in arc:
    cells = r.split("|")
    if len(cells) > 3 and re.match(r"^\| 2026-12-14, (1[0-8]):[0-9][0-9] ", r):
        for m in re.finditer("lỗi sản phẩm|do sản phẩm|mã còn thiếu|vì phép thử|lỗi phép thử", r):
            out.append(cells[1].strip() + " " + cells[2].strip() + " …" + r[max(0, m.start() - 150):m.end() + 150])
Path(sys.argv[2]).write_text(chr(10).join(out) + chr(10), encoding="utf-8")
print(len(out), "hits")
