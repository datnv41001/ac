import re, sys
norm = lambda path: [re.sub(r"\d\d:\d\d", "HH:MM", line) for line in open(path, encoding="utf-8").read().split("\n")]
a, b = norm(sys.argv[1]), norm(sys.argv[2])
diff = [(x, y) for x, y in zip(a, b) if x != y]
print("lines", len(a), len(b), "differing", len(diff))
for x, y in diff:
    i = next(n for n, (p, q) in enumerate(zip(x, y)) if p != q) if x != y and len(x) == len(y) else 0
    print("  first:", x[max(0, i - 60):i + 140]); print("  now  :", y[max(0, i - 60):i + 140])
