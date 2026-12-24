"""Run 76: fourth patch, on the spot check only — the three source rows are newest on top (the order of the calls reversed), and the
shape check prints the count of unterminated rows twice per file (HEAD and now).
Usage: r76_patch4.py <r76_spotcheck.py>"""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
KEYS = re.compile(r'skeys = \("([^"]+)", "([^"]+)", "([^"]+)"\)')
found = KEYS.findall(text)
assert len(found) == 1, found
text = KEYS.sub(lambda m: f'skeys = ("{m.group(3)}", "{m.group(2)}", "{m.group(1)}")', text)
OLD = "shape.count(\"unterminated': 0\") == 3"
NEW = "shape.count(\"unterminated': 0\") == 6"
assert text.count(OLD) == 1, text.count(OLD)
text = text.replace(OLD, NEW)
path.write_text(text, encoding="utf-8")
print("patched", path.name, "2 edits")
