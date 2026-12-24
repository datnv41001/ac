"""Run 128 (main session): the state bullet of the project-location memory names the journeys' reds (the new product-guide journey) so that the
next arrival sees it without opening the run file. Usage: r128m_fixmem6.py <tmp dir>"""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "r128m_memory_patch.py"
text = p.read_text(encoding="utf-8")
old = """skipped ({J['seconds']} s); lock held {HOLD} s; counters \""""
new = """skipped ({J['seconds']} s); the journeys' reds: {J_LIMIT}, the new one red 3 of 3 alone on the current tree (its introducing change is not identified); lock held {HOLD} s; counters \""""
assert text.count(old) == 1, text.count(old)
p.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
print("memory patch fixed: 1 replacement")
