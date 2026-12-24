import re, sys
rows = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
row = next(r for r in rows if r.startswith("| Lịch |"))
start = row.index("Bốn mươi")
print(repr(row[start:start + 230]))
for pattern in (r"Bốn mươi mốt lượt", r"lần rà 32 gần nhất ở đầu lượt \d\d:\d\d ngày 12/12/2026", r"tính đến lượt này;.*?lần rà 32"):
    print(bool(re.search(pattern, row)), "|", pattern)
