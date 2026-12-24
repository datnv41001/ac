"""Run 127 (main session): does line 80 of tmp/r127.py (the return of verdict_of) run as written? Prints the line by repr, then executes
the same statement shape with the global `name` the module leaves behind (the loop of the three runtime checks) and with a sample
verdict line. Read-only on r127.py."""
import re
import sys
from pathlib import Path

src = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
print("line 80 repr:", repr(src[79]))
print("lines 71-81:")
for i in range(70, 81):
    print(f"{i + 1:3d} {src[i]}")
names = [(i + 1, line.strip()[:90]) for i, line in enumerate(src) if re.search(r"\bname\b", line)]
print("every line holding the word `name`:")
for i, line in names:
    print(f"{i:3d} {line}")
# execute the statement shape exactly as written, with `name` = the string the module's loop leaves behind
name = "committed"
line = "1 failed in 11.50s"


def take(pattern):
    found = re.search(pattern, line)
    return found.group(1) if found else None


class C:
    def fact(self, **kw):
        return kw


c = C()
try:
    out = eval("c.fact(**{name: (take(r'(\\d+) failed'), take(r'(\\d+) passed'), take(r'(\\d+) skipped'), take(r'(\\d+) errors?'), take(r'in ([\\d.]+)s'))[name]})")
    print("RAN:", out)
except Exception as error:
    print("RAISES:", type(error).__name__, error)
