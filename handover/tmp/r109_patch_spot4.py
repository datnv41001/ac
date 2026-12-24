"""Run 109: the spot check compares the records commit with the commit before it; a seeded clone names that earlier commit in a
fourth argument (its own HEAD~1 already holds the new records). Each replacement must hit exactly once.
Usage: r109_patch_spot4.py <spot check script>"""
import py_compile
import sys
from pathlib import Path

script = Path(sys.argv[1])
text = script.read_text(encoding="utf-8")
EDITS = [
    ('head_led, prev_led = rows(git("show", f"HEAD:{LED}")), rows(git("show", f"HEAD~1:{LED}"))',
     'PREV_COMMIT = sys.argv[4] if len(sys.argv) > 4 else "HEAD~1"  # a seeded clone passes the commit before the records commit\n'
     'head_led, prev_led = rows(git("show", f"HEAD:{LED}")), rows(git("show", f"{PREV_COMMIT}:{LED}"))'),
    ('head_arc, prev_arc = rows(git("show", f"HEAD:{ARC}")), rows(git("show", f"HEAD~1:{ARC}"))', 'head_arc, prev_arc = rows(git("show", f"HEAD:{ARC}")), rows(git("show", f"{PREV_COMMIT}:{ARC}"))'),
    ('head_les, prev_les = rows(git("show", f"HEAD:{LES}")), rows(git("show", f"HEAD~1:{LES}"))', 'head_les, prev_les = rows(git("show", f"HEAD:{LES}")), rows(git("show", f"{PREV_COMMIT}:{LES}"))'),
    ('Usage: r109_spotcheck.py <repo> <W> [<name of the result file in the evidence folder>]"""',
     'Usage: r109_spotcheck.py <repo> <W> [<name of the result file in the evidence folder> [<commit holding the records before this run>]]"""'),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
script.write_text(text, encoding="utf-8", newline="")
py_compile.compile(str(script), doraise=True)
print("patched", len(EDITS), "places; COMPILED")
