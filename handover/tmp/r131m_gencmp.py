"""Run 131 (main session): show every line on which a generated tool differs from its model (a generated tool is a model plus name
substitutions plus, for some tools, the exact-match corrections of r131m_fix.py; nothing else may differ). Prints the changed lines
pairwise («model» / «new») and says whether a pair differs by the names of the generator ONLY; a pair that differs by more is marked
«MORE THAN NAMES» and must be an intended correction. A block with unequal line counts is printed in full and counted.
Usage: r131m_gencmp.py <model file> <generated file>"""
import difflib
import re
import sys
from pathlib import Path

model, new = (Path(p).read_text(encoding="utf-8").split("\n") for p in sys.argv[1:3])
NAMES = re.compile(r"AD-6[01][abon]?|AD-59[on]?|r1[0-9]{2}m?|(?<![\d\w])1[0-9]{2}(?![\d\w])")  # run 131: any run number 100..199
only, more, uneven = 0, 0, 0
sm = difflib.SequenceMatcher(None, model, new, autojunk=False)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    if i2 - i1 != j2 - j1:
        uneven += 1
        print(f"[UNEQUAL BLOCK {tag}: model L{i1 + 1}-L{i2} ({i2 - i1} lines) -> new L{j1 + 1}-L{j2} ({j2 - j1} lines)]")
        for k, line in enumerate(model[i1:i2]):
            print("  model:", line[:420])
        for k, line in enumerate(new[j1:j2]):
            print("  new  :", line[:420])
        continue
    for a, b in zip(model[i1:i2], new[j1:j2]):
        if NAMES.sub("#", a) == NAMES.sub("#", b):
            only += 1
            print(f"[names only] L{i1 + 1 if i2 - i1 == 1 else '?'}: {b[:200]}")
        else:
            more += 1
            print(f"[MORE THAN NAMES]")
            print("  model:", a[:420])
            print("  new  :", b[:420])
            words = difflib.SequenceMatcher(None, a, b, autojunk=False)
            for wtag, a1, a2, b1, b2 in words.get_opcodes():
                if wtag != "equal":
                    print(f"        {wtag}: «{a[max(0, a1 - 20):a2 + 20]}» -> «{b[max(0, b1 - 20):b2 + 20]}»")
print(f"pairs names only: {only}; pairs more than names: {more}; unequal blocks: {uneven}; model lines {len(model)}, new lines {len(new)}")
