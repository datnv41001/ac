"""Run 99: the last two corrections of the spot check itself: in the archive the review notes sit above the run table (r < t < d), and the
tenth point is «10. » whose first three characters are «10.» without the space.
Usage: r99_patch_spot2.py <r99_spotcheck.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), n, old[:70])
    s = s.replace(old, new)


sub("rebuilt = A[:t + 2] + A[t + 3:r] + A[r + 13:d + 2] + A[d + 4:]", "rebuilt = A[:r] + A[r + 13:t + 2] + A[t + 3:d + 2] + A[d + 4:]")
sub("len(A) == len(OA) + 16 and t < r < d and", "len(A) == len(OA) + 16 and r < t < d and")
sub('and [line[:3] for line in REVIEW[2:]] == [f"{n}. " for n in range(1, 11)]', 'and [line.split(" ")[0] for line in REVIEW[2:]] == [f"{n}." for n in range(1, 11)]')
p.write_text(s, encoding="utf-8")
print("spot check patched (second pass)")
