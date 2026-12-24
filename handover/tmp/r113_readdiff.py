"""Run 113: difference between the reading file of the provisional dry run (already read) and the reading file of the final dry run.
Only the lines that differ are written, word by word (sequences of equal words collapsed to «…»).
Usage: r113_readdiff.py <provisional reading> <final reading> <out>"""
import difflib
import sys
from pathlib import Path

a = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
b = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
out = [f"provisional reading {len(a)} lines, final reading {len(b)} lines"]
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
changed = 0
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    changed += max(i2 - i1, j2 - j1)
    old_text, new_text = " ".join(a[i1:i2]), " ".join(b[j1:j2])
    words_a, words_b = old_text.split(" "), new_text.split(" ")
    ws = difflib.SequenceMatcher(None, words_a, words_b, autojunk=False)
    pieces = []
    for t, x1, x2, y1, y2 in ws.get_opcodes():
        if t == "equal":
            pieces.append("…" if x2 - x1 > 6 else " ".join(words_a[x1:x2]))
        else:
            pieces.append("⟦" + (" ".join(words_a[x1:x2]) or "∅") + " → " + (" ".join(words_b[y1:y2]) or "∅") + "⟧")
    out.append(f"##### {tag}: lines {i1 + 1}-{i2} → {j1 + 1}-{j2}")
    out.append(" ".join(pieces)[:6000])
out.append(f"changed lines: {changed}")
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(out[0] + " | " + out[-1])
