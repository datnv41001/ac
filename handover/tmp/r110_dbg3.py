"""Run 110: debug help for the spot check (third pass): how are fields 10 and 15 of run 109 continued in the records of run 110?
Usage: r110_dbg3.py <repo> <records commit> <previous records commit> <out file>"""
import subprocess
import sys

repo, REC, PREV, OUT = sys.argv[1:5]


def at(commit, path):
    return subprocess.run(["git", "-C", repo, "show", f"{commit}:{path}"], capture_output=True, encoding="utf-8", check=True).stdout


def field(text, number):
    return [line for line in text.split("\n") if line.startswith(f"| {number}. ")][-1]


L, LP = at(REC, "docs/AMC-AUTO-DEV-LEDGER.md"), at(PREV, "docs/AMC-AUTO-DEV-LEDGER.md")
out = []
for n in (10, 15):
    new, old = field(L, n), field(LP, n)
    k = 0
    while k < min(len(new), len(old)) and new[k] == old[k]:
        k += 1
    out.append(f"field {n}: old {len(old)} chars, new {len(new)} chars, common prefix {k} (old minus its last {len(old) - k}: {old[k:]!r})")
    out.append(f"  new from the common prefix: {new[k:k + 70]!r} ... {new[-50:]!r}")
    out.append(f"  old tail: {old[-70:]!r}")
open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("written", len(out), "lines")
