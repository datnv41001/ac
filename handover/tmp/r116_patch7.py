"""Run 116: two small repairs after the third patch: the message script called a string literal (the parenthesised draft sentence
stood between two implicitly concatenated literals without an operator); the two SQLSTATEs of the red lab runs were not facts.
Usage: r116_patch7.py <W>"""
import sys
from pathlib import Path

T = Path(sys.argv[1]) / "tmp"
p = T / "r116_messages.py"
text = p.read_text(encoding="utf-8")
old = "\n        (f\"The lab arm refused the first draft"
assert text.count(old) == 1, text.count(old)
text = text.replace(old, "\n        + (f\"The lab arm refused the first draft")
p.write_text(text, encoding="utf-8", newline="\n")
compile(text, str(p), "exec")
p = T / "r116.py"
text = p.read_text(encoding="utf-8")
old = "draft_no=FPCOUNT - 1, red_total=sum(REINROWS.values()))"
assert text.count(old) == 1, text.count(old)
text = text.replace(old, "draft_no=FPCOUNT - 1, red_total=sum(REINROWS.values()), sqlstates=[55000, 42501])")
p.write_text(text, encoding="utf-8", newline="\n")
compile(text, str(p), "exec")
print("patch 7 applied")
