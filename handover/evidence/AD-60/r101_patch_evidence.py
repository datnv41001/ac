"""Run 101: one line of the evidence script did not compile (an f-string with many fields that hold quoted subscripts); it is
rewritten by line number as plain concatenation, so no quote sits inside a brace.
Usage: r101_patch_evidence.py <r101_evidence.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
lines = p.read_text(encoding="utf-8").split("\n")
at = [n for n, line in enumerate(lines) if line.startswith('    f"journey: red on the committed page (the panel held the prospects block only)')]
assert len(at) == 1, at
odd = sorted({hex(ord(ch)) for ch in lines[at[0]] if not ch.isascii() or (ord(ch) < 32)})
new = [
    '    "journey: red on the committed page (the panel held the prospects block only); on the new page " + str(T["journey_runs"]) + " runs: runs 1 and 3 red (" + str(T["page_defects"]) + " defects of the page, "',
    '    + str(T["test_faults"]) + " faults of the test: text of a closed `<details>` read with `inner_text`, an assertion placed before the panel was opened); run 2 the drafts journey passed (" + str(J["first"][4]) + " s); "',
    '    + "run 4 both journeys passed (" + str(J["both"][1]) + " passed, " + str(J["both"][4]) + " s): "',
]
lines = lines[:at[0]] + new + lines[at[0] + 1:]
text = "\n".join(lines)
compile(text, str(p), "exec")
p.write_text(text, encoding="utf-8", newline="\n")
print("evidence script patched; odd characters of the old line:", odd)
