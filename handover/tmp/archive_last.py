import sys
rows = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
i = next(n for n, line in enumerate(rows) if line.startswith("| Lượt | Hạng mục | Kết quả |"))
last = max(n for n in range(i, len(rows)) if rows[n].startswith("| 2026-"))
print("journal rows:", last - i - 1, "| latest at line", last + 1)
print(rows[last][:420])
