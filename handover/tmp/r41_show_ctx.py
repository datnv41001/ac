import sys
needle, before, after = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
for name in sys.argv[5:]:
    text = open(name, encoding="utf-8").read()
    start, seen = 0, []
    while True:
        at = text.find(needle, start)
        if at < 0:
            break
        seen.append(text[max(0, at - before):at + len(needle) + after].replace("\n", " // "))
        start = at + len(needle)
    print("==", len(seen), "occurrences in", name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1])
    for item in seen:
        print("  >", item)
