"""Run 109: find where two strings that look equal differ (code points). Read-only.
Usage: r109_cpdiff.py <repo> <out>"""
import json
import subprocess
import sys
import unicodedata
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
W = Path(sys.argv[3])
facts = json.loads((W / "evidence" / "AD-60" / "closing-facts-109.json").read_text(encoding="utf-8"))
head_arc = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
row = next(r for r in head_arc if r.startswith("| 215 | bản nháp"))
expected = f"| {facts['fingerprint_count'] - 1} | bản nháp của lối rút lại trước khi vào lab (`{facts['fingerprint_draft']}`;"
L = [f"row NFC == row: {unicodedata.normalize('NFC', row) == row}; expected NFC == expected: {unicodedata.normalize('NFC', expected) == expected}"]
for i, (a, b) in enumerate(zip(row, expected)):
    if a != b:
        L.append(f"first difference at {i}: row {row[max(0, i - 12):i + 12]!r} vs expected {expected[max(0, i - 12):i + 14]!r}")
        L.append(f"row code points: {[hex(ord(c)) for c in row[max(0, i - 3):i + 4]]}")
        L.append(f"expected code points: {[hex(ord(c)) for c in expected[max(0, i - 3):i + 4]]}")
        break
else:
    L.append(f"no difference in the common prefix; lengths row {len(row)}, expected {len(expected)}; startswith after NFC: {unicodedata.normalize('NFC', row).startswith(unicodedata.normalize('NFC', expected))}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
