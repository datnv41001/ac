"""Run 109: evaluate the sub-conditions of the fingerprint-row check of the spot check against the committed archive. Read-only.
Usage: r109_spotfacts2.py <repo> <W> <out>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
facts = json.loads((W / "evidence" / "AD-60" / "closing-facts-109.json").read_text(encoding="utf-8"))
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout  # noqa: E731
rows = lambda t: t.replace("\r\n", "\n").split("\n")  # noqa: E731
head_arc, prev_arc = rows(git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md")), rows(git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md"))
added = [r for r in head_arc if r not in set(prev_arc)]
fp_rows = [r for r in added if re.match(r"\| 21[56] \| ", r)]
fi = next(i for i, r in enumerate(head_arc) if r == fp_rows[0])
L = [f"facts keys sample: fingerprint_count={facts['fingerprint_count']!r} full={facts['fingerprint_full']!r} draft={facts['fingerprint_draft']!r}"]
L.append(f"a sep above: {head_arc[fi - 1] == '|---|---|---|---|---|'} ({head_arc[fi - 1]!r})")
L.append(f"b header: {head_arc[fi - 2].startswith('| Lần | Commit | Interpreter | Fingerprint | Lý do |')} ({head_arc[fi - 2]!r})")
L.append(f"c row 216 starts: {fp_rows[0].startswith(f'| {facts[chr(102) + chr(105) + chr(110) + chr(103) + chr(101) + chr(114) + chr(112) + chr(114) + chr(105) + chr(110) + chr(116) + chr(95) + chr(99) + chr(111) + chr(117) + chr(110) + chr(116)]} | trước `aa8953a` (')} ({fp_rows[0][:40]!r})")
L.append(f"d full fingerprint in row: {chr(96) + facts['fingerprint_full'] + chr(96) in fp_rows[0]}")
L.append(f"e row 215 starts: {fp_rows[1].startswith(f'| {facts[chr(102) + chr(105) + chr(110) + chr(103) + chr(101) + chr(114) + chr(112) + chr(114) + chr(105) + chr(110) + chr(116) + chr(95) + chr(100) + chr(114) + chr(97) + chr(102) + chr(116)]} | bản nháp của lối rút lại trước khi vào lab (`')} ({fp_rows[1][:80]!r})")
L.append(f"f row below in prev: {head_arc[fi + 2] in prev_arc} ({head_arc[fi + 2][:30]!r})")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("written", len(L), "lines")
