"""Run 133 (main session): compares the REAL preview of the lock phase with the last green rehearsal preview of the same shape,
after masking every number, hash and time: the two must agree line for line (what differs is a text that changed between the
rehearsal and the real run and must be read). Prints the count of differing lines and the differing lines (masked).
Usage: r133m_prepcmp.py <real preview passages file> <rehearsal preview passages file>"""
import difflib
import re
import sys
from pathlib import Path

MASK = re.compile(r"\b[0-9a-f]{7,40}\b|\d+(?:[.,]\d+)*")


def load(path):
    text = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = []
    for line in text.split("\n"):
        if line.startswith(("r133: ledger lines", "=== CHANGED ROW")):
            line = re.sub(r"\(\d+ -> \d+ chars, same \d\.\d+; \d+ region\(s\), \d+ chars shown\)", "(…)", line)
        lines.append(MASK.sub("N", line))
    return lines


a, b = load(sys.argv[1]), load(sys.argv[2])
diff = [l for l in difflib.unified_diff(a, b, "real", "rehearsal", n=0, lineterm="") if not l.startswith(("---", "+++", "@@"))]
print(f"masked lines: real {len(a)}, rehearsal {len(b)} | differing lines: {len([l for l in diff if l[:1] in '+-'])}")
for l in diff[:40]:
    print(l[:600])
