"""Run 74, read-only: the four spots corrected after the first full read of the preview (hours with a comma, the test cell of the journal
row, the order of the two decisions, the tail of the «Kiểm thử» head) and a scan for leftovers (braces, a match object, double spaces).
Usage: r74_check_spots.py <out>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
lines = text.split("\n")
for key in ("2. **Thời gian.**", "| Kiểm thử |", "| 13/12/2026 |", "| 2026-12-13, 21:05 đến"):
    hits = [line for line in lines if key in line]
    print(key, "->", len(hits))
for line in lines:
    if line.startswith(("2. **Thời gian", "| Kiểm thử |", "| 13/12/2026 |")):
        print("   ", line[:300])
    if line.startswith("| 2026-12-13, 21:05 đến"):
        k = line.find("chạy riêng với")
        print("   JOURNAL TEST CELL …", line[k - 160:k + 130])
print("leftovers:", {mark: text.count(mark) for mark in ("<re.", "{", "}", "  ", "T-0" + "1`»")})
