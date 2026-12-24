"""Run 111: print every changed span of `git diff --word-diff=plain` of one file with context on both sides (readable for long rows).
Usage: r112_wordspans.py <repo> <path> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, path, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3])
raw = subprocess.run(["git", "-C", repo, "diff", "--word-diff=plain", "--word-diff-regex=[^[:space:]]+", "-U0", "--", path], capture_output=True, check=True).stdout
text = raw.decode("utf-8", errors="replace")  # git cuts between bytes where a changed word adjoins a Vietnamese word
out = []
row = 0
for line in text.split("\n"):
    if line.startswith("@@"):
        row += 1
        out.append(f"=== hunk {row} {line}")
        continue
    if line.startswith(("diff ", "index ", "--- ", "+++ ")):
        continue
    if not line.strip():
        continue
    body = line[1:] if line[:1] in "+-" else line
    for m in re.finditer(r"\[-(?:.*?)-\]\{\+(?:.*?)\+\}|\[-.*?-\]|\{\+.*?\+\}", body):
        before, after = body[max(0, m.start() - 45):m.start()], body[m.end():m.end() + 45]
        out.append(f"  before: …{before} | CHANGE: {m.group(0)} | after: {after}…")
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(f"hunks {row} | spans {sum(1 for o in out if o.startswith('  before'))}")
