"""Eighth proofreading pass of r63.py: the default suite hands its seconds over as a string, as in r60.py.
Usage: r63_fix8.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
SWAPS = [
    ('''    return f"{value:.2f}".replace(".", ",")\n''', '''    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")\n'''),
]
for old, new in SWAPS:
    assert text.count(old) == 1, (text.count(old), old)
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("applied", len(SWAPS))
