"""Print the lines of a file that match any of the given fixed strings, with context.

Usage: show_lines.py <file> <context> <needle> [<needle> ...]
"""
import sys

path, context, needles = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
with open(path, encoding="utf-8", newline="") as handle:
    lines = handle.read().replace("\r\n", "\n").split("\n")
shown = set()
for index, line in enumerate(lines):
    if any(needle in line for needle in needles):
        for offset in range(max(0, index - context), min(len(lines), index + context + 1)):
            shown.add(offset)
previous = -2
for index in sorted(shown):
    if index != previous + 1:
        print("  ...")
    print(f"{index + 1:4d}  {lines[index][:230]}")
    previous = index
