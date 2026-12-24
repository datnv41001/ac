# r121m_viewdiff.py — run 121: compare two changed-passages views (rehearsal 5 against rehearsal 7) line by line after
# normalising the values that change with every rehearsal (short hashes, times of the day, seconds); prints only the lines
# that differ (new in the second view, then gone from the first). Reading aid only.
# Usage: r121m_viewdiff.py <view A (first run)> <view B (second run)> <out>
import re
import sys
from pathlib import Path

NORM = [(re.compile(r"`?[0-9a-f]{7}`?"), "<H>"), (re.compile(r"\b\d\d:\d\d(?::\d\d)?\b"), "<T>"), (re.compile(r"\b\d{1,3}[.,]\d\d s"), "<S>"),
        (re.compile(r"\b\d{1,3}[.,]\d{2}\b"), "<S>"), (re.compile(r"\d{4,} token"), "<N> token")]


def norm(line):
    for rx, rep in NORM:
        line = rx.sub(rep, line)
    return line


a = [norm(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
b = [norm(l) for l in Path(sys.argv[2]).read_text(encoding="utf-8").splitlines() if l.strip()]
sa, sb = set(a), set(b)
raw_b = [l for l in Path(sys.argv[2]).read_text(encoding="utf-8").splitlines() if l.strip()]
raw_a = [l for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
with open(sys.argv[3], "w", encoding="utf-8", newline="\n") as h:
    h.write(f"view A lines {len(a)}, view B lines {len(b)}; lines of B not in A: {sum(1 for l in b if l not in sa)}; of A not in B: {sum(1 for l in a if l not in sb)}\n")
    h.write("\n===== NEW OR CHANGED IN VIEW B (second rehearsal) =====\n")
    for raw, n in zip(raw_b, b):
        if n not in sa:
            h.write(raw + "\n")
    h.write("\n===== ONLY IN VIEW A (first rehearsal) =====\n")
    for raw, n in zip(raw_a, a):
        if n not in sb:
            h.write(raw + "\n")
print("written", sys.argv[3], Path(sys.argv[3]).stat().st_size)
