# r122m_realdiff.py — run 122 (main session): compare the REAL closing preview with the green rehearsal's (16)
# line by line; print every non-equal token run of a changed line with context on both sides.
# Usage: r122m_realdiff.py <real preview> <rehearsal preview> <out file>
import difflib
import re
import sys


def lines(path):
    return open(path, encoding="utf-8").read().split("\n")


real, reh = lines(sys.argv[1]), lines(sys.argv[2])
out = [f"lines real {len(real)} | rehearsal {len(reh)}"]
if len(real) != len(reh):
    open(sys.argv[3], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print(out[0], "-> DIFFERENT LINE COUNTS, stop")
    sys.exit(3)
tok = re.compile(r"\S+|\s+")
changed = 0
for n, (a, b) in enumerate(zip(real, reh), 1):
    if a == b:
        continue
    changed += 1
    ratio = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
    out.append(f"##### line {n}: real {len(a)} chars | rehearsal {len(b)} chars | same {round(ratio, 3)} | head {a[:60]}")
    at, bt = tok.findall(a), tok.findall(b)
    sm = difflib.SequenceMatcher(None, at, bt, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        before = "".join(at[max(0, i1 - 14):i1])[-110:]
        after = "".join(at[i2:i2 + 14])[:110]
        out.append(f"  {tag}:")
        out.append(f"    REHEARSAL [{before}⟦{''.join(bt[j1:j2])}⟧{after}]")
        out.append(f"    REAL      [{before}⟦{''.join(at[i1:i2])}⟧{after}]")
out.append(f"changed lines {changed}")
open(sys.argv[3], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print(out[0], "|", out[-1], "->", sys.argv[3])
