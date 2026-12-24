import sys
rows = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
for number, row in enumerate(rows, 1):
    if row[:3] in ("70.", "71.", "72.", "73.", "74.", "75.", "76.", "77."):
        print(number, row[:12], "| previous line blank:", rows[number - 2].strip() == "", "| ends with newline:", row.endswith("\n"))
print("last line:", repr(rows[-1][:20]), "| total lines", len(rows))
