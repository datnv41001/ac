"""Run 90: read the dry-run preview by its changes: for every ledger row print only the segment that differs from the row of the
same prefix at HEAD (common prefix and suffix removed); print archive and lesson lines whole.
Usage: r90_view.py <repo> <W> <preview file> <out file>"""
import subprocess
import sys
from pathlib import Path

repo, W, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
old = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
lines = preview.read_text(encoding="utf-8").split("\n")
section, res = None, []


def wrap(text, width=1000):
    return [text[i:i + width] for i in range(0, len(text), width)] or [""]


for line in lines:
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        section = line
        res.append(f"######## {line}")
        continue
    if not line.strip() or line.startswith("r90:"):
        res.append(line)
        continue
    if section == "LEDGER":
        prefix = line[:36]
        cands = [row for row in old if row[:30] == line[:30]]

        def common(a):
            n = 0
            while n < min(len(a), len(line)) and a[n] == line[n]:
                n += 1
            return n

        same = [max(cands, key=common)] if cands else []
        if not same:
            res.append(f"### NEW ROW ({len(line)} chars)")
            res += wrap(line)
            continue
        a = same[0]
        p = 0
        while p < min(len(a), len(line)) and a[p] == line[p]:
            p += 1
        s = 0
        while s < min(len(a), len(line)) - p and a[-1 - s] == line[-1 - s]:
            s += 1
        res.append(f"### CHANGED ROW {prefix!r} old {len(a)} -> new {len(line)} (+{len(line) - len(a)}); same prefix {p}, same suffix {s}")
        res.append("  OLD SEGMENT: " + a[max(0, p - 60):len(a) - s + 60])
        res.append("  NEW SEGMENT: " + line[max(0, p - 60):len(line) - s + 60])
    else:
        res.append(f"### {section} LINE ({len(line)} chars)")
        res += wrap(line)
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(f"{len(res)} lines, {sum(len(r) for r in res)} chars")
