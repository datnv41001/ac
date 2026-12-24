"""Run 74, read-only: after the second dry run, the spots that changed (proposal G-10, the phrases that named section 10, the third
lesson) and a scan for leftovers. Usage: r74_check_spots2.py <out>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
lines = [line for line in text.split("\n") if line]
for key in ("| G-10 |", "mục 10", "mục 10.", "G-10", "124. "):
    hits = [line for line in lines if key in line]
    print(key, "->", len(hits))
for line in lines:
    if line.startswith(("| G-10 |", "124. ", "10. **Đổi cách làm")):
        print("   ", line[:1700])
for line in lines:
    for needle in ("đề xuất G-10", "dòng mới ở mục 10", "một dòng mới", "dòng mới ở"):
        k = line.find(needle)
        while k >= 0:
            print("   …", line[max(0, k - 110):k + 150])
            k = line.find(needle, k + 1) if needle in ("dòng mới ở mục 10", "một dòng mới") else -1
print("leftovers:", {mark: text.count(mark) for mark in ("<re.", "{", "}", "  ")})
print(text.split("\n")[0])
