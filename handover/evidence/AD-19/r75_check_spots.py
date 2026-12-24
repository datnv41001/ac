"""Run 75, read-only: after the last dry run, the spots changed after the first full read of the preview (field 5 and field 10 of the
sheet, the seconds of the default suite) and a scan for leftovers. Usage: r75_check_spots.py <preview>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
lines = [line for line in text.split("\n") if line]
for key in ("Lúc đóng (lượt", "(3) mọi phép thử", "512,15", "(0 s)", "25 phép thử", "24 phép thử"):
    hits = [line for line in lines if key in line]
    print(key, "->", len(hits))
    for line in hits[:2]:
        k = line.find(key)
        print("   …", line[max(0, k - 90):k + 230])
print("leftovers:", {mark: text.count(mark) for mark in ("<re.", "{'", "{'", "  ", "(0 s)")})
print(text.split("\n")[0])
