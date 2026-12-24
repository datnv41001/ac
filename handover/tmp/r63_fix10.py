"""Tenth proofreading pass of r63.py, from the exact characters of the file: the commit in the «Lượt trước» row keeps one backtick
on each side, and the swap on the AD-06 row takes the cell separator with its space so that no space is left before the semicolon.
Usage: r63_fix10.py <path of r63.py>"""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
found = re.findall(r".{12}\{BRIEF_COMMIT\}.{6}", text)
print("commit sites:", found)
OLD_COMMIT = [piece for piece in found if "``" in piece]
assert len(OLD_COMMIT) == 1, found
piece = OLD_COMMIT[0]
start = text.index(piece)
text = text[:start] + piece.replace("``", "`") + text[start + len(piece):]
OLD = '''c.swap("| AD-06 |", "| IN_PROGRESS",'''
NEW = '''c.swap("| AD-06 |", " | IN_PROGRESS",'''
assert text.count(OLD) == 1, text.count(OLD)
text = text.replace(OLD, NEW)
path.write_text(text, encoding="utf-8", newline="\n")
print("applied 2 | double backticks left in the script:", text.count("``"))
