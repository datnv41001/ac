"""Prints only what changed in each ledger line of a closing preview: the new segment with context on both sides."""
import sys
preview, repo = sys.argv[1], sys.argv[2]
old_rows = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
def prefix_of(line):
    return line[:2] if not line.startswith("|") else "|".join(line.split("|")[:2]) + "|"
old = {}
for row in old_rows:
    old.setdefault(prefix_of(row), []).append(row)
section = None
for line in open(preview, encoding="utf-8").read().split("\n"):
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        section = line
        continue
    if not line.strip():
        continue
    if section == "LEDGER" and prefix_of(line) in old:
        before = old[prefix_of(line)][0]
        if line == before:
            continue
        a = 0
        while a < min(len(line), len(before)) and line[a] == before[a]:
            a += 1
        b = 0
        while b < min(len(line), len(before)) - a and line[-1 - b] == before[-1 - b]:
            b += 1
        start = max(0, a - 70)
        stop = min(len(line), len(line) - b + 50)
        print(f"== LEDGER {prefix_of(line)[:30]} | old segment: {before[max(0, a - 5):len(before) - b][:160]!r}")
        print("   new:", line[start:stop])
    else:
        print(f"== {section} (whole) {prefix_of(line)[:30]}")
        print("   ", line[:1500])
