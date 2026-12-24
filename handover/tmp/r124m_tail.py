"""Print characters [from:to] of one line of a UTF-8 file (never `cut -c`, which splits Vietnamese).
Usage: r124m_tail.py <file> <line> <from> <to>   (negative <from> counts from the end of the line)"""
import sys

line = open(sys.argv[1], encoding="utf-8").read().split("\n")[int(sys.argv[2]) - 1].rstrip("\r")
a, b = int(sys.argv[3]), int(sys.argv[4])
print(f"line {sys.argv[2]} chars {len(line)} | [{a}:{b}]")
print(line[a:b])
