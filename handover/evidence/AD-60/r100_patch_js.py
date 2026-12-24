"""Run 100: a button inside a closed disclosure keeps a layout parent in Chromium, so «shown» must ask for a closed ancestor
disclosure instead of offsetParent (the focus after an edit save went to a hidden button and landed nowhere).
Usage: r100_patch_js.py <influence-desk.js>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
raw = p.read_bytes()
assert b"\r" not in raw
s = raw.decode("utf-8")
old = "const shown=b=>!b.disabled && b.offsetParent!==null;"
new = "const shown=b=>!b.disabled && !b.closest('details:not([open])');"
assert s.count(old) == 1, s.count(old)
p.write_bytes(s.replace(old, new).encode("utf-8"))
print("patched shown()")
