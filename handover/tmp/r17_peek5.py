import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
def show(start, size):
    line = next(x for x in lines if x.startswith(start))
    print("--", line[:size] if size < 400 else line[:200] + " … " + line[-330:])
show("| Milestone |", 420); show("| Lượt trước |", 900); show("| AD-36 | 4", 400); show("| 14. Required evidence |", 520)
line = next(x for x in lines if x.startswith("| Sàn test |")); i = line.index("từ đó đến"); print("-- Sàn:", line[i - 60:i + 80])
show("Phạm vi: tám lượt", 330); show("8. **Đơn giản hóa", 700)
line = next(x for x in lines if x.startswith("| 2026-12-11, 23:19")); i = line.index("(8 script"); print("-- journal:", line[i - 30:i + 60])
