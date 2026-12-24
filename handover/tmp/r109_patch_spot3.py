"""Run 109: let the spot check write its result under another name (a seeded clone must not overwrite the real result).
Usage: r109_patch_spot3.py <spot check script>"""
import py_compile
import sys
from pathlib import Path

script = Path(sys.argv[1])
text = script.read_text(encoding="utf-8")
BS = chr(92)  # one backslash
EDITS = [
    ('(E / f"spotcheck-{RUN}.txt").write_text(out, encoding="utf-8", newline="' + BS + 'n")', '(E / OUT_NAME).write_text(out, encoding="utf-8", newline="' + BS + 'n")'),
    ('ok, bad = [], []\n', 'ok, bad = [], []\nOUT_NAME = sys.argv[3] if len(sys.argv) > 3 else f"spotcheck-{RUN}.txt"  # a seeded clone writes under another name\n'),
    ('Usage: r109_spotcheck.py <repo> <W>"""', 'Usage: r109_spotcheck.py <repo> <W> [<name of the result file in the evidence folder>]"""'),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
script.write_text(text, encoding="utf-8", newline="")
py_compile.compile(str(script), doraise=True)
print("patched", len(EDITS), "places; COMPILED")
