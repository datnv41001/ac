import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
for n, line in enumerate(lines, 1):
    if line.startswith(("| AD-54 |", "| Trên máy có đồng hồ", "| Hạng mục của vòng tự động |")):
        print(n, line[:700]); print()
    if line.startswith("| 2026-12-12, 01:"):
        i = line.index("Bộ mặc định lần một")
        print(n, "…journal:", line[i:i + 330]); print()
    if line.startswith("| Sàn test |"):
        i = line.index("Lần một của cùng cây") if "Lần một của cùng cây" in line else line.index("Mặc định (SQLite): ")
        print(n, "…sàn:", line[i:i + 520]); print()
print([l[:60] for l in lines if l.startswith("| 12/12/2026 |")])
