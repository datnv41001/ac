"""Run 109: patch the spot check where its own expectations were wrong, second pass (each replacement must hit exactly once).
Usage: r109_patch_spot2.py <spot check script>"""
import py_compile
import sys
from pathlib import Path

script = Path(sys.argv[1])
text = script.read_text(encoding="utf-8")
EDITS = [
    # the fingerprint table has five columns: its separator holds five groups (six were typed)
    ('      head_arc[fi - 1] == "|---|---|---|---|---|---|" and head_arc[fi - 2].startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |")',
     '      head_arc[fi - 1] == "|---|---|---|---|---|" and head_arc[fi - 2].startswith("| Lần | Commit | Interpreter | Fingerprint | Lý do |")'),
    # a measure row is under the measure table when the nearest two-column separator above it is followed by table rows only,
    # and a header of two columns sits above that separator
    ('head_arc[mi - 1] == "|---|---|" or (head_arc[mi - 1].startswith("| ") and head_arc[mi - 2] == "|---|---|"), repr(head_arc[mi - 1][:40]) + " | " + repr(head_arc[mi - 2][:40]))',
     'all(head_arc[j].startswith("| ") for j in range(NEAREST[mi] + 1, mi)) and head_arc[NEAREST[mi] - 1].count("|") == 3 and head_arc[NEAREST[mi] - 1].endswith("|"),\n      (NEAREST[mi], head_arc[NEAREST[mi]][:12], head_arc[NEAREST[mi] - 1][:40], [head_arc[j][:14] for j in range(NEAREST[mi] + 1, mi)]))'),
    ('for m in measures:\n    mi = head_arc.index(m)\n', 'SEPS = [i for i, r in enumerate(head_arc) if r == "|---|---|"]\nNEAREST = {i: max(s for s in SEPS if s < i) for i in range(len(head_arc)) if any(s < i for s in SEPS)}\nfor m in measures:\n    mi = head_arc.index(m)\n'),
    # the number of the new lesson is «157. »: five characters, the space included
    ('num(head_les)[-1][:4] == f"{len(num(head_les))}. "', 'num(head_les)[-1][:5] == f"{len(num(head_les))}. "'),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
script.write_text(text, encoding="utf-8", newline="")
py_compile.compile(str(script), doraise=True)
print("patched", len(EDITS), "places; COMPILED")
