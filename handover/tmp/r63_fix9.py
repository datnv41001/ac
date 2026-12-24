"""Ninth proofreading pass of r63.py, after reading the whole dry-run preview: the lint passed while the preview held two backticks
around a commit, a space before a semicolon on the AD-06 row (c.tail keeps the cell separator) and an awkward phrase.
Usage: r63_fix9.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
SWAPS = [
    ("(`{BRIEF_COMMIT}``)", "(`{BRIEF_COMMIT}``)"),
    ('''c.tail("| AD-06 |", "| IN_PROGRESS",''', '''c.swap("| AD-06 |", "| IN_PROGRESS",'''),
    ("(sự thật đóng sổ, bản trích log, các công cụ của lượt)", "(số liệu chốt sổ, bản trích log, các công cụ của lượt)"),
]
for old, new in SWAPS:
    assert text.count(old) == 1, (text.count(old), old)
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("applied", len(SWAPS))
