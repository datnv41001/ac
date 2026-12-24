"""Run 127 (main session): one correction of the example figure in the _note of tmp/r127-texts.json — the red log holds «1 failed in
11.50s», the note quoted 11.26 s as its example. Raw text replace (the file keeps its formatting); refuses any other count.
Usage: r127m_note_fix.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
path = W / "tmp" / "r127-texts.json"
data = path.read_bytes()
old, new = "JRED («1 lỗi, 11.26 s» read from the red log)".encode("utf-8"), "JRED («1 lỗi, 11.50 s» read from the red log)".encode("utf-8")
if data.count("11.26".encode("utf-8")) == 0 and data.count(new) == 1:
    print("already corrected")
    sys.exit(0)
assert data.count(old) == 1, data.count(old)
assert data.count("11.26".encode("utf-8")) == 1
path.write_bytes(data.replace(old, new))
print("corrected: one occurrence; bytes", len(data), "->", len(path.read_bytes()))
