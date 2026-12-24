"""Run 101: the journey-log check of the spot read a verdict line as `N kind in Xs`, but a run of one journey of two names the
deselected one too (`1 failed, 1 deselected in 4.38s`), and its list of unexpected logs did not know the red log's name.
Usage: r101_patch_spot.py <r101_spotcheck.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = '    return len(lines) == 1 and lines[0].startswith(f"{count} {kind} in {seconds}s")\n'
new = '    return len(lines) == 1 and re.fullmatch(re.escape(f"{count} {kind}") + r"(, \\d+ \\w+)* in " + re.escape(seconds) + "s", lines[0]) is not None\n'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
old = r'AD-60j-journey(-old|-red0-refactor)?\.log$|AD-60j-journey-\d+\.log$'
new = r'AD-60j-journey(-old|-red0-refactor|-red)?\.log$|AD-60j-journey-\d+\.log$'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
compile(s, str(p), "exec")
p.write_text(s, encoding="utf-8", newline="\n")
print("spot check patched: 2 swaps")
