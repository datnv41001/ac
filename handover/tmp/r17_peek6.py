import sys
rows = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
start = next(i for i, line in enumerate(rows) if line.startswith("## 12."))
end = next(i for i in range(start + 1, len(rows)) if rows[i].startswith("## "))
for line in rows[start:end]:
    print(line[:700])
