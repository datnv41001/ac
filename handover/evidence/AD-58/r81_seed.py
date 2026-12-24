"""Run 81: seed three errors into a copy of the preview to prove that r81_check.py catches them (a check is proven by what it refuses).
Usage: r81_seed.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
text = (W / "tmp" / "r81_preview.txt").read_text(encoding="utf-8")
lines = text.split("\n")
seeded = []
count = 0
for line in lines:
    if line.startswith("| Kiểm thử |") and "Mặc định 1153 phép thử trên SQLite: 720 đạt, 433 bỏ qua" in line:
        line = line.replace("Mặc định 1153 phép thử trên SQLite: 720 đạt, 433 bỏ qua", "Mặc định 1153 phép thử trên SQLite: 719 đạt, 433 bỏ qua", 1)
        count += 1
    elif line.startswith("| 2026-12-14, ") and "lượt thứ tám liên tiếp" in line:
        line = line.replace("lượt thứ tám liên tiếp", "lượt thứ bảy liên tiếp", 1)
        count += 1
    elif line.startswith("**Checkpoint cho lượt kế") and "trong khi cả tám lượt vẫn được kích hoạt" in line:
        line = line.replace("trong khi cả tám lượt vẫn được kích hoạt", "trong khi cả bảy lượt vẫn được kích hoạt", 1)
        count += 1
    seeded.append(line)
assert count == 3, count
(W / "tmp" / "r81_preview_seeded.txt").write_text("\n".join(seeded), encoding="utf-8")
print("seeded errors:", count)
