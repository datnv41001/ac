"""Run 113: print UTF-8 safe spans of the ledger around anchors, for crafting exact swap strings.

usage: r113_spans.py <ledger> <out> <label>::<before>::<after>::<anchor> ...
Each span starts `before` characters before the first occurrence of the anchor and ends `after` characters after it.
Prints how often each anchor occurs in the whole text and in which row prefix.
"""
import sys

text = open(sys.argv[1], encoding="utf-8").read().replace("\r\n", "\n")
out = []
for spec in sys.argv[3:]:
    label, before, after, anchor = spec.split("::", 3)
    before, after = int(before), int(after)
    count = text.count(anchor)
    out.append(f"##### {label}: anchor occurs {count} time(s): {anchor[:70]!r}")
    start = 0
    while True:
        i = text.find(anchor, start)
        if i < 0:
            break
        row = text.rfind("\n| ", 0, i)
        prefix = text[row + 1:row + 44].replace("\n", " ") if row >= 0 else "(no table row)"
        a, b = max(0, i - before), min(len(text), i + len(anchor) + after)
        out.append(f"[{prefix}] …{text[a:b]}…")
        start = i + len(anchor)
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print(f"{len(out)} lines written; {sum(len(x) for x in out)} characters")
