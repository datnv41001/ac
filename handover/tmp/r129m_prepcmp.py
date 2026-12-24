"""Run 129 (main session): compares the preview of the LAST REHEARSAL of the records chain (read by the main session BEFORE the lock)
with the REAL preview of the dry run under the lock (tmp/r129_preview.txt). Volatile values are normalised on both sides — short
commit hashes, clock times, full dates in ISO form, the gap in minutes and the lock day — so that two previews of the same edits
read alike; everything else must be equal. Prints the first line of each preview, «SAME AFTER NORMALISATION» or the differing
lines (by difflib, at most 60 lines of 400 characters), and the numbers of normalised tokens on each side (a number that differs
a lot between the sides is a fact to look at).
Usage: r129m_prepcmp.py <rehearsal preview> <real preview>"""
import difflib
import re
import sys
from pathlib import Path

rehearsal, real = (Path(p).read_text(encoding="utf-8") for p in sys.argv[1:3])
RULES = [
    ("HASH", re.compile(r"(?<![0-9a-z])([0-9a-f]{7})(?![0-9a-z])")),  # a short commit hash between non-hex characters
    ("CLOCK", re.compile(r"\b\d\d:\d\d(?::\d\d)?\b")),
    ("ISO", re.compile(r"\b\d{4}-\d\d-\d\d\b")),
    ("GAP", re.compile(r"\b\d+ phút sau khi lượt \d+ nhả khóa")),
]


def normalise(text):
    counts = []
    for name, pattern in RULES:
        text, count = pattern.subn(f"<{name}>", text)
        counts.append(count)
    return text, counts


a, ca = normalise(rehearsal)
b, cb = normalise(real)
print("rehearsal:", rehearsal.split("\n")[0][:120])
print("real     :", real.split("\n")[0][:120])
print("normalised tokens (HASH, CLOCK, ISO, GAP): rehearsal", ca, "| real", cb)
if a == b:
    print("SAME AFTER NORMALISATION")
    sys.exit(0)
la, lb = a.split("\n"), b.split("\n")
print(f"DIFFERENT after normalisation: {len(la)} vs {len(lb)} lines")
shown = 0
for line in difflib.unified_diff(la, lb, "rehearsal", "real", lineterm="", n=0):
    if line.startswith(("---", "+++", "@@")):
        print(line[:120])
        continue
    shown += 1
    if shown > 60:
        print("…")
        break
    print(line[:400])
sys.exit(1)
