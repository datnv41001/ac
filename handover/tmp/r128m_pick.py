"""Run 128 (main session): prints the passages of the rendered preview that contain any of the given needles (to re-read only what a
fix changed). Usage: r128m_pick.py <rendered preview> <needle>..."""
import sys
text = open(sys.argv[1], encoding="utf-8").read()
for block in text.split("\n\n"):
    if any(n in block for n in sys.argv[2:]):
        print(block)
        print()
