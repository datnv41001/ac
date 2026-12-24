"""Run 113: print context windows around a regex in text files (usage: r113_find.py <width> <regex> <file>...)."""
import re
import sys

width, pattern, files = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
rx = re.compile(pattern, re.M)
for name in files:
    text = open(name, encoding="utf-8").read().replace("\r\n", "\n")
    hits = [m for m in rx.finditer(text)]
    print(f"== {name}: {len(hits)} hits")
    for m in hits:
        a, b = max(0, m.start() - width), min(len(text), m.end() + width)
        print(f"-- at {m.start()}: …{text[a:b]}…")
