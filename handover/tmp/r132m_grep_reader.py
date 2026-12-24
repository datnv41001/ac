import re, sys
from pathlib import Path
T = Path(sys.argv[1])
pats = ["yêu cầu dừng", "không có chỗ nào cần sửa", "không có báo cáo mới", "No owner request", "trọn sổ", "bản đọc"]
for p in sorted(T.glob("r132*")):
    if p.suffix not in (".py", ".sh") or "rec" in p.name or "red" in p.name or "debug" in p.name:
        continue
    for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
        hits = [x for x in pats if x in line]
        if hits:
            print(f"{p.name}:{n}: [{', '.join(hits)}] {line.strip()[:230]}")
