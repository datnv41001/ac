"""Print the word-level changes between two reading files made by r106_readdelta.py (for whole rows that the reading tool prints whole).
Usage: r109_wspans.py <old reading file> <new reading file> <out>"""
import difflib
import sys
from pathlib import Path

old = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
new = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
out = [f"lines: old {len(old)}, new {len(new)}"]
for tag, a, b in (("old", old, None), (None, None, new)):
    pass
only_old = [line for line in old if line not in set(new)]
only_new = [line for line in new if line not in set(old)]
out.append(f"lines only in old: {len(only_old)}; only in new: {len(only_new)}")
out += [f"OLD ONLY ({len(line)} chars): {line[:110]}…" for line in only_old]
out += [f"NEW ONLY ({len(line)} chars): {line[:110]}…" for line in only_new]
# pair the whole rows (those not starting with '[' and not lint lines) in order and print their changed spans
pairs_old = [line for line in only_old if line.startswith("|") or line[:4].rstrip(".").isdigit()]
pairs_new = [line for line in only_new if line.startswith("|") or line[:4].rstrip(".").isdigit()]
out.append(f"whole rows only in old: {len(pairs_old)}; only in new: {len(pairs_new)}")
for o, n in zip(pairs_old, pairs_new):
    ot, nt = o.split(" "), n.split(" ")
    out.append(f"=== ROW {n[:60]}…")
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, ot, nt, autojunk=False).get_opcodes():
        if op != "equal":
            out.append(f"[{op}] before: «{' '.join(nt[max(0, b1 - 8):b1])}» | OLD: «{' '.join(ot[a1:a2])}» | NEW: «{' '.join(nt[b1:b2])}» | after: «{' '.join(nt[b2:b2 + 8])}»")
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(out[0], "|", out[1], "|", out[2 + len(only_old) + len(only_new)])
