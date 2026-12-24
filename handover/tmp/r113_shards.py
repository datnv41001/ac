"""Run 113: split the pytest-able browser journey files into balanced shards.

usage: r113_shards.py <repo tests dir> <out dir> <shard count> <excluded names file>
Writes <out dir>/r113-shard-<n>.txt (one repo-relative file per line) and prints the balance.
The eight files that need a running server (they read AMC_BROWSER_TEST_URL at import) are listed in the excluded file.
"""
import os
import re
import sys

tests, out, count = sys.argv[1], sys.argv[2], int(sys.argv[3])
excluded = {line.strip() for line in open(sys.argv[4], encoding="utf-8") if line.strip()}
files = sorted(f for f in os.listdir(tests) if f.startswith("browser_") and f.endswith(".py"))
assert set(excluded) <= set(files), sorted(set(excluded) - set(files))
runnable = [f for f in files if f not in excluded]
print(f"browser files {len(files)}; excluded (need a running server) {len(excluded)}; runnable {len(runnable)}")
counts = {}
for name in runnable:
    text = open(os.path.join(tests, name), encoding="utf-8").read()
    functions = len(re.findall(r"^def test_", text, re.M))
    # a parametrize line over one function multiplies its variants; count the literal tuples when the list is on one line
    extra = 0
    for block in re.findall(r"@pytest\.mark\.parametrize\((.*?)\)\ndef test_", text, re.S):
        cases = re.search(r"\[((?:.|\n)*?)\]\s*,\s*(?:ids=|scope=)", block)
        if cases:
            extra += max(0, cases.group(1).count("(") - 1)
    counts[name] = functions + extra
order = sorted(runnable, key=lambda n: (-counts[n], n))
shards = [[] for _ in range(count)]
totals = [0] * count
for name in order:
    i = totals.index(min(totals))
    shards[i].append(name)
    totals[i] += counts[name]
for i, shard in enumerate(shards, 1):
    with open(os.path.join(out, f"r113-shard-{i}.txt"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("".join(f"tests/{name}\n" for name in sorted(shard)))
    print(f"shard {i}: files {len(shard)}, tests about {totals[i - 1]}")
print("sum of counts", sum(counts.values()))
