import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
for n in (9, 26):
    print(n, "...", lines[n - 1][-700:])
    print()
for i, line in enumerate(lines, 1):
    for w in ("bốn phép", "52 hạng", "AD-51)", "36 OPEN", "Sáu dòng", " suspend"):
        if w in line:
            print("WORD", i, repr(w))
print("total", len(lines))
