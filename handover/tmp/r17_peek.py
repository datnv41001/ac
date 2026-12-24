import sys
rows = open(sys.argv[1], encoding="utf-8", newline="").read().split("\r\n" if "\r\n" in open(sys.argv[1], encoding="utf-8", newline="").read() else "\n")
def show(label, start, count, width):
    i = next(n for n, line in enumerate(rows) if line.startswith(start))
    print("==", label, "line", i + 1)
    for line in rows[i:i + count]:
        print("  ", line[:width])
show("A table", "| Lượt | Hạng mục | Kết quả |", 4, 900)
show("B", "| Ngày | Việc quyết |", 3, 520)
show("C", "| Ngày | Chủ đề |", 3, 420)
show("D tests", "| Bộ test | Kết quả |", 4, 420)
