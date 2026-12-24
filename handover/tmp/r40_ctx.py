import sys
text = open(sys.argv[1], encoding="utf-8").read()
for needle in sys.argv[2:]:
    start = 0
    while (i := text.find(needle, start)) >= 0:
        print(repr(text[max(0, i-90):i+len(needle)+60]))
        start = i + len(needle)
    print("---", text.count(needle), needle)
