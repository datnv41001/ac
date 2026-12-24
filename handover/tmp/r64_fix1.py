"""Repair the section 12 block and one count written in words (r64 closing script)."""
import sys
from pathlib import Path
path = Path(sys.argv[1]); text = path.read_bytes().decode("utf-8")
broken = "cây `{old.group(3)`;"
assert text.count(broken) == 1, text.count(broken)
text = text.replace(broken, "c\u00e2y `{old.group(3)}`;")
second = "f\"M\u1eb7c \u0111\u1ecbnh {N['collected']} ph\u00e9p th\u1eed tr\u00ean SQLite: {N['passed']} \u0111\u1ea1t, {N['skipped']} b\u1ecf qua, 0 l\u1ed7i, 0 xfail, {N['subtests']} subtest \u0111\u1ea1t (l\u01b0\u1ee3t {AT} ng\u00e0y {DAY['day']}, c\u00e2y `{CODE}`;\")\n"
assert text.count(second) == 1, text.count(second)
tail = "c.tail(\"| K\u1ec7 ti\u1ebfp |\", \"th\u00eam AD-57\", f\"th\u00eam AD-57; L\u01b0\u1ee3t {N['run']} ({AT}): giao di\u1ec7n c\u1ee7a module h\u1ed7 tr\u1ee3 v\u1edbi h\u00e0nh tr\u00ecnh Chromium, ph\u00e9p th\u1eed c\u1ed5ng kh\u1edfi \u0111\u1ed9ng v\u00e0 hai d\u00f2ng t\u00e0i li\u1ec7u SAA-09 (`{CODE}`)\")\n"
text = text.replace(second, second + tail)
stages = "\u1edf {len(V['stages'])} giai \u0111o\u1ea1n, ba \u0111\u1ed9 r\u1ed9ng"
assert text.count(stages) == 1, text.count(stages)
text = text.replace(stages, "\u1edf ba giai \u0111o\u1ea1n, ba \u0111\u1ed9 r\u1ed9ng")
path.write_bytes(text.encode("utf-8")); print("repaired")
