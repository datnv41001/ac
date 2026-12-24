"""Run 109: compare the header of the fingerprint table in the committed archive with the text typed in the spot check (code points).
Usage: r109_cpdiff3.py <repo> <spot check script>"""
import subprocess
import sys
from pathlib import Path

repo, script = Path(sys.argv[1]), Path(sys.argv[2])
head_arc = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
i = next(i for i, r in enumerate(head_arc) if r.startswith("| 216 | tr"))
header = head_arc[i - 2]
line = next(line for line in script.read_text(encoding="utf-8").split("\n") if 'head_arc[fi - 2].startswith("' in line)
typed = line.split('startswith("', 1)[1].split('")', 1)[0]
print("header:", [hex(ord(c)) for c in header if ord(c) > 127], "| typed:", [hex(ord(c)) for c in typed if ord(c) > 127])
for k, (a, b) in enumerate(zip(header, typed)):
    if a != b:
        print("first difference at", k, repr(header[max(0, k - 8):k + 8]), [hex(ord(c)) for c in header[k:k + 2]], "|", repr(typed[max(0, k - 8):k + 8]), [hex(ord(c)) for c in typed[k:k + 2]])
        break
else:
    print("common prefix equal; lengths", len(header), len(typed), "| header startswith typed:", header.startswith(typed))
