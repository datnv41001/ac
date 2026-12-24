"""Run 100, read-only: for each changed ledger row of the dry-run preview print the changed region of the NEW row whole (from the first
to the last differing character, with a little context on both sides), so that a sentence is read as written and not as fragments.
Rows that only swap one number, or that another check compares as whole strings (sheet fields, Sàn test, AD-60, Kiểm thử), are skipped.
Usage: r100_regions.py <repo> <preview> <out>"""
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
new, name = [], None
for line in preview.read_text(encoding="utf-8").split("\n"):
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        name = line
    elif name == "LEDGER":
        new.append(line)
old = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
res = []
for row in new:
    if not row.strip() or not (row.startswith("|") or row.startswith("**Checkpoint")):
        continue
    label = row.split("|")[1].strip() if row.startswith("|") else "**Checkpoint"
    if label in ("Sàn test", "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất", "AD-60", "Kiểm thử") or label[:3] in ("10.", "11.", "14.", "15."):
        continue
    same = [o for o in old if o[:24] == row[:24]]
    assert len(same) == 1, (label, len(same))
    before = same[0]
    p = 0
    while p < min(len(before), len(row)) and before[p] == row[p]:
        p += 1
    s = 0
    while s < min(len(before), len(row)) - p and before[-1 - s] == row[-1 - s]:
        s += 1
    a, b = max(0, p - 120), min(len(row), len(row) - s + 120)
    res.append(f"### {label} | old {len(before)} chars, new {len(row)} chars | changed region of the new row: chars {p}..{len(row) - s} ({len(row) - s - p} chars)")
    res.append(row[a:b])
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines;", sum(len(r) for r in res), "chars")
