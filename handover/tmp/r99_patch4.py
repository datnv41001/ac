"""Run 99: the last entry of the model-call list has no trailing pipe, so the count of measured runs was 39 instead of 40.
Usage: r99_patch4.py <r99.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
BS = chr(92)
old = 'MODEL_RUNS = len(re.findall(r"AD-' + BS + 'd+[a-z]{1,2}: ' + BS + 'd+ ' + BS + '|", FACTS))'
new = 'MODEL_RUNS = len(re.findall(r"AD-' + BS + 'd+[a-z]{1,2}: ' + BS + 'd+", FACTS))'
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new), encoding="utf-8")
print("patched:", new)
