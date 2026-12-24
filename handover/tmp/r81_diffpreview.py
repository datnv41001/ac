"""Run 81: the real preview against the dry-run preview that was read in full: equal once the clock stamps (HH:MM, HH:MM:SS) are masked.
Usage: r81_diffpreview.py <W>"""
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

W = Path(sys.argv[1])
dry = (W / "tmp" / "r81-preview-wrap.txt").read_text(encoding="utf-8")
real = (W / "tmp" / "r81_preview.txt").read_text(encoding="utf-8")
# the wrapped copy carries a marker "[n/k] " at the start of its continuation lines and breaks rows; drop the markers and newlines
dry = re.sub(r"(?m)^\[\d+/\d+\] ?", "", dry).replace("\n", " ")
real = real.replace("\n", " ")
STAMP = re.compile(r"\b\d\d:\d\d(?::\d\d)?\b")


def tokens(text):
    return [STAMP.sub("TT:TT", token) for token in text.split(" ")]


a, b = tokens(dry), tokens(real)
changed = [(tag, " ".join(a[i1:i2])[:160], " ".join(b[j1:j2])[:160]) for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if tag != "equal"]
print("tokens dry/real:", len(a), len(b), "| differing spans:", len(changed))
for item in changed[:20]:
    print("  ", item)
print("clock stamps in the real preview:", sorted({m.group(0) for m in STAMP.finditer(real)}))
# the wrapper breaks rows in the middle of a word, so compare without any whitespace
na, nb = (STAMP.sub("TT", text).replace(" ", "") for text in (dry, real))
if na == nb:
    print("WITHOUT WHITESPACE: the real preview equals the dry-run preview once the clock stamps are masked")
else:
    at = next(i for i, (x, y) in enumerate(zip(na, nb)) if x != y)
    print(f"WITHOUT WHITESPACE: first difference at {at}: dry …{na[max(0, at - 80):at + 80]}… | real …{nb[max(0, at - 80):at + 80]}…")
